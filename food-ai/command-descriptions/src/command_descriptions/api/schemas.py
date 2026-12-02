from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator

class SubmitDescriptionRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True, str_strip_whitespace=True)
    client_id: int = Field(alias="clientId", gt=0)
    owner_id: int = Field(alias="ownerId", gt=0)
    description: str = Field(min_length=1, max_length=2000)

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        value = " ".join(value.split())
        if not value:
            raise ValueError("Description must not be blank.")
        return value

class CommandDescriptionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    command_id: int
    client_id: int
    owner_id: int
    description: str
    created_at: datetime
    updated_at: datetime
