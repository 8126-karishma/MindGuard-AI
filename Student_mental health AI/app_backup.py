"""
AI Powered Student Mental Health Monitoring System
Main Flask Application
"""

import os
import sys
import io
import json
import base64

import firebase_admin
from firebase_admin import credentials
from firebase_admin import auth

from utils.db_manager import DBManager
from config import Config

from utils.wellness_score import WellnessScore
from utils.ai_explainer import AIExplainer
from utils.recommendation_engine import RecommendationEngine
from utils.ai_counselor import AICounselor
from utils.otp_service import (
    generate_otp,
    send_otp,
    send_sms_otp,
    verify_sms_otp
)


from flask_login import current_user, login_required
from datetime import datetime, timedelta
from functools import wraps


from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
    send_file
)

from werkzeug.security import check_password_hash

# -----------------------------------------------------------------------------
# Import Project Modules
# -----------------------------------------------------------------------------

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

from utils.prediction_engine import (
    analyze_text_emotion,
    analyze_speech_emotion,
    analyze_behavior,
    fuse_multimodal,
    get_emotion_color,
    get_risk_badge_class,
    EMOTIONS
)
from utils.report_generator import generate_student_report

# -----------------------------------------------------------------------------
# Flask App
# -----------------------------------------------------------------------------

app = Flask(__name__)

# ------------------------------------------------------------------
# Firebase Admin Initialization
# ------------------------------------------------------------------

FIREBASE_ADMIN_INITIALIZED = False


def initialize_firebase_admin():
    """
    Initialize Firebase Admin SDK once.
    """

    global FIREBASE_ADMIN_INITIALIZED

    if FIREBASE_ADMIN_INITIALIZED:
        return

    try:

        if firebase_admin._apps:
            FIREBASE_ADMIN_INITIALIZED = True
            return

        service_account_path = os.environ.get(
            "FIREBASE_SERVICE_ACCOUNT"
        )

        if not service_account_path:

            print(
                "[FIREBASE] FIREBASE_SERVICE_ACCOUNT "
                "is not configured."
            )

            return

        cred = credentials.Certificate(
            service_account_path
        )

        firebase_admin.initialize_app(
            cred
        )

        FIREBASE_ADMIN_INITIALIZED = True

        print(
            "[FIREBASE] Firebase Admin initialized."
        )

    except Exception as e:

        print(
            f"[FIREBASE] Initialization error: {e}"
        )


initialize_firebase_admin()

app.secret_key = Config.SECRET_KEY

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

db = DBManager()

# -----------------------------------------------------------------------------
# Authentication Decorators
# -----------------------------------------------------------------------------

def login_required(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            flash("Please login first.", "warning")
            return redirect(url_for("login"))

        return func(*args, **kwargs)

    return wrapper


def role_required(*roles):

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return redirect(url_for("login"))

            if session.get("role") not in roles:
                flash("Access Denied.", "danger")
                return redirect(url_for("dashboard"))

            return func(*args, **kwargs)

        return wrapper

    return decorator


# -----------------------------------------------------------------------------
# Helpers
# -----------------------------------------------------------------------------

def get_current_user():

    if "user_id" not in session:
        return None

    return db.get_user_by_id(session["user_id"])


def unread_alert_count():

    try:
        return db.get_unread_alert_count()

    except Exception:
        return 0


@app.context_processor
def inject_globals():

    return {

        "current_user": get_current_user(),

        "unread_alerts": unread_alert_count(),

        "now": datetime.now(),

        "EMOTIONS": EMOTIONS,

        "get_emotion_color": get_emotion_color,

        "get_risk_badge_class": get_risk_badge_class

    }


# -----------------------------------------------------------------------------
# Public Pages
# -----------------------------------------------------------------------------

@app.route("/")
def index():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    return render_template("index.html")


# -----------------------------------------------------------------------------
# OTP HELPERS
# -----------------------------------------------------------------------------

def _mask_email(email):
    """Hide part of an email address for the OTP page."""

    email = str(email or "").strip()

    if "@" not in email:
        return email

    local, domain = email.split("@", 1)

    if len(local) <= 2:
        masked_local = local[0] + "*" * max(1, len(local) - 1)
    else:
        masked_local = (
            local[0]
            + "*" * max(1, len(local) - 2)
            + local[-1]
        )

    return f"{masked_local}@{domain}"


def _mask_phone(phone):
    """Hide most digits of a phone number."""

    phone = str(phone or "").strip()

    if len(phone) <= 4:
        return "*" * len(phone)

    return "*" * (len(phone) - 4) + phone[-4:]


def _otp_destination(user, method):
    """Return OTP destination based on selected method."""

    method = str(method or "email").lower()

    if method == "sms":
        phone = getattr(user, "phone", None)

        if not phone:
            return None

        return phone

    return getattr(user, "email", None)


def _masked_destination(user, method):
    """Return masked OTP destination for display."""

    method = str(method or "email").lower()

    destination = _otp_destination(
        user,
        method
    )

    if not destination:
        return ""

    if method == "sms":
        return _mask_phone(destination)

    return _mask_email(destination)

def _send_user_otp(user, method, purpose):
    """
    Send verification through the selected method.

    SMS:
        Twilio Verify.

    Email:
        Firebase Email Link is handled separately.
    """

    method = str(
        method or "email"
    ).lower()

    if method not in ("email", "sms"):
        method = "email"

    destination = _otp_destination(
        user,
        method
    )

    if not destination:

        if method == "sms":

            raise RuntimeError(
                "Mobile number is not registered "
                "for this account."
            )

        raise RuntimeError(
            "Email address is not registered "
            "for this account."
        )

    # --------------------------------------------------------------
    # EMAIL
    # --------------------------------------------------------------

    if method == "email":

        # Firebase email-link sending is handled
        # by the frontend Firebase SDK.

        return True

    # --------------------------------------------------------------
    # SMS
    # --------------------------------------------------------------

    send_sms_otp(
        destination,
        purpose
    )

    return True


def _start_otp_flow(
    user,
    method,
    purpose,
    remember=False
):
    """
    Start authentication verification flow.

    Email:
        Firebase Email Link.

    SMS:
        Twilio Verify SMS OTP.
    """

    method = str(
        method or "email"
    ).lower()

    if method not in ("email", "sms"):
        method = "email"

    destination = _otp_destination(
        user,
        method
    )

    if not destination:

        if method == "sms":

            raise RuntimeError(
                "Please add a mobile number "
                "to use Mobile OTP."
            )

        raise RuntimeError(
            "This account does not have "
            "a valid email address."
        )

    session["pending_user_id"] = user.id

    session["pending_otp_method"] = method

    session["pending_otp_purpose"] = purpose

    session["pending_remember"] = bool(
        remember
    )

    # --------------------------------------------------------------
    # SMS
    # --------------------------------------------------------------

    if method == "sms":

        send_sms_otp(
            destination,
            purpose
        )

        return True

    # --------------------------------------------------------------
    # EMAIL
    # --------------------------------------------------------------

    # Firebase Email Link will be sent
    # from the frontend.

    return True

def _start_otp_flow(user, method, purpose, remember=False):
    """
    Start an OTP verification flow.

    The real login session is NOT created until OTP succeeds.
    """

    method = str(method or "email").lower()

    if method not in ("email", "sms"):
        method = "email"

    destination = _otp_destination(
        user,
        method
    )

    if not destination:
        if method == "sms":
            raise RuntimeError(
                "Please add a mobile number to use Mobile OTP."
            )

        raise RuntimeError(
            "This account does not have a valid email address."
        )

    _send_user_otp(
        user,
        method,
        purpose
    )

    session["pending_user_id"] = user.id
    session["pending_otp_method"] = method
    session["pending_otp_purpose"] = purpose
    session["pending_remember"] = bool(remember)

    return True


# -----------------------------------------------------------------------------
# Login
# -----------------------------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        remember = request.form.get(
            "remember"
        )

        otp_method = request.form.get(
            "otp_method",
            "email"
        ).strip().lower()

        form_data = {
            "email": email,
            "remember": remember,
            "otp_method": otp_method
        }

        if otp_method not in ("email", "sms"):
            otp_method = "email"

        user = db.get_user_by_email(
            email
        )

        if user is None:

            flash(
                "Invalid Email or Password.",
                "danger"
            )

            return render_template(
                "login.html",
                form_data=form_data
            )

        if not check_password_hash(
            user.password_hash,
            password
        ):

            flash(
                "Invalid Email or Password.",
                "danger"
            )

            return render_template(
                "login.html",
                form_data=form_data
            )

        # -------------------------------------------------------------
        # SMS OTP requires a phone number.
        # -------------------------------------------------------------

        if otp_method == "sms" and not getattr(
            user,
            "phone",
            None
        ):

            flash(
                "No mobile number is registered for this account. "
                "Use Email OTP or add a mobile number.",
                "warning"
            )

            return render_template(
                "login.html",
                form_data=form_data
            )

        # -------------------------------------------------------------
        # Start OTP verification.
        # -------------------------------------------------------------

        try:

            _start_otp_flow(
                user=user,
                method=otp_method,
                purpose="login",
                remember=bool(remember)
            )

        except Exception as e:

            print(
                f"[OTP] Login OTP error: {e}"
            )

            flash(
                f"Unable to send OTP: {e}",
                "danger"
            )

            return render_template(
                "login.html",
                form_data=form_data
            )

        flash(
            "OTP sent successfully. Please verify your OTP.",
            "success"
        )

        return redirect(
            url_for("verify_otp")
        )

    return render_template(
        "login.html",
        form_data={}
    )


# -----------------------------------------------------------------------------
# Register
# -----------------------------------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    # Always allow the registration page to open.
    # This avoids redirect problems caused by an old session.

    if request.method == "GET":
        return render_template(
            "register.html",
            form_data={}
        )

    # -------------------------------------------------------------
    # POST - process registration
    # -------------------------------------------------------------

    if request.method == "POST":
        # -------------------------------------------------------------
        # Get form data
        # -------------------------------------------------------------

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        student_id = request.form.get(
            "student_id",
            ""
        ).strip()

        department = request.form.get(
            "department",
            ""
        ).strip()

        phone = request.form.get(
            "phone",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )

        otp_method = request.form.get(
            "otp_method",
            "email"
        ).strip().lower()

        if otp_method not in ("email", "sms"):
            otp_method = "email"

        year = request.form.get(
            "year",
            ""
        ).strip()

        if year:

            try:
                year = int(year)

            except ValueError:

                digits = "".join(
                    ch
                    for ch in year
                    if ch.isdigit()
                )

                year = (
                    int(digits)
                    if digits
                    else None
                )

        else:

            year = None

        form_data = {
            "name": name,
            "email": email,
            "student_id": student_id,
            "department": department,
            "year": year,
            "phone": phone,
            "otp_method": otp_method
        }

        # -------------------------------------------------------------
        # Basic validation
        # -------------------------------------------------------------

        if not name:

            flash(
                "Please enter your full name.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        if not email:

            flash(
                "Please enter your email address.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        if not student_id:

            flash(
                "Please enter your Student ID.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        if not password:

            flash(
                "Please enter a password.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        if len(password) < 6:

            flash(
                "Password must contain at least 6 characters.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        if password != confirm_password:

            flash(
                "Passwords do not match.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        if otp_method == "sms" and not phone:

            flash(
                "Mobile number is required for Mobile OTP.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        # -------------------------------------------------------------
        # Check whether email already exists.
        # -------------------------------------------------------------

        existing_user = db.get_user_by_email(
            email
        )

        if existing_user is not None:

            # ---------------------------------------------------------
            # Existing but unverified account:
            # continue its verification flow instead of creating
            # a duplicate account.
            # ---------------------------------------------------------

            if not db.is_email_verified(
                existing_user.id
            ):

                if phone:

                    db.update_user_phone(
                        existing_user.id,
                        phone
                    )

                # Refresh user after phone update.

                existing_user = db.get_user_by_id(
                    existing_user.id
                )

                if otp_method == "sms" and not getattr(
                    existing_user,
                    "phone",
                    None
                ):

                    flash(
                        "A mobile number is required for Mobile OTP.",
                        "danger"
                    )

                    return render_template(
                        "register.html",
                        form_data=form_data
                    )

                try:

                    _start_otp_flow(
                        user=existing_user,
                        method=otp_method,
                        purpose="register",
                        remember=False
                    )

                except Exception as e:

                    print(
                        f"[OTP] Re-registration OTP error: {e}"
                    )

                    flash(
                        f"Unable to send OTP: {e}",
                        "danger"
                    )

                    return render_template(
                        "register.html",
                        form_data=form_data
                    )

                flash(
                    "This account is not verified. "
                    "A new OTP has been sent.",
                    "info"
                )

                return redirect(
                    url_for("verify_otp")
                )

            # ---------------------------------------------------------
            # Existing verified account.
            # ---------------------------------------------------------

            flash(
                "Email already registered. Please login.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        # -------------------------------------------------------------
        # Check username / Student ID.
        # -------------------------------------------------------------

        existing_username = db.get_user_by_username(
            student_id
        )

        if existing_username is not None:

            flash(
                "Student ID already registered.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        # -------------------------------------------------------------
        # Check duplicate phone if SMS is selected.
        # -------------------------------------------------------------

        if phone:

            existing_phone = db.get_user_by_phone(
                phone
            )

            if existing_phone is not None:

                flash(
                    "This mobile number is already registered.",
                    "danger"
                )

                return render_template(
                    "register.html",
                    form_data=form_data
                )

        # -------------------------------------------------------------
        # Create user.
        # -------------------------------------------------------------

        uid = db.create_user(
            username=student_id,
            email=email,
            password=password,
            role="student",
            full_name=name,
            department=department,
            year=year,
            phone=phone or None,
            email_verified=False
        )

        if uid is None:

            flash(
                "Unable to create account. "
                "Email, Student ID, or mobile number "
                "may already be registered.",
                "danger"
            )

            return render_template(
                "register.html",
                form_data=form_data
            )

        user = db.get_user_by_id(
            uid
        )

        # -------------------------------------------------------------
        # Send registration OTP.
        # -------------------------------------------------------------

        try:

            _start_otp_flow(
                user=user,
                method=otp_method,
                purpose="register",
                remember=False
            )

        except Exception as e:

            print(
                f"[OTP] Registration OTP error: {e}"
            )

            flash(
                f"Account created, but OTP could not be sent: {e}",
                "danger"
            )

            return redirect(
                url_for("login")
            )

        flash(
            "Registration successful! "
            "OTP has been sent for verification.",
            "success"
        )

        return redirect(
            url_for("verify_otp")
        )


# -----------------------------------------------------------------------------
# Verify OTP
# -----------------------------------------------------------------------------

@app.route(
    "/verify-otp",
    methods=["GET", "POST"]
)
def verify_otp():

    pending_user_id = session.get(
        "pending_user_id"
    )

    if not pending_user_id:

        flash(
            "No OTP verification is pending.",
            "warning"
        )

        return redirect(
            url_for("login")
        )

    user = db.get_user_by_id(
        pending_user_id
    )

    if user is None:

        session.pop(
            "pending_user_id",
            None
        )

        session.pop(
            "pending_otp_method",
            None
        )

        session.pop(
            "pending_otp_purpose",
            None
        )

        session.pop(
            "pending_remember",
            None
        )

        flash(
            "User account not found.",
            "danger"
        )

        return redirect(
            url_for("login")
        )

    method = session.get(
        "pending_otp_method",
        "email"
    )

    purpose = session.get(
        "pending_otp_purpose",
        "login"
    )

    if request.method == "POST":

        otp = request.form.get(
            "otp",
            ""
        ).strip()

        if not otp.isdigit() or len(otp) != 6:

            flash(
                "Please enter a valid 6-digit OTP.",
                "danger"
            )

            return render_template(
                "otp_verify.html",
                masked_destination=_masked_destination(
                    user,
                    method
                ),
                expiry_minutes=Config.OTP_EXPIRY_MINUTES,
                method=method,
                purpose=purpose
            )

        success, message = db.verify_otp(
            user_id=user.id,
            otp=otp,
            max_attempts=Config.OTP_MAX_ATTEMPTS
        )

        if not success:

            flash(
                message,
                "danger"
            )

            return render_template(
                "otp_verify.html",
                masked_destination=_masked_destination(
                    user,
                    method
                ),
                expiry_minutes=Config.OTP_EXPIRY_MINUTES,
                method=method,
                purpose=purpose
            )

        # -------------------------------------------------------------
        # OTP verified successfully.
        # Now create the actual authenticated session.
        # -------------------------------------------------------------

        remember = bool(
            session.get(
                "pending_remember",
                False
            )
        )

        session.clear()

        session.permanent = remember

        session["user_id"] = user.id
        session["role"] = user.role
        session["name"] = user.full_name
        session["email"] = user.email

        if purpose == "register":

            flash(
                "Account verified successfully. "
                f"Welcome {user.full_name}!",
                "success"
            )

        else:

            flash(
                f"Welcome back {user.full_name}!",
                "success"
            )

        return redirect(
            url_for("dashboard")
        )

    return render_template(
        "otp_verify.html",
        masked_destination=_masked_destination(
            user,
            method
        ),
        expiry_minutes=Config.OTP_EXPIRY_MINUTES,
        method=method,
        purpose=purpose
    )


# -----------------------------------------------------------------------------
# Resend OTP
# -----------------------------------------------------------------------------

@app.route(
    "/resend-otp",
    methods=["POST"]
)
def resend_otp():

    pending_user_id = session.get(
        "pending_user_id"
    )

    if not pending_user_id:

        flash(
            "No OTP verification is pending.",
            "warning"
        )

        return redirect(
            url_for("login")
        )

    user = db.get_user_by_id(
        pending_user_id
    )

    if user is None:

        flash(
            "User account not found.",
            "danger"
        )

        return redirect(
            url_for("login")
        )

    method = session.get(
        "pending_otp_method",
        "email"
    )

    purpose = session.get(
        "pending_otp_purpose",
        "login"
    )

    # -------------------------------------------------------------
    # Resend cooldown.
    # -------------------------------------------------------------

    verification = db.get_user_verification(
        user.id
    )

    last_sent = (
        verification.get("otp_last_sent_at")
        if verification
        else None
    )

    if last_sent:

        elapsed = (
            datetime.now()
            - last_sent
        ).total_seconds()

        remaining = (
            Config.OTP_RESEND_SECONDS
            - int(elapsed)
        )

        if remaining > 0:

            flash(
                f"Please wait {remaining} seconds "
                "before requesting another OTP.",
                "warning"
            )

            return redirect(
                url_for("verify_otp")
            )

    try:

        _send_user_otp(
            user=user,
            method=method,
            purpose=purpose
        )

        flash(
            "A new OTP has been sent successfully.",
            "success"
        )

    except Exception as e:

        print(
            f"[OTP] Resend error: {e}"
        )

        flash(
            f"Unable to resend OTP: {e}",
            "danger"
        )

    return redirect(
        url_for("verify_otp")
    )


# -----------------------------------------------------------------------------
# Logout
# -----------------------------------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash("Logged Out Successfully", "success")

    return redirect(url_for("index"))


# -----------------------------------------------------------------------------
# Dashboard
# -----------------------------------------------------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    role = session["role"]
    user = get_current_user()

    # =========================================================================
    # ADMIN / TEACHER DASHBOARD
    # =========================================================================

    if role in ("admin", "teacher"):

        dashboard_stats = db.get_dashboard_stats()

        # Fix naming used by dashboard.html
        stats = {
            "total_students": dashboard_stats.get("total_students", 0),
            "total_sessions": dashboard_stats.get("weekly_sessions", 0),
            "high_risk_count": dashboard_stats.get("high_risk_count", 0),
            "unread_alerts": dashboard_stats.get("unread_alerts", 0),
            "emotion_distribution": dashboard_stats.get(
                "emotion_distribution", {}
            ),
            "daily_sessions": dashboard_stats.get(
                "daily_sessions", []
            )
        }

        high_risk = db.get_high_risk_students()
        alerts = db.get_all_alerts()[:5]

        return render_template(
            "dashboard.html",
            role=role,
            stats=stats,
            high_risk=high_risk,
            alerts=alerts,
            unread_alerts=stats["unread_alerts"],
            emotion_dist=stats["emotion_distribution"],
            recent_sessions=[],
            latest_behavior=None,
            wellness=None,
            explanation=None,
            recommendations=None
        )

    # =========================================================================
    # STUDENT DASHBOARD
    # =========================================================================

    student = db.get_student_by_user_id(user.id)

    recent_sessions = []
    latest_prediction = None
    emotion_dist = {}

    # Default statistics
    stats = {
        "total_sessions": 0,
        "risk_incidents": 0,
        "dominant_emotion": {
            "emotion": "No Data"
        },
        "low_risk": 0,
        "medium_risk": 0,
        "high_risk": 0
    }

    wellness = {
        "score": 0,
        "status": "No Data"
    }

    explanation = None
    recommendations = []

    # -------------------------------------------------------------------------
    # GET STUDENT DATA
    # -------------------------------------------------------------------------

    if student:

        # IMPORTANT:
        # Use all available recent predictions instead of only 10.
        # Reports page uses up to 50.
        recent_sessions = db.get_predictions_by_student(
            student.id,
            limit=50
        )

        # Emotion distribution for this student
        emotion_dist = db.get_student_emotion_distribution(
            student.id
        )

        # ---------------------------------------------------------------------
        # BASIC STATISTICS
        # ---------------------------------------------------------------------

        stats["total_sessions"] = len(recent_sessions)

        emotions = {}

        for item in recent_sessions:

            # Risk count
            risk_level = str(
                getattr(item, "risk_level", "")
            ).strip()

            if risk_level == "Low Risk":
                stats["low_risk"] += 1

            elif risk_level == "Medium Risk":
                stats["medium_risk"] += 1

            elif risk_level == "High Risk":
                stats["high_risk"] += 1

            # Emotion count
            emotion = getattr(
                item,
                "final_emotion",
                None
            )

            if emotion:
                emotion = str(emotion).strip()

                if emotion:
                    emotions[emotion] = (
                        emotions.get(emotion, 0) + 1
                    )

        # Risk incidents = Medium + High
        stats["risk_incidents"] = (
            stats["medium_risk"]
            + stats["high_risk"]
        )

        # ---------------------------------------------------------------------
        # DOMINANT EMOTION
        # ---------------------------------------------------------------------

        if emotions:

            dominant = max(
                emotions,
                key=emotions.get
            )

            stats["dominant_emotion"] = {
                "emotion": dominant
            }

        # ---------------------------------------------------------------------
        # LATEST OVERALL PREDICTION
        # ---------------------------------------------------------------------

        if recent_sessions:

            # get_predictions_by_student() returns newest first
            latest_prediction = recent_sessions[0]

        # ---------------------------------------------------------------------
        # WELLNESS SCORE
        # ---------------------------------------------------------------------

        total = stats["total_sessions"]

        if total > 0:

            weighted_risk = (
                stats["low_risk"] * 0
                + stats["medium_risk"] * 50
                + stats["high_risk"] * 100
            )

            wellness_score = round(
                100 - (weighted_risk / total)
            )

            wellness_score = max(
                0,
                min(100, wellness_score)
            )

            if wellness_score >= 70:
                wellness_status = "Good"

            elif wellness_score >= 40:
                wellness_status = "Needs Attention"

            else:
                wellness_status = "High Concern"

            wellness = {
                "score": wellness_score,
                "status": wellness_status
            }

        # ---------------------------------------------------------------------
        # AI EXPLANATION
        # ---------------------------------------------------------------------

        if latest_prediction:

            latest_emotion = getattr(
                latest_prediction,
                "final_emotion",
                "No Data"
            )

            latest_risk = getattr(
                latest_prediction,
                "risk_level",
                "No Data"
            )

            latest_confidence = getattr(
                latest_prediction,
                "confidence_score",
                0
            )

            explanation = {
                "reasoning": (
                    f"The system analyzed your recent mental health "
                    f"assessment history. The dominant detected emotion "
                    f"is {stats['dominant_emotion']['emotion']}. "
                    f"The latest analysis indicates "
                    f"{latest_emotion} with a {latest_risk} classification."
                ),
                "confidence": round(
                    float(latest_confidence),
                    1
                ),
                "feature_importance": {}
            }

        # ---------------------------------------------------------------------
        # PERSONALIZED RECOMMENDATIONS
        # ---------------------------------------------------------------------

        dominant_emotion = str(
            stats["dominant_emotion"]["emotion"]
        ).lower()

        latest_risk = str(
            getattr(
                latest_prediction,
                "risk_level",
                "Low Risk"
            )
        ).lower()

        # Risk-based recommendation
        if "high" in latest_risk:

            recommendations.append(
                "Consider speaking with a trusted person, "
                "faculty mentor, counselor, or qualified "
                "mental-health professional if difficulties persist."
            )

        elif "medium" in latest_risk:

            recommendations.append(
                "Maintain a regular study and rest routine "
                "and monitor changes in your emotional wellbeing."
            )

        else:

            recommendations.append(
                "Continue maintaining healthy study, sleep, "
                "social, and self-care habits."
            )

        # Emotion-based recommendation
        if (
            "stress" in dominant_emotion
            or "anxiety" in dominant_emotion
        ):

            recommendations.append(
                "Use short relaxation or breathing breaks "
                "during study sessions."
            )

        if "sad" in dominant_emotion:

            recommendations.append(
                "Stay connected with supportive friends, "
                "family members, or mentors."
            )

        recommendations.append(
            "Take regular breaks during long study sessions."
        )

        recommendations.append(
            "Maintain a consistent sleep schedule."
        )

        # Keep maximum 5 recommendations
        recommendations = recommendations[:5]

    # =========================================================================
    # SEND DATA TO DASHBOARD
    # =========================================================================

    return render_template(
        "dashboard.html",
        role=role,
        stats=stats,
        emotion_dist=emotion_dist,
        recent_sessions=recent_sessions,

        # IMPORTANT:
        # dashboard.html uses latest_behavior for the "Latest Risk" card.
        # We pass the latest OVERALL prediction here.
        latest_behavior=latest_prediction,

        wellness=wellness,
        explanation=explanation,
        recommendations=recommendations
    )
          


# -----------------------------------------------------------------------------
# Helper
# -----------------------------------------------------------------------------

def _get_high_risk_students():

    return db.get_high_risk_students()
# =============================================================================
# TEXT ANALYSIS
# =============================================================================

@app.route("/text-analysis", methods=["GET", "POST"])
@login_required
def text_analysis():

    result = None

    student = db.get_student_by_user_id(session["user_id"])

    history = []

    if request.method == "POST":

        text = request.form.get("text", "").strip()

        if text == "":

            flash("Please enter text.", "warning")

            return redirect(url_for("text_analysis"))

        result = analyze_text_emotion(text)

        result["text"] = text

        result["color"] = get_emotion_color(result["emotion"])

        if student:

            db.save_prediction(

                student_id=student.id,

                prediction_type="text",

                final_emotion=result["emotion"],

                text_emotion=result["emotion"],

                speech_emotion=None,

                behavior_emotion=None,

                confidence_score=result["confidence"],

                risk_level=result["risk_level"],

                input_text=text,

                recommendations=json.dumps(
                    result.get("recommendations", [])
                )

            )

    if student:

        history = [

            p

            for p in db.get_predictions_by_student(

                student.id,

                limit=20

            )

            if p.prediction_type == "text"

        ]

    return render_template(

        "text_analysis.html",

        result=result,

        history=history

    )


# =============================================================================
# API TEXT
# =============================================================================

@app.route("/api/analyze-text", methods=["POST"])
@login_required
def api_text():

    data = request.get_json(silent=True) or {}

    text = str(data.get("text", "")).strip()

    if text == "":

        return jsonify({

            "error": "Text Required"

        }), 400

    result = analyze_text_emotion(text)

    result["color"] = get_emotion_color(

        result["emotion"]

    )

    return jsonify(result)


# =============================================================================
# SPEECH ANALYSIS
# =============================================================================

@app.route("/speech-analysis", methods=["GET", "POST"])
@login_required
def speech_analysis():

    result = None

    student = db.get_student_by_user_id(

        session["user_id"]

    )

    history = []

    if request.method == "POST":

        audio = request.files.get("audio")

        audio_bytes = None

        duration = float(

            request.form.get(

                "duration",

                5.0

            )

        )

        if audio:

            audio_bytes = audio.read()

        result = analyze_speech_emotion(

            audio_bytes,

            duration

        )

        result["color"] = get_emotion_color(

            result["emotion"]

        )

        if student:

            db.save_prediction(

                student_id=student.id,

                prediction_type="speech",

                final_emotion=result["emotion"],

                speech_emotion=result["emotion"],

                text_emotion=None,

                behavior_emotion=None,

                confidence_score=result["confidence"],

                risk_level=result["risk_level"],

                recommendations=json.dumps(

                    result.get(

                        "recommendations",

                        []

                    )

                )

            )

    if student:

        history = [

            p

            for p in db.get_predictions_by_student(

                student.id,

                limit=20

            )

            if p.prediction_type == "speech"

        ]

    return render_template(

        "speech_analysis.html",

        result=result,

        history=history

    )


# =============================================================================
# API SPEECH
# =============================================================================

@app.route("/api/analyze-speech", methods=["POST"])
@login_required
def api_speech():

    audio = None

    duration = 5.0

    if "audio" in request.files:

        audio = request.files["audio"].read()

        duration = float(

            request.form.get(

                "duration",

                5.0

            )

        )

    result = analyze_speech_emotion(

        audio,

        duration

    )

    result["color"] = get_emotion_color(

        result["emotion"]

    )

    return jsonify(result)


# =============================================================================
# BEHAVIOR ANALYSIS
# =============================================================================

@app.route("/behavior-analysis", methods=["GET", "POST"])
@login_required
def behavior_analysis():

    result = None

    student = db.get_student_by_user_id(

        session["user_id"]

    )

    history = []

    if request.method == "POST":

        attendance = float(

            request.form.get(

                "attendance",

                75

            )

        )

        sleep = float(

            request.form.get(

                "sleep",

                7

            )

        )

        stress = int(

            request.form.get(

                "stress",

                5

            )

        )

        social = int(

            request.form.get(

                "social",

                5

            )

        )

        cgpa = student.cgpa if student else 7.0

        behavior_data = {
            "attendance_score": attendance,
            "assignment_score": cgpa * 10,
            "participation_score": 70,
            "sleep_hours": sleep,
            "exercise_frequency": 3,
            "social_interaction": social,
            "stress_level": stress,
            "mood_rating": 5
        }

        result = analyze_behavior(behavior_data)

        result["color"] = get_emotion_color(
            result["emotion_tendency"]
        )

        result["risk_class"] = get_risk_badge_class(
            result["risk_level"]
        )

        if student:

            db.save_prediction(
                student_id=student.id,

                prediction_type="behavior",

                final_emotion=result["emotion_tendency"],

                behavior_emotion=result["emotion_tendency"],

                confidence_score=result["confidence"],

                risk_level=result["risk_level"],

                recommendations=json.dumps(
                    result["recommendations"]
                )
            )

    if student:

        history = [

            p

            for p in db.get_predictions_by_student(

                student.id,

                limit=20

            )

            if p.prediction_type == "behavior"

        ]

    return render_template(

        "behavior_analysis.html",

        result=result,

        history=history

    )
# =============================================================================
# MULTIMODAL ANALYSIS
# =============================================================================

@app.route("/multimodal", methods=["GET", "POST"])
@login_required
def multimodal():

    result = None

    student = db.get_student_by_user_id(session["user_id"])

    history = []

    if request.method == "POST":

        text = request.form.get("text", "").strip()

        include_speech = request.form.get("include_speech")

        include_behavior = request.form.get("include_behavior")

        text_result = analyze_text_emotion(text) if text else None

        speech_result = (
            analyze_speech_emotion()
            if include_speech else None
        )

        behavior_result = None

        if include_behavior and student:

            behavior_data = {
                "attendance_score": student.attendance,
                "assignment_score": student.cgpa * 10,
                "participation_score": 70,
                "sleep_hours": student.sleep_hours,
                "exercise_frequency": 3,
                "social_interaction": student.social_activity,
                "stress_level": student.stress_level,
                "mood_rating": 5
            }

            behavior_result = analyze_behavior(behavior_data)
            print("Behavior Result:", behavior_result)

        fused = fuse_multimodal(

            text_result,

            speech_result,

            behavior_result

        )

        # ---- Fix HTML compatibility ----
        fused["confidence_score"] = fused["final_confidence"]

        result = {

            "text": text_result,

            "speech": speech_result,

            "behavior": behavior_result,

            "fused": fused,

            "color": get_emotion_color(
                fused["final_emotion"]
            ),

            "risk_class": get_risk_badge_class(
                fused["risk_level"]
            )

        }

        if student:

            db.save_prediction(

                student_id=student.id,

                prediction_type="multimodal",

                final_emotion=fused["final_emotion"],

                text_emotion=text_result["emotion"]
                if text_result else None,

                speech_emotion=speech_result["emotion"]
                if speech_result else None,

                behavior_emotion=behavior_result["emotion_tendency"]
                if behavior_result else None,

                confidence_score=fused["final_confidence"],

                risk_level=fused["risk_level"],

                input_text=text,

                recommendations=fused.get(
                    "recommendation"
                )

            )

    if student:

        history = [

            p

            for p in db.get_predictions_by_student(

                student.id,

                limit=20

            )

            if p.prediction_type == "multimodal"

        ]

    return render_template(

        "multimodal.html",

        result=result,

        history=history

    )


# =============================================================================
# REPORTS
# =============================================================================

@app.route("/reports")
@login_required
def reports():

    role = session["role"]

    if role in ("admin", "teacher"):

        predictions = db.get_all_predictions(limit=100)

        stats = {
            "total_sessions": len(predictions),
            "risk_incidents": len(
                [p for p in predictions if p.risk_level != "Low Risk"]
            ),
            "dominant_emotion": {"emotion": "No Data"}
        }

        if predictions:
            emotions = {}
            for p in predictions:
                emotions[p.final_emotion] = emotions.get(p.final_emotion, 0) + 1
            stats["dominant_emotion"]["emotion"] = max(emotions, key=emotions.get)

        return render_template(
            "reports.html",
            predictions=predictions,
            stats=stats,
            role=role,
            student=None
        )

    student = db.get_student_by_user_id(session['user_id'])

    predictions = db.get_predictions_by_student(student.id, limit=50) if student else []

    stats = {
        "total_sessions": len(predictions),
        "risk_incidents": len([p for p in predictions if p.risk_level != "Low Risk"]),
        "dominant_emotion": {"emotion": "No Data"}
    }

    if predictions:
        emotions = {}
        for p in predictions:
            emotions[p.final_emotion] = emotions.get(p.final_emotion, 0) + 1

        stats["dominant_emotion"]["emotion"] = max(emotions, key=emotions.get)

    return render_template(
        "reports.html",
        role=role,
        student=student,          # <-- THIS LINE IS REQUIRED
        predictions=predictions,
        stats=stats
    )


# =============================================================================
# DOWNLOAD REPORT
# =============================================================================

@app.route("/reports/download/<int:student_id>")
@login_required
def download_report(student_id):

    # ---------------------------------------------------------
    # 1. Get logged-in user's role
    # ---------------------------------------------------------
    role = session.get("role")

    # ---------------------------------------------------------
    # 2. If logged-in user is a student,
    #    allow access only to their own report
    # ---------------------------------------------------------
    if role == "student":

        student = db.get_student_by_user_id(
            session.get("user_id")
        )

        if not student or student.id != student_id:
            flash("Access Denied", "danger")
            return redirect(url_for("reports"))

    # ---------------------------------------------------------
    # 3. Get requested student
    # ---------------------------------------------------------
    student = db.get_student_by_id(student_id)

    if not student:
        flash("Student not found.", "danger")
        return redirect(url_for("reports"))

    # ---------------------------------------------------------
    # 4. Get student's user account
    # ---------------------------------------------------------
    user = db.get_user_by_id(student.user_id)

    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("reports"))

    # ---------------------------------------------------------
    # 5. Get prediction history
    # ---------------------------------------------------------
    predictions = db.get_predictions_by_student(
        student.id,
        limit=100
    )

    # ---------------------------------------------------------
    # 6. Calculate report statistics
    # ---------------------------------------------------------

    total_sessions = len(predictions)

    low_risk = 0
    medium_risk = 0
    high_risk = 0

    emotions = {}

    for prediction in predictions:

        # -----------------------------
        # Count risk levels
        # -----------------------------
        risk = str(
            getattr(prediction, "risk_level", "")
        ).strip()

        if risk.lower() == "low risk":
            low_risk += 1

        elif risk.lower() == "medium risk":
            medium_risk += 1

        elif risk.lower() == "high risk":
            high_risk += 1

        # -----------------------------
        # Count emotions
        # -----------------------------
        emotion = getattr(
            prediction,
            "final_emotion",
            None
        )

        if emotion:
            emotion = str(emotion).strip()

            if emotion:
                emotions[emotion] = (
                    emotions.get(emotion, 0) + 1
                )

    # ---------------------------------------------------------
    # 7. Find dominant emotion
    # ---------------------------------------------------------

    if emotions:

        dominant_emotion = max(
            emotions,
            key=emotions.get
        )

    else:

        dominant_emotion = "No Data"

    # ---------------------------------------------------------
    # 8. Calculate current/latest prediction information
    # ---------------------------------------------------------

    latest_prediction = None

    if predictions:
        latest_prediction = predictions[0]

    latest_emotion = (
        getattr(
            latest_prediction,
            "final_emotion",
            "No Data"
        )
        if latest_prediction
        else "No Data"
    )

    latest_risk = (
        getattr(
            latest_prediction,
            "risk_level",
            "No Data"
        )
        if latest_prediction
        else "No Data"
    )

    # ---------------------------------------------------------
    # 9. Build statistics dictionary
    #
    # IMPORTANT:
    # These names MUST match the keys used inside
    # generate_student_report()
    # ---------------------------------------------------------

    stats = {

        # Overview
        "total_students": 1,

        # Risk statistics
        "low_risk": low_risk,
        "medium_risk": medium_risk,
        "high_risk": high_risk,

        # Additional information
        "total_sessions": total_sessions,
        "risk_incidents": medium_risk + high_risk,
        "dominant_emotion": dominant_emotion,

        # Latest result
        "latest_emotion": latest_emotion,
        "latest_risk": latest_risk
    }

    # ---------------------------------------------------------
    # 10. Generate PDF
    # ---------------------------------------------------------

    pdf_bytes = generate_student_report(
        user,
        sessions=predictions,
        behavior=[],
        predictions=predictions,
        stats=stats
    )

    # ---------------------------------------------------------
    # 11. Create safe filename
    # ---------------------------------------------------------

    filename = (
        f"{user.full_name}_Report.pdf"
    ).replace(" ", "_")

    # ---------------------------------------------------------
    # 12. Send PDF to browser
    # ---------------------------------------------------------

    return send_file(
        io.BytesIO(pdf_bytes),
        as_attachment=True,
        mimetype="application/pdf",
        download_name=filename
    )


# =============================================================================
# PROFILE
# =============================================================================

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    user = get_current_user()

    student = db.get_student_by_user_id(

        session["user_id"]

    )

    if request.method == "POST":

        db.update_user(

            user.id,

            full_name=request.form.get("name"),

            department=request.form.get(

                "department"

            ),

            year=request.form.get("year")

        )

        flash(

            "Profile Updated",

            "success"

        )

        return redirect(

            url_for("profile")

        )

    sessions = []

    emotion_dist = {}

    stats = {

        "total_sessions": 0,

        "risk_incidents": 0,

        "dominant_emotion": {

            "emotion": "No Data"

        }

    }

    if student:

        sessions = db.get_predictions_by_student(

            student.id,

            limit=20

        )

        emotion_dist = db.get_student_emotion_distribution(

            student.id

        )

        stats["total_sessions"] = len(

            sessions

        )

        emotions = {}

        risk = 0

        for s in sessions:

            emotions[s.final_emotion] = emotions.get(

                s.final_emotion,

                0

            ) + 1

            if s.risk_level != "Low Risk":

                risk += 1

        stats["risk_incidents"] = risk

        if emotions:

            stats["dominant_emotion"] = {

                "emotion": max(

                    emotions,

                    key=emotions.get

                )

            }

    return render_template(

        "profile.html",

        user=user,

        recent_sessions=sessions,

        emotion_dist=emotion_dist,

        stats=stats

    )
# =============================================================================
# STUDENTS
# =============================================================================

@app.route("/students")
@role_required("admin", "teacher")
def student_list():

    students = db.get_all_students()

    high_risk = db.get_high_risk_students()

    high_risk_ids = {

        s.id

        for s in high_risk

    }

    return render_template(

        "students.html",

        students=students,

        high_risk_ids=high_risk_ids

    )


# =============================================================================
# STUDENT DETAIL
# =============================================================================

@app.route("/students/<int:student_id>")
@role_required("admin", "teacher")
def student_detail(student_id):

    student = db.get_student_by_id(student_id)

    if student is None:

        flash("Student not found.", "danger")

        return redirect(url_for("student_list"))

    user = db.get_user_by_id(student.user_id)

    sessions = db.get_predictions_by_student(

        student.id,

        limit=100

    )

    behavior = [

        s

        for s in sessions

        if s.prediction_type == "behavior"

    ]

    predictions = [

        s

        for s in sessions

        if s.prediction_type == "multimodal"

    ]

    emotion_dist = db.get_student_emotion_distribution(

        student.id

    )

    stats = {

        "total_sessions": len(sessions),

        "risk_incidents": len(

            [

                s

                for s in sessions

                if s.risk_level != "Low Risk"

            ]

        ),

        "dominant_emotion": {

            "emotion": "No Data"

        }

    }

    if emotion_dist:

        stats["dominant_emotion"] = {

            "emotion": max(

                emotion_dist,

                key=emotion_dist.get

            )

        }

    return render_template(

        "student_detail.html",

        student=user,

        sessions=sessions,

        behavior=behavior,

        predictions=predictions,

        emotion_dist=json.dumps(emotion_dist),

        stats=stats

    )

# =============================================================================
# AI CHAT COUNSELOR
# =============================================================================

@app.route("/counselor")
@login_required
def counselor():
    """
    AI Chat Counselor page.

    Students can view their previous conversations
    and receive personalized supportive responses.
    """

    role = session.get("role")

    if role != "student":
        flash(
            "AI Counselor is available for student accounts.",
            "warning"
        )
        return redirect(url_for("dashboard"))

    student = db.get_student_by_user_id(
        session["user_id"]
    )

    if not student:
        flash(
            "Student profile not found.",
            "danger"
        )
        return redirect(url_for("dashboard"))

    # ---------------------------------------------------------
    # CHAT HISTORY
    # ---------------------------------------------------------

    chat_history = db.get_chat_history(
        student.id,
        limit=50
    )

    # ---------------------------------------------------------
    # LATEST PREDICTION
    # ---------------------------------------------------------

    predictions = db.get_predictions_by_student(
        student.id,
        limit=1
    )

    latest_prediction = (
        predictions[0]
        if predictions
        else None
    )

    emotion = "Neutral"
    risk_level = "low"

    if latest_prediction:

        emotion = getattr(
            latest_prediction,
            "final_emotion",
            "Neutral"
        )

        prediction_risk = getattr(
            latest_prediction,
            "risk_level",
            "Low Risk"
        )

        prediction_risk = str(
            prediction_risk
        ).lower()

        if "high" in prediction_risk:
            risk_level = "high"

        elif "medium" in prediction_risk:
            risk_level = "medium"

        else:
            risk_level = "low"

    # ---------------------------------------------------------
    # WELLNESS SCORE
    # ---------------------------------------------------------

    wellness_score = 0

    try:

        recent_predictions = db.get_predictions_by_student(
            student.id,
            limit=50
        )

        if recent_predictions:

            low = 0
            medium = 0
            high = 0

            for prediction in recent_predictions:

                risk = str(
                    getattr(
                        prediction,
                        "risk_level",
                        ""
                    )
                ).lower()

                if "high" in risk:
                    high += 1

                elif "medium" in risk:
                    medium += 1

                else:
                    low += 1

            total = len(
                recent_predictions
            )

            weighted_risk = (
                low * 0
                + medium * 50
                + high * 100
            )

            wellness_score = round(
                100 - (
                    weighted_risk / total
                )
            )

            wellness_score = max(
                0,
                min(
                    100,
                    wellness_score
                )
            )

    except Exception as e:

        print(
            f"Counselor wellness error: {e}"
        )

        wellness_score = 0

    return render_template(
        "ai_counselor.html",
        chat_history=chat_history,
        emotion=emotion,
        risk_level=risk_level,
        wellness_score=wellness_score,
        student=student
    )


# =============================================================================
# AI COUNSELOR CHAT API
# =============================================================================

@app.route(
    "/counselor/chat",
    methods=["POST"]
)
@login_required
def counselor_chat():
    """
    Process one AI Counselor message.
    """

    role = session.get("role")

    if role != "student":
        return jsonify({
            "success": False,
            "error": "AI Counselor is available for students only."
        }), 403

    student = db.get_student_by_user_id(
        session["user_id"]
    )

    if not student:
        return jsonify({
            "success": False,
            "error": "Student profile not found."
        }), 404

    # ---------------------------------------------------------
    # GET MESSAGE
    # ---------------------------------------------------------

    data = request.get_json(
        silent=True
    ) or {}

    message = str(
        data.get("message", "")
    ).strip()

    if not message:

        message = request.form.get(
            "message",
            ""
        ).strip()

    if not message:

        return jsonify({
            "success": False,
            "error": "Please enter a message."
        }), 400

    # ---------------------------------------------------------
    # GET LATEST PREDICTION
    # ---------------------------------------------------------

    predictions = db.get_predictions_by_student(
        student.id,
        limit=1
    )

    latest_prediction = (
        predictions[0]
        if predictions
        else None
    )

    emotion = "Neutral"
    risk_level = "low"
    confidence = 1.0

    if latest_prediction:

        emotion = getattr(
            latest_prediction,
            "final_emotion",
            "Neutral"
        )

        prediction_risk = getattr(
            latest_prediction,
            "risk_level",
            "Low Risk"
        )

        confidence = getattr(
            latest_prediction,
            "confidence_score",
            1.0
        )

        prediction_risk = str(
            prediction_risk
        ).lower()

        if "high" in prediction_risk:
            risk_level = "high"

        elif "medium" in prediction_risk:
            risk_level = "medium"

        else:
            risk_level = "low"

    # ---------------------------------------------------------
    # STUDENT LIFESTYLE INFORMATION
    # ---------------------------------------------------------

    attendance = getattr(
        student,
        "attendance",
        100
    )

    sleep_hours = getattr(
        student,
        "sleep_hours",
        8
    )

    stress_level = getattr(
        student,
        "stress_level",
        1
    )

    social_activity = getattr(
        student,
        "social_activity",
        8
    )

    # ---------------------------------------------------------
    # WELLNESS SCORE
    # ---------------------------------------------------------

    wellness_score = 0

    try:

        recent_predictions = db.get_predictions_by_student(
            student.id,
            limit=50
        )

        if recent_predictions:

            low = 0
            medium = 0
            high = 0

            for prediction in recent_predictions:

                risk = str(
                    getattr(
                        prediction,
                        "risk_level",
                        ""
                    )
                ).lower()

                if "high" in risk:
                    high += 1

                elif "medium" in risk:
                    medium += 1

                else:
                    low += 1

            total = len(
                recent_predictions
            )

            weighted_risk = (
                low * 0
                + medium * 50
                + high * 100
            )

            wellness_score = round(
                100 - (
                    weighted_risk / total
                )
            )

            wellness_score = max(
                0,
                min(
                    100,
                    wellness_score
                )
            )

    except Exception as e:

        print(
            f"Counselor score error: {e}"
        )

    # ---------------------------------------------------------
    # GENERATE AI RESPONSE
    # ---------------------------------------------------------

    try:

        response = AICounselor.generate_response(
            message=message,
            emotion=emotion,
            risk_level=risk_level,
            wellness_score=wellness_score,
            attendance=attendance,
            sleep_hours=sleep_hours,
            stress_level=stress_level,
            social_activity=social_activity
        )

    except Exception as e:

        print(
            f"[AI COUNSELOR] Response generation error: {e}"
        )

        return jsonify({
            "success": False,
            "error": "Unable to generate counselor response."
        }), 500

    # ---------------------------------------------------------
    # SAVE CONVERSATION
    # ---------------------------------------------------------

    try:

        saved = db.save_chat_message(
            student_id=student.id,
            user_message=message,
            ai_response=response
        )

    except Exception as e:

        print(
            f"[AI COUNSELOR] Save chat error: {e}"
        )

        saved = False

    return jsonify({
        "success": True,
        "response": response,
        "emotion": emotion,
        "risk_level": risk_level,
        "wellness_score": wellness_score,
        "saved": saved
    })


# =============================================================================
# CLEAR AI COUNSELOR CHAT
# =============================================================================

@app.route(
    "/counselor/clear",
    methods=["POST"]
)
@login_required
def clear_counselor_chat():
    """
    Clear the logged-in student's counselor chat history.
    """

    if session.get("role") != "student":

        return jsonify({
            "success": False,
            "error": "Students only."
        }), 403

    student = db.get_student_by_user_id(
        session["user_id"]
    )

    if not student:

        return jsonify({
            "success": False,
            "error": "Student profile not found."
        }), 404

    try:

        cleared = db.clear_chat_history(
            student.id
        )

        if cleared:

            return jsonify({
                "success": True,
                "message": "Chat history cleared successfully."
            })

        return jsonify({
            "success": False,
            "error": "Unable to clear chat history."
        }), 500

    except Exception as e:

        print(
            f"[AI COUNSELOR] Clear route error: {e}"
        )

        return jsonify({
            "success": False,
            "error": "Unable to clear chat history."
        }), 500

# =============================================================================
# ALERTS
# =============================================================================

@app.route("/alerts")
@role_required("admin", "teacher")
def alerts_page():

    alerts = db.get_all_alerts()

    return render_template(

        "alerts.html",

        alerts=alerts,

        role=session["role"]

    )


@app.route("/alerts/mark-read/<int:alert_id>", methods=["POST"])
@role_required("admin", "teacher")
def mark_read(alert_id):

    db.mark_alert_read(alert_id)

    return jsonify({

        "success": True

    })


# =============================================================================
# APIs
# =============================================================================

@app.route("/api/dashboard-stats")
@role_required("admin", "teacher")
def api_dashboard_stats():

    return jsonify(

        db.get_dashboard_stats()

    )


@app.route("/api/emotion-distribution")
@login_required
def api_emotion_distribution():

    student = db.get_student_by_user_id(

        session["user_id"]

    )

    if student is None:

        return jsonify({})

    return jsonify(

        db.get_student_emotion_distribution(

            student.id

        )

    )


@app.route("/api/emotion-trend")
@login_required
def api_emotion_trend():

    student = db.get_student_by_user_id(

        session["user_id"]

    )

    if student is None:

        return jsonify([])

    return jsonify(

        db.get_predictions_by_student(

            student.id,

            limit=30

        )

    )


# =============================================================================
# ERROR HANDLERS
# =============================================================================

@app.errorhandler(404)
def error404(e):

    return render_template(

        "error.html",

        code=404,

        message="Page Not Found"

    ), 404


@app.errorhandler(403)
def error403(e):

    return render_template(

        "error.html",

        code=403,

        message="Access Denied"

    ), 403


@app.errorhandler(500)
def error500(e):

    return render_template(

        "error.html",

        code=500,

        message="Internal Server Error"

    ), 500


# =============================================================================
# TEMPLATE FILTERS
# =============================================================================

@app.template_filter("datetime_fmt")
def datetime_fmt(value):

    if value is None:

        return "-"

    if isinstance(value, str):

        try:

            value = datetime.strptime(

                value[:19],

                "%Y-%m-%d %H:%M:%S"

            )

        except Exception:

            return value

    return value.strftime(

        "%d %b %Y %I:%M %p"

    )


@app.template_filter("pct")
def pct(value):

    try:

        return f"{float(value):.1f}%"

    except Exception:

        return "-"


@app.template_filter("capitalize_emotion")
def capitalize_emotion(value):

    if not value:

        return "-"

    return str(value).replace(

        "_",

        " "

    ).title()


# =============================================================================
# MAIN
# =============================================================================

if __name__ == "__main__":

    app.run(

        debug=True,

        host="0.0.0.0",

        port=5000

    )

