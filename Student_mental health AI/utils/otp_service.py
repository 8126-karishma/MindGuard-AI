"""
OTP / Verification service for MindGuard.

Email:
    Firebase Email Link

Mobile:
    Twilio Verify SMS OTP
"""

from config import Config


# ------------------------------------------------------------------
# Generate OTP
# ------------------------------------------------------------------

def generate_otp():
    """
    Generate a secure 6-digit OTP.

    This is kept for compatibility with existing project code.
    SMS OTP delivery itself is handled by Twilio Verify.
    """

    import secrets

    return f"{secrets.randbelow(1000000):06d}"


# ------------------------------------------------------------------
# Send SMS OTP using Twilio Verify
# ------------------------------------------------------------------

def send_sms_otp(phone, purpose="verification"):
    """
    Send SMS verification code using Twilio Verify.
    """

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
        raise RuntimeError(
            "Mobile number is required."
        )

    try:

        from twilio.rest import Client

    except ImportError:

        raise RuntimeError(
            "Twilio is not installed. "
            "Run: python -m pip install twilio"
        )

    try:

        client = Client(
            Config.TWILIO_ACCOUNT_SID,
            Config.TWILIO_AUTH_TOKEN
        )

        verification = (
            client.verify.v2
            .services(
                Config.TWILIO_VERIFY_SERVICE_SID
            )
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


# ------------------------------------------------------------------
# Verify SMS OTP
# ------------------------------------------------------------------

def verify_sms_otp(phone, otp):
    """
    Verify SMS OTP using Twilio Verify.
    """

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
        raise RuntimeError(
            "Mobile number is required."
        )

    if not otp:
        raise RuntimeError(
            "OTP is required."
        )

    try:

        from twilio.rest import Client

    except ImportError:

        raise RuntimeError(
            "Twilio is not installed."
        )

    try:

        client = Client(
            Config.TWILIO_ACCOUNT_SID,
            Config.TWILIO_AUTH_TOKEN
        )

        check = (
            client.verify.v2
            .services(
                Config.TWILIO_VERIFY_SERVICE_SID
            )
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


# ------------------------------------------------------------------
# Generic compatibility function
# ------------------------------------------------------------------

def send_otp(
    destination,
    otp=None,
    method="email",
    purpose="verification"
):
    """
    Compatibility wrapper.

    SMS:
        Uses Twilio Verify.

    Email:
        Uses Firebase Email Link.
        Email is NOT handled by SMTP anymore.
    """

    method = str(
        method or "email"
    ).lower()

    if method == "sms":

        return send_sms_otp(
            destination,
            purpose
        )

    raise RuntimeError(
        "Email OTP is no longer sent through SMTP. "
        "Use Firebase Email Link."
    )