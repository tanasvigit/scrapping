"""Custom application exceptions."""
from typing import Any, Optional


class AppException(Exception):
    def __init__(
        self,
        message: str,
        status_code: int = 400,
        code: str = "app_error",
        details: Optional[Any] = None,
    ) -> None:
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details
        super().__init__(message)


class NotFoundError(AppException):
    def __init__(self, message: str = "Resource not found", details: Optional[Any] = None) -> None:
        super().__init__(message, status_code=404, code="not_found", details=details)


class UnauthorizedError(AppException):
    def __init__(self, message: str = "Unauthorized", details: Optional[Any] = None) -> None:
        super().__init__(message, status_code=401, code="unauthorized", details=details)


class ForbiddenError(AppException):
    def __init__(self, message: str = "Forbidden", details: Optional[Any] = None) -> None:
        super().__init__(message, status_code=403, code="forbidden", details=details)


class ConflictError(AppException):
    def __init__(self, message: str = "Conflict", details: Optional[Any] = None) -> None:
        super().__init__(message, status_code=409, code="conflict", details=details)


class ValidationError(AppException):
    def __init__(self, message: str = "Validation error", details: Optional[Any] = None) -> None:
        super().__init__(message, status_code=422, code="validation_error", details=details)
