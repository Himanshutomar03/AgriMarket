from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class BuyerDemand(Base):
    __tablename__ = "buyer_demands"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    buyer_profile_id: Mapped[int] = mapped_column(ForeignKey("buyer_profiles.id"), nullable=False)
    crop_id: Mapped[int] = mapped_column(ForeignKey("crops.id"), nullable=False)
    quality_grade: Mapped[str] = mapped_column(String(50), nullable=True)
    required_quantity: Mapped[float] = mapped_column(nullable=True)
    target_price: Mapped[float] = mapped_column(nullable=True)
    delivery_location: Mapped[str] = mapped_column(String(255), nullable=True)
