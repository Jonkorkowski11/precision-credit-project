"""
=============================================================================
Audit Router — Step 2: Credit Report Upload & Automated Audit
=============================================================================
Upload a credit report PDF → parse → extract negative items → store results.
=============================================================================
"""

import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from sqlmodel import Session, select

from app.database import get_db
from app.models.client import Client
from app.models.credit_report import CreditReport, CreditReportRead
from app.models.derogatory_item import DerogatoryItem, DerogatoryItemRead
from app.models.audit_log import AuditLog
from app.models.user import User
from app.security.auth import get_current_user
from app.security.rbac import require_agent
from app.engines.audit_engine import ReportAuditor
from app.services.storage_service import StorageService

logger = logging.getLogger("PercisionCore.Audit")

router = APIRouter(prefix="/api", tags=["2. Credit Audit"])


@router.post("/step-2-audit/{client_id}")
async def run_audit(
    client_id: str,
    request: Request,
    report_pdf: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """
    Step 2: Upload a credit report PDF and run the automated audit engine.

    - Saves the PDF to storage (local or S3)
    - Creates a CreditReport record
    - Parses the PDF for negative items
    - Returns audit summary with items found by bureau and type
    """
    # Verify client exists and agent has access
    client = db.exec(select(Client).where(Client.client_id == client_id)).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")
    if current_user.role != "ADMIN" and client.assigned_agent_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized for this client.")

    # Read file content
    content = await report_pdf.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")

    # Determine dispute round
    existing_reports = db.exec(
        select(CreditReport)
        .where(CreditReport.client_id == client_id)
        .order_by(CreditReport.round_number.desc())
    ).all()
    round_number = (existing_reports[0].round_number + 1) if existing_reports else 1

    # Save file to storage
    file_url = StorageService.save_upload(
        content, report_pdf.filename, subfolder=f"reports/{client_id}"
    )

    # Create credit report record
    report = CreditReport(
        client_id=client_id,
        file_url=file_url,
        file_name=report_pdf.filename,
        round_number=round_number,
        audit_status="PROCESSING",
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    # Run the audit engine
    try:
        result = ReportAuditor.run_full_audit(content, client_id, report.report_id, db)

        # Update report status
        report.audit_status = "COMPLETE"
        report.total_negatives_found = result.get("total_negative_items", 0)
        db.add(report)

        # Update client status
        if result["total_negative_items"] > 0:
            client.status = "AUDIT_COMPLETE"
            db.add(client)

        # Audit log
        audit = AuditLog(
            user_id=current_user.id,
            action="RUN_AUDIT",
            resource_type="CREDIT_REPORT",
            resource_id=report.report_id,
            ip_address=request.client.host if request.client else None,
            details=f"Found {result['total_negative_items']} negative items (Round {round_number})",
            result="SUCCESS",
        )
        db.add(audit)
        db.commit()

        return {
            "report_id": report.report_id,
            "round_number": round_number,
            **result,
        }

    except Exception as e:
        report.audit_status = "FAILED"
        db.add(report)
        db.commit()
        logger.error(f"❌ Audit failed for client {client_id}: {e}")
        raise HTTPException(status_code=500, detail=f"Audit engine error: {str(e)}")


@router.get("/clients/{client_id}/reports", response_model=list[CreditReportRead])
async def list_reports(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """List all credit reports for a client."""
    reports = db.exec(
        select(CreditReport)
        .where(CreditReport.client_id == client_id)
        .order_by(CreditReport.round_number.desc())
    ).all()
    return [CreditReportRead.model_validate(r) for r in reports]


@router.get("/clients/{client_id}/items", response_model=list[DerogatoryItemRead])
async def list_items(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """List all derogatory items found for a client."""
    items = db.exec(
        select(DerogatoryItem)
        .where(DerogatoryItem.client_id == client_id)
        .order_by(DerogatoryItem.bureau)
    ).all()
    return [DerogatoryItemRead.model_validate(i) for i in items]


@router.get("/clients/{client_id}/summary")
async def client_summary(
    client_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """Get a complete pipeline summary for a client."""
    client = db.exec(select(Client).where(Client.client_id == client_id)).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    items = db.exec(
        select(DerogatoryItem).where(DerogatoryItem.client_id == client_id)
    ).all()
    reports = db.exec(
        select(CreditReport).where(CreditReport.client_id == client_id)
    ).all()

    items_by_status = {}
    items_by_bureau = {}
    for item in items:
        items_by_status[item.status] = items_by_status.get(item.status, 0) + 1
        items_by_bureau[item.bureau] = items_by_bureau.get(item.bureau, 0) + 1

    return {
        "client_id": client_id,
        "client_name": f"{client.first_name} {client.last_name}",
        "status": client.status,
        "total_reports": len(reports),
        "total_items": len(items),
        "items_by_status": items_by_status,
        "items_by_bureau": items_by_bureau,
        "latest_round": max((r.round_number for r in reports), default=0),
    }
