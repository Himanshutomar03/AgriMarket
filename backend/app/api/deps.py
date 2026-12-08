from collections.abc import Generator

from sqlalchemy.orm import Session

from backend.app.core.database import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """Provide the database session used by API endpoints."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
