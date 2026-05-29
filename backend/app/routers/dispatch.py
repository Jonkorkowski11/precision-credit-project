"""
=============================================================================
Dispatch Router — Step 4: Agent Execution & Timer Arming
=============================================================================
Logs the dispatch of dispute letters and arms the 30-day FCRA timers.
=============================================================================
"""

import logging
from typing import List
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, Request, BackgroundTasks
from sqlmodel import Session, select

from app.database import get_db
from app.models.agent_task import AgentTask
from app.models.audit_log import AuditLog
from app.models.dispatch_log import DispatchLog
from app.models.user import User
from app.security.auth import get_current_user
from app.security.rbac import require_agent

logger = logging.getLogger("PercisionCore.Dispatch")

router = APIRouter(prefix="/api/step-4-dispatch", tags=["4. Agent Execution"])

@router.post("/{task_id}")
async def dispatch_task(
    task_id: str,
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """
    Step 4: Execute a dispute task (log mailing or portal submission) and arm timer.
    """
    # 1. Fetch Task
    task = db.exec(select(AgentTask).where(AgentTask.task_id == task_id)).first()
    if not task:
        raise HTTPException(status_code=404, detail="Task not found.")
    
    if task.status != "PENDING_EXECUTION":
        raise HTTPException(status_code=400, detail=f"Task is in {task.status} status.")

    # 2. Simulate Dispatch
    if task.dispatch_method == "AUTOMATED_MAIL":
        # In production, call Lob.com API here
        logger.info(f"✉️ [LOB API] Sending {task.pdf_file_path} via Certified Mail.")
        dispatch_result = "SENT_VIA_LOB"
    else:
        logger.info(f"💻 [PORTAL] Agent manually submitted to {task.destination}.")
        dispatch_result = "MANUAL_SUBMISSION"

    # 3. Update Task Status & Arm Timer
    task.status = "EXECUTED_TIMER_ARMED"
    task.statutory_deadline = datetime.now(timezone.utc) + timedelta(days=35) # 30 days + 5 for mail
    db.add(task)

    # 4. Create Dispatch Log
    dispatch_log = DispatchLog(
        task_id=task.task_id,
        agent_id=current_user.id,
        method=task.dispatch_method,
        destination=task.destination,
        tracking_number=f"CERT-{datetime.now().strftime('%Y%H%M%S')}" if task.dispatch_method == "AUTOMATED_MAIL" else None
    )
    db.add(dispatch_log)

    # Audit Log
    db.add(AuditLog(
        user_id=current_user.id,
        action="DISPATCH_TASK",
        resource_type="AGENT_TASK",
        resource_id=task_id,
        ip_address=request.client.host if request.client else None,
        details=f"Dispatched {task.bureau} dispute via {task.dispatch_method}",
        result="SUCCESS"
    ))
    
    db.commit()

    return {
        "status": "SUCCESS",
        "message": "Task executed. 35-day statutory timer armed.",
        "deadline": task.statutory_deadline,
        "dispatch_result": dispatch_result
    }

@router.get("/queue", response_model=List[AgentTask])
async def get_dispatch_queue(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_agent),
):
    """Get all tasks pending execution."""
    tasks = db.exec(
        select(AgentTask).where(AgentTask.status == "PENDING_EXECUTION")
    ).all()
    return tasks
