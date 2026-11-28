import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

app = None

try:
    from app import app as flask_app
    app = flask_app
except ImportError:
    pass

if app is None:
    from app import create_app
    app = create_app()

from routes.yield_pred import predict_yield_from_inputs, _load_yield_models, CROP_INFO

with app.app_context():

    model, scaler, encoder = _load_yield_models()

    crop_classes = list(encoder["crop_encoder"].classes_)

    print("Crops the model was actually trained on:")
    print(crop_classes)
    print()

    rainfall_vals = [100, 150, 200, 250]
    temp_vals = [22, 25, 28, 32]
    pesticide_vals = [500, 1500, 3130.73, 5000]
    quality_combos = [(2, 20, 20, 20), (5, 50, 50, 50), (10, 100, 100, 100)]

    for crop in crop_classes:

        crop = str(crop).strip().lower()

        if crop not in CROP_INFO:
            print(f"{crop}: NOT in CROP_INFO -- add it or it can't be offered in UI")
            continue

        finals = []

        for rainfall in rainfall_vals:
            for te in temp_vals:
                for pesticides in pesticide_vals:
                    for sq, ir, fu, se in quality_combos:
                        try:
                            r = predict_yield_from_inputs(
                                crop=crop, sq=sq, ir=ir, fu=fu, se=se,
                                te=te, rainfall=rainfall,
                                pesticides=pesticides, area="India"
                            )
                            finals.append(r["predicted_yield"])
                        except Exception:
                            pass

        if finals:
            print(
                f"{crop:12s} model-realistic range: "
                f"min={min(finals):.1f}  max={max(finals):.1f}  "
                f"(current CROP_INFO: min={CROP_INFO[crop]['min']}, max={CROP_INFO[crop]['max']})"
            )
        else:
            print(f"{crop}: no valid predictions produced")