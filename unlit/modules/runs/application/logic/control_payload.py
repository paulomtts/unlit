from unlit.modules.runs.domain.control_request import ControlRequest


def control_payload(run_id: str, request: ControlRequest) -> dict[str, object]:
    """The answer to `unlit pause` or `unlit cancel` for the run `run_id`; a new dict.

    Keys in order: `run_id`; `command`, `effective` and `already_requested` as `request` has them; `requested_at` as its
    `isoformat()`; `message`. When `already_requested` and `effective` is `command`, the message says `command` was
    already requested and names the effective request; when `effective` is another command, that it was already
    requested, covers `command`, and nothing was recorded. Otherwise a new pause says the run parks at its next phase boundary and that
    `unlit resume <run_id>` continues it, and a new cancel says it stops there and cannot be resumed.
    """
    return {
        "run_id": run_id,
        "command": request.command,
        "effective": request.effective,
        "requested_at": request.requested_at.isoformat(),
        "already_requested": request.already_requested,
        "message": _message(run_id, request),
    }


def _message(run_id: str, request: ControlRequest) -> str:
    if request.already_requested and request.effective != request.command:
        return (
            f"{request.effective} was already requested for run {run_id} and covers a {request.command}, so nothing was"
            " recorded"
        )
    if request.already_requested:
        return f"{request.command} was already requested for run {run_id}; the effective request is {request.effective}"
    if request.command == "pause":
        return f"pause requested for run {run_id}; it parks at its next phase boundary, and `unlit resume {run_id}` continues it"
    return f"cancel requested for run {run_id}; it stops at its next phase boundary and cannot be resumed"
