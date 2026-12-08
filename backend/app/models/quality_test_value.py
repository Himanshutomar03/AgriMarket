from sqlalchemy import Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.models.base import Base


class QualityTestValue(Base):
    __tablename__ = "quality_test_values"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    quality_test_id: Mapped[int] = mapped_column(ForeignKey("quality_tests.id"), nullable=False)
    parameter_id: Mapped[int] = mapped_column(ForeignKey("quality_parameters.id"), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=True)
