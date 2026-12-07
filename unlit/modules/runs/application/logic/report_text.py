import json
from collections.abc import Mapping
from typing import Any


def ok_report(payload: Mapping[str, Any]) -> str:
    """The text of `{"ok": true, "data": payload}`: one line of JSON, keys sorted, no spaces, a value JSON cannot hold
    written as its `str()`."""
    return _render({"ok": True, "data": dict(payload)})


def error_report(error: BaseException) -> str:
    """The text of `{"ok": false, "error": {"type": <the error's class name>, "message": str(error)}}`, rendered as
    `ok_report` renders."""
    return _render({"ok": False, "error": {"type": type(error).__name__, "message": str(error)}})


def _render(envelope: dict[str, Any]) -> str:
    return json.dumps(envelope, separators=(",", ":"), sort_keys=True, default=str)
