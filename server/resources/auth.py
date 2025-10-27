# server/resources/auth.py
from datetime import datetime, timedelta, timezone
import random

from flask_smorest import Blueprint
from flask import request
from flask_jwt_extended import create_access_token
from werkzeug.exceptions import BadRequest

import phonenumbers
from extensions import db
from models.user import User

# Keep your original blueprint shape and URLs
blp = Blueprint("Auth", "auth", url_prefix="/auth")

# In-memory OTP store for development:
# key   = E.164 phone string (e.g. +15551234567)
# value = {"code": "123456", "expires_at": datetime}
_otp_store: dict[str, dict] = {}

# ---- helpers ---------------------------------------------------------------

def _now_utc() -> datetime:
    """Current time in UTC."""
    return datetime.now(timezone.utc)

def _normalize_phone(phone: str) -> str:
    """
    Convert arbitrary phone string to E.164. Raises BadRequest if invalid.
    """
    if not isinstance(phone, str):
        raise BadRequest("Invalid phone.")
    try:
        parsed = phonenumbers.parse(phone, None)
        if not phonenumbers.is_valid_number(parsed):
            raise BadRequest("Invalid phone.")
        return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except Exception:
        raise BadRequest("Invalid phone.")

# ---- endpoints -------------------------------------------------------------

@blp.post("/otp/request")
def otp_request():
    """
    Generate an OTP and store it in memory with a 5-minute TTL.
    In dev we log the code to console so you can copy it.
    Response does NOT reveal the code.
    """
    data = request.get_json(silent=True) or {}
    phone_raw = data.get("phone")
    is_for_registration = data.get("is_for_registration", False)
    if not phone_raw:
        raise BadRequest("Missing 'phone'.")

    e164 = _normalize_phone(phone_raw)

    # Check registration status based on intent
    existing_user = User.query.filter_by(phone_e164=e164).first()

    if is_for_registration:
        # For registration: check if phone is already registered
        if existing_user and existing_user.is_registered:
            raise BadRequest("This phone number is already registered. Please login instead.")
    else:
        # For login: check if user exists and is registered
        if not existing_user:
            raise BadRequest("No account found with this phone number. Please register first.")
        if not existing_user.is_registered:
            raise BadRequest("Please complete your registration first before logging in.")

    # 6-digit numeric code, zero-padded
    code = f"{random.randint(0, 999999):06d}"
    _otp_store[e164] = {
        "code": code,
        "expires_at": _now_utc() + timedelta(minutes=5),
    }

    # DEV ONLY: print OTP to server logs
    print(f"[DEV OTP] {e164} -> {code} (expires in 5 minutes)")

    return {"ok": True, "expires_in_sec": 300}, 200


@blp.post("/otp/verify")
def otp_verify():
    """
    Verify an OTP for a phone number:
    - If correct and not expired, get-or-create a user and issue a JWT.
    - One-time use: the OTP is removed after successful verification.
    Returns: { "ok": true, "token": "<JWT>", "user": { ... } }
    """
    data = request.get_json(silent=True) or {}
    phone_raw = data.get("phone")
    code = (data.get("code") or "").strip()

    if not phone_raw or not code:
        raise BadRequest("Missing 'phone' or 'code'.")

    e164 = _normalize_phone(phone_raw)

    # Lookup OTP
    rec = _otp_store.get(e164)
    if not rec:
        return {"ok": False, "error": "otp_not_requested_or_expired"}, 400

    # Expiry check
    if _now_utc() > rec["expires_at"]:
        _otp_store.pop(e164, None)
        return {"ok": False, "error": "otp_expired"}, 400

    # Code check
    if code != rec["code"]:
        return {"ok": False, "error": "invalid_code"}, 400

    # One-time use
    _otp_store.pop(e164, None)

    # Get or create user
    user = User.query.filter_by(phone_e164=e164).first()
    if not user:
        user = User(phone_e164=e164)
        db.session.add(user)
        db.session.commit()

    # Issue JWT (identity as string is a common practice)
    token = create_access_token(identity=str(user.id))

    # IMPORTANT: return field name `token` to match the frontend
    return {
        "ok": True,
        "token": token,
        "user": {"id": user.id, "phone": user.phone_e164, "is_registered": user.is_registered},
    }, 200
