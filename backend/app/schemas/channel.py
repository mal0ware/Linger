import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

_CHANNEL_NAME_RE = re.compile(r"^[a-z0-9_-]+$")


class ChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)

    @field_validator("name")
    @classmethod
    def _normalize_and_validate(cls, v: str) -> str:
        v = v.lower()
        if not _CHANNEL_NAME_RE.match(v):
            raise ValueError(
                "name must be lowercase letters, digits, dashes, or underscores"
            )
        return v


class ChannelOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    created_by: uuid.UUID
    created_at: datetime
