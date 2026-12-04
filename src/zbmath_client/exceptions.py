from __future__ import annotations

from typing import Any, Optional, Union


class ZbMATHClientError(Exception):
    """Base exception for errors raised by the client wrapper."""


class ZbMATHVersionNotImplementedError(ZbMATHClientError):
    """
    Error raised when the client wrapper does not support the requested
    API version.
    """
    def __init__(self, version: Union[str, int]) -> None:
        super().__init__(
            f"Client for API version '{version}' is not implemented"
        )


class ZbMATHAPIError(ZbMATHClientError):
    """Error raised when the generated API client reports a request failure."""

    def __init__(
        self,
        message: str,
        *,
        status: Optional[int] = None,
        reason: Optional[str] = None,
        body: Any = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.reason = reason
        self.body = body

    @classmethod
    def from_exception(cls, exc: Exception) -> "ZbMATHAPIError":
        status = getattr(exc, "status", None)
        reason = getattr(exc, "reason", None)
        body = getattr(exc, "body", None)

        parts = ["zbMATH API request failed"]
        if status is not None:
            parts.append(f"status={status}")
        if reason:
            parts.append(f"reason={reason}")
        if body:
            parts.append(f"body={body}")

        return cls(
            "; ".join(parts),
            status=status,
            reason=reason,
            body=body,
        )

    def max_result_window_exception(self) -> bool:
        msg = "Result window is too large".lower()

        if not self.body or not isinstance(self.body, str):
            return False

        body = str(self.body).lower()
        return msg in body
