# RC.61a tests(runs): detach_run_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/services/test_detach_run_service.py` runs the real code over `wired(...)`
(real `git` in the sandbox, cards on the real board, the real store, the real `harness` detach files, `ScriptedAgent`,
`FakeCommandRunner`, `FakeDetacher`), all 30 ids kept, none dropped.

**Architecture:** The file drops `story_rig`/`board_seeds` and builds one board through `wired(cards=..., uuids=
SPREAD_UUIDS, alive={4242: True})`: milestone `M` with `Story 1` (two chained subtasks) and `Story 2` (one subtask).
`w.detach_runs()` is the service under test. The old journal of the fake detacher and fake records becomes real reads:
the run as the store recorded it (`w.run`), the lease's holder (`live_lease`), whether the lease and claim are free (a
new `hold` succeeds), the log and report files under `DATA/unlit/runs/<run_id>/`, `FakeDetacher.spawns`/`.signals`, and
`agent.launches`. A child is run by calling the body `FakeDetacher` kept; its report is compared with the payload a
foreground run of the same board answers in a fresh sandbox (`fresh_sandbox()`, as `test_detach_board_service.py` does).

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`8087c5fd`, quoted below) is the spec; it binds the parent spec
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`,
read with `git show docs/real-code-tests-spec:<path>` or `git show f649c345:<path>` (they are not in this tree).

---

## The card (the spec of this plan)

Card RC.61a, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 61 (first
card of its split; RC.61b migrates `services/test_run_flags_service.py`); "The migration recipe".

**Deliverable:** the file below runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a
fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.

**Files (`tests/modules/runs/application/`), this card only:** `services/test_detach_run_service.py` (367 lines).

**Story G rules for each batch:**
- An assertion on `rig.records.calls` or a journal of the walker, the driver, the steps or the detacher becomes an
  assertion on what the store recorded (`Wired.run(...)`, `events(w)`), what the board holds (`Wired.statuses()`,
  `Wired.posts()`), what the repository holds (a ref), or what an edge recorded (`agent.launches`,
  `fakes.detacher.spawns`, `fakes.commands.calls`).
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe (whole):**
1. Record the ids: `uv run pytest --collect-only -q <files> > /tmp/before.txt`.
2. Read each file: the fakes it reaches, what each row's `given` means as real state, which assertions read a fake.
3. Swap the wiring: `wired` from `tests.modules.runs.application.wired`; paths under `SANDBOX` (`REPO`, `DATA`). A
   missing `wired` keyword is added to `wired.py` in this task.
4. See each test fail for the right reason: flip the expected outcome of one row per `Result` variant (or one
   assertion per standalone test), run it, read the failure; put the expectation back. A row that passes flipped does
   not reach its path: fix its `given`.
5. Move the assertions onto the `Result`, a real read, or an edge fake's record.
6. Failures and cases that do not survive: injected at the edge; else a real condition in the sandbox; a case only a
   fake of own code could produce is deleted, listed as `Dropped: <id>: fake-only` or `Dropped: <id>: moved to <id>`.
7. Delete what nothing names: `grep -rlw <Fake> tests` per fake; a fake with no user left goes with its port test and
   its `LEGACY_RUNS` entry; a helper with no user left goes.
8. Check: `uv run pytest -q --durations=10 <files>`; diff the collected ids; `uv run pytest -q tests/architecture`.
9. Gates and commit: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`, then
   `git add -A tests docs/project/engine-test-map` and `git commit -m "tests(<module>): <files> run the real code" -m "Dropped: ..."`.

**Out of scope:** the other Story G batches (they stay on `story_rig`); other modules' tests; `tests/fakes/edges.py`
and `tests/fakes/scripted_agent.py` (no knob is needed here); `tests/fakes/fake_board_port.py`; `tests/scenario/`,
`tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited;
  no guard, gate or existing test is loosened.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. A refusal row that passes over real code for the wrong reason (the real preflight refusing earlier, or with another
   error): each refusal row asserts the exact error type and the message the real preflight (`card_preflights()`) or
   foreground run (`milestone_runs().run`) raises on the same board, so a different path fails the row.
2. A refused log open or detach that leaves the claim or lease held: `released(w, title, claimed)` takes a new hold of
   the run's lease and the card's claim; it is `True` only when both are free.
3. A detached child whose report differs from what a foreground run answers (a key the detached path loses or adds):
   the card, story and milestone child tests compare the report file byte for byte with `ok_report` of a foreground
   run of the same board in a fresh sandbox.
4. A detach that drives work in the parent: every non-child test asserts `w.agent.launches == []` and the board
   statuses unchanged.
5. The suite growing slow: the three child tests run two real runs each (about 5 s, 10 s and 13 s on a loaded host,
   most of it SQLite commits and real `git` on the disk-backed temp folder); named in the commit's `Time:` paragraph.

## Map of the old assertions to real reads

| Old (fake) | New (real) |
|---|---|
| `names(rig)` journal `hold`, `record_run`, `record_story`, `record_subtask` | `w.run(run_id)` is `started` with its story and subtask rows `started` |
| `open_run_log` | `DATA/unlit/runs/<run_id>/run.log` exists (empty) |
| `hand_off`, `set_holder`, `detach`, `go` | `live_lease(run_id).pid == 4242`; `fakes.detacher.spawns` logs `[log]`; `fakes.detacher.signals == ["go"]` |
| `release`, `release_handed_off` | `released(w, ...)`: a new hold of the lease and claim succeeds |
| `rig.outbox.calls == []` | `w.posts()[A1] == []` |
| `rig.driven()`, `rig.built` | `w.agent.launches` (empty in the parent; the child's launch cwds are the subtask worktrees) |
| `rig.detacher.bodies[0]()` | `the_child(w)`: the body `FakeDetacher.spawns` kept |
| `rig.detacher.reports` / `write_report` | `DATA/unlit/runs/<run_id>/report.json` text |
| `rig.detacher.refusals["open_run_log"]` | `run.log` made a directory first: harness refuses with `IsADirectoryError` |
| `rig.detacher.refusals["detach"]` | `FakeDetacher.refusal = PermissionError(13, "Permission denied")` |
| `rig.records.claims` (claimed card) | `OTHER_RUN` holds and hands off the card's claim in the real store (this process is alive) |
| `seed_story(..., blocked_by=...)` | `CardSeed`s; the sibling cycle through `blocked_into_a_cycle` |
| `rig.journal` `refresh_repository` entry, the foreground `hold` entry | not observable without a fake of own code; the story test asserts the run, its plan and the lease instead (named in the commit body) |
| `rig.statuses()` `pending` | `w.statuses()` equal to the statuses read before the detach (`Story 1 subtask 2` is `blocked` on the real board) |

Nothing becomes `fake-only`: no id is dropped. No fake or helper loses its last user (`story_rig`, `board_seeds`,
`started_run`, `a_milestone_rig`, `MILESTONE_CLEAN`, `seed_story` all keep users in other batches), so step 7 deletes
nothing. The rows of `docs/project/engine-test-map/` naming this file keep their test ids, so no row changes.

---

### Task 1: `test_detach_run_service.py` runs the real code

**Files:**
- Modify (rewrite whole): `tests/modules/runs/application/services/test_detach_run_service.py`
- Read only: `tests/modules/runs/application/wired.py`, `tests/fakes/edges.py`, `tests/fakes/fake_detacher.py`,
  `tests/modules/runs/application/services/test_detach_board_service.py` (the precedent)

**Interfaces:**
- Consumes (all exist): `wired(cards=, uuids=, alive=)`, `Wired.run`, `Wired.statuses`, `Wired.posts`,
  `Wired.detach_runs()`, `Wired.card_runs()`, `Wired.card_preflights()`, `Wired.story_runs()`,
  `Wired.milestone_runs()`, `CardSeed`, `SPREAD_UUIDS`, `blocked_into_a_cycle`, `events`, `git` from
  `tests.modules.runs.application.wired`; `DATA`, `NOW`, `REPO`, `fresh_sandbox` from `tests.fakes.edges`;
  `FakeDetacher.spawns`, `.signals`, `.refusal`, `.pid` (4242).
- Produces: nothing other files use.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_detach_run_service.py > /tmp/before.txt`
Expected: `30 tests collected`.

- [ ] **Step 2: Check what the file may import**

Run: `uv run xarch where tests/modules/runs/application/services/test_detach_run_service.py`
Expected: integration tier; may import the runs module's `application/services/`, `application/logic/`, `domain/`,
`bootstrap/` and `tests/fakes/`, test code from `tests/modules/runs/` only.

- [ ] **Step 3: Replace the whole file with this content**

`tests/modules/runs/application/services/test_detach_run_service.py`:

```python
import asyncio
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import DATA, NOW, REPO, fresh_sandbox
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    blocked_into_a_cycle,
    events,
    git,
    wired,
)
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.report_text import ok_report
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import (
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    ClaimHeldError,
    DetachRefusedError,
    LeaseHeldError,
    MilestoneNotFoundError,
    ParentlessCardError,
    StoryBlockedError,
    StoryNotFoundError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run

PREFIX = "m3"
M = "M"
A, A1, A2 = "Story 1", "Story 1 subtask 1", "Story 1 subtask 2"
B, B1 = "Story 2", "Story 2 subtask 1"
C, D = "Story 3", "Story 4"
PID = 4242
"""The pid `FakeDetacher` gives a child."""
OTHER_RUN = "20260930T075900Z-0000beef"
REFUSED = PermissionError(13, "Permission denied")
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "isolation unavailable: bwrap not found; running direct",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 6.0,
    "checks": CHECK,
    "task_edits": EDITS,
}
RUNS = DATA / "unlit" / "runs"


def milestone_cards(*extra: CardSeed) -> list[CardSeed]:
    """`M` with `Story 1` (two chained subtasks) and `Story 2` (one subtask), then `extra`."""
    return [
        CardSeed(M),
        CardSeed(A, parent=M),
        CardSeed(A1, parent=A),
        CardSeed(A2, parent=A, blocked_by=[A1]),
        CardSeed(B, parent=M),
        CardSeed(B1, parent=B),
        *extra,
    ]


def a_board(*extra: CardSeed) -> Wired:
    """The program over `REPO` with `milestone_cards(*extra)` on its board, each card with its own short id, `PID`
    alive, the worktrees of the subtasks and of the integration held; `REPO` is located."""
    w = wired(cards=milestone_cards(*extra), uuids=SPREAD_UUIDS, alive={PID: True})
    w.fakes.commands.directories.update(
        str(worktree_for(REPO, branch)) for branch in (*(branch_of(w, title) for title in (A1, A2, B1)),
                                                       integration_branch(PREFIX))
    )
    w.app.ports.runs.records.locate(REPO)
    return w


def a_claimed_card() -> Wired:
    w = a_board()
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, (card_claim(w.ids[A1]),)) as token:
        records.hand_off(token)
    return w


def a_blocked_story() -> Wired:
    return a_board(CardSeed(C, parent=M, blocked_by=[A]), CardSeed(f"{C} subtask 1", parent=C))


def a_sibling_cycle() -> Wired:
    w = a_board(
        CardSeed(C, parent=M), CardSeed(f"{C} subtask 1", parent=C),
        CardSeed(D, parent=M, blocked_by=[C]), CardSeed(f"{D} subtask 1", parent=D),
    )
    blocked_into_a_cycle(w, C, D)
    return w


def branch_of(w: Wired, title: str) -> str:
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, "todo"))


def run_id(w: Wired, title: str) -> str:
    return mint_run_id(w.ids[title], NOW)


def log_of(run: str) -> Path:
    return RUNS / run / "run.log"


def report_of(run: str) -> Path:
    return RUNS / run / "report.json"


def handed(run: str) -> dict[str, Any]:
    return {"run_id": run, "pid": PID, "log": str(log_of(run)), "detached": True}


def stored(w: Wired, title: str) -> Run:
    run = w.run(run_id(w, title))
    assert run is not None
    return run


def holder(w: Wired, title: str) -> int | None:
    lease = w.app.ports.runs.records.live_lease(run_id(w, title))
    return lease.pid if lease else None


def released(w: Wired, title: str, claimed: str) -> bool:
    """Whether the lease of `title`'s run and the claim on `claimed` are free: a new hold of both is taken."""
    try:
        with w.app.ports.runs.records.hold(run_id(w, title), (card_claim(w.ids[claimed]),)):
            return True
    except (LeaseHeldError, ClaimHeldError):
        return False


def the_child(w: Wired) -> None:
    ((body, _log),) = w.fakes.detacher.spawns
    body()


def card_given(w: Wired, **overrides: Any) -> dict[str, Any]:
    return {"root": REPO, "branch_prefix": PREFIX, "base_branch": "main", "commands": ["true"], **overrides}


def detach_card(w: Wired, title: str = A1, **overrides: Any) -> dict[str, Any]:
    return w.detach_runs().card(w.ids.get(title, title), **card_given(w, **overrides))


def run_card(w: Wired, title: str = A1, **overrides: Any) -> dict[str, Any]:
    return w.card_runs().run(w.ids[title], **card_given(w, **overrides))


def detach_story(w: Wired, story: str = A, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    given.update(overrides)
    return w.detach_runs().story(w.ids.get(story, story), **given)


def run_story(w: Wired, story: str = A) -> dict[str, Any]:
    return asyncio.run(
        w.story_runs().run(w.ids[story], root=REPO, base_branch="main", branch_prefix=PREFIX, commands=["true"]),
    )


def milestone_given(**overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    given.update(overrides)
    return given


def detach_milestone(w: Wired, milestone: str | None = M, **overrides: Any) -> dict[str, Any]:
    return w.detach_runs().milestone(w.ids.get(milestone, milestone), **milestone_given(**overrides))


def run_milestone(w: Wired) -> dict[str, Any]:
    return w.milestone_runs().run(w.ids[M], **milestone_given())


def launched(w: Wired) -> list[Path]:
    return list(dict.fromkeys(launch.cwd for launch in w.agent.launches))


def worktrees(w: Wired, *titles: str) -> list[Path]:
    return [worktree_for(REPO, branch_of(w, title)) for title in titles]


def test_a_detached_card_run_records_holds_opens_hands_off_and_detaches_driving_nothing():
    w = a_board()
    before = w.statuses()

    payload = detach_card(w)

    run = stored(w, A1)
    assert (
        list(payload.items()), run.status, [story.card_id for story in run.stories],
        [[row.status for row in story.subtasks] for story in run.stories], log_of(run.id).read_text(encoding="utf-8"),
        [log for _body, log in w.fakes.detacher.spawns], w.fakes.detacher.signals, holder(w, A1),
        w.agent.launches, w.statuses(), w.posts()[A1],
    ) == (
        list(handed(run.id).items()), "started", [w.ids[A]], [["started"]], "", [log_of(run.id)], ["go"], PID,
        [], before, [],
    )


def test_the_detached_card_child_reports_the_foreground_payload_then_releases():
    answer = run_card(a_board())
    fresh_sandbox()
    w = a_board()
    detach_card(w)

    the_child(w)

    assert (
        report_of(run_id(w, A1)).read_text(encoding="utf-8"), launched(w), stored(w, A1).status, holder(w, A1),
        released(w, A1, A1),
    ) == (ok_report(answer) + "\n", worktrees(w, A1), "done", None, True)


@pytest.mark.parametrize("make, title, error", [
    pytest.param(a_board, M, ParentlessCardError, id="parentless"),
    pytest.param(a_claimed_card, A1, ClaimedError, id="claimed"),
    pytest.param(a_board, A, CardShapeError, id="a story"),
])
def test_a_card_preflight_refusal_opens_and_detaches_nothing(make, title, error):
    w = make()
    written = events(w)
    with pytest.raises(error) as expected:
        w.card_preflights().preflight(w.ids[title], **card_given(w))

    with pytest.raises(error) as caught:
        detach_card(w, title)

    assert (
        str(caught.value), w.run(run_id(w, title)), holder(w, title), log_of(run_id(w, title)).exists(),
        w.fakes.detacher.spawns, w.fakes.detacher.signals, events(w),
    ) == (str(expected.value), None, None, False, [], [], written)


def test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage():
    w = a_board()
    log_of(run_id(w, A1)).mkdir(parents=True)

    with pytest.raises(DetachRefusedError) as caught:
        detach_card(w)

    assert (
        caught.value.kind, stored(w, A1).status, released(w, A1, A1), w.fakes.detacher.spawns,
        w.fakes.detacher.signals,
    ) == ("IsADirectoryError", "started", True, [], [])


def test_a_failed_detach_releases_the_claims_and_lease():
    w = a_board()
    w.fakes.detacher.refusal = REFUSED

    with pytest.raises(DetachRefusedError) as caught:
        detach_card(w)

    assert (
        (caught.value.kind, caught.value.message), [log for _body, log in w.fakes.detacher.spawns],
        w.fakes.detacher.signals, stored(w, A1).status, released(w, A1, A1),
    ) == (
        ("PermissionError", "[Errno 13] Permission denied"), [log_of(run_id(w, A1))], [], "started", True,
    )


def test_every_run_argument_reaches_the_card_preflight():
    w = a_board()
    pre = w.card_preflights().preflight(w.ids[A1], **card_given(w, **EVERY_ARGUMENT))

    detach_card(w, **EVERY_ARGUMENT)

    recorded = stored(w, A1)
    assert (
        recorded.model_copy(update={"stories": []}), [story.card_id for story in recorded.stories],
        recorded.config.launcher, recorded.config.verify, recorded.config.harness_timeouts,
        recorded.config.max_limit_wait_hours, recorded.config.check, recorded.config.task_edits,
    ) == (pre.run_record, [pre.story.card_id], "bwrap", ["uv run pytest"], {"review": 900.0}, 6.0, CHECK, EDITS)


def detached(kind: str, **overrides: Any) -> Callable[[Wired], str]:
    """Detach a run of `kind` (`card` of `Story 1 subtask 1`, `story` of `Story 1`, `milestone` of `M`) with
    `overrides`, answering the title its run is minted from."""

    def detach(w: Wired) -> str:
        if kind == "card":
            detach_card(w, **overrides)
            return A1
        if kind == "story":
            detach_story(w, **overrides)
            return A
        detach_milestone(w, **overrides)
        return M

    return detach


@pytest.mark.parametrize("detach", [
    pytest.param(detached("card", max_limit_wait_hours=6.0), id="card"),
    pytest.param(detached("story", max_limit_wait_hours=6.0), id="story"),
    pytest.param(detached("milestone", max_limit_wait_hours=6.0), id="milestone"),
])
def test_a_detached_run_records_its_limit_wait_in_the_parent(detach):
    w = a_board()

    title = detach(w)

    assert stored(w, title).config.max_limit_wait_hours == 6.0


@pytest.mark.parametrize("detach", [
    pytest.param(detached("card", checks=CHECK), id="card"),
    pytest.param(detached("story", checks=CHECK), id="story"),
    pytest.param(detached("milestone", checks=CHECK), id="milestone"),
])
def test_a_detached_run_records_its_checker_in_the_parent(detach):
    w = a_board()

    title = detach(w)

    assert stored(w, title).config.check == CHECK


@pytest.mark.parametrize("detach", [
    pytest.param(detached("card", task_edits=EDITS), id="card"),
    pytest.param(detached("story", task_edits=EDITS), id="story"),
    pytest.param(detached("milestone", task_edits=EDITS), id="milestone"),
])
def test_a_detached_run_records_its_task_edits_in_the_parent(detach):
    w = a_board()

    title = detach(w)

    assert stored(w, title).config.task_edits == EDITS


@pytest.mark.parametrize("detach", [
    pytest.param(detached("card"), id="card"),
    pytest.param(detached("story"), id="story"),
    pytest.param(detached("milestone"), id="milestone"),
])
def test_a_detached_run_without_task_edits_records_no_task_edits_key(detach):
    w = a_board()

    title = detach(w)

    config = stored(w, title).config
    assert (config.task_edits, "task_edits" in config.model_dump(mode="json")) == (None, False)


def test_a_detached_story_run_records_the_plan_and_drives_nothing_here():
    w = a_board()
    before = w.statuses()

    payload = detach_story(w)

    run = stored(w, A)
    assert (
        list(payload.items()), run.status, run.milestone_id, run.config.story_id,
        [story.card_id for story in run.stories], [row.card_id for row in run.stories[0].subtasks],
        [log for _body, log in w.fakes.detacher.spawns], w.fakes.detacher.signals, holder(w, A), released(w, B, A1),
        w.agent.launches, w.statuses(),
    ) == (
        list(handed(run.id).items()), "started", w.ids[M], w.ids[A], [w.ids[A]], [w.ids[A1], w.ids[A2]],
        [log_of(run.id)], ["go"], PID, False, [], before,
    )


def test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate():
    report = run_story(a_board())
    fresh_sandbox()
    w = a_board()
    detach_story(w)

    the_child(w)

    assert (
        launched(w), report_of(run_id(w, A)).read_text(encoding="utf-8"), stored(w, A).status, holder(w, A),
        git(REPO, "branch", "--list", integration_branch(PREFIX)), "integrated" in report,
    ) == (worktrees(w, A1, A2), ok_report(report) + "\n", "done", None, "", False)


@pytest.mark.parametrize("make, story, error", [
    pytest.param(a_blocked_story, C, StoryBlockedError, id="blocked"),
    pytest.param(a_board, "no such story", StoryNotFoundError, id="unknown"),
])
def test_a_refused_detached_story_run_forks_nothing(make, story, error):
    w = make()
    written = events(w)

    with pytest.raises(error):
        detach_story(w, story)

    assert (
        RUNS.exists(), w.fakes.detacher.spawns, w.fakes.detacher.signals, events(w),
        sorted({len(bodies) for bodies in w.posts().values()}),
    ) == (False, [], [], written, [0])


def test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here():
    w = a_board()
    before = w.statuses()

    async def inside() -> dict[str, Any]:
        return detach_milestone(w)

    payload = asyncio.run(inside())

    run = stored(w, M)
    assert (
        list(payload.items()), run.status, [story.card_id for story in run.stories],
        [log for _body, log in w.fakes.detacher.spawns], w.fakes.detacher.signals, holder(w, M), released(w, A, B1),
        w.agent.launches, w.statuses(),
    ) == (
        list(handed(run.id).items()), "started", [w.ids[A], w.ids[B]], [log_of(run.id)], ["go"], PID, False, [],
        before,
    )


def test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it():
    answer = run_milestone(a_board())
    fresh_sandbox()
    w = a_board()
    detach_milestone(w)

    the_child(w)

    assert (
        launched(w)[:3], report_of(run_id(w, M)).read_text(encoding="utf-8"), stored(w, M).status, holder(w, M),
        integration_branch(PREFIX) in git(REPO, "branch", "--list", integration_branch(PREFIX)), answer["done"],
    ) == (worktrees(w, A1, A2, B1), ok_report(answer) + "\n", "done", None, True, True)


@pytest.mark.parametrize("make, milestone, overrides, error", [
    pytest.param(a_board, "no such milestone", {}, MilestoneNotFoundError, id="unknown"),
    pytest.param(a_sibling_cycle, M, {}, CensusOrderError, id="sibling-cycle"),
    pytest.param(a_board, M, {"max_concurrent": 0}, ValueError, id="bound-zero"),
    pytest.param(a_board, M, {"branch_prefix": None}, ValueError, id="missing-prefix"),
])
def test_a_refused_detached_milestone_run_forks_nothing(make, milestone, overrides, error):
    w = make()
    written = events(w)
    with pytest.raises(error) as expected:
        w.milestone_runs().run(w.ids.get(milestone, milestone), **milestone_given(**overrides))

    with pytest.raises(error) as caught:
        detach_milestone(w, milestone, **overrides)

    assert (
        type(caught.value), str(caught.value), RUNS.exists(), w.fakes.detacher.spawns, w.fakes.detacher.signals,
        events(w),
    ) == (type(expected.value), str(expected.value), False, [], [], written)
```

- [ ] **Step 4: Run it**

Run: `timeout 600 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_detach_run_service.py`
Expected: `30 passed`. The three `..._child_...` tests take seconds each (two real runs each); note the durations for
the commit body.

- [ ] **Step 5: See each test fail for the right reason, then put each expectation back**

Make each edit, run the named test with `-k`, read the failure, revert the edit (`git diff` must show only Step 3's
rewrite afterwards):
- `test_a_card_preflight_refusal_opens_and_detaches_nothing`: change the `claimed` row's error to `CardShapeError`.
  Expected: the row fails with `ClaimedError` raised (the real claim was reached). Change the `a story` row to
  `ParentlessCardError`: fails with `CardShapeError`.
- `test_a_refused_detached_story_run_forks_nothing`: change the `blocked` row to `StoryNotFoundError`; fails with
  `StoryBlockedError`.
- `test_a_refused_detached_milestone_run_forks_nothing`: change `sibling-cycle` to `MilestoneNotFoundError`; fails
  with `CensusOrderError`.
- `test_a_run_log_that_cannot_be_opened_releases_through_the_recorded_stage`: expect `"NotADirectoryError"`; the diff
  shows `IsADirectoryError`.
- `test_a_failed_detach_releases_the_claims_and_lease`: expect `released(...)` `False`; the diff shows `True`.
- `test_a_detached_card_run_records_holds_opens_hands_off_and_detaches_driving_nothing`: expect `holder` `None`; the
  diff shows `4242`.
- `test_the_detached_card_child_reports_the_foreground_payload_then_releases`: expect `"started"` for the status; the
  diff shows `"done"`.
- `test_every_run_argument_reaches_the_card_preflight`: expect `"direct"` for the launcher; the diff shows `"bwrap"`.
- each of the four parametrized record tests: expect `7.0`, `None`, `None`, `(None, True)` in turn; each row fails
  showing the recorded value.
- `test_a_detached_story_run_records_the_plan_and_drives_nothing_here`: expect `released(w, B, A1)` `True`; diff
  shows `False` (the story run holds `Story 1 subtask 1`'s claim).
- `test_the_detached_story_child_drives_only_the_story_and_reports_no_integrate`: add `B1` to `worktrees(w, A1, A2)`;
  fails showing only the two `Story 1` worktrees.
- `test_a_detached_milestone_run_records_and_leases_the_plan_and_drives_nothing_here`: expect `"done"`; diff shows
  `"started"`.
- `test_the_detached_milestone_child_drives_the_recorded_plan_and_reports_it`: expect status `"started"`; diff shows
  `"done"`.

- [ ] **Step 6: Check the ids and the architecture tests**

Run:
```bash
uv run pytest --collect-only -q tests/modules/runs/application/services/test_detach_run_service.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
timeout 600 uv run pytest -q tests/architecture
```
Expected: the diff shows only the `collected in ...s` timing line; `tests/architecture` all pass.

- [ ] **Step 7: Confirm nothing is left to delete**

Run: `for s in story_rig board_seeds started_run a_milestone_rig MILESTONE_CLEAN seed_story; do echo "$s: $(grep -rlw $s tests --include=*.py | wc -l)"; done`
Expected: every count above 1 (each keeps users in other batches); nothing is deleted.

- [ ] **Step 8: Gates**

Run: `timeout 1200 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (`OK: no violations` from `xarch`).

- [ ] **Step 9: Commit**

Fill the three timings from Step 4 into the `Time:` paragraph, then:

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(runs): detach_run_service runs the real code" -m "The board is cards seeded through the real board CLI with their own short ids (SPREAD_UUIDS): M with Story 1 (two chained subtasks) and Story 2 (one subtask), the repository real git in the sandbox, the store real SQLite, the log and report real files of the harness under DATA's runs folder, and the child the body FakeDetacher keeps. The journal of the fake records and detacher became real reads: the run, story and subtask rows the store holds, the lease's holder pid, a new hold of the lease and the claim (released or not), the log file, FakeDetacher's spawns and signals, and the agent's launches. A refused log open is a run.log that is a directory (IsADirectoryError from harness); a refused detach is FakeDetacher.refusal. A claimed card is a claim another run holds and handed off in the real store. Refusals are compared with what the real card preflight, or a foreground milestone run, raises on the same board; the children's reports with ok_report of a foreground run of the same board in a fresh sandbox. The story test no longer reads the refresh_repository call or compares the hold call with a foreground one: neither is observable without a fake of own code; it reads the run, its plan and its lease instead. The board's statuses are compared with those read before the detach, as the real board shows a blocked subtask blocked." -m "Time: the milestone child takes about 13 s, the story child about 10 s, the card child about 5 s (two real runs each: a foreground run and the detached one); most of it is SQLite commits and real git on the disk-backed temp folder. The file averages over 150 ms." -m "Dropped: none."
```

## Self-review

- Card coverage: one file, recipe steps 1 to 9 each have a step (1: Step 1; 2: the map table and Step 2; 3: Step 3;
  4: Step 5; 5: Step 3 and the map; 6: the map, no case dropped; 7: Step 7; 8: Steps 4 and 6; 9: Steps 8 and 9).
- The Step 3 content was run against this checkout's code before this plan was written: 30 passed, the ids unchanged,
  `ruff` and `xarch check --strict` clean, `tests/architecture` 147 passed.
- No `wired.py` keyword and no edge knob is needed.
