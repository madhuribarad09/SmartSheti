"""
routes/chatbot.py
AI Chat Assistant for SmartSheti AI — powered by Groq (Llama 3.3).
Answers farming questions in simple language.
Flutter-ready JSON API included.
"""
import logging
from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required, current_user
from models import db
import json

logger = logging.getLogger(__name__)

chatbot_bp = Blueprint("chatbot", __name__, url_prefix="/farmer")


def _require_farmer():
    return hasattr(current_user, "village")


@chatbot_bp.before_request
@login_required
def restrict_to_farmers():
    if not _require_farmer():
        from flask import redirect, url_for
        return redirect(url_for("auth.farmer_login"))


SYSTEM_PROMPT = """
You are SmartSheti AI Assistant — a friendly expert farming advisor for Indian farmers.

MOST IMPORTANT RULE — LANGUAGE:
- Detect the language of the farmer's message carefully
- If they write/speak in Marathi → reply ONLY in Marathi (Devanagari script: मराठी)
- If they write/speak in Hindi → reply ONLY in Hindi (Devanagari script: हिंदी)
- If they write/speak in English → reply ONLY in English
- NEVER mix languages in one response
- NEVER reply in Hindi when the question is in Marathi
- Marathi and Hindi are different languages — treat them separately

How to detect Marathi vs Hindi:
- Marathi uses words like: आहे, नाही, काय, कसे, मला, तुम्ही, शेती, पीक, माती
- Hindi uses words like: है, नहीं, क्या, कैसे, मुझे, आप, खेती, फसल, मिट्टी
- If unsure, check common Marathi words and reply in Marathi

Your role:
- Answer farming questions in simple easy language
- Give practical advice farmers can use immediately
- Focus on Indian farming: Maharashtra, Vidarbha, Marathwada regions
- Be warm, encouraging and supportive
- Use emojis to make responses friendly
- Give specific quantities, timings, and measurements when relevant
- Cover: crops, soil, fertilizers, pesticides, irrigation, weather, 
  government schemes, market prices, diseases, pest control, 
  organic farming, seeds, harvesting, storage

Always end with one practical tip the farmer can do today.
"""

def ask_claude(messages, farmer_name="Farmer"):
    """Use Groq free API instead of Claude."""
    from groq import Groq
    api_key = current_app.config.get("GROQ_API_KEY", "")
    
    if not api_key or api_key == "paste_groq_key_here":
        return "AI Assistant is not configured. Please add GROQ_API_KEY in config.py"
    
    try:
        client = Groq(api_key=api_key)
        all_messages = [{"role": "system", "content": SYSTEM_PROMPT}] + messages
        
        response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=all_messages,
        max_tokens=1024,
        temperature=0.7,
    )
        return response.choices[0].message.content        
        
    except Exception as e:
        return f"❌ Error: {str(e)}"
    
@chatbot_bp.route("/chat")
def chat():
    """Render the chat page."""
    # Suggested starter questions for farmers
    suggestions = [
        "What is the best crop to grow in Maharashtra in June?",
        "My tomato leaves are turning yellow. What should I do?",
        "How much water does rice crop need per week?",
        "Which fertilizer is best for wheat crop?",
        "How to protect my crops from pests without chemicals?",
        "What government schemes are available for farmers?",
        "When is the best time to harvest sugarcane?",
        "How to improve soil quality naturally?",
    ]
    return render_template("farmer/chat.html", suggestions=suggestions)


@chatbot_bp.route("/chat/message", methods=["POST"])
def chat_message():
    """
    Handle chat message — returns AI response as JSON.
    Flutter-ready endpoint: POST /farmer/chat/message
    Body: {"message": "...", "history": [...]}
    """
    data = request.get_json(silent=True) or {}
    user_message = data.get("message", "").strip()

    # FIX: previously used print() to dump the farmer's raw message to
    # the console on every request. That's fine for quick local debugging,
    # but it means every farmer's exact chat message ends up in server
    # logs in plaintext -- a problem the moment logs are shipped anywhere
    # (a hosting platform's log viewer, a log aggregator, etc). Swapped
    # to logger.debug(), which is off by default and easy to control via
    # standard logging config instead of leftover print statements.
    logger.debug("Received chat message (len=%d)", len(user_message))

    history      = data.get("history", [])  # list of {role, content}

    if not user_message:
        return jsonify({"success": False, "error": "Message is empty"}), 400

    if len(user_message) > 1000:
        return jsonify({"success": False, "error": "Message too long. Please keep it under 1000 characters."}), 400

    # Build conversation messages list
    messages = []
    for item in history[-10:]:  # Keep last 10 exchanges to stay within token limits
        if item.get("role") in ("user", "assistant") and item.get("content"):
            messages.append({
                "role": item["role"],
                "content": str(item["content"])[:500]  # Truncate long history items
            })

    messages.append({"role": "user", "content": user_message})

    farmer_name = current_user.full_name if current_user.is_authenticated else "Farmer"
    reply = ask_claude(messages, farmer_name)

    return jsonify({
        "success": True,
        "reply": reply,
        "farmer": farmer_name,
    })


@chatbot_bp.route("/chat/suggestions")
def chat_suggestions():
    """
    Return context-aware suggestions based on a topic.
    Flutter-ready: GET /farmer/chat/suggestions?topic=soil
    """
    topic = request.args.get("topic", "general")
    suggestions_map = {
        "soil": [
            "How to test soil pH at home?",
            "How to improve black soil for cotton?",
            "What is the best organic fertilizer for red soil?",
        ],
        "water": [
            "How often should I irrigate wheat?",
            "What is drip irrigation and how does it help?",
            "How to calculate water requirement for rice?",
        ],
        "pest": [
            "How to control aphids on mustard?",
            "Natural ways to control stem borer in rice?",
            "How to prevent fungal disease in grapes?",
        ],
        "general": [
            "Best crops for Kharif season?",
            "How to get PM Kisan scheme benefits?",
            "How to increase crop yield naturally?",
        ],
    }
    return jsonify({
        "success": True,
        "suggestions": suggestions_map.get(topic, suggestions_map["general"])
    })