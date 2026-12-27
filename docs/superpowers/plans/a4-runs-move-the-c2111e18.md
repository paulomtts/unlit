STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# A4 runs: move the milestone waits out of `BoardRunService`: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the per-milestone work of a board run (blocker re-read, wait for an adopted run, dispatch of one
milestone, the counter of running milestones) out of `BoardRunService` into a new `BoardMilestoneService` that
`BoardRunService` is given, with no behaviour change.

**Architecture:** A cut and paste. `board_milestone_service.py` receives the type aliases `MilestoneRun` and `Pause`,
the constants `BLOCKER_POLL_SECONDS`, `LANDED`, `UNREADABLE_POLLS`, `ENDED`, the bodies of `_landed`, `_adopted`,
`_dispatch` (now public methods `landed`, `adopted`, `dispatch` of `BoardMilestoneService`) and the class `_Running`
(now `Running`). `board_run_service.py` imports them back (re-exporting the ones it does not use with the redundant
`X as X` alias) and calls the new service from `_board`. `bootstrap/app.py`, `wired.py` and `recording()` in
`test_board_run_service.py` build the new service and pass it in.

**Tech Stack:** Python 3.13, asyncio, pytest (integration tier, real code wired by
`tests/modules/runs/application/wired.py`), ruff, xarch.

**Spec:** `docs/superpowers/specs/a4-runs-move-the-c2111e18.md` (copied verbatim below).

---

## The spec (verbatim)

### A4 runs: move the milestone waits out of `BoardRunService`: design

Card `c2111e18` (Milestone 1, Story A "the board loop"). Plan: task A4 of
`docs/superpowers/plans/2026-12-26-live-board.md`, "Task A4" (plan lines 100-108) and "Global constraints" (plan
lines 19-35). Parent spec: `docs/superpowers/specs/2026-12-26-live-board-design.md`, called **LB** below. Neither file
is in this checkout's tree: they live only on the local branch `docs/live-board-spec`; read them with
`git show docs/live-board-spec:<path>`.

#### 1. Goal

A pure move with **no behaviour change**. The per-milestone work of a board run (the blocker re-read, the wait for an
adopted milestone's run, the dispatch of one milestone, and the counter of milestones inside their own run) moves out of
`BoardRunService` into a new service, `BoardMilestoneService`, that `BoardRunService` is given. The next card (A5,
`LiveBoardService(preflight, milestones: BoardMilestoneService, pause)`, plan line 112) reuses the same service, which
is the reason for the move.

Every observable answer of `BoardRunService.run` and `BoardRunService.engine` stays byte for byte what it is today, for
every input; the docstring of `engine` keeps its contract (only a name that moved may be reworded, see 3.3).

#### 2. Inherited constraints

- LB §2 (lines 15-30) and §3 (lines 32-66) describe the live engine the move prepares; this card implements **none**
  of it. The plan's task A4 states "no behaviour change" (plan line 104).
- LB §6 decision 4 (line 109): the fixed engine stays, and no existing test is weakened.
- Plan "Global constraints" (lines 19-35):
  - gates green after the card: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`;
  - at most about 300 lines of code and tests and about ten files;
  - `uv run xarch where <path>` before creating a file; fix what `xarch check` reports by its `fix:` line; never
    loosen the profile, a guard, a gate or an existing test; when a guard still refuses, stop and escalate;
  - no `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only;
  - tests run real code wired by `bootstrap/`; only edges are faked; no wall-clock wait: a pause is the injected
    `Pause`, scripted as in `test_board_run_service.py`;
  - "A task that changes a constructor also changes `tests/modules/runs/application/wired.py` ... and
    `test_board_run_service.py` (near line 143) builds `BoardRunService` directly" (plan lines 30-32);
  - temporary files only through `tmp_path` or `tempfile`; `tests/recordings/` never edited.
- Plan task A4 (lines 102-108): "The constants stay importable from `board_run_service`. If `xarch check --strict`
  reports the new file as reached by no test, add
  `TS/services/test_board_milestone_service.py::test_a_milestone_that_raises_is_an_escalated_entry`."
- Card STEP LIMIT RULE: in implement and review steps run only the tests named in section 5, `uv run ruff check` and
  `uv run xarch check --strict`; the verify step runs the whole gate.

#### 3. What must be true after the card

##### 3.1 The new service

`unlit/modules/runs/application/services/board_milestone_service.py` (`xarch where`: `application/services/` of module
`runs`; may import its module's `application/services/`, `application/logic/`, `domain/`, `application/ports/`,
`contract/`, `kernel/`, `kernel/logic/`; no libraries; tested by the integration tier at
`tests/modules/runs/application/services/test_board_milestone_service.py`).

It holds, moved **as they are** from `board_run_service.py` (same bodies, same exceptions caught, same entry dicts,
same awaits on `asyncio.to_thread`):

| Today in `board_run_service.py` | After the card |
|---|---|
| `MilestoneRun`, `Pause` (type aliases, l.15-20) | defined in `board_milestone_service.py`, with their docstrings |
| `BLOCKER_POLL_SECONDS`, `LANDED`, `UNREADABLE_POLLS`, `ENDED` (l.22-32) | defined in `board_milestone_service.py`, same values and docstrings |
| `BoardRunService._landed(milestone_id, root)` (l.219-226) | `BoardMilestoneService.landed(milestone_id, root) -> bool` (async) |
| `BoardRunService._adopted(milestone_id, run_id, root)` (l.228-252) | `BoardMilestoneService.adopted(milestone_id, run_id, root) -> dict[str, Any]` (async) |
| `BoardRunService._dispatch(pre, card, given, slots)` (l.254-268) | `BoardMilestoneService.dispatch(pre, card, given, slots) -> dict[str, Any]` (async) |
| class `_Running` (l.271-290) | public class `Running`, same members (`count`, `ended()`, `until_one_ends(pause)`) |

Constructor: `BoardMilestoneService(milestones: MilestoneRun, statuses: MilestoneStatuses, pause: Pause)`. Construction
does nothing. The class docstring and each public method's docstring state its contract (what a caller can rely on),
taken from the matching sentences of today's `engine` docstring:

- `landed`: true only when the card on the board of `root` is `done` or `merged` and the newest run, if any, is
  `done`; an `Exception` from either read answers false and is not raised.
- `adopted`: waits through `pause(BLOCKER_POLL_SECONDS)` while `statuses.run_is_live(run_id, root)` is true; a read
  that raises counts as live, `UNREADABLE_POLLS` such reads in a row answer `{"milestone_id", "status": "escalated",
  "adopted": True, "error": "<type name>: <message>"}`; once not live, `{"milestone_id", "status", "adopted": True}`
  with `done` when the run is `done` and the card is `done` or `merged`, else the run's status when in `ENDED`, else
  `escalated`.
- `dispatch`: awaits `milestones` with the card id, `root=pre.root`, `base_branch=pre.bases[card.id]`,
  `branch_prefix=pre.prefixes[card.id]`, `slots` and every key of `given`; answers `{"milestone_id", "status":
  milestone_status(report), **report}`; an `Exception` (a missing base or prefix included) answers `{"milestone_id",
  "status": "escalated", "error": "<type name>: <message>"}`; a `BaseException` that is not an `Exception`
  propagates.
- `Running`: how many milestones of one board run are inside their own run, and a wait for the next of them to end.

##### 3.2 `BoardRunService` after the move

- Constructor: `BoardRunService(preflight: BoardPreflightService, milestones: BoardMilestoneService, graph:
  GraphRunner, pause: Pause)`. The `statuses` argument and the raw `MilestoneRun` leave it: they belong to
  `BoardMilestoneService`. `pause` stays, because the blocker wait in `_board` (`running.until_one_ends(
  self._pause(BLOCKER_POLL_SECONDS))`) stays in `BoardRunService`; this matches A5's `LiveBoardService(preflight,
  milestones, pause)`.
- `run` and `engine` keep their signatures and answers.
- `_board` keeps its graph building, its `node`/`work` closures and its nested `adopted` wrapper (which counts
  `running` and records the entry); they call `self._milestones.landed`, `self._milestones.adopted`,
  `self._milestones.dispatch` and build a `Running()` from the new module. Nothing else of `_board` changes.
- `BLOCKER_POLL_SECONDS`, `LANDED`, `UNREADABLE_POLLS`, `ENDED`, `MilestoneRun` and `Pause` stay importable from
  `unlit.modules.runs.application.services.board_run_service` (the same objects, imported from the new module). Tests
  import `BLOCKER_POLL_SECONDS`, `UNREADABLE_POLLS`, `BoardRunService`, `Pause` from there (`test_board_run_service.py`
  l.30-35) and `wired.py` l.35 imports `BoardRunService, Pause`; those imports do not change. A name `board_run_service`
  itself does not use is re-exported in a form `ruff check` accepts without a `noqa`: the redundant alias
  `from ... import UNREADABLE_POLLS as UNREADABLE_POLLS`, the form the repo already uses
  (`unlit/modules/profile/domain/published.py:5`). If `xarch check --strict` refuses that form, follow its `fix:`
  line; never loosen a guard.
- The new module never imports `board_run_service` (no import cycle).

##### 3.3 Docstrings

`BoardRunService`'s class docstring and `engine`'s docstring keep every rule they state today. Where they say "re-read
through `MilestoneStatuses`" / "through `statuses`" / "awaited through `milestones`", they may say instead that it goes
through the `BoardMilestoneService` it is given, and that service's statuses and milestone run; no rule is added,
dropped or changed.

##### 3.4 Wiring

- `unlit/bootstrap/app.py` (import l.126, construction l.819): build
  `BoardMilestoneService(milestones.run_async, ports.statuses, asyncio.sleep)` and pass it to
  `BoardRunService(board_preflights, <that service>, ports.graph, asyncio.sleep)`.
- `tests/modules/runs/application/wired.py` `Wired.board_runs(statuses=None, pause=None)` (l.308-314) keeps its
  signature and docstring meaning: it builds `BoardMilestoneService(self.milestone_runs().run_async, statuses or
  self.app.ports.runs.statuses, pause or endless)` and passes it with the same `pause or endless` to
  `BoardRunService`. No new `Wired` builder (so `test_wired.py`'s builder map stays as it is).
- `tests/modules/runs/application/services/test_board_run_service.py` `recording()` (l.122-146): only its final
  `BoardRunService(...)` call changes, to wrap its local `milestones` callable, `statuses or
  w.app.ports.runs.statuses` and `pause or endless` in a `BoardMilestoneService`, then pass that, the graph and
  `pause or endless` to `BoardRunService`. No assertion, row id, helper or other test in the file changes.
- Unchanged: `controller.py` and `detach_board_service.py` (they hold a `BoardRunService` and call `run`/`engine`
  only), `test_wired.py`.

#### 4. Error paths

There is no new error path: each one listed in today's `engine` docstring (a milestone that raises, a missing base or
prefix, a re-read that raises, `UNREADABLE_POLLS` unreadable reads of an adopted run, a `BaseException` that cancels
the board) keeps its exact entry and propagation, now produced inside `BoardMilestoneService`. A `BaseException` from
`dispatch` or `adopted` still propagates out of `BoardRunService.engine` through the graph runner, with no answer.

#### 5. Tests

**The proof of no behaviour change** is that every existing test stays green with no assertion change:

- `tests/modules/runs/application/services/test_board_run_service.py`, all ids (integration tier: it drives
  `BoardRunService` as `bootstrap/` wires it, with real git, disk and SQLite, faking only edges). The only edit is the
  construction inside `recording()` (3.4). This is the existing test the card's CARRY RULE names: a changed
  constructor, not a changed expectation.
- `tests/modules/runs/application/services/test_detach_board_service.py`, all ids, unedited (integration tier: it
  reaches `BoardRunService` through `Wired.board_runs`/`detach_boards`).
- `tests/modules/runs/application/test_wired.py`, unedited (it checks `board_runs` still builds a `BoardRunService`).

**The new test file, expected to be needed.** Every service of `runs/application/services/` except `control_service`
has its own test file, and `xarch where` names `test_board_milestone_service.py` as the new file's test, so
`xarch check --strict` most likely reports the new module as reached by no test. If it does, create
`tests/modules/runs/application/services/test_board_milestone_service.py` (integration tier, per `xarch where`: it
drives the service built over `App.ports.runs.statuses` of a `wired(...)` board, faking only edges) with one
Given/When/Then table, an `id` per row:

`test_a_milestone_that_raises_is_an_escalated_entry` — Given a board of one open milestone and its real
`BoardPreflight` (as `test_board_run_service.py`'s `a_board`/`preflight` helpers build them, or the same calls inline),
and a `BoardMilestoneService` whose milestone run is a test-local async callable, When `dispatch(pre, card, {}, 
asyncio.Semaphore(1))` is awaited (through `asyncio.run`), Then the entry is exactly the escalated entry:

| id | given | then |
|---|---|---|
| `a_milestone_run_that_raises_is_escalated_with_its_type_and_message` | the callable raises `RuntimeError("boom")` | `{"milestone_id": <id>, "status": "escalated", "error": "RuntimeError: boom"}` |
| `a_milestone_without_a_base_is_escalated_without_being_run` | `pre` with that milestone's base removed (`dataclasses.replace(pre, bases={})`), callable never called | `{"milestone_id": <id>, "status": "escalated", "error": "KeyError: '<id>'"}` and the callable recorded no call |

If `xarch check --strict` does not report the file, the test file is not created (plan line 107).

Steps run: `uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py
tests/modules/runs/application/services/test_detach_board_service.py` (plus the new file if created), `uv run ruff
check`, `uv run xarch check --strict`.

#### 6. Size

About 240 lines moved (cut and pasted, counted twice by a diff), plus about 30 of wiring and up to about 45 of the new
test: within the 300-line rule. Files: 1 created, 4 modified, at most 1 test file created.

#### 7. Out of scope

- Any behaviour change, including tidying the moved code (renames beyond `_landed`→`landed`, `_adopted`→`adopted`,
  `_dispatch`→`dispatch`, `_Running`→`Running`; new parameters; new logging).
- The live loop and `LiveBoardService` (A5, A6, A7); `board_plan_diff` (A1); `reread` (A2, A3).
- `BoardRunService.engine` taking `branch_prefix_of` (A8); the dispatch-race `ClaimedError` adoption in `dispatch`
  (A7).
- `docs/project/engine-deviations.md`: no deviation, so no section.
- Release, tag, version bump, reinstall, push.

---

## Global Constraints

- Gates green after the card: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- STEP LIMIT: in implement and review steps run only `uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py tests/modules/runs/application/test_wired.py` (plus `tests/modules/runs/application/services/test_board_milestone_service.py` once created), `uv run ruff check` and `uv run xarch check --strict`; the verify step runs the whole gate.
- At most about 300 lines of code and tests and about ten files.
- `uv run xarch where <path>` before creating a file; fix what `xarch check` reports by its `fix:` line; never loosen the profile, a guard, a gate or an existing test; when a guard still refuses, stop and escalate.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- Tests run real code wired by `bootstrap/`; only edges are faked; no wall-clock wait: a pause is the injected `Pause`.
- A changed constructor also changes `tests/modules/runs/application/wired.py` and `recording()` in `test_board_run_service.py`.
- Temporary files only through `tmp_path` or `tempfile`; `tests/recordings/` never edited.
- No behaviour change: every assertion of `test_board_run_service.py`, `test_detach_board_service.py` and `test_wired.py` stays as it is.
- The constants stay importable from `board_run_service`; the new module never imports `board_run_service`.
- Renames are only `_landed`→`landed`, `_adopted`→`adopted`, `_dispatch`→`dispatch`, `_Running`→`Running`.

## Review Focus

The card is a pure move, so the risks are places where the move could change behaviour silently. Each one is already
pinned by an existing test, named below; the new test of Task 2 pins the escalated entry of `dispatch` directly.

1. A `BaseException` (not an `Exception`) from a milestone must still cancel the board and propagate with no answer;
   `dispatch` must keep `except Exception`, never widen it. Pinned by
   `test_a_base_exception_from_one_milestone_ends_the_board_and_propagates`.
2. `UNREADABLE_POLLS` reads in a row that raise must still end an adopted wait with the escalated `adopted` entry, and a
   readable read in between must still reset the count. Pinned by
   `test_an_adopted_run_that_cannot_be_read_ends_the_wait_after_a_bounded_number_of_reads` and the test after it.
3. A blocker re-read that raises must still answer "not landed", not raise. Pinned by
   `test_a_re_read_that_raises_counts_as_not_landed`.
4. The pause `BoardRunService` uses in `_board` and the pause `BoardMilestoneService` uses in `adopted` must both be the
   injected one (a test that scripts `pause` counts every pause). Pinned by the scripted-pause tests that pass `pause`
   to `recording()` / `w.board_runs(pause=...)`, which now hand the same pause to both services.
5. A missing base or prefix must still be an escalated entry naming `KeyError`, and the milestone run must not be
   called. Pinned by Task 2's row `a_milestone_without_a_base_is_escalated_without_being_run`.

---

## File Structure

- Create: `unlit/modules/runs/application/services/board_milestone_service.py` — the per-milestone work of a board run
  (`MilestoneRun`, `Pause`, the four constants, `BoardMilestoneService`, `Running`).
- Modify: `unlit/modules/runs/application/services/board_run_service.py` — keeps the board graph; delegates
  per-milestone work; re-exports the moved names.
- Modify: `unlit/bootstrap/app.py:126` (import) and `:819` (construction).
- Modify: `tests/modules/runs/application/wired.py:35` (import) and `:308-314` (`board_runs`).
- Modify: `tests/modules/runs/application/services/test_board_run_service.py:143-146` (end of `recording()`) and its
  imports (one new import line).
- Create (Task 2, expected): `tests/modules/runs/application/services/test_board_milestone_service.py`.

A probe during planning confirmed that `uv run xarch check --strict` reports a new, unreached file of
`runs/application/services/` as `weak: ... a file of services/ of modules/runs that no integration test reaches
(guards.dead-code.untested)`, with `fix: write its integration test in tests/modules/runs/application/services/`. That
probe file was imported by nothing; once `board_run_service.py` imports the new module the report may or may not
persist, so Task 1 ends by running the check and Task 2 is done only when it reports.

---

### Task 1: Move the milestone waits into `BoardMilestoneService`

**Files:**
- Create: `unlit/modules/runs/application/services/board_milestone_service.py`
- Modify: `unlit/modules/runs/application/services/board_run_service.py` (whole file)
- Modify: `unlit/bootstrap/app.py:125-126`, `unlit/bootstrap/app.py:819`
- Modify: `tests/modules/runs/application/wired.py:35`, `tests/modules/runs/application/wired.py:308-314`
- Modify: `tests/modules/runs/application/services/test_board_run_service.py:30-35` (imports), `:143-146`
- Test (unchanged assertions): `tests/modules/runs/application/services/test_board_run_service.py`,
  `tests/modules/runs/application/services/test_detach_board_service.py`, `tests/modules/runs/application/test_wired.py`

**Interfaces:**
- Consumes: `MilestoneStatuses` (`card_status(milestone_id, root)`, `latest_run_status(milestone_id, root)`,
  `run_is_live(run_id, root)`, `run_status(run_id, root)`), `BoardPreflight`, `CardNode`, `milestone_status(report)`,
  `canonical_status(status)` — all as `board_run_service.py` uses them today.
- Produces:
  - `board_milestone_service.MilestoneRun = Callable[..., Awaitable[dict[str, Any]]]`
  - `board_milestone_service.Pause = Callable[[float], Awaitable[None]]`
  - `board_milestone_service.BLOCKER_POLL_SECONDS: float = 60.0`, `LANDED = frozenset({"done", "merged"})`,
    `UNREADABLE_POLLS = 3`, `ENDED = frozenset({"escalated", "stopped", "canceled"})`
  - `class BoardMilestoneService(milestones: MilestoneRun, statuses: MilestoneStatuses, pause: Pause)` with
    `async landed(milestone_id: str, root: Path) -> bool`,
    `async adopted(milestone_id: str, run_id: str, root: Path) -> dict[str, Any]`,
    `async dispatch(pre: BoardPreflight, card: CardNode, given: dict[str, Any], slots: asyncio.Semaphore) -> dict[str, Any]`
  - `class Running()` with `count: int`, `ended() -> None`, `async until_one_ends(pause: Awaitable[None]) -> None`
  - `class BoardRunService(preflight: BoardPreflightService, milestones: BoardMilestoneService, graph: GraphRunner, pause: Pause)`;
    `run(...)` and `engine(...)` unchanged.

This task is a move, not new behaviour: its proof is that the existing tests, which already pin every behaviour of the
moved code, stay green with no assertion changed. There is no new failing test to write first; instead Step 1 records
the green baseline, and Step 6 shows the same tests green after the move.

- [ ] **Step 1: Record the green baseline**

Run:
```bash
uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py tests/modules/runs/application/test_wired.py
```
Expected: all pass. Note the number of passed tests; Step 6 must show the same number.

- [ ] **Step 2: Check where the new file belongs**

Run: `uv run xarch where unlit/modules/runs/application/services/board_milestone_service.py`
Expected: `part: application/services/ in module 'runs'`, `libraries: none`, `tested by: integration tier:
tests/modules/runs/application/services/test_board_milestone_service.py`.

- [ ] **Step 3: Create `board_milestone_service.py`**

Create `unlit/modules/runs/application/services/board_milestone_service.py` with exactly this content (the aliases,
constants and bodies are copied unchanged from `board_run_service.py` lines 15-32, 219-268 and 271-290; only
`self._statuses`, `self._pause`, `self._milestones` now belong to this class, and the four names lost their leading
underscore):

```python
import asyncio
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from unlit.kernel.logic.canceled import canonical_status
from unlit.modules.runs.application.logic.milestone_status import milestone_status
from unlit.modules.runs.application.ports.milestone_statuses import MilestoneStatuses
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

MilestoneRun = Callable[..., Awaitable[dict[str, Any]]]
"""Runs one fresh milestone in the caller's event loop and answers its report, awaited with the keyword arguments of
`MilestoneRunService.run_async` (`slots` included); production passes that very method."""

Pause = Callable[[float], Awaitable[None]]
"""Waits about the given number of seconds; cancelling it ends the wait. Production passes `asyncio.sleep`."""

BLOCKER_POLL_SECONDS = 60.0
"""How long a milestone waits between two re-reads of a blocker that did not end `done` in the board run."""

LANDED = frozenset({"done", "merged"})
"""The card statuses of a milestone that a re-read counts as landed."""

UNREADABLE_POLLS = 3
"""How many reads in a row of an adopted milestone's run may raise before the board stops waiting for that run."""

ENDED = frozenset({"escalated", "stopped", "canceled"})
"""The run statuses an adopted milestone's entry keeps as they are; any other status that is not `done` is `escalated`."""


class BoardMilestoneService:
    """The work of one milestone of a board run: the re-read of a blocker, the wait for a milestone's run that lives in
    another process, and the run of one fresh milestone through `milestones`. The board and the records are read only
    through `statuses`, and every wait is `pause`. Construction does nothing."""

    def __init__(self, milestones: MilestoneRun, statuses: MilestoneStatuses, pause: Pause) -> None:
        self._milestones = milestones
        self._statuses = statuses
        self._pause = pause

    async def landed(self, milestone_id: str, root: Path) -> bool:
        """Whether the milestone landed: true only when its card on the board of `root` is `done` or `merged` and its
        newest run, if there is one, is `done`. A read that raises an `Exception` answers false and is not raised."""
        try:
            card = await asyncio.to_thread(self._statuses.card_status, milestone_id, root)
            if card not in LANDED:
                return False
            return await asyncio.to_thread(self._statuses.latest_run_status, milestone_id, root) in (None, "done")
        except Exception:
            return False

    async def adopted(self, milestone_id: str, run_id: str, root: Path) -> dict[str, Any]:
        """Wait for the run `run_id` of the milestone, live in another process, and answer the milestone's entry.

        While `statuses.run_is_live` of that run is true it waits `pause(BLOCKER_POLL_SECONDS)` and reads again; no
        other run of the milestone is read. A read that raises an `Exception` counts as live for that read, but
        `UNREADABLE_POLLS` such reads in a row answer `{"milestone_id", "status": "escalated", "adopted": True,
        "error": "<type name>: <message>"}` of the last. Once the run is not live the entry is `{"milestone_id",
        "status", "adopted": True}`: `done` when `statuses.run_status` of that run is `done` and the milestone's card is
        `done` or `merged`, else that run's status when it is one of `ENDED`, else `escalated`, a read that raises
        included.
        """
        unreadable = 0
        while True:
            try:
                live = await asyncio.to_thread(self._statuses.run_is_live, run_id, root)
                unreadable = 0
            except Exception as error:
                unreadable += 1
                if unreadable >= UNREADABLE_POLLS:
                    return {
                        "milestone_id": milestone_id, "status": "escalated", "adopted": True,
                        "error": f"{type(error).__name__}: {error}",
                    }
                live = True
            if not live:
                break
            await self._pause(BLOCKER_POLL_SECONDS)
        try:
            status = canonical_status(await asyncio.to_thread(self._statuses.run_status, run_id, root))
            card = await asyncio.to_thread(self._statuses.card_status, milestone_id, root) if status == "done" else None
        except Exception:
            status, card = None, None
        if card in LANDED:
            return {"milestone_id": milestone_id, "status": "done", "adopted": True}
        return {"milestone_id": milestone_id, "status": status if status in ENDED else "escalated", "adopted": True}

    async def dispatch(
        self, pre: BoardPreflight, card: CardNode, given: dict[str, Any], slots: asyncio.Semaphore,
    ) -> dict[str, Any]:
        """Run the milestone `card` through `milestones` and answer its entry.

        `milestones` is awaited with the card id, `root=pre.root`, `base_branch=pre.bases[card.id]`,
        `branch_prefix=pre.prefixes[card.id]`, `slots` and every key of `given`; the entry is `{"milestone_id",
        "status": milestone_status(report), **report}`. An `Exception`, a missing base or prefix included, answers
        `{"milestone_id", "status": "escalated", "error": "<type name>: <message>"}`; a `BaseException` that is not an
        `Exception` propagates.
        """
        try:
            report = await self._milestones(
                card.id,
                root=pre.root,
                base_branch=pre.bases[card.id],
                branch_prefix=pre.prefixes[card.id],
                slots=slots,
                **given,
            )
        except Exception as error:
            return {"milestone_id": card.id, "status": "escalated", "error": f"{type(error).__name__}: {error}"}
        return {"milestone_id": card.id, "status": milestone_status(report), **report}


class Running:
    """How many milestones of one board run are inside their own run, and a wait for the next of them to end."""

    def __init__(self) -> None:
        self.count = 0
        self._ended = asyncio.Event()

    def ended(self) -> None:
        self.count -= 1
        self._ended.set()
        self._ended = asyncio.Event()

    async def until_one_ends(self, pause: Awaitable[None]) -> None:
        waits = [asyncio.ensure_future(pause), asyncio.ensure_future(self._ended.wait())]
        try:
            await asyncio.wait(waits, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for each in waits:
                each.cancel()
            await asyncio.gather(*waits, return_exceptions=True)
```

If `ruff check` (ANN201) asks for return annotations on `Running.ended` or `Running.until_one_ends`, they are already
there (`-> None`); nothing else is public without one.

- [ ] **Step 4: Rewrite `board_run_service.py` to delegate**

Replace the whole content of `unlit/modules/runs/application/services/board_run_service.py` with exactly this. Compared
with today: the imports change; the type aliases and constants are imported from the new module (the four this file
does not use re-exported with the redundant alias); the constructor takes `milestones: BoardMilestoneService` and no
`statuses`; three docstring phrases about `statuses`/`milestones` now name the `BoardMilestoneService` (spec 3.3, no rule
added, dropped or changed); `_board` builds `Running()` and calls `self._milestones.landed/adopted/dispatch`; the
methods `_landed`, `_adopted`, `_dispatch` and the class `_Running` are gone. `run` and the code of `engine` are
unchanged.

```python
import asyncio
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.ports.graph_runner import GraphNode, GraphRunner
from unlit.modules.runs.application.services.board_milestone_service import (
    BLOCKER_POLL_SECONDS,
    BoardMilestoneService,
    Pause,
    Running,
)
from unlit.modules.runs.application.services.board_milestone_service import ENDED as ENDED
from unlit.modules.runs.application.services.board_milestone_service import LANDED as LANDED
from unlit.modules.runs.application.services.board_milestone_service import UNREADABLE_POLLS as UNREADABLE_POLLS
from unlit.modules.runs.application.services.board_milestone_service import MilestoneRun as MilestoneRun
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.models import CheckConfig, Launcher
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode


class BoardRunService:
    """One run of every open milestone on the board: the board preflight, then each open milestone run through
    `milestones`, the `BoardMilestoneService` it is given, as one node of a graph run by `GraphRunner`, all their lanes
    sharing one slot budget. A blocker that did not end `done` in the board run is re-read through that service's
    `MilestoneStatuses`, waiting with `pause` between re-reads, and a milestone the preflight adopted is waited for the
    same way instead of being run. A board run has no run row of its own: each milestone keeps its own. Construction
    does nothing."""

    def __init__(
        self,
        preflight: BoardPreflightService,
        milestones: BoardMilestoneService,
        graph: GraphRunner,
        pause: Pause,
    ) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._graph = graph
        self._pause = pause

    def run(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
        """Run every open milestone of the board of the repository at `root`, and answer the board's payload.

        The board preflight runs first with `root`, `base_branch`, `branch_prefix_of` and `max_concurrent`; its
        refusals propagate unchanged and no milestone starts. Then it answers what `engine` answers for that preflight
        and the run arguments.
        """
        pre = self._preflight.preflight(
            root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent,
        )
        return self.engine(
            pre,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )

    def engine(
        self,
        pre: BoardPreflight,
        *,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
        """Run the open milestones `pre` approved, and answer `{"ok", "board": True, "levels", "milestones"}`.

        No prefix or base is derived, no claim is checked and `pre` is not changed; the board and the records are read
        only through `statuses`, the statuses of the `BoardMilestoneService` it is given, as below. With no open
        milestone it answers `ok` true and no milestones, and starts no event loop. Otherwise one event loop runs one
        node per open milestone, in `pre.milestones` order, under one `asyncio.Semaphore(pre.max_concurrent)` that
        every milestone's lanes share. A milestone starts once every open milestone of its `blocked_by` has ended; a
        blocker that is not open, or that ended `done`, is satisfied and is never re-read.

        A blocker that did not end `done` may have been resumed by another process since, so it is re-read through
        `statuses`: its card on the board of `pre.root`, then, when the card is `done` or `merged`, its newest run. It
        is satisfied when the card is `done` or `merged` and the newest run, if there is one, is `done`. A re-read that
        raises an `Exception` counts as not satisfied for that re-read and is not raised. While a blocker is not
        satisfied and some other milestone of this board run is inside its own run (awaited through `milestones`, the
        milestone run of the `BoardMilestoneService`), the milestone waits for `pause(BLOCKER_POLL_SECONDS)` or for any
        such run to end, whichever comes first, then re-reads the blockers still not satisfied. When no milestone is
        inside its own run at a re-read, the waiting milestone is not run and its entry is `{"milestone_id", "status":
        "blocked", "blocked_by": [those blockers, in order]}`; its dependents judge it as any blocker that did not end
        `done`. The rule that keeps a board run from waiting forever with nothing running: a waiting milestone never
        counts as inside its own run, and each milestone enters its own run at most once, so once the last milestone
        run has ended every waiting milestone is blocked at its next re-read, which that end wakes at once.

        A milestone with every blocker satisfied is awaited through `milestones` with its id, `root=pre.root`, its own
        base from `pre.bases` and prefix from `pre.prefixes`, the bound `pre.max_concurrent`, the shared semaphore as
        `slots`, and every run argument given; its entry is `{"milestone_id", "status": milestone_status(report),
        **report}`. A milestone that raises an `Exception`, a missing base or prefix included, is `{"milestone_id",
        "status": "escalated", "error": "<type name>: <message>"}`, its siblings undisturbed.

        A milestone of `pre.adopted` already has its own live run in another process, the run `pre.adopted` maps it to:
        it is never awaited through `milestones` and takes no claim. Its node starts at once, whatever its blockers, and
        counts as inside its own run until its wait ends. It reads `statuses.run_is_live` of that run by its id and,
        while that is true, waits `pause(BLOCKER_POLL_SECONDS)` and reads again; another run of the milestone, newer or
        older, is never read. A read that raises an `Exception` counts as live for that read, but `UNREADABLE_POLLS`
        such reads in a row end the wait with `{"milestone_id", "status": "escalated", "adopted": True, "error": "<type
        name>: <message>"}` of the last. Once the run is not live its entry is `{"milestone_id", "status", "adopted":
        True}`: `done` when `statuses.run_status` of that run is `done` and the milestone's card is `done` or `merged`,
        else that run's status when it is one of `ENDED`, else `escalated`, a read that raises included. Its dependents
        judge the entry as any other. The wait never outlasts the run: a lease is live only while its process
        heartbeats, so a run whose process is gone stops being live within the store's stale limit, and a live run that
        never ends is the owner's to stop or cancel, which ends its lease.

        `levels` is `pre.levels_payload`, `milestones` holds one entry per open milestone in `pre.milestones` order,
        and `ok` is true only when every entry is `done`. A `BaseException` from a milestone that is not an
        `Exception` ends the run: every other running milestone is cancelled and that exception propagates, with no
        answer.
        """
        if not pre.milestones:
            return {"ok": True, "board": True, "levels": pre.levels_payload, "milestones": []}
        given: dict[str, Any] = {
            "commands": commands,
            "allow_no_verification": allow_no_verification,
            "launcher": launcher,
            "isolation_warning": isolation_warning,
            "max_concurrent": pre.max_concurrent,
            "harness_timeout": harness_timeout,
            "harness_timeouts": harness_timeouts,
            "max_limit_wait_hours": max_limit_wait_hours,
            "checks": checks,
            "task_edits": task_edits,
        }
        entries = asyncio.run(self._board(pre, given))
        milestones = [entries[card.id] for card in pre.milestones]
        return {
            "ok": all(entry["status"] == "done" for entry in milestones),
            "board": True,
            "levels": pre.levels_payload,
            "milestones": milestones,
        }

    async def _board(self, pre: BoardPreflight, given: dict[str, Any]) -> dict[str, dict[str, Any]]:
        slots = asyncio.Semaphore(pre.max_concurrent)
        open_ids = {card.id for card in pre.milestones}
        entries: dict[str, dict[str, Any]] = {}
        running = Running()

        def node(card: CardNode) -> GraphNode:
            if card.id in pre.adopted:
                return GraphNode(id=card.id, blockers=(), work=lambda: adopted(card))
            blockers = tuple(blocker for blocker in dict.fromkeys(card.blocked_by) if blocker in open_ids)

            async def work() -> str:
                unmet = [blocker for blocker in blockers if entries[blocker]["status"] != "done"]
                while unmet:
                    unmet = [blocker for blocker in unmet if not await self._milestones.landed(blocker, pre.root)]
                    if not unmet or not running.count:
                        break
                    await running.until_one_ends(self._pause(BLOCKER_POLL_SECONDS))
                if unmet:
                    entries[card.id] = {"milestone_id": card.id, "status": "blocked", "blocked_by": unmet}
                else:
                    running.count += 1
                    try:
                        entries[card.id] = await self._milestones.dispatch(pre, card, given, slots)
                    finally:
                        running.ended()
                return card.id

            return GraphNode(id=card.id, blockers=blockers, work=work)

        async def adopted(card: CardNode) -> str:
            running.count += 1
            try:
                entries[card.id] = await self._milestones.adopted(card.id, pre.adopted[card.id], pre.root)
            finally:
                running.ended()
            return card.id

        await self._graph.run([node(card) for card in pre.milestones])
        return entries
```

Then let ruff put the imports in the order it wants (rule `I`; the redundant aliases stay, ruff's F401 accepts
`X as X` as an explicit re-export):

Run: `uv run ruff check --fix unlit/modules/runs/application/services/board_run_service.py unlit/modules/runs/application/services/board_milestone_service.py`
Expected: `All checks passed!` (or `Found N errors (N fixed, 0 remaining)` for import order only). If anything other
than import order remains, fix it by hand without adding a `noqa`.

- [ ] **Step 5: Wire the new service in `bootstrap/app.py`, `wired.py` and `recording()`**

5a. `unlit/bootstrap/app.py`: after line 125
(`from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService`) the import block
gains one line, keeping alphabetical order (`board_milestone_service` sorts before `board_preflight_service`, so put it
just above line 125):

```python
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService
```

and line 819 changes from

```python
    board_runs = BoardRunService(board_preflights, milestones.run_async, ports.graph, ports.statuses, asyncio.sleep)
```

to

```python
    board_runs = BoardRunService(
        board_preflights, BoardMilestoneService(milestones.run_async, ports.statuses, asyncio.sleep), ports.graph,
        asyncio.sleep,
    )
```

5b. `tests/modules/runs/application/wired.py`: just above line 34
(`from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService`) add

```python
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService
```

and replace `board_runs` (lines 308-314) with

```python
    def board_runs(self, statuses: MilestoneStatuses | None = None, pause: Pause | None = None) -> BoardRunService:
        """A board run over `board_preflights()` and `milestone_runs()`, re-reading blockers through `statuses` (the
        program's own when `None`) and pausing with `pause` (`endless` when `None`)."""
        return BoardRunService(
            self.board_preflights(),
            BoardMilestoneService(
                self.milestone_runs().run_async, statuses or self.app.ports.runs.statuses, pause or endless,
            ),
            self.app.ports.runs.graph,
            pause or endless,
        )
```

5c. `tests/modules/runs/application/services/test_board_run_service.py`: just above line 30
(`from unlit.modules.runs.application.services.board_run_service import (`) add

```python
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService
```

and replace the final statement of `recording()` (lines 143-146)

```python
    return BoardRunService(
        w.board_preflights(), milestones, w.app.ports.runs.graph, statuses or w.app.ports.runs.statuses,
        pause or endless,
    )
```

with

```python
    return BoardRunService(
        w.board_preflights(),
        BoardMilestoneService(milestones, statuses or w.app.ports.runs.statuses, pause or endless),
        w.app.ports.runs.graph,
        pause or endless,
    )
```

Nothing else in `test_board_run_service.py` changes: no assertion, row id, helper or other test. The import of
`BLOCKER_POLL_SECONDS, UNREADABLE_POLLS, BoardRunService, Pause` from `board_run_service` stays as it is.

Check that nothing else builds `BoardRunService` with the old arguments:

Run: `grep -rn "BoardRunService(" unlit tests`
Expected: only `unlit/bootstrap/app.py`, `tests/modules/runs/application/wired.py` and
`tests/modules/runs/application/services/test_board_run_service.py`, each in the new four-argument form.

- [ ] **Step 6: Run the tests and see them pass unchanged**

Run:
```bash
uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py tests/modules/runs/application/test_wired.py
```
Expected: all pass, the same number as in Step 1.

Run: `git diff --stat tests/`
Expected: only `tests/modules/runs/application/wired.py` and
`tests/modules/runs/application/services/test_board_run_service.py`; in the latter, the diff touches only the new
import line and the end of `recording()`.

- [ ] **Step 7: Run ruff and xarch**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: either `OK: no violations` — then skip Task 2 entirely (spec 5: the test file is not created) — or exactly
one finding `weak: unlit/modules/runs/application/services/board_milestone_service.py: a file of services/ of
modules/runs that no integration test reaches (guards.dead-code.untested)`, which Task 2 closes. Any other finding:
fix it by its `fix:` line; if the redundant-alias re-export is refused, follow the `fix:` line, never loosen a guard;
if a guard still refuses, stop and escalate.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/board_milestone_service.py \
        unlit/modules/runs/application/services/board_run_service.py \
        unlit/bootstrap/app.py \
        tests/modules/runs/application/wired.py \
        tests/modules/runs/application/services/test_board_run_service.py
git commit -m "refactor(runs): move the milestone waits out of BoardRunService

BoardMilestoneService(milestones, statuses, pause) now holds landed, adopted,
dispatch and Running; BoardRunService(preflight, milestones, graph, pause) is
given it. The constants and type aliases stay importable from
board_run_service. No behaviour change."
```

If the repository's hand commits need a `Plan-Hash:` trailer (see the latest commits with `git log -3`), add the same
trailer line the plan's `docs:` commit carries.

---

### Task 2: An integration test for `BoardMilestoneService` (only when xarch reports it untested)

Do this task only if Task 1 Step 7 reported `guards.dead-code.untested` for `board_milestone_service.py`. Otherwise
skip it: the file is not created.

**Files:**
- Create: `tests/modules/runs/application/services/test_board_milestone_service.py`

**Interfaces:**
- Consumes: `BoardMilestoneService(milestones, statuses, pause)` and
  `async dispatch(pre, card, given, slots) -> dict[str, Any]` from Task 1; from the rig
  `tests/modules/runs/application/wired.py`: `wired(cards=..., uuids=SPREAD_UUIDS, initialized=True)`, `CardSeed`,
  `Wired.board_preflights()`, `Wired.app.ports.runs.statuses`, `Wired.app.ports.runs.records.locate(REPO)`,
  `endless`; `REPO` from `tests/fakes/edges.py`; `a_board_prefix` from `tests/modules/runs/builders.py`.
- Produces: nothing other tasks use.

The behaviour already exists (Task 1 moved it), so this test passes as soon as it is written; to see it fail first,
Step 2 runs it against a deliberately broken `dispatch` and Step 3 restores it.

A planning probe confirmed the Given: a board seeded with `Milestone 1`, `Story 1` and `Story 1 subtask 1`, with
`uuids=SPREAD_UUIDS, initialized=True` and `REPO` located, preflights with one open milestone whose id is
`w.ids["Milestone 1"]` (a full UUID such as `00000002-0000-0000-0000-000000000002`) and `pre.bases == {<id>: "main"}`.

- [ ] **Step 1: Write the test**

Create `tests/modules/runs/application/services/test_board_milestone_service.py`:

```python
import asyncio
from dataclasses import replace
from typing import Any

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, endless, wired
from tests.modules.runs.builders import a_board_prefix
from unlit.modules.runs.application.services.board_milestone_service import BoardMilestoneService


def one_milestone() -> Wired:
    """The program over `REPO` with one open milestone, `Milestone 1`, its story and its one subtask; `REPO` is
    located."""
    w = wired(
        cards=[
            CardSeed("Milestone 1"),
            CardSeed("Story 1", parent="Milestone 1"),
            CardSeed("Story 1 subtask 1", parent="Story 1"),
        ],
        uuids=SPREAD_UUIDS,
        initialized=True,
    )
    w.app.ports.runs.records.locate(REPO)
    return w


@pytest.mark.parametrize("keep_bases, error, ran", [
    pytest.param(True, "RuntimeError: boom", True, id="a_milestone_run_that_raises_is_escalated_with_its_type_and_message"),
    pytest.param(False, "KeyError: '{id}'", False, id="a_milestone_without_a_base_is_escalated_without_being_run"),
])
def test_a_milestone_that_raises_is_an_escalated_entry(keep_bases, error, ran):
    w = one_milestone()
    pre = w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=a_board_prefix)
    pre = pre if keep_bases else replace(pre, bases={})
    card = pre.milestones[0]
    calls: list[str] = []

    async def milestones(card_id: str, **given: Any) -> dict[str, Any]:
        calls.append(card_id)
        raise RuntimeError("boom")

    service = BoardMilestoneService(milestones, w.app.ports.runs.statuses, endless)

    entry = asyncio.run(service.dispatch(pre, card, {}, asyncio.Semaphore(1)))

    assert (entry, calls) == (
        {"milestone_id": card.id, "status": "escalated", "error": error.format(id=card.id)},
        [card.id] if ran else [],
    )
```

- [ ] **Step 2: See it fail against a broken `dispatch`**

Temporarily change the `except` branch of `BoardMilestoneService.dispatch` in
`unlit/modules/runs/application/services/board_milestone_service.py` from

```python
            return {"milestone_id": card.id, "status": "escalated", "error": f"{type(error).__name__}: {error}"}
```

to

```python
            return {"milestone_id": card.id, "status": "escalated", "error": str(error)}
```

Run: `uv run pytest -q tests/modules/runs/application/services/test_board_milestone_service.py`
Expected: 2 failed (the `error` text lacks `RuntimeError: ` / `KeyError: `).

- [ ] **Step 3: Restore `dispatch`**

Change the line back to

```python
            return {"milestone_id": card.id, "status": "escalated", "error": f"{type(error).__name__}: {error}"}
```

Run: `git diff unlit/modules/runs/application/services/board_milestone_service.py`
Expected: no output if Task 1 was committed (the file is back to Task 1's content).

- [ ] **Step 4: Run the test, ruff and xarch**

Run: `uv run pytest -q tests/modules/runs/application/services/test_board_milestone_service.py`
Expected: `2 passed`.

Run: `uv run ruff check`
Expected: `All checks passed!` (if `I` or `PT` asks for a change, apply it; keep the names string and the rows list).

Run: `uv run xarch check --strict`
Expected: `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/test_board_milestone_service.py
git commit -m "test(runs): a board milestone that raises is an escalated entry"
```

Add the same `Plan-Hash:` trailer as Task 1's commit when the repository's hand commits carry one.

---

## Self-review against the spec

1. **Spec coverage.**
   - 3.1 new service, its aliases, constants, three methods, `Running`, constructor, docstrings → Task 1 Step 3.
   - 3.2 `BoardRunService` constructor `(preflight, milestones, graph, pause)`, `run`/`engine` unchanged, `_board`
     delegating, re-exports with the redundant alias, no import cycle (the new module imports nothing from
     `board_run_service`) → Task 1 Step 4.
   - 3.3 docstrings: the class docstring and three phrases of `engine` now name the `BoardMilestoneService`, every rule
     kept word for word otherwise → Task 1 Step 4.
   - 3.4 wiring in `app.py`, `wired.py` (signature and docstring unchanged, no new builder), `recording()` (only the
     final call) → Task 1 Step 5.
   - 4 error paths unchanged → bodies copied verbatim in Step 3; pinned by existing tests (Review Focus 1-3).
   - 5 tests: existing three files green unchanged → Task 1 Steps 1 and 6; the conditional new file with both rows and
     their ids → Task 2.
   - 6 size: about 240 moved lines counted twice, about 30 wiring, about 45 test lines; 1 file created, 4 modified,
     1 test file created at most.
   - 7 out of scope: no renames beyond the four, no new parameters or logging, no deviation section.
2. **Placeholder scan.** Every code step carries its full code; no "TBD" or "similar to".
3. **Type consistency.** `BoardMilestoneService(milestones, statuses, pause)`, `landed`, `adopted`, `dispatch`,
   `Running` are spelled the same in Task 1 Steps 3-5 and Task 2.
4. **Review Focus.** Five lines, four pinned by existing tests named there, the fifth by Task 2's second row.
<!-- task-pipeline: validated -->
