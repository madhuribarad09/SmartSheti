from datetime import timedelta
from flask import Blueprint, jsonify, render_template, request, redirect, url_for, flash, session
from flask_login import login_required, current_user
from services.notification_service import (
    get_notifications, get_unread_count, mark_read, mark_all_read,
    delete_notification, delete_all_notifications,
    get_admin_notifications, get_admin_unread_count, mark_admin_read, mark_all_admin_read,
    delete_admin_notification, delete_all_admin_notifications,
)
from models import db, Farmer, Admin
from utils.notification_i18n import localize_notes

notifications_bp = Blueprint("notifications", __name__, url_prefix="/notifications")

# Notification.created_at is stored in UTC (models.py uses
# default=datetime.utcnow). The UI should show local time for
# farmers/admins, so we shift a display copy to IST right before
# rendering/serializing.
#
# IMPORTANT: each object is detached from the SQLAlchemy session
# (expunge) BEFORE its created_at is shifted. Without this, the
# shifted value could be flushed to the DB by a later commit
# (e.g. mark_all_read) and the stored time would drift +5:30 on
# every page view. Detached objects are never written back.
IST_OFFSET = timedelta(hours=5, minutes=30)


def _to_ist(notes):
    for n in notes:
        if n.created_at:
            # localize_notes() may already have detached this object
            if n in db.session:
                db.session.expunge(n)
            n.created_at = n.created_at + IST_OFFSET
    return notes


def _lang():
    return session.get("lang", "en")


def _prepare_farmer_notes(notes):
    """Translate to the farmer's language (cached), then shift time to IST."""
    return _to_ist(localize_notes(notes, _lang()))


def _require_farmer():
    return isinstance(current_user, Farmer)


def _require_admin():
    return isinstance(current_user, Admin)


def _is_ajax():
    return request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest"


# ============================================================
# FARMER-FACING notification endpoints
# ============================================================

@notifications_bp.route("/api/recent")
@login_required
def api_recent():
    """Powers the bell dropdown -- called via fetch() from main.js, polled every ~60s."""
    if not _require_farmer():
        return jsonify({"error": "Forbidden"}), 403

    notes = _prepare_farmer_notes(get_notifications(current_user.id, limit=8))
    return jsonify({
        "unread_count": get_unread_count(current_user.id),
        "notifications": [n.to_dict() for n in notes],
    })


@notifications_bp.route("/")
@login_required
def all_notifications():
    """Full notifications page (templates/farmer/notifications.html)."""
    if not _require_farmer():
        if _is_ajax():
            return jsonify({"error": "Forbidden"}), 403
        flash("Please log in as a farmer to view this page.", "error")
        return redirect(url_for("auth.farmer_login"))

    notes = _prepare_farmer_notes(get_notifications(current_user.id, limit=100))
    mark_all_read(current_user.id)   # viewing the page clears the unread badge
    return render_template("farmer/notifications.html", notifications=notes)


@notifications_bp.route("/read/<int:notification_id>", methods=["POST"])
@login_required
def mark_one_read(notification_id):
    if not _require_farmer():
        if _is_ajax():
            return jsonify({"error": "Forbidden"}), 403
        return redirect(url_for("main.home"))

    note = mark_read(notification_id, current_user.id)
    if _is_ajax():
        return jsonify({"success": bool(note)})
    return redirect(note.action_url if note and note.action_url else url_for("notifications.all_notifications"))


@notifications_bp.route("/read-all", methods=["POST"])
@login_required
def mark_all():
    if not _require_farmer():
        return jsonify({"error": "Forbidden"}), 403

    mark_all_read(current_user.id)
    return jsonify({"success": True})


@notifications_bp.route("/delete/<int:notification_id>", methods=["POST"])
@login_required
def delete_one(notification_id):
    if not _require_farmer():
        return jsonify({"error": "Forbidden"}), 403

    ok = delete_notification(notification_id, current_user.id)
    return jsonify({"success": ok}), (200 if ok else 404)


@notifications_bp.route("/delete-all", methods=["POST"])
@login_required
def delete_all():
    if not _require_farmer():
        return jsonify({"error": "Forbidden"}), 403

    delete_all_notifications(current_user.id)
    return jsonify({"success": True})


@notifications_bp.route("/telegram-link/<code>")
@login_required
def telegram_link_start(code):
    """
    Shown after the farmer taps 'Connect Telegram' on their profile page
    and sends /start to the bot. This route pairs their chat_id using
    the one-time code your bot echoed back (see telegram_service.py).
    Simplest version: farmer pastes the code the bot sent them.
    """
    if not _require_farmer():
        return jsonify({"error": "Forbidden"}), 403

    from utils.telegram_service import get_chat_id_for_new_starts
    updates = get_chat_id_for_new_starts()
    return jsonify({"updates_seen": len(updates)})


# ============================================================
# ADMIN-FACING notification endpoints
# (admin panel stays in English, so no translation here)
# ============================================================

@notifications_bp.route("/api/admin-recent")
@login_required
def api_admin_recent():
    """Powers the admin bell dropdown."""
    if not _require_admin():
        return jsonify({"error": "Forbidden"}), 403

    notes = _to_ist(get_admin_notifications(current_user.id, limit=8))
    return jsonify({
        "unread_count": get_admin_unread_count(current_user.id),
        "notifications": [n.to_dict() for n in notes],
    })


@notifications_bp.route("/admin")
@login_required
def all_admin_notifications():
    if not _require_admin():
        return jsonify({"error": "Forbidden"}), 403

    notes = _to_ist(get_admin_notifications(current_user.id, limit=100))
    return render_template("admin/notifications.html", notifications=notes)


@notifications_bp.route("/admin/read/<int:notification_id>", methods=["POST"])
@login_required
def mark_one_admin_read(notification_id):
    if not _require_admin():
        if _is_ajax():
            return jsonify({"error": "Forbidden"}), 403
        return redirect(url_for("main.home"))

    note = mark_admin_read(notification_id, current_user.id)
    if _is_ajax():
        return jsonify({"success": bool(note)})
    return redirect(note.action_url if note and note.action_url else url_for("notifications.all_admin_notifications"))


@notifications_bp.route("/admin/read-all", methods=["POST"])
@login_required
def mark_all_admin():
    if not _require_admin():
        return jsonify({"error": "Forbidden"}), 403

    mark_all_admin_read(current_user.id)
    return jsonify({"success": True})


@notifications_bp.route("/admin/delete/<int:notification_id>", methods=["POST"])
@login_required
def delete_one_admin(notification_id):
    if not _require_admin():
        return jsonify({"error": "Forbidden"}), 403

    ok = delete_admin_notification(notification_id, current_user.id)
    return jsonify({"success": ok}), (200 if ok else 404)


@notifications_bp.route("/admin/delete-all", methods=["POST"])
@login_required
def delete_all_admin():
    if not _require_admin():
        return jsonify({"error": "Forbidden"}), 403

    delete_all_admin_notifications(current_user.id)
    return jsonify({"success": True})