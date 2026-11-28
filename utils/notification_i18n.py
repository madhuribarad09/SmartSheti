"""
utils/notification_i18n.py

Translates notification title/message into Hindi / Marathi at DISPLAY time,
then caches the result in the notifications table (title_hi, message_hi,
title_mr, message_mr) so each notification is only translated once.

Works for every notification no matter how it was created (scheduler,
weather alerts, government schemes, admin broadcasts) - no changes needed
in the code that creates them.

Requires:  pip install deep-translator
If the package is missing or the network is down, the original English
text is shown (nothing breaks).
"""
from models import db

try:
    from deep_translator import GoogleTranslator
except ImportError:  # pragma: no cover
    GoogleTranslator = None

SUPPORTED = ("hi", "mr")
MAX_CHARS = 4500  # Google Translate limit is 5000 per request


def _translate(text, lang):
    if not text or GoogleTranslator is None:
        return None
    try:
        out = GoogleTranslator(source="auto", target=lang).translate(text[:MAX_CHARS])
        return out or None
    except Exception:
        return None


def _ensure_translations(notes, lang, max_new):
    """Fill missing cached translations (at most `max_new` notifications per call,
    so a first page load with many old notifications stays fast)."""
    tcol, mcol = f"title_{lang}", f"message_{lang}"
    done, changed = 0, False

    for n in notes:
        if getattr(n, tcol) and getattr(n, mcol):
            continue
        if done >= max_new:
            break
        if not getattr(n, tcol):
            v = _translate(n.title, lang)
            if v:
                setattr(n, tcol, v)
                changed = True
        if not getattr(n, mcol):
            v = _translate(n.message, lang)
            if v:
                setattr(n, mcol, v)
                changed = True
        done += 1

    if changed:
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()


def localize_notes(notes, lang="en", max_new=10):
    """
    Return the notifications with title/message replaced by the translated
    text for `lang`.

    The objects are detached from the SQLAlchemy session BEFORE the text is
    swapped, so the translated text can never be written back over the
    original English text in the database.

    Usage:
        notes = localize_notes(get_notifications(...), session.get("lang", "en"))
    """
    notes = list(notes)
    if lang not in SUPPORTED or not notes:
        return notes

    _ensure_translations(notes, lang, max_new)

    tcol, mcol = f"title_{lang}", f"message_{lang}"
    for n in notes:
        # Read everything first (reloads the object if the commit expired it)
        title = getattr(n, tcol)
        message = getattr(n, mcol)
        _ = n.created_at

        if n in db.session:
            db.session.expunge(n)

        if title:
            n.title = title
        if message:
            n.message = message
    return notes