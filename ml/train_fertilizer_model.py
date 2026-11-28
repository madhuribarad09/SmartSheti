"""
train_fertilizer_model.py (v2 - XGBoost + feature engineering)

Same dataset and target as v1, but:
  - adds engineered features (N:P:K ratios, soil+crop combo)
  - uses XGBoost instead of RandomForest
  - keeps the same metrics (top-1 / top-3 accuracy) so results are
    directly comparable to the v1 run

Requires: pip install xgboost

Usage:
    python train_fertilizer_model.py
"""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, top_k_accuracy_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "fertilizer_dataset"
TRAIN_CSV = DATA_DIR / "train.csv"

MODEL_OUT = SCRIPT_DIR / "fertilizer_model.pkl"
ENCODERS_OUT = SCRIPT_DIR / "fertilizer_encoders.pkl"
META_OUT = SCRIPT_DIR / "fertilizer_model_meta.json"

NUMERIC_FEATURES = ["Temparature", "Humidity", "Moisture", "Nitrogen", "Potassium", "Phosphorous"]
CATEGORICAL_FEATURES = ["Soil Type", "Crop Type"]
TARGET_COL = "Fertilizer Name"

RANDOM_STATE = 42
TEST_SIZE = 0.15


def load_data() -> pd.DataFrame:
    print(f"Loading {TRAIN_CSV} ...")
    df = pd.read_csv(TRAIN_CSV)
    print(f"  {len(df):,} rows, {len(df.columns)} columns")

    missing = df.isnull().sum()
    if missing.any():
        df = df.dropna()
        print(f"  dropped rows with missing values, {len(df):,} rows remain")

    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add ratio and interaction features that might expose signal
    RandomForest's raw-value splits could have missed."""
    eps = 1e-6  # avoid divide-by-zero

    df["N_to_P"] = df["Nitrogen"] / (df["Phosphorous"] + eps)
    df["N_to_K"] = df["Nitrogen"] / (df["Potassium"] + eps)
    df["P_to_K"] = df["Phosphorous"] / (df["Potassium"] + eps)
    df["NPK_sum"] = df["Nitrogen"] + df["Phosphorous"] + df["Potassium"]
    df["temp_humidity"] = df["Temparature"] * df["Humidity"]
    df["moisture_deficit"] = df["Humidity"] - df["Moisture"]
    df["soil_crop_combo"] = df["Soil Type"].astype(str) + "_" + df["Crop Type"].astype(str)

    return df


def encode_features(df: pd.DataFrame):
    encoders = {}

    all_categorical = CATEGORICAL_FEATURES + ["soil_crop_combo"]
    for col in all_categorical:
        le = LabelEncoder()
        df[col + "_enc"] = le.fit_transform(df[col])
        encoders[col] = le

    target_le = LabelEncoder()
    df[TARGET_COL + "_enc"] = target_le.fit_transform(df[TARGET_COL])
    encoders[TARGET_COL] = target_le

    engineered = ["N_to_P", "N_to_K", "P_to_K", "NPK_sum", "temp_humidity", "moisture_deficit"]
    feature_cols = NUMERIC_FEATURES + engineered + [c + "_enc" for c in all_categorical]

    X = df[feature_cols]
    y = df[TARGET_COL + "_enc"]

    return X, y, encoders, feature_cols


def train_model(X_train, y_train, n_classes):
    print("Training XGBoost classifier ...")
    model = XGBClassifier(
        n_estimators=400,
        max_depth=8,
        learning_rate=0.08,
        subsample=0.8,
        colsample_bytree=0.8,
        objective="multi:softprob",
        num_class=n_classes,
        eval_metric="mlogloss",
        n_jobs=-1,
        random_state=RANDOM_STATE,
        tree_method="hist",
    )
    start = time.time()
    model.fit(X_train, y_train)
    print(f"  done in {time.time() - start:.1f}s")
    return model


def evaluate_model(model, X_val, y_val, class_names):
    preds = model.predict(X_val)
    probs = model.predict_proba(X_val)

    top1 = accuracy_score(y_val, preds)
    top3 = top_k_accuracy_score(y_val, probs, k=3, labels=np.arange(len(class_names)))

    print(f"\nTop-1 accuracy: {top1:.4f}")
    print(f"Top-3 accuracy (MAP@3-relevant): {top3:.4f}\n")
    print(classification_report(y_val, preds, target_names=class_names, zero_division=0))

    return {"top1_accuracy": top1, "top3_accuracy": top3}


def main():
    df = load_data()
    df = engineer_features(df)
    X, y, encoders, feature_cols = encode_features(df)

    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
    )
    print(f"Train: {len(X_train):,} rows | Validation: {len(X_val):,} rows")
    print(f"Features used ({len(feature_cols)}): {feature_cols}")

    class_names = encoders[TARGET_COL].classes_
    model = train_model(X_train, y_train, n_classes=len(class_names))

    metrics = evaluate_model(model, X_val, y_val, class_names)

    importances = sorted(zip(feature_cols, model.feature_importances_), key=lambda x: -x[1])
    print("Feature importances:")
    for name, imp in importances:
        print(f"  {name:20s} {imp:.4f}")

    joblib.dump(model, MODEL_OUT)
    joblib.dump(encoders, ENCODERS_OUT)

    meta = {
        "feature_order": feature_cols,
        "classes": list(class_names),
        "metrics": metrics,
        "n_train_rows": len(X_train),
        "n_val_rows": len(X_val),
        "model_type": "xgboost_v2_engineered_features",
    }
    META_OUT.write_text(json.dumps(meta, indent=2))

    print(f"\nSaved model      -> {MODEL_OUT}")
    print(f"Saved encoders   -> {ENCODERS_OUT}")
    print(f"Saved metadata   -> {META_OUT}")

    print("\n--- Comparison to v1 (RandomForest, no engineered features) ---")
    print("v1: top-1 = 0.1804, top-3 = 0.4940")
    print(f"v2: top-1 = {metrics['top1_accuracy']:.4f}, top-3 = {metrics['top3_accuracy']:.4f}")


if __name__ == "__main__":
    main()