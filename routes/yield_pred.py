"""
routes/yield_pred.py
Yield Prediction Module — Manual Mode + AI Photo Mode

NOTE: This uses yield_model.pkl v2 (trained on Indian
state-level crop production data, 1997-2015). Model features
are crop + state(area) + year ONLY. Farm-quality inputs
(soil/irrigation/fertilizer/seed) are NOT seen by the model --
see the quality adjustment layer below for how they're applied.

The yield gauge's min/max are now computed DYNAMICALLY per
request from this request's raw model prediction x the quality
multiplier's own bounds -- not a static per-crop range. This
ties the gauge to what actually varies at runtime (farm quality
inputs), since the real calendar year is clamped to the same
trained ceiling for every farmer today and barely varies.

NOTE (DB SAVE): every successful prediction -- manual mode, AI
photo mode, and the JSON API -- is now saved as a row in
yield_predictions via _save_yield_prediction(). Saving is
best-effort: if it fails, we log it and still show the farmer
their result rather than breaking the page over a persistence
issue.
"""

import joblib
import numpy as np
import os
import base64
import json
import io
from datetime import datetime

from flask import (
    Blueprint,
    render_template,
    request,
    jsonify,
    current_app,
    flash,
    redirect,
    url_for,
)

from flask_login import login_required, current_user
from PIL import Image

from models import db, YieldPrediction


# ============================================================================
# BLUEPRINT
# ============================================================================

yield_bp = Blueprint("yield_pred", __name__, url_prefix="/farmer")

_yield_cache = {}


# ============================================================================
# FARMER ACCESS
# ============================================================================

def _require_farmer():
    return hasattr(current_user, "village")


@yield_bp.before_request
@login_required
def restrict_to_farmers():
    if not _require_farmer():
        flash(
            "Please log in as a farmer to access this page.",
            "error"
        )
        return redirect(url_for("auth.farmer_login"))


# ============================================================================
# SAVE PREDICTION TO DB
# ============================================================================

def _save_yield_prediction(result, area_acres=None, district=None, notes=None):
    """
    Persists a single yield prediction result to the yield_predictions
    table. Called after every successful prediction (manual, AI photo,
    and API modes) so the history actually accumulates in the DB.

    Best-effort: logs and rolls back on failure instead of raising, so a
    DB hiccup never breaks the page for the farmer -- they still see
    their result either way.
    """
    try:
        quality_score = result.get("quality_adjustment", {}).get("quality_score")
        confidence = round(quality_score / 100.0, 4) if quality_score is not None else None

        row = YieldPrediction(
            farmer_id=current_user.id,
            crop_name=result.get("crop_name"),
            area_acres=area_acres,
            season=result.get("season"),
            state=result.get("inputs", {}).get("area"),
            district=district,
            predicted_yield=result.get("predicted_yield"),
            yield_unit=result.get("unit"),
            confidence_score=confidence,
            notes=notes,
        )

        db.session.add(row)
        db.session.commit()

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Failed to save yield prediction to DB")


# ============================================================================
# LOAD YIELD ML ARTIFACTS
# ============================================================================

def _load_yield_models():
    """
    yield_encoder.pkl contains:
        { "crop_encoder": LabelEncoder(), "area_encoder": LabelEncoder() }

    area_encoder now encodes INDIAN STATES (e.g. "Maharashtra"),
    not countries.
    """

    if not _yield_cache:

        base = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )

        ml = os.path.join(base, "ml")

        model_path = os.path.join(ml, "yield_model.pkl")
        scaler_path = os.path.join(ml, "yield_scaler.pkl")
        encoder_path = os.path.join(ml, "yield_encoder.pkl")

        current_app.logger.info(
            f"Loading yield model from: {model_path}"
        )

        _yield_cache["model"] = joblib.load(model_path)
        _yield_cache["scaler"] = joblib.load(scaler_path)
        _yield_cache["encoder"] = joblib.load(encoder_path)

    return (
        _yield_cache["model"],
        _yield_cache["scaler"],
        _yield_cache["encoder"],
    )


# ============================================================================
# TRAINING DATA BOUNDS
# ============================================================================

YEAR_MIN_TRAINED = 1997
YEAR_MAX_TRAINED = 2015

DEFAULT_AREA = "Maharashtra"


# ============================================================================
# QUALITY ADJUSTMENT LAYER
#
# The model's only features are crop, state, year -- it has
# never seen soil_quality / irrigation / fertilizer_use /
# seed_quality. This applies a transparent multiplier on top
# of the raw model output using those farm-level inputs.
#
# IMPORTANT: these two bounds also define the yield gauge's
# min/max dynamically (see predict_yield_from_inputs below),
# so changing them changes both the multiplier range AND what
# "0%" / "100%" mean on the gauge.
# ============================================================================

QUALITY_WEIGHTS = {
    "soil": 0.35,
    "irrigation": 0.25,
    "fertilizer": 0.25,
    "seed": 0.15,
}

QUALITY_MULTIPLIER_MIN = 0.75
QUALITY_MULTIPLIER_MAX = 1.25


def compute_quality_multiplier(sq, ir, fu, se):
    """
    sq: soil quality, 1-10
    ir: irrigation, 0-100
    fu: fertilizer use, 0-100
    se: seed quality, 0-100
    """

    soil_pct = (sq / 10.0) * 100.0

    quality_score = (
        soil_pct * QUALITY_WEIGHTS["soil"]
        + ir * QUALITY_WEIGHTS["irrigation"]
        + fu * QUALITY_WEIGHTS["fertilizer"]
        + se * QUALITY_WEIGHTS["seed"]
    )

    quality_score = max(0.0, min(100.0, quality_score))

    span = QUALITY_MULTIPLIER_MAX - QUALITY_MULTIPLIER_MIN
    multiplier = QUALITY_MULTIPLIER_MIN + (quality_score / 100.0) * span

    return multiplier, quality_score


# ============================================================================
# CROP INFORMATION
#
# min/max here are kept only as fallback/reference metadata
# (icons, price, season) -- they no longer drive the yield
# gauge. The gauge now uses a DYNAMIC min/max computed per
# request from that request's raw prediction. See
# predict_yield_from_inputs().
# ============================================================================

CROP_INFO = {

    "rice": {
        "icon": "🌾",
        "unit": "quintals/acre",
        "market_price": 2100,
        "season": "Kharif",
    },

    "wheat": {
        "icon": "🌿",
        "unit": "quintals/acre",
        "market_price": 2275,
        "season": "Rabi",
    },

    "maize": {
        "icon": "🌽",
        "unit": "quintals/acre",
        "market_price": 1962,
        "season": "Kharif",
    },

    "soyabean": {
        "icon": "🫘",
        "unit": "quintals/acre",
        "market_price": 4600,
        "season": "Kharif",
    },

    "cotton": {
        "icon": "🌸",
        "unit": "quintals/acre",
        "market_price": 6620,
        "season": "Kharif",
    },

    "sugarcane": {
        "icon": "🎋",
        "unit": "quintals/acre",
        "market_price": 315,
        "season": "Year-round",
    },

    "groundnut": {
        "icon": "🥜",
        "unit": "quintals/acre",
        "market_price": 6377,
        "season": "Kharif",
    },

    "onion": {
        "icon": "🧅",
        "unit": "quintals/acre",
        "market_price": 1200,
        "season": "Rabi",
    },

    "tomato": {
        "icon": "🍅",
        "unit": "quintals/acre",
        "market_price": 1500,
        "season": "Rabi",
    },

    "banana": {
        "icon": "🍌",
        "unit": "quintals/acre",
        "market_price": 2500,
        "season": "Year-round",
    },
}

CROP_ALIASES = {
    "soybean": "soyabean",
}


def normalize_crop(crop):
    crop = str(crop).strip().lower()
    return CROP_ALIASES.get(crop, crop)


# ============================================================================
# TIPS
# ============================================================================

YIELD_TIPS = {

    "poor": [
        "Add farmyard manure (10 tons/acre) to improve soil health before sowing",
        "Consider drip irrigation — saves water and can improve water efficiency",
        "Switch to certified quality seeds suitable for your crop and region",
        "Get your soil tested and correct pH and nutrient deficiencies",
    ],

    "average": [
        "Increase fertilizer according to the recommended dose for your crop",
        "Check soil pH for better nutrient uptake",
        "Ensure proper irrigation at flowering and grain-filling stages",
        "Use balanced nutrients instead of applying excess fertilizer",
    ],

    "good": [
        "Excellent farm management — maintain your current practices",
        "Consider post-harvest storage to get better market prices",
        "Try drip fertigation where suitable for your crop",
        "Keep a record of inputs used this season for next year",
    ],
}


# ============================================================================
# SOIL LABELS
# ============================================================================

SOIL_LABELS = [
    "",
    "Very poor",
    "Poor",
    "Below average",
    "Below average",
    "Average",
    "Average",
    "Good",
    "Good",
    "Excellent",
    "Excellent"
]


# ============================================================================
# SEED LABEL
# ============================================================================

def get_seed_label(v):
    v = float(v)
    if v < 25:
        return "Local seeds"
    if v < 50:
        return "Open pollinated"
    if v < 75:
        return "Hybrid seeds"
    return "Certified hybrid"


# ============================================================================
# RATING
# ============================================================================

def get_rating(pct):
    if pct >= 80:
        return {"label": "Excellent", "emoji": "🌟", "class": "excellent"}
    if pct >= 60:
        return {"label": "Good", "emoji": "✅", "class": "good"}
    if pct >= 40:
        return {"label": "Average", "emoji": "⚠️", "class": "average"}
    return {"label": "Poor", "emoji": "❌", "class": "poor"}


# ============================================================================
# TIPS
# ============================================================================

def get_tips(pct):
    if pct < 40:
        return YIELD_TIPS["poor"]
    if pct < 65:
        return YIELD_TIPS["average"]
    return YIELD_TIPS["good"]


# ============================================================================
# CROP ENCODER HELPER
# ============================================================================

def encode_crop(crop, encoder):

    if not isinstance(encoder, dict):
        raise ValueError(
            "yield_encoder.pkl has an unexpected format. "
            "Expected a dictionary containing crop_encoder "
            "and area_encoder."
        )

    crop_encoder = encoder.get("crop_encoder")

    if crop_encoder is None:
        raise ValueError(
            "crop_encoder was not found inside yield_encoder.pkl"
        )

    crop = normalize_crop(crop)

    classes = [str(x).strip().lower() for x in crop_encoder.classes_]

    if crop not in classes:
        raise ValueError(
            f"Crop '{crop}' is not supported by the trained yield "
            f"model. Available crops: {list(crop_encoder.classes_)}"
        )

    original_class = crop_encoder.classes_[classes.index(crop)]

    return int(crop_encoder.transform([original_class])[0])


# ============================================================================
# AREA ENCODER HELPER
# ============================================================================

def encode_area(area, encoder):

    if not isinstance(encoder, dict):
        raise ValueError("yield_encoder.pkl must contain area_encoder.")

    area_encoder = encoder.get("area_encoder")

    if area_encoder is None:
        raise ValueError(
            "area_encoder was not found inside yield_encoder.pkl"
        )

    area = str(area).strip()

    classes = [str(x).strip().lower() for x in area_encoder.classes_]

    if area.lower() not in classes:
        raise ValueError(
            f"State '{area}' is not supported by the trained yield "
            f"model. Available states: {list(area_encoder.classes_)}"
        )

    original_class = area_encoder.classes_[classes.index(area.lower())]

    return int(area_encoder.transform([original_class])[0])


# ============================================================================
# CORE YIELD PREDICTION
# ============================================================================

def predict_yield_from_inputs(
    crop,
    sq=7,
    ir=70,
    fu=80,
    se=70,
    te=25,
    area=None,
    year=None
):
    """
    Core yield prediction function.

    The trained yield model (v2) uses EXACTLY 3 features:
        1. crop_encoded
        2. area_encoded   (Indian state)
        3. Year

    te (temperature) is accepted only to compute a UI factor
    score -- it is NOT sent to the model.

    The yield gauge's min/max are computed DYNAMICALLY from
    THIS request's raw prediction x the quality multiplier's
    own min/max bounds, so "Excellent" inputs always land near
    100% and "Poor" inputs always land near 0%, regardless of
    how narrow or wide a crop's absolute yield range is.
    """

    crop = normalize_crop(crop)

    if crop not in CROP_INFO:
        raise ValueError(f"Unsupported crop: {crop}")

    sq = float(sq)
    ir = float(ir)
    fu = float(fu)
    se = float(se)
    te = float(te)

    if area is None or str(area).strip() == "":
        area = DEFAULT_AREA
    area = str(area).strip()

    if year is None:
        year = datetime.now().year
    else:
        year = int(year)

    # ------------------------------------------------------------
    # Validate UI values
    # ------------------------------------------------------------

    if not 1 <= sq <= 10:
        raise ValueError("Soil quality must be between 1 and 10.")

    if not 0 <= ir <= 100:
        raise ValueError("Irrigation must be between 0 and 100.")

    if not 0 <= fu <= 100:
        raise ValueError("Fertilizer must be between 0 and 100.")

    if not 0 <= se <= 100:
        raise ValueError("Seed quality must be between 0 and 100.")

    if not 10 <= te <= 45:
        raise ValueError("Temperature must be between 10°C and 45°C.")

    # ------------------------------------------------------------
    # Load model
    # ------------------------------------------------------------

    model, scaler, encoder = _load_yield_models()

    crop_enc = encode_crop(crop, encoder)
    area_enc = encode_area(area, encoder)

    year_for_model = max(
        YEAR_MIN_TRAINED,
        min(YEAR_MAX_TRAINED, year)
    )

    year_was_clamped = (year_for_model != year)

    features = np.array(
        [[crop_enc, area_enc, year_for_model]],
        dtype=float
    )

    current_app.logger.info(
        f"Yield prediction features: {features} "
        f"(real_year={year}, year_for_model={year_for_model}, "
        f"year_was_clamped={year_was_clamped})"
    )

    features_scaled = scaler.transform(features)

    raw_predicted = float(model.predict(features_scaled)[0])
    raw_predicted = max(0, round(raw_predicted, 1))

    quality_multiplier, quality_score = compute_quality_multiplier(
        sq, ir, fu, se
    )

    predicted = max(0, round(raw_predicted * quality_multiplier, 1))

    info = CROP_INFO[crop]

    # ------------------------------------------------------------
    # Dynamic min/max: computed from THIS request's raw model
    # prediction x the quality multiplier's own min/max bounds.
    # This ties the gauge to what actually varies at runtime
    # (farm quality inputs), instead of a static range computed
    # by sweeping year -- which barely changes in practice since
    # the real year is clamped to the same trained ceiling for
    # every farmer today.
    # ------------------------------------------------------------

    dynamic_min = round(raw_predicted * QUALITY_MULTIPLIER_MIN, 1)
    dynamic_max = round(raw_predicted * QUALITY_MULTIPLIER_MAX, 1)

    crop_range = dynamic_max - dynamic_min

    if crop_range <= 0:
        yield_pct = 0
    else:
        yield_pct = int(
            max(0, min(100, ((predicted - dynamic_min) / crop_range) * 100))
        )

    revenue = round(predicted * info["market_price"])
    cost = round(revenue * 0.45)
    profit = revenue - cost

    rating = get_rating(yield_pct)
    tips = get_tips(yield_pct)

    temperature_score = max(30, 100 - abs(te - 25) * 3)

    factor_scores = {
        "Soil quality": int((sq / 10) * 100),
        "Irrigation": int(ir),
        "Fertilizer": int(fu),
        "Seed quality": int(se),
        "Temperature": int(min(100, temperature_score)),
    }

    return {
        "crop": crop,
        "crop_name": crop.title(),
        "icon": info["icon"],
        "unit": info["unit"],
        "season": info["season"],
        "predicted_yield": predicted,
        "yield_pct": yield_pct,
        "min_yield": dynamic_min,
        "max_yield": dynamic_max,
        "rating": rating,
        "market_price": info["market_price"],
        "revenue_est": revenue,
        "cost_est": cost,
        "profit_est": profit,
        "tips": tips,
        "factor_scores": factor_scores,

        "quality_adjustment": {
            "raw_model_prediction": raw_predicted,
            "multiplier": round(quality_multiplier, 4),
            "quality_score": round(quality_score, 1),
            "note": (
                "Model uses only crop/state/year, so this multiplier "
                "reflects soil/irrigation/fertilizer/seed inputs on "
                "top of the raw prediction. The gauge's min/max are "
                "this raw prediction scaled by the multiplier's own "
                "bounds (0.75x-1.25x), computed fresh each request."
            )
        },

        "inputs": {
            "crop": crop,
            "area": area,
            "year": year,
            "year_for_model": year_for_model,
            "year_was_clamped": year_was_clamped,
            "temperature": te,
            "soil_quality": sq,
            "irrigation": ir,
            "fertilizer": fu,
            "seed_quality": se
        }
    }


# ============================================================================
# AI FIELD IMAGE ANALYSIS
# ============================================================================

def analyze_field_image(
    image_data: bytes,
    mime_type: str,
    crop: str
) -> dict:

    api_key = current_app.config.get("GROQ_API_KEY", "")

    if not api_key or api_key == "paste_your_groq_key_here":
        return {"error": "Groq API key not configured in config.py"}

    prompt = f"""
You are an expert agricultural scientist analyzing
a farm field image.

The farmer is growing {crop}.

Analyze the image carefully and provide approximate
agricultural parameter estimates.

IMPORTANT:
These are VISUAL ESTIMATES ONLY.

A photograph cannot accurately replace a laboratory
soil test or real field measurements.

Return ONLY valid JSON.

Do not include markdown.
Do not include ```json.
Do not include explanations outside JSON.

Use this exact structure:

{{
  "soil_quality": 7,
  "irrigation": 70,
  "fertilizer_use": 70,
  "seed_quality": 70,

  "nitrogen_estimate": 80,
  "phosphorus_estimate": 50,
  "potassium_estimate": 40,

  "temperature_estimate": 25,
  "humidity_estimate": 70,
  "rainfall_estimate": 150,
  "ph_estimate": 6.5,

  "crop_health": "Good",
  "growth_stage": "Vegetative",

  "visible_issues": "None",
  "confidence": "Medium",

  "notes": "Brief observation based on visible crop and soil conditions."
}}

RULES:

soil_quality:
Integer from 1 to 10.

irrigation:
Number from 0 to 100.

fertilizer_use:
Number from 0 to 100.

seed_quality:
Number from 0 to 100.

nitrogen_estimate:
Approximate nitrogen in kg/ha.
Use a reasonable value between 20 and 150.

phosphorus_estimate:
Approximate phosphorus in kg/ha.
Use a reasonable value between 10 and 100.

potassium_estimate:
Approximate potassium in kg/ha.
Use a reasonable value between 20 and 200.

temperature_estimate:
Approximate temperature between 15 and 40 Celsius.

humidity_estimate:
Approximate humidity between 20 and 100 percent.

rainfall_estimate:
Approximate seasonal/field rainfall value in mm.
Use a reasonable value between 20 and 500.

ph_estimate:
Approximate soil pH between 4 and 9.

crop_health:
Must be one of:

Excellent
Good
Average
Poor

growth_stage:
Must be one of:

Seedling
Vegetative
Flowering
Grain Filling
Maturity

confidence:
Must be one of:

High
Medium
Low

Use visible evidence such as:

- leaf color
- plant density
- plant vigor
- soil color
- soil texture
- visible moisture
- cracks
- weeds
- crop stress
- disease symptoms
- field condition

If the image is unclear, use reasonable moderate defaults
and set confidence to Low.

Never claim that visual analysis is equivalent
to laboratory testing.
"""

    try:
        from groq import Groq

        client = Groq(api_key=api_key)

        image_b64 = base64.b64encode(image_data).decode("utf-8")
        data_url = f"data:{mime_type};base64,{image_b64}"

        VISION_MODELS = ["qwen/qwen3.8-27b"]

        completion = None
        last_error = ""

        for model_name in VISION_MODELS:
            try:
                completion = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "image_url", "image_url": {"url": data_url}}
                            ]
                        }
                    ],
                    temperature=0.3,
                    max_completion_tokens=1200,
                    response_format={"type": "json_object"},
                    reasoning_effort="none"
                )
                break
            except Exception as e:
                last_error = str(e)
                completion = None

        if completion is None:
            return {"error": f"AI analysis failed: {last_error}"}

        text = completion.choices[0].message.content.strip()

        if text.startswith("```"):
            parts = text.split("```")
            if len(parts) >= 2:
                text = parts[1]
                if text.startswith("json"):
                    text = text[4:]

        result = json.loads(text.strip())

        result["soil_quality"] = max(1, min(10, float(result.get("soil_quality", 7))))
        result["irrigation"] = max(0, min(100, float(result.get("irrigation", 70))))
        result["fertilizer_use"] = max(0, min(100, float(result.get("fertilizer_use", 70))))
        result["seed_quality"] = max(0, min(100, float(result.get("seed_quality", 70))))
        result["nitrogen_estimate"] = max(20, min(150, float(result.get("nitrogen_estimate", 80))))
        result["phosphorus_estimate"] = max(10, min(100, float(result.get("phosphorus_estimate", 50))))
        result["potassium_estimate"] = max(20, min(200, float(result.get("potassium_estimate", 40))))
        result["temperature_estimate"] = max(15, min(40, float(result.get("temperature_estimate", 25))))
        result["humidity_estimate"] = max(20, min(100, float(result.get("humidity_estimate", 70))))
        result["rainfall_estimate"] = max(20, min(500, float(result.get("rainfall_estimate", 150))))
        result["ph_estimate"] = max(4, min(9, float(result.get("ph_estimate", 6.5))))

        return result

    except json.JSONDecodeError as e:
        return {"error": f"AI returned invalid JSON: {e}"}

    except Exception as e:
        return {"error": f"AI analysis failed: {e}"}


# ============================================================================
# IMAGE PROCESSING
# ============================================================================

def process_uploaded_image(file_data):
    try:
        img = Image.open(io.BytesIO(file_data))

        if img.mode != "RGB":
            img = img.convert("RGB")

        img.thumbnail((1024, 1024), Image.LANCZOS)

        output = io.BytesIO()
        img.save(output, format="JPEG", quality=85)
        output.seek(0)

        return (output.read(), "image/jpeg", None)

    except Exception as e:
        return (None, None, f"Invalid image: {e}")


# ============================================================================
# MANUAL MODE
# ============================================================================

@yield_bp.route("/yield", methods=["GET", "POST"])
def yield_prediction():

    result = None
    inputs = {}

    if request.method == "POST":

        try:
            crop = request.form.get("crop", "rice").strip().lower()
            crop = normalize_crop(crop)

            if crop in {"select", "", "other"}:
                raise ValueError("Please select a valid crop.")

            if crop not in CROP_INFO:
                raise ValueError(f"Unsupported crop: {crop}")

            sq = float(request.form.get("soil_quality", 7))
            ir = float(request.form.get("irrigation", 70))
            fu = float(request.form.get("fertilizer", 80))
            se = float(request.form.get("seed_quality", 70))
            te = float(request.form.get("temperature", 25))

            inputs = {
                "crop": crop, "sq": sq, "ir": ir,
                "fu": fu, "se": se, "te": te
            }

            result = predict_yield_from_inputs(
                crop=crop, sq=sq, ir=ir, fu=fu, se=se, te=te,
                area=DEFAULT_AREA
            )

            sq_int = max(1, min(10, int(round(sq))))
            result["soil_label"] = SOIL_LABELS[sq_int]
            result["seed_label"] = get_seed_label(se)

            _save_yield_prediction(
                result,
                notes="Manual mode prediction"
            )

        except (ValueError, TypeError) as e:
            flash(f"Please enter valid values. ({e})", "error")

        except Exception as e:
            current_app.logger.exception("Manual yield prediction failed")
            flash(f"Unable to predict yield. ({e})", "error")

    return render_template(
        "farmer/yield.html",
        result=result,
        inputs=inputs,
        crops=CROP_INFO,
        soil_labels=SOIL_LABELS,
        json=json
    )


# ============================================================================
# AI PHOTO MODE
# ============================================================================

@yield_bp.route("/yield/ai-mode", methods=["GET", "POST"])
def yield_ai_mode():

    ai_result = None
    yield_result = None
    image_b64 = None
    error = None

    if request.method == "POST":

        crop = request.form.get("crop", "").strip().lower()
        crop = normalize_crop(crop)

        if crop in {"", "select", "other"}:
            error = "Please select a valid crop first."
        elif crop not in CROP_INFO:
            error = f"Unsupported crop: {crop}"

        file = request.files.get("field_image")

        if not error:
            if not file or file.filename == "":
                error = "Please upload a field or crop image."
            else:
                ext = file.filename.rsplit(".", 1)[-1].lower()

                if ext not in {"jpg", "jpeg", "png", "webp"}:
                    error = "Please upload JPG, PNG or WEBP image."
                else:
                    file_data = file.read()

                    if len(file_data) > (10 * 1024 * 1024):
                        error = "File too large. Max 10MB."
                    else:
                        processed, mime_type, img_error = process_uploaded_image(file_data)

                        if img_error:
                            error = img_error
                        else:
                            image_b64 = base64.b64encode(processed).decode("utf-8")

                            ai_result = analyze_field_image(processed, mime_type, crop)

                            if "error" in ai_result:
                                error = ai_result["error"]
                                ai_result = None
                            else:
                                try:
                                    sq = float(ai_result.get("soil_quality", 7))
                                    ir = float(ai_result.get("irrigation", 70))
                                    fu = float(ai_result.get("fertilizer_use", 70))
                                    se = float(ai_result.get("seed_quality", 70))
                                    te = float(ai_result.get("temperature_estimate", 25))

                                    yield_result = predict_yield_from_inputs(
                                        crop=crop, sq=sq, ir=ir, fu=fu, se=se, te=te,
                                        area=DEFAULT_AREA
                                    )

                                    sq_int = max(1, min(10, int(round(sq))))
                                    yield_result["soil_label"] = SOIL_LABELS[sq_int]
                                    yield_result["seed_label"] = get_seed_label(se)

                                    _save_yield_prediction(
                                        yield_result,
                                        notes=(
                                            "AI photo mode prediction. "
                                            f"Crop health: {ai_result.get('crop_health')}, "
                                            f"growth stage: {ai_result.get('growth_stage')}, "
                                            f"AI confidence: {ai_result.get('confidence')}."
                                        )
                                    )

                                except Exception as e:
                                    current_app.logger.exception("AI yield prediction failed")
                                    error = f"Yield prediction failed: {e}"
                                    yield_result = None

    return render_template(
        "farmer/yield_ai.html",
        crops=CROP_INFO,
        ai_result=ai_result,
        yield_result=yield_result,
        image_b64=image_b64,
        error=error
    )


# ============================================================================
# API
# ============================================================================

@yield_bp.route("/yield/api", methods=["POST"])
def yield_api():

    data = request.get_json(silent=True) or {}

    try:
        crop = str(data.get("crop", "rice")).strip().lower()

        result = predict_yield_from_inputs(
            crop=crop,
            sq=float(data.get("soil_quality", 7)),
            ir=float(data.get("irrigation", 70)),
            fu=float(data.get("fertilizer", 80)),
            se=float(data.get("seed_quality", 70)),
            te=float(data.get("temperature", 25)),
            area=str(data.get("area", DEFAULT_AREA)),
            year=int(data.get("year", datetime.now().year))
        )

        _save_yield_prediction(
            result,
            area_acres=data.get("area_acres"),
            district=data.get("district"),
            notes="API prediction"
        )

        return jsonify({"success": True, **result})

    except Exception as e:
        current_app.logger.exception("Yield API prediction failed")
        return jsonify({"success": False, "error": str(e)}), 500