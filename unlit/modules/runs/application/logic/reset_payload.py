from collections.abc import Sequence

from unlit.kernel.logic.canceled import CANCELED
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.resume import RunCheckpoint


def reset_payload(
    run_id: str,
    *,
    previous_status: str,
    already: bool,
    cards: Sequence[tuple[str, str, RunCheckpoint | None]],
    took_over: LeaseHolder | None,
) -> dict[str, object]:
    """The answer to `unlit reset` for the run `run_id`; a new dict.

    Keys in order: `run_id`; `previous_status` as given; `status`, always `canceled`; `already_canceled`, `already`;
    `cards`, one `{"card_id", "workflow", "open_in"}` dict per entry of `cards` in the order given, `open_in` the
    checkpoint's `run_id` when there is a checkpoint and it belongs to another run, else `None`; `message`, which says
    nothing was written when `already`, and otherwise that the run is canceled, that `unlit resume <run_id>` refuses
    it and that a relaunch starts its cards from their first phase. Then, only when `took_over` is not `None`,
    `took_over`: its `pid`, `host` and `heartbeat_at` as `isoformat()`.
    """
    payload: dict[str, object] = {
        "run_id": run_id,
        "previous_status": previous_status,
        "status": CANCELED,
        "already_canceled": already,
        "cards": [
            {
                "card_id": card_id,
                "workflow": workflow,
                "open_in": found.run_id if found is not None and found.run_id != run_id else None,
            }
            for card_id, workflow, found in cards
        ],
        "message": (
            f"run {run_id} was already canceled; nothing was written"
            if already
            else f"run {run_id} is canceled; `unlit resume {run_id}` refuses it, and a relaunch starts its cards from"
            " their first phase"
        ),
    }
    if took_over is not None:
        payload["took_over"] = {
            "pid": took_over.pid,
            "host": took_over.host,
            "heartbeat_at": took_over.heartbeat_at.isoformat(),
        }
    return payload
