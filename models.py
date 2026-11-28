"""
models.py
SQLAlchemy ORM models -> maps to PostgreSQL tables:
Admin, Farmer, Crop, Recommendation, Feedback, Notification,
CropCalendarTask, GovernmentScheme, YieldPrediction.
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class Farmer(UserMixin, db.Model):
    __tablename__ = "farmers"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    phone = db.Column(db.String(20), unique=True)
    village = db.Column(db.String(120))
    district = db.Column(db.String(120))
    state = db.Column(db.String(120))
    password_hash = db.Column(db.String(255), nullable=False)
    is_active_account = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # NEW: set once a farmer messages your Telegram bot and you link
    # their chat_id (see utils/telegram_service.py). Leave nullable --
    # farmers without it just don't get Telegram alerts, email still works.
    telegram_chat_id = db.Column(db.String(50), nullable=True)

    recommendations = db.relationship(
        "Recommendation",
        backref="farmer",
        lazy=True,
        cascade="all, delete-orphan"
    )

    feedbacks = db.relationship(
        "Feedback",
        backref="farmer",
        lazy=True,
        cascade="all, delete-orphan"
    )

    calendar_tasks = db.relationship(
        "CropCalendarTask",
        backref="farmer",
        lazy=True,
        cascade="all, delete-orphan"
    )

    disease_detections = db.relationship(
        "DiseaseDetection",
        backref="farmer",
        lazy=True,
        cascade="all, delete-orphan"
    )

    # NEW: one farmer can have many saved yield predictions (manual mode,
    # AI photo mode, and API calls all write here). See routes/yield_pred.py.
    yield_predictions = db.relationship(
        "YieldPrediction",
        backref="farmer",
        lazy=True,
        cascade="all, delete-orphan"
    )

    # NEW: one farmer can have many saved fertilizer recommendation rows.
    # See routes/fertilizer.py.
    fertilizer_recommendations = db.relationship(
        "FertilizerRecommendation",
        backref="farmer",
        lazy=True,
        cascade="all, delete-orphan"
    )

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def get_id(self):
        return f"farmer-{self.id}"


class Admin(UserMixin, db.Model):
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)

    def get_id(self):
        return f"admin-{self.id}"


class Crop(db.Model):
    __tablename__ = "crops"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), unique=True, nullable=False)
    season = db.Column(db.String(80))
    avg_yield = db.Column(db.String(80))
    water_requirement = db.Column(db.String(40))
    market_demand = db.Column(db.String(40))


class Recommendation(db.Model):
    __tablename__ = "recommendations"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)

    nitrogen = db.Column(db.Float, nullable=False)
    phosphorus = db.Column(db.Float, nullable=False)
    potassium = db.Column(db.Float, nullable=False)
    temperature = db.Column(db.Float, nullable=False)
    humidity = db.Column(db.Float, nullable=False)
    rainfall = db.Column(db.Float, nullable=False)
    ph = db.Column(db.Float, nullable=False)

    recommended_crop = db.Column(db.String(80), nullable=False)
    confidence_score = db.Column(db.Float, nullable=False)
    season = db.Column(db.String(80))
    expected_yield = db.Column(db.String(80))
    market_demand = db.Column(db.String(40))
    water_requirement = db.Column(db.String(40))
    profit_estimate = db.Column(db.String(80))
    reason = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class DiseaseDetection(db.Model):
    __tablename__ = "disease_detections"

    id = db.Column(db.Integer, primary_key=True)

    farmer_id = db.Column(
        db.Integer,
        db.ForeignKey("farmers.id"),
        nullable=False
    )

    crop_name = db.Column(
        db.String(80),
        nullable=False
    )

    image_path = db.Column(
        db.String(300),
        nullable=False
    )

    detected_disease = db.Column(
        db.String(150),
        nullable=False
    )

    confidence_score = db.Column(
        db.Float,
        nullable=False
    )

    treatment_recommendation = db.Column(
        db.Text
    )

    severity = db.Column(
        db.String(20)
    )

    created_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# NEW: one row per yield prediction (manual mode, AI photo mode, and the
# JSON API all save here). See routes/yield_pred.py -> _save_yield_prediction().
class YieldPrediction(db.Model):
    __tablename__ = "yield_predictions"

    id = db.Column(db.Integer, primary_key=True)

    farmer_id = db.Column(
        db.Integer,
        db.ForeignKey("farmers.id"),
        nullable=False,
        index=True
    )

    crop_name = db.Column(db.String(80), nullable=False)

    # Not currently collected by the yield form -- nullable until/unless
    # an "area in acres" field is added to the UI.
    area_acres = db.Column(db.Float, nullable=True)

    season = db.Column(db.String(80))
    state = db.Column(db.String(120))

    # Not currently collected by the yield form -- nullable for now.
    district = db.Column(db.String(120))

    predicted_yield = db.Column(db.Float, nullable=False)
    yield_unit = db.Column(db.String(40))

    # Stored as the quality_score (0-100) from the quality adjustment
    # layer, expressed as a 0-1 confidence value.
    confidence_score = db.Column(db.Float)

    notes = db.Column(db.Text)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


# NEW: one row per fertilizer application recommended (one crop lookup
# produces several rows -- one per stage/fertilizer in that crop's
# schedule). See routes/fertilizer.py -> _save_fertilizer_recommendations().
class FertilizerRecommendation(db.Model):
    __tablename__ = "fertilizer_recommendations"

    id = db.Column(db.Integer, primary_key=True)

    farmer_id = db.Column(
        db.Integer,
        db.ForeignKey("farmers.id"),
        nullable=False,
        index=True
    )

    crop_name = db.Column(db.String(80), nullable=False)

    # Not currently collected by the fertilizer form -- nullable until/unless
    # a soil-type field is added to the UI.
    soil_type = db.Column(db.String(40), nullable=True)

    nitrogen = db.Column(db.Float)
    phosphorus = db.Column(db.Float)
    potassium = db.Column(db.Float)

    recommended_fertilizer = db.Column(db.String(150), nullable=False)
    dosage = db.Column(db.String(100))
    application_stage = db.Column(db.String(100))
    notes = db.Column(db.Text)
    match_score = db.Column(db.Float, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class Feedback(db.Model):
    __tablename__ = "feedbacks"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False)
    message = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, default=5)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Notification(db.Model):
    """
    UPDATED. A notification has EITHER farmer_id OR admin_id set,
    never both. Farmer-facing alerts (weather, fertilizer, calendar,
    disease, scheme, admin_broadcast) use farmer_id. Admin-facing
    alerts (new_registration, feedback, low_confidence_ai) use admin_id.
    """
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)

    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=True, index=True)
    admin_id = db.Column(db.Integer, db.ForeignKey("admins.id"), nullable=True, index=True)

    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)

    # NEW: cached translations, filled lazily by utils/notification_i18n.py
    # the first time a farmer views the notification in Hindi / Marathi.
    # `title` / `message` above always keep the original text.
    title_hi = db.Column(db.String(400), nullable=True)
    message_hi = db.Column(db.Text, nullable=True)
    title_mr = db.Column(db.String(400), nullable=True)
    message_mr = db.Column(db.Text, nullable=True)

    # farmer-facing: 'weather' | 'fertilizer' | 'calendar' | 'disease' | 'scheme' | 'admin_broadcast' | 'system'
    # admin-facing:  'new_registration' | 'feedback' | 'low_confidence_ai' | 'system'
    type = db.Column(db.String(30), nullable=False, default="system")

    # 'low' | 'normal' | 'high' | 'urgent' -- only high/urgent trigger email/Telegram
    priority = db.Column(db.String(10), nullable=False, default="normal")

    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)

    # optional deep link, e.g. "/farmer/fertilizer"
    action_url = db.Column(db.String(300), nullable=True)

    # whether an email/Telegram alert was actually sent for this notification
    alert_sent = db.Column(db.Boolean, default=False, nullable=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    farmer = db.relationship("Farmer", backref="notifications")
    admin = db.relationship("Admin", backref="notifications")

    def to_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "message": self.message,
            "type": self.type,
            "priority": self.priority,
            "is_read": self.is_read,
            "action_url": self.action_url,
            "created_at": self.created_at.strftime("%d %b, %I:%M %p"),
        }


class CropCalendarTask(db.Model):
    """
    NEW. One row = one scheduled task for one farmer's crop cycle.
    scheduler.py scans this daily for tasks due 'today' and fires a
    reminder notification for each.
    """
    __tablename__ = "crop_calendar_tasks"

    id = db.Column(db.Integer, primary_key=True)
    farmer_id = db.Column(db.Integer, db.ForeignKey("farmers.id"), nullable=False, index=True)
    crop_name = db.Column(db.String(100), nullable=False)

    # 'sowing' | 'irrigation' | 'fertilizer_stage' | 'pest_check' | 'harvest'
    task_type = db.Column(db.String(30), nullable=False)

    due_date = db.Column(db.Date, nullable=False, index=True)
    description = db.Column(db.String(300), nullable=False)

    is_completed = db.Column(db.Boolean, default=False)
    reminder_sent = db.Column(db.Boolean, default=False)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class GovernmentScheme(db.Model):
    __tablename__ = "government_schemes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    link = db.Column(db.String(255))

    # NEW: scheme validity window, shown to farmers and used to compute
    # Active / Upcoming / Expired status on the farmer-facing page.
    # Both nullable -- an admin can leave either blank (e.g. an
    # open-ended scheme with no end_date).
    start_date = db.Column(db.Date, nullable=True)
    end_date = db.Column(db.Date, nullable=True)

    created_at = db.Column(db.DateTime, default=datetime.utcnow)