"""Account rules: normalization, validation, registration and credential lookup.

Policy (documented in docs/accounts.md):
* username: NFKC-normalized, trimmed, 3-30 chars of letters, digits and @ . + - _ ;
  unique ignoring case. The casing the user typed is kept for display.
* email: trimmed and lowercased, must be a valid address, unique.
* display name (profile, optional): NFKC-normalized, trimmed, inner whitespace collapsed to single
  spaces, 2-40 characters, no control characters. Blank on an account means the username is shown.
* password: Django AUTH_PASSWORD_VALIDATORS (similarity, min length 8, common, numeric)
  plus a 128 character maximum. Passwords are never trimmed or altered.
"""
import re
import unicodedata

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction

from .models import User

USERNAME_RE = re.compile(r"^[\w.@+-]+$", re.ASCII)
USERNAME_MIN, USERNAME_MAX, PASSWORD_MAX = 3, 30, 128
DISPLAY_NAME_MIN, DISPLAY_NAME_MAX = 2, 40
GENERIC_LOGIN_ERROR = "Incorrect username or password."


def normalize_username(value):
    return unicodedata.normalize("NFKC", (value or "")).strip()


def normalize_email(value):
    return unicodedata.normalize("NFKC", (value or "")).strip().lower()


def normalize_display_name(value):
    return " ".join(unicodedata.normalize("NFKC", (value or "")).split())


def validate_display_name(value):
    """Return (cleaned, errors) for a profile display name."""
    if not isinstance(value, str):
        return "", {"display_name": ["Display name must be text."]}
    name = normalize_display_name(value)
    if not name:
        return name, {"display_name": ["Enter a display name."]}
    if not (DISPLAY_NAME_MIN <= len(name) <= DISPLAY_NAME_MAX):
        return name, {"display_name": [f"Display name must be {DISPLAY_NAME_MIN}-{DISPLAY_NAME_MAX} characters."]}
    if any(unicodedata.category(ch).startswith("C") for ch in name):
        return name, {"display_name": ["Display name cannot contain control characters."]}
    return name, {}


def validate_registration(data):
    """Return (cleaned, errors). errors maps field -> list of readable messages."""
    errors = {}
    username = normalize_username(data.get("username"))
    email = normalize_email(data.get("email"))
    password = data.get("password") or ""
    confirm = data.get("password_confirm") or ""
    if not isinstance(data.get("password", ""), str) or not isinstance(data.get("password_confirm", ""), str):
        errors["password"] = ["Password must be text."]
        return {}, errors

    if not username:
        errors["username"] = ["Enter a username."]
    elif not (USERNAME_MIN <= len(username) <= USERNAME_MAX):
        errors["username"] = [f"Username must be {USERNAME_MIN}-{USERNAME_MAX} characters."]
    elif not USERNAME_RE.match(username):
        errors["username"] = ["Use only letters, numbers and @ . + - _ in your username."]
    elif User.objects.filter(username__iexact=username).exists() or get_user_model().objects.filter(
        username__iexact=username
    ).exists():
        errors["username"] = ["That username is already taken."]

    if not email:
        errors["email"] = ["Enter an email address."]
    else:
        try:
            validate_email(email)
        except DjangoValidationError:
            errors["email"] = ["Enter a valid email address."]
        else:
            if User.objects.filter(email__iexact=email).exists():
                errors["email"] = ["An account with that email already exists."]

    probe = get_user_model()(username=username, email=email)
    errors.update(validate_new_password(password, confirm, probe))

    return {"username": username, "email": email, "password": password}, errors


def validate_new_password(password, confirm, user):
    errors = {}
    if not isinstance(password, str) or not password:
        errors["password"] = ["Enter a password."]
    elif len(password) > PASSWORD_MAX:
        errors["password"] = [f"Password must be at most {PASSWORD_MAX} characters."]
    else:
        try:
            validate_password(password, user)
        except DjangoValidationError as exc:
            errors["password"] = list(exc.messages)
    if not isinstance(confirm, str) or not confirm:
        errors["password_confirm"] = ["Confirm your password."]
    elif password and confirm != password:
        errors["password_confirm"] = ["The two passwords do not match."]
    return errors


def register_user(username, email, password):
    """Create the auth user and trivia profile atomically. Raises IntegrityError on a race."""
    with transaction.atomic():
        auth_user = get_user_model().objects.create_user(username=username, email=email, password=password)
        return User.objects.create(username=username, email=email, auth_user=auth_user)


def find_profile(identifier):
    """Look up by username or email, case-insensitively. Returns a trivia.User or None."""
    ident = normalize_username(identifier)
    if not ident:
        return None
    profile = User.objects.select_related("auth_user").filter(username__iexact=ident).first()
    if profile is None and "@" in ident:
        profile = User.objects.select_related("auth_user").filter(email__iexact=normalize_email(ident)).first()
    return profile


def serialize_account(profile):
    return {
        "id": profile.id,
        "username": profile.username,
        "email": profile.email,
        "display_name": profile.shown_name,  # the stored display name, else the username
    }
