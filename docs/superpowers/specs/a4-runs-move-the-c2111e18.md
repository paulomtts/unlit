# A4 runs: move the milestone waits out of `BoardRunService`: design

Card `c2111e18` (Milestone 1, Story A "the board loop"). Plan: task A4 of
`docs/superpowers/plans/2026-12-26-live-board.md`, "Task A4" (plan lines 100-108) and "Global constraints" (plan
lines 19-35). Parent spec: `docs/superpowers/specs/2026-12-26-live-board-design.md`, called **LB** below. Neither file
is in this checkout's tree: they live only on the local branch `docs/live-board-spec`; read them with
`git show docs/live-board-spec:<path>`.

## 1. Goal

A pure move with **no behaviour change**. The per-milestone work of a board run (the blocker re-read, the wait for an
adopted milestone's run, the dispatch of one milestone, and the counter of milestones inside their own run) moves out of
`BoardRunService` into a new service, `BoardMilestoneService`, that `BoardRunService` is given. The next card (A5,
`LiveBoardService(preflight, milestones: BoardMilestoneService, pause)`, plan line 112) reuses the same service, which
is the reason for the move.

Every observable answer of `BoardRunService.run` and `BoardRunService.engine` stays byte for byte what it is today, for
every input; the docstring of `engine` keeps its contract (only a name that moved may be reworded, see 3.3).

## 2. Inherited constraints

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

## 3. What must be true after the card

### 3.1 The new service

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

### 3.2 `BoardRunService` after the move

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

### 3.3 Docstrings

`BoardRunService`'s class docstring and `engine`'s docstring keep every rule they state today. Where they say "re-read
through `MilestoneStatuses`" / "through `statuses`" / "awaited through `milestones`", they may say instead that it goes
through the `BoardMilestoneService` it is given, and that service's statuses and milestone run; no rule is added,
dropped or changed.

### 3.4 Wiring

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

## 4. Error paths

There is no new error path: each one listed in today's `engine` docstring (a milestone that raises, a missing base or
prefix, a re-read that raises, `UNREADABLE_POLLS` unreadable reads of an adopted run, a `BaseException` that cancels
the board) keeps its exact entry and propagation, now produced inside `BoardMilestoneService`. A `BaseException` from
`dispatch` or `adopted` still propagates out of `BoardRunService.engine` through the graph runner, with no answer.

## 5. Tests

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

## 6. Size

About 240 lines moved (cut and pasted, counted twice by a diff), plus about 30 of wiring and up to about 45 of the new
test: within the 300-line rule. Files: 1 created, 4 modified, at most 1 test file created.

## 7. Out of scope

- Any behaviour change, including tidying the moved code (renames beyond `_landed`→`landed`, `_adopted`→`adopted`,
  `_dispatch`→`dispatch`, `_Running`→`Running`; new parameters; new logging).
- The live loop and `LiveBoardService` (A5, A6, A7); `board_plan_diff` (A1); `reread` (A2, A3).
- `BoardRunService.engine` taking `branch_prefix_of` (A8); the dispatch-race `ClaimedError` adoption in `dispatch`
  (A7).
- `docs/project/engine-deviations.md`: no deviation, so no section.
- Release, tag, version bump, reinstall, push.
