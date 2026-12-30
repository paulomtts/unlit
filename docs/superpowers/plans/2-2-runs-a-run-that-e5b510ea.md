# 2.2 runs: a run that ends clean catches up the cards it built (plan card 3.2) — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a milestone run or a story run that ends clean writes, before Integrate, the `done` marks the board missed
on the cards this process completed, and tries once more to post those cards' queued comments.

**Architecture:** one new method on `CommentOutboxService` (`flush_when_writable`: try the board's write lock once,
skip on `BoardLockError`, else `flush`), and one end pass in `MilestoneEngineService.run` (`_end_pass`, run on a
worker thread after the cancel / escalation / pause / refused-board answers and before the story run's `done` and
Integrate) that calls the existing `MarkRepairService.finish` per story and then `flush_when_writable` once.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git` and SQLite in the test sandbox, `xarch`.

**Spec:** `docs/superpowers/specs/2-2-runs-a-run-that-e5b510ea.md`, copied in full under "The spec" below. Parent
design: `docs/superpowers/specs/2026-12-30-small-faults-design.md` section 5; parent plan
`docs/superpowers/plans/2026-12-30-small-faults.md`, "Card 3.2". Where they differ from the spec, the spec is right.

**How this plan was checked.** Every code block below was run in this worktree before the plan was written, then
taken out again: the outbox file's 31 tests pass; the new whole-run file passes; with the end pass taken out, exactly
the six whole-run tests of this card fail and the four guards of the second card pass; the four files of spec 5 (296
tests, with the four guards in) pass with the change, among them
`test_the_warnings_are_one_list_start_flush_lanes_then_comments` and
`test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows`, unedited; `ruff check` and
`xarch check --strict` are green. Four mutants of a fix that does too much (the milestone card in the flush,
`repair` in place of `finish`, an end pass after an escalation, `finish` over every story row of the run) each turn
exactly their guard red on its own assertion.

---

## The split (spec 6): read this first

The whole change as the spec lists it measures **346** changed lines of code and tests (`git diff -M --numstat`,
README not counted): outbox code 12, outbox tests 44, engine 49 (41 added, 8 removed), whole-run tests 241. That is
over 300, so, as spec 6 says, **this card stops at the split the card names**:

- **This card** (Tasks 1 and 2): the outbox method and its three tests, the engine's end pass, whole-run tests 1 to 4,
  the two Review Focus tests, the docstring and the README. Measured: **277** changed lines (12 + 44 + 49 + 172).
- **The second card** (the appendix "The second card: the four guards" at the end of this plan): whole-run tests 5
  to 8, about 69 lines, added to the same new file. **Not built in this card.** A new card must be cut for it; the
  appendix holds its full code, already proven to pass with this card's code and to catch the four mutants.

Do not compact code or tests to bring the guards into this card: spec 6 says not to work around the limit.

## Global Constraints

- Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
  In a step run only the four files of spec 5, `uv run ruff check` and `uv run xarch check --strict`; the verify step
  runs the full gate.
- At most about 300 changed lines, code and tests, by `git diff -M --numstat` (README, plans and specs not counted).
  Stop and say so when the change would pass 300.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Real code wired as `bootstrap/` wires it; only edges faked; `monkeypatch` replaces one method or value of a real
  object for one test. Nothing added to `tests/fakes/`. No test file imports another test file (`milestone_program.py`
  and `wired.py` are support modules, not test files).
- No sleep, no wall clock. Temporary files only through `tmp_path`/`tempfile` (the sandbox of `tests/fakes/edges.py`).
- Nothing stored changes shape; no new command, option, event kind or exit code; no version bump.
- Not changed: `CommentOutboxService.flush`, `LaneService._repair`, `MarkRepairService.repair` and `.finish`, the start
  flush, `_board_caught_up`, every end other than the clean one; `tests/recordings/`, `tests/fakes/`,
  `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`.
- **No existing test changes its answer.** If one does, stop and report it; never adapt it.
- Commits carry the `Plan-Hash` trailer of this plan (the shepherd gives its value) and end with
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

Inputs the spec implies that its listed tests do not exercise, most likely to bite first:

1. **`finish` raising for one story while a later story has cards** (spec 4, row 3): the warning
   `could not repair the marks of story <A>: <type>: <message>` and the next story's `finish` still called. Pinned by
   `test_a_story_whose_marks_raise_is_a_warning_and_the_next_story_is_still_marked` (Task 2).
2. **A `KeyboardInterrupt` in the end pass** (spec 4, row 5): it propagates out of the run with no final run row
   (`run_rows` stays `["started"]`). Pinned by
   `test_a_keyboard_interrupt_of_the_end_pass_propagates_with_no_final_run_row` (Task 2).
3. **The write lock refused to the end of a `done` run** (spec 4, row 1): pinned by the two existing tests of spec 5.3,
   which must pass unedited (Task 2, Step 6).
4. **A card a person set back to `todo`, a card of an earlier process, the milestone card's comment, an escalated
   end** (spec 4, rows 6, 7, 8, 9): pinned by guards 5 to 8 of the second card (the appendix), not by this card. The
   mutants above show what they catch; until that card lands, a reviewer of this card checks those four by reading
   `_end_pass`: it reads only `outcome.completed`, calls `finish` (never `repair`), flushes only completed cards, and
   is reached only after the four early returns.
5. **An outcome whose `story` is `None`**: no lane makes one with completed cards; `_end_pass` skips its `finish` but
   keeps its cards in the flush list. No test (no real path builds one).

## File Structure

- `unlit/modules/runs/application/services/comment_outbox_service.py` — add `flush_when_writable` (Task 1).
- `tests/modules/runs/application/services/test_comment_outbox_service.py` — add three tests at the end (Task 1).
- `tests/modules/runs/application/services/test_milestone_engine_end.py` — new, integration tier (Task 2). `uv run
  xarch where` on it answers "test code: from tests/modules/runs/ only", fakes from `tests/fakes/` allowed.
- `unlit/modules/runs/application/services/milestone_engine_service.py` — the end pass and the docstring of `run`
  (Task 2).
- `README.md` — one sentence (Task 2).

---

### Task 1: `CommentOutboxService.flush_when_writable`

**Files:**
- Modify: `unlit/modules/runs/application/services/comment_outbox_service.py` (new method between `flush` and `_post`)
- Test: `tests/modules/runs/application/services/test_comment_outbox_service.py` (add at the end of the file)

**Interfaces:**
- Consumes: `CommentOutboxService.flush(repo_dir, *, run_id=None, card_ids=None) -> list[str]` (unchanged);
  `RunsBoard.write_lock(repo_dir)`, which raises `BoardLockError` on entry when refused. Test helpers already in the
  file: `a_rig`, `cards`, `queued`, `lock_refused`, `down`, `outcome`, `rows`, `posted`, `will_retry`, `A`, `B`,
  `OTHER`, `OTHER_RUN`, `DOWN`, `NEW`, `REPO`; imports `contextmanager`, `Iterator`, `Path`, `pytest` are there.
- Produces: `CommentOutboxService.flush_when_writable(self, repo_dir: Path, *, card_ids: Sequence[str]) -> list[str]`.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/runs/application/services/test_comment_outbox_service.py` (two blank lines
before the first `def`):

```python
def test_a_refused_write_lock_skips_the_flush_and_counts_nothing():
    with a_rig(cards("card-a"), queued(A, 0), lock_refused) as each:
        warnings = each.service.flush_when_writable(REPO, card_ids=[each.card("card-a")])
        assert outcome(each, warnings) == ([], [], [(A.key, "pending", 0, None)])


WRITABLE = [
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1)), ["card-b"],
                 ([], [posted(B)], [(A.key, "pending", 0, None), (B.key, "posted", 0, NEW)]),
                 id="only the comments of the cards named are posted"),
    pytest.param((cards("card-a"), queued(A, 0), queued(OTHER, 1, run_id=OTHER_RUN)), ["card-a"],
                 ([], [posted(A), posted(OTHER)], [(A.key, "posted", 0, NEW), (OTHER.key, "posted", 0, NEW)]),
                 id="the comments of every run on the cards named are posted"),
    pytest.param((cards("card-a"), queued(A, 0), down), ["card-a"],
                 ([will_retry(A, 1, DOWN)], [], [(A.key, "pending", 1, None)]),
                 id="a board that is down is one counted failure and one warning"),
]


@pytest.mark.parametrize("given, card_ids, then", WRITABLE)
def test_a_free_write_lock_flushes_as_flush_does(given, card_ids, then):
    with a_rig(*given) as each:
        warnings = each.service.flush_when_writable(each.where, card_ids=[each.card(title) for title in card_ids])
        assert outcome(each, warnings) == then


def test_the_write_lock_is_free_again_when_the_first_comment_is_posted(monkeypatch):
    with a_rig(cards("card-a"), queued(A, 0)) as each:
        board = each.w.app.ports.runs.board
        real = board.write_lock
        notes: list[str] = []

        @contextmanager
        def noted(repo_dir: Path | None) -> Iterator[None]:
            with real(repo_dir):
                notes.append("enter")
                yield
                notes.append("exit")

        monkeypatch.setattr(board, "write_lock", noted)
        each.service.flush_when_writable(REPO, card_ids=[each.card("card-a")])
        assert (notes, rows(each)) == (["enter", "exit", "enter", "exit"], [(A.key, "posted", 0, NEW)])
```

The `down` row works because the board's write lock is a file under the data folder, taken for any folder; only the
post (`comment_list`) fails there, as in the `test_flush` row "a board that is down ...".

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_comment_outbox_service.py`
Expected: the 5 new tests FAIL with `AttributeError: 'CommentOutboxService' object has no attribute
'flush_when_writable'`; the 26 others pass.

- [ ] **Step 3: Write the method**

In `unlit/modules/runs/application/services/comment_outbox_service.py`, insert between the end of `flush` (its
`return warnings`) and `def _post`:

```python
    def flush_when_writable(self, repo_dir: Path, *, card_ids: Sequence[str]) -> list[str]:
        """Takes the board's write lock once and gives it back at once, then answers
        `flush(repo_dir, card_ids=card_ids)`, whose first take of the lock comes after this one is given back. When
        taking it raises `BoardLockError`, answers `[]` with no comment read, posted or counted; any other exception of
        taking it propagates."""
        try:
            with self._board.write_lock(repo_dir):
                pass
        except BoardLockError:
            return []
        return self.flush(repo_dir, card_ids=card_ids)
```

`Sequence`, `Path` and `BoardLockError` are already imported in that file.

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_comment_outbox_service.py`
Expected: `31 passed`.

Then: `uv run ruff check` → `All checks passed!`; `timeout 300 uv run xarch check --strict` → ends with `OK: no
violations` in its output and exit 0.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/comment_outbox_service.py \
        tests/modules/runs/application/services/test_comment_outbox_service.py
git commit -m "feat(runs): flush_when_writable skips the flush when the board's write lock is refused" \
  -m "Plan-Hash: <the plan hash>" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: the end pass of `MilestoneEngineService.run`, its whole-run tests and the README

**Files:**
- Create: `tests/modules/runs/application/services/test_milestone_engine_end.py`
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (method `run` and its docstring; new
  method `_end_pass` just before `_ended`)
- Modify: `README.md` (section "Changing the board of a paused run")

**Interfaces:**
- Consumes: `CommentOutboxService.flush_when_writable(repo_dir, *, card_ids)` (Task 1);
  `MarkRepairService.finish(story_id, subtask_ids, root, *, run_id) -> list[str]` (card 2.1, commit `aa1c56d9`);
  `LaneOutcome.story: str | None`, `LaneOutcome.completed: tuple[str, ...]`; the module's `_add_new(warnings, texts)`
  and `_to_completion(work, stop=None)`. Test support: `milestone_program.a_board`, `a_story`, `playing`, `run_id`,
  `run_rows`, `stored`, `PREFIX`; `wired.Wired`; `Wired.engine(supervisors=None, workflow_digests=None,
  integrations=None, replans="wired")`, `Wired.story_runs()`, `Wired.milestone_preflights()`,
  `Wired.integrations(run)`, `Wired.statuses()`; `MilestoneRunService(preflight, engine).run(milestone, *, root,
  base_branch, branch_prefix, commands, resume_run_id, ...)`.
- Produces: `MilestoneEngineService._end_pass(self, pre: MilestonePreflight, outcomes: Sequence[LaneOutcome]) ->
  list[str]` (private). In the new test file, for the second card: `BOARD_DB`, `LockedBoard` (`take()`, `release()`),
  the fixture `locked_board`, `fresh(w, engine) -> dict`, `comment_row(w, key) -> tuple[str, int]`,
  `done_key(w, title) -> str`, `released_after_the_repair(monkeypatch, board) -> None`.

How the whole-run tests steer the board's database: `LockedBoard.take` opens its own `sqlite3` connection to
`DATA / "unlit" / "unlit.db"` and runs `BEGIN IMMEDIATE`, so every board write fails after the busy timeout, which the
fixture sets to 0.05 s through `unlit.infra.sql.client._BUSY_TIMEOUT` before the board is made; reads still work.
`playing(w, calls={(title, phase): call})` runs `call` on the lane's thread just before the agent plays `phase` for
`title`. The fixture closes the connection after the test also when an assertion failed.

- [ ] **Step 1: Write the failing whole-run tests**

Run first: `uv run xarch where tests/modules/runs/application/services/test_milestone_engine_end.py` (expect the
integration tier, test code from `tests/modules/runs/` only).

Create `tests/modules/runs/application/services/test_milestone_engine_end.py` with exactly:

```python
import asyncio
import sqlite3
from collections.abc import Iterator, Sequence
from typing import Any

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.runs.application.services.milestone_program import (
    PREFIX,
    a_board,
    a_story,
    playing,
    run_id,
    run_rows,
    stored,
)
from tests.modules.runs.application.wired import Wired
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
from unlit.modules.runs.domain.models import Run

BOARD_DB = DATA / "unlit" / "unlit.db"
"""The board's database under the sandbox data folder, where `a_board` puts it."""


class LockedBoard:
    """The board's database as another process holds it: `take` begins a write on a connection of its own, so every
    write of the board is refused once the short busy timeout runs out, and `release` closes that connection. Both may
    be called from a lane's thread; `release` with nothing taken does nothing."""

    def __init__(self) -> None:
        self.held: sqlite3.Connection | None = None

    def take(self) -> None:
        self.held = sqlite3.connect(BOARD_DB, isolation_level=None, check_same_thread=False)
        self.held.execute("BEGIN IMMEDIATE")

    def release(self) -> None:
        held, self.held = self.held, None
        if held is not None:
            held.close()


@pytest.fixture
def locked_board(monkeypatch: pytest.MonkeyPatch) -> Iterator[LockedBoard]:
    monkeypatch.setattr("unlit.infra.sql.client._BUSY_TIMEOUT", 0.05)
    board = LockedBoard()
    yield board
    board.release()


def fresh(w: Wired, engine: MilestoneEngineService) -> dict[str, Any]:
    """The report of a fresh run of `M` by `engine`, from `REPO` onto `main` under `PREFIX`, with the suite `true`."""
    given = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    return MilestoneRunService(w.milestone_preflights(), engine).run(w.ids["M"], **given)


def comment_row(w: Wired, key: str) -> tuple[str, int]:
    """The state and the failed attempts of the outbox row `key`."""
    with w.app.run_store.connect() as connection:
        row = connection.execute("SELECT state, failed_attempts FROM board_comments WHERE key = ?", (key,)).fetchone()
    return row["state"], row["failed_attempts"]


def done_key(w: Wired, title: str) -> str:
    return f"{run_id(w)}/{w.ids[title]}/done"


def released_after_the_repair(monkeypatch: pytest.MonkeyPatch, board: LockedBoard) -> None:
    """`board` is released as the first `MarkRepairService.repair` returns or raises."""
    real = MarkRepairService.repair

    def repair(self: MarkRepairService, *args: Any, **given: Any) -> list[str]:
        try:
            return real(self, *args, **given)
        finally:
            board.release()

    monkeypatch.setattr(MarkRepairService, "repair", repair)


def test_a_mark_missed_under_a_locked_board_is_written_before_integrate(locked_board):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("a1", "review"): locked_board.take, ("b1", "explore"): locked_board.release})
    at_integrate: list[str] = []

    def integrations(run: Run) -> IntegrationService:
        at_integrate.append(w.statuses()["a1"])
        return w.integrations(run)

    report = fresh(w, w.engine(integrations=integrations))

    repaired = f"re-applied the mark 'done' on {w.ids['a1']}: the board said 'in_progress'"
    assert (report["done"], at_integrate, repaired in report["warnings"]) == (True, ["done"], True)
    assert (w.statuses()["a1"], w.statuses()["A"], comment_row(w, done_key(w, "a1"))) == ("done", "done", ("posted", 1))


def test_a_comment_that_failed_on_a_card_that_is_not_the_last_of_its_story_is_posted_at_the_end(locked_board):
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a1", "review"): locked_board.take, ("a2", "explore"): locked_board.release})

    report = fresh(w, w.engine())

    assert (report["done"], w.statuses()["a1"], comment_row(w, done_key(w, "a1"))) == (True, "done", ("posted", 1))


def test_an_error_of_the_end_flush_is_a_warning_and_the_run_is_recorded_done(monkeypatch):
    w = a_board(a_story("A", "a1", "a2"))
    outbox = w.app.ports.runs.outbox
    real = outbox.pending_comments
    built = {w.ids["a1"], w.ids["a2"]}
    raised: list[bool] = []

    def pending_comments(run: str | None, cards: Sequence[str] | None) -> Any:
        if not raised and cards is not None and set(cards) == built:
            raised.append(True)
            raise RuntimeError("the outbox is away")
        return real(run, cards)

    monkeypatch.setattr(outbox, "pending_comments", pending_comments)

    report = fresh(w, w.engine())

    failed = "could not post the queued comments of the finished cards: RuntimeError: the outbox is away"
    assert (report["done"], stored(w).status, failed in report["warnings"]) == (True, "done", True)


def test_a_story_run_that_ends_clean_writes_its_missed_mark(locked_board, monkeypatch):
    w = a_board(a_story("A", "a1"))
    playing(w, calls={("a1", "review"): locked_board.take})
    released_after_the_repair(monkeypatch, locked_board)

    given = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}
    report = asyncio.run(w.story_runs().run(w.ids["A"], **given))

    assert (report["done"], w.statuses()["a1"], w.statuses()["A"]) == (True, "done", "done")


def test_a_story_whose_marks_raise_is_a_warning_and_the_next_story_is_still_marked(monkeypatch):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    real = MarkRepairService.finish
    asked: list[str] = []

    def finish(self: MarkRepairService, story_id: str, *args: Any, **given: Any) -> list[str]:
        asked.append(story_id)
        if story_id == w.ids["A"]:
            raise RuntimeError("the marks are away")
        return real(self, story_id, *args, **given)

    monkeypatch.setattr(MarkRepairService, "finish", finish)

    report = fresh(w, w.engine())

    failed = f"could not repair the marks of story {w.ids['A']}: RuntimeError: the marks are away"
    assert (report["done"], asked, failed in report["warnings"]) == (True, [w.ids["A"], w.ids["B"]], True)


def test_a_keyboard_interrupt_of_the_end_pass_propagates_with_no_final_run_row(monkeypatch):
    w = a_board(a_story("A", "a1"))

    def finish(*_: object, **__: object) -> list[str]:
        raise KeyboardInterrupt

    monkeypatch.setattr(MarkRepairService, "finish", finish)

    with pytest.raises(KeyboardInterrupt):
        fresh(w, w.engine())

    assert run_rows(w) == ["started"]
```

What each test pins:
1. `test_a_mark_missed_under_a_locked_board_is_written_before_integrate`: `a1`'s `mark_done`, done comment and the
   lane's repair all fail under the lock; the end pass writes `done` (story `A` rolls up to `done`) and posts the
   comment (`posted`, its one earlier failure kept); the integration factory, called after the end pass, already
   reads `done`.
2. `test_a_comment_that_failed_on_a_card_that_is_not_the_last_of_its_story_is_posted_at_the_end`: the lane's own
   repair writes `a1`'s mark (the lock is gone by then), so only the flush is left to the end pass.
3. `test_an_error_of_the_end_flush_is_a_warning_and_the_run_is_recorded_done`: the outbox read raises once, on the
   first call whose cards are exactly `{a1, a2}` — the end flush; the start flush (it holds `M`) and the lanes'
   posts (one card each) are untouched.
4. `test_a_story_run_that_ends_clean_writes_its_missed_mark`: the lock is let go as the lane's `repair` returns; the
   end pass calls `finish`, which is not wrapped.
5. and 6. are the Review Focus tests 1 and 2.

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_end.py`
Expected: `6 failed`. Each fails on its own assertion: test 1 on `at_integrate == ["in_progress"]` and `a1` still
`in_progress`; test 2 on the comment row `("pending", 1)`; test 3 and the `finish` test on the missing warning (and
`asked == []`); test 4 on `a1` `in_progress`; the `KeyboardInterrupt` test on `DID NOT RAISE`.

- [ ] **Step 3: Add the end pass**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, method `run`, after the block of the refused
board and before the block of the story run. Replace:

```python
            payload = _report(pre, recorded, _refused_payload(pre.run_id, refused, completed, warnings), built)
            return await _to_completion(partial(_run_end, pre, poster, recorded, payload, total))
        if pre.run_record.config.story_id is not None:
```

with:

```python
            payload = _report(pre, recorded, _refused_payload(pre.run_id, refused, completed, warnings), built)
            return await _to_completion(partial(_run_end, pre, poster, recorded, payload, total))
        if completed:
            _add_new(warnings, await _to_completion(partial(self._end_pass, pre, outcomes)))
        if pre.run_record.config.story_id is not None:
```

(`completed` is the list `run` already builds from every outcome's `completed`, so it is empty exactly when no lane
completed a card. No stop is passed to `_to_completion`.)

Then insert this method directly before `def _ended(`:

```python
    def _end_pass(self, pre: MilestonePreflight, outcomes: Sequence[LaneOutcome]) -> list[str]:
        """The warnings of `marks.finish` over the cards each outcome of `outcomes` completed, story by story, then of
        one `comments.flush_when_writable` over all of them; an `Exception` of one story or of the flush is one
        warning."""
        warnings: list[str] = []
        for outcome in outcomes:
            if outcome.story is None or not outcome.completed:
                continue
            try:
                warnings.extend(self._marks.finish(outcome.story, outcome.completed, pre.root, run_id=pre.run_id))
            except Exception as error:
                warnings.append(f"could not repair the marks of story {outcome.story}: {type(error).__name__}: {error}")
        built = [card for outcome in outcomes for card in outcome.completed]
        try:
            warnings.extend(self._comments.flush_when_writable(pre.root, card_ids=built))
        except Exception as error:
            warnings.append(
                f"could not post the queued comments of the finished cards: {type(error).__name__}: {error}"
            )
        return warnings

```

`Sequence`, `LaneOutcome`, `MilestonePreflight` and `partial` are already imported.

- [ ] **Step 4: Run the new tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_end.py`
Expected: `6 passed`.

- [ ] **Step 5: State the end pass in the docstring of `run`, and the README sentence**

Four replacements in the docstring of `MilestoneEngineService.run` (each old text occurs once):

(a) Replace

```text
        ends are looked at, so it wins over a `PlanRefused`. Otherwise a story run (its row names a story) ends `done`
        with no Integrate. A milestone run builds its integration once from `pre.run_record` and integrates every story
```

with

```text
        ends are looked at, so it wins over a `PlanRefused`. Otherwise, when a lane outcome completed a card, the end
        pass runs: for each outcome that completed one, in order, `marks.finish` writes `done` on its completed cards
        the board shows `in_progress`, an `Exception` being the warning `could not repair the marks of story <story
        id>: <type name>: <message>` and the next story still tried; then one `comments.flush_when_writable` over the
        completed cards and no milestone or story card, an `Exception` being the warning `could not post the queued
        comments of the finished cards: <type name>: <message>`. Neither fails the run; a `BaseException` that is not
        an `Exception` propagates, with no final run row and no run-end comment. Then a story run (its row names a
        story) ends `done` with no Integrate. A milestone run builds its integration once from `pre.run_record` and
        integrates every story
```

(b) Replace

```text
        Every board and git call made here (the start flush, the re-roll, Integrate and the comments at the end) runs
        on a worker thread, so runs sharing the loop keep being served; a cancellation waits for the one in flight.
```

with

```text
        Every board and git call made here (the start flush, the re-roll, the end pass, Integrate and the comments at
        the end) runs on a worker thread, so runs sharing the loop keep being served; a cancellation waits for the one
        in flight.
```

(c) Replace

```text
        then the lanes' in wave order, then Integrate's, then the engine's comments'.
```

with

```text
        then the lanes' in wave order, then the end pass's (a text the list holds already not added again), then
        Integrate's, then the engine's comments'.
```

(d) Replace

```text
        of a record or of a flush that is not a board refusal propagates unchanged. A cancellation that arrives while
        Integrate's thread runs aborts the run's stop, killing the resolver's agent, and is held until the thread
        returns, then propagates, its result dropped, no final row written and no cancel or run-end comment posted.
```

with

```text
        of a record or of the start flush that is not a board refusal propagates unchanged. A cancellation that
        arrives while Integrate's thread runs aborts the run's stop, killing the resolver's agent, and is held until
        the thread returns, then propagates, its result dropped, no final row written and no cancel or run-end comment
        posted.
```

README: find the paragraph that starts "When the board missed the `done` mark of a built card" (section "Changing
the board of a paused run"; find it by its words, not by line number) and replace the whole paragraph

```text
When the board missed the `done` mark of a built card, the resume writes it and warns `re-applied the mark`. In a
paused run, a card you set to `todo` after the run finished it is left as you set it; a live run writes `done` again
while the card's story's lane runs.
```

with

```text
When the board missed the `done` mark of a built card, the resume writes it and warns `re-applied the mark`. A run
that ends `done` writes the mark itself before Integrate, for each card it built that the board still shows
`in_progress`, and tries once more to post those cards' comments. In a paused run, a card you set to `todo` after the
run finished it is left as you set it; a live run writes `done` again while the card's story's lane runs.
```

- [ ] **Step 6: Run the four files of spec 5, ruff and xarch**

Run (about four minutes on four workers):
`timeout 580 uv run pytest -q -n 4 tests/modules/runs/application/services/test_comment_outbox_service.py
tests/modules/runs/application/services/test_milestone_engine_end.py
tests/modules/runs/application/services/test_milestone_engine_service.py
tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: all pass (292 with this card's test file; 296 were measured with the four guards in). In particular
`test_the_warnings_are_one_list_start_flush_lanes_then_comments` and
`test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows` pass unedited. **If any existing test
fails, stop and report it; do not change it.**

Then `uv run ruff check` → `All checks passed!` and `timeout 300 uv run xarch check --strict` → `OK: no violations`,
exit 0. If a guard refuses and its `fix:` asks for a change outside this card, stop and report.

- [ ] **Step 7: Check the size**

Run: `git diff -M --numstat aa1c56d9 -- unlit tests`
Expected, summed over added and removed: about 277 (outbox 12, outbox tests 44, engine 41 + 8, new test file 172).
If the sum passes 300, stop and report it.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py \
        tests/modules/runs/application/services/test_milestone_engine_end.py README.md
git commit -m "feat(runs): a run that ends clean writes the marks and posts the comments of the cards it built" \
  -m "Plan-Hash: <the plan hash>" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Appendix: the second card: the four guards (spec 5.2, tests 5 to 8), not built in this card

Cut a new card for these after this card has landed; they are the split spec 6 names. Each passes today and with this
card's code; each fails on its own assertion under the mutant named. Added to the end of
`tests/modules/runs/application/services/test_milestone_engine_end.py`, with these imports added to the file's
existing ones: `from tests.fakes.scripted_agent import Passes`; `BLOCKED`, `Steering` and `a_leftover_comment` in
the `milestone_program` import; `marked` in the `wired` import (`from tests.modules.runs.application.wired import
Wired, marked`); `from unlit.modules.runs.domain.errors import BoardError`.

Why `replans=None` in two of them: the wired replan's catch-up (`_board_caught_up` → `MarkRepairService.repair`)
writes `done` over a built card a person set to `todo` or that reads `in_progress`, so with it the guards would
measure the replan, not the end pass.

| Guard | Mutant it catches | Its failing assertion under the mutant |
|---|---|---|
| `test_a_built_card_set_back_to_todo_after_its_lane_ended_stays_todo` | `repair` in place of `finish` | `'done' != 'todo'` |
| `test_a_card_an_earlier_process_of_the_run_built_is_not_touched` | `finish` over every story row of the run | `a1` was shown |
| `test_the_end_flush_leaves_the_milestone_card_s_comment_alone` | the milestone card in the flush | `('abandoned', 3) != ('pending', 2)` |
| `test_a_run_that_ends_escalated_makes_no_end_pass` | the end pass before the cancel answer | `'done' != 'in_progress'` |

```python
def test_a_built_card_set_back_to_todo_after_its_lane_ended_stays_todo():
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, calls={("b1", "explore"): lambda: marked(w, "a1", "todo")})

    report = fresh(w, w.engine(replans=None))

    assert (report["done"], w.statuses()["a1"]) == (True, "todo")


def test_a_card_an_earlier_process_of_the_run_built_is_not_touched(monkeypatch):
    w = a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))
    steer = Steering(w)
    playing(w, calls={("b1", "explore"): lambda: steer.stop.request("pause")})
    assert fresh(w, w.engine(steer.supervisors))["paused"] is True
    board = w.app.ports.runs.board
    real = board.show
    shown: list[str] = []

    def show(card_id: str, **given: Any) -> Any:
        shown.append(card_id)
        return real(card_id, **given)

    def built_elsewhere() -> None:
        marked(w, "a1", "in_progress")
        monkeypatch.setattr(board, "show", show)

    playing(w, calls={("b1", "implement"): built_elsewhere})
    given = {"root": REPO, "commands": ["true"], "resume_run_id": run_id(w)}
    report = MilestoneRunService(w.milestone_preflights(), w.engine(replans=None)).run(None, **given)

    assert (report["done"], w.ids["a1"] in shown) == (True, False)
    assert w.statuses()["a1"] == "in_progress"


def test_the_end_flush_leaves_the_milestone_card_s_comment_alone(monkeypatch):
    w = a_board(a_story("A", "a1"))
    a_leftover_comment(w)
    board = w.app.ports.runs.board
    real = board.comment_add

    def comment_add(card_id: str, *args: Any, **given: Any) -> str:
        if card_id == w.ids["M"]:
            raise BoardError("the milestone card is away")
        return real(card_id, *args, **given)

    monkeypatch.setattr(board, "comment_add", comment_add)

    report = fresh(w, w.engine())

    assert (report["done"], comment_row(w, "k1")) == (True, ("pending", 2))


def test_a_run_that_ends_escalated_makes_no_end_pass(locked_board, monkeypatch):
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, {"review": [Passes(), BLOCKED]}, {("a1", "review"): locked_board.take})
    released_after_the_repair(monkeypatch, locked_board)

    report = fresh(w, w.engine())

    assert (report["escalated"], w.statuses()["a1"], comment_row(w, done_key(w, "a1"))) == (
        True, "in_progress", ("pending", 1),
    )
```

---

## Self-review

- **Spec coverage.** 3.1 → Task 1 (all bullets: one take and give-back, `[]` on `BoardLockError` with nothing read or
  counted, else exactly `flush(repo_dir, card_ids=...)`, never nested — the third test, other exceptions propagate,
  docstring). 3.2 → Task 2 Step 3 (place after the four early answers and before the story run and
  `self._integrations`; skip when nothing completed; one `_to_completion` call with no stop; `finish` per story in
  outcome order, `None` story skipped, per-story warning; one flush over every completed card; `_add_new`;
  `BaseException` propagates since only `Exception` is caught) and Step 5 (docstring: place, what, both texts, run
  never failed, warnings order, worker-thread sentence, narrowed "start flush"). 3.3 → Step 5 README. 5.1 → Task 1.
  5.2 tests 1–4 → Task 2; tests 5–8 → the appendix, by spec 6's split. 5.3 → Task 2 Step 6. 6 → "The split" and
  Step 7. 7 and 8 → Global Constraints.
- **Placeholders.** None but `<the plan hash>` in the commit commands: the value the workflow's `docs_commit` step
  records for this plan, which the shepherd supplies.
- **Type consistency.** `flush_when_writable(repo_dir: Path, *, card_ids: Sequence[str]) -> list[str]` in Task 1 and
  in `_end_pass`; `finish(story_id, subtask_ids, root, *, run_id)` as defined in `mark_repair_service.py`; helper
  names in the appendix match those of Task 2's file.
- **Review Focus.** Two new tests in Task 2 (items 1, 2); item 3 by existing tests; item 4 by the appendix; item 5
  stated as untested.

---

## The spec

## 2.2 runs: a run that ends clean catches up the cards it built (plan card 3.2)

Card `e5b510ea-bb6f-402f-bc8a-76c2459a98db`. Parent design: `docs/superpowers/specs/2026-12-30-small-faults-design.md`,
section 5, fault 3 (F3.1 to F3.5, lines 246-262; decisions 5.3, lines 264-279; edge cases 5.4, lines 281-297; tests and
README 5.5, lines 299-308). Plan: `docs/superpowers/plans/2026-12-30-small-faults.md`, "Card 3.2". Where this spec and
the plan or the design differ, the card is right. It stands on card 2.1 (plan card 3.1, commit `aa1c56d9`), which added
`MarkRepairService.finish`.

### 1. Goal

When a milestone run ends clean (before Integrate) and when a story run ends clean, the run:

1. writes the `done` marks the board missed, for the cards **this process** completed, where the board still shows
   `in_progress`; and
2. tries once more to post the queued comments of those cards, unless the board's write lock is refused.

Today such a card and its story stay `in_progress` and its done comment stays `pending` after a `done` run, which
cannot be resumed, so nothing retries (design 5.1, lines 235-240).

### 2. Inherited constraints

- **The cards of this process only**: the `completed` of the lanes' outcomes, over every round (design F3.1, line 248;
  5.3 "This process's cards only", lines 268-269). A card an earlier process of the run built is never read: its claim
  is gone and another run may be building it (design 5.1, lines 242-244).
- **`in_progress` becomes `done`, nothing else does** (design F3.1, F3.2, lines 247-252; 5.3, lines 266-267). That is
  `MarkRepairService.finish`, unchanged by this card. A card a person set back to `todo` stays `todo`.
- **Each write is the warning and notice `mark_repaired` of today**: `re-applied the mark 'done' on <card>: the board
  said 'in_progress'` (design F3.1, lines 250-251). `finish` already gives both.
- **The write lock is tried once first; refused means no flush, no count, no warning** (design F3.3, lines 253-255;
  5.3, lines 274-277; 5.4, line 287).
- **The flush covers only the completed cards**: not the milestone card, not a story card (design F3.3, lines
  254-255; 5.3 "Not the milestone card", lines 270-271).
- **Neither step can fail the run**; texts as in section 3.2 below; a `BaseException` that is not an `Exception`
  propagates (design F3.4, lines 256-259; 5.3 "Every `Exception` of the flush is a warning", lines 272-273).
- **Clean end only, and only when a card was completed** (design F3.5, lines 260-262).
- **Before Integrate** (design 5.3, line 279). **A story run too** (design 5.3, line 278).
- **No lock is held while another is asked for** (design 5.4, lines 290-291).
- **No existing test changes** (design 5.5, lines 301-304).
- Plan "Rules for every card" and the card's rules: gates green with this card alone; at most about 300 changed lines,
  code and tests, by `git diff -M --numstat` (README, plans and specs not counted); no `#` comments; contract-only
  docstrings; real code wired as `bootstrap/` wires it, only edges faked, `monkeypatch` replacing one method or value
  of a real object for one test; nothing added to `tests/fakes/`; no test file imports another test file; no sleep,
  no wall clock; temporary files only through `tmp_path`/`tempfile`; nothing stored changes shape; no new command,
  option, event kind or exit code; no version bump.

### 3. Behaviour

#### 3.1 `CommentOutboxService.flush_when_writable`

File: `unlit/modules/runs/application/services/comment_outbox_service.py`.

```
flush_when_writable(self, repo_dir: Path, *, card_ids: Sequence[str]) -> list[str]
```

- Enters `self._board.write_lock(repo_dir)` once and leaves it at once, doing nothing inside.
- When entering raises `BoardLockError`: answers `[]`. No outbox row is read, no comment posted, no failure counted.
- Otherwise: answers exactly `self.flush(repo_dir, card_ids=card_ids)` (no `run_id` filter), so every behaviour of
  `flush` holds: oldest first, each post under its own take of the write lock, a `BoardError` or `BoardLockError` of a
  post counted and answered as a warning, every other exception propagating.
- The lock is free again before `flush` takes it for its first comment: the two takes are never nested.
- An exception other than `BoardLockError` from taking the lock propagates (the caller in 3.2 turns it into a warning).
- `flush` itself does not change.
- The docstring states this contract.

#### 3.2 The end pass of `MilestoneEngineService.run`

File: `unlit/modules/runs/application/services/milestone_engine_service.py`, method `run` (today lines 199-349).

**Place.** After the answers for a cancel, a lane escalation, a pause and a refused board (`refused is not None`), and
before the answer of a story run (`pre.run_record.config.story_id is not None`) and before
`self._integrations(pre.run_record)` is called. So both the story run's `done` and the milestone run's Integrate come
after it, and no other end reaches it.

**Skip.** When no lane outcome has a non-empty `completed`, nothing is done: no board read, no lock taken, no outbox
read, no warning.

**Shape.** One call on a worker thread through `_to_completion`, as the start flush is (the stop is not passed: the
pass is short and not cancelled through the run's stop). Inside it, in order:

1. For each lane outcome whose `completed` is not empty, in the order of `outcomes`:
   `self._marks.finish(outcome.story, outcome.completed, pre.root, run_id=pre.run_id)`. An outcome whose `story` is
   `None` carries no completed card in practice; the code skips it (it satisfies the type of `story`). An `Exception`
   raised for one story becomes the warning
   `could not repair the marks of story <story id>: <type name>: <message>` and the next story is still tried.
2. Then exactly one `self._comments.flush_when_writable(pre.root, card_ids=<every card of every outcome's completed, in
   outcome order>)`. The milestone card and the story cards are not in the list. An `Exception` becomes the warning
   `could not post the queued comments of the finished cards: <type name>: <message>`.
3. The warnings of both steps, in that order, are added to the run's `warnings` with `_add_new`: a text the list already
   holds is not added twice.

A `BaseException` that is not an `Exception` (for example `KeyboardInterrupt`) propagates unchanged out of `run`, with
no final run row and no run-end comment, as an exception of Integrate does today.

**Where the warnings land.** `warnings` is the one list handed to `done_payload` and to `integration.integrate`. The
end pass's texts come after the lanes' and before Integrate's and the engine's comments'. The new order of the report's
`warnings` is: the recorded stage's, the start flush's, the re-roll's, each replan's, the lanes' in wave order, **the
end pass's**, Integrate's, the engine's comments'.

**Docstring of `run`.** It states the end pass: its place (clean end only, before the story run's `done` and before
Integrate, skipped when no card was completed), what it does (the `finish` marks per story, then one
`flush_when_writable` over the completed cards only), its two warning texts, that neither can fail the run while a
non-`Exception` `BaseException` propagates, and its place in the order of `warnings`. The sentence "Every board and git
call made here ... runs on a worker thread" names the end pass too. The sentence "one of a record or of a flush that is
not a board refusal propagates unchanged" is narrowed to the start flush, since the end flush's `Exception` is a
warning.

**Not changed:** `CommentOutboxService.flush`; `LaneService._repair` and `MarkRepairService.repair`;
`MarkRepairService.finish`; the start flush; `_board_caught_up`; every end other than the clean one.

#### 3.3 README

Section "Changing the board of a paused run", the paragraph that starts "When the board missed the `done` mark of a
built card": add the sentence "A run that ends `done` writes the mark itself before Integrate, for each card it built
that the board still shows `in_progress`, and tries once more to post those cards' comments." Reflow the paragraph so no
line passes 120 characters. Find it by its first words, not by line number.

### 4. Error paths and edge cases

| Condition | Behaviour |
|---|---|
| Board write lock refused at the end | marks still tried; no flush, no failure counted, no flush warning |
| Database still locked at the end, write lock free | each mark warns (`could not re-apply` or the `finish` error as a story warning); the flush counts one more failure per comment and answers its warnings |
| `finish` raises for story A | warning `could not repair the marks of story A: ...`; story B's marks still tried; then the flush |
| `flush_when_writable` raises (e.g. the outbox read raises) | warning `could not post the queued comments of the finished cards: ...`; run ends `done` with Integrate as usual |
| `KeyboardInterrupt` in the pass | propagates; no final run row |
| A built card a person set to `todo` after its lane ended | stays `todo` (`finish` writes only over `in_progress`) |
| A card built by an earlier process of a resumed run | never read (no `show`), never written, even when the board shows it `in_progress` |
| A comment pending on the milestone card | not in the flush; its failures in one run stay at two (start flush, run-end post) |
| Run ends canceled, escalated, paused or refused | no end pass |
| Clean run, no card completed by this process | no end pass, nothing touched |
| Both marks of a card failed (it reads `todo`) | left as it is (design 5.4, lines 283-286); out of scope |

### 5. Tests

Run in a step only:
`uv run pytest -q tests/modules/runs/application/services/test_comment_outbox_service.py
tests/modules/runs/application/services/test_milestone_engine_end.py
tests/modules/runs/application/services/test_milestone_engine_service.py
tests/modules/runs/application/services/test_milestone_run_service.py`, `uv run ruff check`, `uv run xarch check
--strict`. The verify step runs the gate `uv run pytest -q -n 4`.

#### 5.1 Outbox, added to `tests/modules/runs/application/services/test_comment_outbox_service.py`

Tier: the file's own (application service over the real run store and board in the sandbox, built by `a_rig`). It is
where `flush` is proven, and these tests use its `a_rig`, `queued`, `lock_refused`, `outcome` and `rows`. All three fail
today (no such method).

- `test_a_refused_write_lock_skips_the_flush_and_counts_nothing`: `a_rig(cards("card-a"), queued(A, 0), lock_refused)`;
  `flush_when_writable(REPO, card_ids=[card-a])` answers `[]`, no board post, and the row stays
  `(A.key, "pending", 0, None)` (contrast: `flush` counts 1 in the `test_flush` row "a refused board lock is a counted
  board failure").
- `test_a_free_write_lock_flushes_as_flush_does`: a Given/When/Then table of `pytest.param` rows with ids, comparing
  `outcome(...)` of `flush_when_writable` with the expected tuple: at least the card filter (only the named card's
  comment posted) and a board that is `down` (one `will retry` warning, failure counted 1).
- `test_the_write_lock_is_free_again_when_the_first_comment_is_posted`: one pending comment; `monkeypatch` wraps the
  real `w.app.ports.runs.board.write_lock` to note each entry and exit; after the call the notes are
  `["enter", "exit", "enter", "exit"]`: entered twice, never one inside the other.

#### 5.2 Whole runs, new file `tests/modules/runs/application/services/test_milestone_engine_end.py`

Tier: integration (`uv run xarch where` reports "test, integration tier", test code from `tests/modules/runs/` only):
each test drives a whole run through the wired program (`w.milestone_runs()` / `w.story_runs()`), as `bootstrap/` wires
it, over the sandbox board and store, and asserts the report and what real reads give back. This is the only tier
where the end pass's place among the lanes, the marks, the outbox and Integrate can be seen. The file imports from
`milestone_program.py` and `wired.py` only, never from `test_milestone_run_service.py`; it holds two or three small
helpers of its own around the calls the card shows (a fresh run, a resume, the `board_comments` rows of a card).

The database lock the card describes (another `sqlite3` connection holding `BEGIN IMMEDIATE` on
`DATA / "unlit" / "unlit.db"`, with `unlit.infra.sql.client._BUSY_TIMEOUT` set to `0.05` before the board is made) is
taken and let go only through `playing(..., calls=...)` hooks or a `monkeypatch` wrapper; the test that opens the
connection closes it also when an assertion fails (a `try`/`finally` or a fixture).

Fail today (they need the end pass):

1. `test_a_mark_missed_under_a_locked_board_is_written_before_integrate`: stories A (`a1`) and B (`b1`, blocked by A);
   the lock held from `a1`'s review until `b1` explores. The run ends `done`; `a1` and story A read `done`; the done
   comment of `a1` is `posted` in `board_comments`; the report's warnings hold
   `re-applied the mark 'done' on <a1>: the board said 'in_progress'`; and when Integrate's first git call runs `a1`
   already reads `done` (an integrations factory passed to `w.engine(integrations=...)` that reads `w.statuses()` and
   answers `w.integrations(run)`).
2. `test_a_comment_that_failed_on_a_card_that_is_not_the_last_of_its_story_is_posted_at_the_end`: A holds `a1` and
   `a2`; the lock goes away when `a2` starts. The lane's own repair writes `a1`'s mark; the end pass's flush posts
   `a1`'s done comment: `posted` at the end.
3. `test_an_error_of_the_end_flush_is_a_warning_and_the_run_is_recorded_done`: `monkeypatch` makes the outbox's
   `pending_comments` raise once, at the end only (the start flush and the lanes' posts unaffected); the run row is
   `done` and the report holds `could not post the queued comments of the finished cards: <type>: <message>`.
4. `test_a_story_run_that_ends_clean_writes_its_missed_mark`: a fresh story run of A
   (`asyncio.run(w.story_runs().run(w.ids["A"], ...))`); the lock lasts over the end of A's last card and is let go as
   the lane's own `MarkRepairService.repair` returns (`monkeypatch` wraps it; the end pass calls `finish`, not
   `repair`). The run ends `done`, and the card and story A read `done`.

Guards, pass today and must keep passing (written first, seen green before the code changes):

5. `test_a_built_card_set_back_to_todo_after_its_lane_ended_stays_todo`: a person `marked` the built card `todo` after
   its lane ended (for example in the next story's agent call); at the end it still reads `todo`.
6. `test_a_card_an_earlier_process_of_the_run_built_is_not_touched`: a paused run is resumed; a card with a `done`
   row from before the resume, in a story with no lane in the resumed run, is set `in_progress` during the resumed
   run, as another run building it would leave it. At the end it stays `in_progress`, and no `show` of it is made at
   the end pass (seen by wrapping the board's `show` with `monkeypatch` from the point the end pass may start).
7. `test_the_end_flush_leaves_the_milestone_card_s_comment_alone`: a comment pending on `M` (`a_leftover_comment`);
   posts on `M` fail through the board's `comment_add` (`monkeypatch`, a `BoardError`) while the write lock stays
   free; at the end the row has `failed_attempts` 2 (the start flush and the run-end post) and is still `pending`.
8. `test_a_run_that_ends_escalated_makes_no_end_pass`: a run whose lane escalates after an earlier card was completed
   under the locked database; the card stays `in_progress` and its done comment stays `pending` with the counts of
   today.

A fix that marks or flushes too much breaks 5 to 8.

#### 5.3 Existing tests that must keep their answers, unedited

- `test_the_warnings_are_one_list_start_flush_lanes_then_comments` (`test_milestone_engine_service.py`) and
  `test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows` (`test_milestone_run_service.py`):
  the write lock is refused to the end of a `done` run, so the end flush is skipped and the exact warnings are
  unchanged (design 5.5, lines 301-304).
- Every other existing test. **Stop and say so** if any changes its answer; do not adapt it.

### 6. Size, and the split

The card counts about 230 lines. When the change would pass 300 changed lines (code and tests, `git diff -M
--numstat`, README and docs not counted), stop there and say so. The split the card names: first the outbox method,
the engine and whole-run tests 1 to 4 (with the three outbox tests); then the four guards 5 to 8 as a second card. Do
not work around the limit.

### 7. Out of scope

- A card whose two marks both failed (reads `todo`): left; its warnings are in the report (design 5.4, lines 283-286).
- The words "will retry" in a comment warning of a `done` run.
- Any change to the lane's repair, the start flush, `_board_caught_up`, `flush`, `finish`, `missing_marks` or
  `unfinished_marks`.
- The sibling cards of the milestone (faults 1, 2, 4, 5 of the design).
- Anything stored, any command, option, event kind or exit code; `tests/recordings/`, `tests/fakes/`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`, and the slot line's files.

### 8. Stop conditions

Stop and report, changing nothing further, when: an existing test changes its answer; the change would pass 300 lines;
a guard of `xarch check --strict` refuses and its `fix:` asks for a change outside this card; the card contradicts the
code.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text b2e063ad -->
