from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class AppError(Exception):
    message: str
    details: Any = None
    status_code: int = 400
    code: str = "app_error"

    def __str__(self) -> str:
        return self.message


class AppValidationError(AppError):
    status_code = 400
    code = "validation_error"


class AppNotFoundError(AppError):
    status_code = 404
    code = "not_found"


class AppForbiddenError(AppError):
    status_code = 403
    code = "forbidden"


class AppConflictError(AppError):
    status_code = 409
    code = "conflict"