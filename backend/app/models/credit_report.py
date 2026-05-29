"""
=============================================================================
Credit Report Model — Tracks uploaded credit report files per client
=============================================================================
Each dispute round gets a new credit report upload for diff comparison.
=============================================================================
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class CreditReport(SQLModel, table=True):
    __tablename__ = "credit_reports"

    report_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
    )
    client_id: str = Field(foreign_key="clients.client_id", index=True)
    file_url: str = Field(description="S3 URL or local path to the uploaded PDF")
    file_name: str = Field(description="Original filename")
    round_number: int = Field(
        default=1, description="Dispute round (1 = initial, 2+ = follow-up)"
    )
    uploaded_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    audit_status: str = Field(
        default="PENDING",
        description="PENDING | PROCESSING | COMPLETE | FAILED",
    )
    total_negatives_found: Optional[int] = Field(
        default=None, description="Number of derogatory items found in audit"
    )


class CreditReportRead(SQLModel):
    """Response schema for credit reports."""
    report_id: str
    client_id: str
    file_name: str
    round_number: int
    uploaded_at: datetime
    audit_status: str
    total_negatives_found: Optional[int] = None
