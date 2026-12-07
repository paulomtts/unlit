import json
from collections.abc import Mapping
from typing import Any

from unlit.modules.runs.domain.errors import RecordsRefusedError, RepositoryBusyError


def ok_report(payload: Mapping[str, Any]) -> str:
    """The text of `{"ok": true, "data": payload}`: one line of JSON, keys sorted, no spaces, a value JSON cannot hold
    written as its `str()`."""
    return _render({"ok": True, "data": dict(payload)})


def error_report(error: BaseException) -> str:
    """The text of `{"ok": false, "error": {"type", "message"}}`, rendered as `ok_report` renders, naming the error as
    the foreground envelope does: a `RecordsRefusedError` as its `kind` with its `message` alone, a
    `RepositoryBusyError` as `LockTimeoutError` with `str(error)`, and every other error as its class name with
    `str(error)`."""
    if isinstance(error, RecordsRefusedError):
        kind, message = error.kind, error.message
    elif isinstance(error, RepositoryBusyError):
        kind, message = "LockTimeoutError", str(error)
    else:
        kind, message = type(error).__name__, str(error)
    return _render({"ok": False, "error": {"type": kind, "message": message}})


def _render(envelope: dict[str, Any]) -> str:
    return json.dumps(envelope, separators=(",", ":"), sort_keys=True, default=str)
