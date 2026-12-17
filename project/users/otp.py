import logging
import secrets

from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac

from .models import LoginOTP


logger = logging.getLogger("project")
User = get_user_model()

OTP_LENGTH = 6
OTP_TTL = timedelta(minutes=10)
OTP_RESEND_COOLDOWN = timedelta(seconds=60)
OTP_MAX_ATTEMPTS = 5


def _hash(otp_id_salt: str, code: str) -> str:
    return salted_hmac("login-otp", f"{otp_id_salt}:{code}", algorithm="sha256").hexdigest()


def _eligible_user(email: str):
    """Only active staff can sign in to the admin. Returns None otherwise."""
    return User.objects.filter(email__iexact=email.strip(), is_active=True, is_staff=True).first()


def request_code(email: str) -> None:
    """Email a fresh code if the address belongs to an active staff user.

    Never reveals whether the address exists: callers always give the same response.
    """
    user = _eligible_user(email)
    if user is None:
        return
    now = timezone.now()
    last = user.login_otps.first()
    if last and now - last.created_at < OTP_RESEND_COOLDOWN:
        return

    code = f"{secrets.randbelow(10**OTP_LENGTH):0{OTP_LENGTH}d}"
    with transaction.atomic():
        user.login_otps.filter(used_at__isnull=True).update(used_at=now)  # invalidate older codes
        otp = LoginOTP.objects.create(user=user, code_hash="", expires_at=now + OTP_TTL)
        otp.code_hash = _hash(str(otp.pk), code)
        otp.save(update_fields=["code_hash"])

    minutes = int(OTP_TTL.total_seconds() // 60)
    send_mail(
        subject="Your Denim Dot admin login code",
        message=f"Your login code is {code}. It expires in {minutes} minutes.\n\nIf you didn't ask for it, ignore this email.",
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", None),
        recipient_list=[user.email],
    )
    logger.info("Login code sent", extra={"user_id": user.pk})


def verify_code(email: str, code: str):
    """Return the user if the code is valid, else None. Consumes the code on success."""
    user = _eligible_user(email)
    if user is None:
        return None
    with transaction.atomic():
        otp = user.login_otps.select_for_update().filter(used_at__isnull=True).first()
        now = timezone.now()
        if otp is None or otp.expires_at <= now or otp.attempts >= OTP_MAX_ATTEMPTS:
            return None
        otp.attempts += 1
        if not constant_time_compare(otp.code_hash, _hash(str(otp.pk), code.strip())):
            otp.save(update_fields=["attempts"])
            return None
        otp.used_at = now
        otp.save(update_fields=["attempts", "used_at"])
    return user
