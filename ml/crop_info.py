"""
crop_info.py
Static knowledge base describing each crop: season, expected yield, market demand,
water requirement, profit estimate (per acre, India, approximate INR) and one-line reason text.
Used to enrich the raw ML prediction with farmer-facing detail.
"""

CROP_INFO = {
    "rice": dict(season="Kharif (Jun-Nov)", yield_="20-25 quintals/acre", demand="High",
                 water="High (flooded fields)", profit="₹25,000 - ₹35,000/acre",
                 reason="Your soil's nitrogen and rainfall levels closely match paddy growing conditions."),
    "maize": dict(season="Kharif/Rabi", yield_="20-28 quintals/acre", demand="High",
                  water="Medium", profit="₹20,000 - ₹30,000/acre",
                  reason="Balanced NPK and moderate rainfall favour healthy maize cob development."),
    "chickpea": dict(season="Rabi (Oct-Mar)", yield_="8-10 quintals/acre", demand="Medium",
                      water="Low", profit="₹18,000 - ₹26,000/acre",
                      reason="Low rainfall and cooler temperature suit chickpea's dry-land profile."),
    "kidneybeans": dict(season="Kharif", yield_="6-9 quintals/acre", demand="Medium",
                         water="Medium", profit="₹22,000 - ₹30,000/acre",
                         reason="Phosphorus-rich soil with mild temperature supports bean pod formation."),
    "pigeonpeas": dict(season="Kharif", yield_="7-10 quintals/acre", demand="Medium",
                        water="Low-Medium", profit="₹20,000 - ₹28,000/acre",
                        reason="Tolerant to your soil's pH range and moderate rainfall pattern."),
    "mothbeans": dict(season="Kharif (arid zones)", yield_="3-5 quintals/acre", demand="Low-Medium",
                       water="Very Low", profit="₹12,000 - ₹18,000/acre",
                       reason="Drought-tolerant crop well suited to your low-rainfall reading."),
    "mungbean": dict(season="Kharif/Zaid", yield_="5-7 quintals/acre", demand="Medium",
                      water="Medium", profit="₹18,000 - ₹24,000/acre",
                      reason="High humidity and warm temperature accelerate mungbean maturity."),
    "blackgram": dict(season="Kharif/Rabi", yield_="5-7 quintals/acre", demand="Medium",
                       water="Medium", profit="₹17,000 - ₹23,000/acre",
                       reason="Phosphorus levels in your soil align with blackgram's nutrient needs."),
    "lentil": dict(season="Rabi", yield_="7-9 quintals/acre", demand="Medium",
                    water="Low", profit="₹19,000 - ₹27,000/acre",
                    reason="Cool, dry winter conditions in your data favour lentil pod-filling."),
    "pomegranate": dict(season="Year-round (best: Jan-Feb plant)", yield_="6-10 tons/acre", demand="High",
                         water="Medium", profit="₹1,50,000 - ₹3,00,000/acre",
                         reason="Warm dry climate with your humidity range is ideal for pomegranate orchards."),
    "banana": dict(season="Year-round", yield_="25-35 tons/acre", demand="High",
                    water="High", profit="₹1,20,000 - ₹2,00,000/acre",
                    reason="High humidity and nitrogen levels strongly favour banana plantations."),
    "mango": dict(season="Year-round (flowering: Dec-Feb)", yield_="6-10 tons/acre", demand="High",
                   water="Medium", profit="₹80,000 - ₹1,50,000/acre",
                   reason="Warm temperature with moderate rainfall fits mango orchard requirements."),
    "grapes": dict(season="Year-round (pruning: Oct)", yield_="10-15 tons/acre", demand="High",
                    water="Medium", profit="₹2,00,000 - ₹4,00,000/acre",
                    reason="High potassium content in your soil supports grape berry quality."),
    "watermelon": dict(season="Zaid (Feb-Jun)", yield_="15-20 tons/acre", demand="High",
                        water="Medium", profit="₹40,000 - ₹70,000/acre",
                        reason="Warm temperature and sandy-loam compatible nutrients suit melons."),
    "muskmelon": dict(season="Zaid (Feb-Jun)", yield_="10-15 tons/acre", demand="Medium-High",
                       water="Medium", profit="₹35,000 - ₹60,000/acre",
                       reason="Low rainfall with high temperature matches muskmelon's dry climate need."),
    "apple": dict(season="Temperate (Mar plant)", yield_="8-12 tons/acre", demand="High",
                   water="Medium", profit="₹2,00,000 - ₹3,50,000/acre",
                   reason="Cooler temperature reading is characteristic of apple-growing belts."),
    "orange": dict(season="Year-round", yield_="8-12 tons/acre", demand="High",
                    water="Medium", profit="₹90,000 - ₹1,60,000/acre",
                    reason="Your soil pH and humidity range support citrus root health."),
    "papaya": dict(season="Year-round", yield_="30-40 tons/acre", demand="High",
                    water="Medium-High", profit="₹1,00,000 - ₹1,80,000/acre",
                    reason="Warm humid conditions accelerate papaya fruiting cycles."),
    "coconut": dict(season="Year-round", yield_="80-100 nuts/palm/yr", demand="High",
                     water="High", profit="₹60,000 - ₹1,00,000/acre",
                     reason="High humidity and rainfall are core requirements coconut palms thrive on."),
    "cotton": dict(season="Kharif (Apr-Oct)", yield_="8-12 quintals/acre", demand="High",
                    water="Medium", profit="₹35,000 - ₹55,000/acre",
                    reason="High nitrogen and warm temperature favour cotton boll development."),
    "jute": dict(season="Kharif (Mar-Jul)", yield_="10-14 quintals/acre", demand="Medium",
                  water="High", profit="₹25,000 - ₹38,000/acre",
                  reason="High humidity and rainfall match jute fibre crop conditions."),
    "coffee": dict(season="Year-round (shade grown)", yield_="6-9 quintals/acre", demand="High",
                    water="Medium", profit="₹70,000 - ₹1,20,000/acre",
                    reason="Moderate temperature and high rainfall suit coffee plant ecology."),
    "sugarcane": dict(season="Year-round (12-18 month crop)", yield_="35-45 tons/acre", demand="High",
                       water="High", profit="₹1,10,000 - ₹1,80,000/acre",
                       reason="High nitrogen and warm humid conditions favour sugarcane growth."),
    "groundnut": dict(season="Kharif/Rabi", yield_="10-14 quintals/acre", demand="High",
                       water="Low-Medium", profit="₹30,000 - ₹45,000/acre",
                       reason="Well-drained soil pH and moderate rainfall suit groundnut pods."),
    "soybean": dict(season="Kharif (Jun-Oct)", yield_="10-14 quintals/acre", demand="High",
                     water="Medium", profit="₹28,000 - ₹40,000/acre",
                     reason="Balanced nutrients and moderate humidity favour soybean pod fill."),
}


from typing import Dict

def get_crop_info(crop_name: str) -> Dict[str, str]:
    """Return enrichment metadata for a predicted crop with a safe fallback."""

    if not crop_name:
        return {
            "season": "Unknown",
            "yield_": "Unknown",
            "demand": "Unknown",
            "water": "Unknown",
            "profit": "Unknown",
            "reason": "No crop information available."
        }

    crop_name = crop_name.strip().lower()

    return CROP_INFO.get(crop_name, {
        "season": "Varies by region",
        "yield_": "Consult local agriculture office",
        "demand": "Medium",
        "water": "Medium",
        "profit": "Varies by market",
        "reason": f"No detailed information is available for '{crop_name.title()}'."
    })