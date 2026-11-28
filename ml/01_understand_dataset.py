import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)


# --------------------------------------------------
# 1. LOAD DATASET
# --------------------------------------------------

df = pd.read_csv("dataset/Crop_recommendation.csv")

print("First 5 rows:")
print(df.head())

print("\nDataset shape:")
print(df.shape)

print("\nColumn names:")
print(df.columns)

print("\nDataset information:")
df.info()

print("\nStatistical summary:")
print(df.describe())


# --------------------------------------------------
# 2. SEPARATE FEATURES (X) AND TARGET (y)
# --------------------------------------------------

FEATURES = [
    "N",
    "P",
    "K",
    "temperature",
    "humidity",
    "rainfall",
    "ph"
]

X = df[FEATURES]
y = df["label"]

print("\nX shape:", X.shape)
print("y shape:", y.shape)


# --------------------------------------------------
# 3. SPLIT DATA INTO TRAINING AND TESTING
# --------------------------------------------------

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42,
    stratify=y
)

print("\nTraining and testing data:")
print("X_train:", X_train.shape)
print("X_test:", X_test.shape)
print("y_train:", y_train.shape)
print("y_test:", y_test.shape)


# --------------------------------------------------
# 4. CREATE RANDOM FOREST MODEL
# --------------------------------------------------

model = RandomForestClassifier(
    n_estimators=100,
    random_state=42
)


# --------------------------------------------------
# 5. TRAIN THE MODEL
# --------------------------------------------------

model.fit(X_train, y_train)

print("\nModel training completed!")


# --------------------------------------------------
# 6. MAKE PREDICTIONS
# --------------------------------------------------

predictions = model.predict(X_test)

print("\nFirst 10 predictions:")
print(predictions[:10])


# --------------------------------------------------
# 7. CALCULATE ACCURACY
# --------------------------------------------------

accuracy = accuracy_score(y_test, predictions)

print("\nAccuracy:", accuracy)
print("Accuracy percentage:", accuracy * 100, "%")


# --------------------------------------------------
# 8. CLASSIFICATION REPORT
# --------------------------------------------------

print("\nClassification Report:")
print(classification_report(y_test, predictions))


# --------------------------------------------------
# 9. CONFUSION MATRIX
# --------------------------------------------------

print("\nConfusion Matrix:")

cm = confusion_matrix(y_test, predictions)

print(cm)