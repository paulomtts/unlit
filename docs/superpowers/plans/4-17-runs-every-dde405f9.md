# 4.17 runs: every milestone run follows its board — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Every milestone run (attached, inside a board run, detached, resumed) plans again when its board changes,
by wiring the existing `ReplanService` into the one engine `bootstrap/` builds, and making the test program
(`Wired`) build the same wiring by default.

**Architecture:** Two wiring changes, no new service. `tests/modules/runs/application/wired.py` gives
`Wired.engine`, `Wired.milestone_runs` and `Wired.board_runs` a `replans` argument whose default `"wired"` builds
`self.replans()` and whose explicit `None` builds no replan. `unlit/bootstrap/app.py` `_runs` builds
`milestone_preflights` before `engine` and hands the engine
`ReplanService(milestone_preflights, ports.board, ports.records, asyncio.sleep, PlanWatchService, clock)`. The engine
already drops the replan for a story run. The engine test's `drive` helper hands its `replans` straight on, so
its `None` keeps meaning no replan (spec §5, D1).

**Tech Stack:** Python 3.13, pytest (`pytest-xdist`), real `git` in a sandbox, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-17-runs-every-dde405f9.md` (copied in full below, before the tasks).

## Global Constraints

- `R-SCOPE`: every milestone run has the feature; a story run and a card run plan once.
- `R-SAME`: no event kind, run status, command, exit code or stored field changes; a run whose board did not change
  writes the rows and events it writes today.
- D6: `bootstrap/` gives the engine the replan service; nothing is opt-in at the command line; in code it is opt-in by
  wiring (`replans=None` behaves as before). Cost: one more read of the milestone's tree before each card starts.
- 8.1: `tests/modules/runs/application/wired.py` — `Wired.engine` builds the engine with a `ReplanService`, as
  `bootstrap/` does.
- 6.3 "A board run": `LiveBoardService`, `BoardPreflightService`, `BoardMilestoneService`, `BoardRunService` are not
  changed; the replan does not take `MilestoneRunService._starting`.
- Plan card 4.15: `milestone_preflights` built before `engine`; nothing else moves; one engine object shared by
  `MilestoneRunService`, `StoryRunService`, `DetachRunService` and the board run.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Tests run real wiring and fake only edges; no sleeps, no wall clock; nothing added to `tests/fakes/`; nothing stored
  changes shape.
- In `tests/modules/runs/application/services/test_milestone_engine_service.py` change only `drive`'s body and
  docstring (spec §5, D1); never edit `tests/recordings/`, `tests/architecture/`, `tests/fakes/`, `pyproject.toml`,
  `uv.lock`.
- Never loosen or edit an existing test's assertion to make it pass.
- Size: `git diff -M --numstat` (plans and specs not counted): aim 300 changed lines, **stop above 400**.
- STEP LIMIT: never run the whole suite or a whole folder inside a step; run one test file at a time with
  `timeout 600 uv run pytest -q <file>`; the verify step runs the gates.

## Review Focus

1. A milestone run whose board did not change still matches every exact-row and exact-report test (B4, R-SAME):
   pinned by the existing rows of `test_run.py` ("a clean milestone run is reported" compares the whole report) and
   every existing test of the files run in Task 1 Steps 5-6 and Task 2 Step 5, which now all run with the wired replan.
2. `replans=None` still means "no replan" at every level of `Wired` (W1-W3): pinned by the `without_replans` case of
   the parametrized T2 in Task 1 (`w.board_runs(replans=None)` reaches `milestone_runs` and `engine`; the added card
   is not built).
3. A story run through the wired engine still plans once (B3): pinned by the `story` case of the parametrized T1 in
   Task 2 (through the real controller, the added card is never launched).
4. The real-controller test never reaches the real `asyncio.sleep` pause (E2): T1 adds a well-shaped card
   (`blocked_by=["a2"]`), which the replan accepts at once; a refused board would make T1 hang, so T1 finishing
   under `timeout` pins it. T2 likewise adds `Story 1 subtask 2` blocked by `Story 1 subtask 1`: an unordered sibling
   is refused (`SiblingsUnordered`), would wait, and `unscripted` would fail the test.
5. The board run's `changes` stays empty when only a milestone's inside changes (6.3 "A board run"): pinned by T2's
   `payload["changes"] == []`.

## The engine test's `drive` helper (spec §5, D1)

`test_milestone_engine_service.py`'s `drive(...)` (lines 152-165) builds `w.engine(supervisors, workflow_digests,
integrations)` with no `replans` whenever its own `replans` is `None`. Once `Wired.engine` defaults to the wired
replan, that call would build one, and `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch`
(line 1609) and `test_an_engine_with_no_replans_plans_once` (line 1778) fail (the plan critic ran them). Task 1
Step 3 therefore also makes `drive` hand its `replans` straight to `w.engine(...)`, so `drive`'s default `None` keeps
meaning "no replan". That is the helper's body and docstring only; no test and no assertion of the file changes.

---

## The spec (copied verbatim from `docs/superpowers/specs/4-17-runs-every-dde405f9.md`)

> # 4.17 runs: every milestone run follows its board — design spec
>
> > Decision of the manager (2026-12-29), wins over every other text: this card also changes ONE test helper, `drive` in `tests/modules/runs/application/services/test_milestone_engine_service.py`. It passes its `replans` straight to `w.engine(...)`, also when it is `None`, so that a test asking for no replans really gets none now that the wired engine has one by default. Its docstring follows. No assertion and no other test in that file changes; `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch` and `test_an_engine_with_no_replans_plans_once` must pass as they are. If `Wired.engine` cannot tell "none given" from `None`, give it a sentinel default in `wired.py`.
>
> Card `dde405f9` (plan card 4.15 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
> `docs/live-board-3-spec`, line 825). Kind: behavior. Plan-Key `live-board-3/wiring`. Estimate about 180 counted lines.
>
> ## 1. Goal
>
> Every milestone run plans again when its board changes: `unlit run --milestone`, each milestone of
> `unlit run --board`, a detached milestone run and `unlit resume` of a milestone (attached or `--detach`). Story runs
> and card runs still plan once. The replan service exists already (`ReplanService`, `PlanWatchService`); the engine
> already accepts it (`MilestoneEngineService(..., replans=None)`). This card only wires it in `bootstrap/` and makes the
> test program build the same wiring by default.
>
> ## 2. Inherited constraints
>
> | Constraint | Source |
> |---|---|
> | `R-SCOPE`: every milestone run has the feature; a story run and a card run plan once. | design `2026-12-28-live-board-3-design.md` l.227 |
> | `R-SAME`: no event kind, run status, command, exit code or stored field changes; a run whose board did not change writes the rows and events it writes today (two exceptions, both owned by other cards: a resumed story on a merged base whose first card is finished builds no base; a story a kill left `started` with every card built is written `done`). | design l.228 |
> | D6: `bootstrap/` gives the engine the replan service; nothing is opt-in at the command line; in code it is opt-in by wiring (`replans=None` behaves as before). Cost: one more read of the milestone's tree before each card starts. | design l.384-388 |
> | 8.1: `tests/modules/runs/application/wired.py` — `Wired.engine` builds the engine with a `ReplanService`, as `bootstrap/` does. | design l.756 ff. (table row "wired.py") |
> | 6.3 "A board run": each milestone of a board run plans again by itself in the one event loop; `LiveBoardService`, `BoardPreflightService`, `BoardMilestoneService`, `BoardRunService` are not changed; the replan does not take `MilestoneRunService._starting`. | design l.623 ff., paragraph "A board run" |
> | 6.3 "Replan loops that make no progress": a second round needs a second change by a person; no write of the run is drift. | design §6.3, last paragraph |
> | Plan card 4.15: `milestone_preflights` built before `engine`; nothing else moves; the engine object is the one `MilestoneRunService`, `StoryRunService`, `DetachRunService` and the board run share. | plan l.825-845 |
> | Card rules: no `#` comments; docstrings state the contract only; tests run real wiring and fake only edges; no sleeps or wall clock; nothing added to `tests/fakes/`; nothing stored changes shape; stop at more than 400 changed lines. | card description, "Rules" and "Safety" |
>
> Where the card differs from the plan or the design, the card is right.
>
> ## 3. Observable behavior
>
> ### 3.1 Production wiring (`unlit/bootstrap/app.py`, `_runs`)
>
> - B1. The engine every milestone run uses holds
>   `ReplanService(milestone_preflights, ports.board, ports.records, asyncio.sleep, PlanWatchService, clock)`.
>   `milestone_preflights` is the same `MilestonePreflightService` object `MilestoneRunService` and
>   `DetachRunService` already receive; it is now built before the engine. No other statement of `_runs` moves, is
>   added or removed, besides the two imports (`ReplanService`, `PlanWatchService`).
> - B2. One engine object, so: an attached milestone run, each milestone of a board run (through
>   `milestones.run_async` → `BoardMilestoneService`), a detached milestone run, and `unlit resume` of a milestone run
>   (attached or `--detach`) all replan.
> - B3. A story run keeps planning once: the engine already drops replans when `config.story_id` is set
>   (`milestone_engine_service.py` l.355, l.378). Nothing changes there. A card run does not use the engine.
> - B4. A milestone run whose board does not change during the run (R-SAME): the same run rows, story rows, subtask
>   rows, events, comments, report and exit code as today. The only difference is one more read of the board before
>   each card; that read writes nothing.
> - B5. A milestone run whose board gains a card in a running story while the run is live: the card is planned,
>   launched once and built, and its id is in the `done` report's `completed`.
> - B6. No new command, option, exit code, event kind, run status, field, table or migration.
>
> ### 3.2 Test program (`tests/modules/runs/application/wired.py`)
>
> - W1. `Wired.engine(supervisors=None, workflow_digests=None, integrations=None, replans="wired")`:
>   `replans` is typed `ReplanService | None | Literal["wired"]`. `"wired"` (the default) builds `self.replans()`, the
>   replan `bootstrap/` builds (its pause `unscripted(self)`, so a run that waits for its board in a test that scripted
>   no wait fails that test). An explicit `ReplanService` is used as given. An explicit `None` builds an engine with no
>   replan, as today.
> - W2. `Wired.milestone_runs(supervisors=None, replans="wired")` hands `replans` to `self.engine(supervisors,
>   replans=replans)`.
> - W3. `Wired.board_runs(statuses=None, pause=None, replans="wired")` hands `replans` to
>   `self.milestone_runs(replans=replans)`.
> - W4. Every other builder of `Wired` that calls `engine()` or `milestone_runs()` with no `replans` (`story_runs`,
>   `resumes`, the detached builders) gets the wired replan, as `bootstrap/` does.
> - W5. The docstrings of `engine`, `milestone_runs` and `board_runs` say what each default and `None` mean; the
>   current "none when none is given" is replaced.
> - W6. `Literal` joins the existing `from typing import Any` import.
>
> ### 3.3 Error paths
>
> - E1. A replan that has to wait for its board in a test built through `Wired` with no scripted pause fails that test
>   (via `unscripted`), never hangs the suite.
> - E2. A run driven through the real controller (`w.runs`, built by `bootstrap/`) pauses with the real
>   `asyncio.sleep`. The new `test_run.py` case must therefore change the board only in a way the replan accepts at
>   once (a valid card added under a running story), so no wait happens.
> - E3. Nothing in this card adds an error type, a refusal or a message.
>
> ## 4. Tests
>
> | # | Test | File | Tier | Why this tier |
> |---|---|---|---|---|
> | T1 | `test_a_milestone_run_takes_a_card_added_while_it_runs` (name free; one case): through `w.runs.run(StartRun(RunMilestone(w.ids["M"], PREFIX), ...))`; board `a_board(a_story("A", "a1", "a2"))` of `milestone_program.py`; from `("a1", "implement")` an effect calls `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))`; the answer is `RunReported` and its report's `completed` contains `w.ids["a3"]` (the id `added` gave, put in `w.ids` by `joined`, never `card(n)`); `a3` is launched once (count its phases with `phases(w)`). | `tests/modules/runs/application/test_run.py` | Integration | Proves B1/B2 through the real controller and the real `bootstrap/` wiring, the only place that shows production gets the replan. |
> | T2 | `test_a_board_run_takes_a_card_added_inside_a_running_milestone`: a board run (`run_board(w)` over `w.board_runs()`); from an agent phase of a card of Milestone 1 an effect calls `joined(w, <new subtask under that milestone's story>, prefix=a_prefix(milestone(w, 1)))`; the payload's `ok` is true, `changes` is empty, and the new card is built (in Milestone 1's entry or run as completed, read from the store or report). | `tests/modules/runs/application/services/test_board_run_service.py` | Service (application, wired) | Proves 6.3 "A board run": a milestone inside a board run replans by itself and the board loop sees no change (`changes` empty). |
> | T3 | Every existing test of the files named in §6, unchanged. | the named files | as they are | Proves B4/R-SAME and W1-W4: they now all run with the wired replan. |
>
> Test rules: the board change is made from inside an agent's phase with `playing(w, calls={(title, phase): effect})`
> (keyed by titles `w.ids` holds when `playing` is called); only one card changes the board at a time; no sleep, no
> wall clock; with two lanes, order them with `Held` or an event set by another phase, waited at most `HANG_GUARD`,
> and assert it was set. `test_board_run_service.py`'s own `a_board` seeds `Milestone n` / `Story n` /
> `Story n subtask 1`; T2 uses those titles (`CardSeed("Story 1 subtask 2", parent="Story 1")` or similar) and imports
> `playing`, `joined` (and `phases` if used) from `tests/modules/runs/application/services/milestone_program.py`. The
> new worktree must be held: `joined` registers it under the prefix it is given, which is why the prefix must be
> `a_prefix(milestone(w, 1))`.
>
> ## 5. The engine test's `drive` helper (part of this card)
>
> `tests/modules/runs/application/services/test_milestone_engine_service.py` `drive(...)` (l.152-165) calls
> `w.engine(supervisors, workflow_digests, integrations)` — with no `replans` — whenever its own `replans` is `None`,
> its default. After W1 that call would build the wired replan. The plan critic applied W1 and ran the file: two
> existing tests fail, `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch` (l.1609, asserts `a3` is
> not launched and no `watch`) and `test_an_engine_with_no_replans_plans_once` (l.1778, `drive(..., replans=None)`).
> Both mean "no replans", which the card itself requires to keep its meaning ("`replans=None` must still mean no
> replans").
>
> - D1. So this card also changes that one helper: `drive` hands its `replans` straight on,
>   `engine = w.engine(supervisors, workflow_digests, integrations, replans)`, and its docstring says no replan is built
>   when none is given. Every call of `drive` keeps its meaning: with no `replans` or with `replans=None` it builds no
>   replan, as today; with a replan it passes that replan, as today. No test, no assertion and no other line of the file
>   changes.
> - Why this is in scope: it is a fifth file beside the card's four, but it is the obvious fix of a helper whose meaning
>   the card's own wiring change would otherwise alter (`CLAUDE.md`: an obvious, fixable issue is fixed). It works
>   around no failing test: no expectation is touched, and the helper keeps the contract it has today. About 4 lines.
> - If any test of that file still fails after D1, stop and report which test and what it shows.
>
> Other callers to watch (they now replan; one more board read per card, which must not change rows or events):
> `test_resume_after_an_edit.py` (many `w.milestone_runs(...).run(...)`), `test_resume.py`, `test_missed_marks.py`,
> `test_milestone_run_service.py`, `test_board_run_service.py`, `test_run.py` (its `a clean milestone run is reported`
> row compares the whole report and now runs with the real `asyncio.sleep` pause), `test_wired.py` l.209-212.
>
> ## 6. Out of scope
>
> - `LiveBoardService`, `BoardPreflightService`, `BoardMilestoneService`, `BoardRunService` (6.3 "A board run").
> - `MilestoneEngineService`, `ReplanService`, `PlanWatchService`, `SuperviseService`, `LaneService`,
>   `MilestonePreflightService` (card 3.2 only), `models.py`, `runstore/domain/`, and every file the card lists as not
>   to be edited.
> - The README text of design 8.1 and the two R-SAME exceptions: sibling cards.
> - Card 4.18 (plan 4.16): tests of renames, merged bases and a cancellation over whole runs.
> - Any CLI option, `pyproject.toml`, `uv.lock`, `tests/fakes/`, `tests/architecture/`, `architecture/`, `ruff.toml`,
>   `tests/recordings/`.
> - Every line of `test_milestone_engine_service.py` other than `drive`'s body and docstring (see §5).
>
> ## 7. Handoff to the planner
>
> Plan file: `docs/superpowers/plans/` per the writing-plans format, header and Global Constraints copied from §2.
> Suggested tasks (each green on its own, TDD):
>
> 1. **Wiring of the test program** — `wired.py` W1-W6 and `drive` D1 (§5). Then run, one file at a time:
>    `test_wired.py`, `test_milestone_engine_service.py`, `test_milestone_run_service.py`, `test_resume.py`,
>    `test_resume_after_an_edit.py`, `test_missed_marks.py`, `test_board_run_service.py`, `test_run.py`.
>    Any failure: stop and report.
> 2. **Board run takes an added card** — T2 first (it passes after task 1, since `w.board_runs()` now carries the
>    replan; write it, run it, confirm it fails with `replans=None` handed to `board_runs` if a red step is wanted,
>    then with the default).
> 3. **Production wiring** — T1 first (fails today: `a3` is not in `completed`), then the `app.py` change B1, then T1
>    passes; rerun `test_run.py`.
>
> Then `uv run ruff check` and `uv run xarch check --strict`. Never the whole suite or a whole folder inside a step.
>
> Review Focus candidates for the plan: (a) a run whose board did not change still matches every exact-row test
> (B4); (b) `replans=None` still means no replan at every level (W1-W3); (c) a story run through the wired engine still
> plans once (B3); (d) the real-controller test never reaches `asyncio.sleep` (E2); (e) the board run's
> `changes` stays empty when only a milestone's inside changes (T2).
>
> Size check: `git diff -M --numstat` (plans and specs not counted); aim 300, stop above 400.

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/runs/application/services/test_milestone_engine_service.py` | Modify `drive` (l.152-165): body and docstring only | `drive` hands its `replans` on unchanged, so `None` keeps meaning no replan (D1). |
| `tests/modules/runs/application/wired.py` | Modify `Wired.engine` (l.298-315), `Wired.milestone_runs` (l.321-323), `Wired.board_runs` (l.325-338), the `typing` import (l.17) | The test program builds the engine with the replan `bootstrap/` builds, unless told `None`. |
| `tests/modules/runs/application/services/test_board_run_service.py` | Add one import line, two tests at the end | A milestone inside a board run replans by itself (T2), and `replans=None` still plans once. |
| `unlit/bootstrap/app.py` | Modify `_runs` (l.804-813) and two imports (l.142-147) | Production gives the one engine the replan. |
| `tests/modules/runs/application/test_run.py` | Add one import line, one parametrized test after `test_a_board_run_with_a_failed_milestone_is_still_reported` | Through the real controller and real `bootstrap/` wiring, a milestone run takes an added card; a story run does not (T1). |

Commit trailers: end every commit message with the trailers your brief asks for (on this branch, the `Plan-Hash`
trailer the run gives you, as the earlier commits `da8bfa80` and `6c449f3f` show).

---

### Task 1: The test program builds the wired replan by default; a board run's milestone takes an added card

**Files:**
- Modify: `tests/modules/runs/application/wired.py:17` (import), `:298-338` (`engine`, `milestone_runs`, `board_runs`)
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py:152-165` (`drive`, body and
  docstring only)
- Test: `tests/modules/runs/application/services/test_board_run_service.py` (append two tests, add one import)

**Interfaces:**
- Consumes (exist today): `Wired.replans(self, pause: Pause | None = None) -> ReplanService`
  (`wired.py:272`); from `tests/modules/runs/application/services/milestone_program.py`:
  `playing(w, plays=None, calls: Mapping[tuple[str, str], Callable[[], object]] | None = None) -> None`,
  `joined(w, *seeds: CardSeed, prefix: str = PREFIX) -> None`, `phases(w) -> list[tuple[str, str]]`; from
  `test_board_run_service.py`: `a_board(*milestones, done=(), **given) -> Wired`, `run_board(w, service=None,
  **overrides) -> dict`, `statuses(payload) -> list[tuple[str, str]]`, `milestone(w, n) -> str`,
  `a_prefix(card_id) -> str`.
- Produces:
  - `Wired.engine(self, supervisors=None, workflow_digests=None, integrations=None, replans: ReplanService | None | Literal["wired"] = "wired") -> MilestoneEngineService`
  - `Wired.milestone_runs(self, supervisors=None, replans: ReplanService | None | Literal["wired"] = "wired") -> MilestoneRunService`
  - `Wired.board_runs(self, statuses=None, pause=None, replans: ReplanService | None | Literal["wired"] = "wired") -> BoardRunService`
  - `"wired"` builds `self.replans()`; a `ReplanService` is used as given; `None` builds no replan.
  - Every other builder (`story_runs`, `resumes`, `detach_runs`, `detach_boards`) is not edited and so gets the
    wired replan through the defaults.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_board_run_service.py`, after the import block line
`from tests.modules.runs.application.wired import (...)` (it ends at line 24 with `)`), add this import line in
sorted position (before `from tests.modules.runs.application.wired import (`, since `services.milestone_program`
sorts before `wired`):

```python
from tests.modules.runs.application.services.milestone_program import joined, phases, playing
```

Append at the very end of the file:

```python
def adding_a_second_subtask(w: Wired) -> None:
    """While `Story 1 subtask 1` is implemented, `Story 1 subtask 2` joins `Story 1`, blocked by it, its worktrees held
    under `Milestone 1`'s prefix."""
    playing(w, calls={("Story 1 subtask 1", "implement"): lambda: joined(
        w, CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
        prefix=a_prefix(milestone(w, 1)),
    )})


def test_a_board_run_takes_a_card_added_inside_a_running_milestone():
    w = a_board((1, ()))
    adding_a_second_subtask(w)

    payload = run_board(w)

    assert (payload["ok"], statuses(payload), payload["changes"]) == (True, [(milestone(w, 1), "done")], [])
    assert (w.statuses()["Story 1 subtask 2"], phases(w).count(("Story 1 subtask 2", "implement"))) == ("done", 1)


def test_a_board_run_built_with_no_replans_leaves_a_card_added_inside_a_running_milestone():
    w = a_board((1, ()))
    adding_a_second_subtask(w)

    run_board(w, w.board_runs(replans=None))

    assert (w.statuses()["Story 1 subtask 2"], phases(w).count(("Story 1 subtask 2", "implement"))) == ("todo", 0)
```

Notes for the engineer:
- The added card is blocked by `Story 1 subtask 1` on purpose: a second sibling with no order is refused
  (`SiblingsUnordered`), the replan would wait, and `unscripted` would fail the test.
- `joined` must be given `prefix=a_prefix(milestone(w, 1))`: it holds the new card's worktrees under that prefix,
  and `a_board_prefix` (the prefix the board run uses) gives `p<first 8 of the id>`, the same string.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py -k "added_inside_a_running_milestone"`

Expected: 2 failed.
- `test_a_board_run_takes_a_card_added_inside_a_running_milestone`: the second assertion fails with
  `('todo', 0) != ('done', 1)` (today `board_runs()` builds no replan).
- `test_a_board_run_built_with_no_replans_leaves_a_card_added_inside_a_running_milestone`:
  `TypeError: Wired.board_runs() got an unexpected keyword argument 'replans'`.

If the first test fails on its first assertion instead, stop and report what `payload` holds.

- [ ] **Step 3: Write the implementation in `wired.py`**

Line 17, replace:

```python
from typing import Any
```

with:

```python
from typing import Any, Literal
```

Replace the whole `engine` method (lines 298-315) with:

```python
    def engine(
        self, supervisors: SuperviseFactory | None = None, workflow_digests: WorkflowDigests | None = None,
        integrations: IntegrationFactory | None = None, replans: ReplanService | None | Literal["wired"] = "wired",
    ) -> MilestoneEngineService:
        """An engine as `bootstrap/` builds it, its lanes' supervisor made by `supervisors` (`self.supervisors` when none is
        given), its workflows' digests answered by `workflow_digests` (the workflow steps' when none is given), its
        integration made by `integrations` (`self.integrations` when none is given) and its replan `replans`:
        `self.replans()`, the replan `bootstrap/` builds, for `"wired"`, the default; the given replan; or, for `None`,
        no replan, so a milestone run plans once."""
        ports = self.app.ports.runs
        comments = self._comments()
        return MilestoneEngineService(
            ports.records, PlanRecordService(ports.records), RepositoryUpkeepService(ports.steps),
            MarkRepairService(ports.records, ports.board, ports.steps), MilestoneResumeService(ports.records), comments,
            partial(RunCommentService, comments, self.fakes.clock),
            self.supervisors if supervisors is None else supervisors,
            self.integrations if integrations is None else integrations, self.fakes.clock,
            ports.steps.workflow_digests if workflow_digests is None else workflow_digests,
            self.replans() if replans == "wired" else replans,
        )
```

Replace the whole `milestone_runs` method (lines 321-323) with:

```python
    def milestone_runs(
        self, supervisors: SuperviseFactory | None = None, replans: ReplanService | None | Literal["wired"] = "wired",
    ) -> MilestoneRunService:
        """A milestone run over `milestone_preflights()` and `engine(supervisors, replans=replans)`: with the replan
        `bootstrap/` builds by default, with the given replan, or with no replan for `None`."""
        return MilestoneRunService(self.milestone_preflights(), self.engine(supervisors, replans=replans))
```

Replace the signature, docstring and first statement of `board_runs` (lines 325-331) so the whole method reads:

```python
    def board_runs(
        self, statuses: MilestoneStatuses | None = None, pause: Pause | None = None,
        replans: ReplanService | None | Literal["wired"] = "wired",
    ) -> BoardRunService:
        """A board run over `board_preflights()` and `milestone_runs(replans=replans)` (each milestone with the replan
        `bootstrap/` builds by default, with the given replan, or with no replan for `None`), re-reading blockers
        through `statuses` (the program's own when `None`) and pausing with `pause` (`endless` when `None`); its live
        engine is a `LiveBoardService` over `board_preflights()`, that same milestone run, the program's board and that
        pause."""
        milestones = BoardMilestoneService(
            self.milestone_runs(replans=replans).run_async, statuses or self.app.ports.runs.statuses, pause or endless,
        )
        return BoardRunService(
            self.board_preflights(),
            milestones,
            self.app.ports.runs.graph,
            pause or endless,
            LiveBoardService(self.board_preflights(), milestones, self.app.ports.runs.board, pause or endless),
        )
```

Then, in `tests/modules/runs/application/services/test_milestone_engine_service.py`, replace the docstring and the
`engine = (...)` statement of `drive` (lines 157-162):

```python
    """The report of the run `pre`, recorded and driven by one engine of `w`, built with `supervisors`, `integrations`,
    `workflow_digests` and, only when one is given, `replans`, with the suite `true` and `given`."""
    engine = (
        w.engine(supervisors, workflow_digests, integrations) if replans is None
        else w.engine(supervisors, workflow_digests, integrations, replans)
    )
```

with:

```python
    """The report of the run `pre`, recorded and driven by one engine of `w`, built with `supervisors`, `integrations`,
    `workflow_digests` and `replans` (no replan when none is given), with the suite `true` and `given`."""
    engine = w.engine(supervisors, workflow_digests, integrations, replans)
```

Change nothing else in that file: not the signature of `drive` (its `replans: ReplanService | None = None` stays),
no test, no assertion.

Do not touch `story_runs`, `resumes`, `detach_runs` or `detach_boards`: they call `engine()`, `milestone_runs()` and
`board_runs()` with no `replans`, so they get the wired replan, as `bootstrap/` does (W4).

- [ ] **Step 4: Run the new tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py -k "added_inside_a_running_milestone"`

Expected: 2 passed.

- [ ] **Step 5: Run the callers that now replan, one file at a time**

Run each, in this order, and note each result:

```bash
timeout 600 uv run pytest -q tests/modules/runs/application/test_wired.py
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_run_service.py
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py
timeout 600 uv run pytest -q tests/modules/runs/application/test_resume.py
timeout 600 uv run pytest -q tests/modules/runs/application/test_resume_after_an_edit.py
timeout 600 uv run pytest -q tests/modules/runs/application/test_missed_marks.py
timeout 600 uv run pytest -q tests/modules/runs/application/test_run.py
```

Find the exact paths first if one is not where listed: `git ls-files 'tests/modules/runs/*test_resume*.py'
'tests/modules/runs/*test_missed_marks.py' 'tests/modules/runs/*test_milestone_run_service.py'`.

Expected: all pass. If any fails, stop: do not edit the failing test; report the test and its assertion output.

- [ ] **Step 6: Run the engine's own test file**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py`

Expected: all pass. In particular `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch` and
`test_an_engine_with_no_replans_plans_once` pass because `drive` (Step 3) hands `replans=None` on, so their engine
has no replan. If they fail with `a3` launched, check that the `drive` change of Step 3 is in place. If any test of
the file fails for another reason, stop: do not edit the test or its assertion; report the test id and its output.

- [ ] **Step 7: Lint**

Run: `uv run ruff check tests/modules/runs/application/wired.py tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_milestone_engine_service.py`

Expected: `All checks passed!`

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/application/wired.py tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "test(runs): the test program builds every milestone run with the wired replan, and a board run's milestone takes an added card"
```

(with the trailers your brief asks for)

---

### Task 2: Production wiring — every milestone run of `bootstrap/` replans

**Files:**
- Modify: `unlit/bootstrap/app.py:142-147` (two imports), `:804-813` (`_runs`)
- Test: `tests/modules/runs/application/test_run.py` (add one import line, one parametrized test)

**Interfaces:**
- Consumes (exist today): `ReplanService(preflight: MilestonePreflightService, board: RunsBoard, records: RunRecords,
  pause: Pause, watches: WatchFactory, clock: Clock)` (`unlit/modules/runs/application/services/replan_service.py`);
  `PlanWatchService` (`unlit/modules/runs/application/services/plan_watch_service.py`), passed as the class itself
  (the watch factory); `MilestoneEngineService(..., workflow_digests, replans=None)`; from `milestone_program.py`:
  `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]`, `playing`,
  `joined`, `phases`, `PREFIX = "m3"`.
- Produces: no new name. `RunsController` from `bootstrap/` now runs every milestone run with a replan.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/application/test_run.py`, add this import line directly before
`from tests.modules.runs.application.services.board_seeds import MILESTONE_TITLE, PREFIX, shape_refusal` (line 18;
isort puts `from ...services import` before `from ...services.board_seeds import`):

```python
from tests.modules.runs.application.services import milestone_program as program
```

(The module alias keeps `milestone_program`'s `a_board`, `a_story` and `PREFIX` apart from this file's own.)

Add this test directly after `test_a_board_run_with_a_failed_milestone_is_still_reported` (it ends at line 565):

```python
@pytest.mark.parametrize("target, built, launches", [
    pytest.param(RunMilestone, ["a1", "a2", "a3"], 1, id="a milestone run builds it"),
    pytest.param(RunStory, ["a1", "a2"], 0, id="a story run plans once"),
])
def test_a_card_added_while_a_run_runs(target: type[RunMilestone] | type[RunStory], built: list[str], launches: int):
    w = program.a_board(program.a_story("A", "a1", "a2"))
    program.playing(w, calls={
        ("a1", "implement"): lambda: program.joined(w, CardSeed("a3", parent="A", blocked_by=["a2"])),
    })
    given = w.ids["M"] if target is RunMilestone else w.ids["A"]

    answer = w.runs.run(StartRun(target(given, program.PREFIX), root=REPO, base_branch="main", commands=("true",)))

    assert isinstance(answer, RunReported)
    assert (answer.report["completed"], program.phases(w).count(("a3", "implement"))) == (
        [w.ids[title] for title in built], launches,
    )
```

Notes for the engineer:
- `w.ids["a3"]` is read after the run: `joined` puts the id `added` gave into `w.ids`. Never use `card(n)` for it.
- `a3` is blocked by `a2`, a well-shaped addition the replan accepts at once. The controller's replan pauses with the
  real `asyncio.sleep`; a refused change would wait on it, so a hang here means the change was refused — run under
  `timeout`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/test_run.py -k "test_a_card_added_while_a_run_runs"`

Expected: 1 failed, 1 passed. The `a milestone run builds it` case fails on the last assertion with
`([<a1>, <a2>], 0) != ([<a1>, <a2>, <a3>], 1)`; the `a story run plans once` case passes (a story run never
replanned).

- [ ] **Step 3: Write the implementation in `unlit/bootstrap/app.py`**

Add two imports in sorted position: directly after
`from unlit.modules.runs.application.services.plan_record_service import PlanRecordService` (line 146) add

```python
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import ReplanService
```

(both sort after `plan_record_service` and before `repository_upkeep_service`, the next line today).

In `_runs`, replace these lines (804-813 today):

```python
    upkeep = RepositoryUpkeepService(ports.steps)
    census = StoryCensusService(ports.steps)
    milestone_resume = MilestoneResumeService(ports.records)
    engine = MilestoneEngineService(
        ports.records, PlanRecordService(ports.records), upkeep,
        MarkRepairService(ports.records, ports.board, ports.steps), milestone_resume, comments, posters, supervisors,
        integrations, clock, ports.steps.workflow_digests,
    )
    story_preflights = StoryPreflightService(ports.records, ports.board, clock, upkeep, census)
    milestone_preflights = MilestonePreflightService(ports.records, ports.board, clock, milestone_resume, upkeep, census)
```

with:

```python
    upkeep = RepositoryUpkeepService(ports.steps)
    census = StoryCensusService(ports.steps)
    milestone_resume = MilestoneResumeService(ports.records)
    milestone_preflights = MilestonePreflightService(ports.records, ports.board, clock, milestone_resume, upkeep, census)
    engine = MilestoneEngineService(
        ports.records, PlanRecordService(ports.records), upkeep,
        MarkRepairService(ports.records, ports.board, ports.steps), milestone_resume, comments, posters, supervisors,
        integrations, clock, ports.steps.workflow_digests,
        ReplanService(milestone_preflights, ports.board, ports.records, asyncio.sleep, PlanWatchService, clock),
    )
    story_preflights = StoryPreflightService(ports.records, ports.board, clock, upkeep, census)
```

Nothing else in `_runs` moves: `milestones`, `detached`, `StoryRunService(story_preflights, engine)` and the board run
keep using the one `engine` and the one `milestone_preflights` (B1, B2). `asyncio` is already imported (line 1).

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/test_run.py -k "test_a_card_added_while_a_run_runs"`

Expected: 2 passed.

- [ ] **Step 5: Run the whole of `test_run.py` and the other files that go through `w.runs`**

```bash
timeout 600 uv run pytest -q tests/modules/runs/application/test_run.py
timeout 600 uv run pytest -q tests/modules/runs/application/test_wired.py
timeout 600 uv run pytest -q tests/modules/runs/application/test_resume.py
```

Expected: all pass; in particular `test_run[a clean milestone run is reported]`, which compares the whole report
(R-SAME, B4). If any fails, stop and report the test and its output; do not edit an assertion.

- [ ] **Step 6: Lint and architecture**

```bash
uv run ruff check
uv run xarch check --strict
```

Expected: both clean.

- [ ] **Step 7: Size check**

Run: `git diff -M --numstat HEAD~1 -- unlit tests` (from before Task 1's commit to the working tree)

Expected: the five files of this plan, about 105 changed lines in all; stop and report above 400.

- [ ] **Step 8: Commit**

```bash
git add unlit/bootstrap/app.py tests/modules/runs/application/test_run.py
git commit -m "feat(runs): every milestone run of the program plans again when its board changes"
```

(with the trailers your brief asks for)

---

## Self-review (done by the planner)

1. **Spec coverage.** B1: Task 2 Step 3. B2: one `engine` object, Task 2 Step 3 (nothing else moves); T1's milestone
   case proves the attached run, T2 the board run; the detached and resume paths share the same object (no new
   test, spec T3). B3: T1's story case. B4/R-SAME: Task 1 Step 5-6, Task 2 Step 5 (existing tests unchanged). B5: T1's
   milestone case. B6: nothing new is added. W1, W5, W6: Task 1 Step 3 (`engine`, docstrings, `Literal`). W2, W3:
   Task 1 Step 3 and the `None` test of Task 1 Step 1. W4: Task 1 Step 3 note (builders untouched). E1: `unscripted`
   remains the default pause of `self.replans()`; both T2 tests add a well-shaped card. E2: T1 adds a well-shaped
   card. E3: nothing added. T1, T2, T3: Tasks 2, 1, and the file runs. §5 D1: Task 1 Step 3 (`drive`), checked by
   Task 1 Step 6.
2. **Placeholder scan.** No TBD or "similar to"; every code step shows the code.
3. **Type consistency.** `replans: ReplanService | None | Literal["wired"] = "wired"` is the same in `engine`,
   `milestone_runs`, `board_runs`; `self.replans()` is the existing `Wired.replans(pause=None)`; `ReplanService`'s
   six positional arguments match its `__init__` (`preflight, board, records, pause, watches, clock`).
4. **Review Focus.** Each of the five lines names the test that pins it.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text ca535cc8 -->
