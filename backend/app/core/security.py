from datetime import datetime, timedelta

from jose import JWTError, jwt

from backend.app.core.config import settings


def create_access_token(subject: str) -> str:
    """Create a JWT token for authenticated users."""
    expires_delta = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    expire = datetime.utcnow() + expires_delta
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def verify_token(token: str) -> str:
    """Validate a JWT and return the subject."""
    try:
        payload = jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
        return payload["sub"]
    except JWTError as exc:  # pragma: no cover
        raise ValueError("Invalid token") from exc
