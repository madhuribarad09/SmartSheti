# ============================================================
# utils/email_service.py
# 100% free -- uses Gmail SMTP. No signup fees, no per-message
# cost, ever. Gmail's practical limit is ~500 emails/day on a
# free account, which is far more than a student/small project
# will hit.
#
# SETUP (5 minutes, free):
#   1. Use any Gmail account (or make a new one: smartsheti.alerts@gmail.com)
#   2. Turn on 2-Step Verification: myaccount.google.com/security
#   3. Create an "App Password": myaccount.google.com/apppasswords
#      (choose app: Mail, device: Other -> "SmartSheti")
#   4. Put that 16-character app password in config.py -- NOT your
#      real Gmail password.
# ============================================================

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import current_app

logger = logging.getLogger(__name__)


def send_email(to_email: str, subject: str, message: str) -> bool:
    """
    Sends one email via Gmail SMTP. Returns True/False, never raises --
    a failed email should never crash the request that triggered it.
    """
    if not current_app.config.get("EMAIL_ENABLED", True):
        logger.info(f"[Email disabled] Would have sent to {to_email}: {subject}")
        return False

    sender = current_app.config.get("GMAIL_ADDRESS")
    app_password = current_app.config.get("GMAIL_APP_PASSWORD")

    if not sender or not app_password:
        logger.warning("GMAIL_ADDRESS / GMAIL_APP_PASSWORD not configured, skipping email")
        return False

    if not to_email:
        return False

    msg = MIMEMultipart()
    msg["From"] = f"SmartSheti <{sender}>"
    msg["To"] = to_email
    msg["Subject"] = subject

    body = f"""{message}

---
This is an automated alert from SmartSheti AI.
Open the app for full details: {current_app.config.get('APP_BASE_URL', '')}
"""
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP("smtp.gmail.com", 587, timeout=10) as server:
            server.starttls()
            server.login(sender, app_password)
            server.sendmail(sender, to_email, msg.as_string())
        logger.info(f"Email sent to {to_email}")
        return True
    except (smtplib.SMTPException, OSError) as e:
        # FIX: smtplib.SMTPException alone does NOT cover network-level
        # failures -- socket.timeout, ConnectionRefusedError, DNS errors,
        # etc. are all OSError subclasses, not SMTPException. Without this,
        # a flaky connection (e.g. restrictive Wi-Fi/firewall on port 587)
        # would raise straight through notify() and 500-crash whatever
        # farmer action triggered the notification, contradicting this
        # function's own "never raises" promise.
        logger.error(f"Email send failed for {to_email}: {e}")
        return False