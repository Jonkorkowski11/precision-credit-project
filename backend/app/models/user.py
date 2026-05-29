"""
=============================================================================
User Model — Authentication & Role Management
=============================================================================
Supports three roles: ADMIN, AGENT, CLIENT.
Passwords stored as bcrypt hashes. Never stores plaintext.
=============================================================================
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        primary_key=True,
        description="Unique user identifier",
    )
    email: str = Field(unique=True, index=True, description="Login email address")
    hashed_password: str = Field(description="bcrypt-hashed password")
    first_name: str = Field(description="User's first name")
    last_name: str = Field(description="User's last name")
    role: str = Field(default="CLIENT", description="ADMIN | AGENT | CLIENT")
    is_active: bool = Field(default=True, description="Account active status")
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Account creation timestamp",
    )
    last_login: Optional[datetime] = Field(
        default=None, description="Last successful login"
    )


# --- Pydantic Schemas (Request / Response) ---


class UserCreate(SQLModel):
    """Schema for user registration."""
    email: str
    password: str
    first_name: str
    last_name: str
    role: str = "CLIENT"


class UserLogin(SQLModel):
    """Schema for login request."""
    email: str
    password: str


class UserRead(SQLModel):
    """Schema for user response (no password)."""
    id: str
    email: str
    first_name: str
    last_name: str
    role: str
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None


class TokenResponse(SQLModel):
    """Schema for auth token response."""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserRead
