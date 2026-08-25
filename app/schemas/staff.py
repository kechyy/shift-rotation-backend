from pydantic import BaseModel, ConfigDict, Field


class Staff(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    is_floor_lead: bool = False


class StaffCreate(BaseModel):
    id: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=128)
    is_floor_lead: bool = False
    pin: str = Field(min_length=4, max_length=6)
