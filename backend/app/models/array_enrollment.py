"""
=============================================================================
Array Enrollment Model — Tracks client ↔ Array user mapping
=============================================================================
Stores the Array-side user ID and enrollment state for each credit repair
client, enabling us to generate tokens and pull credit data on their behalf.
=============================================================================
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class ArrayEnrollment(SQLModel, table=True):
    __tablename__ = "array_enrollments"

    id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
    )
    client_id: str = Field(foreign_key="clients.client_id", index=True, unique=True)

    # Array-side identifiers
    array_user_id: str = Field(index=True, unique=True)
    array_enrollment_id: Optional[str] = None

    # Enrollment state
    status: str = Field(
        default="CREATED",
        description="CREATED | KBA_REQUIRED | ENROLLED | SUSPENDED | FAILED",
    )
    monitoring_plan: str = Field(
        default="3B",
        description="1B (single bureau) or 3B (tri-bureau)",
    )
    identity_verified: bool = Field(default=False)
    alerts_enabled: bool = Field(default=True)

    # KBA session tracking
    kba_session_id: Optional[str] = None
    kba_attempts: int = Field(default=0)

    # Score cache (updated on each pull)
    last_score_tu: Optional[int] = None  # TransUnion
    last_score_eq: Optional[int] = None  # Equifax
    last_score_ex: Optional[int] = None  # Experian
    last_pull_date: Optional[datetime] = None
    next_refresh_date: Optional[datetime] = None

    # Error tracking
    last_error_code: Optional[str] = None
    last_error_message: Optional[str] = None

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )


# --- Pydantic Schemas ---


class ArrayEnrollmentCreate(SQLModel):
    """Request schema for initiating Array enrollment."""
    client_id: str


class ArrayEnrollmentRead(SQLModel):
    """Safe read schema — no PII exposed."""
    id: str
    client_id: str
    array_user_id: str
    status: str
    monitoring_plan: str
    identity_verified: bool
    alerts_enabled: bool
    last_score_tu: Optional[int] = None
    last_score_eq: Optional[int] = None
    last_score_ex: Optional[int] = None
    last_pull_date: Optional[datetime] = None
    next_refresh_date: Optional[datetime] = None
    last_error_code: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ArrayScoreResponse(SQLModel):
    """Credit score response schema."""
    bureau: str
    score: Optional[int] = None
    score_min: int = 300
    score_max: int = 850
    model: str = "VantageScore3"
    change: int = 0
    factors: list = []


class ArrayTokenResponse(SQLModel):
    """User token response for frontend components."""
    user_token: str
    expires_at: str
    scopes: list[str]
    app_key: str


class ArrayKBAQuestion(SQLModel):
    """KBA question for identity verification."""
    question_id: str
    question_text: str
    answers: list[dict]


class ArrayKBASubmission(SQLModel):
    """KBA answer submission."""
    session_id: str
    answers: list[dict]
