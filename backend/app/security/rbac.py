"""
=============================================================================
PERCISION CREDIT REPAIR — Role-Based Access Control (RBAC)
=============================================================================
Enforces permission boundaries based on user roles:
  - ADMIN:  Full system access, manage agents, view all data
  - AGENT:  Manage assigned clients, execute pipeline steps
  - CLIENT: View own data only, upload reports
=============================================================================
"""

from enum import Enum
from functools import wraps
from typing import List

from fastapi import Depends, HTTPException, status

from app.security.auth import get_current_user


class Role(str, Enum):
    ADMIN = "ADMIN"
    AGENT = "AGENT"
    CLIENT = "CLIENT"


def require_roles(allowed_roles: List[Role]):
    """
    FastAPI dependency factory — restricts endpoint access to specific roles.

    Usage:
        @router.get("/admin-only", dependencies=[Depends(require_roles([Role.ADMIN]))])
        async def admin_endpoint(): ...

    Or as a direct dependency:
        async def my_endpoint(user = Depends(require_roles([Role.ADMIN, Role.AGENT]))):
            ...
    """

    async def role_checker(current_user=Depends(get_current_user)):
        if current_user.role not in [r.value for r in allowed_roles]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role(s): {', '.join(r.value for r in allowed_roles)}",
            )
        return current_user

    return role_checker


# --- Convenience Dependencies ---

require_admin = require_roles([Role.ADMIN])
require_agent = require_roles([Role.ADMIN, Role.AGENT])
require_client = require_roles([Role.ADMIN, Role.AGENT, Role.CLIENT])
