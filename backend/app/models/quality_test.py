from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class QualityTest(Base):
    __tablename__ = "quality_tests"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    lot_id: Mapped[int] = mapped_column(ForeignKey("lots.id"), nullable=False)
    test_type: Mapped[str] = mapped_column(String(100), nullable=False)
    inspector_name: Mapped[str] = mapped_column(String(255), nullable=True)
    test_status: Mapped[str] = mapped_column(String(50), default="pending")
