"""Exceptions raised by the Kyronix Python SDK."""

from typing import Optional


class KyronixError(Exception):
    """Base error for all Kyronix SDK failures."""

    def __init__(
        self,
        message: str,
        status_code: Optional[int] = None,
        code: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code


class AuthenticationError(KyronixError):
    """Raised when the Kyronix API key or bearer token is invalid or missing."""


class RateLimitError(KyronixError):
    """Raised when plan RPM/execution quotas are exceeded."""


class ToolExecutionError(KyronixError):
    """Raised when local KML parsing or tool execution fails."""
