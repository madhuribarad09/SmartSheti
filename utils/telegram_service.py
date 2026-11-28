# ============================================================
# utils/telegram_service.py
# 100% free, no limits, no expiry. This is your closest free
# equivalent to "instant SMS-style alert."
#
# SETUP (5 minutes, free):
#   1. Open Telegram, search for "@BotFather"
#   2. Send /newbot, follow prompts (name it "SmartSheti Alerts")
#      -> BotFather gives you a bot token like 123456:ABC-...
#   3. Put that token in config.py as TELEGRAM_BOT_TOKEN
#   4. Each farmer must message your bot once (e.g. send /start)
#      to opt in -- this is a Telegram platform rule, same as
#      WhatsApp: a business can't message you first for free.
#      Show a "Connect Telegram" button in the farmer's profile
#      page linking to https://t.me/<your_bot_username>
#   5. When a farmer sends /start, Telegram gives you their
#      chat_id via webhook/getUpdates -- save it on the Farmer
#      row (see farmer.telegram_chat_id below).
# ============================================================

import requests
import logging
from flask import current_app

logger = logging.getLogger(__name__)

TELEGRAM_API = "https://api.telegram.org/bot{token}/{method}"


def send_telegram_message(chat_id: str, message: str) -> bool:
    """Sends one message via your Telegram bot. Free, no rate concerns at this scale."""
    if not current_app.config.get("TELEGRAM_ENABLED", True):
        logger.info(f"[Telegram disabled] Would have sent to {chat_id}: {message[:50]}...")
        return False

    token = current_app.config.get("TELEGRAM_BOT_TOKEN")
    if not token or not chat_id:
        return False

    url = TELEGRAM_API.format(token=token, method="sendMessage")
    try:
        resp = requests.post(url, json={
            "chat_id": chat_id,
            "text": message,
            "parse_mode": "HTML",
        }, timeout=8)
        data = resp.json()
        if data.get("ok"):
            return True
        logger.warning(f"Telegram send failed: {data}")
        return False
    except (requests.RequestException, ValueError) as e:
        # FIX: resp.json() raises json.JSONDecodeError (a ValueError
        # subclass) if Telegram ever returns a non-JSON body -- a gateway
        # error page during an outage, an empty response, etc. That wasn't
        # caught by requests.RequestException alone, so it could propagate
        # into notify() and crash the request that triggered the alert.
        logger.error(f"Telegram send error: {e}")
        return False


def get_chat_id_for_new_starts(last_update_id: int = 0):
    """
    Polls Telegram for farmers who just sent /start to your bot,
    so you can link their chat_id to their Farmer row.
    Call this from a simple polling loop, or better: set up a
    webhook (also free) once you deploy publicly.

    Returns list of {"chat_id": ..., "username": ..., "update_id": ...}
    """
    token = current_app.config.get("TELEGRAM_BOT_TOKEN")
    if not token:
        return []

    url = TELEGRAM_API.format(token=token, method="getUpdates")
    try:
        resp = requests.get(url, params={"offset": last_update_id + 1, "timeout": 5}, timeout=10)
        data = resp.json()
        results = []
        for update in data.get("result", []):
            msg = update.get("message", {})
            if msg.get("text") == "/start":
                results.append({
                    "chat_id": str(msg["chat"]["id"]),
                    "username": msg["chat"].get("username", ""),
                    "update_id": update["update_id"],
                })
        return results
    except (requests.RequestException, ValueError) as e:
        # Same fix as send_telegram_message() above -- catch JSON decode
        # failures too, not just network-level RequestExceptions.
        logger.error(f"Telegram getUpdates failed: {e}")
        return []


# ------------------------------------------------------------
# Add to Farmer model:
#   telegram_chat_id = db.Column(db.String(50), nullable=True)
#
# Simplest opt-in flow for your app:
#   1. templates/farmer/profile.html shows a "Connect Telegram" button
#      linking to https://t.me/YourBotUsername
#   2. Farmer taps it, opens Telegram, sends /start
#   3. A small route (e.g. routes/telegram_link.py) with a "Check
#      connection" button calls get_chat_id_for_new_starts(), matches
#      the farmer by asking them to type a short one-time code your
#      bot echoes back, and saves chat_id to their row.
# This is the standard free pattern -- no paid verification needed.
# ------------------------------------------------------------