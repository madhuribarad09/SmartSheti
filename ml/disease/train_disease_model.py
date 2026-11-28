import os
import json
import tensorflow as tf
from tensorflow.keras import layers, models
from tensorflow.keras.applications import MobileNetV2
from tensorflow.keras.applications.mobilenet_v2 import preprocess_input


# ============================================================
# 1. DATASET PATH
# ============================================================

# CHANGE THIS PATH if your Windows username/path is different.
DATASET_PATH = r"E:\projects\SmartSheti\dataset\PlantVillage"

TRAIN_DIR = os.path.join(DATASET_PATH, "train")
VAL_DIR = os.path.join(DATASET_PATH, "val")


# ============================================================
# 2. OUTPUT FILES
# ============================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

MODEL_PATH = os.path.join(
    BASE_DIR,
    "disease_model.keras"
)

LABELS_PATH = os.path.join(
    BASE_DIR,
    "disease_labels.json"
)


# ============================================================
# 3. TRAINING SETTINGS
# ============================================================

IMAGE_SIZE = (224, 224)
BATCH_SIZE = 32
EPOCHS = 10


# ============================================================
# 4. CHECK DATASET FOLDERS
# ============================================================

print("=" * 60)
print("PLANT DISEASE DETECTION MODEL")
print("=" * 60)

print("\nDataset path:")
print(DATASET_PATH)

if not os.path.exists(TRAIN_DIR):
    raise FileNotFoundError(
        f"\nTraining folder not found:\n{TRAIN_DIR}\n"
        "Please check DATASET_PATH."
    )

if not os.path.exists(VAL_DIR):
    raise FileNotFoundError(
        f"\nValidation folder not found:\n{VAL_DIR}\n"
        "Please check DATASET_PATH."
    )


# ============================================================
# 5. LOAD TRAINING DATA
# ============================================================

print("\nLoading training images...")

train_dataset = tf.keras.utils.image_dataset_from_directory(
    TRAIN_DIR,
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    shuffle=True
)


# ============================================================
# 6. LOAD VALIDATION DATA
# ============================================================

print("\nLoading validation images...")

val_dataset = tf.keras.utils.image_dataset_from_directory(
    VAL_DIR,
    image_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    shuffle=False
)


# ============================================================
# 7. GET CLASS LABELS
# ============================================================

class_names = train_dataset.class_names

print("\n" + "=" * 60)
print("DISEASE CLASSES")
print("=" * 60)

for number, class_name in enumerate(class_names):
    print(f"{number:2d} : {class_name}")

print("\nTotal classes:", len(class_names))


# ============================================================
# 8. CHECK TRAIN/VALIDATION CLASSES
# ============================================================

if class_names != val_dataset.class_names:
    raise ValueError(
        "\nTraining and validation classes do not match."
    )

print("Train/validation classes match.")


# ============================================================
# 9. SAVE LABELS
# ============================================================

with open(LABELS_PATH, "w", encoding="utf-8") as file:
    json.dump(class_names, file, indent=4)

print("\nLabels saved to:")
print(LABELS_PATH)


# ============================================================
# 10. IMPROVE DATA PIPELINE
# ============================================================

AUTOTUNE = tf.data.AUTOTUNE

train_dataset = train_dataset.prefetch(
    buffer_size=AUTOTUNE
)

val_dataset = val_dataset.prefetch(
    buffer_size=AUTOTUNE
)


# ============================================================
# 11. DATA AUGMENTATION
# ============================================================

data_augmentation = tf.keras.Sequential([
    layers.RandomFlip("horizontal"),
    layers.RandomRotation(0.1),
    layers.RandomZoom(0.1),
])


# ============================================================
# 12. MOBILE NET V2 BASE MODEL
# ============================================================

print("\nLoading MobileNetV2...")

base_model = MobileNetV2(
    input_shape=(224, 224, 3),
    include_top=False,
    weights="imagenet"
)

# Freeze the pretrained model initially.
base_model.trainable = False


# ============================================================
# 13. BUILD DISEASE CLASSIFICATION MODEL
# ============================================================

model = models.Sequential([
    layers.Input(shape=(224, 224, 3)),

    data_augmentation,

    layers.Lambda(preprocess_input),

    base_model,

    layers.GlobalAveragePooling2D(),

    layers.Dropout(0.2),

    layers.Dense(
        len(class_names),
        activation="softmax"
    )
])


# ============================================================
# 14. COMPILE MODEL
# ============================================================

model.compile(
    optimizer="adam",
    loss="sparse_categorical_crossentropy",
    metrics=["accuracy"]
)


# ============================================================
# 15. DISPLAY MODEL
# ============================================================

print("\nModel created successfully.")

model.summary()


# ============================================================
# 16. TRAIN MODEL
# ============================================================

print("\n" + "=" * 60)
print("STARTING TRAINING")
print("=" * 60)

history = model.fit(
    train_dataset,
    validation_data=val_dataset,
    epochs=EPOCHS
)


# ============================================================
# 17. SAVE MODEL
# ============================================================

print("\nSaving disease model...")

model.save(MODEL_PATH)


# ============================================================
# 18. FINAL RESULTS
# ============================================================

final_train_accuracy = history.history["accuracy"][-1]
final_val_accuracy = history.history["val_accuracy"][-1]

print("\n" + "=" * 60)
print("TRAINING COMPLETED")
print("=" * 60)

print(f"Final training accuracy   : {final_train_accuracy * 100:.2f}%")
print(f"Final validation accuracy : {final_val_accuracy * 100:.2f}%")

print("\nModel saved at:")
print(MODEL_PATH)

print("\nLabels saved at:")
print(LABELS_PATH)

print("\nDisease model is ready.")