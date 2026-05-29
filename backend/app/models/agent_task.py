"""
=============================================================================
Agent Task Model — A unit of work in the agent's execution queue
=============================================================================
Each task represents one dispute letter targeting one bureau,
with a specific FCRA strategy, PDF, and dispatch method.
=============================================================================
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlmodel import SQLModel, Field


class AgentTask(SQLModel, table=True):
    __tablename__ = "agent_tasks"

    task_id: str = Field(
        default_factory=lambda: f"TSK-{uuid.uuid4().hex[:6].upper()}",
        primary_key=True,
    )
    client_id: str = Field(foreign_key="clients.client_id", index=True)
    assigned_agent_id: Optional[str] = Field(
        default=None, foreign_key="users.id", index=True
    )
    bureau: str = Field(description="Target bureau: Equifax | Experian | TransUnion")
    strategy_formula: str = Field(
        description="FCRA legal basis: FCRA_611_INACCURACY | FCRA_609_VERIFICATION | FCRA_605B_ID_THEFT"
    )
    status: str = Field(
        default="PENDING_EXECUTION",
        description="PENDING_EXECUTION | EXECUTED_TIMER_ARMED | VERIFIED_DELETED | VERIFIED_STUBBORN | ESCALATED",
    )
    pdf_file_url: Optional[str] = Field(
        default=None, description="S3 URL to generated dispute letter PDF"
    )
    dispatch_method: str = Field(
        description="AUTOMATED_MAIL | MANUAL_PORTAL"
    )
    destination: str = Field(
        description="Bureau PO Box address or portal URL"
    )
    dispute_round: int = Field(default=1)
    statutory_deadline: Optional[datetime] = Field(
        default=None, description="30-day FCRA response deadline"
    )
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
    )
    executed_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None


class AgentTaskRead(SQLModel):
    """Response schema for agent tasks."""
    task_id: str
    client_id: str
    assigned_agent_id: Optional[str] = None
    bureau: str
    strategy_formula: str
    status: str
    dispatch_method: str
    destination: str
    dispute_round: int
    statutory_deadline: Optional[datetime] = None
    created_at: datetime
    executed_at: Optional[datetime] = None
    verified_at: Optional[datetime] = None
