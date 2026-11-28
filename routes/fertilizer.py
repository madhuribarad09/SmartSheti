"""
routes/fertilizer.py
Fertilizer Recommendation Module for SmartSheti AI.
Recommends fertilizers based on crop, soil NPK levels and deficiency.
Flutter-ready JSON API included.
"""
from flask import Blueprint, render_template, request, jsonify, flash
from flask_login import login_required, current_user
from flask import current_app

from models import db, FertilizerRecommendation

fertilizer_bp = Blueprint("fertilizer", __name__, url_prefix="/farmer")


def _require_farmer():
    return hasattr(current_user, "village")


@fertilizer_bp.before_request
@login_required
def restrict_to_farmers():
    if not _require_farmer():
        from flask import redirect, url_for
        return redirect(url_for("auth.farmer_login"))


# ── Fertilizer knowledge base ──────────────────────────────────────────────
FERTILIZER_DATA = {
    "rice": {
        "icon": "🌾", "season": "Kharif",
        "npk_required": {"N": 100, "P": 50, "K": 50},
        "schedule": [
            {"stage": "Basal (Before Transplanting)", "days": "0",
             "fertilizers": [
                 {"name": "DAP (Di-Ammonium Phosphate)", "dose": "50 kg/acre",
                  "nutrient": "N+P", "method": "Broadcast and mix in soil before transplanting."},
                 {"name": "MOP (Muriate of Potash)", "dose": "33 kg/acre",
                  "nutrient": "K", "method": "Broadcast and mix in soil."},
             ]},
            {"stage": "First Top Dressing", "days": "20-25 days after transplanting",
             "fertilizers": [
                 {"name": "Urea", "dose": "35 kg/acre",
                  "nutrient": "N", "method": "Broadcast in standing water. Do not apply on rainy day."},
             ]},
            {"stage": "Second Top Dressing", "days": "45-50 days (Panicle initiation)",
             "fertilizers": [
                 {"name": "Urea", "dose": "35 kg/acre",
                  "nutrient": "N", "method": "Broadcast before irrigation. Drain water before applying."},
             ]},
        ],
        "micronutrients": [
            {"name": "Zinc Sulphate", "dose": "10 kg/acre",
             "symptom": "White streaks on younger leaves",
             "method": "Apply as basal dose or spray 0.5% ZnSO4 solution."},
        ],
        "organic": [
            {"name": "FYM (Farmyard Manure)", "dose": "10 tons/acre",
             "benefit": "Improves soil structure and water holding capacity."},
            {"name": "Green Manure (Dhaincha)", "dose": "Incorporate at flowering stage",
             "benefit": "Adds 60-80 kg N per acre naturally."},
        ],
        "tips": [
            "Split nitrogen in 3 doses for better efficiency",
            "Never apply urea in flooded field — causes nitrogen loss",
            "Zinc deficiency is very common in rice — apply ZnSO4 as basal",
        ]
    },
    "wheat": {
        "icon": "🌿", "season": "Rabi",
        "npk_required": {"N": 120, "P": 60, "K": 40},
        "schedule": [
            {"stage": "Basal (At Sowing)", "days": "0",
             "fertilizers": [
                 {"name": "DAP", "dose": "50 kg/acre",
                  "nutrient": "N+P", "method": "Place in furrow below seed at sowing."},
                 {"name": "MOP", "dose": "27 kg/acre",
                  "nutrient": "K", "method": "Broadcast and mix before sowing."},
             ]},
            {"stage": "First Top Dressing (CRI)", "days": "20-21 days (Crown Root Initiation)",
             "fertilizers": [
                 {"name": "Urea", "dose": "55 kg/acre",
                  "nutrient": "N", "method": "Broadcast before first irrigation. Most critical stage."},
             ]},
            {"stage": "Second Top Dressing", "days": "40-45 days (Tillering)",
             "fertilizers": [
                 {"name": "Urea", "dose": "30 kg/acre",
                  "nutrient": "N", "method": "Broadcast before second irrigation."},
             ]},
        ],
        "micronutrients": [
            {"name": "Sulphur", "dose": "8 kg/acre",
             "symptom": "Yellowing of younger leaves from tip",
             "method": "Apply gypsum or SSP as basal dose."},
        ],
        "organic": [
            {"name": "FYM", "dose": "8-10 tons/acre",
             "benefit": "Improves soil fertility and reduces fertilizer requirement by 20%."},
            {"name": "Vermicompost", "dose": "2 tons/acre",
             "benefit": "Releases nutrients slowly, improves soil microbes."},
        ],
        "tips": [
            "CRI irrigation + urea application is the most critical operation in wheat",
            "Do not exceed 120 kg N/acre — causes lodging and disease",
            "Use neem-coated urea for 10-15% better nitrogen efficiency",
        ]
    },
    "maize": {
        "icon": "🌽", "season": "Kharif/Rabi",
        "npk_required": {"N": 120, "P": 60, "K": 40},
        "schedule": [
            {"stage": "Basal (At Sowing)", "days": "0",
             "fertilizers": [
                 {"name": "DAP", "dose": "50 kg/acre",
                  "nutrient": "N+P", "method": "Place below seed at 5 cm depth in furrow."},
                 {"name": "MOP", "dose": "27 kg/acre",
                  "nutrient": "K", "method": "Mix in soil before sowing."},
             ]},
            {"stage": "First Top Dressing", "days": "30 days (Knee-high stage)",
             "fertilizers": [
                 {"name": "Urea", "dose": "55 kg/acre",
                  "nutrient": "N", "method": "Side dress near plant roots. Cover with soil."},
             ]},
            {"stage": "Second Top Dressing", "days": "50-55 days (Tasseling)",
             "fertilizers": [
                 {"name": "Urea", "dose": "30 kg/acre",
                  "nutrient": "N", "method": "Broadcast before irrigation at tasseling stage."},
             ]},
        ],
        "micronutrients": [
            {"name": "Zinc Sulphate", "dose": "10 kg/acre",
             "symptom": "White striping on leaves (White bud disease)",
             "method": "Apply 10 kg ZnSO4 as basal. Or spray 0.5% solution."},
        ],
        "organic": [
            {"name": "FYM", "dose": "8 tons/acre",
             "benefit": "Improves soil structure and provides micronutrients."},
            {"name": "Azospirillum", "dose": "2 packets/acre (seed treatment)",
             "benefit": "Fixes atmospheric nitrogen, saves 20-25 kg Urea/acre."},
        ],
        "tips": [
            "Side dressing urea near roots gives 20% better uptake than broadcasting",
            "Zinc deficiency (white bud) is most common in maize — apply ZnSO4",
            "Foliar spray of 2% Urea at tasseling boosts grain filling",
        ]
    },
    "soybean": {
        "icon": "🫘", "season": "Kharif",
        "npk_required": {"N": 30, "P": 60, "K": 40},
        "schedule": [
            {"stage": "Seed Treatment (Before Sowing)", "days": "1 day before sowing",
             "fertilizers": [
                 {"name": "Rhizobium Culture", "dose": "200 g per 10 kg seed",
                  "nutrient": "N (Biological)", "method": "Mix with seeds in shade. Sow within 24 hours."},
                 {"name": "PSB Culture", "dose": "200 g per 10 kg seed",
                  "nutrient": "P (Biological)", "method": "Apply with Rhizobium. Increases P availability."},
             ]},
            {"stage": "Basal (At Sowing)", "days": "0",
             "fertilizers": [
                 {"name": "SSP (Single Super Phosphate)", "dose": "100 kg/acre",
                  "nutrient": "P+S", "method": "Broadcast and mix in soil before sowing."},
                 {"name": "MOP", "dose": "27 kg/acre",
                  "nutrient": "K", "method": "Mix in soil at sowing."},
             ]},
            {"stage": "Top Dressing", "days": "30 days (Flowering)",
             "fertilizers": [
                 {"name": "Urea", "dose": "10 kg/acre only",
                  "nutrient": "N", "method": "Apply small dose only if plants look pale yellow."},
             ]},
        ],
        "micronutrients": [
            {"name": "Boron", "dose": "Spray 0.2% Borax solution",
             "symptom": "Hollow heart in seed, poor pod setting",
             "method": "Spray at flowering and pod formation stage."},
            {"name": "Sulphur", "dose": "8 kg/acre (via SSP or Gypsum)",
             "symptom": "Yellowing of young leaves",
             "method": "Apply gypsum at basal dose."},
        ],
        "organic": [
            {"name": "FYM", "dose": "5 tons/acre",
             "benefit": "Soybean needs less fertilizer when good FYM is added."},
        ],
        "tips": [
            "Rhizobium seed treatment can save 80-100% of nitrogen fertilizer",
            "Soybean fixes its own nitrogen — avoid excess urea application",
            "Sulphur is essential for soybean — always use SSP or gypsum",
        ]
    },
    "cotton": {
        "icon": "🌸", "season": "Kharif",
        "npk_required": {"N": 100, "P": 50, "K": 50},
        "schedule": [
            {"stage": "Basal (At Sowing)", "days": "0",
             "fertilizers": [
                 {"name": "DAP", "dose": "50 kg/acre",
                  "nutrient": "N+P", "method": "Place below seed row at 5 cm depth."},
                 {"name": "MOP", "dose": "33 kg/acre",
                  "nutrient": "K", "method": "Broadcast and mix before sowing."},
             ]},
            {"stage": "First Top Dressing", "days": "45 days (Square formation)",
             "fertilizers": [
                 {"name": "Urea", "dose": "35 kg/acre",
                  "nutrient": "N", "method": "Side dress near plants after weeding and earthing up."},
             ]},
            {"stage": "Second Top Dressing", "days": "75 days (Boll formation)",
             "fertilizers": [
                 {"name": "Urea", "dose": "25 kg/acre",
                  "nutrient": "N", "method": "Broadcast before irrigation."},
                 {"name": "Potassium Nitrate", "dose": "Spray 1% solution",
                  "nutrient": "K+N", "method": "Foliar spray at boll development for fibre quality."},
             ]},
        ],
        "micronutrients": [
            {"name": "Boron", "dose": "Spray 0.2% Borax",
             "symptom": "Shedding of flowers and young bolls",
             "method": "Spray at squaring and flowering stage."},
            {"name": "Magnesium Sulphate", "dose": "Spray 1% solution",
             "symptom": "Interveinal chlorosis on older leaves",
             "method": "Spray 2-3 times during boll development."},
        ],
        "organic": [
            {"name": "FYM", "dose": "10 tons/acre",
             "benefit": "Cotton responds very well to organic matter."},
            {"name": "Neem Cake", "dose": "100 kg/acre",
             "benefit": "Controls soil pests and provides slow-release nitrogen."},
        ],
        "tips": [
            "Potassium is very important for cotton fibre quality — never skip K",
            "Boron spray at flowering reduces boll shedding significantly",
            "Never apply excess nitrogen — causes vegetative growth, less bolls",
        ]
    },
    "sugarcane": {
        "icon": "🎋", "season": "Year-round",
        "npk_required": {"N": 200, "P": 80, "K": 80},
        "schedule": [
            {"stage": "Basal (At Planting)", "days": "0",
             "fertilizers": [
                 {"name": "DAP", "dose": "100 kg/acre",
                  "nutrient": "N+P", "method": "Place in furrow before planting setts."},
                 {"name": "MOP", "dose": "53 kg/acre",
                  "nutrient": "K", "method": "Broadcast in furrow."},
             ]},
            {"stage": "First Top Dressing", "days": "60 days",
             "fertilizers": [
                 {"name": "Urea", "dose": "65 kg/acre",
                  "nutrient": "N", "method": "Side dress after earthing up."},
             ]},
            {"stage": "Second Top Dressing", "days": "120 days",
             "fertilizers": [
                 {"name": "Urea", "dose": "65 kg/acre",
                  "nutrient": "N", "method": "Broadcast before irrigation."},
             ]},
            {"stage": "Third Top Dressing", "days": "180 days (Grand Growth)",
             "fertilizers": [
                 {"name": "Urea", "dose": "44 kg/acre",
                  "nutrient": "N", "method": "Last nitrogen dose. Do not apply after 6 months."},
             ]},
        ],
        "micronutrients": [
            {"name": "Iron Sulphate", "dose": "10 kg/acre or 0.5% spray",
             "symptom": "Yellowing between veins on young leaves",
             "method": "Spray FeSO4 0.5% + citric acid 0.1% solution."},
            {"name": "Zinc Sulphate", "dose": "10 kg/acre",
             "symptom": "Stunted growth, small white leaves",
             "method": "Apply as basal dose mixed with FYM."},
        ],
        "organic": [
            {"name": "Pressmud (Filter Cake)", "dose": "4 tons/acre",
             "benefit": "Best organic source for sugarcane — contains all nutrients."},
            {"name": "Trash Mulching", "dose": "Cover entire inter-row",
             "benefit": "Saves 6 irrigations, adds organic matter after decomposition."},
        ],
        "tips": [
            "Split nitrogen in 4 doses for sugarcane — heavy feeder of N",
            "Pressmud from sugar factory is best organic manure for sugarcane",
            "Stop all fertilizers 3 months before harvest for better sugar content",
        ]
    },
    "tomato": {
        "icon": "🍅", "season": "Rabi/Year-round",
        "npk_required": {"N": 100, "P": 60, "K": 80},
        "schedule": [
            {"stage": "Basal (At Transplanting)", "days": "0",
             "fertilizers": [
                 {"name": "DAP", "dose": "50 kg/acre",
                  "nutrient": "N+P", "method": "Mix in soil before transplanting."},
                 {"name": "MOP", "dose": "53 kg/acre",
                  "nutrient": "K", "method": "Broadcast and mix in soil."},
             ]},
            {"stage": "First Top Dressing", "days": "20-25 days",
             "fertilizers": [
                 {"name": "Urea", "dose": "22 kg/acre",
                  "nutrient": "N", "method": "Side dress near plants."},
                 {"name": "Calcium Nitrate", "dose": "Spray 0.5% solution",
                  "nutrient": "Ca+N", "method": "Prevents blossom end rot."},
             ]},
            {"stage": "Second Top Dressing", "days": "45 days (Flowering)",
             "fertilizers": [
                 {"name": "Urea", "dose": "22 kg/acre",
                  "nutrient": "N", "method": "Side dress. Avoid wetting leaves."},
                 {"name": "0:0:50 (SOP)", "dose": "10 kg/acre",
                  "nutrient": "K", "method": "Drip or broadcast for fruit quality."},
             ]},
        ],
        "micronutrients": [
            {"name": "Calcium Nitrate", "dose": "Spray 0.5% every 15 days",
             "symptom": "Blossom end rot (black patch at bottom of fruit)",
             "method": "Spray on fruits directly. Use drip for soil application."},
            {"name": "Boron", "dose": "Spray 0.1% Borax",
             "symptom": "Hollow fruits, poor fruit set",
             "method": "Spray at flowering stage."},
        ],
        "organic": [
            {"name": "Vermicompost", "dose": "2 tons/acre",
             "benefit": "Improves fruit quality and shelf life."},
            {"name": "Neem Cake", "dose": "100 kg/acre in pit",
             "benefit": "Controls soil nematodes and provides nitrogen slowly."},
        ],
        "tips": [
            "Calcium spray is essential for tomato — prevents blossom end rot",
            "Potassium improves fruit colour, taste and shelf life",
            "Avoid excess nitrogen after flowering — causes cracking and poor quality",
        ]
    },
    "onion": {
        "icon": "🧅", "season": "Rabi",
        "npk_required": {"N": 80, "P": 40, "K": 40},
        "schedule": [
            {"stage": "Basal (At Transplanting)", "days": "0",
             "fertilizers": [
                 {"name": "SSP", "dose": "100 kg/acre",
                  "nutrient": "P+S", "method": "Broadcast and mix in beds before transplanting."},
                 {"name": "MOP", "dose": "27 kg/acre",
                  "nutrient": "K", "method": "Mix in soil at transplanting."},
             ]},
            {"stage": "First Top Dressing", "days": "30 days",
             "fertilizers": [
                 {"name": "Urea", "dose": "35 kg/acre",
                  "nutrient": "N", "method": "Broadcast between rows after weeding."},
             ]},
            {"stage": "Second Top Dressing", "days": "45-50 days (Bulb initiation)",
             "fertilizers": [
                 {"name": "Urea", "dose": "22 kg/acre",
                  "nutrient": "N", "method": "Broadcast. Stop nitrogen after this stage."},
             ]},
        ],
        "micronutrients": [
            {"name": "Sulphur", "dose": "10 kg/acre",
             "symptom": "Pale green leaves, poor bulb pungency",
             "method": "Apply gypsum or SSP as basal. Sulphur improves onion pungency."},
        ],
        "organic": [
            {"name": "FYM (well decomposed)", "dose": "10 tons/acre",
             "benefit": "Onion responds very well to organic matter."},
        ],
        "tips": [
            "Stop nitrogen completely after bulb initiation (50 days)",
            "Sulphur is essential for onion pungency and storage quality",
            "Excess nitrogen causes thick neck and very poor storage",
        ]
    },
    "groundnut": {
        "icon": "🥜", "season": "Kharif/Rabi",
        "npk_required": {"N": 20, "P": 40, "K": 40},
        "schedule": [
            {"stage": "Seed Treatment", "days": "1 day before sowing",
             "fertilizers": [
                 {"name": "Rhizobium Culture", "dose": "200 g per 10 kg seed",
                  "nutrient": "N (Biological)", "method": "Mix with seeds in shade. Sow within 24 hours."},
             ]},
            {"stage": "Basal (At Sowing)", "days": "0",
             "fertilizers": [
                 {"name": "SSP", "dose": "100 kg/acre",
                  "nutrient": "P+S+Ca", "method": "Mix in soil. SSP provides P, S and Ca together."},
                 {"name": "MOP", "dose": "27 kg/acre",
                  "nutrient": "K", "method": "Mix in soil at sowing."},
             ]},
            {"stage": "Gypsum at Pegging", "days": "30-35 days (Pegging stage)",
             "fertilizers": [
                 {"name": "Gypsum", "dose": "100 kg/acre",
                  "nutrient": "Ca+S", "method": "Broadcast between rows. Most critical application for pod filling."},
             ]},
        ],
        "micronutrients": [
            {"name": "Boron", "dose": "Spray 0.2% Borax",
             "symptom": "Empty pods, poor seed filling",
             "method": "Spray at pegging and pod filling stage."},
            {"name": "Iron", "dose": "Spray 0.5% FeSO4",
             "symptom": "Yellowing between veins on young leaves",
             "method": "Spray 2-3 times at 15 day intervals."},
        ],
        "organic": [
            {"name": "FYM", "dose": "5 tons/acre",
             "benefit": "Groundnut needs less fertilizer with good organic matter."},
            {"name": "Neem Cake", "dose": "100 kg/acre",
             "benefit": "Controls soil pests and white grub which attack pods."},
        ],
        "tips": [
            "Gypsum at pegging is the single most important application in groundnut",
            "Never apply excess nitrogen — groundnut fixes its own through Rhizobium",
            "Calcium from gypsum fills the pods — never skip it",
        ]
    },
    "banana": {
        "icon": "🍌", "season": "Year-round",
        "npk_required": {"N": 200, "P": 60, "K": 300},
        "schedule": [
            {"stage": "At Planting", "days": "0",
             "fertilizers": [
                 {"name": "DAP", "dose": "100 g per plant",
                  "nutrient": "N+P", "method": "Mix in pit soil before planting."},
                 {"name": "MOP", "dose": "100 g per plant",
                  "nutrient": "K", "method": "Mix in pit soil."},
             ]},
            {"stage": "1st Month", "days": "30 days",
             "fertilizers": [
                 {"name": "Urea", "dose": "100 g per plant",
                  "nutrient": "N", "method": "Place in ring around plant 30 cm from stem."},
             ]},
            {"stage": "3rd Month", "days": "90 days",
             "fertilizers": [
                 {"name": "Urea", "dose": "150 g per plant",
                  "nutrient": "N", "method": "Ring placement. Water immediately after."},
                 {"name": "MOP", "dose": "150 g per plant",
                  "nutrient": "K", "method": "Banana is a heavy potassium feeder."},
             ]},
            {"stage": "6th Month (Shooting)", "days": "180 days",
             "fertilizers": [
                 {"name": "Urea", "dose": "200 g per plant",
                  "nutrient": "N", "method": "Last major nitrogen dose."},
                 {"name": "MOP", "dose": "200 g per plant",
                  "nutrient": "K", "method": "Potassium critical for bunch weight."},
             ]},
        ],
        "micronutrients": [
            {"name": "Magnesium Sulphate", "dose": "Spray 1% solution monthly",
             "symptom": "Yellow edges on older leaves (Magnesium deficiency)",
             "method": "Spray MgSO4 on leaves monthly."},
            {"name": "Boron", "dose": "Spray 0.1% Borax",
             "symptom": "Distorted leaves, poor bunch formation",
             "method": "Spray at shooting stage."},
        ],
        "organic": [
            {"name": "FYM", "dose": "10 kg per plant per year",
             "benefit": "Essential for banana — apply every 3 months."},
            {"name": "Vermicompost", "dose": "2 kg per plant",
             "benefit": "Improves bunch weight and fruit quality significantly."},
        ],
        "tips": [
            "Banana is highest potassium consuming crop — never skip K",
            "Drip fertigation is ideal for banana — saves 40% fertilizer",
            "Bunch covers (blue sleeves) improve fruit colour and weight",
        ]
    },
}

DEFICIENCY_GUIDE = {
    "N": {
        "name": "Nitrogen (N)",
        "symptom": "Older leaves turn pale yellow starting from leaf tip. Stunted growth.",
        "remedy": "Apply Urea (46% N) or Ammonium Sulphate (21% N). Spray 2% Urea for quick result.",
        "icon": "🍂",
        "color": "#F9A825"
    },
    "P": {
        "name": "Phosphorus (P)",
        "symptom": "Purple or reddish coloration on underside of leaves. Poor root development.",
        "remedy": "Apply DAP or SSP as soil application. Effect visible in 2-3 weeks.",
        "icon": "🟣",
        "color": "#7B1FA2"
    },
    "K": {
        "name": "Potassium (K)",
        "symptom": "Brown scorching on leaf edges (tip burn) starting from older leaves.",
        "remedy": "Apply MOP (60% K2O) or SOP. Foliar spray of 1% KNO3 for quick relief.",
        "icon": "🟤",
        "color": "#E65100"
    },
    "Zn": {
        "name": "Zinc (Zn)",
        "symptom": "White or yellow stripes on young leaves. Small leaves and short internodes.",
        "remedy": "Apply 10 kg ZnSO4 per acre as soil application or spray 0.5% ZnSO4.",
        "icon": "🔵",
        "color": "#1565C0"
    },
    "Fe": {
        "name": "Iron (Fe)",
        "symptom": "Yellowing between veins on young leaves while veins remain green.",
        "remedy": "Spray 0.5% FeSO4 + 0.1% citric acid solution. Repeat every 15 days.",
        "icon": "🟠",
        "color": "#BF360C"
    },
    "Ca": {
        "name": "Calcium (Ca)",
        "symptom": "Tip burn on young leaves. Blossom end rot in tomato/pepper.",
        "remedy": "Apply gypsum 100 kg/acre or spray 0.5% Calcium Nitrate solution.",
        "icon": "⚪",
        "color": "#546E7A"
    },
    "S": {
        "name": "Sulphur (S)",
        "symptom": "Uniform yellowing of young leaves. Delayed maturity.",
        "remedy": "Apply Gypsum 100-200 kg/acre or use SSP as phosphorus source.",
        "icon": "🟡",
        "color": "#F9A825"
    },
    "B": {
        "name": "Boron (B)",
        "symptom": "Hollow stem, poor fruit/pod setting, tip die-back on growing points.",
        "remedy": "Spray 0.2% Borax solution at flowering stage. Repeat after 15 days.",
        "icon": "🟢",
        "color": "#2E7D32"
    },
}


def _safe_float(value, default=0.0):
    """Parse a form value to float, falling back to a default instead of
    raising if the input is empty, non-numeric, or malformed (e.g. a stray
    letter, a comma-formatted number, or extra whitespace)."""
    if value is None:
        return default
    try:
        return float(str(value).strip().replace(",", ""))
    except (ValueError, TypeError):
        return default


def calculate_deficiency(n_have, p_have, k_have, crop_key):
    """Calculate which nutrients are deficient based on soil test values."""
    if crop_key not in FERTILIZER_DATA:
        return []
    required = FERTILIZER_DATA[crop_key]["npk_required"]
    deficiencies = []
    if n_have < required["N"] * 0.6:
        deficiencies.append({
            "nutrient": "N", "severity": "High",
            "have": n_have, "need": required["N"],
            "gap": required["N"] - n_have
        })
    elif n_have < required["N"] * 0.8:
        deficiencies.append({
            "nutrient": "N", "severity": "Medium",
            "have": n_have, "need": required["N"],
            "gap": required["N"] - n_have
        })
    if p_have < required["P"] * 0.6:
        deficiencies.append({
            "nutrient": "P", "severity": "High",
            "have": p_have, "need": required["P"],
            "gap": required["P"] - p_have
        })
    elif p_have < required["P"] * 0.8:
        deficiencies.append({
            "nutrient": "P", "severity": "Medium",
            "have": p_have, "need": required["P"],
            "gap": required["P"] - p_have
        })
    if k_have < required["K"] * 0.6:
        deficiencies.append({
            "nutrient": "K", "severity": "High",
            "have": k_have, "need": required["K"],
            "gap": required["K"] - k_have
        })
    elif k_have < required["K"] * 0.8:
        deficiencies.append({
            "nutrient": "K", "severity": "Medium",
            "have": k_have, "need": required["K"],
            "gap": required["K"] - k_have
        })
    return deficiencies


def calculate_match_score(n_have, p_have, k_have, crop_key):
    """
    Soil NPK match (0-100): how well the farmer's current N, P and K cover
    the crop's requirement. Each nutrient is capped at 100% and the three
    are averaged. This is NOT an ML confidence -- it is a soil-fit score.
    """
    if crop_key not in FERTILIZER_DATA:
        return None
    # No soil values entered (all zero/empty) -> no meaningful score.
    # Returning None makes History show "Rule-based" instead of a false 0%.
    if not any((n_have, p_have, k_have)):
        return None
    required = FERTILIZER_DATA[crop_key]["npk_required"]
    ratios = []
    for have, need in ((n_have, required["N"]),
                       (p_have, required["P"]),
                       (k_have, required["K"])):
        ratios.append(min(max(have, 0) / need, 1.0) if need else 1.0)
    return round(sum(ratios) / len(ratios) * 100, 1)


def _save_fertilizer_recommendations(crop_key, n_have, p_have, k_have, soil_type=None):
    """
    Saves one row per fertilizer application in the crop's stage-wise
    schedule (e.g. Basal DAP, Basal MOP, First Top Dressing Urea, ...).
    This preserves the full multi-stage schedule shown to the farmer as
    historical records, rather than collapsing it into a single pick.

    Every row of the same submission stores the same soil match score.

    Best-effort: logs and rolls back on failure instead of raising, so a
    DB hiccup never breaks the page for the farmer.
    """
    if crop_key not in FERTILIZER_DATA:
        return

    schedule = FERTILIZER_DATA[crop_key].get("schedule", [])
    match_score = calculate_match_score(n_have, p_have, k_have, crop_key)

    try:
        rows = []
        for stage in schedule:
            stage_name = stage.get("stage")
            for fert in stage.get("fertilizers", []):
                rows.append(FertilizerRecommendation(
                    farmer_id=current_user.id,
                    crop_name=crop_key,
                    soil_type=soil_type,
                    nitrogen=n_have,
                    phosphorus=p_have,
                    potassium=k_have,
                    recommended_fertilizer=fert.get("name"),
                    dosage=fert.get("dose"),
                    application_stage=stage_name,
                    notes=fert.get("method"),
                    match_score=match_score,
                ))

        if rows:
            db.session.add_all(rows)
            db.session.commit()

    except Exception:
        db.session.rollback()
        current_app.logger.exception("Failed to save fertilizer recommendations to DB")


@fertilizer_bp.route("/fertilizer", methods=["GET", "POST"])
def fertilizer():
    result       = None
    selected_crop= None
    deficiencies = []

    if request.method == "POST":
        from flask import flash

        crop_key = request.form.get("crop") or request.form.get("crop_hidden", "rice")
        n_have   = _safe_float(request.form.get("nitrogen"))
        p_have   = _safe_float(request.form.get("phosphorus"))
        k_have   = _safe_float(request.form.get("potassium"))

        if crop_key in FERTILIZER_DATA:
            selected_crop = crop_key
            result        = FERTILIZER_DATA[crop_key]
            deficiencies  = calculate_deficiency(n_have, p_have, k_have, crop_key)

            _save_fertilizer_recommendations(crop_key, n_have, p_have, k_have)
        else:
            flash(
                f"We don't have fertilizer data for '{crop_key}' yet. Please select a listed crop.",
                "error"
            )
    else:
        n_have = p_have = k_have = None

    return render_template(
        "farmer/fertilizer.html",
        all_crops=FERTILIZER_DATA,
        result=result,
        selected_crop=selected_crop,
        deficiencies=deficiencies,
        deficiency_guide=DEFICIENCY_GUIDE,
        n_have=n_have,
        p_have=p_have,
        k_have=k_have,
    )


@fertilizer_bp.route("/fertilizer/api")
def fertilizer_api():
    """Flutter-ready JSON endpoint. GET /farmer/fertilizer/api?crop=rice"""
    crop_key = request.args.get("crop", "rice")
    if crop_key not in FERTILIZER_DATA:
        return jsonify({"success": False, "error": "Crop not found"}), 404
    return jsonify({
        "success":          True,
        "crop":             crop_key,
        "data":             FERTILIZER_DATA[crop_key],
        "deficiency_guide": DEFICIENCY_GUIDE,
    })