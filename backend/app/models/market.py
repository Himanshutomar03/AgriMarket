from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class Market(Base):
    __tablename__ = "markets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    district: Mapped[str] = mapped_column(String(100), nullable=True)
    location_lat: Mapped[float] = mapped_column(nullable=True)
    location_lng: Mapped[float] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(default=True)
