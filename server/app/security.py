"""密码散列与无状态令牌（HMAC-SHA256 签名，放在 Authorization 头里）。

作者：李其蔓 2024214355
"""
import base64
import hashlib
import hmac
import secrets
import time

PBKDF2_ROUNDS = 120_000


def hash_password(password: str, salt: str | None = None) -> str:
    salt = salt or secrets.token_hex(8)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), PBKDF2_ROUNDS)
    return f"pbkdf2${salt}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        _, salt, expected = stored.split("$", 2)
    except ValueError:
        return False
    return hmac.compare_digest(hash_password(password, salt), stored)


def _sign(payload: str, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def make_token(user_id: int, role: str, secret: str, ttl_hours: int) -> str:
    expires_at = int(time.time()) + ttl_hours * 3600
    payload = f"{user_id}:{role}:{expires_at}"
    body = base64.urlsafe_b64encode(payload.encode("utf-8")).decode("ascii").rstrip("=")
    return f"{body}.{_sign(payload, secret)}"


def read_token(token: str, secret: str) -> tuple[int, str] | None:
    """返回 (user_id, role)；签名不符或过期则返回 None。"""
    if not token or "." not in token:
        return None
    body, sig = token.rsplit(".", 1)
    padded = body + "=" * (-len(body) % 4)
    try:
        payload = base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8")
        user_id, role, expires_at = payload.split(":")
        expires_at = int(expires_at)
    except (ValueError, UnicodeDecodeError):
        return None
    if not hmac.compare_digest(sig, _sign(payload, secret)):
        return None
    if expires_at < int(time.time()):
        return None
    try:
        return int(user_id), role
    except ValueError:
        return None
