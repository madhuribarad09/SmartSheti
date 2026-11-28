"""
routes/weather.py - Enhanced Weather Module for SmartSheti AI
"""
import requests
from datetime import datetime
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user

weather_bp = Blueprint("weather", __name__, url_prefix="/farmer")


def _require_farmer():
    return hasattr(current_user, "village")


@weather_bp.before_request
@login_required
def restrict_to_farmers():
    if not _require_farmer():
        from flask import redirect, url_for
        return redirect(url_for("auth.farmer_login"))


def get_farming_advice(weather_data):
    """Generate simple, clear farming advice a farmer can act on immediately."""
    advice = []
    if not weather_data:
        return advice

    temp      = weather_data.get("main", {}).get("temp", 0)
    humidity  = weather_data.get("main", {}).get("humidity", 0)
    wind_speed= weather_data.get("wind", {}).get("speed", 0)
    condition = weather_data.get("weather", [{}])[0].get("main", "").lower()
    rain_1h   = weather_data.get("rain", {}).get("1h", 0)

    # --- Temperature ---
    if temp >= 15:
        advice.append({
            "icon": "🌡️", "type": "danger",
            "title": "Very Hot Day — Protect Your Crops!",
            "what": "Do NOT water crops in the afternoon.",
            "when": "Water early morning (5–7 AM) or after sunset (7–8 PM).",
            "why":  "Hot afternoon watering scorches leaves and wastes water through evaporation.",
            "action": "Also apply mulch around plants to keep soil cool and moist."
        })
    elif temp >= 33:
        advice.append({
            "icon": "☀️", "type": "warning",
            "title": "Hot Weather — Irrigation Needed",
            "what": "Crops need more water today than usual.",
            "when": "Irrigate in early morning before 8 AM.",
            "why":  "High temperature dries out soil quickly and stresses plant roots.",
            "action": "Check soil moisture by pressing finger 2 inches deep — if dry, irrigate now."
        })
    elif temp <= 8:
        advice.append({
            "icon": "🥶", "type": "info",
            "title": "Cold Night Ahead — Protect Seedlings",
            "what": "Cover young plants and seedlings with cloth or straw.",
            "when": "Cover before sunset today.",
            "why":  "Temperature below 8°C can damage tender crops and kill seedlings overnight.",
            "action": "Remove covers in the morning after temperature rises above 12°C."
        })
    else:
        advice.append({
            "icon": "✅", "type": "success",
            "title": "Good Temperature for Farming",
            "what": "Today is suitable for all regular farm activities.",
            "when": "Work in the field anytime today.",
            "why":  f"Temperature of {temp:.0f}°C is ideal for crop growth and field work.",
            "action": "Good day for sowing, weeding, fertilizer application, or harvesting."
        })

    # --- Rain ---
    if "rain" in condition or rain_1h > 0:
        advice.append({
            "icon": "🌧️", "type": "info",
            "title": "Rain Today — Skip Irrigation & Spraying",
            "what": "Do NOT irrigate or spray fertilizers/pesticides today.",
            "when": "Wait until rain stops and soil dries for 6–8 hours.",
            "why":  "Rain washes away fertilizers and pesticides, wasting money and polluting water.",
            "action": "Use today to repair farm tools, clean equipment, or plan next week's activities."
        })
    elif "thunderstorm" in condition:
        advice.append({
            "icon": "⛈️", "type": "danger",
            "title": "Thunderstorm Alert — Stay Safe!",
            "what": "Do NOT go to the field during thunderstorm.",
            "when": "Wait at least 30 minutes after thunder stops before going outside.",
            "why":  "Lightning is extremely dangerous in open fields.",
            "action": "Secure any loose equipment, nets, or covers before the storm arrives."
        })
    elif humidity < 30:
        advice.append({
            "icon": "🏜️", "type": "warning",
            "title": "Very Dry Air — Increase Watering",
            "what": "Water crops more frequently than normal today.",
            "when": "Irrigate twice today — morning and evening.",
            "why":  f"Humidity is only {humidity}%. Dry air pulls moisture from both soil and leaves.",
            "action": "Spread mulch (dry grass/hay) around plants to reduce moisture loss by up to 40%."
        })
    elif humidity > 88:
        advice.append({
            "icon": "🍄", "type": "warning",
            "title": "High Humidity — Watch for Fungal Disease",
            "what": "Inspect your crops today for white powder, black spots, or wilting.",
            "when": "Check every plant row early morning when dew is visible.",
            "why":  f"Humidity of {humidity}% creates perfect conditions for fungal diseases like blight and mildew.",
            "action": "If you see disease signs, spray approved fungicide immediately. Ensure good spacing between plants for air flow."
        })

    # --- Wind ---
    if wind_speed > 12:
        advice.append({
            "icon": "💨", "type": "danger",
            "title": "Strong Wind — Stop All Spraying",
            "what": "Do NOT spray any pesticide, herbicide, or fertilizer today.",
            "when": "Wait for a calm day when wind is below 5 m/s.",
            "why":  f"Wind speed is {wind_speed} m/s. Spray will drift away from crops, waste chemicals, and may harm neighbors.",
            "action": "Support tall crops like maize or sugarcane with stakes if wind is very strong."
        })
    elif wind_speed > 6:
        advice.append({
            "icon": "🌬️", "type": "warning",
            "title": "Moderate Wind — Be Careful with Spraying",
            "what": "Spray only if absolutely necessary, and spray close to the plant.",
            "when": "Best to spray in early morning when wind is usually calmer.",
            "why":  "Moderate wind causes chemical drift and uneven coverage.",
            "action": "Use a shield nozzle or spray in the direction of wind, not against it."
        })

    # --- Clear sky ---
    if "clear" in condition and wind_speed <= 6:
        advice.append({
            "icon": "🌿", "type": "success",
            "title": "Perfect Day for Pesticide / Fertilizer Application",
            "what": "Apply fertilizers or pesticides today for best results.",
            "when": "Spray in early morning (6–9 AM) for maximum effectiveness.",
            "why":  "Clear sky and low wind ensures chemicals stay on the crop without drifting or washing off.",
            "action": "Wear protective gloves and mask while spraying. Never spray during afternoon heat."
        })

    return advice


def get_weather_icon(condition):
    icons = {
        "Clear": "☀️", "Clouds": "☁️", "Rain": "🌧️",
        "Drizzle": "🌦️", "Thunderstorm": "⛈️", "Snow": "❄️",
        "Mist": "🌫️", "Fog": "🌫️", "Haze": "🌫️",
        "Smoke": "🌫️", "Dust": "🌫️", "Tornado": "🌪️",
    }
    return icons.get(condition, "🌤️")


def unix_to_time(unix_ts, offset=0):
    """Convert Unix timestamp to human-readable time."""
    try:
        return datetime.utcfromtimestamp(unix_ts + offset).strftime("%I:%M %p")
    except Exception:
        return "—"


@weather_bp.route("/weather")
def weather():
    city    = request.args.get("city", current_user.district or "Pune")
    api_key = current_app.config.get("WEATHER_API_KEY", "")

    current_weather = None
    forecast_data   = []
    error           = None
    last_updated    = None

    try:
        # --- Current weather ---
        cur_url  = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
        cur_resp = requests.get(cur_url, timeout=6)

        if cur_resp.status_code == 200:
            current_weather = cur_resp.json()
            current_weather["icon_emoji"] = get_weather_icon(
                current_weather.get("weather", [{}])[0].get("main", ""))
            tz_offset = current_weather.get("timezone", 0)
            current_weather["sunrise_str"] = unix_to_time(
                current_weather.get("sys", {}).get("sunrise", 0), tz_offset)
            current_weather["sunset_str"]  = unix_to_time(
                current_weather.get("sys", {}).get("sunset", 0), tz_offset)
            last_updated = datetime.utcnow().strftime("%d %b %Y, %I:%M %p UTC")

        elif cur_resp.status_code == 401:
            error = "Invalid API key. Please check your OpenWeatherMap API key in config.py."
        elif cur_resp.status_code == 404:
            error = f"City '{city}' not found. Please try another name (e.g. Pune, Nagpur, Solapur)."
        else:
            error = "Weather service is temporarily unavailable. Please try again in a few minutes."

        # --- 5-day forecast ---
        if current_weather:
            fc_url  = f"https://api.openweathermap.org/data/2.5/forecast?q={city}&appid={api_key}&units=metric&cnt=40"
            fc_resp = requests.get(fc_url, timeout=6)
            if fc_resp.status_code == 200:
                raw   = fc_resp.json().get("list", [])
                seen  = []
                for item in raw:
                    date = item["dt_txt"].split(" ")[0]
                    if date not in seen and len(seen) < 5:
                        seen.append(date)
                        item["icon_emoji"]   = get_weather_icon(
                            item.get("weather", [{}])[0].get("main", ""))
                        item["rain_chance"]  = int(item.get("pop", 0) * 100)
                        forecast_data.append(item)

    except requests.exceptions.ConnectionError:
        error = "No internet connection. Please check your network."
    except requests.exceptions.Timeout:
        error = "Weather request timed out. Please try again."
    except Exception as e:
        error = f"Unexpected error: {str(e)}"

    farming_advice = get_farming_advice(current_weather)

    # FIX: previously `api_key=api_key` was passed into the template
    # context. That put the real OpenWeatherMap key into the HTML sent
    # to the farmer's browser -- visible to anyone via "View Page Source",
    # letting them copy and reuse (or exhaust) your key. The template
    # doesn't need the raw key: any client-side refresh should call your
    # own /farmer/weather/api endpoint instead, which already keeps the
    # key server-side.
    return render_template(
        "farmer/weather.html",
        current_weather=current_weather,
        forecast=forecast_data,
        farming_advice=farming_advice,
        city=city,
        error=error,
        last_updated=last_updated,
    )


@weather_bp.route("/weather/api")
def weather_api():
    """Flutter-ready JSON endpoint. GET /farmer/weather/api?city=Pune
    Also used by the Crop Recommendation page to auto-fill
    temperature / humidity / rainfall fields."""
    city    = request.args.get("city", "Pune")
    api_key = current_app.config.get("WEATHER_API_KEY", "")
    try:
        url  = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={api_key}&units=metric"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            d = resp.json()
            return jsonify({
                "success": True, "city": city,
                "temperature": d["main"]["temp"],
                "feels_like":  d["main"]["feels_like"],
                "humidity":    d["main"]["humidity"],
                "pressure":    d["main"]["pressure"],
                "wind_speed":  d["wind"]["speed"],
                "description": d["weather"][0]["description"],
                "visibility":  d.get("visibility", 0),
                # NEW: rainfall in mm over the last 1 hour (0 if dry).
                # Used by farmer/recommend.html to auto-fill the
                # "Rainfall (mm)" field on the crop recommendation form.
                "rainfall": d.get("rain", {}).get("1h", 0),
                "sunrise": unix_to_time(d.get("sys",{}).get("sunrise",0), d.get("timezone",0)),
                "sunset":  unix_to_time(d.get("sys",{}).get("sunset",0),  d.get("timezone",0)),
                "advice":  get_farming_advice(d),
            })
        return jsonify({"success": False, "error": "City not found"}), 404
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

@weather_bp.route("/weather/api/by-coords")
def weather_api_by_coords():
    """
    GPS-based JSON endpoint. GET /farmer/weather/api/by-coords?lat=..&lon=..
    Used by the Crop Recommendation page to auto-fill weather using the
    farmer's actual live location instead of their saved profile district.
    """
    lat = request.args.get("lat")
    lon = request.args.get("lon")
    api_key = current_app.config.get("WEATHER_API_KEY", "")

    if not lat or not lon:
        return jsonify({"success": False, "error": "Missing coordinates"}), 400

    try:
        url = f"https://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={api_key}&units=metric"
        resp = requests.get(url, timeout=10)

        if resp.status_code == 200:
            d = resp.json()
            return jsonify({
                "success": True,
                "city": d.get("name", "Your Location"),
                "temperature": d["main"]["temp"],
                "feels_like": d["main"]["feels_like"],
                "humidity": d["main"]["humidity"],
                "pressure": d["main"]["pressure"],
                "wind_speed": d["wind"]["speed"],
                "description": d["weather"][0]["description"],
                "visibility": d.get("visibility", 0),
                "rainfall": d.get("rain", {}).get("1h", 0),
                "sunrise": unix_to_time(d.get("sys", {}).get("sunrise", 0), d.get("timezone", 0)),
                "sunset":  unix_to_time(d.get("sys", {}).get("sunset", 0),  d.get("timezone", 0)),
                "advice":  get_farming_advice(d),
            })
        return jsonify({"success": False, "error": "Could not read weather for this location"}), 404

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500