"""
=============================================================================
Client Model — The core CRM record for credit repair clients
=============================================================================
PII fields (SSN, DOB) are stored encrypted via SecurityVault (AES-256).
=============================================================================
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class Client(SQLModel, table=True):
    __tablename__ = "clients"

    client_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
    )
    assigned_agent_id: Optional[str] = Field(
        default=None, foreign_key="users.id", index=True
    )
    first_name: str
    last_name: str
    email: Optional[str] = Field(default=None, index=True)
    phone: Optional[str] = None
    address: str
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    encrypted_ssn: str = Field(description="AES-256 encrypted SSN")
    encrypted_dob: str = Field(description="AES-256 encrypted DOB")
    status: str = Field(
        default="ONBOARDED",
        description="ONBOARDED | AUDIT_COMPLETE | IN_DISPUTE | RESOLVED | CANCELLED",
    )
    notes: Optional[str] = None
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )


# --- Pydantic Schemas ---


class ClientCreate(SQLModel):
    """Intake form submission — SSN/DOB arrive as plaintext, encrypted before storage."""
    first_name: str
    last_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: str
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    ssn: str  # Plaintext — encrypted in the endpoint
    dob: str  # Plaintext — encrypted in the endpoint
    notes: Optional[str] = None


class ClientRead(SQLModel):
    """Client response — SSN/DOB are NEVER returned."""
    client_id: str
    assigned_agent_id: Optional[str] = None
    first_name: str
    last_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    address: str
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    status: str
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ClientUpdate(SQLModel):
    """Updatable client fields (no PII changes after onboarding)."""
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    zip_code: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    assigned_agent_id: Optional[str] = None
