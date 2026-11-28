# ============================================================
# services/notification_service.py  (v3 -- adds delete support)
# Uses email + Telegram, both permanently free. Every module
# still just calls notify() -- nothing else changes.
# ============================================================

from datetime import datetime
from models import db, Notification, Farmer, Admin
from utils.email_service import send_email
from utils.telegram_service import send_telegram_message

# Only these priorities trigger an external alert (email/Telegram).
# 'normal' and 'low' priority notifications stay in-app only.
ALERT_ELIGIBLE_PRIORITIES = {"high", "urgent"}


def notify(farmer, type_, title, message, priority="normal", action_url=None, force_alert=False):
    """
    Creates an in-app notification for one farmer, and sends a free
    email/Telegram alert if the priority warrants it.

    farmer: a Farmer model instance
    type_: 'weather' | 'fertilizer' | 'calendar' | 'disease' | 'scheme' | 'admin_broadcast' | 'system'
    """
    note = Notification(
        farmer_id=farmer.id,
        title=title,
        message=message,
        type=type_,
        priority=priority,
        action_url=action_url,
        created_at=datetime.utcnow(),
    )
    db.session.add(note)

    should_alert = force_alert or priority in ALERT_ELIGIBLE_PRIORITIES
    alert_sent = False

    if should_alert:
        # Try Telegram first (feels instant), fall back to email
        chat_id = getattr(farmer, "telegram_chat_id", None)
        if chat_id:
            alert_sent = send_telegram_message(chat_id, f"<b>{title}</b>\n{message}")

        email = getattr(farmer, "email", None)
        if email:
            email_sent = send_email(email, f"SmartSheti: {title}", message)
            alert_sent = alert_sent or email_sent

    note.alert_sent = alert_sent
    db.session.commit()
    return note


def notify_many(farmers, type_, title, message, priority="normal", action_url=None, force_alert=False):
    """Same as notify() but for a list of farmers (e.g. everyone in a district)."""
    notes = []
    for farmer in farmers:
        notes.append(notify(farmer, type_, title, message, priority, action_url, force_alert))
    return notes


def broadcast_to_all_farmers(title, message, priority="normal", action_url=None, force_alert=False):
    """Used by admin announcements -- notifies every active farmer."""
    farmers = Farmer.query.filter_by(is_active_account=True).all()
    return notify_many(farmers, "admin_broadcast", title, message, priority, action_url, force_alert)


def get_unread_count(farmer_id):
    return Notification.query.filter_by(farmer_id=farmer_id, is_read=False).count()


def get_notifications(farmer_id, limit=20, unread_only=False):
    q = Notification.query.filter_by(farmer_id=farmer_id)
    if unread_only:
        q = q.filter_by(is_read=False)
    return q.order_by(Notification.created_at.desc()).limit(limit).all()


def mark_read(notification_id, farmer_id):
    note = Notification.query.filter_by(id=notification_id, farmer_id=farmer_id).first()
    if note:
        note.is_read = True
        db.session.commit()
    return note


def mark_all_read(farmer_id):
    Notification.query.filter_by(farmer_id=farmer_id, is_read=False).update({"is_read": True})
    db.session.commit()


def delete_notification(notification_id, farmer_id):
    """Delete one notification. Scoped to farmer_id so nobody can delete another farmer's rows."""
    note = Notification.query.filter_by(id=notification_id, farmer_id=farmer_id).first()
    if not note:
        return False
    db.session.delete(note)
    db.session.commit()
    return True


def delete_all_notifications(farmer_id):
    """Delete every notification belonging to this farmer. Returns how many were removed."""
    count = Notification.query.filter_by(farmer_id=farmer_id).delete()
    db.session.commit()
    return count


# ============================================================
# ADMIN-FACING notifications (separate from farmer-facing above)
# ============================================================

def notify_admin(admin, type_, title, message, priority="normal", action_url=None, force_alert=False):
    """
    Same pattern as notify(), but for one admin. type_ should be one of:
    'new_registration' | 'feedback' | 'low_confidence_ai' | 'system'
    """
    note = Notification(
        admin_id=admin.id,
        title=title,
        message=message,
        type=type_,
        priority=priority,
        action_url=action_url,
        created_at=datetime.utcnow(),
    )
    db.session.add(note)

    should_alert = force_alert or priority in ALERT_ELIGIBLE_PRIORITIES
    alert_sent = False
    if should_alert and getattr(admin, "email", None):
        alert_sent = send_email(admin.email, f"SmartSheti Admin: {title}", message)

    note.alert_sent = alert_sent
    db.session.commit()
    return note


def notify_all_admins(type_, title, message, priority="normal", action_url=None, force_alert=False):
    """
    Fires for EVERY admin account. Use this for new registrations,
    feedback, low-confidence AI flags -- anything that any admin
    reviewing the platform should see.
    """
    admins = Admin.query.all()
    notes = []
    for admin in admins:
        notes.append(notify_admin(admin, type_, title, message, priority, action_url, force_alert))
    return notes


def get_admin_unread_count(admin_id):
    return Notification.query.filter_by(admin_id=admin_id, is_read=False).count()


def get_admin_notifications(admin_id, limit=20, unread_only=False):
    q = Notification.query.filter_by(admin_id=admin_id)
    if unread_only:
        q = q.filter_by(is_read=False)
    return q.order_by(Notification.created_at.desc()).limit(limit).all()


def mark_admin_read(notification_id, admin_id):
    note = Notification.query.filter_by(id=notification_id, admin_id=admin_id).first()
    if note:
        note.is_read = True
        db.session.commit()
    return note


def mark_all_admin_read(admin_id):
    Notification.query.filter_by(admin_id=admin_id, is_read=False).update({"is_read": True})
    db.session.commit()


def delete_admin_notification(notification_id, admin_id):
    note = Notification.query.filter_by(id=notification_id, admin_id=admin_id).first()
    if not note:
        return False
    db.session.delete(note)
    db.session.commit()
    return True


def delete_all_admin_notifications(admin_id):
    count = Notification.query.filter_by(admin_id=admin_id).delete()
    db.session.commit()
    return count