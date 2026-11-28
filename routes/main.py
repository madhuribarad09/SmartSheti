"""
routes/main.py
Public routes + Language switcher
"""
from flask import Blueprint, render_template, request, flash, redirect, url_for, session, jsonify
from utils.translations import get_all_translations, TRANSLATIONS
from models import Farmer

main_bp = Blueprint("main", __name__)

# ---------------------------------------------------------------
# Landing-page stats. Edit these two so they match your real model:
#   CROPS_SUPPORTED : number of distinct crops your model predicts
#   MODEL_ACCURACY  : your model's real test-set accuracy (in %)
# ---------------------------------------------------------------
CROPS_SUPPORTED = 22
MODEL_ACCURACY = 97.4


@main_bp.route("/")
def home():
    lang = session.get("lang", "en")
    t    = get_all_translations(lang)

    # Real number of registered farmers from the database
    try:
        farmers_count = Farmer.query.count()
    except Exception:
        farmers_count = 0

    return render_template(
        "index.html",
        t=t,
        lang=lang,
        farmers_count=farmers_count,
        crops_count=CROPS_SUPPORTED,
        accuracy=MODEL_ACCURACY,
    )


@main_bp.route("/set-language/<lang>")
def set_language(lang):
    """Set language in session and redirect back."""
    if lang in ("en", "hi", "mr"):
        session["lang"] = lang
        session.permanent = True
    # Redirect back to where the user came from
    next_url = request.args.get("next") or request.referrer or url_for("main.home")
    return redirect(next_url)


@main_bp.route("/get-translations/<lang>")
def get_translations_json(lang):
    """
    Flutter-ready API: GET /get-translations/mr
    Returns all UI translations for the given language.
    """
    if lang not in ("en", "hi", "mr"):
        lang = "en"
    return jsonify({
        "success": True,
        "lang": lang,
        "translations": get_all_translations(lang)
    })


@main_bp.route("/contact", methods=["POST"])
def contact():
    name    = request.form.get("name", "").strip()
    email   = request.form.get("email", "").strip()
    message = request.form.get("message", "").strip()
    if not (name and email and message):
        flash("Please fill in all fields.", "error")
    else:
        flash("Thanks for reaching out! We will get back to you soon.", "success")
    return redirect(url_for("main.home") + "#contact")