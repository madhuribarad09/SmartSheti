"""
routes/disease.py
Plant Disease Detection Module for SmartSheti AI.
Uses Groq Vision API to analyze crop leaf images.
Flutter-ready JSON API included.
"""
import os
import base64
import uuid
from flask import (Blueprint, render_template, request,
                   jsonify, current_app, flash, redirect, url_for)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from PIL import Image
import io

from models import db, DiseaseDetection

disease_bp = Blueprint("disease", __name__, url_prefix="/farmer")


def _require_farmer():
    return hasattr(current_user, "village")


@disease_bp.before_request
@login_required
def restrict_to_farmers():
    if not _require_farmer():
        return redirect(url_for("auth.farmer_login"))


# ── Supported crops for disease detection ──────────────────────────────────
SUPPORTED_CROPS = [
    "Rice", "Wheat", "Maize/Corn", "Tomato", "Potato",
    "Cotton", "Soybean", "Sugarcane", "Onion", "Groundnut",
    "Banana", "Mango", "Grapes", "Chilli", "Brinjal",
    "Cabbage", "Cauliflower", "Okra", "Cucumber", "Papaya",
]

# ── Disease knowledge base for offline fallback ─────────────────────────────
COMMON_DISEASES = {
    "rice": [
        {"name": "Blast (Magnaporthe oryzae)",
         "symptoms": "Diamond-shaped lesions with grey center and brown border on leaves.",
         "treatment": "Spray Tricyclazole 75WP @ 0.6g/L or Isoprothiolane 40EC @ 1.5ml/L.",
         "prevention": "Use resistant varieties. Avoid excess nitrogen. Drain field periodically."},
        {"name": "Brown Plant Hopper",
         "symptoms": "Yellowing and drying of plants in circular patches (hopper burn).",
         "treatment": "Spray Imidacloprid 17.8SL @ 0.3ml/L or Buprofezin 25SC @ 1ml/L.",
         "prevention": "Avoid excess nitrogen. Use light traps. Maintain field hygiene."},
        {"name": "Bacterial Leaf Blight",
         "symptoms": "Water-soaked to yellowish stripes on leaf margins, wilting.",
         "treatment": "Spray Copper Oxychloride 50WP @ 3g/L. No chemical cure — use copper.",
         "prevention": "Use resistant varieties. Avoid flood water from infected fields."},
    ],
    "tomato": [
        {"name": "Early Blight (Alternaria solani)",
         "symptoms": "Dark brown spots with concentric rings (target board pattern) on older leaves.",
         "treatment": "Spray Mancozeb 75WP @ 2.5g/L or Azoxystrobin 23SC @ 1ml/L.",
         "prevention": "Crop rotation. Remove infected leaves. Avoid overhead irrigation."},
        {"name": "Late Blight (Phytophthora infestans)",
         "symptoms": "Dark water-soaked lesions on leaves, white mold on underside.",
         "treatment": "Spray Metalaxyl + Mancozeb @ 2.5g/L. Spray every 7 days.",
         "prevention": "Plant resistant varieties. Avoid waterlogging. Destroy infected plants."},
        {"name": "Leaf Curl Virus",
         "symptoms": "Upward curling of leaves, yellowing, stunted growth.",
         "treatment": "No cure. Remove and destroy infected plants immediately.",
         "prevention": "Control whitefly with Imidacloprid. Use virus-resistant varieties."},
    ],
    "wheat": [
        {"name": "Yellow Rust (Puccinia striiformis)",
         "symptoms": "Yellow-orange pustules arranged in stripes on leaves.",
         "treatment": "Spray Propiconazole 25EC @ 1ml/L or Tebuconazole 25WG @ 1g/L.",
         "prevention": "Use resistant varieties. Early sowing. Monitor from January."},
        {"name": "Loose Smut (Ustilago tritici)",
         "symptoms": "Entire grain replaced by black powder (spores).",
         "treatment": "Seed treatment with Carboxin 37.5% + Thiram 37.5% @ 3g/kg.",
         "prevention": "Use certified disease-free seeds. Hot water seed treatment."},
    ],
    "cotton": [
        {"name": "Alternaria Blight",
         "symptoms": "Circular brown spots with yellow halo on leaves.",
         "treatment": "Spray Mancozeb 75WP @ 2g/L or Iprodione 50WP @ 2g/L.",
         "prevention": "Crop rotation. Remove crop debris. Balanced fertilization."},
        {"name": "Bacterial Blight (Angular leaf spot)",
         "symptoms": "Angular water-soaked spots on leaves, dark streaks on stem.",
         "treatment": "Spray Copper Oxychloride @ 3g/L. Avoid working in wet field.",
         "prevention": "Use resistant varieties. Seed treatment with Carboxin."},
    ],
}

DISEASE_PROMPT = """
You are an expert plant pathologist and agricultural scientist specializing in Indian crops.

Analyze this crop leaf/plant image carefully and provide a detailed disease diagnosis.

Respond in this EXACT JSON format (no other text, no markdown):
{
  "disease_detected": true or false,
  "disease_name": "Name of disease or 'Healthy Plant'",
  "confidence": "High/Medium/Low",
  "severity": "Mild/Moderate/Severe or 'None' if healthy",
  "affected_parts": "Which parts are affected",
  "symptoms_observed": "List the specific symptoms you can see in this image",
  "possible_causes": "Fungal/Bacterial/Viral/Pest/Nutrient deficiency etc",
  "immediate_action": "What the farmer should do RIGHT NOW today",
  "treatment": {
    "chemical": "Chemical treatment with exact product names and doses",
    "organic": "Organic/natural treatment options",
    "spray_timing": "When and how often to spray"
  },
  "prevention": "How to prevent this disease in future",
  "spread_risk": "High/Medium/Low — risk of spreading to other plants",
  "recovery_chance": "Percentage chance of recovery with proper treatment",
  "crop_identified": "What crop/plant you can see in the image",
  "additional_notes": "Any other important observations"
}

Be specific with chemical names and doses suitable for Indian farmers.
If the plant looks healthy, set disease_detected to false and disease_name to 'Healthy Plant'.
If you cannot clearly identify the disease, mention it in additional_notes.
"""

# Primary model, and fallback models to try in order if the primary one
# returns a "model not found" / access error. Keeping this as a list means
# a single account-access hiccup on one model no longer breaks the feature.
VISION_MODEL_CANDIDATES = [
    "qwen/qwen3.6-27b",
    "qwen/qwen3.8-27b",
    "meta-llama/llama-4-scout-17b-16e-instruct",
]


def _is_model_access_error(exc: Exception) -> bool:
    """True if this looks like a 'model not found / no access' style error,
    as opposed to a real problem with the image or the request itself."""
    msg = str(exc).lower()
    return (
        "model_not_found" in msg
        or "does not exist" in msg
        or "do not have access" in msg
        or "404" in msg
    )


def analyze_image_with_groq(image_data: bytes, mime_type: str) -> dict:
    """Use Groq Vision API — free and fast. No Gemini involved.

    Tries VISION_MODEL_CANDIDATES in order. If a model isn't available on
    this account (404 / model_not_found), it automatically retries with
    the next one instead of failing the whole request.
    """
    from groq import Groq
    import json

    api_key = current_app.config.get("GROQ_API_KEY", "")
    if not api_key or api_key == "paste_groq_key_here":
        return {"error": "Please add GROQ_API_KEY in config.py"}

    client = Groq(api_key=api_key)
    image_b64 = base64.b64encode(image_data).decode("utf-8")
    data_url = f"data:{mime_type};base64,{image_b64}"

    last_error = None

    for model_id in VISION_MODEL_CANDIDATES:
        try:
            response = client.chat.completions.create(
                model=model_id,
                reasoning_effort="none",
                messages=[{
                    "role": "user",
                    "content": [
                        {"type": "text",      "text": DISEASE_PROMPT},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ]
                }],
                max_tokens=1500,
                temperature=0.3,
            )

            text = response.choices[0].message.content.strip()
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("json"):
                    text = text[4:]
            text = text.strip()

            result = json.loads(text)
            result["_model_used"] = model_id  # useful for debugging in logs
            return result

        except Exception as e:
            last_error = e
            if _is_model_access_error(e):
                # This specific model isn't available on this account —
                # move on to the next candidate.
                current_app.logger.warning(
                    f"[disease] model '{model_id}' unavailable, trying next: {e}"
                )
                continue
            # Any other kind of error (bad image, rate limit, network issue,
            # malformed JSON from the model) — no point retrying with a
            # different model, so stop here.
            return {"error": f"Analysis failed: {str(e)}"}

    return {"error": f"Analysis failed: no available vision model. Last error: {last_error}"}


def validate_and_resize_image(file_data: bytes, max_size_mb: int = 4) -> tuple:
    """
    Validate image format and resize if too large.
    Returns (processed_bytes, mime_type, error_message)
    """
    try:
        img = Image.open(io.BytesIO(file_data))

        # Check format
        allowed = {"JPEG", "JPG", "PNG", "WEBP"}
        if img.format not in allowed and img.format != "JPEG":
            img = img.convert("RGB")

        # Resize if too large (max 1024x1024 for API efficiency)
        max_dim = 1024
        if img.width > max_dim or img.height > max_dim:
            img.thumbnail((max_dim, max_dim), Image.LANCZOS)

        # Convert to bytes
        output = io.BytesIO()
        fmt = "JPEG" if img.format in (None, "JPEG", "JPG") else img.format
        img.save(output, format=fmt, quality=85)
        output.seek(0)

        mime = f"image/{'jpeg' if fmt == 'JPEG' else fmt.lower()}"
        return output.read(), mime, None

    except Exception as e:
        return None, None, f"Invalid image file: {str(e)}"


def _save_disease_detection(crop_name, processed_image_bytes, result):
    """
    Persist one disease detection result to the disease_detections table.

    Best-effort: logs and rolls back on failure instead of raising, so a
    DB hiccup never breaks the page for the farmer -- they still see
    their result either way.
    """
    try:
        upload_dir = os.path.join(current_app.root_path, "uploads", "disease")
        os.makedirs(upload_dir, exist_ok=True)

        filename = secure_filename(f"{uuid.uuid4().hex}_leaf.jpg")
        filepath = os.path.join(upload_dir, filename)

        with open(filepath, "wb") as f:
            f.write(processed_image_bytes)

        relative_path = f"uploads/disease/{filename}"

        confidence_map = {"High": 90.0, "Medium": 65.0, "Low": 35.0}
        confidence_score = confidence_map.get(result.get("confidence", "Medium"), 65.0)

        treatment = result.get("treatment", {})
        treatment_text = (
            treatment.get("chemical", "") if isinstance(treatment, dict) else ""
        )

        row = DiseaseDetection(
            farmer_id=current_user.id,
            crop_name=crop_name or result.get("crop_identified", "Unknown"),
            image_path=relative_path,
            detected_disease=result.get("disease_name", "Unknown"),
            confidence_score=confidence_score,
            treatment_recommendation=treatment_text,
            severity=result.get("severity", "Unknown"),
        )

        db.session.add(row)
        db.session.commit()

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Failed to save disease detection to DB")


@disease_bp.route("/disease", methods=["GET", "POST"])
def disease_detection():
    """Main disease detection page."""
    result      = None
    image_b64   = None
    error       = None
    crop_name   = None

    if request.method == "POST":
        crop_name = request.form.get("crop_name", "").strip()
        file      = request.files.get("leaf_image")

        if not file or file.filename == "":
            error = "Please select a crop leaf image to upload."
        else:
            # Validate file extension
            allowed_ext = {"jpg", "jpeg", "png", "webp"}
            ext = file.filename.rsplit(".", 1)[-1].lower()
            if ext not in allowed_ext:
                error = "Invalid file type. Please upload JPG, PNG, or WEBP image."
            else:
                file_data = file.read()

                # Check file size (max 10MB)
                if len(file_data) > 10 * 1024 * 1024:
                    error = "File too large. Please upload image smaller than 10MB."
                else:
                    # Process image
                    processed, mime_type, img_error = validate_and_resize_image(file_data)

                    if img_error:
                        error = img_error
                    else:
                        # Store base64 for display
                        image_b64 = base64.b64encode(processed).decode("utf-8")

                        # Analyze with groq
                        result = analyze_image_with_groq(processed, mime_type)

                        if "error" in result:
                            error = result["error"]
                            result = None
                        else:
                            # Save to DB (best-effort, won't break the page)
                            _save_disease_detection(crop_name, processed, result)

    return render_template(
        "farmer/disease.html",
        result=result,
        image_b64=image_b64,
        error=error,
        crop_name=crop_name,
        supported_crops=SUPPORTED_CROPS,
        common_diseases=COMMON_DISEASES,
    )


@disease_bp.route("/disease/api", methods=["POST"])
def disease_api():
    """
    Flutter-ready JSON API endpoint.
    POST /farmer/disease/api
    Form data: leaf_image (file), crop_name (str)
    """
    crop_name = request.form.get("crop_name", "").strip()
    file = request.files.get("leaf_image")

    if not file or file.filename == "":
        return jsonify({"success": False, "error": "No image uploaded"}), 400

    allowed_ext = {"jpg", "jpeg", "png", "webp"}
    ext = file.filename.rsplit(".", 1)[-1].lower()
    if ext not in allowed_ext:
        return jsonify({
            "success": False,
            "error": "Invalid file type. Please upload JPG, PNG, or WEBP image."
        }), 400

    file_data = file.read()
    if len(file_data) > 10 * 1024 * 1024:
        return jsonify({
            "success": False,
            "error": "File too large. Please upload image smaller than 10MB."
        }), 400

    processed, mime_type, img_error = validate_and_resize_image(file_data)

    if img_error:
        return jsonify({"success": False, "error": img_error}), 400

    result = analyze_image_with_groq(processed, mime_type)

    if "error" in result:
        return jsonify({"success": False, "error": result["error"]}), 500

    # Save to DB (best-effort, won't break the API response)
    _save_disease_detection(crop_name, processed, result)

    return jsonify({"success": True, "result": result})