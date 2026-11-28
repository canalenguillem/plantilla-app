from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class NotaIn(BaseModel):
    titulo: str = Field(min_length=1, max_length=200)
    texto: str = Field(default="", max_length=20000)


class NotaOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    texto: str
    created_at: datetime
    updated_at: datetime
