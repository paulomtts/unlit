# 4.6b runs: a board, a repository or a store that cannot be read is waited for — design spec

Card `17baa41b`, the second part of plan card 4.6. Card 4.6 (`e6a7b042`, merged on this branch as `fbd2beb6` and
`7f7ad5d0`) already tells each refusal once, as a `board_change_refused` notice and one comment on the milestone card.

**Goal.** A replan that meets a board it cannot read, a git failure of its link lookups, or a store that refuses a
read treats it like a misshapen board: it tells the reason, counts the read and waits. A refusal of work the run
already finished names the card, so a person knows which card to fix.

## Sources and inherited constraints

The design is `docs/superpowers/specs/2026-12-28-live-board-3-design.md` and the plan is
`docs/superpowers/plans/2026-12-28-live-board-3.md`, both on the local branch `docs/live-board-3-spec` (read with
`git show docs/live-board-3-spec:<path>`). Where they differ from the card, the card is right.

- Design D4, lines 368-371: "A refused read is one that raises `BoardError`, …, `WorkflowStepError` (a git error of
  the link lookups), `RecordsRefusedError` (the store is busy) or `BoardLockError` of `runs` … Any other exception
  propagates." This card adds the first three of those that `_REFUSED` lacks. `BoardLockError` belongs to the
  `prepare` step, which this card's `replan` does not have (see Out of scope).
- Design D4, lines 360-366: `BLOCKER_POLL_SECONDS` (60 s) between reads, `BOARD_WAIT_POLLS = 30`, `BOARD_WAIT_LIMIT =
  240`, the text `<error type name>: <message>`. Unchanged.
- Design 6.2, line 578: "when the watch does not ask: `watch.pick(None)`; `True` answers `pre`". Line 586: "A refused
  read (D4), from any of steps 2 to 5: … the next read makes every step again."
- Design 6.2 (`plan_watch_service.py` entry): "A `BoardError` propagates, as the card read that follows would." The
  watch's `pick` docstring (`unlit/modules/runs/application/services/plan_watch_service.py:81-82`) says a `BoardError`
  of the read leaves `asked` as it was.
- Design section 7, line 748: `board_change_refused` is a `warning` with `code` and `text` only. No new event kind.
- Plan card 4.6, lines 605-617: the three errors, "After a refused pick the next read asks the pick again", the test
  names, and the stop condition "the same reason is posted twice on the card" (line 617).
- Plan, Rules for every card (lines 45-80): tests run real code wired by `bootstrap/`, only edges faked, nothing added
  to `tests/fakes/`; only card 3.2 of this milestone (9.2 of the plan) edits `milestone_preflight_service.py`.
- `CLAUDE.md`: no `#` comments, docstrings state the contract only, temporary files only through `tempfile` or
  `tmp_path`.

## Files

- `unlit/modules/runs/application/services/replan_service.py` (change)
- `tests/modules/runs/application/services/test_replan_service.py` (new tests and small helpers only)

No other file changes. No new file, so no `xarch where` is needed.

## Behaviour

`replan(pre, watch, stop, poster: RunCommentService, *, accepted, waited, commands, allow_no_verification)` keeps
its signature.

### Three more refused errors

A read is refused when its pick (`watch.pick(None)`) or its preflight raises any of:

- the six already refused: `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`,
  `ClaimedError`, `NotResumableError`;
- `BoardError` of `unlit.modules.runs.domain.errors` (the board refused a read: an unknown card, a folder with no
  registered project). It may come from the pick or from the preflight. Never import the `BoardError` of
  `unlit/modules/workflow/domain/errors.py`; the runs board port raises the runs one;
- `WorkflowStepError` of `unlit.modules.runs.domain.errors` (git failed in a lookup of finished cards). Its subclass
  `RepositoryBusyError` is refused too, since it is a `WorkflowStepError`;
- `RecordsRefusedError` of `unlit.modules.runs.domain.errors` (the store refused a read of the preflight).

A refused read of these three is handled exactly as the others: the text is `f"{type(error).__name__}: {error}"`
(so a store refusal reads `RecordsRefusedError: <kind>: <message>`), it is told once per call by the existing
`_tell`, counted toward `BOARD_WAIT_POLLS` and `BOARD_WAIT_LIMIT`, and followed by `pause(BLOCKER_POLL_SECONDS)`.

The `RecordsRefusedError` caught inside `_tell` around `poster.post` stays as it is: that one is the store refusing
to queue the comment (the text stays untold), a different place from a store refusal of the read.

### A refused pick

- A pick that raises leaves `watch.asked` false (the watch's own contract). So the next read makes the pick again
  before any preflight.
- When that next pick finds the board readable and not drifted, it answers `True`, and the replan answers `pre`
  itself: no preflight, no `board_replan` notice, `watch.replanned` not called. A `board_change_refused` notice and
  comment of the refused pick, told earlier in the call, stay as written.
- When that next pick finds drift, the read goes on to the preflight as any other read.

### What does not change

Everything else of `replan` is unchanged: the stop check before every read, the counts and limits, the telling rule
of card 4.6, the `board_replan` notice of a replan that plans again, cancellation. Any exception not in the refused
list still propagates unchanged. The class docstring does not change (no new write).

### Docstring of `replan`

Update the paragraph that starts "A read is refused when its pick or its preflight raises":

- list the nine errors (the six, then `BoardError`, `WorkflowStepError` with its subclasses, `RecordsRefusedError`);
- replace "A refused read leaves `watch` asked." with the true contract: a refused preflight leaves `watch` asked; a
  refused pick leaves `watch` not asked, so the next read makes the pick again, and when that pick answers `True` the
  answer is `pre` itself with nothing more recorded;
- keep the rest of the paragraph (telling, limits, pause) word for word unless a sentence becomes untrue.

Contract only: no history, no card number, no implementation detail.

## Tests

All new tests go in `tests/modules/runs/application/services/test_replan_service.py`, the services tier. Reason:
`ReplanService` is tested there over the real program as `wired` builds it (real board, real SQLite run store, real
`git` in the sandbox repository), and each behaviour needs a real refusal of the board, the repository or the store,
which only this tier has. No test is in a lower tier: the change is the set of caught errors, which only means
something when a real adapter raises them.

Rules for every new test:

- Each refusal comes from a real condition (a card moved, a branch missing, a git config git cannot parse, a store
  stamped by a newer `unlit`, a project registered elsewhere). No monkeypatched raise.
- Each test runs inside `w.engine().recorded(pre)`, which holds the run so notices can be written.
- The wait is a `Pauses` with steps; the step that undoes the condition is the only way the wait ends. No sleep, no
  wall clock.
- Every test asserts the exact pauses (`[60.0]`, one refused read) and the kind of answer.
- Each test proves the refusal type by reproducing it directly in the same state before it is undone (as `refusal`
  does): `pytest.raises(<Error>)` around `resume_of(w, pre)` or the board read, keeping the text.
- No existing test and no existing assertion changes. `test_each_refusal_of_the_board_is_waited_for` keeps its list.

### 1. `test_built_work_that_moved_is_refused_naming_the_card`

- Setup, as `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan`: `w = two_stories()`,
  `marked(w, "a1", "in_progress")`, `an_interrupted_run_that_built_a1(w)`, `pre =
  w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))`.
- Inside `w.engine().recorded(pre)`: move the built card `a1` to story `B` as one chain, so the shape check passes
  and the built-work check refuses: `moved(w, "a1", "B")`, `rechained(w, "a1", "b2")`, `rechained(w, "a2")`.
  Capture `text = f"CardShapeError: {error}"` from `pytest.raises(CardShapeError)` around `resume_of(w, pre)`.
- `Pauses` step 1 puts the board back: `moved(w, "a1", "A")`, `rechained(w, "a1")`, `rechained(w, "a2", "a1")`.
- Asserts: `text.startswith("CardShapeError: built work: ")` and `w.ids["a1"] in text` (the card is named); the
  `board_change_refused` notices' texts are `[text]`; the board-refused comments of `M` are `[refused_body(w, pre,
  text)]`; the answer is a `MilestonePreflight`; pauses `[60.0]`.
- Expected text (design of `built_work_problems`, rule 3): `card <a1>, which this run built under story <A>, is now
  under story <B>; move it back, or cancel it to leave its work out`. The test asserts the prefix and the card id, not
  the whole sentence, so a rule other than 3 that still names `a1` passes. If no text names `a1`, stop and report.

### 2. `test_a_done_card_that_is_no_link_is_refused_naming_its_branch`

- `w = two_stories()`, `pre = fresh(w)`. Inside the hold: `ids = added(w, [CardSeed("d0", parent="B",
  status="done")])`, then `rechained(grown, "b1", "d0")` where `grown = replace(w, ids={**w.ids, **ids})`. `d0` is
  done, this run did not build it, its branch does not exist, and the card after it (`b1`) is open, so its link is
  needed. Capture `text` from `pytest.raises(CardShapeError)` around `resume_of(w, pre)`.
- `Pauses` step 1: `finished(grown, "d0")` (cuts `d0`'s branch from `main`), so the link passes.
- Asserts: `text` is exactly the message of `StoryCensusService._unlinked_text` (`story_census_service.py:121-124`)
  after `stack: `, that is `f"CardShapeError: stack: card {ids['d0']} is done, this run did not build it, and its branch {branch(grown, 'd0')}
  does not exist; cancel the card to leave it out of the stack"`; it names the card and the branch and says to cancel
  the card. The `board_change_refused` texts are `[text]`; one board-refused comment on `M` with that detail; the
  answer is a `MilestonePreflight` whose story `B` holds `d0`, `b1`, `b2` in that order; pauses `[60.0]`.

### 3. `test_a_git_error_of_the_link_check_is_a_refused_read`

- `w = two_stories()`, `pre = fresh(w)`. Inside the hold: the same `d0` as test 2, and `finished(grown, "d0")` before
  the replan, so the link check runs `git rev-parse` on `d0`'s refs.
- Order: make `finished(grown, "d0")` (it runs `git checkout` and `git commit`) first, and break the config only after
  it and before the replan. If another git call of the preflight fails first with an error that is not a
  `WorkflowStepError`, stop and report it (stop conditions).
- Break the repository so git fails with an exit other than 0 or 1: keep the bytes of `REPO / ".git" / "config"`,
  then write a line git cannot parse (for example `"[broken\n"`) into it. Capture `text = f"WorkflowStepError:
  {error}"` from `pytest.raises(WorkflowStepError)` around `resume_of(w, pre)`.
- `Pauses` step 1 writes the kept bytes back. The test restores them in a `finally` as well, so a failure leaves the
  sandbox repository whole.
- Asserts: `text.startswith("WorkflowStepError: ")`; the `board_change_refused` texts are `[text]`; the answer is a
  `MilestonePreflight`; pauses `[60.0]` (a refused read, then a good one).
- Why not the git lock folder of `a_git_lock_that_is_refused` (`tests/modules/runs/application/test_run.py:197`):
  `check_ref` takes no lock, so a lock folder does not make the link check fail.

### 4. `test_a_busy_store_is_a_refused_read`

- `w = two_stories()`, `pre = fresh(w)`. Inside the hold: `with_a3(w)` first (a sound change, so the pick finds drift
  and the preflight reads the store; with no drift no store read is made).
- Make the store refuse reads, as `a_store_of_a_newer_unlit` (`tests/modules/runs/application/test_run.py:190-194`):
  `store = w.app.settings.data_dir / "runs.db"`; with `closing(sqlite3.connect(store))` read `PRAGMA user_version`
  into `old`, then set `PRAGMA user_version = 1000`. Capture `text = f"RecordsRefusedError: {error}"` from
  `pytest.raises(RecordsRefusedError)` around `resume_of(w, pre)`, and assert `error.value.kind ==
  "StoreSchemaError"`.
- `Pauses` step 1 sets `PRAGMA user_version = <old>` again. A `finally` sets it back too.
- Asserts: the answer is a `MilestonePreflight` whose story `A` holds `a1`, `a2`, `a3`; exactly one `board_replan`
  notice; pauses `[60.0]`; `text.startswith("RecordsRefusedError: StoreSchemaError: ")`.
- Not asserted: the `board_change_refused` notice and comment of that read. With the store refusing, the notice may
  be dropped and the comment may not be queued (card 4.6: the text then stays untold); the next read plans, so it is
  never told. This test is about the wait, not the telling.
- A write lock (`BEGIN IMMEDIATE`) is not used: in WAL mode it refuses writes and lets reads through, and this read
  makes no write.

### 5. `test_a_board_that_cannot_be_read_at_the_last_pick_is_a_refused_read`

- `w = two_stories()`, `pre = fresh(w)`. `replan_of` builds a fresh watch, so `asked` is false and the first read
  makes the pick.
- Make the board refuse every read at `REPO` with the program's own command: register the project at another folder
  (`elsewhere = tmp_path / "elsewhere"`, created; not an ancestor of `REPO`) by running `unlit init --relink
  <REPO>` there: `CliRunner().invoke(w.app.cli, ["init", "--relink", str(REPO)], obj=w.app)` inside
  `contextlib.chdir(elsewhere)`, asserting exit code 0. Now no project is registered at or above `REPO`, so
  `board.tree(M, repo_dir=REPO)` raises `BoardError` with `no registered project at or above <REPO>; run \`unlit
  init\` there`. A small helper in the test file, `relinked(w, ref, at)`, runs one such relink (one helper, used
  twice, so no duplicate statements).
- Capture the refusal directly: `pytest.raises(BoardError)` around `w.app.ports.runs.board.tree(w.ids["M"],
  repo_dir=REPO)`, `text = f"BoardError: {error}"`.
- `Pauses` step 1 relinks back from `REPO` (`--relink str(elsewhere)`). A `finally` relinks back too, when the step
  did not run.
- No board change is made: after the relink back the board reads as `pre` holds it, no drift.
- Asserts: `answer is pre`; `replan_notices(w) == []`; the `board_change_refused` texts are `[text]` and `text ==
  f"BoardError: no registered project at or above {REPO}; run \`unlit init\` there"`; pauses `[60.0]`. The comment
  of that refusal is not asserted: its post met the same unreadable board and stays queued in the outbox, which card
  4.6 counts as told.

### Size

Source: about 10 lines (three imports, the tuple, the docstring paragraph). Tests: five tests of about 25 lines and
two small helpers, about 150 lines. About 170 changed lines in all; the stop is at 400 (`git diff -M --numstat`, plans
and specs not counted).

## Errors and edge cases the planner must keep in view

- A refused pick must not make the next read skip the pick: `_reread` already picks while `watch.asked` is false. No
  code change is expected there; test 5 pins it.
- A `RecordsRefusedError` of the read and one of `post` are different: the first is a refused read, the second
  leaves a text untold. Both stay.
- In test 4 the tell runs while the store refuses. If `record_notice` or `post` raises anything other than a store
  refusal there (for example `LeaseLostError`), the test fails with it: stop and report it, do not catch it.
- A `BoardError` of the comment post is not raised to `replan` (the outbox keeps the comment queued); nothing changes
  there.
- Restoring the sandbox in `finally` (git config, `user_version`, project root) keeps a failed test from breaking the
  next one in the same worker.

## Out of scope

- `BoardLockError` as a refused read (design D4, line 370): it comes from `prepare` under the board's write lock,
  which a later card of story 4 adds to `replan`'s signature (plan Rules, "the cards of S4 build that signature up one
  argument at a time").
- The text of a held card, without the holder's pid, host and heartbeat age: card 4.7.
- Any change to `milestone_preflight_service.py` (card 3.2), `story_census_service.py`, `plan_watch_service.py`, the
  outbox, the store, or `tests/fakes/`, `wired.py`, `milestone_program.py`.
- New fields, events, commands, options or exit codes: none.

## Stop conditions

- The same reason is posted twice on the milestone card (plan line 617).
- A refusal in tests 1 to 5 cannot be made with a real condition as described: stop and say which, do not
  monkeypatch a raise.
- An existing test fails.
- More than 400 changed lines.

---

# 4.6b runs: a board, a repository or a store that cannot be read is waited for — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A replan treats a `BoardError`, a `WorkflowStepError` (and its subclasses) and a `RecordsRefusedError` of its pick or its preflight as a refused read: it tells the reason once, counts the read and waits. Tests show that a refusal of work the run already finished names the card.

**Architecture:** One tuple, `_REFUSED` in `unlit/modules/runs/application/services/replan_service.py`, gets three more error classes, and the `replan` docstring is changed to match. No other code changes: `_reread` already makes the pick again while `watch.asked` is false, and a pick that raises leaves `asked` false. Every new test is in the services tier (`tests/modules/runs/application/services/test_replan_service.py`). Each test uses the real program as `wired` builds it and makes each refusal from a real condition: a card moved, a branch missing, a git config git cannot parse, a store stamped by a newer `unlit`, a project relinked to another folder.

**Tech Stack:** Python 3.13, asyncio, pytest (`uv run pytest`), SQLite (`sqlite3`), git, typer's `CliRunner`.

**Spec:** `docs/superpowers/specs/4-6b-runs-a-board-a-17baa41b.md` (repeated in full above this line).

## Corrections to the spec (checked against the real program before this plan was written)

A throwaway probe ran each setup against the real program. Each refusal type and text below is what the program
actually gave. The probe file was deleted afterwards. Where the spec is wrong, the plan follows the program:

1. **Test 1, the move.** The spec says `rechained(w, "a1", "b2")`, but `two_stories()` has no `b2`: story `B` holds only
   `b1`. The plan uses `rechained(w, "a1", "b1")`.
2. **Test 1, drift.** If the move is the only change, the pick answers `True` (the probe printed `pick: True`). `a1` is
   built, so the watch settles it, and `pending_work` leaves settled cards out. So `A` still reads `(a2,)` and `B`
   reads `(b1,)`, which is no drift, and the replan answers `pre` with no pause. The plan therefore first adds the
   sound change `with_a3(w)`, so the pick finds drift and the preflight runs. After that the probe printed
   `pick: False`, and the preflight raised `CardShapeError built work: card <a1>, which this run built under story <A>,
   is now under story <B>; move it back, or cancel it to leave its work out`. The answer, after the board is put back,
   holds `a1`, `a2`, `a3` in story `A`.
3. **Test 2, story `B`.** The spec says `B` holds `d0`, `b1`, `b2`. With `two_stories()` it holds `d0`, `b1`, as the
   probe printed.

Confirmed by the probe, unchanged from the spec:
- Test 2: `CardShapeError stack: card <d0> is done, this run did not build it, and its branch m3/task-d0-<short> does not exist; cancel the card to leave it out of the stack`.
- Test 3: `WorkflowStepError fatal: bad config line 1 in file .git/config (argv=[... 'rev-parse', '--verify', '--quiet', 'refs/remotes/origin/m3/task-d0-...'], exit_code=128)`.
- Test 4: `RecordsRefusedError`, `kind == "StoreSchemaError"`, `str` starts with `StoreSchemaError: `; the old `user_version` is `1`.
- Test 5: `unlit init --relink <REPO>` run in `tmp_path / "elsewhere"` exits 0; then `board.tree(M, repo_dir=REPO)` raises `BoardError: no registered project at or above <REPO>; run \`unlit init\` there`; relinking back from `REPO` reads `M` again.
- `RunstoreRunRecords.record_notice` drops a store refusal (`unlit/modules/runs/adapters/runstore_run_records.py:129`), so test 4's tell does not raise from the notice.

## Global Constraints

- Files changed: only `unlit/modules/runs/application/services/replan_service.py` and `tests/modules/runs/application/services/test_replan_service.py`. No new file.
- Import `BoardError`, `WorkflowStepError`, `RecordsRefusedError` from `unlit.modules.runs.domain.errors`. Never import the `BoardError` of `unlit/modules/workflow/domain/errors.py`.
- `replan(pre, watch, stop, poster: RunCommentService, *, accepted, waited, commands, allow_no_verification)` keeps its signature.
- The text of a refused read is `f"{type(error).__name__}: {error}"`; `BOARD_WAIT_POLLS = 30`, `BOARD_WAIT_LIMIT = 240`, `BLOCKER_POLL_SECONDS` (60 s) are unchanged. No new event kind; `board_change_refused` is a `warning` with `code` and `text` only.
- The `RecordsRefusedError` caught inside `_tell` around `poster.post` stays as it is.
- No `#` comments in `unlit/` or `tests/` (the `xarch` guard `no-comments`). Docstrings state the contract only: no history, no card number, no implementation detail.
- `xarch` guard `no-duplicates` (`min_statements: 4`): no run of 4 or more like statements may repeat. The helpers below exist to keep the tests apart; do not inline them.
- Tests run real code wired by `bootstrap/`, only edges faked, nothing added to `tests/fakes/`, `wired.py` or `milestone_program.py`. No monkeypatched raise for the new tests.
- Temporary files only through `tempfile` or `tmp_path`. Every change to the sandbox (git config, store `user_version`, project root) is undone in a `finally` too.
- No existing test and no existing assertion changes; `test_each_refusal_of_the_board_is_waited_for` keeps its list.
- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (line length 140, from `ruff.toml`).
- Size: about 200 changed lines; stop at 400 (`git diff -M --numstat`, plans and specs not counted).
- Stop conditions: the same reason posted twice on the milestone card; a refusal that cannot be made with a real condition; an existing test fails; more than 400 changed lines. In test 4, if `record_notice` or `post` raises something other than a store refusal (for example `LeaseLostError`), stop and report it. Do not catch it.

## Review Focus

1. **A refused pick and then a board that changed.** When the board can be read again, the pick must report drift and the replan must plan again. It must not answer `pre`. Pinned by `test_a_refused_pick_reads_a_changed_board_the_next_time` (Task 1).
2. **A failed test leaves the sandbox broken.** A broken git config or a store stamped `1000` would break the next test on the same worker. Each test restores in a `finally`, and asserts that the sandbox is whole after the run: `config.read_bytes() == kept` in test 3, and the store's version back at `old` in test 4 (Task 1).
3. **The same reason told twice.** One refused read, then a good one, must give exactly one notice and one comment. Pinned by `[text]` and `[refused_body(...)]` in tests 1 and 2 (Task 2), and by `[text]` in tests 3 and 5 (Task 1).
4. **A store refusal of the read is confused with a store refusal of the comment.** The first is a refused read and the wait goes on; the second leaves the text untold. Pinned by test 4 (Task 1) together with the existing `test_a_refusal_the_store_could_not_take_is_told_at_the_next_read`, which must stay green.
5. **An error outside the list is swallowed by mistake.** It must still propagate. Pinned by the existing `test_an_unexpected_error_propagates` (a `RuntimeError`), which must stay green. The new classes are listed by name, never by a common base such as `RuntimeError`.

---

### Task 1: A board, a repository or a store that refuses a read is a refused read

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py:19-27` (imports), `:46-48` (`_REFUSED`), `:108-122` (the docstring paragraph)
- Test: `tests/modules/runs/application/services/test_replan_service.py` (imports at the top; new helpers and tests at the end of the file)

**Interfaces:**
- Consumes (all exist already in the test file or its imports): `two_stories()`, `fresh(w)`, `resume_of(w, pre)`, `replan_of(w, pre, *, pause=...)`, `Pauses(steps)` with `.seconds`, `with_a3(w)`, `subtask_ids(pre, story_id)`, `replan_notices(w)`, `refusal_notices(w)`, `finished(w, *titles)`, `added(w, seeds)`, `rechained(w, title, *blockers)`, `CardSeed`, `REPO`, `Wired`, `replace` (from `dataclasses`), `sqlite3`.
- Produces for Task 2: `a_done_card_before_b1(w: Wired) -> Wired`. It answers `w` with `"d0"` in `ids`. `d0` is `done` under `B`, it blocks `b1`, and its branch is not cut.

- [ ] **Step 1: Add the imports to the test file**

In `tests/modules/runs/application/services/test_replan_service.py`, change the top of the file:

```python
import asyncio
import contextlib
import re
import sqlite3
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner
```

and the errors import block:

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    NotResumableError,
    RecordsRefusedError,
    StoryBlockedError,
    WorkflowStepError,
)
```

Every other import line stays as it is.

- [ ] **Step 2: Write the failing tests and their helpers**

Append to the end of `tests/modules/runs/application/services/test_replan_service.py`:

```python
def told(w: Wired) -> list[str]:
    """The `text` of each `board_change_refused` warning the store holds, of every run, oldest first."""
    return [notice["text"] for notice in refusal_notices(w)]


def relinked(w: Wired, ref: Path, at: Path) -> None:
    """Point the board's project whose root is `ref` at the folder `at`, through the program's own `init --relink`."""
    with contextlib.chdir(at):
        result = CliRunner().invoke(w.app.cli, ["init", "--relink", str(ref)], obj=w.app)
    assert result.exit_code == 0, result.output


@contextlib.contextmanager
def unregistered(w: Wired, elsewhere: Path) -> Iterator[Callable[[], None]]:
    """While the block runs, the board's project of `REPO` has its root at `elsewhere`, a new folder, so no project is
    registered at or above `REPO`. It answers the call that puts the root back at `REPO`. That call relinks once at
    most, and it is made at the latest when the block ends, on an error too."""
    elsewhere.mkdir()
    relinked(w, REPO, elsewhere)
    back: list[bool] = []

    def relink_back() -> None:
        if not back:
            relinked(w, elsewhere, REPO)
            back.append(True)

    try:
        yield relink_back
    finally:
        relink_back()


def a_done_card_before_b1(w: Wired) -> Wired:
    """`w` with `d0`, `done`, added under `B` and made the only blocker of `b1`; `d0`'s branch is not cut. Answers `w`
    with `d0` among its ids."""
    ids = added(w, [CardSeed("d0", parent="B", status="done")])
    grown = replace(w, ids={**w.ids, **ids})
    rechained(grown, "b1", "d0")
    return grown


def stamped(w: Wired, version: int) -> int:
    """Stamp `w`'s run store with the schema version `version`, answering the version it held before."""
    with contextlib.closing(sqlite3.connect(w.app.settings.data_dir / "runs.db")) as connection:
        held = connection.execute("PRAGMA user_version").fetchone()[0]
        connection.execute(f"PRAGMA user_version = {int(version)}")
    return held


def test_a_board_that_cannot_be_read_at_the_last_pick_is_a_refused_read(tmp_path: Path):
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre), unregistered(w, tmp_path / "elsewhere") as relink_back:
        with pytest.raises(BoardError) as direct:
            w.app.ports.runs.board.tree(w.ids["M"], repo_dir=REPO)
        pauses = Pauses({1: relink_back})
        answer = replan_of(w, pre, pause=pauses)

    text = f"BoardError: {direct.value}"
    assert (answer is pre, replan_notices(w), told(w), pauses.seconds) == (True, [], [text], [60.0])
    assert text == f"BoardError: no registered project at or above {REPO}; run `unlit init` there"


def test_a_refused_pick_reads_a_changed_board_the_next_time(tmp_path: Path):
    w = two_stories()
    pre = fresh(w)
    grown: dict[str, str] = {}

    with w.engine().recorded(pre), unregistered(w, tmp_path / "elsewhere") as relink_back:

        def back_and_grown() -> None:
            relink_back()
            grown.update(with_a3(w))

        answer = replan_of(w, pre, pause=Pauses({1: back_and_grown}))

    assert isinstance(answer, MilestonePreflight)
    assert (subtask_ids(answer, w.ids["A"]), len(replan_notices(w))) == ([w.ids["a1"], w.ids["a2"], grown["a3"]], 1)


def test_a_git_error_of_the_link_check_is_a_refused_read():
    w = two_stories()
    pre = fresh(w)
    config = REPO / ".git" / "config"

    with w.engine().recorded(pre):
        finished(a_done_card_before_b1(w), "d0")
        kept = config.read_bytes()
        pauses = Pauses({1: lambda: config.write_bytes(kept)})
        config.write_text("[broken\n", encoding="utf-8")
        try:
            with pytest.raises(WorkflowStepError) as direct:
                resume_of(w, pre)
            answer = replan_of(w, pre, pause=pauses)
        finally:
            config.write_bytes(kept)

    text = f"WorkflowStepError: {direct.value}"
    assert isinstance(answer, MilestonePreflight)
    assert (text.startswith("WorkflowStepError: "), told(w), pauses.seconds, config.read_bytes() == kept) == (
        True, [text], [60.0], True,
    )


def test_a_busy_store_is_a_refused_read():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        ids = with_a3(w)
        old = stamped(w, 1000)
        pauses = Pauses({1: lambda: stamped(w, old)})
        try:
            with pytest.raises(RecordsRefusedError) as direct:
                resume_of(w, pre)
            answer = replan_of(w, pre, pause=pauses)
        finally:
            restored = stamped(w, old)

    text = f"RecordsRefusedError: {direct.value}"
    assert isinstance(answer, MilestonePreflight)
    assert (subtask_ids(answer, w.ids["A"]), len(replan_notices(w)), pauses.seconds) == (
        [w.ids["a1"], w.ids["a2"], ids["a3"]], 1, [60.0],
    )
    assert (direct.value.kind, text.startswith("RecordsRefusedError: StoreSchemaError: "), restored) == (
        "StoreSchemaError", True, old,
    )
```

Notes for the engineer:
- In `test_a_busy_store_is_a_refused_read`, `restored` is the version the store held when the `finally` ran. After a
  good run, pause step 1 has already put `old` back, so `restored == old` shows that the wait ended with the store whole.
- In `test_a_busy_store_is_a_refused_read`, do not assert the `board_change_refused` notice or the comment of the
  refused read. While the store refuses, the notice is dropped and the comment is not queued, and the next read plans
  again, so the text is never told. This test is about the wait.
- In the relink tests, do not assert the comment of the refusal. Its post met the same unreadable board, so it stays
  queued in the outbox, which counts as told.
- `with a, b as x:` leaves `b` first, so `unregistered` puts the project back before `recorded` lets the run go.

- [ ] **Step 3: Run the new tests to verify they fail**

Run: `timeout 600 uv run pytest -q -p no:xdist tests/modules/runs/application/services/test_replan_service.py -k "last_pick or refused_pick_reads or git_error_of_the_link or busy_store"`

Expected: 4 failed. The two relink tests fail with `unlit.modules.runs.domain.errors.BoardError: no registered project at or above ...`, raised out of `replan`. The git test fails with `WorkflowStepError: fatal: bad config line 1 ...`. The store test fails with `RecordsRefusedError: StoreSchemaError: ...`. If any test fails for another reason (an `AssertionError` from the setup, a `CliRunner` exit other than 0, a different error type), stop and report it. That would be a stop condition of the spec.

- [ ] **Step 4: Add the three errors to the refused tuple**

In `unlit/modules/runs/application/services/replan_service.py`, replace the errors import block:

```python
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    NotResumableError,
    RecordsRefusedError,
    StoryBlockedError,
    WorkflowStepError,
)
```

and replace `_REFUSED`:

```python
_REFUSED = (
    CensusOrderError, DependencyCycleError, CardShapeError, StoryBlockedError, ClaimedError, NotResumableError,
    BoardError, WorkflowStepError, RecordsRefusedError,
)
```

- [ ] **Step 5: Update the `replan` docstring**

In the same file, replace the whole paragraph that runs from `A read is refused when its pick or its preflight raises`
to `counts and the told texts belong to the call: a second call starts from zero and tells again.` (lines 108-122) with
this text, indented 8 spaces as it is now:

```
        A read is refused when its pick or its preflight raises `CensusOrderError`, `DependencyCycleError`,
        `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`, `BoardError` (the board refused a
        read), `WorkflowStepError` or any of its subclasses (git failed in a lookup of finished cards) or
        `RecordsRefusedError` (the store refused a read); its text is `<error type name>: <message>`. A refused
        preflight leaves `watch` asked. A refused pick leaves `watch` not asked, so the next read makes the pick again,
        and when that pick answers `True` the answer is `pre` itself with nothing more recorded. A refused read whose
        text is not yet told in this call tells it first, in one `waited` call: `record_notice("warning", payload)` with
        no story id and no card id, the payload exactly `code` `board_change_refused` and `text`, then `poster.post` of
        `compose_board_refused` for `pre.run_id`, `poster.token`, the id of `pre.milestone_card`, the text,
        `BOARD_WAIT_POLLS` and `BLOCKER_POLL_SECONDS`, at `pre.root`. The text is told once `post` returned; the
        warnings `post` answers are dropped, so a comment the board refused stays queued in the outbox and is not tried
        again by this call. When `post` raises `RecordsRefusedError` (the store did not queue the comment) the text
        stays untold, the read stays a refused read and the wait goes on, and the next read with that text tells it
        again, notice included; a notice alone never makes a text told. A told text that comes back after another text
        is not told again in this call. Then, when it is the `BOARD_WAIT_POLLS`-th refused read in a row with one text,
        or the `BOARD_WAIT_LIMIT`-th refused read of this call whatever the texts, the answer is `PlanRefused` of its
        text, with no pause after it; otherwise `pause(BLOCKER_POLL_SECONDS)` is awaited and the next read is made. The
        counts and the told texts belong to the call: a second call starts from zero and tells again.
```

Only the list of errors and the sentences about `watch` change; the rest is the same words, reflowed. The paragraph
before it, the paragraph after it ("Any other exception, …") and the class docstring do not change.

- [ ] **Step 6: Run the new tests to verify they pass**

Run: `timeout 600 uv run pytest -q -p no:xdist tests/modules/runs/application/services/test_replan_service.py -k "last_pick or refused_pick_reads or git_error_of_the_link or busy_store"`

Expected: 4 passed.

- [ ] **Step 7: Run the whole test file, ruff and xarch**

Run: `timeout 600 uv run pytest -q -p no:xdist tests/modules/runs/application/services/test_replan_service.py`
Expected: all passed. Every existing test must stay green, `test_an_unexpected_error_propagates` and
`test_a_refusal_the_store_could_not_take_is_told_at_the_next_read` included.

Run: `uv run ruff check unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/services/test_replan_service.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no finding. If `no-duplicates` names two of the new tests, move the shared statements into one of the helpers
above (`told`, `unregistered`, `stamped`, `a_done_card_before_b1`). Never loosen the guard.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a board, a repository or a store that refuses a replan's read is waited for"
```

(Card branches need the `Plan-Hash` trailer on hand commits; the workflow adds it when it commits. When you commit by
hand, copy the trailer from the docs commit of this plan.)

---

### Task 2: A refusal of finished work names the card

**Files:**
- Test: `tests/modules/runs/application/services/test_replan_service.py` (two tests at the end of the file)

**Interfaces:**
- Consumes from Task 1: `told(w: Wired) -> list[str]`, `a_done_card_before_b1(w: Wired) -> Wired`.
- Consumes (existing): `two_stories()`, `marked`, `moved`, `rechained`, `an_interrupted_run_that_built_a1(w)`, `run_id(w)`, `fresh(w)`, `refusal(w, pre) -> str` (the `CardShapeError: <message>` text of the resume preflight now), `replan_of`, `Pauses`, `with_a3`, `subtask_ids`, `refused_comments(w)`, `refused_body(w, pre, detail)`, `finished`, `branch(w, title)`, `REPO`.
- Produces: nothing for later tasks.

These two tests pin behaviour that `_REFUSED` already covers (`CardShapeError`), so they pass as soon as they are
written. They pin that the text names the card a person must fix. There is no RED step: Step 2 checks that they pass,
and Step 3 checks that they really look at the text.

- [ ] **Step 1: Write the tests**

Append to the end of `tests/modules/runs/application/services/test_replan_service.py`:

```python
def test_built_work_that_moved_is_refused_naming_the_card():
    w = two_stories()
    marked(w, "a1", "in_progress")
    an_interrupted_run_that_built_a1(w)
    pre = w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))

    def put_back() -> None:
        moved(w, "a1", "A")
        rechained(w, "a1")
        rechained(w, "a2", "a1")

    with w.engine().recorded(pre):
        ids = with_a3(w)
        moved(w, "a1", "B")
        rechained(w, "a1", "b1")
        rechained(w, "a2")
        text = refusal(w, pre)
        pauses = Pauses({1: put_back})
        answer = replan_of(w, pre, pause=pauses)

    assert isinstance(answer, MilestonePreflight)
    assert (text.startswith("CardShapeError: built work: "), w.ids["a1"] in text, told(w), pauses.seconds) == (
        True, True, [text], [60.0],
    )
    assert (refused_comments(w), subtask_ids(answer, w.ids["A"])) == (
        [refused_body(w, pre, text)], [w.ids["a1"], w.ids["a2"], ids["a3"]],
    )


def test_a_done_card_that_is_no_link_is_refused_naming_its_branch():
    w = two_stories()
    pre = fresh(w)

    with w.engine().recorded(pre):
        grown = a_done_card_before_b1(w)
        text = refusal(w, pre)
        pauses = Pauses({1: lambda: finished(grown, "d0")})
        answer = replan_of(w, pre, pause=pauses)

    d0 = grown.ids["d0"]
    assert isinstance(answer, MilestonePreflight)
    assert text == (
        f"CardShapeError: stack: card {d0} is done, this run did not build it, and its branch {branch(grown, 'd0')} "
        "does not exist; cancel the card to leave it out of the stack"
    )
    assert (told(w), refused_comments(w), pauses.seconds, subtask_ids(answer, w.ids["B"])) == (
        [text], [refused_body(w, pre, text)], [60.0], [d0, w.ids["b1"]],
    )
```

Notes for the engineer:
- In the first test, `with_a3(w)` must come before the move. `a1` is a card the run built, so the watch settles it and
  leaves it out of the pending work. With the move alone, the pick finds no drift, and the replan answers `pre` without
  reading the preflight. `a3` is a sound change that makes the pick find drift, and it stays in the plan after the board
  is put back.
- The expected text of the first test follows rule 3 of `built_work_problems`
  (`unlit/modules/runs/application/logic/built_work.py:36`): `card <a1>, which this run built under story <A>, is now
  under story <B>; move it back, or cancel it to leave its work out`. The test asserts the prefix and the card id only.
  If no text names `a1`, stop and report.
- The expected text of the second test is `StoryCensusService._unlinked_text`
  (`unlit/modules/runs/application/services/story_census_service.py:121-124`) after `stack: `.

- [ ] **Step 2: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest -q -p no:xdist tests/modules/runs/application/services/test_replan_service.py -k "built_work_that_moved or no_link_is_refused"`

Expected: 2 passed.

- [ ] **Step 3: Check that the tests read the text**

Change `"CardShapeError: built work: "` to `"CardShapeError: card shape: "` in the first test for a moment, and run the
same command. Expected: `test_built_work_that_moved_is_refused_naming_the_card` fails at the second `assert`. Undo the
change and run the command again. Expected: 2 passed. Do not commit the temporary change.

- [ ] **Step 4: Run the whole test file, ruff and xarch**

Run: `timeout 600 uv run pytest -q -p no:xdist tests/modules/runs/application/services/test_replan_service.py`
Expected: all passed.

Run: `uv run ruff check tests/modules/runs/application/services/test_replan_service.py`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no finding. If `no-duplicates` names the two new tests together, or one of them with a Task 1 test, move
the shared statements into a helper in the test file. Never loosen the guard.

Run: `git diff -M --numstat dev...HEAD -- unlit tests` (or against the branch's base commit)
Expected: the added and removed lines of the two files together stay under 400.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/test_replan_service.py
git commit -m "test(runs): a refusal of finished work names the card to fix"
```

---

## Self-review (done while writing this plan)

- **Spec coverage.** Three more refused errors: Task 1, Steps 4 and 6 (tests 3, 4 and 5). A refused pick makes the
  pick again and answers `pre`: test 5. A refused pick and then drift go on to the preflight: the extra relink test of
  Task 1 (Review Focus 1). Docstring: Task 1, Step 5. `_tell`'s `RecordsRefusedError` is unchanged: Task 1 does not
  touch `_tell`. Built work names the card: Task 2, test 1. A done card with no link names its branch: Task 2, test 2.
  The git error of the link check: Task 1. The store refusal: Task 1. Restore in `finally`: tests 3, 4 and 5, through
  `unregistered`. Out of scope (`BoardLockError`, card 4.7, other files): not touched.
- **Placeholders.** None. Every code step carries the code.
- **Types.** `told`, `relinked`, `unregistered`, `a_done_card_before_b1` and `stamped` are defined in Task 1 and used with
  the same signatures in Task 2. `refusal`, `refused_comments`, `refused_body`, `refusal_notices`, `replan_notices`,
  `subtask_ids`, `Pauses`, `replan_of`, `resume_of`, `fresh` and `with_a3` already exist in the test file, with the
  signatures used here.
- **Review Focus.** Each of the five lines points to a test: either a new test in Task 1 or 2, or an existing test that
  must stay green.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 05d5df05 -->
