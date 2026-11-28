import os
from datetime import datetime
from flask import Flask, render_template, session
from flask_login import LoginManager

from config import DevConfig
from models import db, Farmer, Admin, Notification
from utils.translations import tr_value
from utils.notification_i18n import localize_notes
from utils.page_translate import init_page_translation


def create_app(config_object=DevConfig):
    app = Flask(__name__)
    app.config.from_object(config_object)

    db.init_app(app)

    # Starts the background scheduler (daily calendar reminders at
    # 7 AM + weather alerts every 4 hours). Guarded inside
    # scheduler.py against double-start under the debug reloader.
    from scheduler import start_scheduler
    start_scheduler(app)

    login_manager = LoginManager()
    login_manager.login_view = "auth.farmer_login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            kind, raw_id = user_id.split("-")
            raw_id = int(raw_id)
        except (ValueError, AttributeError):
            return None

        if kind == "farmer":
            return Farmer.query.get(raw_id)

        if kind == "admin":
            return Admin.query.get(raw_id)

        return None

    from routes.main import main_bp
    from routes.auth import auth_bp
    from routes.farmer import farmer_bp
    from routes.admin import admin_bp
    from routes.weather import weather_bp
    from routes.chatbot import chatbot_bp
    from routes.calendar import calendar_bp
    from routes.fertilizer import fertilizer_bp
    from routes.disease import disease_bp
    from routes.yield_pred import yield_bp
    from routes.notifications import notifications_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(farmer_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(weather_bp)
    app.register_blueprint(chatbot_bp)
    app.register_blueprint(calendar_bp)
    app.register_blueprint(fertilizer_bp)
    app.register_blueprint(disease_bp)
    app.register_blueprint(yield_bp)
    app.register_blueprint(notifications_bp)

    @app.errorhandler(404)
    def not_found(e):
        return render_template("404.html"), 404

    @app.context_processor
    def inject_globals():
        from utils.translations import get_all_translations
        from flask_login import current_user

        lang = session.get("lang", "en")
        t = get_all_translations(lang)

        notif_count = 0

        try:
            if current_user.is_authenticated:
                if isinstance(current_user, Farmer):
                    notif_count = Notification.query.filter_by(
                        farmer_id=current_user.id,
                        is_read=False
                    ).count()

                elif isinstance(current_user, Admin):
                    notif_count = Notification.query.filter_by(
                        admin_id=current_user.id,
                        is_read=False
                    ).count()

        except Exception:
            pass

        return {
            "current_year": datetime.now().year,
            "lang": lang,
            "t": t,
            "notifications_count": notif_count,
        }

    # Allow enumerate() in all Jinja templates
    app.jinja_env.globals.update(enumerate=enumerate)

    # Translate dynamic values (crop names, districts, states) in templates:
    #   {{ rec.crop_name | tr(lang) }}
    app.jinja_env.filters["tr"] = tr_value

    # Translate notification title/message on display (cached in the DB):
    #   {% set notifications = localize_notes(notifications, lang) %}
    app.jinja_env.globals["localize_notes"] = localize_notes
    
    
    init_page_translation(app)   

    return app


if __name__ == "__main__":
    app = create_app()
    

    with app.app_context():
        db.create_all()

    app.run(debug=True, host="0.0.0.0", port=5000)