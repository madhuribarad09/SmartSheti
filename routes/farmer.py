"""
routes/farmer.py
Farmer-side routes:
dashboard, AI crop recommendation, yield prediction,
soil scan, history, profile, schemes, feedback.
"""

import base64
import json
import io
from datetime import datetime
from xml.sax.saxutils import escape

import joblib
import numpy as np
from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    current_app,
    jsonify,
    send_file,
)
from flask_login import login_required, current_user
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

from models import (
    db,
    Crop,
    Recommendation,
    Feedback,
    Notification,
    GovernmentScheme,
    DiseaseDetection,
    YieldPrediction,
    FertilizerRecommendation,
)
from ml.crop_info import get_crop_info
from itertools import groupby


farmer_bp = Blueprint("farmer", __name__, url_prefix="/farmer")


# ============================================================
# MODEL CACHES
# ============================================================

_model_cache = {}
_yield_model_cache = {}


# ============================================================
# CROP RECOMMENDATION MODEL
# ============================================================

def _load_ml_artifacts():
    """
    Lazily load and cache the crop recommendation model,
    scaler and label encoder.
    """

    if not _model_cache:

        _model_cache["model"] = joblib.load(
            current_app.config["ML_MODEL_PATH"]
        )

        _model_cache["scaler"] = joblib.load(
            current_app.config["ML_SCALER_PATH"]
        )

        _model_cache["encoder"] = joblib.load(
            current_app.config["ML_ENCODER_PATH"]
        )

    return (
        _model_cache["model"],
        _model_cache["scaler"],
        _model_cache["encoder"],
    )


# ============================================================
# YIELD PREDICTION MODEL
# ============================================================

def _load_yield_artifacts():
    """
    Load and cache the real-data yield prediction model.

    yield_encoder.pkl contains:
        - crop_encoder
        - area_encoder
    """

    if not _yield_model_cache:

        _yield_model_cache["model"] = joblib.load(
            current_app.config["YIELD_MODEL_PATH"]
        )

        _yield_model_cache["scaler"] = joblib.load(
            current_app.config["YIELD_SCALER_PATH"]
        )

        _yield_model_cache["encoder"] = joblib.load(
            current_app.config["YIELD_ENCODER_PATH"]
        )

    return (
        _yield_model_cache["model"],
        _yield_model_cache["scaler"],
        _yield_model_cache["encoder"],
    )


# ============================================================
# FARMER ACCESS CONTROL
# ============================================================

def _require_farmer():
    """
    Farmer model has 'village'.
    Admin model does not.
    """

    return hasattr(current_user, "village")


@farmer_bp.before_request
@login_required
def restrict_to_farmers():

    if not _require_farmer():

        flash(
            "Please log in as a farmer to access this page.",
            "error"
        )

        return redirect(url_for("auth.farmer_login"))


# ============================================================
# SOIL PHOTO ANALYSIS
# ============================================================

SOIL_PROMPT = """
You are an agricultural soil scientist helping Indian farmers get a rough idea of
their soil's nutrient profile from a photo, when they have no lab test available.

Look at this soil image and estimate values from visible color, texture, moisture,
cracking, and organic matter. This is an APPROXIMATE VISUAL ESTIMATE ONLY — make
that clear, it is NOT a substitute for a real lab soil test.

Respond in this EXACT JSON format (no other text, no markdown):
{
  "nitrogen": <estimated N in kg/ha, number>,
  "phosphorus": <estimated P in kg/ha, number>,
  "potassium": <estimated K in kg/ha, number>,
  "ph": <estimated pH, number between 3 and 10>,
  "soil_type": "e.g. Black cotton soil / Red soil / Alluvial / Sandy / Loamy",
  "observations": "Brief description: color, texture, moisture, organic matter",
  "confidence_note": "Explain this is only a rough visual estimate and a lab soil test is recommended for accuracy"
}

Base estimates on typical ranges for the soil type you identify. Do not give extreme values.
"""


def validate_and_resize_soil_image(
    file_data: bytes,
    max_dim: int = 1024
) -> tuple:

    """
    Validate image format and resize if too large.

    Returns:
        processed_bytes,
        mime_type,
        error_message
    """

    try:

        img = Image.open(io.BytesIO(file_data))

        if img.mode != "RGB":
            img = img.convert("RGB")

        if img.width > max_dim or img.height > max_dim:

            img.thumbnail(
                (max_dim, max_dim),
                Image.LANCZOS
            )

        output = io.BytesIO()

        img.save(
            output,
            format="JPEG",
            quality=85
        )

        output.seek(0)

        return (
            output.read(),
            "image/jpeg",
            None
        )

    except Exception as e:

        return (
            None,
            None,
            f"Invalid image file: {str(e)}"
        )


def analyze_soil_with_groq(
    image_data: bytes,
    mime_type: str
) -> dict:

    """
    Use Groq Vision API to estimate soil N/P/K/pH.
    """

    from groq import Groq

    api_key = current_app.config.get(
        "GROQ_API_KEY",
        ""
    )

    if not api_key:

        return {
            "error":
            "GROQ_API_KEY not configured in config.py"
        }

    try:

        client = Groq(
            api_key=api_key
        )

        image_b64 = base64.b64encode(
            image_data
        ).decode("utf-8")

        data_url = (
            f"data:{mime_type};base64,{image_b64}"
        )

        response = client.chat.completions.create(

            model="qwen/qwen3.6-27b",

            reasoning_effort="none",

            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": SOIL_PROMPT
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": data_url
                            }
                        }
                    ]
                }
            ],

            max_tokens=800,

            temperature=0.3
        )

        text = (
            response
            .choices[0]
            .message
            .content
            .strip()
        )

        if text.startswith("```"):

            text = text.split("```")[1]

            if text.startswith("json"):
                text = text[4:]

        return json.loads(
            text.strip()
        )

    except Exception as e:

        return {
            "error":
            f"Soil analysis failed: {str(e)}"
        }


# ============================================================
# SOIL SCAN ROUTE
# ============================================================

@farmer_bp.route(
    "/recommend/soil-scan",
    methods=["POST"]
)
def soil_scan():

    """
    AJAX endpoint used by farmer/recommend.html.
    """

    file = request.files.get(
        "soil_image"
    )

    if not file or file.filename == "":

        return jsonify({
            "success": False,
            "error":
                "Please upload a soil photo."
        }), 400

    allowed_ext = {
        "jpg",
        "jpeg",
        "png",
        "webp"
    }

    ext = (
        file.filename
        .rsplit(".", 1)[-1]
        .lower()
    )

    if ext not in allowed_ext:

        return jsonify({
            "success": False,
            "error":
                "Invalid file type. Please upload JPG, PNG, or WEBP."
        }), 400

    file_data = file.read()

    if len(file_data) > 10 * 1024 * 1024:

        return jsonify({
            "success": False,
            "error":
                "File too large. Please upload an image smaller than 10MB."
        }), 400

    (
        processed,
        mime_type,
        img_error
    ) = validate_and_resize_soil_image(
        file_data
    )

    if img_error:

        return jsonify({
            "success": False,
            "error": img_error
        }), 400

    result = analyze_soil_with_groq(
        processed,
        mime_type
    )

    if "error" in result:

        return jsonify({
            "success": False,
            "error": result["error"]
        }), 500

    return jsonify({
        "success": True,
        "result": result
    })


# ============================================================
# DASHBOARD
# ============================================================

@farmer_bp.route("/dashboard")
def dashboard():

    recent = (
        Recommendation.query
        .filter_by(
            farmer_id=current_user.id
        )
        .order_by(
            Recommendation.created_at.desc()
        )
        .limit(5)
        .all()
    )

    notifications = (
        Notification.query
        .filter_by(
            farmer_id=current_user.id
        )
        .order_by(
            Notification.created_at.desc()
        )
        .limit(5)
        .all()
    )

    total_recs = (
        Recommendation.query
        .filter_by(
            farmer_id=current_user.id
        )
        .count()
    )

    return render_template(
        "farmer/dashboard.html",
        recent=recent,
        notifications=notifications,
        total_recs=total_recs
    )


# ============================================================
# CROP RECOMMENDATION
# ============================================================

@farmer_bp.route(
    "/recommend",
    methods=["GET", "POST"]
)
def recommend():

    result = None

    weather_city = (
        current_user.district
        or "Pune"
    )

    if request.method == "POST":

        try:

            n = float(
                request.form["nitrogen"]
            )

            p = float(
                request.form["phosphorus"]
            )

            k = float(
                request.form["potassium"]
            )

            temperature = float(
                request.form["temperature"]
            )

            humidity = float(
                request.form["humidity"]
            )

            rainfall = float(
                request.form["rainfall"]
            )

            ph = float(
                request.form["ph"]
            )

        except (KeyError, ValueError):

            flash(
                "Please enter valid numeric values for all fields.",
                "error"
            )

            return render_template(
                "farmer/recommend.html",
                result=None,
                weather_city=weather_city
            )

        if (
            n < 0
            or p < 0
            or k < 0
            or temperature < -20
            or temperature > 60
            or humidity < 0
            or humidity > 100
            or rainfall < 0
            or ph < 0
            or ph > 14
        ):

            flash(
                "Please enter valid agricultural values.",
                "error"
            )

            return render_template(
                "farmer/recommend.html",
                result=None,
                weather_city=weather_city
            )

        try:

            model, scaler, encoder = (
                _load_ml_artifacts()
            )

            features = np.array([
                [
                    n,
                    p,
                    k,
                    temperature,
                    humidity,
                    rainfall,
                    ph
                ]
            ])

            features_scaled = (
                scaler.transform(features)
            )

            pred_idx = model.predict(
                features_scaled
            )[0]

            crop_name = (
                encoder
                .inverse_transform(
                    [pred_idx]
                )[0]
            )

            proba = model.predict_proba(
                features_scaled
            )[0]

            confidence = round(
                float(np.max(proba)) * 100,
                2
            )

            info = get_crop_info(
                crop_name
            )

        except Exception as e:

            current_app.logger.error(
                f"Prediction Error: {e}"
            )

            flash(
                "Unable to generate crop recommendation. Please try again later.",
                "error"
            )

            return render_template(
                "farmer/recommend.html",
                result=None,
                weather_city=weather_city
            )

        rec = Recommendation(

            farmer_id=current_user.id,

            nitrogen=n,

            phosphorus=p,

            potassium=k,

            temperature=temperature,

            humidity=humidity,

            rainfall=rainfall,

            ph=ph,

            recommended_crop=crop_name.title(),

            confidence_score=confidence,

            season=info["season"],

            expected_yield=info["yield_"],

            market_demand=info["demand"],

            water_requirement=info["water"],

            profit_estimate=info["profit"],

            reason=info["reason"],
        )

        db.session.add(rec)

        db.session.commit()

        result = {

            "crop":
                crop_name.title(),

            "confidence":
                confidence,

            "season":
                info["season"],

            "yield_":
                info["yield_"],

            "demand":
                info["demand"],

            "water":
                info["water"],

            "profit":
                info["profit"],

            "reason":
                info["reason"],
        }

    return render_template(
        "farmer/recommend.html",
        result=result,
        weather_city=weather_city
    )


# ============================================================
# YIELD PREDICTION
# ============================================================

@farmer_bp.route(
    "/yield-prediction",
    methods=["GET", "POST"]
)
def yield_prediction():

    result = None

    if request.method == "POST":

        # ----------------------------------------------------
        # READ INPUTS
        # ----------------------------------------------------

        crop = request.form.get(
            "crop",
            ""
        ).strip().lower()

        area = request.form.get(
            "area",
            ""
        ).strip()

        try:

            year = int(
                request.form["year"]
            )

            rainfall = float(
                request.form["rainfall"]
            )

            temperature = float(
                request.form["temperature"]
            )

            pesticides = float(
                request.form["pesticides"]
            )

        except (KeyError, ValueError):

            flash(
                "Please enter valid values for all fields.",
                "error"
            )

            return render_template(
                "farmer/yield_prediction.html",
                result=None
            )

        # ----------------------------------------------------
        # VALIDATE INPUTS
        # ----------------------------------------------------

        if not crop:

            flash(
                "Please select a crop.",
                "error"
            )

            return render_template(
                "farmer/yield_prediction.html",
                result=None
            )

        if not area:

            flash(
                "Please enter an area.",
                "error"
            )

            return render_template(
                "farmer/yield_prediction.html",
                result=None
            )

        if year < 1990 or year > 2030:

            flash(
                "Please enter a valid year.",
                "error"
            )

            return render_template(
                "farmer/yield_prediction.html",
                result=None
            )

        if rainfall < 0:

            flash(
                "Rainfall cannot be negative.",
                "error"
            )

            return render_template(
                "farmer/yield_prediction.html",
                result=None
            )

        if temperature < -20 or temperature > 60:

            flash(
                "Please enter a valid temperature.",
                "error"
            )

            return render_template(
                "farmer/yield_prediction.html",
                result=None
            )

        if pesticides < 0:

            flash(
                "Pesticide usage cannot be negative.",
                "error"
            )

            return render_template(
                "farmer/yield_prediction.html",
                result=None
            )

        # ----------------------------------------------------
        # LOAD MODEL
        # ----------------------------------------------------

        try:

            (
                model,
                scaler,
                encoder
            ) = _load_yield_artifacts()

            crop_encoder = (
                encoder["crop_encoder"]
            )

            area_encoder = (
                encoder["area_encoder"]
            )

            # ------------------------------------------------
            # CHECK WHETHER CROP EXISTS
            # ------------------------------------------------

            if crop not in (
                crop_encoder.classes_
            ):

                available_crops = ", ".join(
                    crop_encoder.classes_
                )

                flash(
                    f"Crop '{crop}' is not available in the trained dataset. "
                    f"Available crops: {available_crops}",
                    "error"
                )

                return render_template(
                    "farmer/yield_prediction.html",
                    result=None
                )

            # ------------------------------------------------
            # CHECK WHETHER AREA EXISTS
            # ------------------------------------------------

            if area not in (
                area_encoder.classes_
            ):

                # Try matching case-insensitively
                area_match = None

                for known_area in area_encoder.classes_:

                    if (
                        str(known_area).lower()
                        == area.lower()
                    ):
                        area_match = known_area
                        break

                if area_match is None:

                    flash(
                        f"Area '{area}' is not available in the trained dataset.",
                        "error"
                    )

                    return render_template(
                        "farmer/yield_prediction.html",
                        result=None
                    )

                area = area_match

            # ------------------------------------------------
            # ENCODE CROP
            # ------------------------------------------------

            crop_encoded = (
                crop_encoder
                .transform([crop])[0]
            )

            # ------------------------------------------------
            # ENCODE AREA
            # ------------------------------------------------

            area_encoded = (
                area_encoder
                .transform([area])[0]
            )

            # ------------------------------------------------
            # CREATE FEATURES
            #
            # EXACT ORDER USED DURING TRAINING:
            #
            # 1. crop_encoded
            # 2. area_encoded
            # 3. Year
            # 4. rainfall
            # 5. temperature
            # 6. pesticides
            # ------------------------------------------------

            features = np.array([
                [
                    crop_encoded,
                    area_encoded,
                    year,
                    rainfall,
                    temperature,
                    pesticides
                ]
            ])

            # ------------------------------------------------
            # SCALE FEATURES
            # ------------------------------------------------

            features_scaled = (
                scaler.transform(features)
            )

            # ------------------------------------------------
            # PREDICT
            # ------------------------------------------------

            prediction = model.predict(
                features_scaled
            )[0]

            prediction = max(
                0,
                float(prediction)
            )

            # ------------------------------------------------
            # RESULT
            # ------------------------------------------------

            result = {

                "crop":
                    crop.title(),

                "area":
                    area,

                "year":
                    year,

                "rainfall":
                    rainfall,

                "temperature":
                    temperature,

                "pesticides":
                    pesticides,

                "yield_quintals_acre":
                    round(
                        prediction,
                        2
                    )
            }

        except Exception as e:

            current_app.logger.exception(
                "Yield prediction error"
            )

            flash(
                "Unable to predict crop yield. "
                "Please check the entered values and try again.",
                "error"
            )

            return render_template(
                "farmer/yield_prediction.html",
                result=None
            )

    return render_template(
        "farmer/yield_prediction.html",
        result=result
    )


# ============================================================
# HISTORY
# ============================================================

HISTORY_MODELS = {
    "Crop Recommendation": Recommendation,
    "Disease Detection": DiseaseDetection,
    "Yield Prediction": YieldPrediction,
    "Fertilizer": FertilizerRecommendation,
}


def _collect_history_entries(type_filter=None):
    entries = []

    # ---- Crop Recommendation ----
    if not type_filter or type_filter == "Crop Recommendation":
        for r in Recommendation.query.filter_by(farmer_id=current_user.id).all():
            entries.append({
                "type": "Crop Recommendation",
                "icon": "🌱",
                "ids": [r.id],
                "title": r.recommended_crop,
                "confidence": r.confidence_score,
                "detail": r.season,
                "extra": r.profit_estimate,
                "date": r.created_at,
            })

    # ---- Disease Detection ----
    if not type_filter or type_filter == "Disease Detection":
        for d in DiseaseDetection.query.filter_by(farmer_id=current_user.id).all():
            severity = d.severity if d.severity and d.severity != "None" else "Healthy"
            entries.append({
                "type": "Disease Detection",
                "icon": "🍃",
                "ids": [d.id],
                "title": d.detected_disease,
                "confidence": d.confidence_score,
                "detail": d.crop_name,
                "extra": severity,
                "date": d.created_at,
            })

    # ---- Yield Prediction ----
    if not type_filter or type_filter == "Yield Prediction":
        for y in YieldPrediction.query.filter_by(farmer_id=current_user.id).all():
            entries.append({
                "type": "Yield Prediction",
                "icon": "📈",
                "ids": [y.id],
                "title": y.crop_name,
                "confidence": round(y.confidence_score * 100, 2) if y.confidence_score else None,
                "detail": f"{y.predicted_yield} {y.yield_unit or ''}".strip(),
                "extra": y.season,
                "date": y.created_at,
            })

    # ---- Fertilizer (multi-row submissions grouped into one entry) ----
    if not type_filter or type_filter == "Fertilizer":
        ferts = (
            FertilizerRecommendation.query
            .filter_by(farmer_id=current_user.id)
            .order_by(FertilizerRecommendation.crop_name,
                      FertilizerRecommendation.created_at)
            .all()
        )

        def _group_key(f):
            return (f.crop_name, f.created_at.strftime("%Y-%m-%d %H:%M"))

        for (crop_name, _), group in groupby(sorted(ferts, key=_group_key), key=_group_key):
            group = list(group)
            names = ", ".join(sorted(set(
                g.recommended_fertilizer for g in group if g.recommended_fertilizer
            )))
            entries.append({
                "type": "Fertilizer",
                "icon": "💊",
                "ids": [g.id for g in group],
                "title": crop_name.title() if crop_name else "Unknown",
                "confidence": group[0].match_score,
                "detail": names,
                "extra": f"{len(group)} item(s) recommended",
                "date": group[0].created_at,
            })

    entries.sort(key=lambda e: e["date"], reverse=True)
    return entries


@farmer_bp.route("/history")
def history():
    return render_template(
        "farmer/history.html",
        entries=_collect_history_entries()
    )


# ---------- DELETE ONE ENTRY ----------
@farmer_bp.route("/history/delete", methods=["POST"])
def delete_history_entry():
    data = request.get_json(silent=True) or {}
    model = HISTORY_MODELS.get(data.get("type"))
    ids = [i for i in data.get("ids", []) if isinstance(i, int)]

    if not model or not ids:
        return jsonify(success=False, error="Invalid request"), 400

    (model.query
          .filter(model.id.in_(ids), model.farmer_id == current_user.id)
          .delete(synchronize_session=False))
    db.session.commit()
    return jsonify(success=True)


# ---------- CLEAR ALL (or one type) ----------
@farmer_bp.route("/history/clear", methods=["POST"])
def clear_history():
    type_filter = (request.get_json(silent=True) or {}).get("type")

    if type_filter and type_filter != "All":
        models = [HISTORY_MODELS[type_filter]] if type_filter in HISTORY_MODELS else []
    else:
        models = list(HISTORY_MODELS.values())

    for model in models:
        model.query.filter_by(farmer_id=current_user.id).delete(synchronize_session=False)
    db.session.commit()
    return jsonify(success=True)


# ---------- DOWNLOAD PDF ----------
def _pdf_font():
    """Use Arial if available so the rupee symbol renders; else fall back."""
    for path in (r"C:\Windows\Fonts\arial.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            pdfmetrics.registerFont(TTFont("HistFont", path))
            return "HistFont", True
        except Exception:
            continue
    return "Helvetica", False


@farmer_bp.route("/history/pdf")
def download_history_pdf():
    type_filter = request.args.get("type")
    if type_filter == "All":
        type_filter = None
    entries = _collect_history_entries(type_filter)

    font, has_unicode = _pdf_font()

    def clean(text):
        text = str(text) if text not in (None, "") else "-"
        if not has_unicode:
            text = text.replace("₹", "Rs.")
        return escape(text)

    styles = getSampleStyleSheet()
    title_style = styles["Title"]
    title_style.fontName = font
    cell = styles["BodyText"]
    cell.fontName = font
    cell.fontSize = 8
    cell.leading = 10

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4),
                            leftMargin=30, rightMargin=30,
                            topMargin=30, bottomMargin=30)

    elements = [
        Paragraph("SmartSheti AI - Recommendation History", title_style),
        Paragraph(
            f"Farmer: {clean(current_user.full_name)} &nbsp;|&nbsp; "
            f"Generated on {datetime.now():%d %b %Y, %I:%M %p}", cell),
        Spacer(1, 12),
    ]

    data = [["#", "Type", "Crop / Result", "Details", "Confidence", "Date"]]
    for i, e in enumerate(entries, 1):
        details = " - ".join(x for x in (str(e["detail"] or ""), str(e["extra"] or "")) if x)
        if e["confidence"] is not None:
         conf = f"{e['confidence']}%"
        elif e["type"] == "Fertilizer":
         conf = "Rule-based"
        else:
         conf = "-"
        data.append([
            str(i),
            Paragraph(clean(e["type"]), cell),
            Paragraph(clean(e["title"]), cell),
            Paragraph(clean(details), cell),
            conf,
            e["date"].strftime("%d %b %Y"),
        ])

    if len(data) == 1:
        data.append(["", "", "No history found", "", "", ""])

    table = Table(data, colWidths=[28, 100, 120, 330, 65, 75], repeatRows=1)
    table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1b6b2f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f8f2")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(table)
    doc.build(elements)
    buffer.seek(0)

    return send_file(buffer, as_attachment=True,
                     download_name="smartsheti_history.pdf",
                     mimetype="application/pdf")


# ============================================================
# PROFILE
# ============================================================

@farmer_bp.route(
    "/profile",
    methods=["GET", "POST"]
)
def profile():

    if request.method == "POST":

        full_name = (
            request.form
            .get(
                "full_name",
                ""
            )
            .strip()
        )

        if not full_name:

            flash(
                "Full name cannot be empty.",
                "error"
            )

            return redirect(
                url_for(
                    "farmer.profile"
                )
            )

        current_user.full_name = (
            full_name
        )

        current_user.phone = (
            request.form
            .get(
                "phone",
                ""
            )
            .strip()
        )

        current_user.village = (
            request.form
            .get(
                "village",
                ""
            )
            .strip()
        )

        current_user.district = (
            request.form
            .get(
                "district",
                ""
            )
            .strip()
        )

        current_user.state = (
            request.form
            .get(
                "state",
                ""
            )
            .strip()
        )

        db.session.commit()

        flash(
            "Profile updated successfully.",
            "success"
        )

        return redirect(
            url_for(
                "farmer.profile"
            )
        )

    return render_template(
        "farmer/profile.html"
    )


# ============================================================
# GOVERNMENT SCHEMES
# ============================================================

@farmer_bp.route("/schemes")
def schemes():
    from datetime import date

    schemes_list = GovernmentScheme.query.all()

    return render_template(
        "farmer/schemes.html",
        schemes=schemes_list,
        current_date=date.today()
    )
    
    
# ============================================================
# CROP INFO (browse admin-maintained crop reference data)
# ============================================================

@farmer_bp.route("/crop-info")
def crop_info():

    q = request.args.get("q", "").strip()

    query = Crop.query

    if q:
        query = query.filter(Crop.name.ilike(f"%{q}%"))

    crops = query.order_by(Crop.name).all()

    return render_template(
        "farmer/crop_info.html",
        crops=crops,
        q=q
    )




# ============================================================
# FEEDBACK
# ============================================================

@farmer_bp.route(
    "/feedback",
    methods=["GET", "POST"]
)
def feedback():

    if request.method == "POST":

        message = (
            request.form
            .get(
                "message",
                ""
            )
            .strip()
        )

        try:

            rating = int(
                request.form
                .get(
                    "rating",
                    5
                )
            )

        except ValueError:

            rating = 5

        if rating < 1:
            rating = 1

        elif rating > 5:
            rating = 5

        if message and len(message) >= 10:

            fb = Feedback(

                farmer_id=current_user.id,

                message=message,

                rating=rating
            )

            db.session.add(fb)

            db.session.commit()

            flash(
                "Thank you for your feedback!",
                "success"
            )

        else:

            flash(
                "Feedback must contain at least 10 characters.",
                "error"
            )

        return redirect(
            url_for(
                "farmer.feedback"
            )
        )

    my_feedback = (
        Feedback.query
        .filter_by(
            farmer_id=current_user.id
        )
        .order_by(
            Feedback.created_at.desc()
        )
        .all()
    )

    return render_template(
        "farmer/feedback.html",
        my_feedback=my_feedback
    )