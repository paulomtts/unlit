# Spec (prepended)

## 4.5b tests: the counts and the stop of the wait for a board — design spec

Card: `c9cb7b78` (Plan-Key `live-board-3/replan-wait`), the second part of card 4.5 (`d532f322`), split off when
4.5 passed 300 lines. The code is built; this card adds only tests that prove its counts and its stop.

### 1. Goal

Prove, with tests that run the real replan wired as `bootstrap/` wires it, that the wait of `ReplanService.replan`
for a board that cannot be planned:

1. reads the board again after each pause and adopts the board once it is sound;
2. gives up with `PlanRefused(<text>)` after `BOARD_WAIT_POLLS` (30) refused reads in a row with one text, with no
   pause after the last read;
3. counts from one again when the refusal text changes;
4. gives up after `BOARD_WAIT_LIMIT` (240) refused reads in all, whatever their texts;
5. ends with no plan (`None`) when a stop is requested during the wait, without another read.

### 2. Inherited constraints (cited)

- Design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` (on branch `docs/live-board-3-spec`):
  - `R-WAIT`, line 223: the board is read again every `BLOCKER_POLL_SECONDS`; after `BOARD_WAIT_POLLS` reads with the
    same refusal, or `BOARD_WAIT_LIMIT` refused reads in all, the run ends.
  - `R-CONTROL`, line 224: a pause, a cancel or an escalation wins over a replan.
  - D4, lines 362-366: 60 s between reads; 30 reads with the same refusal; the count starts again when the refusal
    changes; 240 refused reads in one wait whatever their texts; two refusals are the same when their text
    `<error type name>: <message>` is the same.
  - Decision 12, lines 58-59: the second limit exists because alternating refusals would restart the count for ever.
  - Decision 13, line 60: the wait ends on `stop.stop_requested()`.
  - Section 6.2, lines 569-577: `replan` answers `pre`, a new `MilestonePreflight`, `PlanRefused(detail)` or `None`
    (a stop was requested); step 1 of each read is `stop.stop_requested()`.
  - Section 6.3, line 706: a stop while the run waits for the board is seen after the pause in flight.
- Built code this card tests and does not change:
  - `unlit/modules/runs/application/services/replan_service.py`: `BOARD_WAIT_POLLS = 30` (line 37),
    `BOARD_WAIT_LIMIT = 240` (line 40), the loop of `replan` (lines 116-132), its docstring (lines 100-114).
  - `BLOCKER_POLL_SECONDS = 60.0` in `unlit/modules/runs/application/services/board_milestone_service.py:20`.
  - `PlanRefused(detail)` in `unlit/modules/runs/domain/preflight.py:148`.
- `CLAUDE.md`: no `#` comments in `tests/`; temporary files only through `tmp_path`/`tempfile`; never loosen a test,
  guard or gate. The card: no test sleeps or asserts on the wall clock; nothing added to `tests/fakes/`.

### 3. Observable behavior to pin

All pauses are scripted with the existing `Pauses` helper (records the seconds it is handed, never sleeps). The
board is refused by `with_unchained_a3(w)` (a subtask `a3` under `A` with no blocker: `CardShapeError`).

| # | Situation | Observable answer |
|---|-----------|-------------------|
| B1 | Board unsound; at the 2nd pause `a3` is chained after `a2` | a `MilestonePreflight` whose story `A` holds `a1, a2, a3`; pauses `[60.0, 60.0]`; exactly one `board_replan` notice |
| B2 | Board unsound and never fixed | `PlanRefused("CardShapeError: card shape: ...")`, the text the direct resume preflight gives; 29 pauses of 60.0 (none after the 30th read); a second call starts from zero: 29 more pauses, 58 in all, same answer |
| B3 | The refusal text changes at the 10th pause (a second unchained subtask `a4` is added) | `PlanRefused(<the second text>)`; the two texts differ; 39 pauses, all 60.0 (10 reads of the first text, then 30 of the second) |
| B4 | Every even read raises `DependencyCycleError("a cycle the test made")`, every odd read is the real `CardShapeError` | `PlanRefused("DependencyCycleError: a cycle the test made")`; 240 reads; 239 pauses, all 60.0 |
| B5 | A stop is requested by the 1st pause | `None`; pauses `[60.0]`; reads `[1]` (no read after the stop) |

Error paths: none new. An exception outside the refused set propagates (already pinned by
`test_an_unexpected_error_propagates`); a stop before the first read reads nothing (already pinned by
`test_a_stop_requested_before_the_replan_reads_nothing`).

### 4. Tests

All in `tests/modules/runs/application/services/test_replan_service.py`, tier **application service**: the
behavior is the contract of one service (`ReplanService.replan`) over the real board, preflight and store of the
`wired` sandbox; only the pause (the sleep edge) and, in B4/B5, the read count are scripted. No unit tier fits (the
counts only show through real refusals of the preflight); no acceptance tier is needed (the engine's handling of
`PlanRefused` and `None` is other cards' work).

New helper, inserted right after `with_unchained_a3` (line 142):

- `refusal(w, pre) -> str`: the text `CardShapeError: <message>` the resume preflight of the run of `pre` raises now.

New tests, appended after `test_a_wait_the_test_did_not_script_fails_it` (ends line 616):

| Test | Pins |
|------|------|
| `test_an_unsound_board_is_read_again_after_each_pause_until_it_is_sound` | B1 |
| `test_a_board_never_fixed_answers_refused_after_thirty_reads` | B2 |
| `test_a_refusal_that_changed_is_counted_from_one_again` | B3 |
| `test_refusals_that_keep_changing_end_at_the_limit` | B4 |
| `test_a_stop_requested_during_the_wait_ends_it_with_no_plan` | B5 |

Their exact code is Task 3 of `docs/superpowers/plans/4-5-runs-a-board-that-d532f322.md` (`sed -n '/^### Task
3:/,/^## Self-review/p'`), Steps 1 and 2. The plan for this card takes them verbatim; they passed against this code
on 2026-12-29. Expected file total afterwards: 25 tests, all passing.

#### Proof that they can fail (temporary, never committed)

Each change below is made, the file's tests run, at least the named test fails, and the change is undone:

1. `replan_service.py:127` becomes `in_a_row = in_a_row + 1` (count never restarted): B3 fails (gives up after 30
   reads in all, 29 pauses instead of 39).
2. `BOARD_WAIT_LIMIT = 241` at line 40: B4 fails (241 reads, 240 pauses).
3. The stop is asked only before the first read (e.g. `if stop.stop_requested(): return None` before a
   `while True:`): B5 fails (the wait goes on after the stop; with `Pauses` having no further steps it reaches the
   30-read limit and answers `PlanRefused`, not `None`).

After undoing, `git diff` shows only the test file.

If one of the five fails against the code as it is, the loop breaks 4.5's contract: fix the loop in
`replan_service.py`, never the test, and report it.

### 5. Constraints for the plan

- Only `tests/modules/runs/application/services/test_replan_service.py` changes; about 85 added lines (stop above
  400 changed lines).
- No other test, assertion, helper or public name changes; no names or signatures 4.5 left change.
- No new import is needed: `CardShapeError`, `DependencyCycleError`, `PlanRefused`, `MilestonePreflight`,
  `StopSignal`, `CardSeed`, `added`, `rechained`, `two_stories`, `replace` are already imported.
- No `#` comments; the helper has a docstring stating its contract; tests have none (file convention).
- No test sleeps or reads the clock; B4 runs about 1 s of real preflights. Stop and report if a test would need real
  seconds of waiting.
- In a step run only `uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`,
  `uv run ruff check`, `uv run xarch check --strict`. The verify step runs the full gate.
- The commit uses this card's `Plan-Hash`, not the one in the 4.5 plan.

### 6. Out of scope

- Telling a person of a refusal (the `board_change_refused` notice and comment), and a board, git or store that
  cannot be read (`RecordsRefusedError`, `WorkflowStepError`, `BoardLockError` as refused reads): card 4.6.
- The text of a held card: card 4.7.
- The engine's `PlanRefused` end (run `escalated`, report) and the run ending `stopped`/`canceled` after a stop:
  other cards of story 4.
- Any change to `replan_service.py`, `preflight.py`, `test_preflight.py` or `wired.py` (listed in the card header but
  done by 4.5), unless one of the five tests fails against the code as it is.

---

# 4.5b The counts and the stop of the wait for a board — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add five application-service tests (and one helper) that pin the counts and the stop of the wait of `ReplanService.replan` for a board that cannot be planned.

**Architecture:** Tests only. They run the real replan of the `wired` sandbox (real board, preflight, store); only the pause (`Pauses`, which never sleeps) and, in B4/B5, the read count (`reading`) are scripted. The code under test (`replan_service.py`, lines 116-132) is not changed unless a test fails against it.

**Tech Stack:** Python, pytest, `uv`.

**Spec:** `docs/superpowers/specs/4-5b-tests-the-counts-c9cb7b78.md` (prepended above).

## Global Constraints

- Only `tests/modules/runs/application/services/test_replan_service.py` changes; about 85 added lines.
- No `#` comments in `tests/`; the new helper has a docstring stating its contract; the tests have none.
- No test sleeps or reads the wall clock; nothing added to `tests/fakes/`; temporary files only through `tmp_path`/`tempfile`.
- No new import: `CardShapeError`, `DependencyCycleError`, `PlanRefused`, `MilestonePreflight`, `StopSignal`, `CardSeed`, `added`, `rechained`, `two_stories`, `replace` are already imported.
- No other test, assertion, helper or public name changes. Never loosen a test, guard or gate.
- In a step run only `uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`, `uv run ruff check`, `uv run xarch check --strict`; the verify step runs the full gate.
- The commit uses this card's `Plan-Hash` trailer (the one the `docs_commit` step wrote on the spec-and-plan commit), not the 4.5 plan's `0fb92a7b`.
- If one of the five tests fails against the code as it is: fix the loop in `replan_service.py`, never the test, and report it.

## Review Focus

1. A refusal text that changes back and forth (A, B, A, B, ...) must never wait for ever — pinned by B4 (`test_refusals_that_keep_changing_end_at_the_limit`).
2. A stop requested while a pause is in flight must end the wait without another read of the board — pinned by B5.
3. The 30th same-text refusal must not be followed by a pause (a run would sit idle 60 s for nothing) — pinned by B2's 29 pauses.
4. A second replan of the same run must not inherit the first call's counts — pinned by B2's second call (58 pauses in all).
5. A board fixed mid-wait must be adopted with exactly one `board_replan` notice, not one per read — pinned by B1.

Each line's test is in Task 1 below; no further test is needed.

---

### Task 1: The helper `refusal` and the five count and stop tests

**Files:**
- Modify: `tests/modules/runs/application/services/test_replan_service.py:142-144` (insert after `with_unchained_a3`)
- Modify: `tests/modules/runs/application/services/test_replan_service.py:616` (append after `test_a_wait_the_test_did_not_script_fails_it`)

**Interfaces:**
- Consumes (all already in the file or imported):
  - `ReplanService.replan(pre, watch, stop, *, accepted, waited, commands, allow_no_verification) -> MilestonePreflight | PlanRefused | None`
  - `fresh(w: Wired) -> MilestonePreflight`; `resume_of(w, pre, accepted=None) -> MilestonePreflight`
  - `replan_of(w, pre, watch=None, *, accepted=None, pause=None, stop=None, service=None) -> MilestonePreflight | PlanRefused | None`
  - `Pauses(steps: Mapping[int, Callable[[], object]] | None = None)`, attribute `.seconds: list[float]`; the n-th pause (from 1) runs `steps[n]` after recording.
  - `with_unchained_a3(w) -> Mapping[str, str]` (adds `a3` under `A` with no blocker; the resume preflight raises `CardShapeError`).
  - `raising_at(error, *numbers) -> Callable[[int], None]`; `reading(w, monkeypatch, pause, read=...) -> tuple[ReplanService, list[int]]`.
  - `subtask_ids(pre, story_id) -> list[str]`; `replan_notices(w) -> list[tuple[str, dict[str, Any]]]`.
  - `added(w, cards: Sequence[CardSeed]) -> dict[str, str]`; `rechained(w, title, *blockers) -> None`; `two_stories() -> Wired`; `w.engine().recorded(pre)`.
  - `StopSignal().request("pause")`.
- Produces: `refusal(w: Wired, pre: MilestonePreflight) -> str`, used only by these tests.

These tests pin rules the 4.5 code already implements, so they pass when written (they passed against this code on 2026-12-29). The "RED" of this card is the proof-that-they-can-fail in Steps 4-6: each test is shown failing against a deliberately broken loop, then the break is undone.

- [ ] **Step 1: Add the helper `refusal`.** Insert right after `with_unchained_a3` (which ends at line 144), leaving two blank lines before and after:

```python
def refusal(w: Wired, pre: MilestonePreflight) -> str:
    """The text `CardShapeError: <message>` of the refusal the resume preflight of the run of `pre` makes now."""
    with pytest.raises(CardShapeError) as direct:
        resume_of(w, pre)
    return f"CardShapeError: {direct.value}"
```

- [ ] **Step 2: Append the five tests** at the end of the file (after `test_a_wait_the_test_did_not_script_fails_it`, two blank lines before each `def`):

```python
def test_an_unsound_board_is_read_again_after_each_pause_until_it_is_sound():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        ids = with_unchained_a3(w)
        pauses = Pauses({2: lambda: rechained(replace(w, ids={**w.ids, **ids}), "a3", "a2")})
        answer = replan_of(w, pre, pause=pauses)

    assert isinstance(answer, MilestonePreflight)
    assert (pauses.seconds, subtask_ids(answer, w.ids["A"]), len(replan_notices(w))) == (
        [60.0, 60.0], [w.ids["a1"], w.ids["a2"], ids["a3"]], 1,
    )


def test_a_board_never_fixed_answers_refused_after_thirty_reads():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        text = refusal(w, pre)
        answer = replan_of(w, pre, pause=pauses)
        waited = list(pauses.seconds)
        again = replan_of(w, pre, pause=pauses)

    assert (answer, waited, text.startswith("CardShapeError: card shape: ")) == (
        PlanRefused(text), [60.0] * 29, True,
    )
    assert (again, len(pauses.seconds)) == (PlanRefused(text), 58)


def test_a_refusal_that_changed_is_counted_from_one_again():
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses({10: lambda: added(w, [CardSeed("a4", parent="A")])})

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        first = refusal(w, pre)
        answer = replan_of(w, pre, pause=pauses)
        second = refusal(w, pre)

    assert (answer, len(pauses.seconds), set(pauses.seconds), first != second) == (
        PlanRefused(second), 39, {60.0}, True,
    )


def test_refusals_that_keep_changing_end_at_the_limit(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    pauses = Pauses()
    cycle = DependencyCycleError("a cycle the test made")
    service, reads = reading(w, monkeypatch, pauses, raising_at(cycle, *range(2, 241, 2)))

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        answer = replan_of(w, pre, service=service)

    assert (answer, len(reads), len(pauses.seconds), set(pauses.seconds)) == (
        PlanRefused("DependencyCycleError: a cycle the test made"), 240, 239, {60.0},
    )


def test_a_stop_requested_during_the_wait_ends_it_with_no_plan(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    stop = StopSignal()
    pauses = Pauses({1: lambda: stop.request("pause")})
    service, reads = reading(w, monkeypatch, pauses)

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        answer = replan_of(w, pre, service=service, stop=stop)

    assert (answer, pauses.seconds, reads) == (None, [60.0], [1])
```

Notes:
- B1: `added` returns `a3`'s id but does not put it in `w.ids` (`Wired` is frozen), so the step calls `rechained` on `replace(w, ids={**w.ids, **ids})`.
- B2: one `Pauses` across two calls; the service keeps no state, so the second call makes 29 more pauses, 58 in all.
- B3: the 10th pause adds a second unchained subtask `a4`, which changes the problem count in the `card shape:` text: 10 reads of the first text, then 30 of the second, 39 pauses.
- B4: 120 real preflights (odd reads) and 120 scripted `DependencyCycleError`s (even reads), so the same-text count never passes 1; about 1 s.

- [ ] **Step 3: Run the file's tests**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: `25 passed`. If any of the five fails, stop: the loop breaks 4.5's contract; fix `unlit/modules/runs/application/services/replan_service.py`, never the test, and report it.

- [ ] **Step 4: Prove B3 can fail (temporary).** In `unlit/modules/runs/application/services/replan_service.py`, change line 127

```python
            in_a_row = in_a_row + 1 if text == last else 1
```

to

```python
            in_a_row = in_a_row + 1
```

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k counted_from_one_again`
Expected: FAIL (29 pauses instead of 39). Then undo: `git checkout unlit/modules/runs/application/services/replan_service.py`.

- [ ] **Step 5: Prove B4 can fail (temporary).** In the same file change line 40 `BOARD_WAIT_LIMIT = 240` to `BOARD_WAIT_LIMIT = 241`.

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k end_at_the_limit`
Expected: FAIL (241 reads, 240 pauses). Then undo: `git checkout unlit/modules/runs/application/services/replan_service.py`.

- [ ] **Step 6: Prove B5 can fail (temporary).** In the same file replace the loop head (line 117)

```python
        while not stop.stop_requested():
```

with

```python
        if stop.stop_requested():
            return None
        while True:
```

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k during_the_wait`
Expected: FAIL (answer is `PlanRefused(...)`, not `None`). Then undo: `git checkout unlit/modules/runs/application/services/replan_service.py`.

Run: `git status --short`
Expected: only `tests/modules/runs/application/services/test_replan_service.py` modified.

- [ ] **Step 7: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: passes.

- [ ] **Step 8: Commit** (replace `<this card's Plan-Hash>` with the `Plan-Hash` value on the trailer of the commit that added this plan: `git log -1 --format=%B -- docs/superpowers/plans/4-5b-tests-the-counts-c9cb7b78.md | grep Plan-Hash`)

```bash
git add tests/modules/runs/application/services/test_replan_service.py
git commit -m "test(runs): a replan's wait counts refusals, gives up at its limits and ends on a stop

Plan-Hash: <this card's Plan-Hash>"
```

---

## Self-review against the spec

- Goal 1 (read again, adopt once sound) → B1 test. Goal 2 (30 same-text reads, no pause after the last) → B2. Goal 3 (count restarts on a new text) → B3. Goal 4 (240 in all) → B4. Goal 5 (stop → `None`, no further read) → B5.
- Helper `refusal` inserted after `with_unchained_a3`; tests appended after `test_a_wait_the_test_did_not_script_fails_it`; file total 20 + 5 = 25 tests.
- Proof that they can fail: spec items 1-3 → Steps 4-6, each undone, `git status` checked.
- Only the test file changes; no new imports (every name used is imported at lines 1-52 or defined in the file); no comments; helper has a docstring, tests none; no sleeps or clock reads.
- Names and signatures checked against the file: `replan_of`, `Pauses`, `reading`, `raising_at`, `resume_of`, `subtask_ids`, `replan_notices`, `added`, `rechained`, `StopSignal.request(command)`.
- No placeholders other than the Plan-Hash value, which only exists after the `docs_commit` step; Step 8 says how to read it.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text f47fa8ee -->
