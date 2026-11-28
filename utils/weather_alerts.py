"""
utils/weather_alerts.py
Checks OpenWeatherMap for every farmer with a district set, and turns
any 'danger'/'warning' advice from routes/weather.py's
get_farming_advice() into a notification via services/notification_service.notify().

Dedup: skips re-sending the same alert title to the same farmer within
DEDUP_HOURS, so e.g. a 38°C day doesn't repeat every time this job runs.
"""
import requests
from datetime import datetime, timedelta
from models import db, Farmer, Notification
from routes.weather import get_farming_advice
from services.notification_service import notify

PRIORITY_MAP = {
    "danger": "urgent",
    "warning": "high",
}

DEDUP_HOURS = 12


def _fetch_current_weather(city, api_key):
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
    resp = requests.get(url, timeout=10)
    if resp.status_code == 200:
        return resp.json()
    return None


def _already_sent_recently(farmer_id, title):
    cutoff = datetime.utcnow() - timedelta(hours=DEDUP_HOURS)
    existing = Notification.query.filter(
        Notification.farmer_id == farmer_id,
        Notification.type == "weather",
        Notification.title == title,
        Notification.created_at >= cutoff,
    ).first()
    return existing is not None


def check_weather_for_farmer(farmer, api_key):
    city = farmer.district or "Pune"
    weather_data = _fetch_current_weather(city, api_key)

    if not weather_data:
        print(f"[weather_alerts] Could not fetch weather for farmer {farmer.id} ({city})")
        return

    for advice in get_farming_advice(weather_data):
        if advice["type"] not in PRIORITY_MAP:
            continue

        title = f"{advice['icon']} {advice['title']}"

        if _already_sent_recently(farmer.id, title):
            continue

        message = f"{advice['what']} {advice['when']} {advice['action']}"

        notify(
            farmer=farmer,
            type_="weather",
            title=title,
            message=message,
            priority=PRIORITY_MAP[advice["type"]],
            action_url="/farmer/weather",
        )


def check_weather_for_all_farmers(app):
    """Called by scheduler.py on a timer (e.g. every 4 hours)."""
    with app.app_context():
        api_key = app.config.get("WEATHER_API_KEY", "")
        farmers = Farmer.query.filter(
            Farmer.is_active_account == True,
            Farmer.district.isnot(None),
        ).all()

        for farmer in farmers:
            check_weather_for_farmer(farmer, api_key)

        app.logger.info(f"[weather_alerts] Checked {len(farmers)} farmers")