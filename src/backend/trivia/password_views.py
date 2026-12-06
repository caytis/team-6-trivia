"""Password management for active trivia accounts."""
import binascii
import logging
import re
from smtplib import SMTPException

from django.conf import settings
from django.contrib.auth import get_user_model, update_session_auth_hash
from django.contrib.auth.hashers import check_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_variables
from django.views.decorators.http import require_POST

from . import accounts
from .auth_views import _bad_request, _json_body, current_profile
from .models import PasswordRecoveryLimit, User

logger = logging.getLogger(__name__)
RECOVERY_MESSAGE = "If an active account uses that email, a password reset link will be sent."
INVALID_LINK = "This reset link is invalid or expired. Request a new link."
WINDOW_SECONDS = 3600


def errors_response(errors):
    return JsonResponse({"errors": errors}, status=400)


def invalid_link():
    return JsonResponse({"detail": INVALID_LINK}, status=400)


def recovery_allowed(scope, value, window, maximum):
    key = salted_hmac(f"trivia.recovery.{scope}", value, algorithm="sha256").hexdigest()
    bucket, _ = PasswordRecoveryLimit.objects.get_or_create(key=key, window=window)
    return bool(PasswordRecoveryLimit.objects.filter(pk=bucket.pk, count__lt=maximum).update(count=F("count") + 1))


@require_POST
@csrf_protect
@never_cache
@sensitive_variables()
def change(request):
    profile = current_profile(request)
    if profile is None:
        return JsonResponse({"detail": "Sign in to change your password."}, status=401)
    data = _json_body(request)
    if data is None:
        return _bad_request()
    current = data.get("current_password")
    with transaction.atomic():
        user = get_user_model().objects.select_for_update().get(pk=profile.auth_user_id)
        if not user.is_active:
            return JsonResponse({"detail": "Sign in to change your password."}, status=401)
        if (not isinstance(current, str) or not 0 < len(current) <= accounts.PASSWORD_MAX
                or not check_password(current, user.password)):
            return errors_response({"current_password": ["The current password is incorrect."]})
        errors = accounts.validate_new_password(data.get("password"), data.get("password_confirm"), user)
        if errors:
            return errors_response(errors)
        if check_password(data["password"], user.password):
            return errors_response({"password": ["Choose a password different from your current one."]})
        user.set_password(data["password"])
        user.save(update_fields=["password"])
    update_session_auth_hash(request, user)
    return JsonResponse({"detail": "Password changed."})


@require_POST
@csrf_protect
@never_cache
@sensitive_variables()
def request_reset(request):
    data = _json_body(request)
    if data is None:
        return _bad_request()
    raw_email = data.get("email")
    email = accounts.normalize_email(raw_email) if isinstance(raw_email, str) else ""
    try:
        validate_email(email)
    except ValidationError:
        return errors_response({"email": ["Enter a valid email address."]})
    response = JsonResponse({"detail": RECOVERY_MESSAGE})
    window = int(timezone.now().timestamp()) // WINDOW_SECONDS
    PasswordRecoveryLimit.objects.filter(window__lt=window - 1).delete()
    client_ip = request.META.get(settings.PASSWORD_RECOVERY_IP_HEADER, "unknown")
    if not recovery_allowed("ip", client_ip, window, 10):
        return response
    if not recovery_allowed("email", email, window, 3):
        return response
    profile = User.objects.select_related("auth_user").filter(
        email__iexact=email, is_active=True, auth_user__is_active=True,
    ).first()
    if profile is None or accounts.normalize_email(profile.email) != email:
        return response
    if settings.PASSWORD_RESET_ORIGIN:
        user = profile.auth_user
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        link = f"{settings.PASSWORD_RESET_ORIGIN}/reset-password.html#{uid}/{token}"
        try:
            delivered = send_mail(
                "Reset your Team 6 Trivia password",
                f"Open this link within one hour to choose a new password:\n\n{link}\n\n"
                "If you did not request this, you can ignore this message.",
                settings.DEFAULT_FROM_EMAIL,
                [profile.email],
            )
        except (OSError, SMTPException, ValueError):
            delivered = 0
        if not delivered:
            logger.warning("Password recovery email delivery failed.")
    return response


@sensitive_variables()
def reset_user(data, *, lock=False):
    uid, token = data.get("uid"), data.get("token")
    if (not isinstance(uid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,32}", uid)
            or not isinstance(token, str) or not re.fullmatch(r"[0-9a-z]{1,13}-[0-9a-f]{32}", token)):
        return None
    try:
        pk = int(urlsafe_base64_decode(uid))
    except (ValueError, binascii.Error):
        return None
    if not 0 < pk <= 2**63 - 1:
        return None
    users = get_user_model().objects.filter(pk=pk, is_active=True)
    if lock:
        users = users.select_for_update()
    user = users.first()
    if user and User.objects.filter(auth_user=user, is_active=True).exists():
        if default_token_generator.check_token(user, token):
            return user
    return None


@require_POST
@csrf_protect
@never_cache
@sensitive_variables()
def check_reset(request):
    data = _json_body(request)
    if data is None:
        return _bad_request()
    if reset_user(data) is None:
        return invalid_link()
    return JsonResponse({"valid": True})


@require_POST
@csrf_protect
@never_cache
@sensitive_variables()
def complete_reset(request):
    data = _json_body(request)
    if data is None:
        return _bad_request()
    with transaction.atomic():
        user = reset_user(data, lock=True)
        if user is None:
            return invalid_link()
        errors = accounts.validate_new_password(data.get("password"), data.get("password_confirm"), user)
        if errors:
            return errors_response(errors)
        if check_password(data["password"], user.password):
            return errors_response({"password": ["Choose a password different from your current one."]})
        user.set_password(data["password"])
        user.save(update_fields=["password"])
    if request.user.is_authenticated and request.user.pk == user.pk:
        request.session.flush()
    return JsonResponse({"detail": "Password reset. Sign in with your new password."})
