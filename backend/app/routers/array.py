"""
=============================================================================
Array Router — Credit Score, Report & Monitoring Integration
=============================================================================
Endpoints for the Array credit API integration:

  POST /api/array/enroll/{client_id}     → Create Array user + enroll
  POST /api/array/token/{client_id}      → Generate frontend user token
  GET  /api/array/scores/{client_id}     → Fetch credit scores (3 bureaus)
  GET  /api/array/report/{client_id}     → Fetch full credit report
  GET  /api/array/alerts/{client_id}     → Fetch credit alerts
  POST /api/array/refresh/{client_id}    → Trigger fresh credit pull
  GET  /api/array/kba/{client_id}        → Get KBA questions
  POST /api/array/kba/{client_id}        → Submit KBA answers
  GET  /api/array/status/{client_id}     → Check enrollment status
  POST /api/array/webhooks               → Receive Array webhooks

Security: All PII is decrypted from our vault just-in-time, sent to Array
over TLS, then immediately discarded. No PII is logged.
=============================================================================
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlmodel import Session, select

from app.database import get_db
from app.config import settings
from app.models.client import Client
from app.models.array_enrollment import (
    ArrayEnrollment,
    ArrayEnrollmentCreate,
    ArrayEnrollmentRead,
    ArrayScoreResponse,
    ArrayTokenResponse,
    ArrayKBASubmission,
)
from app.models.audit_log import AuditLog
from app.models.user import User
from app.security.auth import get_current_user
from app.security.rbac import require_agent, require_client
from app.security.vault import SecurityVault
from app.services.array_service import ArrayService, ArrayAPIError

logger = logging.getLogger("PercisionCore.Array")

router = APIRouter(prefix="/api/array", tags=["Credit Monitoring (Array)"])


# =============================================================================
# Helper: Get client + verify access
# =============================================================================


def _get_authorized_client(
    client_id: str, db: Session, current_user: User
) -> Client:
    """Fetch client and verify the current user has access."""
    client = db.exec(
        select(Client).where(Client.client_id == client_id)
    ).first()

    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    if current_user.role != "ADMIN" and client.assigned_agent_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this client.")

    return client


def _get_enrollment(client_id: str, db: Session) -> ArrayEnrollment:
    """Fetch Array enrollment record for a client, or raise 404."""
    enrollment = db.exec(
        select(ArrayEnrollment).where(ArrayEnrollment.client_id == client_id)
    ).first()

    if not enrollment:
        raise HTTPException(
            status_code=404,
            detail="Client is not enrolled in credit monitoring. Call POST /api/array/enroll/{client_id} first.",
        )

    return enrollment


def _handle_array_error(e: ArrayAPIError) -> HTTPException:
    """Map ArrayAPIError to appropriate HTTP response."""
    status_map = {
        "INVALID_SSN": 422,
        "IDENTITY_MISMATCH": 422,
        "THIN_FILE": 422,
        "KBA_REQUIRED": 428,
        "ENROLLMENT_EXISTS": 409,
        "RATE_LIMIT": 429,
        "SOFT_PULL_FAILED": 502,
        "USER_FROZEN": 403,
        "BUREAU_UNAVAILABLE": 503,
        "CONFIG_MISSING": 500,
        "TIMEOUT": 504,
        "CONNECTION_FAILED": 503,
    }

    http_status = status_map.get(e.error_code, e.status_code or 500)

    return HTTPException(
        status_code=http_status,
        detail={
            "error_code": e.error_code,
            "message": e.message,
            "details": e.details,
        },
    )


# =============================================================================
# 1. ENROLL — Create Array user + begin credit monitoring
# =============================================================================


@router.post("/enroll/{client_id}", response_model=ArrayEnrollmentRead, status_code=201)
async def enroll_client(
    client_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """
    Enroll a client in Array credit monitoring.

    Flow:
    1. Decrypt client PII from our vault
    2. Create user profile in Array
    3. If KBA required → return KBA_REQUIRED status
    4. If auto-verified → enroll in monitoring
    5. Store Array user ID + enrollment state in our DB

    PII is decrypted just-in-time and NEVER logged or stored in plaintext.
    """
    client = _get_authorized_client(client_id, db, current_user)

    # Check if already enrolled
    existing = db.exec(
        select(ArrayEnrollment).where(ArrayEnrollment.client_id == client_id)
    ).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Client already enrolled (status: {existing.status}). Use /api/array/status/{client_id} to check.",
        )

    # Decrypt PII from vault (never log these values)
    try:
        decrypted_ssn = SecurityVault.decrypt(client.encrypted_ssn)
        decrypted_dob = SecurityVault.decrypt(client.encrypted_dob)
    except Exception as e:
        logger.error(f"❌ PII decryption failed for client {client_id}")
        raise HTTPException(
            status_code=500,
            detail="Unable to decrypt client PII. Contact administrator.",
        )

    # Step 1: Create user in Array
    try:
        create_result = await ArrayService.create_user(
            first_name=client.first_name,
            last_name=client.last_name,
            address_line1=client.address,
            city=client.city or "",
            state=client.state or "",
            zip_code=client.zip_code or "",
            dob=decrypted_dob,
            ssn=decrypted_ssn,
            email=client.email,
            phone=client.phone,
        )
    except ArrayAPIError as e:
        # Store failure state
        enrollment = ArrayEnrollment(
            client_id=client_id,
            array_user_id=f"FAILED_{client_id[:8]}",
            status="FAILED",
            last_error_code=e.error_code,
            last_error_message=e.message,
        )
        db.add(enrollment)

        # Audit trail
        audit = AuditLog(
            user_id=current_user.id,
            action="ARRAY_ENROLL_FAILED",
            resource_type="ARRAY_ENROLLMENT",
            resource_id=client_id,
            ip_address=request.client.host if request.client else None,
            details=f"Array enrollment failed: {e.error_code} — {e.message}",
            result="FAILED",
        )
        db.add(audit)
        db.commit()

        raise _handle_array_error(e)

    # Create enrollment record
    enrollment = ArrayEnrollment(
        client_id=client_id,
        array_user_id=create_result["array_user_id"],
        identity_verified=create_result.get("identity_verification") == "PASSED",
    )

    # Check if KBA is required
    if create_result.get("kba_required"):
        enrollment.status = "KBA_REQUIRED"
        db.add(enrollment)

        audit = AuditLog(
            user_id=current_user.id,
            action="ARRAY_KBA_REQUIRED",
            resource_type="ARRAY_ENROLLMENT",
            resource_id=enrollment.id,
            ip_address=request.client.host if request.client else None,
            details=f"Array user created, KBA required for identity verification",
            result="PENDING",
        )
        db.add(audit)
        db.commit()
        db.refresh(enrollment)

        return ArrayEnrollmentRead.model_validate(enrollment)

    # Step 2: Auto-enroll in monitoring (identity already verified)
    try:
        enroll_result = await ArrayService.enroll_user(
            array_user_id=create_result["array_user_id"],
            monitoring_plan="3B",
            enable_alerts=True,
        )

        enrollment.status = "ENROLLED"
        enrollment.array_enrollment_id = enroll_result.get("enrollment_id")
        enrollment.identity_verified = True

        if enroll_result.get("next_refresh_date"):
            enrollment.next_refresh_date = datetime.fromisoformat(
                enroll_result["next_refresh_date"]
            )

    except ArrayAPIError as e:
        enrollment.status = "FAILED"
        enrollment.last_error_code = e.error_code
        enrollment.last_error_message = e.message

    db.add(enrollment)

    # Update client status
    if enrollment.status == "ENROLLED":
        client.status = "MONITORING_ACTIVE"
        db.add(client)

    # Audit trail
    audit = AuditLog(
        user_id=current_user.id,
        action="ARRAY_ENROLLED",
        resource_type="ARRAY_ENROLLMENT",
        resource_id=enrollment.id,
        ip_address=request.client.host if request.client else None,
        details=f"Array enrollment: {enrollment.status} (Plan: 3B)",
        result="SUCCESS" if enrollment.status == "ENROLLED" else "FAILED",
    )
    db.add(audit)
    db.commit()
    db.refresh(enrollment)

    logger.info(
        f"✅ Array enrollment complete: client={client_id}, "
        f"array_user={enrollment.array_user_id}, status={enrollment.status}"
    )

    return ArrayEnrollmentRead.model_validate(enrollment)


# =============================================================================
# 2. TOKEN — Generate frontend user token
# =============================================================================


@router.post("/token/{client_id}", response_model=ArrayTokenResponse)
async def generate_client_token(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_client),
):
    """
    Generate a scoped Array user token for frontend web components.

    The token is safe to embed in the client — it only grants read access
    to the specific user's credit data and expires after 60 minutes.
    """
    _get_authorized_client(client_id, db, current_user)
    enrollment = _get_enrollment(client_id, db)

    if enrollment.status not in ("ENROLLED", "KBA_REQUIRED"):
        raise HTTPException(
            status_code=400,
            detail=f"Cannot generate token — enrollment status is '{enrollment.status}'.",
        )

    try:
        token_result = await ArrayService.generate_user_token(
            array_user_id=enrollment.array_user_id,
            ttl_minutes=60,
        )
    except ArrayAPIError as e:
        raise _handle_array_error(e)

    return ArrayTokenResponse(
        user_token=token_result["user_token"],
        expires_at=token_result["expires_at"],
        scopes=token_result["scopes"],
        app_key=settings.ARRAY_APP_KEY,
    )


# =============================================================================
# 3. SCORES — Fetch credit scores
# =============================================================================


@router.get("/scores/{client_id}")
async def get_credit_scores(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_client),
):
    """
    Retrieve credit scores from all three bureaus.

    Returns VantageScore 3.0 scores from TransUnion, Equifax, and Experian,
    along with score factors and change indicators.
    """
    _get_authorized_client(client_id, db, current_user)
    enrollment = _get_enrollment(client_id, db)

    if enrollment.status != "ENROLLED":
        raise HTTPException(
            status_code=400,
            detail=f"Scores not available — enrollment status is '{enrollment.status}'.",
        )

    try:
        scores_result = await ArrayService.get_credit_scores(
            array_user_id=enrollment.array_user_id
        )
    except ArrayAPIError as e:
        # Update error state
        enrollment.last_error_code = e.error_code
        enrollment.last_error_message = e.message
        enrollment.updated_at = datetime.now(timezone.utc)
        db.add(enrollment)
        db.commit()
        raise _handle_array_error(e)

    # Cache scores locally
    for score in scores_result.get("scores", []):
        bureau = score.get("bureau", "").lower()
        if "transunion" in bureau:
            enrollment.last_score_tu = score.get("score")
        elif "equifax" in bureau:
            enrollment.last_score_eq = score.get("score")
        elif "experian" in bureau:
            enrollment.last_score_ex = score.get("score")

    enrollment.last_pull_date = datetime.now(timezone.utc)
    enrollment.last_error_code = None
    enrollment.last_error_message = None
    enrollment.updated_at = datetime.now(timezone.utc)
    db.add(enrollment)
    db.commit()

    return scores_result


# =============================================================================
# 4. REPORT — Fetch full credit report
# =============================================================================


@router.get("/report/{client_id}")
async def get_credit_report(
    client_id: str,
    bureau: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_client),
):
    """
    Retrieve full credit report data.

    Optional query param `bureau` to filter: TransUnion, Equifax, or Experian.
    Returns tradelines, inquiries, collections, and public records.
    """
    _get_authorized_client(client_id, db, current_user)
    enrollment = _get_enrollment(client_id, db)

    if enrollment.status != "ENROLLED":
        raise HTTPException(
            status_code=400,
            detail=f"Report not available — enrollment status is '{enrollment.status}'.",
        )

    try:
        report = await ArrayService.get_credit_report(
            array_user_id=enrollment.array_user_id,
            bureau=bureau,
        )
    except ArrayAPIError as e:
        raise _handle_array_error(e)

    return report


# =============================================================================
# 5. ALERTS — Fetch credit alerts
# =============================================================================


@router.get("/alerts/{client_id}")
async def get_credit_alerts(
    client_id: str,
    since: str = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_client),
):
    """Retrieve credit monitoring alerts for a client."""
    _get_authorized_client(client_id, db, current_user)
    enrollment = _get_enrollment(client_id, db)

    try:
        alerts = await ArrayService.get_alerts(
            array_user_id=enrollment.array_user_id,
            since=since,
            limit=limit,
        )
    except ArrayAPIError as e:
        raise _handle_array_error(e)

    return alerts


# =============================================================================
# 6. REFRESH — Trigger fresh credit data pull
# =============================================================================


@router.post("/refresh/{client_id}")
async def refresh_credit_data(
    client_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """
    Trigger a fresh credit data pull from the bureaus.

    Note: Refreshes are rate-limited (typically once per 24 hours per user).
    """
    _get_authorized_client(client_id, db, current_user)
    enrollment = _get_enrollment(client_id, db)

    try:
        result = await ArrayService.refresh_credit_data(
            array_user_id=enrollment.array_user_id
        )
    except ArrayAPIError as e:
        raise _handle_array_error(e)

    # Audit trail
    audit = AuditLog(
        user_id=current_user.id,
        action="ARRAY_REFRESH",
        resource_type="ARRAY_ENROLLMENT",
        resource_id=enrollment.id,
        ip_address=request.client.host if request.client else None,
        details=f"Credit data refresh triggered",
        result="SUCCESS",
    )
    db.add(audit)
    db.commit()

    return result


# =============================================================================
# 7. KBA — Knowledge-Based Authentication
# =============================================================================


@router.get("/kba/{client_id}")
async def get_kba_questions(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_client),
):
    """
    Retrieve KBA identity verification questions.

    Called when enrollment returns status KBA_REQUIRED.
    User must answer these questions to verify their identity.
    """
    _get_authorized_client(client_id, db, current_user)
    enrollment = _get_enrollment(client_id, db)

    if enrollment.status != "KBA_REQUIRED":
        raise HTTPException(
            status_code=400,
            detail=f"KBA not required — enrollment status is '{enrollment.status}'.",
        )

    try:
        kba_result = await ArrayService.get_kba_questions(
            array_user_id=enrollment.array_user_id
        )
    except ArrayAPIError as e:
        raise _handle_array_error(e)

    # Store KBA session
    enrollment.kba_session_id = kba_result.get("session_id")
    enrollment.updated_at = datetime.now(timezone.utc)
    db.add(enrollment)
    db.commit()

    return kba_result


@router.post("/kba/{client_id}")
async def submit_kba_answers(
    client_id: str,
    payload: ArrayKBASubmission,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_client),
):
    """
    Submit KBA answers to verify identity.

    If verification passes, the client is automatically enrolled in monitoring.
    If it fails, remaining attempts are returned.
    """
    _get_authorized_client(client_id, db, current_user)
    enrollment = _get_enrollment(client_id, db)

    if enrollment.status != "KBA_REQUIRED":
        raise HTTPException(
            status_code=400,
            detail="KBA not required or already completed.",
        )

    try:
        verify_result = await ArrayService.submit_kba_answers(
            array_user_id=enrollment.array_user_id,
            session_id=payload.session_id,
            answers=payload.answers,
        )
    except ArrayAPIError as e:
        enrollment.kba_attempts += 1
        enrollment.last_error_code = e.error_code
        enrollment.updated_at = datetime.now(timezone.utc)
        db.add(enrollment)
        db.commit()
        raise _handle_array_error(e)

    enrollment.kba_attempts += 1

    if verify_result.get("verified"):
        enrollment.identity_verified = True

        # Auto-enroll after KBA pass
        try:
            enroll_result = await ArrayService.enroll_user(
                array_user_id=enrollment.array_user_id,
                monitoring_plan=enrollment.monitoring_plan,
                enable_alerts=enrollment.alerts_enabled,
            )
            enrollment.status = "ENROLLED"
            enrollment.array_enrollment_id = enroll_result.get("enrollment_id")

            if enroll_result.get("next_refresh_date"):
                enrollment.next_refresh_date = datetime.fromisoformat(
                    enroll_result["next_refresh_date"]
                )

        except ArrayAPIError as enroll_error:
            enrollment.status = "FAILED"
            enrollment.last_error_code = enroll_error.error_code
            enrollment.last_error_message = enroll_error.message

        # Audit
        audit = AuditLog(
            user_id=current_user.id,
            action="ARRAY_KBA_VERIFIED",
            resource_type="ARRAY_ENROLLMENT",
            resource_id=enrollment.id,
            ip_address=request.client.host if request.client else None,
            details=f"KBA verified, enrollment status: {enrollment.status}",
            result="SUCCESS",
        )
        db.add(audit)

    else:
        enrollment.last_error_code = "KBA_FAILED"
        enrollment.last_error_message = verify_result.get("reason", "Incorrect answers")

    enrollment.updated_at = datetime.now(timezone.utc)
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)

    return {
        "verified": verify_result.get("verified", False),
        "reason": verify_result.get("reason"),
        "attempts_remaining": verify_result.get("attempts_remaining"),
        "enrollment_status": enrollment.status,
    }


# =============================================================================
# 8. STATUS — Check enrollment status
# =============================================================================


@router.get("/status/{client_id}", response_model=ArrayEnrollmentRead)
async def get_enrollment_status(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_client),
):
    """Check the Array enrollment status for a client."""
    _get_authorized_client(client_id, db, current_user)
    enrollment = _get_enrollment(client_id, db)
    return ArrayEnrollmentRead.model_validate(enrollment)


# =============================================================================
# 9. WEBHOOKS — Receive Array event notifications
# =============================================================================


@router.post("/webhooks", include_in_schema=False)
async def array_webhook(request: Request, db: Session = Depends(get_db)):
    """
    Receive and process Array webhook events.

    Events include: score_change, new_inquiry, new_account, alert, etc.
    Webhook signatures are verified to prevent spoofing.
    """
    body = await request.body()
    signature = request.headers.get("X-Array-Signature", "")
    timestamp = request.headers.get("X-Array-Timestamp", "")

    # Verify webhook signature
    if not ArrayService.verify_webhook_signature(body, signature, timestamp):
        logger.warning("⚠️ Array webhook signature verification failed")
        raise HTTPException(status_code=401, detail="Invalid webhook signature.")

    # Parse event
    try:
        import json
        event = json.loads(body)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.")

    event_type = event.get("type", "unknown")
    array_user_id = event.get("userId")

    logger.info(f"📨 Array webhook: {event_type} for user {array_user_id}")

    if not array_user_id:
        return {"received": True}

    # Find enrollment by Array user ID
    enrollment = db.exec(
        select(ArrayEnrollment).where(ArrayEnrollment.array_user_id == array_user_id)
    ).first()

    if not enrollment:
        logger.warning(f"⚠️ Array webhook for unknown user: {array_user_id}")
        return {"received": True}

    # Process event types
    if event_type == "score_change":
        scores = event.get("data", {}).get("scores", {})
        if "transunion" in scores:
            enrollment.last_score_tu = scores["transunion"]
        if "equifax" in scores:
            enrollment.last_score_eq = scores["equifax"]
        if "experian" in scores:
            enrollment.last_score_ex = scores["experian"]
        enrollment.last_pull_date = datetime.now(timezone.utc)

    elif event_type == "enrollment_status":
        new_status = event.get("data", {}).get("status")
        if new_status:
            enrollment.status = new_status.upper()

    elif event_type in ("new_inquiry", "new_account", "derogatory_alert", "identity_alert"):
        # Log these for the alerts system
        audit = AuditLog(
            user_id="SYSTEM",
            action=f"ARRAY_ALERT_{event_type.upper()}",
            resource_type="ARRAY_ENROLLMENT",
            resource_id=enrollment.id,
            details=str(event.get("data", {}))[:500],
            result="INFO",
        )
        db.add(audit)

    enrollment.updated_at = datetime.now(timezone.utc)
    db.add(enrollment)
    db.commit()

    return {"received": True, "event_type": event_type}
