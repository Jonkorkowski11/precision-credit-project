"""
=============================================================================
Derogatory Item Model — Individual negative tradeline from credit report
=============================================================================
Each item represents one negative entry (collection, charge-off, etc.)
found during the credit audit, tagged by bureau.
=============================================================================
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class DerogatoryItem(SQLModel, table=True):
    __tablename__ = "derogatory_items"

    item_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
    )
    client_id: str = Field(foreign_key="clients.client_id", index=True)
    report_id: Optional[str] = Field(
        default=None, foreign_key="credit_reports.report_id"
    )
    bureau: str = Field(description="Equifax | Experian | TransUnion")
    creditor_name: str
    account_number: str = Field(description="Masked account number (XXXX-1234)")
    error_type: str = Field(
        default="Unverified reporting",
        description="Inaccurate Balance | Unverified Account | Identity Theft | etc.",
    )
    balance: Optional[float] = Field(default=None, description="Reported balance amount")
    date_opened: Optional[str] = None
    status: str = Field(
        default="AWAITING_FORMULA",
        description="AWAITING_FORMULA | QUEUED_FOR_AGENT | DISPATCHED | DELETED | STUBBORN | ESCALATED",
    )
    dispute_round: int = Field(default=1)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )


class DerogatoryItemRead(SQLModel):
    """Response schema for derogatory items."""
    item_id: str
    client_id: str
    bureau: str
    creditor_name: str
    account_number: str
    error_type: str
    balance: Optional[float] = None
    status: str
    dispute_round: int
    created_at: datetime
