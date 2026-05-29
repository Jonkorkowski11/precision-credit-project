"""
=============================================================================
Audit Log Model — Compliance trail for all PII access
=============================================================================
Every action that touches sensitive data gets logged here.
Required for SOC 2 readiness and FCRA compliance.
=============================================================================
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"

    log_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
    )
    user_id: str = Field(index=True, description="Who performed the action")
    action: str = Field(
        description="Action type: CREATE_CLIENT | VIEW_PII | DISPATCH_LETTER | LOGIN | etc."
    )
    resource_type: str = Field(
        description="What was accessed: CLIENT | TASK | REPORT | etc."
    )
    resource_id: Optional[str] = Field(
        default=None, description="ID of the resource accessed"
    )
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    details: Optional[str] = Field(
        default=None, description="Additional context (JSON string)"
    )
    result: str = Field(default="SUCCESS", description="SUCCESS | DENIED | ERROR")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
