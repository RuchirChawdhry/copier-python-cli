"""Stable process exit codes and machine-readable failures."""

import sqlite3
from enum import IntEnum
from typing import Any

from ruamel.yaml.error import YAMLError


class ExitCode(IntEnum):
    SUCCESS = 0
    FAILURE = 1
    INVALID_ARGUMENTS = 2
    CONFIGURATION = 3
    RESOURCE_UNAVAILABLE = 4
    PERMISSION_DENIED = 5
    DATABASE = 6
    CONFLICT = 7
    INTERRUPTED = 130


class ApplicationError(ValueError):
    """An expected failure; choose a stable code and keep diagnostics out of stdout."""

    default_code = "APPLICATION_ERROR"
    default_exit_code = ExitCode.FAILURE

    def __init__(
        self,
        message: str,
        *,
        code: str | None = None,
        exit_code: ExitCode | None = None,
        field: str | None = None,
        value: Any = None,
        suggestion: str | None = None,
        retryable: bool = False,
    ) -> None:
        super().__init__(message if value is None else f"{message} ({field}: {value})")
        self.message = message
        self.code = self.default_code if code is None else code
        self.exit_code = self.default_exit_code if exit_code is None else exit_code
        self.field = field
        self.value = value
        self.suggestion = suggestion
        self.retryable = retryable

    def envelope(self) -> dict[str, dict[str, Any]]:
        details = {
            "code": self.code,
            "message": self.message,
            "field": self.field,
            "value": self.value,
            "suggestion": self.suggestion,
            "retryable": self.retryable,
        }
        return {"error": {key: value for key, value in details.items() if value is not None}}


class ConfigurationError(ApplicationError):
    default_code = "CONFIG_INVALID"
    default_exit_code = ExitCode.CONFIGURATION


class DatabaseError(ApplicationError):
    default_code = "DATABASE_ERROR"
    default_exit_code = ExitCode.DATABASE


_ERROR_KINDS = (
    (PermissionError, "PERMISSION_DENIED", ExitCode.PERMISSION_DENIED),
    (FileExistsError, "OPERATION_CONFLICT", ExitCode.CONFLICT),
    (
        (FileNotFoundError, NotADirectoryError, IsADirectoryError),
        "RESOURCE_UNAVAILABLE",
        ExitCode.RESOURCE_UNAVAILABLE,
    ),
    (UnicodeError, "TEXT_ENCODING_ERROR", ExitCode.CONFIGURATION),
    (YAMLError, "CONFIG_INVALID", ExitCode.CONFIGURATION),
    (OSError, "IO_ERROR", ExitCode.FAILURE),
)


def classify_failure(error: Exception) -> ApplicationError:
    """Translate expected infrastructure errors without swallowing programming errors."""
    if isinstance(error, ApplicationError):
        return error
    if isinstance(error, sqlite3.Error):
        sqlite_code = getattr(error, "sqlite_errorcode", 0) & 0xFF
        return DatabaseError(
            str(error),
            retryable=sqlite_code in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED),
        )
    for kind, code, exit_code in _ERROR_KINDS:
        if isinstance(error, kind):
            return ApplicationError(str(error), code=code, exit_code=exit_code)
    raise error
