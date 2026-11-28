"""
utils/translations.py
Complete translations for SmartSheti AI in English, Hindi, and Marathi.

Two kinds of translation live here:
  1. TRANSLATIONS  - static UI labels, used in templates as {{ t.key }}
  2. VALUE_MAP     - dynamic data (crop names, districts), used as {{ value | tr(lang) }}
"""

TRANSLATIONS = {

    # ===== NAVIGATION =====
    "nav_dashboard":       {"en": "Dashboard",         "hi": "डैशबोर्ड",        "mr": "डॅशबोर्ड"},
    "nav_crop_rec":        {"en": "Crop Recommendation","hi": "फसल सिफारिश",     "mr": "पीक शिफारस"},
    "nav_ai_assistant":    {"en": "AI Assistant",       "hi": "AI सहायक",         "mr": "AI सहाय्यक"},
    "nav_history":         {"en": "History",            "hi": "इतिहास",           "mr": "इतिहास"},
    "nav_weather":         {"en": "Weather",            "hi": "मौसम",             "mr": "हवामान"},
    "nav_profile":         {"en": "My Profile",         "hi": "मेरी प्रोफाइल",   "mr": "माझी प्रोफाइल"},
    "nav_schemes":         {"en": "Govt Schemes",       "hi": "सरकारी योजनाएं",  "mr": "सरकारी योजना"},
    "nav_feedback":        {"en": "Feedback",           "hi": "प्रतिक्रिया",     "mr": "अभिप्राय"},
    "nav_logout":          {"en": "Logout",             "hi": "लॉगआउट",          "mr": "लॉगआउट"},
    "nav_main_menu":       {"en": "Main Menu",          "hi": "मुख्य मेनू",      "mr": "मुख्य मेनू"},
    "nav_resources":       {"en": "Resources",          "hi": "संसाधन",          "mr": "संसाधने"},
    "nav_account":         {"en": "Account",            "hi": "खाता",            "mr": "खाते"},

    # New sidebar section headers / items
    "nav_ai_tools":        {"en": "AI Tools",           "hi": "AI उपकरण",        "mr": "AI साधने"},
    "nav_activity":        {"en": "Activity",           "hi": "गतिविधि",         "mr": "क्रियाकलाप"},
    "nav_notifications":   {"en": "Notifications",      "hi": "सूचनाएं",         "mr": "सूचना"},
    "nav_crop_info":       {"en": "Crop Info",          "hi": "फसल जानकारी",     "mr": "पीक माहिती"},

    # ===== DASHBOARD =====
    "dash_welcome":        {"en": "Hello",              "hi": "नमस्ते",          "mr": "नमस्कार"},
    "dash_total_rec":      {"en": "Total Recommendations", "hi": "कुल सिफारिशें", "mr": "एकूण शिफारसी"},
    "dash_your_district":  {"en": "Your District",      "hi": "आपका जिला",       "mr": "तुमचा जिल्हा"},
    "dash_ai_accuracy":    {"en": "AI Accuracy",        "hi": "AI सटीकता",       "mr": "AI अचूकता"},
    "dash_notifications":  {"en": "Notifications",      "hi": "सूचनाएं",         "mr": "सूचना"},
    "dash_recent_rec":     {"en": "Recent Recommendations", "hi": "हाल की सिफारिशें", "mr": "अलीकडील शिफारसी"},
    "dash_view_all":       {"en": "View All History",   "hi": "सभी इतिहास देखें","mr": "सर्व इतिहास पहा"},
    "dash_quick_actions":  {"en": "Quick Actions",      "hi": "त्वरित क्रियाएं", "mr": "त्वरित क्रिया"},
    "dash_new_rec":        {"en": "New Recommendation", "hi": "नई सिफारिश",      "mr": "नवीन शिफारस"},
    "dash_view_history":   {"en": "View History",       "hi": "इतिहास देखें",    "mr": "इतिहास पहा"},
    "dash_govt_schemes":   {"en": "Govt Schemes",       "hi": "सरकारी योजनाएं",  "mr": "सरकारी योजना"},
    "dash_give_feedback":  {"en": "Give Feedback",      "hi": "प्रतिक्रिया दें", "mr": "अभिप्राय द्या"},
    "dash_no_rec":         {"en": "No recommendations yet.", "hi": "अभी तक कोई सिफारिश नहीं।", "mr": "अद्याप कोणतीही शिफारस नाही।"},
    "dash_first_rec":      {"en": "Get First Recommendation", "hi": "पहली सिफारिश प्राप्त करें", "mr": "पहिली शिफारस मिळवा"},
    "dash_no_notif":       {"en": "No notifications yet.", "hi": "अभी तक कोई सूचना नहीं।", "mr": "अद्याप कोणतीही सूचना नाही।"},

    # ===== CROP RECOMMENDATION =====
    "rec_title":           {"en": "AI Crop Recommendation",  "hi": "AI फसल सिफारिश",    "mr": "AI पीक शिफारस"},
    "rec_enter_data":      {"en": "Enter Your Soil & Climate Data", "hi": "अपनी मिट्टी और जलवायु डेटा दर्ज करें", "mr": "तुमची माती आणि हवामान माहिती भरा"},
    "rec_nitrogen":        {"en": "Nitrogen (N) kg/ha",      "hi": "नाइट्रोजन (N) kg/ha", "mr": "नायट्रोजन (N) kg/ha"},
    "rec_phosphorus":      {"en": "Phosphorus (P) kg/ha",    "hi": "फास्फोरस (P) kg/ha",  "mr": "फॉस्फरस (P) kg/ha"},
    "rec_potassium":       {"en": "Potassium (K) kg/ha",     "hi": "पोटेशियम (K) kg/ha",  "mr": "पोटॅशियम (K) kg/ha"},
    "rec_temperature":     {"en": "Temperature (°C)",        "hi": "तापमान (°C)",          "mr": "तापमान (°C)"},
    "rec_humidity":        {"en": "Humidity (%)",            "hi": "आर्द्रता (%)",         "mr": "आर्द्रता (%)"},
    "rec_rainfall":        {"en": "Rainfall (mm)",           "hi": "वर्षा (mm)",           "mr": "पाऊस (mm)"},
    "rec_ph":              {"en": "Soil pH",                 "hi": "मिट्टी pH",            "mr": "माती pH"},
    "rec_get_rec":         {"en": "Get AI Recommendation",   "hi": "AI सिफारिश प्राप्त करें", "mr": "AI शिफारस मिळवा"},
    "rec_recommended":     {"en": "AI Recommended Crop",     "hi": "AI अनुशंसित फसल",     "mr": "AI शिफारस केलेले पीक"},
    "rec_confidence":      {"en": "Confidence Score",        "hi": "विश्वास स्कोर",        "mr": "विश्वास स्कोर"},
    "rec_season":          {"en": "Season",                  "hi": "मौसम",                 "mr": "हंगाम"},
    "rec_yield":           {"en": "Expected Yield",          "hi": "अपेक्षित उपज",         "mr": "अपेक्षित उत्पन्न"},
    "rec_demand":          {"en": "Market Demand",           "hi": "बाजार मांग",           "mr": "बाजार मागणी"},
    "rec_water":           {"en": "Water Need",              "hi": "पानी की जरूरत",        "mr": "पाण्याची गरज"},
    "rec_profit":          {"en": "Profit Estimate",         "hi": "लाभ अनुमान",           "mr": "नफ्याचा अंदाज"},
    "rec_why":             {"en": "Why This Crop?",          "hi": "यह फसल क्यों?",        "mr": "हे पीक का?"},
    "rec_new":             {"en": "New Recommendation",      "hi": "नई सिफारिश",           "mr": "नवीन शिफारस"},

    # ===== WEATHER =====
    "weather_title":       {"en": "Weather & Farm Advice",   "hi": "मौसम और खेत सलाह",    "mr": "हवामान आणि शेत सल्ला"},
    "weather_search":      {"en": "Get Weather",             "hi": "मौसम देखें",           "mr": "हवामान पहा"},
    "weather_detect":      {"en": "Detect Location",         "hi": "स्थान पहचानें",        "mr": "स्थान शोधा"},
    "weather_forecast":    {"en": "5-Day Forecast",          "hi": "5 दिन का पूर्वानुमान", "mr": "५ दिवसांचा अंदाज"},
    "weather_advice":      {"en": "What Should You Do on Your Farm Today?", "hi": "आज आपको खेत में क्या करना चाहिए?", "mr": "आज शेतात काय करावे?"},
    "weather_humidity":    {"en": "Humidity",                "hi": "आर्द्रता",             "mr": "आर्द्रता"},
    "weather_wind":        {"en": "Wind Speed",              "hi": "हवा की गति",           "mr": "वाऱ्याचा वेग"},
    "weather_pressure":    {"en": "Pressure",                "hi": "दबाव",                 "mr": "दाब"},
    "weather_visibility":  {"en": "Visibility",              "hi": "दृश्यता",              "mr": "दृश्यमानता"},
    "weather_sunrise":     {"en": "Sunrise",                 "hi": "सूर्योदय",             "mr": "सूर्योदय"},
    "weather_sunset":      {"en": "Sunset",                  "hi": "सूर्यास्त",            "mr": "सूर्यास्त"},

    # ===== HISTORY =====
    "history_title":       {"en": "Recommendation History",  "hi": "सिफारिश इतिहास",      "mr": "शिफारस इतिहास"},
    "history_crop":        {"en": "Crop",                    "hi": "फसल",                  "mr": "पीक"},
    "history_confidence":  {"en": "Confidence",              "hi": "विश्वास",              "mr": "विश्वास"},
    "history_season":      {"en": "Season",                  "hi": "मौसम",                 "mr": "हंगाम"},
    "history_profit":      {"en": "Profit",                  "hi": "लाभ",                  "mr": "नफा"},
    "history_date":        {"en": "Date",                    "hi": "दिनांक",               "mr": "दिनांक"},
    "history_no_data":     {"en": "No recommendations yet.", "hi": "अभी तक कोई सिफारिश नहीं।", "mr": "अद्याप कोणतीही शिफारस नाही।"},

    # ===== PROFILE =====
    "profile_title":       {"en": "My Profile",              "hi": "मेरी प्रोफाइल",       "mr": "माझी प्रोफाइल"},
    "profile_name":        {"en": "Full Name",               "hi": "पूरा नाम",             "mr": "पूर्ण नाव"},
    "profile_email":       {"en": "Email (read-only)",       "hi": "ईमेल (केवल पढ़ें)",   "mr": "ईमेल (फक्त वाचा)"},
    "profile_phone":       {"en": "Phone",                   "hi": "फोन",                  "mr": "फोन"},
    "profile_village":     {"en": "Village",                 "hi": "गांव",                 "mr": "गाव"},
    "profile_district":    {"en": "District",                "hi": "जिला",                 "mr": "जिल्हा"},
    "profile_state":       {"en": "State",                   "hi": "राज्य",                "mr": "राज्य"},
    "profile_save":        {"en": "Save Changes",            "hi": "परिवर्तन सहेजें",      "mr": "बदल जतन करा"},

    # ===== FEEDBACK =====
    "feedback_title":      {"en": "Feedback",                "hi": "प्रतिक्रिया",          "mr": "अभिप्राय"},
    "feedback_share":      {"en": "Share Your Experience",   "hi": "अपना अनुभव साझा करें", "mr": "तुमचा अनुभव सांगा"},
    "feedback_rating":     {"en": "Rating",                  "hi": "रेटिंग",               "mr": "रेटिंग"},
    "feedback_message":    {"en": "Your Message",            "hi": "आपका संदेश",           "mr": "तुमचा संदेश"},
    "feedback_submit":     {"en": "Submit Feedback",         "hi": "प्रतिक्रिया भेजें",   "mr": "अभिप्राय पाठवा"},
    "feedback_past":       {"en": "Your Past Feedback",      "hi": "आपकी पिछली प्रतिक्रिया", "mr": "तुमचा मागील अभिप्राय"},

    # ===== SCHEMES =====
    "schemes_title":       {"en": "Government Schemes",      "hi": "सरकारी योजनाएं",      "mr": "सरकारी योजना"},
    "schemes_learn":       {"en": "Learn More",              "hi": "अधिक जानें",           "mr": "अधिक जाणून घ्या"},
    "schemes_empty":       {"en": "No schemes added yet.",   "hi": "अभी तक कोई योजना नहीं।", "mr": "अद्याप कोणतीही योजना नाही।"},

    # ===== CHAT =====
    "chat_title":          {"en": "AI Farm Assistant",       "hi": "AI कृषि सहायक",       "mr": "AI शेती सहाय्यक"},
    "chat_placeholder":    {"en": "Type your farming question...", "hi": "अपना कृषि प्रश्न लिखें...", "mr": "तुमचा शेतीचा प्रश्न लिहा..."},
    "chat_online":         {"en": "Online — Ready to help",  "hi": "ऑनलाइन — मदद के लिए तैयार", "mr": "ऑनलाइन — मदतीसाठी तयार"},
    "chat_clear":          {"en": "Clear",                   "hi": "साफ करें",             "mr": "साफ करा"},
    "chat_ask_about":      {"en": "Ask About",               "hi": "पूछें",                "mr": "विचारा"},

    # ===== COMMON =====
    "common_search":       {"en": "Search",                  "hi": "खोजें",               "mr": "शोधा"},
    "common_save":         {"en": "Save",                    "hi": "सहेजें",              "mr": "जतन करा"},
    "common_delete":       {"en": "Delete",                  "hi": "हटाएं",               "mr": "हटवा"},
    "common_add":          {"en": "Add",                     "hi": "जोड़ें",              "mr": "जोडा"},
    "common_back":         {"en": "Back",                    "hi": "वापस",                "mr": "मागे"},
    "common_cancel":       {"en": "Cancel",                  "hi": "रद्द करें",           "mr": "रद्द करा"},
    "common_loading":      {"en": "Loading...",              "hi": "लोड हो रहा है...",    "mr": "लोड होत आहे..."},
    "common_error":        {"en": "Something went wrong.",   "hi": "कुछ गलत हुआ।",       "mr": "काहीतरी चुकले।"},
    "common_language":     {"en": "Language",                "hi": "भाषा",                "mr": "भाषा"},

    # ===== LANGUAGE NAMES =====
    # (fixed: lang_hindi previously had "Marathi" as its English text)
    "lang_english":        {"en": "English",                 "hi": "English",             "mr": "English"},
    "lang_hindi":          {"en": "Hindi",                   "hi": "हिंदी",               "mr": "हिंदी"},
    "lang_marathi":        {"en": "Marathi",                 "hi": "मराठी",               "mr": "मराठी"},
    "lang_select":         {"en": "Select Language",         "hi": "भाषा चुनें",          "mr": "भाषा निवडा"},

    # ===== NOTIFICATION DROPDOWN =====
    "notif_mark_all":      {"en": "Mark all read",           "hi": "सभी पढ़ा हुआ चिह्नित करें", "mr": "सर्व वाचले म्हणून खूण करा"},
    "notif_view_all":      {"en": "View all",                "hi": "सभी देखें",           "mr": "सर्व पहा"},
    "notif_none":          {"en": "No notifications yet",    "hi": "अभी तक कोई सूचना नहीं", "mr": "अद्याप कोणतीही सूचना नाही"},

    # ===== NOTIFICATIONS PAGE =====
    "notif_clear_all":     {"en": "Clear all",               "hi": "सभी हटाएं",           "mr": "सर्व हटवा"},
    "notif_delete":        {"en": "Delete notification",     "hi": "सूचना हटाएं",         "mr": "सूचना हटवा"},
    "notif_empty_title":   {"en": "No Notifications Yet",    "hi": "अभी तक कोई सूचना नहीं", "mr": "अद्याप कोणतीही सूचना नाही"},
    "notif_empty_msg":     {"en": "Admin announcements and updates will appear here.", "hi": "एडमिन की घोषणाएं और अपडेट यहां दिखाई देंगे।", "mr": "प्रशासकाच्या घोषणा आणि अपडेट्स येथे दिसतील."},
    "notif_confirm_delete":{"en": "Delete this notification?", "hi": "क्या यह सूचना हटानी है?", "mr": "ही सूचना हटवायची का?"},
    "notif_confirm_clear": {"en": "Delete ALL notifications? This cannot be undone.", "hi": "सभी सूचनाएं हटानी हैं? इसे वापस नहीं किया जा सकता।", "mr": "सर्व सूचना हटवायच्या का? हे पूर्ववत करता येणार नाही."},
    "notif_delete_failed": {"en": "Could not delete the notification. Please try again.", "hi": "सूचना हटाई नहीं जा सकी। कृपया पुनः प्रयास करें।", "mr": "सूचना हटवता आली नाही. कृपया पुन्हा प्रयत्न करा."},
    "notif_clear_failed":  {"en": "Could not clear notifications. Please try again.", "hi": "सूचनाएं साफ नहीं हो सकीं। कृपया पुनः प्रयास करें।", "mr": "सूचना साफ करता आल्या नाहीत. कृपया पुन्हा प्रयत्न करा."},

    # ===== LOGOUT MODAL =====
    "logout_title":        {"en": "Confirm Logout",          "hi": "लॉगआउट की पुष्टि करें", "mr": "लॉगआउटची पुष्टी करा"},
    "logout_msg":          {"en": "Are you sure you want to logout?", "hi": "क्या आप वाकई लॉगआउट करना चाहते हैं?", "mr": "तुम्हाला खरोखर लॉगआउट करायचे आहे का?"},

    # ===== AI TOOLS =====
    "nav_calendar":        {"en": "Crop Calendar",           "hi": "फसल कैलेंडर",         "mr": "पीक दिनदर्शिका"},
    "nav_fertilizer":      {"en": "Fertilizer",              "hi": "उर्वरक",               "mr": "खत"},
    "nav_disease":         {"en": "Disease Detection",       "hi": "रोग पहचान",           "mr": "रोग ओळख"},
    "nav_yield":           {"en": "Yield Prediction",        "hi": "उपज भविष्यवाणी",     "mr": "उत्पन्न अंदाज"},
}


# ============================================================
# DYNAMIC VALUES (crop names, districts) - come from the DB/API
# in English, so they are translated with a lookup instead.
# Keys are lowercase; lookup is case-insensitive.
# ============================================================
_CROPS = {
    # name: (hindi, marathi)
    "rice": ("चावल", "तांदूळ"),
    "maize": ("मक्का", "मका"),
    "wheat": ("गेहूं", "गहू"),
    "jowar": ("ज्वार", "ज्वारी"),
    "sorghum": ("ज्वार", "ज्वारी"),
    "bajra": ("बाजरा", "बाजरी"),
    "chickpea": ("चना", "हरभरा"),
    "kidneybeans": ("राजमा", "राजमा"),
    "pigeonpeas": ("अरहर (तूर)", "तूर"),
    "mothbeans": ("मोठ", "मटकी"),
    "mungbean": ("मूंग", "मूग"),
    "blackgram": ("उड़द", "उडीद"),
    "lentil": ("मसूर", "मसूर"),
    "pomegranate": ("अनार", "डाळिंब"),
    "banana": ("केला", "केळी"),
    "mango": ("आम", "आंबा"),
    "grapes": ("अंगूर", "द्राक्षे"),
    "watermelon": ("तरबूज", "टरबूज"),
    "muskmelon": ("खरबूजा", "खरबूज"),
    "apple": ("सेब", "सफरचंद"),
    "orange": ("संतरा", "संत्री"),
    "papaya": ("पपीता", "पपई"),
    "coconut": ("नारियल", "नारळ"),
    "cotton": ("कपास", "कापूस"),
    "jute": ("जूट", "ताग"),
    "coffee": ("कॉफी", "कॉफी"),
    "groundnut": ("मूंगफली", "भुईमूग"),
    "sugarcane": ("गन्ना", "ऊस"),
    "soybean": ("सोयाबीन", "सोयाबीन"),
    "onion": ("प्याज", "कांदा"),
    "tomato": ("टमाटर", "टोमॅटो"),
    "potato": ("आलू", "बटाटा"),
    "sunflower": ("सूरजमुखी", "सूर्यफूल"),
    "turmeric": ("हल्दी", "हळद"),
    "ginger": ("अदरक", "आले"),
    "chilli": ("मिर्च", "मिरची"),
    "brinjal": ("बैंगन", "वांगी"),
    "cabbage": ("पत्ता गोभी", "कोबी"),
    "cauliflower": ("फूलगोभी", "फुलकोबी"),
}

_DISTRICTS = {
    "ahmednagar": ("अहमदनगर", "अहमदनगर"),
    "akola": ("अकोला", "अकोला"),
    "amravati": ("अमरावती", "अमरावती"),
    "aurangabad": ("औरंगाबाद", "औरंगाबाद"),
    "chhatrapati sambhajinagar": ("छत्रपति संभाजीनगर", "छत्रपती संभाजीनगर"),
    "beed": ("बीड", "बीड"),
    "bhandara": ("भंडारा", "भंडारा"),
    "buldhana": ("बुलढाणा", "बुलढाणा"),
    "chandrapur": ("चंद्रपुर", "चंद्रपूर"),
    "dhule": ("धुले", "धुळे"),
    "gadchiroli": ("गढ़चिरौली", "गडचिरोली"),
    "gondia": ("गोंदिया", "गोंदिया"),
    "hingoli": ("हिंगोली", "हिंगोली"),
    "jalgaon": ("जलगांव", "जळगाव"),
    "jalna": ("जालना", "जालना"),
    "kolhapur": ("कोल्हापुर", "कोल्हापूर"),
    "latur": ("लातूर", "लातूर"),
    "mumbai city": ("मुंबई शहर", "मुंबई शहर"),
    "mumbai suburban": ("मुंबई उपनगर", "मुंबई उपनगर"),
    "mumbai": ("मुंबई", "मुंबई"),
    "nagpur": ("नागपुर", "नागपूर"),
    "nanded": ("नांदेड़", "नांदेड"),
    "nandurbar": ("नंदुरबार", "नंदुरबार"),
    "nashik": ("नाशिक", "नाशिक"),
    "osmanabad": ("उस्मानाबाद", "उस्मानाबाद"),
    "dharashiv": ("धाराशिव", "धाराशिव"),
    "palghar": ("पालघर", "पालघर"),
    "parbhani": ("परभणी", "परभणी"),
    "pune": ("पुणे", "पुणे"),
    "raigad": ("रायगढ़", "रायगड"),
    "ratnagiri": ("रत्नागिरी", "रत्नागिरी"),
    "sangli": ("सांगली", "सांगली"),
    "satara": ("सतारा", "सातारा"),
    "sindhudurg": ("सिंधुदुर्ग", "सिंधुदुर्ग"),
    "solapur": ("सोलापुर", "सोलापूर"),
    "thane": ("ठाणे", "ठाणे"),
    "wardha": ("वर्धा", "वर्धा"),
    "washim": ("वाशिम", "वाशिम"),
    "yavatmal": ("यवतमाळ", "यवतमाळ"),
}

_STATES = {
    "maharashtra": ("महाराष्ट्र", "महाराष्ट्र"),
    "goa": ("गोवा", "गोवा"),
    "karnataka": ("कर्नाटक", "कर्नाटक"),
    "gujarat": ("गुजरात", "गुजरात"),
    "madhya pradesh": ("मध्य प्रदेश", "मध्य प्रदेश"),
    "telangana": ("तेलंगाना", "तेलंगणा"),
}

# Build VALUE_MAP: {"hi": {"papaya": "पपीता", ...}, "mr": {...}}
VALUE_MAP = {"hi": {}, "mr": {}}
for _group in (_CROPS, _DISTRICTS, _STATES):
    for _key, (_hi, _mr) in _group.items():
        VALUE_MAP["hi"][_key] = _hi
        VALUE_MAP["mr"][_key] = _mr


def get_translation(key: str, lang: str = "en") -> str:
    """
    Get translated text for a given key and language.
    Falls back to English if key or language not found.
    """
    if key in TRANSLATIONS:
        return TRANSLATIONS[key].get(lang, TRANSLATIONS[key].get("en", key))
    return key


def get_all_translations(lang: str = "en") -> dict:
    """Return all translations for a given language as a flat dict."""
    return {key: get_translation(key, lang) for key in TRANSLATIONS}


def tr_value(value, lang: str = "en"):
    """
    Translate a dynamic value (crop name, district, state).
    Case-insensitive. Returns the original value if no translation exists.
    Usage in templates:  {{ rec.crop_name | tr(lang) }}
    """
    if value is None or lang == "en":
        return value
    return VALUE_MAP.get(lang, {}).get(str(value).strip().lower(), value)