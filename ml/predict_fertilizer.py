"""
predict_fertilizer.py

Loads the trained fertilizer model and exposes a single function,
recommend_fertilizer(), for SmartSheti to call.

Usage:
    from predict_fertilizer import recommend_fertilizer

    result = recommend_fertilizer(
        temperature=28,
        humidity=62,
        moisture=45,
        soil_type="Loamy",
        crop_type="Sugarcane",
        nitrogen=12,
        potassium=0,
        phosphorous=36,
    )
    # result -> {"recommendation": "DAP", "top_3": [("DAP", 0.71), ("Urea", 0.14), ...]}
"""

from pathlib import Path

import joblib

SCRIPT_DIR = Path(__file__).resolve().parent
MODEL_PATH = SCRIPT_DIR / "fertilizer_model.pkl"
ENCODERS_PATH = SCRIPT_DIR / "fertilizer_encoders.pkl"

_model = None
_encoders = None


def _load():
    global _model, _encoders
    if _model is None:
        _model = joblib.load(MODEL_PATH)
        _encoders = joblib.load(ENCODERS_PATH)
    return _model, _encoders


def recommend_fertilizer(
    temperature: float,
    humidity: float,
    moisture: float,
    soil_type: str,
    crop_type: str,
    nitrogen: float,
    potassium: float,
    phosphorous: float,
    top_k: int = 3,
):
    model, encoders = _load()

    soil_le = encoders["Soil Type"]
    crop_le = encoders["Crop Type"]
    target_le = encoders["Fertilizer Name"]

    # Unseen category handling: fall back to "unknown" gracefully instead of crashing
    if soil_type not in soil_le.classes_:
        raise ValueError(
            f"Unrecognized Soil Type '{soil_type}'. Known values: {list(soil_le.classes_)}"
        )
    if crop_type not in crop_le.classes_:
        raise ValueError(
            f"Unrecognized Crop Type '{crop_type}'. Known values: {list(crop_le.classes_)}"
        )

    soil_enc = soil_le.transform([soil_type])[0]
    crop_enc = crop_le.transform([crop_type])[0]

    # Must match feature_cols order used in train_fertilizer_model.py:
    # [Temparature, Humidity, Moisture, Nitrogen, Potassium, Phosphorous, Soil Type_enc, Crop Type_enc]
    features = [[temperature, humidity, moisture, nitrogen, potassium, phosphorous, soil_enc, crop_enc]]

    probs = model.predict_proba(features)[0]
    ranked = sorted(zip(model.classes_, probs), key=lambda x: -x[1])[:top_k]
    ranked_named = [(target_le.inverse_transform([cls])[0], float(p)) for cls, p in ranked]

    return {
        "recommendation": ranked_named[0][0],
        "top_3": ranked_named,
    }


if __name__ == "__main__":
    # quick manual smoke test
    result = recommend_fertilizer(
        temperature=28,
        humidity=62,
        moisture=45,
        soil_type="Loamy",
        crop_type="Sugarcane",
        nitrogen=12,
        potassium=0,
        phosphorous=36,
    )
    print(result)