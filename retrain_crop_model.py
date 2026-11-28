"""
retrain_crop_model.py

Retrains SmartSheti's crop recommendation model using the Kaggle
Crop_recommendation.csv dataset, matching the exact feature order and
artifact paths expected by routes/farmer.py + config.py:

    ML_MODEL_PATH   = ml/crop_model.pkl
    ML_SCALER_PATH  = ml/scaler.pkl
    ML_ENCODER_PATH = ml/label_encoder.pkl

    Feature order used at prediction time (routes/farmer.py):
        [nitrogen, phosphorus, potassium, temperature, humidity, rainfall, ph]

Run this from your project root (E:\\projects\\SmartSheti):

    python retrain_crop_model.py

After it finishes, RESTART your Flask server -- the app caches the model
in memory on first use (_model_cache), so it won't pick up the new files
until the process restarts.
"""

import os
import shutil
import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report

# ------------------------------------------------------------------
# CONFIG -- adjust CSV_PATH if your file lives somewhere else
# ------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Prefer the copy at project root; fall back to dataset/ if needed
CSV_CANDIDATES = [
    os.path.join(BASE_DIR, "Crop_recommendation.csv"),
    os.path.join(BASE_DIR, "dataset", "Crop_recommendation.csv"),
]

MODEL_PATH = os.path.join(BASE_DIR, "ml", "crop_model.pkl")
SCALER_PATH = os.path.join(BASE_DIR, "ml", "scaler.pkl")
ENCODER_PATH = os.path.join(BASE_DIR, "ml", "label_encoder.pkl")

# The EXACT order routes/farmer.py builds its feature array in.
# This must match, or predictions will be silently wrong.
FEATURE_ORDER = [
    "N", "P", "K", "temperature", "humidity", "rainfall", "ph"
]


def find_csv():
    for path in CSV_CANDIDATES:
        if os.path.exists(path):
            return path
    raise FileNotFoundError(
        "Could not find Crop_recommendation.csv in expected locations:\n"
        + "\n".join(CSV_CANDIDATES)
    )


def backup_existing_artifacts():
    """Copy current model/scaler/encoder into a timestamped backup folder
    before overwriting, so you can roll back if anything looks wrong."""

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_dir = os.path.join(BASE_DIR, "ml", f"backup_{stamp}")
    os.makedirs(backup_dir, exist_ok=True)

    for path in (MODEL_PATH, SCALER_PATH, ENCODER_PATH):
        if os.path.exists(path):
            shutil.copy2(path, backup_dir)

    print(f"[backup] Existing artifacts (if any) backed up to: {backup_dir}")


def load_dataset():
    csv_path = find_csv()
    print(f"[data] Loading dataset from: {csv_path}")

    df = pd.read_csv(csv_path)

    # Normalize column names to be forgiving about capitalization/spacing
    df.columns = [c.strip() for c in df.columns]
    lower_map = {c.lower(): c for c in df.columns}

    required_lower = ["n", "p", "k", "temperature", "humidity", "ph", "rainfall", "label"]
    missing = [c for c in required_lower if c not in lower_map]
    if missing:
        raise ValueError(
            f"CSV is missing expected columns (case-insensitive): {missing}\n"
            f"Found columns: {list(df.columns)}"
        )

    # Rebuild a clean dataframe with canonical column names
    clean = pd.DataFrame({
        "N": df[lower_map["n"]],
        "P": df[lower_map["p"]],
        "K": df[lower_map["k"]],
        "temperature": df[lower_map["temperature"]],
        "humidity": df[lower_map["humidity"]],
        "rainfall": df[lower_map["rainfall"]],
        "ph": df[lower_map["ph"]],
        "label": df[lower_map["label"]].astype(str).str.strip().str.lower(),
    })

    print(f"[data] {len(clean)} rows, {clean['label'].nunique()} unique crop classes")
    return clean


def main():
    backup_existing_artifacts()

    df = load_dataset()

    X = df[FEATURE_ORDER].values
    y_raw = df["label"].values

    encoder = LabelEncoder()
    y = encoder.fit_transform(y_raw)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    print("[train] Training RandomForestClassifier...")
    model = RandomForestClassifier(
        n_estimators=300,
        max_depth=None,
        min_samples_split=2,
        random_state=42,
        n_jobs=-1,
    )
    model.fit(X_train_scaled, y_train)

    # ---- Evaluation ----
    y_pred = model.predict(X_test_scaled)
    test_acc = accuracy_score(y_test, y_pred)

    cv_scores = cross_val_score(model, X_train_scaled, y_train, cv=5, n_jobs=-1)

    print(f"\n[eval] Test accuracy: {test_acc * 100:.2f}%")
    print(f"[eval] 5-fold CV accuracy: {cv_scores.mean() * 100:.2f}% (+/- {cv_scores.std() * 100:.2f}%)")
    print("\n[eval] Classification report:")
    print(classification_report(y_test, y_pred, target_names=encoder.classes_))

    # ---- Save artifacts ----
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    joblib.dump(encoder, ENCODER_PATH)

    print(f"\n[save] Model   -> {MODEL_PATH}")
    print(f"[save] Scaler  -> {SCALER_PATH}")
    print(f"[save] Encoder -> {ENCODER_PATH}")
    print("\nDone. RESTART your Flask server for the new model to load.")


if __name__ == "__main__":
    main()