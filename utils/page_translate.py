"""
utils/page_translate.py

Translates every rendered HTML page into Hindi / Marathi on the server, so the
templates do not need to change.

How it works
  1. After each request, if session["lang"] is "hi" or "mr", the HTML is scanned
     for visible English text (text nodes + placeholder/title/alt attributes).
  2. Each string is looked up in this order:
        a) your hand-written dictionary  (utils/translations.py  ->  TRANSLATIONS)
        b) crop / district / state names (utils/translations.py  ->  VALUE_MAP)
        c) translation_cache.json        (results saved from earlier requests)
        d) Google Translate via deep-translator (only for strings not seen before)
  3. New Google results are saved to translation_cache.json, so every string is
     translated only once. Later page loads are fast.

Notes
  - Text that already contains Devanagari letters is skipped.
  - Anything inside <script>, <style>, <code>, <pre>, <textarea>, or inside an
    element marked translate="no" / class="notranslate", is skipped.
  - If the network is down, the English text is shown (nothing breaks).
  - You can open translation_cache.json and fix any translation by hand.
    (Strings that exist in utils/translations.py always use that dictionary.)
"""
import json
import os
import re
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, wait

from bs4 import BeautifulSoup
from bs4.element import PreformattedString  # Comment, Doctype, CData, ...
from flask import request, session

try:
    from deep_translator import GoogleTranslator
    from deep_translator.exceptions import TooManyRequests
except ImportError:  # pragma: no cover
    GoogleTranslator = None

    class TooManyRequests(Exception):
        pass

from utils.translations import TRANSLATIONS, VALUE_MAP

SUPPORTED = ("hi", "mr")
CACHE_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "translation_cache.json",
)

SKIP_TAGS = {"script", "style", "code", "pre", "textarea", "noscript", "svg"}
TRANSLATE_ATTRS = ("placeholder", "title", "alt", "aria-label")
# Pages whose URL starts with these are never translated.
# Remove "/admin" if you also want the admin panel translated.
SKIP_PREFIXES = ("/static", "/api", "/admin")
MAX_CHARS = 4500  # Google Translate limit is 5000 per request
WAIT_SECONDS = 6   # a page never waits longer than this for Google
PAUSE_SECONDS = 60 # if Google looks unreachable, stop trying for this long
REQUEST_GAP = 0.3  # seconds between requests per worker (Google allows ~5/second)
RATE_LIMIT_PAUSE = 900  # if Google says 'too many requests', stop for 15 minutes

_HAS_LETTER = re.compile(r"[A-Za-z]")
_DEVANAGARI = re.compile(r"[\u0900-\u097F]")

_lock = threading.Lock()
_pool = ThreadPoolExecutor(max_workers=2)  # keep low: Google rate-limits
_pending = set()   # strings currently being translated
_down_until = 0    # time until which Google calls are paused

# ---- (a) hand-written dictionary, built once at import time ----
_SEED = {lang: {} for lang in SUPPORTED}
for _entry in TRANSLATIONS.values():
    _en = (_entry.get("en") or "").strip()
    for _lang in SUPPORTED:
        _tx = _entry.get(_lang)
        if _en and _tx:
            _SEED[_lang][_en] = _tx

# ---- (c) saved Google results ----
_cache = {}
if os.path.exists(CACHE_FILE):
    try:
        with open(CACHE_FILE, encoding="utf-8") as f:
            _cache = json.load(f)
    except Exception:
        _cache = {}


def _save_cache():
    """Write the cache safely (temp file first, then replace)."""
    with _lock:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(CACHE_FILE), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(_cache, f, ensure_ascii=False, indent=1)
            os.replace(tmp, CACHE_FILE)
        except Exception:
            if os.path.exists(tmp):
                os.remove(tmp)


def _lookup(text, lang):
    """Return a known translation for `text`, or None."""
    hit = _SEED[lang].get(text)
    if hit:
        return hit
    hit = VALUE_MAP.get(lang, {}).get(text.lower())
    if hit:
        return hit
    return _cache.get(f"{lang}|{text}")


def _google_translate(text, lang):
    global _down_until
    if GoogleTranslator is None or time.time() < _down_until:
        return None
    try:
        time.sleep(REQUEST_GAP)
        out = GoogleTranslator(source="en", target=lang).translate(text)
        return out or None
    except TooManyRequests:
        _down_until = time.time() + RATE_LIMIT_PAUSE
        print("[page_translate] Google says too many requests - pausing Google for 15 minutes", flush=True)
        return None
    except Exception:
        return None


def _work(src, lang):
    """Runs in a background thread: translate one string and remember it."""
    key = f"{lang}|{src}"
    try:
        dst = _google_translate(src, lang)
        if dst:
            _cache[key] = dst
        return bool(dst)
    finally:
        with _lock:
            _pending.discard(key)


def _finish_later(futures):
    """Wait for slow translations in the background, then save them."""
    wait(futures)
    _save_cache()


def _fill_cache(strings, lang):
    """
    Translate strings we have never seen. The page waits at most WAIT_SECONDS.
    Anything not finished by then keeps translating in the background and is
    saved to the cache, so it shows up translated on the next page load.
    """
    global _down_until
    if time.time() < _down_until:
        return  # Google was unreachable a moment ago, do not slow the page down

    todo = []
    with _lock:
        for s in strings:
            key = f"{lang}|{s}"
            if len(s) <= MAX_CHARS and _lookup(s, lang) is None and key not in _pending:
                _pending.add(key)
                todo.append(s)
    if not todo:
        return

    futures = [_pool.submit(_work, s, lang) for s in todo]
    done, not_done = wait(futures, timeout=WAIT_SECONDS)

    if done:
        _save_cache()
    if not done:
        _down_until = time.time() + PAUSE_SECONDS  # nothing came back at all
    if not_done:
        threading.Thread(target=_finish_later, args=(not_done,), daemon=True).start()


def _blocked(tag):
    """True if this tag or any parent says 'do not translate'."""
    for el in (tag, *tag.parents):
        name = getattr(el, "name", None)
        if name in SKIP_TAGS:
            return True
        if el.get("translate") == "no":
            return True
        if "notranslate" in (el.get("class") or []):
            return True
    return False


def _translatable(text):
    return bool(_HAS_LETTER.search(text)) and not _DEVANAGARI.search(text)


def translate_html(html, lang, label=""):
    """Return `html` with visible English text translated into `lang`."""
    soup = BeautifulSoup(html, "html.parser")
    text_nodes = []   # (NavigableString, normalized text)
    attr_slots = []   # (tag, attribute name, normalized text)

    for node in soup.find_all(string=True):
        if isinstance(node, PreformattedString) or _blocked(node.parent):
            continue
        text = " ".join(node.split())
        if text and _translatable(text):
            text_nodes.append((node, text))

    for tag in soup.find_all(True):
        if _blocked(tag):
            continue
        for attr in TRANSLATE_ATTRS:
            value = tag.get(attr)
            if isinstance(value, str):
                text = " ".join(value.split())
                if text and _translatable(text):
                    attr_slots.append((tag, attr, text))

    all_strings = {t for _, t in text_nodes} | {t for _, _, t in attr_slots}
    known = sum(1 for t in all_strings if _lookup(t, lang) is not None)
    print(f"[page_translate] {label} lang={lang}: {len(all_strings)} strings, "
          f"{known} already known, {len(all_strings) - known} not translated yet", flush=True)
    _fill_cache(all_strings, lang)

    for node, text in text_nodes:
        new = _lookup(text, lang)
        if new:
            lead = node[: len(node) - len(node.lstrip())]
            trail = node[len(node.rstrip()):]
            node.replace_with(lead + new + trail)

    for tag, attr, text in attr_slots:
        new = _lookup(text, lang)
        if new:
            tag[attr] = new

    return str(soup)


def init_page_translation(app):
    """Call once in app.py:  init_page_translation(app)"""

    @app.after_request
    def _translate_response(resp):
        try:
            lang = session.get("lang", "en")
            if lang not in SUPPORTED:
                return resp
            if resp.direct_passthrough or resp.status_code != 200:
                return resp
            if resp.mimetype != "text/html":
                return resp
            if request.path.startswith(SKIP_PREFIXES):
                return resp
            resp.set_data(translate_html(resp.get_data(as_text=True), lang, request.path))
        except Exception:
            app.logger.exception("Page translation failed; showing English")
        return resp

    print("[page_translate] enabled", flush=True)