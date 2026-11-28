import pandas as pd
import joblib
import json
import os

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, classification_report

# Correct paths for Windows
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "dataset", "Crop_recommendation.csv")
MODEL_DIR = os.path.join(BASE_DIR, "ml")

print("Looking for dataset at:", DATA_PATH)

df = pd.read_csv(DATA_PATH)
print("Dataset loaded! Rows:", len(df))

FEATURES = ["N", "P", "K", "temperature", "humidity", "rainfall", "ph"]
X = df[FEATURES]
y = df["label"]

le = LabelEncoder()
y_enc = le.fit_transform(y)

X_train, X_test, y_train, y_test = train_test_split(
    X, y_enc, test_size=0.2, random_state=42, stratify=y_enc
)

scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)
X_test_scaled = scaler.transform(X_test)

models = {
    "Decision Tree":      DecisionTreeClassifier(max_depth=10, random_state=42),
    "Random Forest":      RandomForestClassifier(n_estimators=200, max_depth=12, random_state=42),
    "SVM":                SVC(kernel="rbf", C=10, gamma="scale", probability=True, random_state=42),
    "Gradient Boosting":  GradientBoostingClassifier(n_estimators=150, max_depth=4, random_state=42),
}

results = {}
best_name, best_model, best_acc = None, None, -1

for name, model in models.items():
    print(f"Training {name}...")
    model.fit(X_train_scaled, y_train)
    preds = model.predict(X_test_scaled)
    acc = accuracy_score(y_test, preds)
    results[name] = round(acc * 100, 2)
    print(f"  {name}: {acc * 100:.2f}%")
    if acc > best_acc:
        best_acc = acc
        best_name = name
        best_model = model

print(f"\nBest model: {best_name} ({best_acc * 100:.2f}%)")

# Save model files into ml/ folder
joblib.dump(best_model, os.path.join(MODEL_DIR, "crop_model.pkl"))
joblib.dump(scaler,     os.path.join(MODEL_DIR, "scaler.pkl"))
joblib.dump(le,         os.path.join(MODEL_DIR, "label_encoder.pkl"))

with open(os.path.join(MODEL_DIR, "model_results.json"), "w") as f:
    json.dump({
        "results": results,
        "best_model": best_name,
        "best_accuracy": round(best_acc * 100, 2)
    }, f, indent=2)

print("\nSaved successfully:")
print(" - ml/crop_model.pkl")
print(" - ml/scaler.pkl")
print(" - ml/label_encoder.pkl")
print(" - ml/model_results.json")