# check_notifications.py — delete after testing
from app import create_app
from models import Notification

app = create_app()

with app.app_context():
    rows = Notification.query.filter_by(type="weather").order_by(Notification.created_at.desc()).all()
    if not rows:
        print("No weather notifications found yet.")
    for n in rows:
        print(n.id, n.farmer_id, n.title, n.priority, n.alert_sent, n.created_at)