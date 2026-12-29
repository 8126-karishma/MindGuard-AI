"""
OTP / Verification service for MindGuard.

Email:
    Gmail SMTP 6-digit OTP

Mobile:
    Twilio Verify SMS OTP
"""

import smtplib
import ssl
from email.message import EmailMessage

from config import Config


# ---------------------------------------------------------
# Generate secure 6-digit OTP
# ---------------------------------------------------------

def generate_otp():
    import secrets
    return f"{secrets.randbelow(1000000):06d}"


# ---------------------------------------------------------
# Send Email OTP using Gmail SMTP
# ---------------------------------------------------------

def send_email_otp(email, otp, purpose="verification"):

    if not Config.MAIL_USERNAME:
        raise RuntimeError("MAIL_USERNAME is missing in .env")

    if not Config.MAIL_PASSWORD:
        raise RuntimeError("MAIL_PASSWORD is missing in .env")

    if not Config.MAIL_FROM:
        raise RuntimeError("MAIL_FROM is missing in .env")

    if not email:
        raise RuntimeError("Email address is required.")

    if not otp:
        raise RuntimeError("OTP is required.")

    message = EmailMessage()

    message["Subject"] = "MindGuard - Email Verification OTP"
    message["From"] = Config.MAIL_FROM
    message["To"] = email

    message.set_content(
        f"""
Hello,

Your MindGuard verification OTP is:

{otp}

Purpose: {purpose}

This OTP is valid for 5 minutes.

Please do not share this OTP with anyone.

If you did not request this verification, please ignore this email.

Regards,
MindGuard Team
"""
    )

    try:
        smtp_server = Config.MAIL_SERVER
        smtp_port = int(Config.MAIL_PORT)

        # Gmail SSL connection: Port 465
        if smtp_port == 465:

            context = ssl.create_default_context()

            with smtplib.SMTP_SSL(
                smtp_server,
                smtp_port,
                context=context,
                timeout=20
            ) as server:

                server.login(
                    Config.MAIL_USERNAME,
                    Config.MAIL_PASSWORD
                )

                server.send_message(message)

        # Gmail STARTTLS connection: Port 587
        elif smtp_port == 587:

            context = ssl.create_default_context()

            with smtplib.SMTP(
                smtp_server,
                smtp_port,
                timeout=20
            ) as server:

                server.ehlo()
                server.starttls(context=context)
                server.ehlo()

                server.login(
                    Config.MAIL_USERNAME,
                    Config.MAIL_PASSWORD
                )

                server.send_message(message)

        else:
            raise RuntimeError(
                "Unsupported SMTP port. Use 465 or 587."
            )

        return True

    except Exception as e:
        raise RuntimeError(
            f"Unable to send email OTP: {e}"
        )


# ---------------------------------------------------------
# Send SMS OTP using Twilio Verify
# ---------------------------------------------------------

def send_sms_otp(phone, purpose="verification"):

    if not Config.TWILIO_ACCOUNT_SID:
        raise RuntimeError(
            "TWILIO_ACCOUNT_SID is not configured in .env"
        )

    if not Config.TWILIO_AUTH_TOKEN:
        raise RuntimeError(
            "TWILIO_AUTH_TOKEN is not configured in .env"
        )

    if not Config.TWILIO_VERIFY_SERVICE_SID:
        raise RuntimeError(
            "TWILIO_VERIFY_SERVICE_SID is not configured in .env"
        )

    if not phone:
        raise RuntimeError("Mobile number is required.")

    try:
        from twilio.rest import Client
    except ImportError:
        raise RuntimeError(
            "Twilio is not installed. Run: "
            "python -m pip install twilio"
        )

    try:
        client = Client(
            Config.TWILIO_ACCOUNT_SID,
            Config.TWILIO_AUTH_TOKEN
        )

        verification = (
            client.verify.v2
            .services(Config.TWILIO_VERIFY_SERVICE_SID)
            .verifications
            .create(
                to=phone,
                channel="sms"
            )
        )

        if verification.status != "pending":
            raise RuntimeError(
                "Twilio could not start SMS verification."
            )

        return True

    except Exception as e:
        raise RuntimeError(
            f"Unable to send SMS OTP: {e}"
        )


# ---------------------------------------------------------
# Verify SMS OTP using Twilio
# ---------------------------------------------------------

def verify_sms_otp(phone, otp):

    if not Config.TWILIO_ACCOUNT_SID:
        raise RuntimeError(
            "TWILIO_ACCOUNT_SID is not configured."
        )

    if not Config.TWILIO_AUTH_TOKEN:
        raise RuntimeError(
            "TWILIO_AUTH_TOKEN is not configured."
        )

    if not Config.TWILIO_VERIFY_SERVICE_SID:
        raise RuntimeError(
            "TWILIO_VERIFY_SERVICE_SID is not configured."
        )

    if not phone:
        raise RuntimeError("Mobile number is required.")

    if not otp:
        raise RuntimeError("OTP is required.")

    try:
        from twilio.rest import Client
    except ImportError:
        raise RuntimeError("Twilio is not installed.")

    try:
        client = Client(
            Config.TWILIO_ACCOUNT_SID,
            Config.TWILIO_AUTH_TOKEN
        )

        check = (
            client.verify.v2
            .services(Config.TWILIO_VERIFY_SERVICE_SID)
            .verification_checks
            .create(
                to=phone,
                code=otp
            )
        )

        return check.status == "approved"

    except Exception as e:
        raise RuntimeError(
            f"Unable to verify SMS OTP: {e}"
        )


# ---------------------------------------------------------
# Generic compatibility function
# ---------------------------------------------------------

def send_otp(
    destination,
    otp=None,
    method="email",
    purpose="verification"
):

    method = str(method or "email").lower()

    if method == "email":
        return send_email_otp(
            destination,
            otp,
            purpose
        )

    elif method == "sms":
        return send_sms_otp(
            destination,
            purpose
        )

    raise RuntimeError(
        "Unsupported OTP method. Use email or sms."
    )