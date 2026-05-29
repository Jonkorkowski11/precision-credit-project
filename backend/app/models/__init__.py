"""
=============================================================================
PERCISION CREDIT REPAIR — Database Models (Central Registry)
=============================================================================
Import all models here so SQLModel.metadata.create_all() picks them up.
=============================================================================
"""

from app.models.user import User
from app.models.client import Client
from app.models.credit_report import CreditReport
from app.models.derogatory_item import DerogatoryItem
from app.models.agent_task import AgentTask
from app.models.dispatch_log import DispatchLog
from app.models.escalation import Escalation
from app.models.audit_log import AuditLog
from app.models.array_enrollment import ArrayEnrollment

__all__ = [
    "User",
    "Client",
    "CreditReport",
    "DerogatoryItem",
    "AgentTask",
    "DispatchLog",
    "Escalation",
    "AuditLog",
    "ArrayEnrollment",
]
