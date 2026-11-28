# ============================================================
# scheduler.py
# Runs daily/periodically inside your Flask app to fire time-based
# reminders that aren't triggered by a farmer action directly:
#   - Crop calendar tasks due today (sowing, irrigation, fertilizer
#     stage, pest check, harvest) -> runs once a day at 7:00 AM
#   - Weather-based alerts (heat, rain, frost, wind) generated from
#     routes/weather.py's get_farming_advice() -> runs every 4 hours
#
# Install:  pip install apscheduler
#
# Wire into app.py (inside your app factory, after db.init_app(app)):
#
#   from scheduler import start_scheduler
#   start_scheduler(app)
#
# NOTE: with `flask run` / debug=True using the reloader, this can
# start twice. Guarded below with the WERKZEUG_RUN_MAIN check, or
# only start the scheduler when running via run.bat / gunicorn in
# production.
# ============================================================

import os
from datetime import date
from apscheduler.schedulers.background import BackgroundScheduler
from models import db, CropCalendarTask, Farmer
from services.notification_service import notify
from utils.weather_alerts import check_weather_for_all_farmers


def check_calendar_reminders(app):
    """Runs once a day. Finds tasks due today that haven't been reminded yet."""
    with app.app_context():
        today = date.today()
        due_tasks = CropCalendarTask.query.filter_by(
            due_date=today, is_completed=False, reminder_sent=False
        ).all()

        task_labels = {
            "sowing": ("Sowing day", "high"),
            "irrigation": ("Irrigation reminder", "high"),
            "fertilizer_stage": ("Fertilizer application due", "high"),
            "pest_check": ("Pest/disease check", "normal"),
            "harvest": ("Harvest window", "high"),
        }

        for task in due_tasks:
            farmer = Farmer.query.get(task.farmer_id)
            if not farmer:
                continue
            title, priority = task_labels.get(task.task_type, ("Farm task reminder", "normal"))
            notify(
                farmer=farmer,
                type_="calendar",
                title=f"{title}: {task.crop_name}",
                message=task.description,
                priority=priority,
                action_url="/farmer/calendar",
            )
            task.reminder_sent = True

        db.session.commit()
        app.logger.info(f"Calendar reminder job: {len(due_tasks)} reminders sent")


def start_scheduler(app):
    # Avoid double-start under the Flask debug reloader
    if app.debug and os.environ.get("WERKZEUG_RUN_MAIN") != "true":
        return

    scheduler = BackgroundScheduler(daemon=True)

    scheduler.add_job(
        func=lambda: check_calendar_reminders(app),
        trigger="cron",
        hour=7,
        minute=0,
        id="daily_calendar_reminders",
        replace_existing=True,
    )

    # NEW: weather alerts (heat/rain/frost/wind) — every 4 hours
    scheduler.add_job(
        func=lambda: check_weather_for_all_farmers(app),
        trigger="interval",
        hours=4,
        id="weather_alert_job",
        replace_existing=True,
    )

    scheduler.start()
    app.logger.info("Notification scheduler started (calendar 7AM daily, weather every 4h)")