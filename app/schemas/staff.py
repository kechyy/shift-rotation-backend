from pydantic import BaseModel, ConfigDict


class Staff(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    is_floor_lead: bool = False
