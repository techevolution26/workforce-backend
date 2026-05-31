from fastapi import HTTPException, status

from app.models.enums import UserRole
from app.models.user import User


def require_role(user: User, *allowed_roles: UserRole) -> None:
    if user.role not in allowed_roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to perform this action",
        )