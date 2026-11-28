# debug_yield.py
# Run with: python debug_yield.py

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# --------------------------------------------------------
# Try to get a Flask app instance -- adjust this block if
# neither pattern matches your project structure.
# --------------------------------------------------------

app = None

try:
    # Pattern 1: app.py has `app = Flask(__name__)` directly
    from app import app as flask_app
    app = flask_app
    print("Loaded app directly from app.py")
except ImportError:
    pass

if app is None:
    try:
        # Pattern 2: app.py has a create_app() factory
        from app import create_app
        app = create_app()
        print("Loaded app via create_app() factory")
    except ImportError:
        pass

if app is None:
    print("Could not auto-load the Flask app.")
    print("Open app.py and tell me how the app object is created,")
    print("then I'll adjust this script.")
    sys.exit(1)

from routes.yield_pred import predict_yield_from_inputs

with app.app_context():

    print("\ncrop=rice, te=28, rainfall=200, pesticides=3130.73, area=India\n")

    test_cases = [
        (3, 30, 30, 30),
        (7, 70, 70, 70),
        (10, 100, 100, 100),
    ]

    for sq, ir, fu, se in test_cases:

        r = predict_yield_from_inputs(
            crop="rice",
            sq=sq,
            ir=ir,
            fu=fu,
            se=se,
            te=28,
            rainfall=200,
            pesticides=3130.73,
            area="India"
        )

        raw = r["quality_adjustment"]["raw_model_prediction"]
        final = r["predicted_yield"]
        mult = r["quality_adjustment"]["multiplier"]

        print(
            f"sq={sq:>3} ir={ir:>3} fu={fu:>3} se={se:>3} "
            f"-> raw={raw:>6} x{mult} -> final={final:>6}"
        )