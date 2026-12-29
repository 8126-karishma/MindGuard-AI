"""
Configuration settings for Student Mental Health AI / MindGuard
"""

import os
import secrets
from datetime import timedelta

from dotenv import load_dotenv


# ------------------------------------------------------------------
# Load Environment Variables
# ------------------------------------------------------------------

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

load_dotenv(os.path.join(BASE_DIR, ".env"))


# ------------------------------------------------------------------
# Main Configuration
# ------------------------------------------------------------------

class Config:

    # ------------------------------------------------------------------
    # Flask Security
    # ------------------------------------------------------------------

    # Database Configuration
    DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    DB_PORT = int(os.getenv("DB_PORT", 3306))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv(
        "DB_NAME",
        "student_mental_health_ai"
    )

    SECRET_KEY = (
        os.environ.get("SECRET_KEY")
        or secrets.token_hex(32)
    )

    DEBUG = False
    TESTING = False


    

    # ------------------------------------------------------------------
    # Flask Session
    # ------------------------------------------------------------------

    SESSION_TYPE = "filesystem"
    SESSION_PERMANENT = True

    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)

    SESSION_FILE_DIR = os.path.join(
        BASE_DIR,
        "flask_session"
    )

    # ------------------------------------------------------------------
    # File Uploads
    # ------------------------------------------------------------------

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

    MAX_CONTENT_LENGTH = 16 * 1024 * 1024

    ALLOWED_AUDIO_EXTENSIONS = {
        "wav",
        "mp3",
        "ogg",
        "flac",
        "m4a"
    }

    # ------------------------------------------------------------------
    # Reports
    # ------------------------------------------------------------------

    REPORTS_FOLDER = os.path.join(
        BASE_DIR,
        "static",
        "reports"
    )

    # ------------------------------------------------------------------
    # Pagination
    # ------------------------------------------------------------------

    STUDENTS_PER_PAGE = 10

    # ------------------------------------------------------------------
    # OTP Settings
    # ------------------------------------------------------------------

    OTP_EXPIRY_MINUTES = int(
        os.environ.get("OTP_EXPIRY_MINUTES", 5)
    )

    OTP_MAX_ATTEMPTS = int(
        os.environ.get("OTP_MAX_ATTEMPTS", 5)
    )

    OTP_RESEND_SECONDS = int(
        os.environ.get("OTP_RESEND_SECONDS", 60)
    )

    # ------------------------------------------------------------------
    # Gmail SMTP Email OTP
    # ------------------------------------------------------------------

    MAIL_SERVER = os.environ.get(
        "MAIL_SERVER",
        "smtp.gmail.com"
    )

    MAIL_PORT = int(
        os.environ.get("MAIL_PORT", 587)
    )

    MAIL_USE_TLS = (
        os.environ.get("MAIL_USE_TLS", "True").lower() == "true"
    )

    MAIL_USERNAME = os.environ.get(
        "MAIL_USERNAME",
        ""
    )

    MAIL_PASSWORD = os.environ.get(
        "MAIL_PASSWORD",
        ""
    )

    MAIL_FROM = os.environ.get(
        "MAIL_FROM",
        MAIL_USERNAME
    )

    # ------------------------------------------------------------------
    # Firebase Email Authentication
    # Retained for compatibility with existing project features
    # ------------------------------------------------------------------

    FIREBASE_API_KEY = os.environ.get(
        "FIREBASE_API_KEY",
        ""
    )

    FIREBASE_AUTH_DOMAIN = os.environ.get(
        "FIREBASE_AUTH_DOMAIN",
        ""
    )

    FIREBASE_PROJECT_ID = os.environ.get(
        "FIREBASE_PROJECT_ID",
        ""
    )

    FIREBASE_STORAGE_BUCKET = os.environ.get(
        "FIREBASE_STORAGE_BUCKET",
        ""
    )

    FIREBASE_MESSAGING_SENDER_ID = os.environ.get(
        "FIREBASE_MESSAGING_SENDER_ID",
        ""
    )

    FIREBASE_APP_ID = os.environ.get(
        "FIREBASE_APP_ID",
        ""
    )

    FIREBASE_EMAIL_LINK_URL = os.environ.get(
        "FIREBASE_EMAIL_LINK_URL",
        "http://localhost:5000/finish-email-verification"
    )

    FIREBASE_SERVICE_ACCOUNT = os.environ.get(
        "FIREBASE_SERVICE_ACCOUNT",
        "firebase-service-account.json"
    )

    # ------------------------------------------------------------------
    # Twilio Verify SMS
    # ------------------------------------------------------------------

    TWILIO_ACCOUNT_SID = os.environ.get(
        "TWILIO_ACCOUNT_SID",
        ""
    )

    TWILIO_AUTH_TOKEN = os.environ.get(
        "TWILIO_AUTH_TOKEN",
        ""
    )

    TWILIO_VERIFY_SERVICE_SID = os.environ.get(
        "TWILIO_VERIFY_SERVICE_SID",
        ""
    )




# ------------------------------------------------------------------
# Development Configuration
# ------------------------------------------------------------------

class DevelopmentConfig(Config):
    DEBUG = True


# ------------------------------------------------------------------
# Production Configuration
# ------------------------------------------------------------------

class ProductionConfig(Config):
    DEBUG = False


# ------------------------------------------------------------------
# Configuration Dictionary
# ------------------------------------------------------------------

config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig
}