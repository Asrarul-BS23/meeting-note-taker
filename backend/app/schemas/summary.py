from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class SummarySchema(BaseModel):
    id: int
    instance_id: int
    content: str
    generated_by: str
    generated_at: datetime

    model_config = {"from_attributes": True}


class SummaryTriggerSchema(BaseModel):
    instance_id: int
