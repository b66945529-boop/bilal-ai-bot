from __future__ import annotations
import hashlib, hmac, os
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from ..config import settings

_serializer = URLSafeTimedSerializer(settings.session_secret, salt="bilal-admin-session")

def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 120_000).hex()
    return f"pbkdf2$120000${salt}${dk}"

def verify_password(password: str, stored: str) -> bool:
    try:
        _, iters, salt, dk = stored.split("$")
        calc = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iters)).hex()
        return hmac.compare_digest(calc, dk)
    except Exception:
        return False

def make_session(username: str) -> str:
    return _serializer.dumps({"u": username})

def read_session(token: str | None, max_age: int = 60 * 60 * 12) -> str | None:
    if not token:
        return None
    try:
        data = _serializer.loads(token, max_age=max_age)
        return data.get("u")
    except (BadSignature, SignatureExpired):
        return None
