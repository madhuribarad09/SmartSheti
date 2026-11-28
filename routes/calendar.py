"""
routes/calendar.py
Crop Calendar module — shows sowing, irrigation, fertilizer,
and harvest schedule for all 25 supported crops.
Flutter-ready JSON API included.
"""
from flask import Blueprint, render_template, request, jsonify, flash
from flask_login import login_required, current_user

calendar_bp = Blueprint("calendar", __name__, url_prefix="/farmer")


def _require_farmer():
    return hasattr(current_user, "village")


@calendar_bp.before_request
@login_required
def restrict_to_farmers():
    if not _require_farmer():
        from flask import redirect, url_for
        return redirect(url_for("auth.farmer_login"))


# Complete crop calendar data for Indian farming
CROP_CALENDAR = {
    "rice": {
        "name": "Rice (धान)",
        "icon": "🌾",
        "season": "Kharif",
        "season_color": "#2E7D32",
        "duration": "120-150 days",
        "states": "Maharashtra, Punjab, UP, WB, AP",
        "schedule": [
            {"month": "May",      "activity": "Land Preparation",   "type": "prepare",   "detail": "Deep plough field 2-3 times. Add 10 tons FYM per acre."},
            {"month": "June",     "activity": "Nursery Sowing",      "type": "sow",       "detail": "Sow seeds in nursery. Use 20-25 kg seeds per acre."},
            {"month": "July",     "activity": "Transplanting",       "type": "sow",       "detail": "Transplant 25-30 day old seedlings. Spacing: 20x15 cm."},
            {"month": "July",     "activity": "First Irrigation",    "type": "irrigate",  "detail": "Maintain 5 cm standing water after transplanting."},
            {"month": "August",   "activity": "Fertilizer (Urea)",   "type": "fertilize", "detail": "Apply 30 kg Urea per acre as top dressing."},
            {"month": "August",   "activity": "Weed Control",        "type": "protect",   "detail": "Remove weeds manually or use herbicide Butachlor."},
            {"month": "September","activity": "Irrigation",          "type": "irrigate",  "detail": "Maintain adequate moisture. Drain water 10 days before harvest."},
            {"month": "October",  "activity": "Pest Monitoring",     "type": "protect",   "detail": "Watch for stem borer and leaf folder. Spray Chlorpyrifos if needed."},
            {"month": "November", "activity": "Harvest",             "type": "harvest",   "detail": "Harvest when 80% grains turn golden. Use sickle or combine harvester."},
        ],
        "tips": [
            "Use certified seeds for 20% higher yield",
            "Alternate wetting and drying saves 30% water",
            "Avoid waterlogging after flowering stage",
        ]
    },
    "wheat": {
        "name": "Wheat (गेहूं / गहू)",
        "icon": "🌿",
        "season": "Rabi",
        "season_color": "#1565C0",
        "duration": "110-130 days",
        "states": "Punjab, Haryana, UP, MP, Maharashtra",
        "schedule": [
            {"month": "October",  "activity": "Land Preparation",   "type": "prepare",   "detail": "Plough 2-3 times. Add 8-10 tons FYM. Level the field."},
            {"month": "November", "activity": "Sowing",             "type": "sow",       "detail": "Sow seeds at 5 cm depth. Use 40-45 kg seeds per acre. Row spacing: 22 cm."},
            {"month": "November", "activity": "First Irrigation",   "type": "irrigate",  "detail": "Crown Root Initiation (CRI) stage — most critical irrigation."},
            {"month": "December", "activity": "Fertilizer (DAP)",   "type": "fertilize", "detail": "Apply 50 kg DAP + 33 kg Urea per acre at sowing."},
            {"month": "December", "activity": "Second Irrigation",  "type": "irrigate",  "detail": "Irrigate at tillering stage (25-30 days after sowing)."},
            {"month": "January",  "activity": "Weed Control",       "type": "protect",   "detail": "Spray 2,4-D for broadleaf weeds. Isoproturon for grassy weeds."},
            {"month": "January",  "activity": "Third Irrigation",   "type": "irrigate",  "detail": "Irrigate at jointing stage. Apply 25 kg Urea as top dressing."},
            {"month": "February", "activity": "Fourth Irrigation",  "type": "irrigate",  "detail": "Irrigate at flowering/boot stage."},
            {"month": "March",    "activity": "Fifth Irrigation",   "type": "irrigate",  "detail": "Irrigate at grain filling stage. Stop irrigation 2 weeks before harvest."},
            {"month": "April",    "activity": "Harvest",            "type": "harvest",   "detail": "Harvest when grains are hard and straw turns golden yellow."},
        ],
        "tips": [
            "Timely sowing (Nov 1-15) gives maximum yield",
            "CRI irrigation is the most critical — never miss it",
            "Use rust-resistant varieties like HD-2967, GW-496",
        ]
    },
    "maize": {
        "name": "Maize (मका / मकई)",
        "icon": "🌽",
        "season": "Kharif / Rabi",
        "season_color": "#F9A825",
        "duration": "80-110 days",
        "states": "Karnataka, AP, Maharashtra, Bihar, UP",
        "schedule": [
            {"month": "June",     "activity": "Land Preparation",   "type": "prepare",   "detail": "Deep plough. Add 8 tons FYM. Make ridges and furrows."},
            {"month": "June",     "activity": "Sowing",             "type": "sow",       "detail": "Sow 8-10 kg seeds per acre at 5 cm depth. Spacing: 60x25 cm."},
            {"month": "July",     "activity": "First Irrigation",   "type": "irrigate",  "detail": "Irrigate immediately after sowing if no rain."},
            {"month": "July",     "activity": "Fertilizer (Urea)",  "type": "fertilize", "detail": "Apply 50 kg Urea per acre at knee-high stage."},
            {"month": "July",     "activity": "Thinning",           "type": "prepare",   "detail": "Thin plants to one per hill at 2-3 leaf stage."},
            {"month": "August",   "activity": "Earthing Up",        "type": "prepare",   "detail": "Earth up soil around plants to prevent lodging."},
            {"month": "August",   "activity": "Second Fertilizer",  "type": "fertilize", "detail": "Apply 25 kg Urea per acre at tasseling stage."},
            {"month": "August",   "activity": "Pest Control",       "type": "protect",   "detail": "Watch for Fall Armyworm. Spray Emamectin Benzoate if found."},
            {"month": "September","activity": "Harvest",            "type": "harvest",   "detail": "Harvest when husk turns brown and kernels are hard."},
        ],
        "tips": [
            "Hybrid seeds give 40-50% more yield than local varieties",
            "Fall Armyworm is major pest — check daily in July-August",
            "Inter-crop with soybean for extra income",
        ]
    },
    "soybean": {
        "name": "Soybean (सोयाबीन)",
        "icon": "🫘",
        "season": "Kharif",
        "season_color": "#2E7D32",
        "duration": "90-110 days",
        "states": "Maharashtra, MP, Rajasthan, Karnataka",
        "schedule": [
            {"month": "June",     "activity": "Seed Treatment",     "type": "prepare",   "detail": "Treat seeds with Rhizobium + PSB culture for better nitrogen fixation."},
            {"month": "June",     "activity": "Sowing",             "type": "sow",       "detail": "Sow after first good rain. 30 kg seeds per acre. Spacing: 45x5 cm."},
            {"month": "July",     "activity": "First Irrigation",   "type": "irrigate",  "detail": "Irrigate at flowering stage if no rain for 15 days."},
            {"month": "July",     "activity": "Weed Control",       "type": "protect",   "detail": "Remove weeds at 20-25 days. Use Imazethapyr herbicide."},
            {"month": "August",   "activity": "Fertilizer",         "type": "fertilize", "detail": "Apply 8 kg N + 20 kg P per acre as basal dose only."},
            {"month": "August",   "activity": "Pest Monitoring",    "type": "protect",   "detail": "Watch for girdle beetle and stem fly. Spray Triazophos if needed."},
            {"month": "September","activity": "Irrigation",         "type": "irrigate",  "detail": "Irrigate at pod filling stage. Critical for yield."},
            {"month": "October",  "activity": "Harvest",            "type": "harvest",   "detail": "Harvest when 95% pods turn brown. Moisture content should be 13-14%."},
        ],
        "tips": [
            "Rhizobium seed treatment reduces fertilizer cost by 30%",
            "Avoid waterlogging — soybean is sensitive to excess water",
            "Best intercrop with cotton or maize",
        ]
    },
    "cotton": {
        "name": "Cotton (कपास / कापूस)",
        "icon": "🌸",
        "season": "Kharif",
        "season_color": "#2E7D32",
        "duration": "150-180 days",
        "states": "Maharashtra, Gujarat, AP, Punjab, Haryana",
        "schedule": [
            {"month": "April",    "activity": "Land Preparation",   "type": "prepare",   "detail": "Deep plough in summer. Add 10 tons FYM per acre."},
            {"month": "May",      "activity": "Pre-sowing Irrigation","type": "irrigate", "detail": "Give life irrigation before sowing if soil is dry."},
            {"month": "June",     "activity": "Sowing",             "type": "sow",       "detail": "Sow Bt cotton after first monsoon rain. 1 kg seeds per acre. Spacing: 120x45 cm."},
            {"month": "June",     "activity": "Base Fertilizer",    "type": "fertilize", "detail": "Apply 25 kg DAP + 25 kg MOP per acre at sowing."},
            {"month": "July",     "activity": "First Top Dressing", "type": "fertilize", "detail": "Apply 35 kg Urea per acre at 45 days."},
            {"month": "July",     "activity": "Irrigation",         "type": "irrigate",  "detail": "Irrigate every 10-12 days. Critical at flowering stage."},
            {"month": "August",   "activity": "Second Top Dressing","type": "fertilize", "detail": "Apply 25 kg Urea per acre at boll formation."},
            {"month": "August",   "activity": "Pest Control",       "type": "protect",   "detail": "Monitor for pink bollworm and whitefly. Use pheromone traps."},
            {"month": "September","activity": "Irrigation",         "type": "irrigate",  "detail": "Regular irrigation at boll development stage."},
            {"month": "October",  "activity": "First Picking",      "type": "harvest",   "detail": "Pick open bolls. Do 4-5 pickings at 15-day intervals."},
            {"month": "November", "activity": "Second Picking",     "type": "harvest",   "detail": "Continue picking. Apply ethephon to hasten boll opening."},
            {"month": "December", "activity": "Final Picking",      "type": "harvest",   "detail": "Complete harvesting. Remove dried stalks from field."},
        ],
        "tips": [
            "Never use same insecticide twice — rotate chemicals to avoid resistance",
            "Pink bollworm is #1 enemy — use pheromone traps from July",
            "Drip irrigation saves 40% water and increases yield by 25%",
        ]
    },
    "sugarcane": {
        "name": "Sugarcane (ऊस / गन्ना)",
        "icon": "🎋",
        "season": "Year-round",
        "season_color": "#6A1B9A",
        "duration": "10-18 months",
        "states": "UP, Maharashtra, Karnataka, Tamil Nadu",
        "schedule": [
            {"month": "Oct-Nov",  "activity": "Land Preparation",   "type": "prepare",   "detail": "Deep plough 45-60 cm. Add 25 tons FYM per acre. Make furrows 90 cm apart."},
            {"month": "Oct-Nov",  "activity": "Sett Planting",      "type": "sow",       "detail": "Plant 2-3 bud setts at 60 cm spacing in furrows. Use 2500 setts per acre."},
            {"month": "December", "activity": "First Irrigation",   "type": "irrigate",  "detail": "Irrigate immediately after planting. Then every 7-10 days."},
            {"month": "January",  "activity": "Gap Filling",        "type": "prepare",   "detail": "Fill gaps where germination has not occurred."},
            {"month": "February", "activity": "Fertilizer (N)",     "type": "fertilize", "detail": "Apply 50 kg Urea per acre at 60 days after planting."},
            {"month": "March",    "activity": "Earthing Up",        "type": "prepare",   "detail": "Earth up soil around plants. Remove dry leaves."},
            {"month": "April",    "activity": "Second Fertilizer",  "type": "fertilize", "detail": "Apply 50 kg Urea per acre at 120 days."},
            {"month": "May-Jun",  "activity": "Irrigation",         "type": "irrigate",  "detail": "Irrigate every 7 days in summer. Critical grand growth period."},
            {"month": "July-Sep", "activity": "Weed & Pest Control","type": "protect",   "detail": "Control early shoot borer. Remove weeds regularly."},
            {"month": "Oct-Dec",  "activity": "Harvest (12 months)","type": "harvest",   "detail": "Harvest at 12 months for early varieties, 15-18 months for late varieties."},
        ],
        "tips": [
            "Trash mulching saves 6 irrigations per year",
            "Ratoon crop saves cost — don't replant for 2-3 years",
            "Test Brix reading — harvest when above 18-20",
        ]
    },
    "tomato": {
        "name": "Tomato (टमाटर / टोमॅटो)",
        "icon": "🍅",
        "season": "Rabi / Year-round",
        "season_color": "#C62828",
        "duration": "90-120 days",
        "states": "Maharashtra, AP, Karnataka, HP, UP",
        "schedule": [
            {"month": "June",     "activity": "Nursery Preparation","type": "prepare",   "detail": "Prepare raised nursery beds. Sow seeds in rows 10 cm apart."},
            {"month": "July",     "activity": "Transplanting",      "type": "sow",       "detail": "Transplant 25-30 day old seedlings. Spacing: 60x45 cm."},
            {"month": "July",     "activity": "First Irrigation",   "type": "irrigate",  "detail": "Irrigate daily for first week after transplanting."},
            {"month": "August",   "activity": "First Fertilizer",   "type": "fertilize", "detail": "Apply 25 kg DAP + 10 kg MOP per acre as basal dose."},
            {"month": "August",   "activity": "Staking",            "type": "prepare",   "detail": "Support plants with bamboo stakes to prevent lodging."},
            {"month": "August",   "activity": "Top Dressing",       "type": "fertilize", "detail": "Apply 20 kg Urea per acre at 30 days after transplanting."},
            {"month": "September","activity": "Disease Control",    "type": "protect",   "detail": "Spray Mancozeb for early blight. Monitor for whitefly and virus."},
            {"month": "October",  "activity": "Fruit Set",          "type": "irrigate",  "detail": "Irrigate regularly at flowering and fruit set. Avoid water stress."},
            {"month": "November", "activity": "First Harvest",      "type": "harvest",   "detail": "Harvest when fruits are 3/4 ripe (pink stage) for market."},
            {"month": "December", "activity": "Continued Harvest",  "type": "harvest",   "detail": "Continue harvesting every 3-4 days for 2-3 months."},
        ],
        "tips": [
            "Use virus-resistant hybrid varieties to avoid leaf curl disease",
            "Never wet leaves while irrigating — use drip irrigation",
            "Calcium spray prevents blossom end rot",
        ]
    },
    "onion": {
        "name": "Onion (कांदा / प्याज)",
        "icon": "🧅",
        "season": "Rabi / Kharif",
        "season_color": "#7B1FA2",
        "duration": "130-150 days",
        "states": "Maharashtra, Karnataka, Gujarat, MP, Rajasthan",
        "schedule": [
            {"month": "October",  "activity": "Nursery Sowing",     "type": "sow",       "detail": "Sow seeds in raised nursery beds. Use 3-4 kg seeds per acre."},
            {"month": "November", "activity": "Land Preparation",   "type": "prepare",   "detail": "Prepare field with 10 tons FYM. Make flat beds or ridges."},
            {"month": "December", "activity": "Transplanting",      "type": "sow",       "detail": "Transplant 6-7 week old seedlings. Spacing: 15x10 cm."},
            {"month": "December", "activity": "First Irrigation",   "type": "irrigate",  "detail": "Irrigate immediately after transplanting. Then every 7-8 days."},
            {"month": "January",  "activity": "Fertilizer",         "type": "fertilize", "detail": "Apply 25 kg Urea + 25 kg SSP per acre at 30 days."},
            {"month": "January",  "activity": "Weed Control",       "type": "protect",   "detail": "Hand weed twice at 30 and 45 days after transplanting."},
            {"month": "February", "activity": "Top Dressing",       "type": "fertilize", "detail": "Apply 20 kg Urea per acre at bulb initiation stage."},
            {"month": "March",    "activity": "Stop Irrigation",    "type": "irrigate",  "detail": "Stop irrigation 10-15 days before harvest. Bend tops to hasten maturity."},
            {"month": "March",    "activity": "Harvest",            "type": "harvest",   "detail": "Harvest when 50% tops fall over. Cure in field for 3-4 days."},
        ],
        "tips": [
            "Cure harvested onions for 10-15 days to improve storage life",
            "Purple blotch fungus is major disease — spray Iprodione",
            "Avoid excess nitrogen — causes thick necks and poor storage",
        ]
    },
    "banana": {
        "name": "Banana (केळी / केला)",
        "icon": "🍌",
        "season": "Year-round",
        "season_color": "#F57F17",
        "duration": "10-12 months",
        "states": "Maharashtra, AP, TN, Gujarat, Karnataka",
        "schedule": [
            {"month": "June",     "activity": "Pit Preparation",    "type": "prepare",   "detail": "Dig pits 60x60x60 cm. Fill with FYM + soil mix. Space: 1.8x1.5 m."},
            {"month": "July",     "activity": "Planting",           "type": "sow",       "detail": "Plant tissue culture plants or sword suckers after monsoon onset."},
            {"month": "July",     "activity": "First Irrigation",   "type": "irrigate",  "detail": "Irrigate every 3-4 days in first month. Use drip if available."},
            {"month": "August",   "activity": "First Fertilizer",   "type": "fertilize", "detail": "Apply 100g Urea + 100g SSP + 100g MOP per plant at 1 month."},
            {"month": "October",  "activity": "Second Fertilizer",  "type": "fertilize", "detail": "Repeat fertilizer dose at 3 months. Add micronutrients spray."},
            {"month": "December", "activity": "Third Fertilizer",   "type": "fertilize", "detail": "Apply 200g Urea + 150g MOP per plant at 6 months (shooting stage)."},
            {"month": "Feb-Mar",  "activity": "Bunch Care",         "type": "protect",   "detail": "Cover bunch with blue polythene sleeve after flower emergence."},
            {"month": "April",    "activity": "Propping",           "type": "prepare",   "detail": "Support plants with bamboo poles to prevent wind damage."},
            {"month": "May",      "activity": "Harvest",            "type": "harvest",   "detail": "Harvest when fingers are plump and angular shape disappears. Cut entire bunch."},
        ],
        "tips": [
            "Tissue culture plants give 25-30% more yield than suckers",
            "Drip fertigation is highly recommended for banana",
            "Sigatoka leaf spot — spray Propiconazole every 21 days",
        ]
    },
    "groundnut": {
        "name": "Groundnut (शेंगदाणा / मूंगफली)",
        "icon": "🥜",
        "season": "Kharif / Rabi",
        "season_color": "#E65100",
        "duration": "90-120 days",
        "states": "Gujarat, AP, Rajasthan, Maharashtra, Karnataka",
        "schedule": [
            {"month": "June",     "activity": "Land Preparation",   "type": "prepare",   "detail": "Plough deep. Add gypsum 200 kg per acre for pod filling."},
            {"month": "June",     "activity": "Seed Treatment",     "type": "prepare",   "detail": "Treat with Thiram + Rhizobium culture before sowing."},
            {"month": "June",     "activity": "Sowing",             "type": "sow",       "detail": "Sow after monsoon. 50-60 kg seeds per acre. Spacing: 30x10 cm."},
            {"month": "July",     "activity": "Fertilizer",         "type": "fertilize", "detail": "Apply 8 kg N + 16 kg P + 8 kg K per acre as basal dose."},
            {"month": "July",     "activity": "Earthing Up",        "type": "prepare",   "detail": "Earth up at 30-35 days to help pegging and pod development."},
            {"month": "August",   "activity": "Gypsum Application", "type": "fertilize", "detail": "Apply 100 kg gypsum per acre at pegging stage for pod filling."},
            {"month": "August",   "activity": "Weed Control",       "type": "protect",   "detail": "Keep field weed-free up to 45 days. Use Pendimethalin herbicide."},
            {"month": "September","activity": "Irrigation",         "type": "irrigate",  "detail": "Irrigate at pod filling stage if no rain. Avoid waterlogging."},
            {"month": "October",  "activity": "Harvest",            "type": "harvest",   "detail": "Harvest when inner wall of pod turns dark. Check by pulling sample plants."},
        ],
        "tips": [
            "Gypsum application at pegging is essential for pod filling",
            "Aflatoxin fungus develops in stored groundnut — dry properly",
            "Intercrop with bajra or cotton for additional income",
        ]
    },
}

# Months in order for calendar display
MONTHS = ["January","February","March","April","May","June",
          "July","August","September","October","November","December"]

MONTH_SHORT = ["Jan","Feb","Mar","Apr","May","Jun",
               "Jul","Aug","Sep","Oct","Nov","Dec"]

ACTIVITY_COLORS = {
    "prepare":   {"bg": "#FFF8E1", "border": "#F9A825", "icon": "⚙️",  "label": "Preparation"},
    "sow":       {"bg": "#E8F5E9", "border": "#2E7D32", "icon": "🌱",  "label": "Sowing"},
    "irrigate":  {"bg": "#E3F2FD", "border": "#1565C0", "icon": "💧",  "label": "Irrigation"},
    "fertilize": {"bg": "#F3E5F5", "border": "#6A1B9A", "icon": "💊",  "label": "Fertilizer"},
    "protect":   {"bg": "#FFEBEE", "border": "#C62828", "icon": "🛡️", "label": "Protection"},
    "harvest":   {"bg": "#FFF3E0", "border": "#E65100", "icon": "🌾",  "label": "Harvest"},
}


@calendar_bp.route("/calendar")
def crop_calendar():
    """Main crop calendar page."""
    from flask import flash

    selected_crop = request.args.get("crop", "rice")
    if selected_crop not in CROP_CALENDAR:
        flash(
            f"We don't have calendar data for '{selected_crop}' yet. Showing Rice as an example.",
            "info"
        )
        selected_crop = "rice"

    crop_data    = CROP_CALENDAR[selected_crop]
    current_month = __import__("datetime").datetime.now().strftime("%B")

    return render_template(
        "farmer/calendar.html",
        crop_data=crop_data,
        crop_key=selected_crop,
        all_crops=CROP_CALENDAR,
        months=MONTHS,
        month_short=MONTH_SHORT,
        activity_colors=ACTIVITY_COLORS,
        current_month=current_month,
    )


@calendar_bp.route("/calendar/api")
def calendar_api():
    """
    Flutter-ready JSON endpoint.
    GET /farmer/calendar/api?crop=rice
    """
    crop_key = request.args.get("crop", "rice")
    if crop_key not in CROP_CALENDAR:
        return jsonify({"success": False, "error": "Crop not found"}), 404
    return jsonify({
        "success": True,
        "crop": crop_key,
        "data": CROP_CALENDAR[crop_key],
        "activity_colors": ACTIVITY_COLORS,
    })