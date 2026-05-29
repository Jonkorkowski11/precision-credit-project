"""
=============================================================================
Auth Router — Registration, Login, Token Refresh, Current User
=============================================================================
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlmodel import Session, select

from app.database import get_db
from app.models.user import (
    User, UserCreate, UserLogin, UserRead, TokenResponse,
)
from app.models.audit_log import AuditLog
from app.security.auth import (
    hash_password,
    verify_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
)

logger = logging.getLogger("PercisionCore.Auth")

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=201)
async def register(
    payload: UserCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Register a new user account.
    Default role is CLIENT. Only ADMINs can create AGENT/ADMIN accounts
    (enforced in the admin router).
    """
    # Check for existing email
    existing = db.exec(select(User).where(User.email == payload.email)).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    # Create user
    user = User(
        email=payload.email.lower().strip(),
        hashed_password=hash_password(payload.password),
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        role=payload.role if payload.role in ("CLIENT",) else "CLIENT",
    )
    db.add(user)

    # Audit log
    audit = AuditLog(
        user_id=user.id,
        action="REGISTER",
        resource_type="USER",
        resource_id=user.id,
        ip_address=request.client.host if request.client else None,
        result="SUCCESS",
    )
    db.add(audit)
    db.commit()
    db.refresh(user)

    logger.info(f"✅ New user registered: {user.email} (role: {user.role})")

    # Issue tokens
    token_data = {"sub": user.id, "role": user.role}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
        user=UserRead.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
async def login(
    payload: UserLogin,
    request: Request,
    db: Session = Depends(get_db),
):
    """Authenticate with email + password. Returns JWT tokens."""
    user = db.exec(
        select(User).where(User.email == payload.email.lower().strip())
    ).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        # Log failed attempt
        audit = AuditLog(
            user_id=payload.email,
            action="LOGIN_FAILED",
            resource_type="USER",
            ip_address=request.client.host if request.client else None,
            result="DENIED",
        )
        db.add(audit)
        db.commit()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Contact support.",
        )

    # Update last login
    user.last_login = datetime.now(timezone.utc)
    db.add(user)

    # Audit log
    audit = AuditLog(
        user_id=user.id,
        action="LOGIN",
        resource_type="USER",
        resource_id=user.id,
        ip_address=request.client.host if request.client else None,
        result="SUCCESS",
    )
    db.add(audit)
    db.commit()

    logger.info(f"🔑 Login: {user.email}")

    token_data = {"sub": user.id, "role": user.role}
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
        user=UserRead.model_validate(user),
    )


@router.post("/refresh", response_model=dict)
async def refresh_token(refresh_token: str, db: Session = Depends(get_db)):
    """Exchange a valid refresh token for a new access token."""
    payload = decode_token(refresh_token)

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type. Provide a refresh token.",
        )

    user_id = payload.get("sub")
    user = db.exec(select(User).where(User.id == user_id)).first()
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or deactivated.",
        )

    new_access = create_access_token({"sub": user.id, "role": user.role})
    return {"access_token": new_access, "token_type": "bearer"}


@router.get("/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_user)):
    """Get the currently authenticated user's profile."""
    return UserRead.model_validate(current_user)
