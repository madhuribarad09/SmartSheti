"""
ml/prepare_yield_dataset.py

Prepares the real Kaggle/FAOSTAT yield dataset
for the SmartSheti AI Yield Prediction model.
"""

import pandas as pd
import os

# ---------------------------------------------------------
# 1. File paths
# ---------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

INPUT_FILE = os.path.join(BASE_DIR, "ml", "yield.csv")
OUTPUT_FILE = os.path.join(BASE_DIR, "ml", "yield_cleaned.csv")


# ---------------------------------------------------------
# 2. Load original dataset
# ---------------------------------------------------------

print("Loading original yield dataset...")

df = pd.read_csv(INPUT_FILE)

print(f"Original dataset shape: {df.shape}")


# ---------------------------------------------------------
# 3. Keep only useful columns
# ---------------------------------------------------------

df = df[
    [
        "Area",
        "Item",
        "Year",
        "Unit",
        "Value"
    ]
].copy()


# ---------------------------------------------------------
# 4. Keep crops available in SmartSheti
# ---------------------------------------------------------

CROP_MAPPING = {
    "Maize": "maize",
    "Rice, paddy": "rice",
    "Wheat": "wheat",
    "Soybeans": "soybean",
}

df = df[df["Item"].isin(CROP_MAPPING.keys())].copy()


# ---------------------------------------------------------
# 5. Rename columns
# ---------------------------------------------------------

df.rename(
    columns={
        "Area": "area",
        "Item": "crop",
        "Year": "year",
        "Value": "yield_hg_ha",
    },
    inplace=True
)


# ---------------------------------------------------------
# 6. Convert crop names to SmartSheti names
# ---------------------------------------------------------

df["crop"] = df["crop"].map(CROP_MAPPING)


# ---------------------------------------------------------
# 7. Convert hg/ha to quintals/acre
#
# 1 quintal = 100 kg
# 1 hectare = 2.47105 acres
#
# hg/ha -> kg/ha -> quintals/ha -> quintals/acre
# ---------------------------------------------------------

df["yield_quintals_acre"] = (
    df["yield_hg_ha"] / 100000
) * 2.47105


# ---------------------------------------------------------
# 8. Round values
# ---------------------------------------------------------

df["yield_quintals_acre"] = df["yield_quintals_acre"].round(2)


# ---------------------------------------------------------
# 9. Remove unnecessary Unit column
# ---------------------------------------------------------

df.drop(columns=["Unit"], errors="ignore", inplace=True)


# ---------------------------------------------------------
# 10. Remove duplicate records
# ---------------------------------------------------------

before = len(df)

df.drop_duplicates(
    subset=["area", "crop", "year"],
    inplace=True
)

after = len(df)

print(f"Duplicates removed: {before - after}")


# ---------------------------------------------------------
# 11. Sort dataset
# ---------------------------------------------------------

df.sort_values(
    by=["crop", "area", "year"],
    inplace=True
)


# ---------------------------------------------------------
# 12. Reset index
# ---------------------------------------------------------

df.reset_index(drop=True, inplace=True)


# ---------------------------------------------------------
# 13. Save cleaned dataset
# ---------------------------------------------------------

df.to_csv(
    OUTPUT_FILE,
    index=False
)


# ---------------------------------------------------------
# 14. Display information
# ---------------------------------------------------------

print("\n========================================")
print("CLEANED DATASET")
print("========================================")

print(f"Shape: {df.shape}")

print("\nColumns:")
print(df.columns.tolist())

print("\nCrops:")
print(df["crop"].value_counts())

print("\nNumber of areas:")
print(df["area"].nunique())

print("\nYears:")
print(df["year"].min(), "to", df["year"].max())

print("\nMissing values:")
print(df.isnull().sum())

print("\nFirst 10 rows:")
print(df.head(10).to_string(index=False))

print("\nAverage yield by crop:")
print(
    df.groupby("crop")["yield_quintals_acre"]
    .mean()
    .round(2)
)

print("\n========================================")
print(f"Saved to: {OUTPUT_FILE}")
print("========================================")