import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, "connect.env"))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY")

    DB_USER = os.environ.get("DB_USER")
    DB_PASSWORD = os.environ.get("DB_PASSWORD")
    DB_HOST = os.environ.get("DB_HOST")
    DB_PORT = os.environ.get("DB_PORT")
    DB_NAME = os.environ.get("DB_NAME")
    WEATHER_API_KEY = os.environ.get("WEATHER_API_KEY")
    GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
    

    EMAIL_ENABLED = True
    GMAIL_ADDRESS = os.environ.get("GMAIL_ADDRESS")
    GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")

    TELEGRAM_ENABLED = True
    TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")

    APP_BASE_URL = "http://10.135.95.99:5000"  # update when deployed

    SQLALCHEMY_DATABASE_URI = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    WTF_CSRF_ENABLED = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    ML_MODEL_PATH = os.path.join(BASE_DIR, "ml", "crop_model.pkl")
    ML_SCALER_PATH = os.path.join(BASE_DIR, "ml", "scaler.pkl")
    ML_ENCODER_PATH = os.path.join(BASE_DIR, "ml", "label_encoder.pkl")


class DevConfig(Config):
    DEBUG = True


class ProdConfig(Config):
    DEBUG = False