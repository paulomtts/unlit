"""Use case: close a run nobody is driving by recording it canceled under its own lease."""

import contextlib
import os
from collections.abc import Callable
from datetime import datetime, timedelta

import pytest

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runs.application.wired import RunSeed, Wired, wired
from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.contract import ResetRefused, ResetRun, RunReset

RUN = "r1"

NOWHERE = SANDBOX / "nowhere"

REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"

UNKNOWN = f"run 'r1' is not in the projection for {REPO} (`unlit runs` lists the ones that are)"

LIVE_TEXT = (
    f"run r1 is still running in pid {os.getpid()} on {HERE} (heartbeat 5s ago); `unlit cancel r1` stops it, and"
    " `unlit reset` is for a run nobody is driving"
)

DONE_TEXT = "run r1 finished (done), so there is nothing to close; start new work with `unlit run`"

CANCELED_MESSAGE = (
    "run r1 is canceled; `unlit resume r1` refuses it, and a relaunch starts its cards from their first phase"
)


def recorded(status: str) -> RunSeed:
    return RunSeed(a_milestone_run(RUN, status=status, workflow="task").model_copy(update={"repo_dir": REPO}))


def a_checkpoint_row(
    w: Wired, run_id: str, card_id: str, seq: int, reason: str, saved_at: datetime, workflow: str = "task",
) -> None:
    """One `checkpoints` row of `REPO`'s project in the sandbox run store, committed."""
    w.app.ports.runs.records.locate(REPO)
    with w.app.run_store.connect() as connection:
        project = connection.execute("SELECT id FROM projects WHERE repo_dir = ?", (str(REPO),)).fetchone()["id"]
        connection.execute(
            "INSERT INTO checkpoints (project_id, run_id, card_id, seq, workflow, digest, reason, agent, saved_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (project, run_id, card_id, seq, workflow, "digest", reason, "{}", saved_at.isoformat()),
        )
        connection.commit()


def nothing_more(w: Wired) -> None:
    pass


def a_turn_here_and_a_newer_one_in_r0(w: Wired) -> None:
    a_checkpoint_row(w, RUN, "card-1", 1, "turn", NOW)
    a_checkpoint_row(w, "r0", "card-1", 2, "turn", NOW + timedelta(seconds=1))


def handed_off_and_silent_for(seconds: float) -> Callable[[Wired], None]:
    def handed_off(w: Wired) -> None:
        records = w.app.ports.runs.records
        with records.hold(RUN, ()) as token:
            records.hand_off(token)
        w.fakes.clock.advance(seconds)
    return handed_off


@pytest.mark.parametrize("given, when, then, stored", [
    pytest.param(
        ([recorded("stopped")], a_turn_here_and_a_newer_one_in_r0), ResetRun(RUN, REPO),
        RunReset({
            "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False,
            "cards": [{"card_id": "card-1", "workflow": "task", "open_in": "r0"}], "message": CANCELED_MESSAGE,
        }), "canceled",
        id="reset",
    ),
    pytest.param(
        ([recorded("stopped")], nothing_more), ResetRun(RUN, REPO),
        RunReset({
            "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False, "cards": [],
            "message": CANCELED_MESSAGE,
        }), "canceled",
        id="no-checkpoint",
    ),
    pytest.param(
        ([recorded("canceled")], nothing_more), ResetRun(RUN, REPO),
        RunReset({
            "run_id": RUN, "previous_status": "canceled", "status": "canceled", "already_canceled": True, "cards": [],
            "message": "run r1 was already canceled; nothing was written",
        }), "canceled",
        id="already-canceled",
    ),
    pytest.param(
        ([recorded("stopped")], handed_off_and_silent_for(600)), ResetRun(RUN, REPO),
        RunReset({
            "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False, "cards": [],
            "message": CANCELED_MESSAGE,
            "took_over": {"pid": os.getpid(), "host": HERE, "heartbeat_at": NOW.isoformat()},
        }), "canceled",
        id="took-over",
    ),
    pytest.param(([], nothing_more), ResetRun(RUN, REPO), ResetRefused("UnknownRunError", UNKNOWN), None,
                 id="unknown-run"),
    pytest.param(
        ([recorded("stopped")], handed_off_and_silent_for(5)), ResetRun(RUN, REPO),
        ResetRefused("RunIsLiveError", LIVE_TEXT), "stopped", id="live",
    ),
    pytest.param(([recorded("done")], nothing_more), ResetRun(RUN, REPO), ResetRefused("NotResettableError", DONE_TEXT), "done",
                 id="done"),
    pytest.param(
        ([recorded("stopped")], nothing_more), ResetRun(RUN, NOWHERE), ResetRefused("RepoDirError", REPO_DIR), "stopped",
        id="repo-dir",
    ),
])
def test_reset(given, when, then, stored):
    runs, state = given
    w = wired(recorded=runs)
    state(w)

    assert w.runs.reset(when) == then
    assert getattr(w.run(RUN), "status", None) == stored


def test_a_reset_locates_the_folder_as_given():
    w = wired(recorded=[recorded("stopped")])

    with contextlib.chdir(SANDBOX):
        answer = w.runs.reset(ResetRun(RUN, REPO.relative_to(SANDBOX)))

    assert answer == RunReset({
        "run_id": RUN, "previous_status": "stopped", "status": "canceled", "already_canceled": False, "cards": [],
        "message": CANCELED_MESSAGE,
    })
    assert w.run(RUN).status == "canceled"
