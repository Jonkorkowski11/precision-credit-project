"""
=============================================================================
Onboard Router — Step 1: Client Intake & PII Encryption
=============================================================================
Securely ingests client information and encrypts SSN/DOB with AES-256.
=============================================================================
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlmodel import Session, select

from app.database import get_db
from app.models.client import Client, ClientCreate, ClientRead, ClientUpdate
from app.models.audit_log import AuditLog
from app.models.user import User
from app.security.auth import get_current_user
from app.security.rbac import require_agent
from app.security.vault import SecurityVault

logger = logging.getLogger("PercisionCore.Onboard")

router = APIRouter(prefix="/api", tags=["1. Client Onboarding"])


@router.post("/step-1-onboard", response_model=ClientRead, status_code=201)
async def onboard_client(
    payload: ClientCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """
    Step 1: Ingest client PII and encrypt sensitive fields.

    - SSN → AES-256 encrypted at rest
    - DOB → AES-256 encrypted at rest
    - Assigns the current agent as the client's handler
    """
    # Encrypt PII before storage
    encrypted_ssn = SecurityVault.encrypt(payload.ssn)
    encrypted_dob = SecurityVault.encrypt(payload.dob)

    client = Client(
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        email=payload.email.lower().strip() if payload.email else None,
        phone=payload.phone,
        address=payload.address.strip(),
        city=payload.city,
        state=payload.state,
        zip_code=payload.zip_code,
        encrypted_ssn=encrypted_ssn,
        encrypted_dob=encrypted_dob,
        notes=payload.notes,
        assigned_agent_id=current_user.id,
        status="ONBOARDED",
    )
    db.add(client)

    # Audit trail
    audit = AuditLog(
        user_id=current_user.id,
        action="CREATE_CLIENT",
        resource_type="CLIENT",
        resource_id=client.client_id,
        ip_address=request.client.host if request.client else None,
        result="SUCCESS",
    )
    db.add(audit)
    db.commit()
    db.refresh(client)

    logger.info(
        f"✅ Client onboarded: {client.first_name} {client.last_name} "
        f"(ID: {client.client_id}) by Agent {current_user.email}"
    )

    return ClientRead.model_validate(client)


@router.get("/clients", response_model=list[ClientRead])
async def list_clients(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """List all clients. Agents see their assigned clients; Admins see all."""
    if current_user.role == "ADMIN":
        clients = db.exec(select(Client)).all()
    else:
        clients = db.exec(
            select(Client).where(Client.assigned_agent_id == current_user.id)
        ).all()
    return [ClientRead.model_validate(c) for c in clients]


@router.get("/clients/{client_id}", response_model=ClientRead)
async def get_client(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """Get a single client by ID."""
    client = db.exec(
        select(Client).where(Client.client_id == client_id)
    ).first()

    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    # Agents can only view their own clients
    if current_user.role != "ADMIN" and client.assigned_agent_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this client.")

    return ClientRead.model_validate(client)


@router.patch("/clients/{client_id}", response_model=ClientRead)
async def update_client(
    client_id: str,
    payload: ClientUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """Update non-PII client fields (address, status, notes, etc.)."""
    client = db.exec(
        select(Client).where(Client.client_id == client_id)
    ).first()

    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(client, key, value)
    client.updated_at = datetime.now(timezone.utc)

    db.add(client)
    db.commit()
    db.refresh(client)

    return ClientRead.model_validate(client)
