"""Use case: show one run's status."""
import shutil
import sqlite3
from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from pydantic import ValidationError, create_model

from tests.fakes.edges import HERE, NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    UNLIT,
    RecordedRunSeed,
    controller,
    newer_store,
    rewrite_run,
    wired,
)
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import (
    Applied,
    ControlRecorded,
    HandOffRun,
    HoldRun,
    ListRuns,
    PhaseEntry,
    RecordAttempt,
    Recorded,
    RecordPhase,
    RecordRun,
    RecordStory,
    RecordSubtaskRow,
    ReleaseRun,
    RequestControl,
    RunHeld,
    SetLeaseHolder,
    ShowEvents,
    ShowStatus,
    StatusRefused,
    StatusShown,
)
from unlit.modules.runstore.domain.run_summary import RunStatus

OTHER = SANDBOX / "other"
MISSING = SANDBOX / "missing"
A_FILE = SANDBOX / "file"
HEAD = ShowEvents(None, True, None, None, None, None, None)
EVERY_PROJECT = ListRuns(REPO, True, None, None)
SECOND = timedelta(seconds=1)

STORY = {"card_id": "story-1", "title": "Story", "level": 0}
SUBTASK = {"card_id": "card-1", "branch": "t/card-1", "base_branch": "main"}
PHASE = PhaseEntry("implement", "agent", "started", NOW, None, None)
DISPATCH = {
    "harness": "claude", "model": "m", "role": "implement", "cwd": "/w", "prompt_path": "/w/p", "result_path": "/w/r",
}
ATTEMPT = {"n": 1, "status": "ok", "dispatch": DISPATCH}
ROWS = [{"story": "story-1", "subtask": "card-1", "phase": "implement", "attempt": 1, "state": "ok"}]
STORIES = [{
    "card_id": "story-1", "title": "Story", "level": 0, "status": "pending", "tip_branch": None,
    "subtasks": [{
        "card_id": "card-1", "branch": "t/card-1", "base_branch": "main", "status": "pending", "worktree_path": None,
        "phases": [{
            "name": "implement", "kind": "agent", "status": "started", "started_at": NOW, "ended_at": None,
            "detail": None,
            "attempts": [{
                "n": 1, "status": "ok", "exit_code": None, "duration": None, "prompt_path": None, "result_path": None,
                "stdout_path": None,
                "dispatch": {
                    "harness": "claude", "model": "m", "role": "implement", "cwd": Path("/w"),
                    "prompt_path": Path("/w/p"), "result_path": Path("/w/r"), "timeout": 1800.0,
                },
            }],
        }],
    }],
}]

CLEAN = {"checked": True, "reason": None, "mismatches": []}
LIVE = {"checked": False, "reason": "lease is live", "mismatches": []}
NO_CONTROL = {"lease": None, "requests": [], "claims": []}
PAUSE = {"command": "pause", "requested_at": NOW.isoformat(), "handled_at": None}


def tree_seed(run_id: str, **fields: object) -> RecordedRunSeed:
    """The run `run_id` with one story `story-1`, its subtask `card-1`, that subtask's phase `implement` (`started`
    at `NOW`) and the phase's attempt 1 (`ok`); `fields` replace any other field of the seed."""
    seed = RecordedRunSeed(
        run_id,
        stories=(STORY,),
        subtasks=(("story-1", SUBTASK),),
        phases=(("story-1", "card-1", PHASE),),
        attempts=(("story-1", "card-1", "implement", ATTEMPT),),
    )
    return replace(seed, **fields)


def _recorded(answer: object) -> None:
    assert isinstance(answer, Recorded), answer


def running(
    run_id: str = "run-a",
    *,
    host: str = "elsewhere",
    pid: int = 41,
    now: datetime = NOW,
    claims: tuple[str, ...] = (),
    request: str | None = None,
) -> None:
    """Leave the run `run_id` of `REPO`, recorded as `tree_seed(run_id)`, leased at `now` to `pid` on `host` by
    another program holding `claims`; with `request`, that command is recorded for the lease at `now` while it is
    live."""
    seed = tree_seed(run_id)
    runstore = wired(host=host, now=now).runstore
    hold = runstore.hold_run(HoldRun(REPO, run_id, claims))
    assert isinstance(hold, RunHeld), hold
    _recorded(runstore.record_run(RecordRun(seed.run_row())))
    for story in seed.stories:
        _recorded(runstore.record_story(RecordStory(story)))
    for story_id, subtask in seed.subtasks:
        _recorded(runstore.record_subtask_row(RecordSubtaskRow(story_id, subtask)))
    for story_id, card_id, phase in seed.phases:
        _recorded(runstore.record_phase(RecordPhase(story_id, card_id, phase)))
    for story_id, card_id, phase_name, attempt in seed.attempts:
        _recorded(runstore.record_attempt(RecordAttempt(story_id, card_id, phase_name, attempt)))
    assert runstore.set_lease_holder(SetLeaseHolder(REPO, run_id, hold.token, pid)) == Applied()
    if request is not None:
        asked = wired(now=now, alive={pid: True}).runstore.request_control(RequestControl(run_id, request, REPO))
        assert isinstance(asked, ControlRecorded), asked
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()


def _lease(*, live: bool, host: str = HERE, pid: int = 41) -> dict[str, object]:
    return {
        "pid": pid, "host": host, "heartbeat_at": NOW.isoformat(), "accepting": True, "live": live,
        "acquired_at": NOW.isoformat(),
    }


def _data(
    run_id: str,
    *,
    repo: Path = REPO,
    stories: list[Mapping[str, object]] = STORIES,
    rows: list[dict[str, object]] = ROWS,
    control: dict[str, object] = NO_CONTROL,
    integrity: dict[str, object] = CLEAN,
    warnings: list[str] | None = None,
    story_id: str | None = None,
) -> dict[str, object]:
    return {
        "run": {
            "id": run_id, "workflow": "task", "repo_dir": repo, "base_branch": "main", "branch_prefix": "t",
            "status": "started", "started_at": None, "story_id": story_id,
        },
        "stories": stories,
        "rows": rows,
        "control": control,
        "warnings": [] if warnings is None else warnings,
        "integrity": integrity,
        "as_of_seq": None,
        "store_id": None,
    }


def _filled(program: RunstoreController, then: object) -> object:
    """`then` with `as_of_seq` the store's head and `store_id` the one a second read by `program` answers; any other
    answer as it is."""
    if not isinstance(then, StatusShown):
        return then
    head = program.events(HEAD).data["head"]
    store_id = program.runs(EVERY_PROJECT).data["store_id"]
    return StatusShown({**then.data, "as_of_seq": head, "store_id": store_id})


def _seeded(*seeds: RecordedRunSeed) -> Callable[[], None]:
    def given() -> None:
        wired(runs=seeds)

    return given


def _nothing() -> None:
    return None


def _a_file() -> None:
    A_FILE.write_text("not a folder")


def _other_moved_away() -> None:
    wired(runs=(tree_seed("run-b", repository=OTHER),))
    shutil.rmtree(OTHER)


def _no_projects_row() -> None:
    wired(runs=(tree_seed("run-b", repository=OTHER),))
    rewrite_run("run-b", project_id=999)


def _bogus_status() -> None:
    wired(runs=(tree_seed("run-a"),))
    rewrite_run("run-a", status="bogus")


def _bogus_refusal() -> str:
    """Pydantic's message for a run record, `Run`, whose only bad field is the status `bogus`."""
    try:
        create_model("Run", status=(RunStatus, ...)).model_validate({"status": "bogus"})
    except ValidationError as error:
        return str(error)
    raise AssertionError("RunStatus accepted the status bogus")


BOGUS_REFUSAL = _bogus_refusal()


def _requested() -> None:
    running(host=HERE, claims=("card:card-1",), request="pause")


def _claimed_here() -> None:
    running(host=HERE, claims=("card:card-1",))


def _claimed_elsewhere() -> None:
    running(host="other-host", pid=99, claims=("card:card-1",))


def _held_here() -> None:
    running(host=HERE)


@pytest.mark.parametrize("given, program, when, then", [
    pytest.param(
        _seeded(tree_seed("run-a")), {}, ShowStatus("run-a", REPO), StatusShown(_data("run-a")), id="by-id-in-project",
    ),
    pytest.param(
        _seeded(tree_seed("run-a"), tree_seed("run-b", repository=OTHER), tree_seed("run-c")), {},
        ShowStatus(None, REPO), StatusShown(_data("run-c")), id="latest-of-project",
    ),
    pytest.param(
        _other_moved_away, {}, ShowStatus("run-b", None), StatusShown(_data("run-b", repo=OTHER)),
        id="machine-wide-asks-no-folder",
    ),
    pytest.param(
        _no_projects_row, {}, ShowStatus("run-b", None), StatusShown(_data("run-b", repo=OTHER)),
        id="machine-wide-without-a-projects-row",
    ),
    pytest.param(
        _seeded(tree_seed("run-a")), {}, ShowStatus(None, None), StatusShown(_data("run-a")),
        id="no-id-no-folder-is-the-current-folder",
    ),
    pytest.param(
        _seeded(RecordedRunSeed("run-a")), {}, ShowStatus("run-a", REPO), StatusShown(_data("run-a", stories=[], rows=[])),
        id="died-before-first-phase",
    ),
    pytest.param(
        _seeded(tree_seed("run-a", config={"story_id": "story-1"})), {}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", story_id="story-1")), id="story-run",
    ),
    pytest.param(
        _seeded(tree_seed("run-a", config={"isolation_warning": "fell back to direct"})), {}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", warnings=["fell back to direct"])), id="isolation-warning",
    ),
    pytest.param(
        _requested, {"now": NOW + 5 * SECOND, "alive": {41: True}}, ShowStatus("run-a", REPO),
        StatusShown(_data(
            "run-a", control={"lease": _lease(live=True), "requests": [PAUSE], "claims": ["card:card-1"]}, integrity=LIVE,
        )),
        id="live-local-lease",
    ),
    pytest.param(
        _requested, {"now": NOW + 31 * SECOND, "alive": {41: True}}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", control={"lease": _lease(live=False), "requests": [PAUSE], "claims": []})),
        id="stale-lease-claims-hidden",
    ),
    pytest.param(
        _claimed_here, {"now": NOW + 5 * SECOND, "alive": {41: False}}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", control={"lease": _lease(live=False), "requests": [], "claims": []})),
        id="dead-pid-local-lease-is-not-live",
    ),
    pytest.param(
        _claimed_elsewhere, {"now": NOW + 5 * SECOND, "alive": {}}, ShowStatus("run-a", REPO),
        StatusShown(_data(
            "run-a",
            control={"lease": _lease(live=True, host="other-host", pid=99), "requests": [], "claims": ["card:card-1"]},
            integrity=LIVE,
        )),
        id="fresh-lease-of-another-host-is-live-without-a-probe",
    ),
    pytest.param(
        _held_here, {"now": NOW + 30 * SECOND, "alive": {41: True}}, ShowStatus("run-a", REPO),
        StatusShown(_data("run-a", control={"lease": _lease(live=True), "requests": [], "claims": []}, integrity=LIVE)),
        id="heartbeat-exactly-30s-is-live",
    ),
    pytest.param(
        _seeded(tree_seed("run-b", repository=OTHER)), {}, ShowStatus("run-b", REPO),
        StatusRefused(
            "UnknownRunError", f"run 'run-b' is not in the projection for {REPO} (`unlit runs` lists the ones that are)",
        ),
        id="unknown-in-project",
    ),
    pytest.param(
        _seeded(tree_seed("run-b", repository=OTHER)), {}, ShowStatus(None, REPO),
        StatusRefused(
            "UnknownRunError",
            f"no run has been recorded for {REPO}, so there is no most recent run to report on;"
            " pass a run id or start one with `run --card`",
        ),
        id="no-run-in-project",
    ),
    pytest.param(
        _nothing, {}, ShowStatus("run-x", None),
        StatusRefused(
            "UnknownRunError", "run 'run-x' is not in the projection (`unlit runs --all-projects` lists the ones that are)",
        ),
        id="unknown-machine-wide",
    ),
    pytest.param(
        _nothing, {}, ShowStatus(None, MISSING),
        StatusRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING.resolve()})"),
        id="repo-dir-missing",
    ),
    pytest.param(
        _a_file, {}, ShowStatus(None, A_FILE),
        StatusRefused("RepoDirError", f"--repo-dir '{A_FILE}' is not a directory (resolved to {A_FILE.resolve()})"),
        id="repo-dir-is-a-file",
    ),
    pytest.param(
        _seeded(tree_seed("run-a")), {}, ShowStatus("run-a", MISSING),
        StatusRefused("RepoDirError", f"--repo-dir '{MISSING}' is not a directory (resolved to {MISSING.resolve()})"),
        id="repo-dir-refused-even-with-a-run-id",
    ),
    pytest.param(
        newer_store, {}, ShowStatus("run-a", None), StatusRefused("StoreSchemaError", NEWER_REFUSAL), id="store-schema",
    ),
    pytest.param(
        _bogus_status, {}, ShowStatus("run-a", None), StatusRefused("ValidationError", BOGUS_REFUSAL), id="validation",
    ),
])
def test_status(given: Callable[[], None], program, when, then, monkeypatch):
    """`given` writes the store; `program` wires the reading program; every read runs with `REPO` the current
    folder."""
    given()
    runstore = controller(**program)
    monkeypatch.chdir(REPO)
    assert runstore.status(when) == _filled(runstore, then)


def test_an_error_the_controller_does_not_handle_propagates():
    UNLIT.mkdir(parents=True)
    RUNS_DB.write_bytes(b"this is not a database")
    with pytest.raises(sqlite3.DatabaseError, match="not a database"):
        controller().status(ShowStatus("run-a", None))
