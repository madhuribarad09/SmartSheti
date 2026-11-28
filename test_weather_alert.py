# test_weather_alert.py — delete after testing
from app import create_app
from utils.weather_alerts import check_weather_for_all_farmers

app = create_app()
check_weather_for_all_farmers(app)