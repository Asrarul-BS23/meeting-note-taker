from __future__ import annotations

from pydantic import BaseModel


class MicMuteUpdateSchema(BaseModel):
    muted: bool
