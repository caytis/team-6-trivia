import json

from django.contrib.auth import authenticate, get_user, login, logout
from django.db import IntegrityError
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from . import accounts
from .models import User
from .profile_stats import profile_statistics

MAX_BODY = 8192


def _json_body(request):
    if len(request.body) > MAX_BODY:
        return None
    try:
        data = json.loads(request.body or b"{}")
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _bad_request():
    return JsonResponse({"detail": "Send a JSON object."}, status=400)


def current_profile(request):
    """The trivia.User for the signed-in, active request user, else None."""
    user = request.user
    if not user.is_authenticated or not user.is_active:
        return None
    profile = getattr(user, "trivia_profile", None)
    return profile if profile is not None and profile.is_active else None


def session_profile(request):
    """Like current_profile, but safe inside DRF views that disable authentication.

    DRF replaces request.user with AnonymousUser when a view has no authenticators, so read the
    signed-in user straight from the session instead.
    """
    django_request = getattr(request, "_request", request)
    user = get_user(django_request)
    if not user.is_authenticated or not user.is_active:
        return None
    profile = getattr(user, "trivia_profile", None)
    return profile if profile is not None and profile.is_active else None


@require_GET
@ensure_csrf_cookie
def csrf(request):
    return JsonResponse({"csrfToken": get_token(request)})


@require_GET
def me(request):
    profile = current_profile(request)
    if profile is None:
        return JsonResponse({"authenticated": False})
    return JsonResponse({"authenticated": True, "user": accounts.serialize_account(profile)})


@require_POST
@csrf_protect
def register(request):
    data = _json_body(request)
    if data is None:
        return _bad_request()
    cleaned, errors = accounts.validate_registration(data)
    if not errors:
        try:
            profile = accounts.register_user(**cleaned)
        except IntegrityError:
            # A retry or double-click lost the race: report it like any duplicate.
            _, errors = accounts.validate_registration(data)
            errors = errors or {"username": ["That username is already taken."]}
    if errors:
        return JsonResponse({"errors": errors}, status=400)
    login(request, profile.auth_user)
    return JsonResponse({"authenticated": True, "user": accounts.serialize_account(profile)}, status=201)


@require_POST
@csrf_protect
def login_view(request):
    data = _json_body(request)
    if data is None:
        return _bad_request()
    identifier, password = data.get("username"), data.get("password")
    user = None
    if isinstance(identifier, str) and isinstance(password, str) and len(password) <= accounts.PASSWORD_MAX:
        profile = accounts.find_profile(identifier)
        if profile is not None and profile.auth_user_id and profile.is_active:
            # authenticate() refuses inactive auth users.
            user = authenticate(request, username=profile.auth_user.get_username(), password=password)
        else:
            # Keep timing similar for unknown accounts.
            from django.contrib.auth.hashers import make_password
            make_password(password if isinstance(password, str) else "")
    if user is None:
        return JsonResponse({"detail": accounts.GENERIC_LOGIN_ERROR}, status=400)
    login(request, user)
    return JsonResponse({"authenticated": True, "user": accounts.serialize_account(user.trivia_profile)})


@require_POST
@csrf_protect
def logout_view(request):
    logout(request)  # flushes the session server-side
    return JsonResponse({"authenticated": False})


@require_http_methods(["GET", "PATCH"])
@csrf_protect
def profile_view(request):
    """The signed-in user's own profile. Identifiers are never taken from the request."""
    profile = current_profile(request)
    if profile is None:
        return JsonResponse({"detail": "Sign in to view your profile."}, status=401)
    if request.method == "PATCH":
        data = _json_body(request)
        if data is None:
            return _bad_request()
        name, errors = accounts.validate_display_name(data.get("display_name"))
        if errors:
            return JsonResponse({"errors": errors}, status=400)
        if profile.display_name != name:  # retrying the same save changes nothing
            profile.display_name = name
            profile.save(update_fields=["display_name"])
    data = {"user": accounts.serialize_account(profile)}
    if request.method == "GET":
        data["statistics"] = profile_statistics(profile)
    response = JsonResponse(data)
    response["Cache-Control"] = "private, no-store"
    return response
