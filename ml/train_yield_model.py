# ============================================================
# SmartSheti AI - Crop Yield Prediction Model
# Uses REAL agricultural dataset
# ============================================================

import os
import json
import joblib
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


# ============================================================
# 1. PATHS
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DATASET_PATH = os.path.join(BASE_DIR, "yield_training.csv")

MODEL_PATH = os.path.join(BASE_DIR, "yield_model.pkl")
SCALER_PATH = os.path.join(BASE_DIR, "yield_scaler.pkl")
ENCODER_PATH = os.path.join(BASE_DIR, "yield_encoder.pkl")
RESULTS_PATH = os.path.join(BASE_DIR, "yield_model_results.json")


# ============================================================
# 2. LOAD DATASET
# ============================================================

print("=" * 60)
print("SmartSheti AI - Yield Prediction Model Training")
print("=" * 60)

print("\nLoading REAL yield dataset...")

if not os.path.exists(DATASET_PATH):
    raise FileNotFoundError(
        f"\nDataset not found:\n{DATASET_PATH}\n\n"
        "Make sure yield_training.csv is inside the ml folder."
    )

df = pd.read_csv(DATASET_PATH)

print("Dataset loaded successfully.")
print("Original shape:", df.shape)


# ============================================================
# 3. CLEAN COLUMN NAMES
# ============================================================

df.columns = df.columns.str.strip()

print("\nColumns:")
print(df.columns.tolist())


# ============================================================
# 4. CHECK REQUIRED COLUMNS
# ============================================================

required_columns = [
    "area",
    "crop",
    "Year",
    "yield_hg_ha",
    "rainfall",
    "temperature",
    "pesticides",
    "yield_quintals_acre"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(
        f"\nMissing required columns: {missing_columns}"
    )


# ============================================================
# 5. REMOVE DUPLICATES
# ============================================================

before = len(df)

df = df.drop_duplicates()

after = len(df)

print("\nDuplicates removed:", before - after)
print("Dataset shape after duplicate removal:", df.shape)


# ============================================================
# 6. CLEAN NUMERIC COLUMNS
# ============================================================

numeric_columns = [
    "Year",
    "yield_hg_ha",
    "rainfall",
    "temperature",
    "pesticides",
    "yield_quintals_acre"
]

for col in numeric_columns:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    )


# ============================================================
# 7. CLEAN TEXT COLUMNS
# ============================================================

df["area"] = df["area"].astype(str).str.strip()
df["crop"] = df["crop"].astype(str).str.strip().str.lower()


# ============================================================
# 8. REMOVE MISSING VALUES
# ============================================================

print("\nMissing values BEFORE cleaning:")

print(df[required_columns].isnull().sum())

df = df.dropna(subset=required_columns)

print("\nMissing values AFTER cleaning:")

print(df[required_columns].isnull().sum())

print("\nFinal dataset shape:", df.shape)


# ============================================================
# 9. DISPLAY CROP INFORMATION
# ============================================================

print("\n" + "=" * 60)
print("CROP DISTRIBUTION")
print("=" * 60)

print(df["crop"].value_counts())


print("\nNumber of areas:", df["area"].nunique())

print(
    "Years:",
    int(df["Year"].min()),
    "to",
    int(df["Year"].max())
)


# ============================================================
# 10. IMPORTANT:
#    TARGET = yield_quintals_acre
#
#    DO NOT USE:
#    yield_hg_ha
#
#    Because yield_hg_ha is simply another representation
#    of the same target.
# ============================================================

TARGET = "yield_quintals_acre"


# ============================================================
# 11. ENCODE CROP AND AREA
# ============================================================

print("\nEncoding crop and area...")

crop_encoder = LabelEncoder()
area_encoder = LabelEncoder()

df["crop_encoded"] = crop_encoder.fit_transform(
    df["crop"]
)

df["area_encoded"] = area_encoder.fit_transform(
    df["area"]
)


print("Number of crops:", len(crop_encoder.classes_))
print("Number of areas:", len(area_encoder.classes_))


# ============================================================
# 12. FEATURES
#
# These are the REAL features available in the dataset:
#
# crop
# area
# year
# rainfall
# temperature
# pesticides
#
# Target:
# yield_quintals_acre
# ============================================================

FEATURES = [
    "crop_encoded",
    "area_encoded",
    "Year",
    "rainfall",
    "temperature",
    "pesticides"
]

X = df[FEATURES]

y = df[TARGET]


# ============================================================
# 13. TRAIN / TEST SPLIT
# ============================================================

print("\nSplitting dataset...")

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42
)

print("Training samples:", len(X_train))
print("Testing samples:", len(X_test))


# ============================================================
# 14. FEATURE SCALING
# ============================================================

print("\nScaling features...")

scaler = StandardScaler()

X_train_scaled = scaler.fit_transform(X_train)

X_test_scaled = scaler.transform(X_test)


# ============================================================
# 15. RANDOM FOREST
# ============================================================

print("\nTraining Random Forest...")

random_forest = RandomForestRegressor(
    n_estimators=300,
    max_depth=None,
    min_samples_split=2,
    min_samples_leaf=1,
    random_state=42,
    n_jobs=-1
)

random_forest.fit(
    X_train_scaled,
    y_train
)

rf_prediction = random_forest.predict(
    X_test_scaled
)


rf_mae = mean_absolute_error(
    y_test,
    rf_prediction
)

rf_rmse = mean_squared_error(
    y_test,
    rf_prediction
) ** 0.5

rf_r2 = r2_score(
    y_test,
    rf_prediction
)


print(
    f"Random Forest: "
    f"MAE={rf_mae:.4f}, "
    f"RMSE={rf_rmse:.4f}, "
    f"R²={rf_r2:.4f}"
)


# ============================================================
# 16. GRADIENT BOOSTING
# ============================================================

print("\nTraining Gradient Boosting...")

gradient_boosting = GradientBoostingRegressor(
    n_estimators=200,
    learning_rate=0.05,
    max_depth=5,
    random_state=42
)

gradient_boosting.fit(
    X_train_scaled,
    y_train
)

gb_prediction = gradient_boosting.predict(
    X_test_scaled
)


gb_mae = mean_absolute_error(
    y_test,
    gb_prediction
)

gb_rmse = mean_squared_error(
    y_test,
    gb_prediction
) ** 0.5

gb_r2 = r2_score(
    y_test,
    gb_prediction
)


print(
    f"Gradient Boosting: "
    f"MAE={gb_mae:.4f}, "
    f"RMSE={gb_rmse:.4f}, "
    f"R²={gb_r2:.4f}"
)


# ============================================================
# 17. LINEAR REGRESSION
# ============================================================

print("\nTraining Linear Regression...")

linear_regression = LinearRegression()

linear_regression.fit(
    X_train_scaled,
    y_train
)

lr_prediction = linear_regression.predict(
    X_test_scaled
)


lr_mae = mean_absolute_error(
    y_test,
    lr_prediction
)

lr_rmse = mean_squared_error(
    y_test,
    lr_prediction
) ** 0.5

lr_r2 = r2_score(
    y_test,
    lr_prediction
)


print(
    f"Linear Regression: "
    f"MAE={lr_mae:.4f}, "
    f"RMSE={lr_rmse:.4f}, "
    f"R²={lr_r2:.4f}"
)


# ============================================================
# 18. COMPARE MODELS
# ============================================================

print("\n" + "=" * 60)
print("MODEL COMPARISON")
print("=" * 60)

results = {
    "Random Forest": {
        "MAE": rf_mae,
        "RMSE": rf_rmse,
        "R2": rf_r2
    },

    "Gradient Boosting": {
        "MAE": gb_mae,
        "RMSE": gb_rmse,
        "R2": gb_r2
    },

    "Linear Regression": {
        "MAE": lr_mae,
        "RMSE": lr_rmse,
        "R2": lr_r2
    }
}


for model_name, metrics in results.items():

    print(
        f"\n{model_name}"
    )

    print(
        f"  MAE  : {metrics['MAE']:.4f}"
    )

    print(
        f"  RMSE : {metrics['RMSE']:.4f}"
    )

    print(
        f"  R²   : {metrics['R2']:.4f}"
    )


# ============================================================
# 19. SELECT BEST MODEL
# ============================================================

best_model_name = max(
    results,
    key=lambda name: results[name]["R2"]
)


if best_model_name == "Random Forest":

    best_model = random_forest

elif best_model_name == "Gradient Boosting":

    best_model = gradient_boosting

else:

    best_model = linear_regression


best_r2 = results[best_model_name]["R2"]


print("\n" + "=" * 60)

print(
    f"BEST MODEL: {best_model_name}"
)

print(
    f"R² = {best_r2:.4f}"
)

print("=" * 60)


# ============================================================
# 20. SAVE MODEL
# ============================================================

print("\nSaving model files...")


joblib.dump(
    best_model,
    MODEL_PATH
)


joblib.dump(
    scaler,
    SCALER_PATH
)


# Save BOTH encoders because we need both crop and area
encoder_data = {
    "crop_encoder": crop_encoder,
    "area_encoder": area_encoder
}

joblib.dump(
    encoder_data,
    ENCODER_PATH
)


# ============================================================
# 21. SAVE TRAINING RESULTS
# ============================================================

model_results = {

    "dataset": "yield_training.csv",

    "dataset_rows": int(len(df)),

    "dataset_columns": required_columns,

    "features": FEATURES,

    "target": TARGET,

    "number_of_crops": int(
        df["crop"].nunique()
    ),

    "number_of_areas": int(
        df["area"].nunique()
    ),

    "year_range": {
        "min": int(df["Year"].min()),
        "max": int(df["Year"].max())
    },

    "models": results,

    "best_model": best_model_name,

    "best_r2": best_r2
}


with open(
    RESULTS_PATH,
    "w",
    encoding="utf-8"
) as f:

    json.dump(
        model_results,
        f,
        indent=4
    )


# ============================================================
# 22. FINAL MESSAGE
# ============================================================

print("\n" + "=" * 60)
print("TRAINING COMPLETED SUCCESSFULLY")
print("=" * 60)

print("\nSaved files:")

print(
    "1.",
    MODEL_PATH
)

print(
    "2.",
    SCALER_PATH
)

print(
    "3.",
    ENCODER_PATH
)

print(
    "4.",
    RESULTS_PATH
)

print("\nTarget:")
print("yield_quintals_acre")

print("\nFeatures used:")

for feature in FEATURES:
    print("-", feature)

print("\nNo synthetic data was used.")
print("Real agricultural dataset was used.")

print("\nDone.")