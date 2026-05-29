"""
=============================================================================
Formulate Router — Step 3: Apply Legal Formulas & Generate PDFs
=============================================================================
Analyzes derogatory items → applies FCRA strategy → generates dispute PDFs.
=============================================================================
"""

import logging
from typing import List
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlmodel import Session, select

from app.database import get_db
from app.models.client import Client
from app.models.derogatory_item import DerogatoryItem
from app.models.agent_task import AgentTask
from app.models.audit_log import AuditLog
from app.models.user import User
from app.security.auth import get_current_user
from app.security.rbac import require_agent
from app.engines.dispute_engine import DisputeEngine

logger = logging.getLogger("PercisionCore.Formulate")

router = APIRouter(prefix="/api/step-3-formulate", tags=["3. Formulas & PDFs"])

@router.post("/{client_id}")
async def apply_formulas_and_draft(
    client_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """
    Step 3: Analyze audit results, apply legal strategies, and generate PDFs.
    """
    # 1. Fetch Client & Items
    client = db.exec(select(Client).where(Client.client_id == client_id)).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")
    
    items = db.exec(
        select(DerogatoryItem).where(
            DerogatoryItem.client_id == client_id,
            DerogatoryItem.status == "AWAITING_FORMULA"
        )
    ).all()
    
    if not items:
        return {"status": "NO_ACTION_REQUIRED", "message": "No items awaiting formulas."}

    tasks_created = []
    
    # 2. Group items by Bureau (one letter per bureau)
    bureaus = set([i.bureau for i in items])
    
    for bureau in bureaus:
        b_items = [i for i in items if i.bureau == bureau]
        
        # 3. Apply Strategy Formula
        routing = DisputeEngine.apply_formula(b_items)
        
        # 4. Create Agent Task
        task = AgentTask(
            client_id=client_id,
            bureau=bureau,
            strategy_formula=routing["strategy"],
            dispatch_method=routing["method"],
            destination=routing["dest"],
            status="PENDING_EXECUTION"
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        
        # 5. Generate PDF if mail-based
        if routing["method"] == "AUTOMATED_MAIL":
            try:
                file_path = DisputeEngine.generate_pdf(
                    client, bureau, routing["strategy"], b_items, task.task_id
                )
                task.pdf_file_path = file_path
                db.add(task)
            except Exception as e:
                logger.error(f"❌ PDF generation failed for task {task.task_id}: {e}")
                task.status = "FAILED"
                db.add(task)

        # 6. Update Item Statuses
        for i in b_items:
            i.status = "QUEUED_FOR_AGENT"
            db.add(i)
            
        tasks_created.append(task.task_id)

    # 7. Update Client Status
    client.status = "IN_DISPUTE"
    db.add(client)

    # Audit Log
    db.add(AuditLog(
        user_id=current_user.id,
        action="FORMULATE_STRATEGY",
        resource_type="CLIENT",
        resource_id=client_id,
        ip_address=request.client.host if request.client else None,
        details=f"Created {len(tasks_created)} dispute tasks for client {client_id}",
        result="SUCCESS"
    ))
    
    db.commit()

    return {
        "status": "SUCCESS",
        "message": f"Formulas applied and {len(tasks_created)} PDFs generated.",
        "tasks_created": tasks_created
    }
