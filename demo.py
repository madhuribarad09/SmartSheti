"""
routes/yield_pred.py
Yield Prediction Module for SmartSheti AI.
Predicts expected crop yield using trained ML model.
Flutter-ready JSON API included.
"""
import joblib
import numpy as np
import os
import base64
import json
from groq import Groq
from PIL import Image
import io
from flask import (Blueprint, render_template, request,
                   jsonify, current_app, flash)
from flask_login import login_required, current_user

yield_bp = Blueprint("yield_pred", __name__, url_prefix="/farmer")

_yield_cache = {}


def analyze_field_image(image_data: bytes, mime_type: str, crop: str) -> dict:
    """
    Use Groq Vision (Qwen3.6-27B) to analyze field/crop image and estimate
    farming parameters for yield prediction.
    Returns estimated values for all input fields.
    """
    api_key = current_app.config.get("GROQ_API_KEY", "")
    if not api_key or api_key == "paste_your_groq_key_here":
        return {"error": "Groq API key not configured."}

    prompt = f"""
You are an expert agricultural scientist analyzing a farm field image.

The farmer is growing {crop}. Analyze this image carefully and estimate the following parameters.

Respond ONLY in this exact JSON format (no other text):
{{
  "soil_quality": <number 1-10, estimate from soil color/texture if visible>,
  "irrigation": <number 0.0-1.0, estimate irrigation level from plant health>,
  "fertilizer_use": <number 0.0-1.0, estimate from plant color/growth>,
  "seed_quality": <number 0.0-1.0, estimate from plant uniformity/health>,
  "nitrogen_estimate": <number 20-150, estimate N from leaf color>,
  "crop_health": <"Excellent"/"Good"/"Average"/"Poor">,
  "growth_stage": <"Seedling"/"Vegetative"/"Flowering"/"Grain Filling"/"Maturity">,
  "visible_issues": <"None" or brief description of visible problems>,
  "confidence": <"High"/"Medium"/"Low" based on image clarity>,
  "notes": <one sentence observation about the field>
}}

Base your estimates on:
- Leaf color (dark green = good N, yellow = low N)
- Plant density and uniformity (good seed quality)
- Soil moisture/irrigation signs
- Overall plant vigor and health
- Any visible stress, disease, or pest damage

If image is unclear or not a farm/crop image, still return JSON with default values and low confidence.
"""

    try:
        client = Groq(api_key=api_key)
        image_b64 = base64.b64encode(image_data).decode("utf-8")
        data_url  = f"data:{mime_type};base64,{image_b64}"

        models_to_try = [
            "qwen/qwen3.6-27b",  # current Groq vision-capable model (preview)
        ]
        last_error = ""

        for model_name in models_to_try:
            try:
                response = client.chat.completions.create(
                    model=model_name,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": prompt},
                                {"type": "image_url", "image_url": {"url": data_url}},
                            ],
                        }
                    ],
                    temperature=0.4,
                    max_completion_tokens=800,
                    # Qwen 3.6 27B is a hybrid reasoning model that defaults to
                    # "thinking mode" and emits a <think>...</think> block before
                    # its actual answer. That was eating our token budget and
                    # leaving no room for the JSON itself. 'none' disables
                    # thinking so it answers directly.
                    reasoning_effort="none",
                    # NOTE: deliberately NOT using response_format={"type": "json_object"}
                    # here — combined with image input, Groq's preview vision models
                    # sometimes return an empty generation that then fails strict JSON
                    # validation (json_validate_failed / failed_generation: ''). We ask
                    # for JSON in the prompt instead and parse it manually below.
                )
                raw_text = response.choices[0].message.content or ""
                # Defensive: strip any <think>...</think> block in case reasoning
                # content leaks through despite reasoning_effort="none".
                if "<think>" in raw_text and "</think>" in raw_text:
                    raw_text = raw_text.split("</think>", 1)[1]
                text = raw_text.strip()

                if not text:
                    last_error = "Model returned an empty response (no text content at all)."
                    continue

                # Extract the first {...} block — handles code fences and any
                # stray prose the model adds before/after the JSON.
                start = text.find("{")
                end   = text.rfind("}")
                if start != -1 and end != -1 and end > start:
                    json_candidate = text[start:end + 1]
                else:
                    json_candidate = ""

                if not json_candidate:
                    # No JSON object found anywhere in the response — show what
                    # the model actually said so we can see why (refusal,
                    # apology, markdown-only output, etc).
                    preview = text[:300]
                    last_error = f"No JSON object found in model output. Raw response: {preview!r}"
                    continue

                return json.loads(json_candidate)
            except json.JSONDecodeError as e:
                last_error = f"Could not parse AI response as JSON: {e}. Raw response: {text[:300]!r}"
                continue
            except Exception as e:
                last_error = str(e)
                if "429" in str(e) or "quota" in str(e).lower():
                    continue
                break

        return {"error": f"AI analysis failed: {last_error}"}

    except Exception as e:
        return {"error": f"Analysis error: {str(e)}"}


def _require_farmer():
    return hasattr(current_user, "village")


@yield_bp.before_request
@login_required
def restrict_to_farmers():
    if not _require_farmer():
        from flask import redirect, url_for
        return redirect(url_for("auth.farmer_login"))


def _load_yield_models():
    """Lazily load and cache yield prediction models."""
    if not _yield_cache:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ml   = os.path.join(base, "ml")
        _yield_cache["model"]   = joblib.load(os.path.join(ml, "yield_model.pkl"))
        _yield_cache["scaler"]  = joblib.load(os.path.join(ml, "yield_scaler.pkl"))
        _yield_cache["encoder"] = joblib.load(os.path.join(ml, "yield_encoder.pkl"))
    return _yield_cache["model"], _yield_cache["scaler"], _yield_cache["encoder"]


# ── Crop info for result enrichment ─────────────────────
CROP_INFO = {
    "rice":      {"icon":"🌾","unit":"quintals/acre","market_price":2100,"season":"Kharif"},
    "wheat":     {"icon":"🌿","unit":"quintals/acre","market_price":2275,"season":"Rabi"},
    "maize":     {"icon":"🌽","unit":"quintals/acre","market_price":1962,"season":"Kharif"},
    "soybean":   {"icon":"🫘","unit":"quintals/acre","market_price":4600,"season":"Kharif"},
    "cotton":    {"icon":"🌸","unit":"quintals/acre","market_price":6620,"season":"Kharif"},
    "sugarcane": {"icon":"🎋","unit":"quintals/acre","market_price":315, "season":"Year-round"},
    "tomato":    {"icon":"🍅","unit":"quintals/acre","market_price":1500,"season":"Rabi"},
    "onion":     {"icon":"🧅","unit":"quintals/acre","market_price":1200,"season":"Rabi"},
    "groundnut": {"icon":"🥜","unit":"quintals/acre","market_price":6377,"season":"Kharif"},
    "banana":    {"icon":"🍌","unit":"quintals/acre","market_price":2500,"season":"Year-round"},
}

YIELD_TIPS = {
    "low": [
        "Soil quality score is low — add 10 tons FYM per acre before sowing",
        "Consider certified hybrid seeds for 30-40% yield improvement",
        "Ensure proper irrigation — water stress causes major yield loss",
        "Get soil tested and correct pH to 6.0-7.0 for better nutrient uptake",
        "Apply fertilizers in split doses for 15-20% better efficiency",
    ],
    "medium": [
        "Switch from local to hybrid/certified seeds for higher yield",
        "Add micronutrients like Zinc and Boron for better grain filling",
        "Adopt drip irrigation to save water and increase yield by 20-25%",
        "Time your fertilizer applications with crop growth stages",
        "Ensure pest and disease-free crop for full yield potential",
    ],
    "high": [
        "Excellent inputs! Maintain this level for consistent high yields",
        "Consider post-harvest storage to get better market price",
        "Explore direct marketing to avoid middlemen and increase profit",
        "Keep records of this season's inputs for repeating next year",
        "Try intercropping for additional income from same land",
    ],
}


def get_yield_tips(yield_pct: float) -> list:
    """Return tips based on yield percentage of maximum."""
    if yield_pct < 50:
        return YIELD_TIPS["low"]
    elif yield_pct < 75:
        return YIELD_TIPS["medium"]
    else:
        return YIELD_TIPS["high"]


def get_yield_rating(yield_pct: float) -> dict:
    """Return rating label and color based on yield percentage."""
    if yield_pct >= 80:
        return {"label": "Excellent", "color": "#2E7D32", "emoji": "🌟"}
    elif yield_pct >= 65:
        return {"label": "Good",      "color": "#388E3C", "emoji": "✅"}
    elif yield_pct >= 50:
        return {"label": "Average",   "color": "#F9A825", "emoji": "⚠️"}
    elif yield_pct >= 35:
        return {"label": "Below Average","color":"#E65100","emoji": "📉"}
    else:
        return {"label": "Poor",      "color": "#C62828", "emoji": "❌"}


@yield_bp.route("/yield", methods=["GET", "POST"])
def yield_prediction():
    """Main yield prediction page."""
    result = None

    if request.method == "POST":
        try:
            crop          = request.form.get("crop", "rice")
            nitrogen      = float(request.form.get("nitrogen",       80))
            phosphorus    = float(request.form.get("phosphorus",     50))
            potassium     = float(request.form.get("potassium",      40))
            temperature   = float(request.form.get("temperature",    25))
            humidity      = float(request.form.get("humidity",       70))
            rainfall      = float(request.form.get("rainfall",      150))
            ph            = float(request.form.get("ph",            6.5))
            soil_quality  = float(request.form.get("soil_quality",    7))
            irrigation    = float(request.form.get("irrigation",    0.7))
            fertilizer_use= float(request.form.get("fertilizer_use",0.8))
            seed_quality  = float(request.form.get("seed_quality",  0.7))

        except (ValueError, TypeError):
            flash("Please enter valid numeric values.", "error")
            return render_template("farmer/yield.html",
                                   result=None, crops=CROP_INFO)

        try:
            model, scaler, encoder = _load_yield_models()

            # Encode crop
            if crop in encoder.classes_:
                crop_enc = encoder.transform([crop])[0]
            else:
                crop_enc = 0

            features = np.array([[
                crop_enc, nitrogen, phosphorus, potassium,
                temperature, humidity, rainfall, ph,
                soil_quality, irrigation, fertilizer_use, seed_quality
            ]])
            features_sc    = scaler.transform(features)
            predicted_yield = float(model.predict(features_sc)[0])
            predicted_yield = max(0, round(predicted_yield, 1))

            # Enrich result
            info      = CROP_INFO.get(crop, CROP_INFO["rice"])
            crop_data = {
                "rice":{"base":18,"max":28}, "wheat":{"base":16,"max":26},
                "maize":{"base":20,"max":32},"soybean":{"base":10,"max":16},
                "cotton":{"base":8,"max":14},"sugarcane":{"base":300,"max":500},
                "tomato":{"base":80,"max":160},"onion":{"base":60,"max":120},
                "groundnut":{"base":10,"max":16},"banana":{"base":200,"max":350},
            }
            cd         = crop_data.get(crop, {"base":10,"max":30})
            yield_pct  = ((predicted_yield - cd["base"]) /
                          (cd["max"] - cd["base"]) * 100)
            yield_pct  = max(0, min(100, round(yield_pct, 1)))

            # Revenue estimate
            revenue    = round(predicted_yield * info["market_price"])
            cost_est   = round(revenue * 0.45)
            profit_est = revenue - cost_est

            rating = get_yield_rating(yield_pct)
            tips   = get_yield_tips(yield_pct)

            # Factor scores for chart
            factor_scores = {
                "Nitrogen":       min(100, round(nitrogen / 120 * 100)),
                "Soil Quality":   round(soil_quality / 10 * 100),
                "Irrigation":     round(irrigation * 100),
                "Fertilizer":     round(fertilizer_use * 100),
                "Seed Quality":   round(seed_quality * 100),
                "pH":             round((1 - abs(ph - 6.5) / 3.5) * 100),
            }

            result = {
                "crop":           crop,
                "crop_name":      crop.title(),
                "icon":           info["icon"],
                "unit":           info["unit"],
                "season":         info["season"],
                "predicted_yield":predicted_yield,
                "yield_pct":      yield_pct,
                "min_yield":      cd["base"],
                "max_yield":      cd["max"],
                "rating":         rating,
                "market_price":   info["market_price"],
                "revenue_est":    revenue,
                "cost_est":       cost_est,
                "profit_est":     profit_est,
                "tips":           tips,
                "factor_scores":  factor_scores,
                # Pass inputs back for display
                "inputs": {
                    "nitrogen": nitrogen, "phosphorus": phosphorus,
                    "potassium": potassium, "temperature": temperature,
                    "humidity": humidity, "rainfall": rainfall, "ph": ph,
                    "soil_quality": soil_quality, "irrigation": irrigation,
                    "fertilizer_use": fertilizer_use, "seed_quality": seed_quality,
                }
            }

        except Exception as e:
            flash(f"Prediction error: {str(e)}", "error")

    return render_template("farmer/yield.html", result=result, crops=CROP_INFO)


@yield_bp.route("/yield/api", methods=["POST"])
def yield_api():
    """
    Flutter-ready JSON API.
    POST /farmer/yield/api
    JSON body: {crop, nitrogen, phosphorus, potassium,
                temperature, humidity, rainfall, ph,
                soil_quality, irrigation, fertilizer_use, seed_quality}
    """
    data = request.get_json(silent=True) or {}
    try:
        crop          = data.get("crop", "rice")
        nitrogen      = float(data.get("nitrogen",       80))
        phosphorus    = float(data.get("phosphorus",     50))
        potassium     = float(data.get("potassium",      40))
        temperature   = float(data.get("temperature",    25))
        humidity      = float(data.get("humidity",       70))
        rainfall      = float(data.get("rainfall",      150))
        ph            = float(data.get("ph",            6.5))
        soil_quality  = float(data.get("soil_quality",    7))
        irrigation    = float(data.get("irrigation",    0.7))
        fertilizer_use= float(data.get("fertilizer_use",0.8))
        seed_quality  = float(data.get("seed_quality",  0.7))

        model, scaler, encoder = _load_yield_models()
        crop_enc = encoder.transform([crop])[0] if crop in encoder.classes_ else 0
        features = np.array([[
            crop_enc, nitrogen, phosphorus, potassium,
            temperature, humidity, rainfall, ph,
            soil_quality, irrigation, fertilizer_use, seed_quality
        ]])
        predicted = float(model.predict(scaler.transform(features))[0])

        return jsonify({"success": True, "predicted_yield": round(predicted, 2),
                        "crop": crop, "unit": "quintals/acre"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@yield_bp.route("/yield/ai-mode", methods=["GET", "POST"])
def yield_ai_mode():
    """
    AI Mode: Upload field image → AI estimates inputs → Predict yield.
    """
    ai_result    = None
    yield_result = None
    image_b64    = None
    error        = None

    if request.method == "POST":
        crop = request.form.get("crop", "rice")
        file = request.files.get("field_image")

        if not file or file.filename == "":
            error = "Please upload a field or crop image."
        else:
            ext = file.filename.rsplit(".", 1)[-1].lower()
            if ext not in {"jpg", "jpeg", "png", "webp"}:
                error = "Please upload JPG, PNG or WEBP image."
            else:
                file_data = file.read()
                if len(file_data) > 10 * 1024 * 1024:
                    error = "File too large. Max 10MB."
                else:
                    # Resize image
                    try:
                        img = Image.open(io.BytesIO(file_data))
                        img.thumbnail((1024, 1024), Image.LANCZOS)
                        output = io.BytesIO()
                        fmt = "JPEG" if img.format in (None, "JPEG", "JPG") else img.format
                        img.save(output, format=fmt, quality=85)
                        output.seek(0)
                        processed  = output.read()
                        mime_type  = f"image/{'jpeg' if fmt == 'JPEG' else fmt.lower()}"
                        image_b64  = base64.b64encode(processed).decode("utf-8")
                    except Exception as e:
                        error = f"Invalid image: {str(e)}"
                        processed = None

                    if processed and not error:
                        # AI estimates parameters
                        ai_result = analyze_field_image(processed, mime_type, crop)

                        if "error" in ai_result:
                            error = ai_result["error"]
                            ai_result = None
                        else:
                            # Now predict yield using AI-estimated values
                            try:
                                model, scaler, encoder = _load_yield_models()
                                crop_enc = encoder.transform([crop])[0] if crop in encoder.classes_ else 0

                                # Use AI-estimated values with sensible defaults
                                nitrogen      = float(ai_result.get("nitrogen_estimate", 80))
                                phosphorus    = 50.0  # Default — AI can't easily estimate
                                potassium     = 40.0  # Default
                                temperature   = 25.0  # Default
                                humidity      = 70.0  # Default
                                rainfall      = 150.0 # Default
                                ph            = 6.5   # Default
                                soil_quality  = float(ai_result.get("soil_quality", 7))
                                irrigation    = float(ai_result.get("irrigation", 0.7))
                                fertilizer_use= float(ai_result.get("fertilizer_use", 0.7))
                                seed_quality  = float(ai_result.get("seed_quality", 0.7))

                                features = np.array([[
                                    crop_enc, nitrogen, phosphorus, potassium,
                                    temperature, humidity, rainfall, ph,
                                    soil_quality, irrigation, fertilizer_use, seed_quality
                                ]])
                                predicted = float(model.predict(scaler.transform(features))[0])
                                predicted = max(0, round(predicted, 1))

                                info     = CROP_INFO.get(crop, CROP_INFO["rice"])
                                crop_data_map = {
                                    "rice":{"base":18,"max":28},"wheat":{"base":16,"max":26},
                                    "maize":{"base":20,"max":32},"soybean":{"base":10,"max":16},
                                    "cotton":{"base":8,"max":14},"sugarcane":{"base":300,"max":500},
                                    "tomato":{"base":80,"max":160},"onion":{"base":60,"max":120},
                                    "groundnut":{"base":10,"max":16},"banana":{"base":200,"max":350},
                                }
                                cd        = crop_data_map.get(crop, {"base":10,"max":30})
                                yield_pct = ((predicted - cd["base"]) /
                                             (cd["max"] - cd["base"]) * 100)
                                yield_pct = max(0, min(100, round(yield_pct, 1)))
                                revenue   = round(predicted * info["market_price"])
                                cost_est  = round(revenue * 0.45)
                                profit_est= revenue - cost_est
                                rating    = get_yield_rating(yield_pct)
                                tips      = get_yield_tips(yield_pct)

                                yield_result = {
                                    "crop":            crop,
                                    "crop_name":       crop.title(),
                                    "icon":            info["icon"],
                                    "unit":            info["unit"],
                                    "season":          info["season"],
                                    "predicted_yield": predicted,
                                    "yield_pct":       yield_pct,
                                    "min_yield":       cd["base"],
                                    "max_yield":       cd["max"],
                                    "rating":          rating,
                                    "market_price":    info["market_price"],
                                    "revenue_est":     revenue,
                                    "cost_est":        cost_est,
                                    "profit_est":      profit_est,
                                    "tips":            tips,
                                }

                            except Exception as e:
                                error = f"Yield prediction failed: {str(e)}"

    return render_template(
        "farmer/yield_ai.html",
        crops=CROP_INFO,
        ai_result=ai_result,
        yield_result=yield_result,
        image_b64=image_b64,
        error=error,
    )