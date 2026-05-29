"""
=============================================================================
Dispatch Log Model — Tracks every letter sent (mail or portal)
=============================================================================
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class DispatchLog(SQLModel, table=True):
    __tablename__ = "dispatch_logs"

    log_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
    )
    task_id: str = Field(foreign_key="agent_tasks.task_id", index=True)
    channel: str = Field(description="LOB | PORTAL | EMAIL")
    tracking_number: Optional[str] = Field(
        default=None, description="USPS tracking or portal confirmation number"
    )
    lob_response_json: Optional[str] = Field(
        default=None, description="Raw JSON response from Lob.com API"
    )
    dispatched_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    delivery_status: str = Field(
        default="SENT",
        description="SENT | IN_TRANSIT | DELIVERED | RETURNED | FAILED",
    )
