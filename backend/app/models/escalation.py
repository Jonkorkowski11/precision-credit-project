"""
=============================================================================
Escalation Model — CFPB / AG / FTC complaints for stubborn items
=============================================================================
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class Escalation(SQLModel, table=True):
    __tablename__ = "escalations"

    escalation_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
    )
    task_id: str = Field(foreign_key="agent_tasks.task_id", index=True)
    client_id: str = Field(foreign_key="clients.client_id", index=True)
    target: str = Field(
        default="CFPB",
        description="Escalation target: CFPB | AG | FTC",
    )
    status: str = Field(
        default="DRAFT",
        description="DRAFT | SUBMITTED | RESOLVED",
    )
    complaint_text: Optional[str] = None
    submitted_at: Optional[datetime] = None
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
