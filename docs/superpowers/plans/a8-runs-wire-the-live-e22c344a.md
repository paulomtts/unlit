# A8: runs: wire the live engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit run --board` and the detached board run use the live loop (`LiveBoardService`); a call of
`BoardRunService.engine` without `branch_prefix_of` stays the fixed engine of today.

**Architecture:** `BoardRunService` gets a fifth collaborator `live: LiveBoardService`. `engine` keeps today's fixed
graph when `branch_prefix_of` is `None`, and otherwise runs `live.run(pre, given, branch_prefix_of=...)` in one
`asyncio.run` and shapes its answer into `{"ok", "board", "levels", "milestones", "changes"}`. `BoardRunService.run`
and the child of `DetachBoardService.run` pass their `branch_prefix_of`, so both are live. Bootstrap and the test rig
share one `BoardMilestoneService` between the fixed engine and the live loop.

**Tech Stack:** Python 3, asyncio, pytest (+ xdist), ruff, xarch; `uv run` for every command.

**Spec:** `docs/superpowers/specs/a8-runs-wire-the-live-e22c344a.md` (copied verbatim in the appendix at the end of this plan; the plan argues from it).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay). Docstrings state the contract only.
- Tests run real code wired by `bootstrap/`; only edges are faked. A use case's test is one Given/When/Then table with an `id` per row. No wall-clock wait: the loop's pause is the injected `Pause`.
- Never loosen the profile, a guard, a gate or an existing test. No existing test is deleted or weakened.
- Temporary files only through `tmp_path` or `tempfile`. Never edit `tests/recordings/`.
- At most about 300 lines of code and tests and about 10 files.
- A task that changes a constructor also changes `wired.py` and the direct construction in `test_board_run_service.py`.
- Gates when the card ends: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Do not touch `LiveBoardService`, `BoardMilestoneService`, `board_preflight_service.py` or their tests; no README, no `docs/project/engine-deviations.md`, no engine-test-map edits (all F1).
- Never run `pkill`/`killall`/pattern kills; stop a stuck test with `timeout 600 uv run pytest ...`.

## Review Focus

1. A launch milestone the loop **set aside** before it started must keep its launch position in `milestones`, not move after the blocked ones — pinned in Task 2 by the carried detach test (`[first, second]`).
2. `ok` with only blocked entries must be false — pinned in Task 2 by the carried detach test (`data.ok` false).
3. The fixed engine must never touch `live`, even when `pre.milestones` is empty — pinned in Task 1 by row `an_empty_preflight` of `test_engine_without_a_prefix_reader_is_the_fixed_engine`.
4. The detached parent's returned `levels` stays the launch plan's, not `[]` — pinned in Task 2 by `test_a_detached_board_run_is_live`.
5. A `BaseException` from a milestone under the live engine propagates through `run` with no answer — already pinned by `test_a_base_exception_from_one_milestone_ends_the_board_and_propagates`, which goes through `run` and so runs live after Task 2; keep it green, add no duplicate.

## Deviation from the spec's task split (§7)

The spec puts "`run` passes `branch_prefix_of`" in Task 1 and the detached child in Task 2. That Task 1 is not green on
its own: `test_the_board_child_writes_the_envelope_a_foreground_board_run_answers`
(`test_detach_board_service.py:170`) compares a foreground `run` (live after it) with the child's report (still fixed),
so the two payloads differ in `changes` and `levels`. This plan therefore splits:

- **Task 1** adds the opt-in live engine to `engine`, the constructor, the wiring, the `recording` helper, and the two
  `engine` tests (§4.2 run through `engine` with the reader, §4.3). `run` and the detached child still call `engine`
  without the reader, so every existing test stays green unchanged.
- **Task 2** makes `run` and the detached child pass the reader, carries the six tests of spec §3 and adds §4.1 and §4.4.

Every spec requirement still lands; only the boundary moves.

## File structure

| File | Responsibility | Task |
| --- | --- | --- |
| `unlit/modules/runs/application/services/board_run_service.py` | `BoardRunService`: constructor gets `live`; `engine` gets `branch_prefix_of`; `_live_payload`; `run` passes the reader | 1, 2 |
| `unlit/bootstrap/app.py` | builds `LiveBoardService` and hands it to `BoardRunService` | 1 |
| `tests/modules/runs/application/wired.py` | `Wired.board_runs` builds the same shape | 1 |
| `tests/modules/runs/application/services/test_board_run_service.py` | `recording` helper, new tests, carried tests | 1, 2 |
| `unlit/modules/runs/application/services/detach_board_service.py` | child passes the reader; docstring | 2 |
| `tests/modules/runs/application/services/test_detach_board_service.py` | carried tests, new test | 2 |

---

### Task 1: the opt-in live engine in `BoardRunService` and its wiring

**Files:**
- Modify: `unlit/modules/runs/application/services/board_run_service.py` (imports lines 1-19, class docstring 22-28, `__init__` 30-40, `engine` 81-163, new module function after `_Running`)
- Modify: `unlit/bootstrap/app.py` (imports ~line 130, construction lines 820-823)
- Modify: `tests/modules/runs/application/wired.py` (imports ~line 34-36, `board_runs` lines 307-316)
- Test: `tests/modules/runs/application/services/test_board_run_service.py` (`recording` lines 123-149, imports lines 30-36, two new tests appended at the end of the file)

**Interfaces:**
- Consumes: `LiveBoardService(preflight: BoardPreflightService, milestones: BoardMilestoneService, board: RunsBoard, pause: Pause)` and `async LiveBoardService.run(pre: BoardPreflight, given: dict[str, Any], *, branch_prefix_of: Callable[[CardNode], str]) -> dict[str, Any]` answering `{"entries": dict[str, dict], "order": list[str], "changes": list[dict[str, str]], "plan": BoardPreflight}` (`unlit/modules/runs/application/services/live_board_service.py:31-144`).
- Produces: `BoardRunService(preflight, milestones, graph, pause, live)` and `BoardRunService.engine(pre, *, branch_prefix_of: Callable[[CardNode], str] | None = None, commands=..., ... same run arguments as today) -> dict[str, Any]`. In tests: `recording(w, calls, log=None, statuses=None, pause=None, gate=None, loop: Pause = endless) -> BoardRunService`.

- [ ] **Step 1: Give `recording` the live collaborator and write the two failing tests**

In `tests/modules/runs/application/services/test_board_run_service.py`, add the import next to the other service
imports (keep the import block sorted; ruff checks it):

```python
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
```

Replace the whole `recording` function (lines 123-149) with:

```python
def recording(
    w: Wired,
    calls: dict[str, dict[str, Any]],
    log: list[tuple[str, str]] | None = None,
    statuses: MilestoneStatuses | None = None,
    pause: Pause | None = None,
    gate: Callable[[str], Awaitable[None]] | None = None,
    loop: Pause = endless,
) -> BoardRunService:
    """`w.board_runs(statuses, pause)` whose every milestone is run by the real milestone run, its keyword arguments
    noted first in `calls` under its id and `("run", id)` appended to `log`; with `gate`, the run then awaits
    `gate(id)` before it starts. Its live engine shares that milestone run and waits between picks with `loop`, which
    with `endless` wakes only when a run ends."""
    real = w.milestone_runs().run_async

    async def milestones(card_id: str, **given: Any) -> dict[str, Any]:
        calls[card_id] = given
        if log is not None:
            log.append(("run", card_id))
        if gate is not None:
            await gate(card_id)
        return await real(card_id, **given)

    shared = BoardMilestoneService(milestones, statuses or w.app.ports.runs.statuses, pause or endless)
    return BoardRunService(
        w.board_preflights(),
        shared,
        w.app.ports.runs.graph,
        pause or endless,
        LiveBoardService(w.board_preflights(), shared, w.app.ports.runs.board, loop),
    )
```

Do not pass `pause` to the loop: the adopted-wait tests count the exact `("pause", "")` entries their pause writes, and
a loop sharing that pause would add its own polls to those logs.

Append these two tests at the end of the file:

```python
def test_the_live_payload_lists_the_changes_and_the_joined_milestone_last():
    w = a_board((1, ()), (2, ()))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    joined: dict[str, str] = {}

    async def gate(card_id: str) -> None:
        if card_id == m1 and not joined:
            joined.update(added(w, a_milestone(3)))

    payload = recording(w, {}, gate=gate).engine(preflight(w), branch_prefix_of=a_board_prefix, commands=VERIFIED)

    m3 = joined["Milestone 3"]
    assert (list(payload), payload["ok"], payload["levels"], statuses(payload), payload["changes"]) == (
        ["ok", "board", "levels", "milestones", "changes"], True, [], [(m1, "done"), (m2, "done"), (m3, "done")],
        [{"change": "joined", "milestone_id": m3, "detail": ""}],
    )


@pytest.mark.parametrize("board, levels, ran, later", [
    pytest.param(((1, ()), (2, (1,))), [[1], [2]], [1, 2], 3, id="a_milestone_added_after_the_preflight"),
    pytest.param((), [], [], 1, id="an_empty_preflight"),
])
def test_engine_without_a_prefix_reader_is_the_fixed_engine(board, levels, ran, later):
    w = a_board(*board)
    pre = preflight(w)
    late = added(w, a_milestone(later))[f"Milestone {later}"]

    payload = w.board_runs().engine(pre, commands=VERIFIED)

    assert (
        list(payload), payload["ok"], payload["board"], payload["levels"], statuses(payload),
        w.run(mint_run_id(late, NOW)), recorded(w),
    ) == (
        ["ok", "board", "levels", "milestones"], True, True,
        [{"level": i, "milestones": [milestone(w, n) for n in level]} for i, level in enumerate(levels)],
        [(milestone(w, n), "done") for n in ran], None, [mint_run_id(milestone(w, n), NOW) for n in ran],
    )
```

Notes for the implementer:
- `added` does not update `w.ids`; use the mapping it returns (as above), never `milestone(w, 3)` for an added card.
- The gate runs inside the milestone run of Milestone 1, after the loop dispatched it and before its real run starts,
  so the next pick's re-read sees Milestone 3 and joins it. No pause or yield is scripted.
- Milestone 3's ids fall on the third triple of `SPREAD_UUIDS` after the board's, whose worktrees `a_board` already
  holds (`worktrees(3)`).

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py -k "live_payload or fixed_engine"`
Expected: FAIL — every test of the file errors with `TypeError: BoardRunService.__init__() takes 5 positional
arguments but 6 were given` where `recording` is used, and `engine() got an unexpected keyword argument
'branch_prefix_of'`. (The `fixed_engine` rows fail on construction only if they use `recording`; they use
`w.board_runs()` and may already pass — that is expected: they pin today's contract, which must not change.)

- [ ] **Step 3: Implement the live engine in `BoardRunService`**

In `unlit/modules/runs/application/services/board_run_service.py`, add the import (sorted, after the
`board_preflight_service` import):

```python
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
```

Replace the class docstring and `__init__` (lines 22-40) with:

```python
class BoardRunService:
    """One run of every open milestone on the board: the board preflight, then each open milestone run through
    `milestones`, the `BoardMilestoneService` it is given, as one node of a graph run by `GraphRunner`, all their lanes
    sharing one slot budget, or, when the engine is given a prefix reader, through `live`, the loop that reads the
    board again at every pick. A blocker that did not end `done` in the board run is re-read through that service's
    `MilestoneStatuses`, waiting with `pause` between re-reads, and a milestone the preflight adopted is waited for the
    same way instead of being run. A board run has no run row of its own: each milestone keeps its own. Construction
    does nothing."""

    def __init__(
        self,
        preflight: BoardPreflightService,
        milestones: BoardMilestoneService,
        graph: GraphRunner,
        pause: Pause,
        live: LiveBoardService,
    ) -> None:
        self._preflight = preflight
        self._milestones = milestones
        self._graph = graph
        self._pause = pause
        self._live = live
```

Replace the signature of `engine` (lines 81-94) with:

```python
    def engine(
        self,
        pre: BoardPreflight,
        *,
        branch_prefix_of: Callable[[CardNode], str] | None = None,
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
```

In the docstring of `engine`, replace its first paragraph (line 95, "Run the open milestones `pre` approved, and answer
`{"ok", "board": True, "levels", "milestones"}`.") with the two paragraphs below, and leave every later paragraph
(lines 97-140) as it is:

```
        Run the open milestones `pre` approved, and answer the board's payload: with `branch_prefix_of` the live
        engine below, without it the fixed engine, which answers `{"ok", "board": True, "levels", "milestones"}` as the
        rest of this docstring states and never calls `live`.

        The live engine runs `live.run(pre, given, branch_prefix_of=branch_prefix_of)` in one event loop, `given` being
        the run arguments with `max_concurrent` taken from `pre.max_concurrent`; the graph is not used, and it runs
        even when `pre` has no open milestone, so it must not be called inside a running event loop. It answers
        `{"ok", "board": True, "levels", "milestones", "changes"}`, keys in that order: `levels` is the
        `levels_payload` of the loop's last plan, `milestones` holds the loop's entries, first those of `pre.milestones`
        that have one, in that order, then those of every other id of the loop's `order`, in that order, `changes` is
        the loop's `changes`, and `ok` is true only when every entry is `done`. Whatever `live.run` raises propagates
        unchanged, with no answer.
```

Replace the body of `engine` (lines 142-163) with:

```python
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
        if branch_prefix_of is not None:
            return _live_payload(pre, asyncio.run(self._live.run(pre, given, branch_prefix_of=branch_prefix_of)))
        if not pre.milestones:
            return {"ok": True, "board": True, "levels": pre.levels_payload, "milestones": []}
        entries = asyncio.run(self._board(pre, given))
        milestones = [entries[card.id] for card in pre.milestones]
        return {
            "ok": all(entry["status"] == "done" for entry in milestones),
            "board": True,
            "levels": pre.levels_payload,
            "milestones": milestones,
        }
```

Append this module function at the end of the file, after `class _Running`:

```python
def _live_payload(pre: BoardPreflight, answer: dict[str, Any]) -> dict[str, Any]:
    entries = answer["entries"]
    launched = [card.id for card in pre.milestones if card.id in entries]
    joined = [card_id for card_id in dict.fromkeys(answer["order"]) if card_id not in launched]
    milestones = [entries[card_id] for card_id in [*launched, *joined]]
    return {
        "ok": all(entry["status"] == "done" for entry in milestones),
        "board": True,
        "levels": answer["plan"].levels_payload,
        "milestones": milestones,
        "changes": answer["changes"],
    }
```

`launched` deduplicates nothing on purpose: `pre.milestones` holds each open milestone once.

- [ ] **Step 4: Wire it in bootstrap**

In `unlit/bootstrap/app.py`, add the import in sorted position (after the `integration_service` import, before
`lane_service`):

```python
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
```

Replace lines 820-823:

```python
    board_runs = BoardRunService(
        board_preflights, BoardMilestoneService(milestones.run_async, ports.statuses, asyncio.sleep), ports.graph,
        asyncio.sleep,
    )
```

with:

```python
    board_milestones = BoardMilestoneService(milestones.run_async, ports.statuses, asyncio.sleep)
    board_runs = BoardRunService(
        board_preflights, board_milestones, ports.graph, asyncio.sleep,
        LiveBoardService(board_preflights, board_milestones, ports.board, asyncio.sleep),
    )
```

`DetachBoardService(board_preflights, board_runs, ports.detacher, clock)` stays as it is.

- [ ] **Step 5: Wire it in the test rig**

In `tests/modules/runs/application/wired.py`, add the import in sorted position (after the `lane_service` import line
46, before `mark_repair_service`):

```python
from unlit.modules.runs.application.services.live_board_service import LiveBoardService
```

Replace `board_runs` (lines 307-316) with:

```python
    def board_runs(self, statuses: MilestoneStatuses | None = None, pause: Pause | None = None) -> BoardRunService:
        """A board run over `board_preflights()` and `milestone_runs()`, re-reading blockers through `statuses` (the
        program's own when `None`) and pausing with `pause` (`endless` when `None`); its live engine is a
        `LiveBoardService` over `board_preflights()`, that same milestone run, the program's board and that pause."""
        milestones = BoardMilestoneService(
            self.milestone_runs().run_async, statuses or self.app.ports.runs.statuses, pause or endless,
        )
        return BoardRunService(
            self.board_preflights(),
            milestones,
            self.app.ports.runs.graph,
            pause or endless,
            LiveBoardService(self.board_preflights(), milestones, self.app.ports.runs.board, pause or endless),
        )
```

`detach_boards()` needs no change.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py tests/modules/runs/application/services/test_live_board_service.py tests/modules/runs/application/test_wired.py`
Expected: PASS, every test, the existing ones unchanged (`run` and the detached child still call `engine` without the
reader, so they still run the fixed engine).

- [ ] **Step 7: Run the gates**

Run: `timeout 1800 uv run pytest -q -n 4`, then `uv run ruff check`, then `uv run xarch check --strict`.
Expected: all green. If `xarch check --strict` reports a docstring or import rule, fix the code, never the guard.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/board_run_service.py unlit/bootstrap/app.py \
  tests/modules/runs/application/wired.py tests/modules/runs/application/services/test_board_run_service.py
git commit -m "feat(runs): BoardRunService.engine runs the live loop when given a prefix reader"
```

(The workflow adds the `Plan-Hash` trailer on card branches; keep it if your commit tooling asks for it.)

---

### Task 2: `run` and the detached board run are live

**Files:**
- Modify: `unlit/modules/runs/application/services/board_run_service.py` (`run`, lines 59-79 before Task 1's edits)
- Modify: `unlit/modules/runs/application/services/detach_board_service.py` (docstring lines 56-59, `body()` lines 66-79)
- Test: `tests/modules/runs/application/services/test_board_run_service.py` (four carried tests, one new test)
- Test: `tests/modules/runs/application/services/test_detach_board_service.py` (two carried tests, one new test)

**Interfaces:**
- Consumes: `BoardRunService.engine(pre, *, branch_prefix_of=..., ...)` and `_live_payload` from Task 1; `recording(..., gate=..., loop=endless)` from Task 1.
- Produces: nothing new for later tasks; `run` and `DetachBoardService.run` keep their signatures.

- [ ] **Step 1: Carry the existing tests to the live contract and write the new ones**

In `tests/modules/runs/application/services/test_board_run_service.py`:

Replace `test_a_board_with_nothing_open_is_ok_and_runs_nothing` with:

```python
def test_a_board_with_nothing_open_is_ok_and_runs_nothing():
    w = a_board()

    payload = run_board(w)

    assert (payload, recorded(w), w.agent.launches) == (
        {"ok": True, "board": True, "levels": [], "milestones": [], "changes": []}, [], [],
    )
```

Replace `test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run` with (the launch levels it
pinned are now pinned for the fixed engine by row `a_milestone_added_after_the_preflight` of Task 1; under the live
engine `levels` is the last plan's, `[]` once every milestone ended `done`):

```python
def test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run():
    w = a_board((1, ()), (2, (1,)), (3, ()))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))

    payload = run_board(w)

    assert (payload["levels"], statuses(payload)) == (
        [],
        [(m1, "done"), (m3, "done"), (m2, "done")],
    )
    assert sorted(recorded(w)) == sorted(mint_run_id(each, NOW) for each in (m1, m2, m3))
    assert all(entry["run_id"] == mint_run_id(entry["milestone_id"], NOW) for entry in payload["milestones"])
```

Replace `test_engine_gives_the_payload_run_gives` with:

```python
def test_engine_gives_the_payload_run_gives():
    through_run = run_board(a_board((1, ()), (2, (1,))))
    fresh_sandbox()
    second = a_board((1, ()), (2, (1,)))

    through_engine = second.board_runs().engine(
        preflight(second), branch_prefix_of=a_board_prefix, commands=VERIFIED,
    )

    assert (through_engine, through_engine["ok"]) == (through_run, True)
```

In `test_a_board_of_adopted_milestones_only_waits_for_them_and_reports`, the expected payload gains `"changes": []`
and nothing else changes. Replace its assert with:

```python
    assert (payload, calls, log) == (
        {
            "ok": False, "board": True, "levels": [{"level": 0, "milestones": [m1]}],
            "milestones": [{"milestone_id": m1, "status": "stopped", "adopted": True}], "changes": [],
        },
        {}, [("pause", "")] * 2,
    )
```

(Milestone 1's card stays `in_progress`, so it is still open in the last plan and `levels` keeps it.)

Append this test at the end of the file:

```python
def test_run_takes_a_milestone_added_while_the_board_runs():
    w = a_board((1, ()))
    m1 = milestone(w, 1)
    log: list[tuple[str, str]] = []
    joined: dict[str, str] = {}

    async def gate(card_id: str) -> None:
        if card_id == m1 and not joined:
            joined.update(added(w, a_milestone(2)))

    payload = run_board(w, recording(w, {}, log, gate=gate))

    m2 = joined["Milestone 2"]
    assert (log, statuses(payload), payload["ok"], sorted(recorded(w))) == (
        [("run", m1), ("run", m2)], [(m1, "done"), (m2, "done")], True,
        sorted(mint_run_id(each, NOW) for each in (m1, m2)),
    )
```

In `tests/modules/runs/application/services/test_detach_board_service.py`:

Replace `test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope` (keep its name and its
`@pytest.mark.parametrize` decorator and rows exactly as they are; `docs/project/engine-test-map/test_orchestrate.md:731`
names it and `tests/architecture/test_map_rows_name_real_tests.py` requires that) with this body:

```python
def test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope(raised):
    w = a_chain()
    detach_board(w)
    error = raised(w)

    the_child(w)

    first, second = w.ids["Milestone 1"], w.ids["Milestone 2"]
    written = report()
    entries = written["data"]["milestones"]
    reason = entries[0].get("reason", "")
    assert (written["ok"], written["data"]["ok"], [entry["milestone_id"] for entry in entries], sorted(entries[0]),
            entries[0]["status"], reason.startswith(error), entries[1],
            {"change": "set_aside", "milestone_id": first, "detail": reason} in written["data"]["changes"]) == (
        True, False, [first, second], ["milestone_id", "reason", "status"], "blocked", True,
        {"milestone_id": second, "status": "blocked", "blocked_by": [first]}, True,
    ), entries
```

(The child's first pick re-reads the board, so a milestone spoiled after the parent's preflight is set aside, not
dispatched and escalated. The name/expectation mismatch is F1's to resolve; do not rename.)

Replace the assert of `test_a_board_with_nothing_open_still_hands_off` with:

```python
    assert (payload["levels"], w.fakes.detacher.signals, report(), events(w), w.agent.launches) == (
        [], ["go"],
        {"ok": True, "data": {"ok": True, "board": True, "levels": [], "milestones": [], "changes": []}}, [], [],
    )
```

Append this test at the end of the file:

```python
def test_a_detached_board_run_is_live():
    w = a_board((1, ()))
    first = w.ids["Milestone 1"]
    returned = detach_board(w, **VERIFIED)
    second = added(w, a_milestone(2))["Milestone 2"]

    the_child(w)

    data = report()["data"]
    assert (
        [(entry["milestone_id"], entry["status"]) for entry in data["milestones"]], data["ok"], data["changes"],
        returned["levels"],
    ) == (
        [(first, "done"), (second, "done")], True, [{"change": "joined", "milestone_id": second, "detail": ""}],
        [{"level": 0, "milestones": [first]}],
    )
```

(Milestone 2's ids fall on `DIRECTORIES`' second milestone, `00000005`, with `SPREAD_UUIDS`, so its worktrees are held.)

- [ ] **Step 2: Run the changed tests to verify they fail**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py`
Expected: FAIL in exactly these: `test_a_board_with_nothing_open_is_ok_and_runs_nothing`,
`test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run`,
`test_engine_gives_the_payload_run_gives`, `test_a_board_of_adopted_milestones_only_waits_for_them_and_reports`,
`test_run_takes_a_milestone_added_while_the_board_runs` (`run` is still fixed: no `changes` key, Milestone 2 never
run), `test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope[milestone-raises]` and `[late-claim]`,
`test_a_board_with_nothing_open_still_hands_off`, `test_a_detached_board_run_is_live`.

- [ ] **Step 3: Make `run` pass its reader**

In `unlit/modules/runs/application/services/board_run_service.py`, in `BoardRunService.run`, replace the docstring
sentence "Then it answers what `engine` answers for that preflight and the run arguments." with "Then it answers what
`engine` answers for that preflight, `branch_prefix_of` and the run arguments: the live engine." and replace the
`return self.engine(` call with:

```python
        return self.engine(
            pre,
            branch_prefix_of=branch_prefix_of,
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
```

- [ ] **Step 4: Make the detached child pass its reader**

In `unlit/modules/runs/application/services/detach_board_service.py`, replace the docstring paragraph at lines 56-59:

```
        The child runs `BoardRunService.engine` on this very preflight with the run arguments, no second board read and
        no claim check, and writes its answer to the report as `ok_report`; an error of `REPORTED_ERRORS` the engine
        raises is written as `error_report` and the child returns normally; any other exception propagates with no
        report written.
```

with:

```
        The child runs the live engine, `BoardRunService.engine` on this very preflight with `branch_prefix_of` and the
        run arguments: the board is read again at every pick, and no claim is checked at launch. It writes the engine's
        answer to the report as `ok_report`; an error of `REPORTED_ERRORS` the engine raises is written as
        `error_report` and the child returns normally; any other exception propagates with no report written.
```

and replace the call in `body()` (lines 68-79) with:

```python
                payload = self._boards.engine(
                    pre,
                    branch_prefix_of=branch_prefix_of,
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
```

The returned dict (`"levels": pre.levels_payload`) is unchanged.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py tests/modules/runs/application/services/test_live_board_service.py`
Expected: PASS, every test. In particular `test_the_board_child_writes_the_envelope_a_foreground_board_run_answers`,
`test_a_base_exception_from_one_milestone_ends_the_board_and_propagates` and the adopted-wait tests
(`test_an_adopted_milestone_is_never_run_and_an_independent_one_runs`,
`test_a_dependent_of_an_adopted_milestone_waits_while_its_run_is_live_then_runs`) pass unchanged. If any other existing
test fails, stop and diagnose (superpowers:systematic-debugging); never loosen it.

- [ ] **Step 6: Run the gates**

Run: `timeout 1800 uv run pytest -q -n 4`, then `uv run ruff check`, then `uv run xarch check --strict`.
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/board_run_service.py \
  unlit/modules/runs/application/services/detach_board_service.py \
  tests/modules/runs/application/services/test_board_run_service.py \
  tests/modules/runs/application/services/test_detach_board_service.py
git commit -m "feat(runs): run --board and the detached board run use the live engine

Carried to the live contract (changed expectations, none deleted or loosened):
test_a_board_with_nothing_open_is_ok_and_runs_nothing,
test_a_board_of_adopted_milestones_only_waits_for_them_and_reports,
test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run,
test_engine_gives_the_payload_run_gives,
test_a_board_with_nothing_open_still_hands_off,
test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope[milestone-raises],
test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope[late-claim]."
```

---

## Self-review (against the spec)

- §2.1 constructor → Task 1 Step 3. §2.2 fixed engine unchanged, `live` never called → Task 1 Step 3, pinned by Task 1
  row `an_empty_preflight` and the unchanged `test_an_empty_preflight_answers_inside_a_running_loop_without_starting_one`.
  §2.2 live items 1-5 (given dict, empty preflight runs the loop, payload keys/order, launch-then-joined, `ok`,
  errors propagate, docstring) → Task 1 Step 3; pinned by Task 1's live-payload test, Task 2's carried tests and
  `test_a_base_exception_from_one_milestone_ends_the_board_and_propagates`.
- §2.3 `run` → Task 2 Step 3, pinned by `test_run_takes_a_milestone_added_while_the_board_runs`.
- §2.4 detached child, returned `levels` unchanged, docstring → Task 2 Step 4, pinned by `test_a_detached_board_run_is_live`.
- §2.5 wiring in `app.py` and `wired.py` → Task 1 Steps 4-5.
- §3 carried tests: `recording` (Task 1 Step 1) and all eight carried expectations (Task 2 Step 1).
- §4.1-§4.4 → Task 2, Task 1, Task 1, Task 2. §4.2 runs through `engine(..., branch_prefix_of=...)` rather than `run`
  so Task 1 is green on its own; §4.1 proves `run` passes the reader.
- Task split moved (see "Deviation"); every task green on its own.
- The carried detach test checks `data.changes` *holds* the `set_aside` change (spec wording), since the same pick
  may also append `board_plan_diff` changes (for example `dropped`) for the set-aside milestone.

---

## Appendix: the spec, verbatim

## A8: runs: wire the live engine (design spec)

Card `e22c344a`, plan task A8 of Milestone 1, Story A. Parent design: `docs/superpowers/specs/2026-12-26-live-board-design.md`
(only on branch `docs/live-board-spec`; read with `git show docs/live-board-spec:<path>`), cited below as **P**. Parent
plan: `docs/superpowers/plans/2026-12-26-live-board.md` on the same branch, cited as **PP**.

### 1. Goal

`unlit run --board` and the detached board run use the live loop (`LiveBoardService`, finished by A5 to A7). A call of
`BoardRunService.engine` that does not give `branch_prefix_of` is the fixed engine of today, unchanged.

Inherited:

- P §2 lines 29-30: "the live engine is opt-in: `BoardRunService.engine` is live when given `branch_prefix_of` (`run`
  and the detached run give it). Without it the engine is the fixed engine of today, so every existing test keeps its
  contract."
- P §3 lines 63-66: the payload gets `changes`, `[{"change", "milestone_id", "detail"}]`; "`milestones` keeps launch
  order, joined milestones after."
- P §6 decision 4, line 109: "The fixed engine stays behind the missing `branch_prefix_of`; no existing test is
  weakened."
- PP Task A8, lines 163-173: the contract `engine(pre, *, branch_prefix_of=None, ...)` and the four new tests.
- PP Global constraints, lines 26-34: no existing test deleted or weakened; tests run real code wired by `bootstrap/`;
  no wall-clock wait (the pause is the injected `Pause`); a task that changes a constructor also changes `wired.py`
  and the direct construction in `test_board_run_service.py`.

### 2. Observable behavior

#### 2.1 `BoardRunService` construction

`BoardRunService(preflight, milestones, graph, pause, live)`: a fifth positional collaborator `live: LiveBoardService`,
appended last. Construction still does nothing.

#### 2.2 `BoardRunService.engine(pre, *, branch_prefix_of=None, <run arguments as today>)`

**`branch_prefix_of` is `None` (the fixed engine).** Behavior, payload and errors are exactly today's, byte for byte:
`{"ok", "board": True, "levels": pre.levels_payload, "milestones"}`, no `changes` key; with no open milestone it
answers `{"ok": True, "board": True, "levels": pre.levels_payload, "milestones": []}` without starting an event loop
(so it also answers inside a running loop). `live` is never called.

**`branch_prefix_of` is given (the live engine).**

1. The engine builds the same `given` dict the fixed engine builds today (the run arguments, `max_concurrent` taken
   from `pre.max_concurrent`) and runs `live.run(pre, given, branch_prefix_of=branch_prefix_of)` in one
   `asyncio.run`. The fixed graph (`graph`, `_board`) is not used.
2. **An empty preflight still runs the loop.** With `pre.milestones` empty the live engine does not take the early
   return: the loop's first pick re-reads the board, so a milestone added between the preflight and that pick joins.
   On a board that stays empty the answer is `{"ok": True, "board": True, "levels": [], "milestones": [], "changes":
   []}`. (Decision for this card; the card is silent. Consequence: the live engine cannot be called inside a running
   event loop; no caller in `unlit/` does.)
3. The answer is
   `{"ok", "board": True, "levels", "milestones", "changes"}`, keys in that order:
   - `levels`: the `levels_payload` of the loop's answer `plan` (the last plan whose re-read answered; `pre` when none
     did). Note: a milestone that ended `done` is no longer open, so after a clean run the last plan is usually empty
     and `levels` is `[]`. This is the card's contract (PP line 169) and is pinned on purpose; see §6 Q1.
   - `milestones`: the loop's `entries`, ordered **launch order, joined after** (P §3 line 66): first every id of
     `pre.milestones` that has an entry, in `pre.milestones` order; then every other id of the loop's `order`, in
     that order (milestones that joined after launch). A launch milestone dropped before it started has no entry and
     is absent.
   - `changes`: the loop's `changes`, unchanged.
   - `ok`: true only when every entry of `milestones` has `status == "done"` (an empty list is `ok`). A `blocked`
     entry, `blocked_by` or `reason`, is not `done`.
4. Errors: whatever `live.run` raises propagates unchanged (a `BaseException` that is not an `Exception` from a
   milestone, a re-read or a comment); nothing is answered. A re-read that raises an `Exception` does not raise: the
   loop freezes the board and records it in `changes` (A7's contract).
5. The docstring of `engine` states both contracts (contract only, no history).

#### 2.3 `BoardRunService.run`

Unchanged except: it passes its own `branch_prefix_of` to `engine`, so a foreground `unlit run --board` is live. The
board preflight, its refusals and their propagation are unchanged.

#### 2.4 `DetachBoardService.run`

Unchanged except: the child's `body()` calls `self._boards.engine(pre, branch_prefix_of=branch_prefix_of, ...)`, so the
detached child runs the live engine on the parent's preflight. The returned dict is unchanged, `levels` staying
`pre.levels_payload` (the launch plan; the live levels arrive only in the report). The report is `ok_report` of the
live payload, so its `data` carries `changes`. `REPORTED_ERRORS` handling is unchanged. The docstring says the child
runs the live engine (the board read again at every pick; no claim check at launch since the parent checked).

#### 2.5 Wiring

- `unlit/bootstrap/app.py` (around line 820): the `BoardMilestoneService` is built once into a local and handed to both
  `BoardRunService` and `LiveBoardService(board_preflights, <that BoardMilestoneService>, ports.board, asyncio.sleep)`,
  the latter as `BoardRunService`'s last argument. `DetachBoardService` needs no change.
- `tests/modules/runs/application/wired.py`, `Wired.board_runs(statuses, pause)`: same shape; one
  `BoardMilestoneService` shared by both, `LiveBoardService(self.board_preflights(), milestones,
  self.app.ports.runs.board, pause or endless)`. Its docstring names the live collaborator. `detach_boards()` follows
  unchanged.

### 3. Existing tests whose contract changes (CARRY RULE)

`run` and the detached child become live, so the existing tests that go through them now pin the live engine. Measured
by wiring the change on this branch and running the three files: 9 tests fail, all from a contract the card changes;
every other existing test passes unchanged. Each is updated by a changed expectation, never deleted or loosened, and
the implementer names each in the card's commit message:

`tests/modules/runs/application/services/test_board_run_service.py`

| Test or helper | Change |
| --- | --- |
| `recording(...)` (direct construction, ~line 144) | Builds one `BoardMilestoneService` (the recording milestone run, `statuses`, `pause`) and passes it to both `BoardRunService` and `LiveBoardService(w.board_preflights(), <it>, w.app.ports.runs.board, loop)`. New keyword `loop: Pause = endless`, the live loop's own pause, documented in the docstring. With `endless` the loop wakes only when a run ends, so the adopted-wait tests' exact `("pause", "")` logs keep counting only the adopted wait's polls. Sharing `pause` with the loop instead makes those logs hold the loop's polls too (measured), so do not. |
| `test_a_board_with_nothing_open_is_ok_and_runs_nothing` | Expected payload gains `"changes": []`. |
| `test_a_board_of_adopted_milestones_only_waits_for_them_and_reports` | Expected payload gains `"changes": []`. Nothing else changes. |
| `test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run` | `payload["levels"]` is now the last plan's, `[]` on this board (every milestone ended `done`). Milestone order and run records unchanged. The launch-levels expectation for the fixed engine moves to the new fixed-engine test (§4.3, row 1). |
| `test_engine_gives_the_payload_run_gives` | `engine(preflight(second), branch_prefix_of=a_board_prefix, commands=VERIFIED)`: engine given what `run` gives still answers what `run` answers. |

The adopted tests `test_an_adopted_milestone_is_never_run_and_an_independent_one_runs` and
`test_a_dependent_of_an_adopted_milestone_waits_while_its_run_is_live_then_runs` pass unchanged once `recording`
gives the loop `endless`; they need no edit.

`tests/modules/runs/application/services/test_detach_board_service.py`

| Test | Change |
| --- | --- |
| `test_a_board_with_nothing_open_still_hands_off` | Report `data` gains `"changes": []`. |
| `test_the_board_child_reports_an_escalated_milestone_inside_an_ok_envelope`, rows `milestone-raises`, `late-claim` | The child's first pick re-reads the board, so a milestone spoiled after the parent's preflight (a second parallel subtask, or a foreign claim) is **set aside**, not dispatched and escalated (P §3 lines 45-48, 53-55). New expectation: envelope `ok` true, `data.ok` false, ids `[first, second]` (launch order), `entries[0] == {"milestone_id": first, "status": "blocked", "reason": <text starting with the row's error prefix>}`, `entries[1] == {"milestone_id": second, "status": "blocked", "blocked_by": [first]}`, and `data.changes` holds `{"change": "set_aside", "milestone_id": first, "detail": <that reason>}`. **The name stays**: `docs/project/engine-test-map/test_orchestrate.md:731` names it, and `tests/architecture/test_map_rows_name_real_tests.py` requires that. The mismatch between the name and the new expectation is handed to F1 (§5). |

The fixed engine's escalation (`error` entry) stays pinned by
`test_a_milestone_that_raises_is_escalated_and_blocks_only_its_dependents`, which calls `engine(pre)` directly and is
not changed.

### 4. New tests

All real code wired by bootstrap (`wired`, `added`, `marked`), only edges faked; no wall-clock wait: the live loop's
pause is `endless` (it wakes when a run ends). A mid-run board change is made from the `gate` hook of `recording`,
which runs after the loop dispatched the milestone and before its milestone run starts: deterministic, no scripted
yields.

Tier: all four are **application-tier use-case tests** (`tests/modules/runs/application/services/`) because the card
changes the composition of two use-case services and the wiring; the loop's own rules are already pinned by
`test_live_board_service.py` (A5 to A7) and are not re-tested here. Each is one Given/When/Then; where rows are given
they are a `pytest.param(..., id=...)` table.

#### 4.1 `test_run_takes_a_milestone_added_while_the_board_runs` (test_board_run_service.py)

Given the board `a_board((1, ()))` and `recording(w, calls, log, gate=g)` where `g(m1)` adds `a_milestone(2)` to the
board (once), when `run_board(w, service)` runs, then Milestone 2 is run through the milestone run after Milestone 1
(`log == [("run", m1), ("run", m2)]`), both entries are `done`, `payload["ok"]` is true and both runs are recorded.
Proves `run` passes `branch_prefix_of` (the fixed engine would never see Milestone 2).

#### 4.2 `test_the_live_payload_lists_the_changes_and_the_joined_milestone_last` (test_board_run_service.py)

Given `a_board((1, ()), (2, ()))` and a `gate` that, on Milestone 1, adds `a_milestone(3)` (once), when the board runs,
then the payload is exactly

```
{"ok": True, "board": True, "levels": [], "milestones": [<m1 entry>, <m2 entry>, <m3 entry>],
 "changes": [{"change": "joined", "milestone_id": m3, "detail": ""}]}
```

compared as `(list(payload), payload["ok"], payload["levels"], statuses(payload), payload["changes"])` ==
`(["ok", "board", "levels", "milestones", "changes"], True, [], [(m1, "done"), (m2, "done"), (m3, "done")], [...])`.
Proves the key set and order, launch order then joined, `changes` passed through, and `levels` being the last plan's.

#### 4.3 `test_engine_without_a_prefix_reader_is_the_fixed_engine` (test_board_run_service.py)

Table, one row per case, `engine(pre, commands=VERIFIED)` with no `branch_prefix_of`:

| id | Given | Then |
| --- | --- | --- |
| `a_milestone_added_after_the_preflight` | `a_board((1, ()), (2, (1,)))`, `pre = preflight(w)`, then `added(w, a_milestone(3))` | `(list(payload), payload["ok"], payload["levels"], statuses(payload))` == `(["ok", "board", "levels", "milestones"], True, [{"level": 0, "milestones": [m1]}, {"level": 1, "milestones": [m2]}], [(m1, "done"), (m2, "done")])`, and Milestone 3 has no run (`w.run(mint_run_id(m3, NOW)) is None`) |
| `an_empty_preflight` | `a_board()`, `pre = preflight(w)`, then `added(w, a_milestone(1))` | payload `== {"ok": True, "board": True, "levels": [], "milestones": []}` exactly, and `recorded(w) == []` |

In both rows the absent `changes` key and the never-run added milestone show the live loop was not used (it would
have joined the added milestone). The launch levels pinned by row 1 are the expectation carried out of
`test_the_payload_has_one_entry_per_milestone_in_level_order_and_no_board_run`. Proves P §2 lines 29-30 and P §6
decision 4.

#### 4.4 `test_a_detached_board_run_is_live` (test_detach_board_service.py)

Given `a_board((1, ()))`, `detach_board(w, **VERIFIED)` (the parent's preflight sees only Milestone 1), then
`added(w, a_milestone(2))` before the child runs, when `the_child(w)` runs, then the report's `data` has
`milestones` ids `[m1, m2]`, both `done`, `ok` true, and `changes == [{"change": "joined", "milestone_id": m2,
"detail": ""}]`; the parent's returned `levels` is the launch plan's (`[{"level": 0, "milestones": [m1]}]`). The
added milestone's ids fall on `DIRECTORIES`' second milestone (`00000005`) with `SPREAD_UUIDS`, so its worktrees are
held. Proves `DetachBoardService.run` passes `branch_prefix_of`.

Run in steps (STEP LIMIT RULE):
`uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py tests/modules/runs/application/services/test_live_board_service.py`,
`uv run ruff check`, `uv run xarch check --strict`.

### 5. Out of scope

- Live plain runs: `--milestone`, `--story`, `--card` (P §7 line 115; card).
- Any change to `LiveBoardService`, `BoardMilestoneService`, `board_preflight_service.py` or their tests (A2 to A7).
- README and `docs/project/engine-deviations.md`, including the deviation that a milestone spoiled after the
  preflight is now set aside instead of escalated, the `levels` meaning in the live payload, and the engine-test-map
  row `test_orchestrate.md:731` whose test name says "escalated" (all **F1**).
- Story D (stale plan files), Story E (note card), Phase 2 (P §8).
- Release, tag, version bump, reinstall, push.

### 6. Open questions for the owner (the spec assumes the first answer)

1. **`levels` after a clean run is `[]`.** The card fixes `levels` as the last plan's `levels_payload`; the last
   re-read happens after the last run ends, when every `done` milestone has left the open set. Keep (pinned by §4.2 and
   the carried level-order test), or later report the launch plan's levels plus joined ones? A change would be its own
   card.
2. **Live engine with an empty preflight runs the loop** (§2.2 item 2) rather than answering at once. Keep.

### 7. For the planner

Plan format: `## methodology: writing-plans.md` of the brief. Size about 220 lines, 6 files, within SIZE (300 lines,
10 files). Two tasks, each green on its own:

**Task 1: the live engine in `BoardRunService` and its wiring.**
- Modify `unlit/modules/runs/application/services/board_run_service.py` (`__init__`, `run` line 68, `engine` lines
  81-163), `unlit/bootstrap/app.py` (~lines 125-133 imports, 820-823), `tests/modules/runs/application/wired.py`
  (`board_runs`, ~line 309), `tests/modules/runs/application/services/test_board_run_service.py` (`recording`, the
  four carried tests of §3, new tests §4.1-4.3).
- Interfaces: consumes `LiveBoardService.run(pre, given, *, branch_prefix_of) -> {"entries", "order", "changes",
  "plan"}` (`live_board_service.py:39`). Produces `BoardRunService(preflight, milestones, graph, pause, live)` and
  `engine(pre, *, branch_prefix_of: Callable[[CardNode], str] | None = None, ...) -> dict[str, Any]`.
- Note: `DetachBoardService` still calls `engine` without the reader after Task 1, so the detach tests stay green.

**Task 2: the detached board run is live.**
- Modify `unlit/modules/runs/application/services/detach_board_service.py` (`body()` line 68, docstring lines 56-59),
  `tests/modules/runs/application/services/test_detach_board_service.py` (the two carried tests of §3, new test §4.4).

#### Global constraints (verbatim from the card and PP lines 21-37)

- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code wired by `bootstrap/`; only edges are faked. A use case's test is one Given/When/Then table
  with an `id` per row. No wall-clock wait: the loop's pause is the injected `Pause`.
- Never loosen the profile, a guard, a gate or an existing test. No existing test is deleted or weakened.
- Temporary files only through `tmp_path` or `tempfile`. Never edit `tests/recordings/`.
- At most about 300 lines of code and tests and about 10 files.
- Gates when the card ends: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.

#### Review Focus (inputs no listed test exercises that most likely bite a user)

1. A launch milestone loses its launch position: a milestone in `pre` that the loop **set aside** (not started) must
   still appear in launch position, not after the blocked ones; pinned by the carried detach test (`[first, second]`).
2. `ok` with only blocked entries must be false (the carried detach test pins `data.ok` false).
3. The fixed engine must never touch `live` even when `pre.milestones` is empty (row `an_empty_preflight`, §4.3).
4. The detached parent's returned `levels` stays the launch plan's, not `[]` (§4.4 asserts it).
5. A `BaseException` from a milestone under the live engine propagates through `run` with no answer: already pinned by
   `test_a_base_exception_from_one_milestone_ends_the_board_and_propagates` (passes unchanged under the live engine,
   measured); keep it green, do not add a duplicate.
<!-- task-pipeline: validated -->
