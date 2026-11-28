import os
import json
import numpy as np
import tensorflow as tf
from PIL import Image

from tensorflow.keras.applications.mobilenet_v2 import preprocess_input


# ============================================================
# 1. PATHS
# ============================================================

BASE_DIR = os.path.abspath(
    os.path.dirname(__file__)
)

MODEL_PATH = os.path.join(
    BASE_DIR,
    "disease_model.keras"
)

LABELS_PATH = os.path.join(
    BASE_DIR,
    "disease_labels.json"
)


# ============================================================
# 2. LOAD MODEL
# ============================================================

print("Loading Plant Disease Detection model...")

model = tf.keras.models.load_model(
    MODEL_PATH,
    custom_objects={
        "preprocess_input": preprocess_input
    }
)

print("Disease model loaded successfully.")


# ============================================================
# 3. LOAD DISEASE LABELS
# ============================================================

with open(
    LABELS_PATH,
    "r",
    encoding="utf-8"
) as file:

    class_names = json.load(file)


print("Number of disease classes:", len(class_names))


# ============================================================
# 4. SUPPORTED CROPS
# ============================================================

SUPPORTED_CROPS = sorted(
    list(
        set(
            label.split("___", 1)[0]
            for label in class_names
            if "___" in label
        )
    )
)


# ============================================================
# 5. NORMALIZE CROP NAME
# ============================================================

def normalize_crop_name(crop_name):

    if not crop_name:
        return None

    crop_name = str(crop_name).strip().lower()

    replacements = {
        "apple": "Apple",
        "blueberry": "Blueberry",
        "cherry": "Cherry",
        "corn": "Corn_(maize)",
        "corn maize": "Corn_(maize)",
        "corn_(maize)": "Corn_(maize)",
        "grape": "Grape",
        "orange": "Orange",
        "peach": "Peach",
        "pepper": "Pepper,_bell",
        "pepper bell": "Pepper,_bell",
        "pepper,_bell": "Pepper,_bell",
        "potato": "Potato",
        "raspberry": "Raspberry",
        "soybean": "Soybean",
        "squash": "Squash",
        "strawberry": "Strawberry",
        "tomato": "Tomato",
    }

    return replacements.get(
        crop_name,
        crop_name
    )


# ============================================================
# 6. DISPLAY NAME
# ============================================================

def clean_name(name):

    name = name.replace("_", " ")
    name = name.replace("(", "")
    name = name.replace(")", "")
    name = name.replace(",", " ")

    # Remove repeated spaces
    name = " ".join(name.split())

    return name.strip()


# ============================================================
# 7. GET CROP FROM LABEL
# ============================================================

def get_crop_from_label(label):

    if "___" in label:

        crop_name = label.split(
            "___",
            1
        )[0]

        return clean_name(crop_name)

    return "Unknown"


# ============================================================
# 8. GET DISEASE FROM LABEL
# ============================================================

def get_disease_from_label(label):

    if "___" in label:

        disease_name = label.split(
            "___",
            1
        )[1]

        return clean_name(disease_name)

    return clean_name(label)


# ============================================================
# 9. MAIN PREDICTION FUNCTION
# ============================================================

def predict_disease(
    image_path,
    selected_crop=None
):

    # --------------------------------------------------------
    # CHECK IMAGE
    # --------------------------------------------------------

    if not os.path.exists(image_path):

        raise FileNotFoundError(
            f"Image not found: {image_path}"
        )


    # --------------------------------------------------------
    # OPEN IMAGE
    # --------------------------------------------------------

    image = Image.open(
        image_path
    ).convert("RGB")


    # --------------------------------------------------------
    # RESIZE IMAGE
    # --------------------------------------------------------

    image = image.resize(
        (224, 224)
    )


    # --------------------------------------------------------
    # CONVERT TO NUMPY
    # --------------------------------------------------------

    image_array = np.asarray(
        image,
        dtype=np.float32
    )


    # --------------------------------------------------------
    # ADD BATCH DIMENSION
    # --------------------------------------------------------

    image_array = np.expand_dims(
        image_array,
        axis=0
    )


    # --------------------------------------------------------
    # MODEL PREDICTION
    #
    # IMPORTANT:
    # The model already contains:
    #
    # Lambda(preprocess_input)
    #
    # Therefore we DO NOT call preprocess_input here.
    # --------------------------------------------------------

    predictions = model.predict(
        image_array,
        verbose=0
    )[0]


    # ========================================================
    # 10. NORMALIZE SELECTED CROP
    # ========================================================

    selected_crop_normalized = normalize_crop_name(
        selected_crop
    )


    # ========================================================
    # 11. FILTER CLASSES BY SELECTED CROP
    # ========================================================

    if selected_crop_normalized:

        matching_indices = []

        for index, label in enumerate(class_names):

            if "___" not in label:
                continue

            label_crop = label.split(
                "___",
                1
            )[0]

            if label_crop.lower() == selected_crop_normalized.lower():

                matching_indices.append(index)


        # ----------------------------------------------------
        # If selected crop exists in our model
        # ----------------------------------------------------

        if matching_indices:

            filtered_predictions = predictions[
                matching_indices
            ]

            # Normalize probabilities among this crop's
            # disease classes.
            probability_sum = np.sum(
                filtered_predictions
            )

            if probability_sum > 0:

                filtered_predictions = (
                    filtered_predictions /
                    probability_sum
                )


            # ------------------------------------------------
            # Sort filtered classes
            # ------------------------------------------------

            sorted_positions = np.argsort(
                filtered_predictions
            )[::-1]


            top_position = int(
                sorted_positions[0]
            )


            top_index = matching_indices[
                top_position
            ]


            # ------------------------------------------------
            # SECOND BEST
            # ------------------------------------------------

            if len(sorted_positions) > 1:

                second_position = int(
                    sorted_positions[1]
                )

                second_index = matching_indices[
                    second_position
                ]

                second_confidence = (
                    float(
                        filtered_predictions[
                            second_position
                        ]
                    ) * 100
                )

            else:

                second_index = top_index
                second_confidence = 0.0


            top_confidence = (
                float(
                    filtered_predictions[
                        top_position
                    ]
                ) * 100
            )


            # ------------------------------------------------
            # MARGIN
            # ------------------------------------------------

            margin = (
                top_confidence -
                second_confidence
            )


            # ------------------------------------------------
            # TOP 3
            # ------------------------------------------------

            top3 = []

            for position in sorted_positions[:3]:

                position = int(position)

                original_index = matching_indices[
                    position
                ]

                top3.append(
                    {
                        "label": class_names[
                            original_index
                        ],

                        "confidence": round(
                            float(
                                filtered_predictions[
                                    position
                                ]
                            ) * 100,
                            2
                        )
                    }
                )


            predicted_label = class_names[
                top_index
            ]

            second_label = class_names[
                second_index
            ]


            crop_name = get_crop_from_label(
                predicted_label
            )

            disease_name = get_disease_from_label(
                predicted_label
            )


            # ------------------------------------------------
            # RETURN CROP-FILTERED RESULT
            # ------------------------------------------------

            return {

                "crop_name": crop_name,

                "disease_name": disease_name,

                "confidence": round(
                    top_confidence,
                    2
                ),

                "raw_label": predicted_label,

                "second_label": second_label,

                "second_confidence": round(
                    second_confidence,
                    2
                ),

                "margin": round(
                    margin,
                    2
                ),

                "top3": top3,

                "selected_crop": selected_crop_normalized,

                "crop_filtered": True
            }


    # ========================================================
    # 12. NO CROP SELECTED
    #
    # Use all 38 classes.
    # ========================================================

    sorted_indices = np.argsort(
        predictions
    )[::-1]


    top_index = int(
        sorted_indices[0]
    )


    # --------------------------------------------------------
    # SECOND BEST
    # --------------------------------------------------------

    if len(sorted_indices) > 1:

        second_index = int(
            sorted_indices[1]
        )

        second_confidence = (
            float(
                predictions[
                    second_index
                ]
            ) * 100
        )

    else:

        second_index = top_index
        second_confidence = 0.0


    # --------------------------------------------------------
    # TOP CONFIDENCE
    # --------------------------------------------------------

    top_confidence = (
        float(
            predictions[
                top_index
            ]
        ) * 100
    )


    # --------------------------------------------------------
    # MARGIN
    # --------------------------------------------------------

    margin = (
        top_confidence -
        second_confidence
    )


    # --------------------------------------------------------
    # LABELS
    # --------------------------------------------------------

    predicted_label = class_names[
        top_index
    ]

    second_label = class_names[
        second_index
    ]


    # --------------------------------------------------------
    # CROP + DISEASE
    # --------------------------------------------------------

    crop_name = get_crop_from_label(
        predicted_label
    )

    disease_name = get_disease_from_label(
        predicted_label
    )


    # --------------------------------------------------------
    # TOP 3
    # --------------------------------------------------------

    top3 = []

    for index in sorted_indices[:3]:

        index = int(index)

        top3.append(
            {
                "label": class_names[index],

                "confidence": round(
                    float(
                        predictions[index]
                    ) * 100,
                    2
                )
            }
        )


    # ========================================================
    # 13. RETURN RESULT
    # ========================================================

    return {

        "crop_name": crop_name,

        "disease_name": disease_name,

        "confidence": round(
            top_confidence,
            2
        ),

        "raw_label": predicted_label,

        "second_label": second_label,

        "second_confidence": round(
            second_confidence,
            2
        ),

        "margin": round(
            margin,
            2
        ),

        "top3": top3,

        "selected_crop": None,

        "crop_filtered": False
    }


# ============================================================
# 14. TEST FROM TERMINAL
# ============================================================

if __name__ == "__main__":

    print("\n" + "=" * 60)
    print("PLANT DISEASE DETECTION TEST")
    print("=" * 60)

    image_path = input(
        "\nEnter image path: "
    ).strip()

    selected_crop = input(
        "Enter crop name (or press Enter for automatic): "
    ).strip()


    if selected_crop == "":
        selected_crop = None


    try:

        result = predict_disease(
            image_path,
            selected_crop
        )


        print("\n" + "=" * 60)
        print("DISEASE DETECTION RESULT")
        print("=" * 60)

        print(
            "Crop       :",
            result["crop_name"]
        )

        print(
            "Disease    :",
            result["disease_name"]
        )

        print(
            "Confidence :",
            str(result["confidence"]) + "%"
        )

        print(
            "Margin     :",
            str(result["margin"]) + "%"
        )

        print(
            "Crop filter:",
            result["crop_filtered"]
        )


        print("\nTop 3:")

        for item in result["top3"]:

            print(
                "   ",
                item["label"],
                "-",
                str(
                    item["confidence"]
                ) + "%"
            )


        print("=" * 60)


    except Exception as e:

        print("\nERROR:")
        print(str(e))