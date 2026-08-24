from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.enums import RiskTier


class Resident(Base):
    __tablename__ = "residents"

    id: Mapped[str] = mapped_column(String, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    requires_one_to_one: Mapped[bool] = mapped_column(Boolean, default=False)
    risk_tier: Mapped[str] = mapped_column(
        String(32),
        default=RiskTier.HIGH.value,
        nullable=False,
    )
