# 4.14 runs: a run whose board stays refused ends escalated

Card `b12e7a70`, milestone live-board-3, plan key `live-board-3/engine-refused-end`. Plan card 4.13 of
`docs/superpowers/plans/2026-12-28-live-board-3.md` (branch `docs/live-board-3-spec`), its first part: the refused
end. Its second part, the order of the ends when a stop or an escalation meets the wait, is card 4.15. Comes after
card 4.13 `800d3f47` (the preparation inside the replan, merged at `40caf5b0`/`6985b7b7`).

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec` (read
with `git show docs/live-board-3-spec:<path>`). Line numbers below are of that file.

## Goal

A milestone run whose replan gave up on the board (`ReplanService.replan` answered `PlanRefused(detail)`) ends
`escalated`: it does not integrate, its report says why and lists every card it built, its run-end comment says the
board could not be planned and how to go on (`unlit resume <run>`), and the run can be resumed. Today the same answer
falls through to Integrate as if nothing had changed.

## Inherited constraints

| Constraint | Source |
|---|---|
| `R-WAIT`: after `BOARD_WAIT_POLLS` reads with the same refusal, or `BOARD_WAIT_LIMIT` refused reads in all, the run ends `escalated` and can be resumed. | design l.223 |
| `R-REPORT`: a run that planned again reports every completed card once; a refused end reports them. | design l.226 |
| A refused read is one of `BoardError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`, `WorkflowStepError`, `RecordsRefusedError`, `BoardLockError` of `runs`; the read covers the preparation of the next round. | design D4 l.368-375 |
| `BLOCKER_POLL_SECONDS` = 60 s between reads, `BOARD_WAIT_POLLS = 30`, `BOARD_WAIT_LIMIT = 240`; two refusals are the same when `refusal_text` gives the same text. | design D4 l.362-366 |
| The engine loop: `replans.replan(...)` answering `pre` ends the loop (Integrate follows), `None` ends it, `PlanRefused` ends it. | design §6.2 l.600 |
| After the loop every end reads the last preflight and rows; the report's levels are the carried ones. The ends are looked at in this order: a cancel, an escalated lane, a pause, a refused board, then Integrate. | design §6.2 l.607-611 |
| The `PlanRefused` end: run row `escalated`; no Integrate; report `integrate_escalated_payload(run_id, IntegrateEscalation(None, (), detail, phase="replan"), warnings)` with `completed` added, then `resumed`, `took_over` and `bases` as every report. Only `compose_run_end` reads `phase`. | design §6.2 l.613-616 |
| Nothing stored changes; the refused end's report has the keys of an Integrate escalation and `completed`; `phase` is `replan`, a new value of an existing key only the run-end comment reads. | design §8.3 l.782-787 |

Where the design or the plan differs from the card, the card is right. Two differences apply: the card puts
`completed` *before* `warnings` (the design says only "added"), and the card has no `R-CONTROL` part and only three of
the plan's seven tests (the other four are card 4.15).

The stop condition of the card is checked and not met: no reader of the report other than `compose_run_end`
(`unlit/modules/runs/application/logic/comments.py`) reads `phase`; `milestone_status.py`,
`board_milestone_service.py` and `unlit/cli/` do not. `compose_run_end` already reads a payload with `escalated`,
`phase == "replan"` and no `failed_phase` as the refused board (card 4.2): the line
`the board could not be planned: <detail>` and the next command `unlit resume <run>`.

## Behavior

File: `unlit/modules/runs/application/services/milestone_engine_service.py` only.

### B1. `_supervised` hands the refusal back

- When `replans.replan(...)` answers a `PlanRefused`, the loop ends with nothing more written (as today) and the
  refusal is part of what `_supervised` returns to `run`, beside the outcomes, preflight, rows, round warnings and
  carried levels it returns today.
- Every other way the loop ends hands back no refusal: a story run, a run with no `replans`, a stop requested after a
  round, an escalated outcome, a replan answering `pre` itself, and a replan answering `None` (a stop was requested
  during the wait; that run then ends on its stop, as today).
- The preflight and rows in force at a refused end are those of the last round that ran: a refused replan answers no
  new plan, so nothing of it is merged.

### B2. `run` ends a refused run `escalated`

The new end is looked at after the three ends that exist before Integrate, and before the story-run end and
Integrate. So, after the loop, the first that holds wins: a cancel (`canceled`), an escalated lane (`escalated`), a
pause (`stopped`), **a refusal (`escalated`)**, a story run (`done`), Integrate. (A story run never replans, so it
never meets a refusal; card 4.15 proves the order against stops and escalations.)

On a refusal `PlanRefused(detail)`:

1. The run row is written once more, its status `escalated` and nothing else changed
   (`pre.run_record.model_copy(update={"status": "escalated"})`). No integration is built (the integration factory is
   not called) and Integrate does not run, so no integration branch is made.
2. The report, in this key order:
   `escalated` (`True`), `phase` (`"replan"`), `story` (`None`), `files` (`[]`), `detail` (the refusal's `detail`,
   the text `refusal_text` gave: `<error type name>: <message>`), `run_id`, `completed`, `warnings`; then, as every
   report (`_report`): `resumed: true` on a resume, `took_over` when the hold displaced a lease, `bases` when a lane
   built a merged base. There is no `failed_phase` key and no `levels`, `integrated` or `control` key.
   - The first part is `integrate_escalated_payload(run_id, IntegrateEscalation(None, (), detail, phase="replan"),
     warnings)` with `completed` placed just before `warnings`.
   - `completed` is the list every report of this run uses: the completed card ids of every outcome carried over
     every round, in outcome order, each once.
   - `warnings` is the one list of the run (the same object the run-end comment's refusal is added to), in the order
     the `run` docstring states: the recorded stage's, the start flush's, the re-roll's, each replan's, the lanes',
     then the engine's comments'.
3. The run-end comment is posted on the milestone through the poster, composed from that report with
   `total` (the subtasks of the preflight in force). It reads `done: <completed> of <total>`, then
   `the board could not be planned: <detail>`, then `unlit resume <run>`. A comment the board refuses is one more
   warning, as for every end. The answer of `run` is the report.
4. No new field, status, event kind, notice code, command, option or exit code. `escalated` is a run status that
   exists; `unlit resume` accepts an `escalated` run as it does today.

### B3. Docstring of `run`

- The paragraph on the ends names the new end in its place: `canceled` on a cancel, `escalated` when a lane
  escalated, `stopped` on a pause, then `escalated` when a replan answered `PlanRefused`, with no Integrate; otherwise
  a story run ends `done`, a milestone run integrates.
- The report paragraph names the refused end's report: `integrate_escalated_payload`'s with phase `replan`, story
  `None`, no files and the refusal's text as `detail`, with `completed` before `warnings`, no `failed_phase`.
- The sentence on how the loop ends already names `PlanRefused`; it states that the refusal then ends the run.
- Contract only: no history, no milestone, no implementation detail; no `#` comments.

## Tests

All in `tests/modules/runs/application/services/test_milestone_engine_service.py` (tier: application services, the
mirror of `xarch where unlit/modules/runs/application/services/milestone_engine_service.py`). Why this tier: the
behavior is the whole run of the engine (rows, report, comment, no Integrate) over the real replan service, store,
board and git of the sandbox, as `bootstrap/` wires them; only the agent, the clock and the pause are faked. The
pause is `w.replans(lifting(seconds, lifts))` (file l.2031): it records the seconds asked and makes the lift for that
pause's number, never sleeping. Nothing is added to `tests/fakes/`, `milestone_program.py` or `wired.py`; a helper a
test needs lives in the test file. No existing assertion is edited.

1. `test_an_unsound_board_is_waited_for_and_the_run_then_goes_on`.
   Board `a_board(a_story("A", "a1", "a2"), ...)`, one more story allowed. While `a1` is implemented
   (`playing(w, calls={("a1", "implement"): effect})`) a card `a3` joins `A` with no blocker
   (`joined(w, CardSeed("a3", parent="A"))`), so `A` is not one chain and every read is refused with a
   `CardShapeError`. The first pause chains it after `a2` (`rechained(w, "a3", "a2")`, with `w.ids` holding `a3`).
   Asserts: the run ends `done` (`run_rows(w)[-1] == "done"`); the seconds asked are `[60.0]`; one
   `board_change_refused` notice, whose text starts with `CardShapeError: `; `a3`'s phases appear once each
   (`[p for t, p in phases(w) if t == "a3"] == list(TASK_PHASES)`); `a3` is in the report's `completed`.
2. `test_a_board_never_fixed_ends_the_run_escalated_without_integrate_and_reports_what_was_built`.
   Same board and effect; no pause fixes it (`lifting(seconds)` with no lifts). The integration factory given to
   `drive` fails the test if it is ever called. Asserts:
   - the whole report equals `{"escalated": True, "phase": "replan", "story": None, "files": [], "detail": text,
     "run_id": run_id(w), "completed": [<ids built in the first round, in order>], "warnings": [...]}`, keys in
     that order (`list(report) == [...]`), where `text` is the last `board_change_refused` notice's text and starts
     with `CardShapeError: `; no `failed_phase`, `resumed`, `took_over` or `bases` key on this fresh run;
   - the run rows are `["started", "escalated"]` (`run_rows(w)`; at the least the last is `escalated` and no row is
     `done`);
   - the seconds asked are `[60.0] * 29` (`BOARD_WAIT_POLLS - 1`, `BOARD_WAIT_POLLS` read from `replan_service`);
   - the run-end comment posted on `M` equals `ended(w, report, total)` and holds
     `the board could not be planned` and `unlit resume`;
   - no integration branch: `merged_into_the_integration(w) == []` and `INTEGRATED_BRANCH` does not exist in the
     sandbox repository;
   - `a3` was never driven (`("a3", "implement") not in phases(w)`).
3. `test_a_preparation_never_possible_ends_the_run_escalated_with_its_report`.
   The refusal comes from the preparation, not the plan: a card that is sound joins (`joining_a3(w)` or
   `CardSeed("a3", parent="A", blocked_by=["a2"])`) and the board's write lock is refused after the replan's swap and
   never lifted (`after_the_swap(w, monkeypatch, partial(board_lock_refused, w))`, `lifting(seconds)`), so every
   read plans, swaps and is refused at `prepare`. Asserts: the run rows end `escalated`, no `done`; the report's
   `phase` is `"replan"`, `story` `None`, `detail` is `f"BoardLockError: [Errno 21] Is a directory: '{board_lock()}'"`,
   `completed` holds the cards built in the first round and not `a3`, no `failed_phase`; the seconds asked are
   `[60.0] * 29`; one `board_change_refused` notice; the run-end comment is `ended(w, report, total)`, or, when the
   board's refused lock refuses the comment, the report's `warnings` end with that refusal (the planner checks which
   one the program does and asserts that one, never both).

## Out of scope

- A stop, a cancel or an escalated lane beside the wait, and the order of the ends against them (card 4.15, with the
  plan's tests `test_a_pause_while_the_board_is_waited_for_ends_the_run_stopped`,
  `test_a_cancel_while_the_run_waits_on_a_card_another_run_holds_ends_it_canceled_with_its_report_and_comments`,
  `test_an_escalation_in_a_card_in_hand_wins_over_a_replan`,
  `test_a_cancel_asked_as_the_wait_gives_up_ends_the_run_canceled`).
- The story rows left `started` and the run-end total (cards 4.16, 4.16b).
- `ReplanService`, `compose_run_end`, `integrate_escalated_payload`, `domain/preflight.py` and every file the card's
  list forbids: unchanged.
- Resuming an escalated run: it works as today; no test of it here.

## Size

About 20-30 lines of code and 100-130 lines of tests; well under the 400-line stop.

---

# 4.14 runs: a run whose board stays refused ends escalated — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A milestone run whose replan answers `PlanRefused(detail)` ends `escalated` with no Integrate, a report of
the Integrate-escalation shape (`phase` `replan`) plus `completed`, and the run-end comment
`the board could not be planned: <detail>` / `next: unlit resume <run>`.

**Architecture:** `MilestoneEngineService._supervised` returns a sixth value, the `PlanRefused` the replan answered
(else `None`). `MilestoneEngineService.run` checks it after the cancel, lane-escalation and pause ends and before the
story-run and Integrate ends; on a refusal it writes the run row `escalated`, builds the report through a new private
helper `_refused_payload` (over `integrate_escalated_payload`), and posts the run-end comment through the existing
`_run_end`. `compose_run_end` already renders a `phase == "replan"` payload as a refused board.

**Tech Stack:** Python 3.13, asyncio, pytest (+ pytest-xdist), ruff, xarch, uv.

**Spec:** `docs/superpowers/specs/4-14-runs-a-run-whose-b12e7a70.md` (prepended above).

## Global Constraints

- Only `unlit/modules/runs/application/services/milestone_engine_service.py` and
  `tests/modules/runs/application/services/test_milestone_engine_service.py` change.
- `ReplanService`, `compose_run_end`, `integrate_escalated_payload`, `domain/preflight.py`, `tests/fakes/`,
  `milestone_program.py` and `wired.py`: unchanged.
- No new field, status, event kind, notice code, command, option or exit code.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- No existing assertion is edited; never loosen a guard, gate or existing test.
- Tests write temporary files only through `tempfile`/`tmp_path` (the sandbox of `tests/fakes/edges.py` already does).
- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (ruff line length 140; keep new
  lines at or under 120 like their neighbours).
- Per-step runs: single tests or `-k` selections only; the verify step runs the whole gate.

## Review Focus

1. A refused board's report must keep the exact key order `escalated, phase, story, files, detail, run_id, completed,
   warnings` (a reader of the JSON or of `compose_run_end` must not see `failed_phase`, `levels` or `integrated`) —
   pinned by the `list(report.items())` equality in Task 1, test 2.
2. The run-end total and done count of a refused run must be those of the preflight in force (the last round that
   ran), not of the refused plan that added `a3`: `done: 1 of 2` — pinned in Task 1, test 2 (`"done: 1 of 2" in
   comment` and `ended(w, report, total)` with `total` from `pre`).
3. A refused run must never leave an integration branch behind or build an integration — pinned in Task 1, tests 2
   and 3 (`never_integrated` factory, `merged_into_the_integration`, `git branch --list INTEGRATED_BRANCH`).
4. When the board itself (its write lock) is refused, the run-end comment cannot be posted; the run must still end
   `escalated` with its report and the refused comment must be its last warning — pinned in Task 1, test 3
   (`report["warnings"][-1] == refused(run_end_key(...), M)`).
5. A board fixed during the wait must not end the run: one pause, the added card driven once, the run `done` — pinned
   in Task 1, test 1.

## File Structure

- Modify `unlit/modules/runs/application/services/milestone_engine_service.py`: the import of `PlanRefused`, the
  six-value return of `_supervised`, the refused end in `run`, the helper `_refused_payload`, and three docstring
  sentences of `run`.
- Modify `tests/modules/runs/application/services/test_milestone_engine_service.py`: one import name, two helpers and
  three tests appended at the end of the file.

Facts checked on this branch before writing (by running the tests below against a trial copy of the change, then
reverting it):

- With `a_board(a_story("A", "a1", "a2"))` and `a3` joining `A` while `a1` is implemented, the watch sees drift at the
  pick of `a2`, so the first round builds only `a1`: `completed == [w.ids["a1"]]` at a refused end. This holds both
  for an unchained `a3` and for `a3` blocked by `a2` (`joining_a3`).
- With no implementation, tests 2 and 3 fail with `Failed: the run 20260101T000000Z-00000002 built its integration`;
  test 1 already passes (it pins the wait of card 4.13 that this card's end must not break).
- In test 3 the board's refused lock refuses the run-end comment too: `posted(w)` holds no run-end comment and the
  report's `warnings` are exactly two, the refused `board-refused:` comment (attempt 2 of 3) then the refused
  `run-end:` comment (attempt 1 of 3). So test 3 asserts the warning, not a posted comment.

---

### Task 1: The refused board ends the run escalated

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (import l.51; `run` docstring
  l.238-239, l.244-245, l.255; `run` body l.277 and after l.309; `_supervised` l.347 and l.377-386; new helper before
  `_rows_over` at l.401)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py` (import l.104; append at the end,
  after `test_a_fault_told_by_a_preparation_after_a_refused_one_is_one_notice_and_one_warning`)

**Interfaces:**
- Consumes (existing, unchanged):
  - `ReplanService.replan(...) -> MilestonePreflight | PlanRefused | None`
    (`unlit/modules/runs/application/services/replan_service.py`), `BOARD_WAIT_POLLS = 30` in the same module.
  - `PlanRefused(detail: str)` (`unlit/modules/runs/domain/preflight.py`).
  - `IntegrateEscalation(story: str | None, files: tuple[str, ...], detail: str, phase: str = INTEGRATE_PHASE)`
    (`unlit/modules/runs/domain/integration.py`, already imported by the engine).
  - `integrate_escalated_payload(run_id: str, outcome: IntegrateEscalation, warnings: list[str]) -> dict[str, Any]`
    (already imported by the engine).
  - Test helpers already imported in the test file: `a_board`, `a_story`, `playing`, `joined`, `CardSeed`,
    `rechained`, `drive`, `of_m`, `lifting`, `notices`, `run_rows`, `phases`, `TASK_PHASES`, `run_id`, `ended`,
    `posted`, `merged_into_the_integration`, `git`, `REPO`, `INTEGRATED_BRANCH`, `joining_a3`, `after_the_swap`,
    `board_lock_refused`, `board_lock`, `refused`, `run_end_key`, `partial`, `Run`, `IntegrationService`, `pytest`.
- Produces (private to the engine module):
  - `MilestoneEngineService._supervised(...) -> tuple[list[LaneOutcome], MilestonePreflight, _Rows, list[str],
    Sequence[Sequence[PlannedStory]], PlanRefused | None]`
  - `_refused_payload(run_id: str, refused: PlanRefused, completed: list[str], warnings: list[str]) -> dict[str, Any]`

- [ ] **Step 1: Add the import the tests need**

In `tests/modules/runs/application/services/test_milestone_engine_service.py`, replace the line

```python
from unlit.modules.runs.application.services.replan_service import ReplanService
```

with

```python
from unlit.modules.runs.application.services.replan_service import BOARD_WAIT_POLLS, ReplanService
```

- [ ] **Step 2: Write the three tests and their two helpers**

Append to the end of `tests/modules/runs/application/services/test_milestone_engine_service.py` (two blank lines
before the first `def`):

```python
def unchained_a3_while_a1_is_implemented(w: Wired) -> None:
    """While `a1` is implemented, `a3` joins the story `A` with no blocker, so `A` is not one chain and every read of
    the board is refused with a `CardShapeError` until `a3` is chained."""
    playing(w, calls={("a1", "implement"): lambda: joined(w, CardSeed("a3", parent="A"))})


def never_integrated(run: Run) -> IntegrationService:
    """An integration factory that fails the test it is called in."""
    pytest.fail(f"the run {run.id} built its integration")


def test_an_unsound_board_is_waited_for_and_the_run_then_goes_on():
    w = a_board(a_story("A", "a1", "a2"))
    unchained_a3_while_a1_is_implemented(w)
    seconds: list[float] = []

    report = drive(w, of_m(w), replans=w.replans(lifting(seconds, {1: lambda: rechained(w, "a3", "a2")})))

    [notice] = notices(w, "board_change_refused")
    assert (run_rows(w)[-1], seconds, notice["text"].startswith("CardShapeError: ")) == ("done", [60.0], True)
    assert [phase for title, phase in phases(w) if title == "a3"] == list(TASK_PHASES)
    assert w.ids["a3"] in report["completed"]


def test_a_board_never_fixed_ends_the_run_escalated_without_integrate_and_reports_what_was_built():
    w = a_board(a_story("A", "a1", "a2"))
    unchained_a3_while_a1_is_implemented(w)
    pre = of_m(w)
    seconds: list[float] = []

    report = drive(w, pre, integrations=never_integrated, replans=w.replans(lifting(seconds)))

    *_, notice = notices(w, "board_change_refused")
    text = notice["text"]
    expected = {
        "escalated": True, "phase": "replan", "story": None, "files": [], "detail": text, "run_id": run_id(w),
        "completed": [w.ids["a1"]], "warnings": [],
    }
    assert (list(report.items()), text.startswith("CardShapeError: ")) == (list(expected.items()), True)
    assert (run_rows(w), seconds) == (["started", "escalated"], [60.0] * (BOARD_WAIT_POLLS - 1))
    comment = ended(w, report, sum(len(story.subtasks) for story in pre.plan.stories))
    assert posted(w)[-1] == (w.ids["M"], comment)
    assert ("done: 1 of 2" in comment, "the board could not be planned" in comment) == (True, True)
    assert f"unlit resume {run_id(w)}" in comment
    assert (merged_into_the_integration(w), git(REPO, "branch", "--list", INTEGRATED_BRANCH).strip()) == ([], "")
    assert ("a3", "implement") not in phases(w)


def test_a_preparation_never_possible_ends_the_run_escalated_with_its_report(monkeypatch: pytest.MonkeyPatch):
    w = a_board(a_story("A", "a1", "a2"))
    joining_a3(w)
    after_the_swap(w, monkeypatch, partial(board_lock_refused, w))
    seconds: list[float] = []

    report = drive(w, of_m(w), integrations=never_integrated, replans=w.replans(lifting(seconds)))

    detail = f"BoardLockError: [Errno 21] Is a directory: '{board_lock()}'"
    assert (run_rows(w), seconds, len(notices(w, "board_change_refused"))) == (
        ["started", "escalated"], [60.0] * (BOARD_WAIT_POLLS - 1), 1,
    )
    assert (report["phase"], report["story"], report["detail"], report["completed"], "failed_phase" in report) == (
        "replan", None, detail, [w.ids["a1"]], False,
    )
    assert report["warnings"][-1] == refused(run_end_key(w, run_id(w)), w.ids["M"])
```

Notes for the engineer:
- `joined` puts `a3`'s id into `w.ids` in place, so `rechained(w, "a3", "a2")` in the first pause finds it.
- `lifting(seconds)` with no lifts records each pause's seconds and never sleeps; `BOARD_WAIT_POLLS - 1` pauses come
  before the 30th refused read gives up (no pause after it).
- `never_integrated` is the integration factory; calling it fails the test, which proves no integration was built.

- [ ] **Step 3: Run the tests to see the two new ends fail**

Run:
`timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "unsound_board_is_waited or never_fixed or never_possible" -p no:xdist`

Expected: `2 failed, 1 passed`. Both failures read `Failed: the run 20260101T000000Z-00000002 built its integration`
(today the refusal falls through to Integrate). `test_an_unsound_board_is_waited_for_and_the_run_then_goes_on` passes
already: it pins the wait this card must keep.

- [ ] **Step 4: Import `PlanRefused` in the engine**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, replace

```python
from unlit.modules.runs.domain.preflight import MilestonePreflight, RecordedMilestoneRun
```

with

```python
from unlit.modules.runs.domain.preflight import MilestonePreflight, PlanRefused, RecordedMilestoneRun
```

- [ ] **Step 5: `_supervised` hands the refusal back**

In the same file, replace the return annotation of `_supervised`

```python
    ) -> tuple[list[LaneOutcome], MilestonePreflight, _Rows, list[str], Sequence[Sequence[PlannedStory]]]:
```

with

```python
    ) -> tuple[
        list[LaneOutcome], MilestonePreflight, _Rows, list[str], Sequence[Sequence[PlannedStory]], PlanRefused | None,
    ]:
```

Then replace the end of the loop

```python
            if replans is None or watch is None or stop.requested is not None:
                return outcomes, pre, rows, warnings, carried
            if any(outcome.kind == "escalated" for outcome in outcomes):
                return outcomes, pre, rows, warnings, carried
            new = await replans.replan(
                pre, watch, stop, poster, accepted=accepted, prepare=prepare, waited=_to_completion,
                commands=commands, allow_no_verification=allow_no_verification,
            )
            if not isinstance(new, MilestonePreflight) or new is pre:
                return outcomes, pre, rows, warnings, carried
```

with

```python
            if replans is None or watch is None or stop.requested is not None:
                return outcomes, pre, rows, warnings, carried, None
            if any(outcome.kind == "escalated" for outcome in outcomes):
                return outcomes, pre, rows, warnings, carried, None
            new = await replans.replan(
                pre, watch, stop, poster, accepted=accepted, prepare=prepare, waited=_to_completion,
                commands=commands, allow_no_verification=allow_no_verification,
            )
            if isinstance(new, PlanRefused):
                return outcomes, pre, rows, warnings, carried, new
            if not isinstance(new, MilestonePreflight) or new is pre:
                return outcomes, pre, rows, warnings, carried, None
```

`pre` and `rows` returned on a refusal are those of the last round that ran: nothing of the refused replan is merged.

- [ ] **Step 6: `run` takes the refusal and ends on it**

In `run`, replace

```python
        outcomes, pre, rows, rounds, levels = await self._records.controlled_async(
```

with

```python
        outcomes, pre, rows, rounds, levels, refused = await self._records.controlled_async(
```

Then, right after the pause end, replace

```python
        if stop.requested == "pause":
            self._records.record_run(pre.run_record.model_copy(update={"status": "stopped"}))
            payload = _report(pre, recorded, controlled_payload(pre.run_id, "pause", outcomes, warnings), built)
            return await _to_completion(partial(_run_end, pre, poster, recorded, payload, total))
        if pre.run_record.config.story_id is not None:
```

with

```python
        if stop.requested == "pause":
            self._records.record_run(pre.run_record.model_copy(update={"status": "stopped"}))
            payload = _report(pre, recorded, controlled_payload(pre.run_id, "pause", outcomes, warnings), built)
            return await _to_completion(partial(_run_end, pre, poster, recorded, payload, total))
        if refused is not None:
            self._records.record_run(pre.run_record.model_copy(update={"status": "escalated"}))
            payload = _report(pre, recorded, _refused_payload(pre.run_id, refused, completed, warnings), built)
            return await _to_completion(partial(_run_end, pre, poster, recorded, payload, total))
        if pre.run_record.config.story_id is not None:
```

`_report` adds `resumed`, `took_over` and `bases` after `warnings` as for every end; `_run_end` composes the comment
with `total` and adds a refused comment to the same `warnings` list.

- [ ] **Step 7: Add the report helper**

Insert directly above `def _rows_over(earlier: _Rows, new: _Rows) -> _Rows:` (with two blank lines on each side):

```python
def _refused_payload(
    run_id: str, refused: PlanRefused, completed: list[str], warnings: list[str],
) -> dict[str, Any]:
    escalation = IntegrateEscalation(None, (), refused.detail, phase="replan")
    payload = integrate_escalated_payload(run_id, escalation, warnings)
    del payload["warnings"]
    payload["completed"] = completed
    payload["warnings"] = warnings
    return payload
```

Deleting and re-adding `warnings` puts `completed` just before it; `warnings` stays the run's one list object.

- [ ] **Step 8: State the new end in the `run` docstring**

Three replacements in the docstring of `run` (exact text, line breaks as shown).

Replace

```text
        Everything below reads the last preflight and rows; Integrate runs once, after the loop, over the last plan's
        stories.
```

with

```text
        Everything below reads the last preflight and rows; Integrate runs once, after the loop, over the last plan's
        stories, unless the loop ended on a `PlanRefused`, which ends the run with no Integrate.
```

Replace

```text
        pause), `stopped` on a pause. Otherwise a story run (its row names a story) ends `done` with no Integrate. A
        milestone run builds its integration once from `pre.run_record` and integrates every story of the plan, given
```

with

```text
        pause), `stopped` on a pause, then `escalated` when a replan answered `PlanRefused`, with no integration built
        and no Integrate. Otherwise a story run (its row names a story) ends `done` with no Integrate. A milestone run
        builds its integration once from `pre.run_record` and integrates every story of the plan, given
```

Replace

```text
        `integrate_escalated_payload`'s on an Integrate escalation, else `done_payload`'s over the levels carried over
```

with

```text
        `integrate_escalated_payload`'s on an Integrate escalation, on a refused board `integrate_escalated_payload`'s
        with phase `replan`, story `None`, no files and the refusal's text as `detail`, `completed` added just before
        `warnings` and no `failed_phase`, else `done_payload`'s over the levels carried over
```

- [ ] **Step 9: Run the three tests to see them pass**

Run:
`timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "unsound_board_is_waited or never_fixed or never_possible" -p no:xdist`

Expected: `3 passed`.

- [ ] **Step 10: Run the engine's test file, lint and the architecture check**

Run:
`timeout 600 uv run pytest -q -n 4 tests/modules/runs/application/services/test_milestone_engine_service.py tests/modules/runs/application/services/test_replan_service.py`
Expected: all pass (no existing test changes behavior: every other loop end hands back `None`).

Run: `uv run ruff check unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no findings.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "feat(runs): a run whose board stays refused ends escalated, with no Integrate and its report"
```


---

## Self-Review

1. **Spec coverage.** B1 (refusal handed back; every other end hands `None`; rows/preflight of the last round): Step 5.
   B2.1 (row `escalated`, no integration, no Integrate): Step 6, tests 2 and 3 (`never_integrated`, no branch). B2.2
   (key order, `completed` before `warnings`, `resumed`/`took_over`/`bases` via `_report`, no `failed_phase`): Steps 6
   and 7, test 2's whole-report equality, test 3's `failed_phase` check. B2.3 (run-end comment with `total`, refused
   comment a warning): Step 6 via `_run_end`, test 2 (`ended`, `done: 1 of 2`, `unlit resume`), test 3 (last warning).
   B2.4 (nothing new): no new names outside two private ones. B3 docstring: Step 8. Tests 1-3: Step 2. Test 3's "the
   planner checks which one": checked, the comment is refused, so the warning is asserted.
2. **Placeholders.** None; every code step carries its code.
3. **Type consistency.** `_supervised` returns six values in every branch; `run` unpacks six;
   `_refused_payload(run_id, refused, completed, warnings)` matches its call.
4. **Review Focus.** Each of the five lines points to an assertion in Task 1, Step 2.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text e0695e0d -->
