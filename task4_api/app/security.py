import hashlib
import hmac

from fastapi import Header, HTTPException, status

from app import config


def require_api_key(x_api_key: str | None = Header(default=None)):
    """401 when the X-API-Key header is missing, 403 when it is wrong."""
    if x_api_key is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing X-API-Key header")
    if not hmac.compare_digest(x_api_key.encode(), config.API_KEY.encode()):  # constant-time compare
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid API key")


def sign(body: bytes, secret: str | None = None) -> str:
    key = (secret or config.WEBHOOK_SECRET).encode()
    return "sha256=" + hmac.new(key, body, hashlib.sha256).hexdigest()


def verify_signature(body: bytes, signature: str | None) -> bool:
    if not signature:
        return False
    return hmac.compare_digest(sign(body), signature)
