"""
=============================================================================
Experian Router — Enterprise Credit Pull & Automated Audit
=============================================================================
Endpoints for Experian B2B integration:
  POST /api/experian/pull/{client_id}  → Soft pull 3-bureau report
  GET  /api/experian/status/{client_id} → Check pull/enrollment status
=============================================================================
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select

from app.database import get_db
from app.config import settings
from app.models.client import Client
from app.models.credit_report import CreditReport
from app.models.audit_log import AuditLog
from app.models.user import User
from app.security.auth import get_current_user
from app.security.rbac import require_agent
from app.security.vault import SecurityVault
from app.services.experian_service import ExperianService, ExperianAPIError
from app.engines.audit_engine import ReportAuditor

logger = logging.getLogger("PercisionCore.Experian")

router = APIRouter(prefix="/api/experian", tags=["Enterprise Credit (Experian)"])

@router.post("/pull/{client_id}")
async def pull_credit_report(
    client_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """
    Perform a soft pull for the client via Experian and run the audit engine.
    """
    # 1. Fetch Client & Verify Access
    client = db.exec(select(Client).where(Client.client_id == client_id)).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")
    
    if current_user.role != "ADMIN" and client.assigned_agent_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this client.")

    # 2. Decrypt PII for API Call
    try:
        ssn = SecurityVault.decrypt(client.encrypted_ssn)
        dob = SecurityVault.decrypt(client.encrypted_dob)
    except Exception as e:
        logger.error(f"❌ Decryption failed for client {client_id}: {e}")
        raise HTTPException(status_code=500, detail="Secure vault access failed.")

    pii_data = {
        "firstName": client.first_name,
        "lastName": client.last_name,
        "address": client.address,
        "city": client.city,
        "state": client.state,
        "zip": client.zip_code,
        "ssn": ssn,
        "dob": dob
    }

    # 3. Call Experian API
    logger.info(f"📡 Requesting Experian report for {client.first_name} {client.last_name}...")
    try:
        report_data = await ExperianService.get_credit_report(pii_data)
    except ExperianAPIError as e:
        logger.error(f"❌ Experian API Error: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=f"Experian API: {e.message}")
    except Exception as e:
        logger.error(f"❌ Unexpected error during Experian pull: {e}")
        # For development/demo, if the API fails (e.g. no real keys), we might return sample data
        if settings.DEBUG:
            logger.warning("⚠️ DEBUG MODE: Returning sample report data since API call failed.")
            report_data = {"sample": True, "note": "Real Experian API call failed or keys missing."}
        else:
            raise HTTPException(status_code=502, detail="Experian service unavailable.")

    # 4. Save Report & Trigger Audit
    round_number = 1
    existing_reports = db.exec(
        select(CreditReport).where(CreditReport.client_id == client_id)
    ).all()
    if existing_reports:
        round_number = max(r.round_number for r in existing_reports) + 1

    new_report = CreditReport(
        client_id=client_id,
        file_url="DIRECT_API_Experian",
        file_name=f"Experian_Pull_{datetime.now().strftime('%Y%m%d')}.json",
        round_number=round_number,
        audit_status="PROCESSING",
    )
    db.add(new_report)
    db.commit()
    db.refresh(new_report)

    # Run the JSON audit
    try:
        # If we have sample data in debug mode, simulate items
        if report_data.get("sample"):
            # Mock some items for the auditor
            report_data = {
                "creditProfile": [{
                    "tradeLine": [
                        {"subscriberName": "CAPITAL ONE", "accountStatus": {"description": "CHARGE-OFF"}, "currentBalance": 1250},
                        {"subscriberName": "KOHLS/CAPONE", "accountStatus": {"description": "LATE 30 DAYS"}, "currentBalance": 45}
                    ],
                    "collection": [
                        {"subscriberName": "MIDLAND CREDIT", "originalAmount": 850}
                    ]
                }]
            }

        audit_result = ReportAuditor.audit_experian_json(
            report_data, client_id, new_report.report_id, db
        )
        
        new_report.audit_status = "COMPLETE"
        new_report.total_negatives_found = audit_result["total_negative_items"]
        db.add(new_report)

        # Update client status
        client.status = "AUDIT_COMPLETE"
        db.add(client)

    except Exception as e:
        logger.error(f"❌ Experian JSON audit failed: {e}")
        new_report.audit_status = "FAILED"
        db.add(new_report)
    
    # Audit Log
    db.add(AuditLog(
        user_id=current_user.id,
        action="EXPERIAN_PULL",
        resource_type="CLIENT",
        resource_id=client_id,
        ip_address=request.client.host if request.client else None,
        details=f"Direct 3-bureau pull & audit via Experian (Round {round_number})",
        result="SUCCESS"
    ))
    
    db.commit()

    return {
        "status": "SUCCESS",
        "message": "Credit report pulled and audited successfully via Experian.",
        "report_id": new_report.report_id,
        "round_number": round_number,
        "audit_summary": audit_result if 'audit_result' in locals() else None,
        "data": report_data if settings.DEBUG else {"hidden": "PII protected"}
    }
