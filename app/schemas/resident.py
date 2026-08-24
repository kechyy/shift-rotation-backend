from pydantic import BaseModel, ConfigDict

from app.enums import RiskTier


class Resident(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    requires_one_to_one: bool = False
    risk_tier: RiskTier = RiskTier.HIGH


class ResidentUpdate(BaseModel):
    """Update a resident's care needs or risk tier."""

    requires_one_to_one: bool | None = None
    risk_tier: RiskTier | None = None
