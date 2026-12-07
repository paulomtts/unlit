from typing import Any

from unlit.modules.runs.domain.claims import LeaseHolder


def with_resume(payload: dict[str, Any], *, resumed: bool, took_over: LeaseHolder | None) -> dict[str, Any]:
    """`payload` itself, unchanged on a fresh run (`resumed` false, `took_over` not read).

    On a resume, `resumed` is set to `True`, then, when `took_over` is given, `took_over` to the displaced lease's
    `pid`, `host` and `heartbeat_at` (as `isoformat()`), each after the keys `payload` already holds.
    """
    if not resumed:
        return payload
    payload["resumed"] = True
    if took_over is not None:
        payload["took_over"] = {
            "pid": took_over.pid,
            "host": took_over.host,
            "heartbeat_at": took_over.heartbeat_at.isoformat(),
        }
    return payload
