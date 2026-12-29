# 4.6 runs: every refusal is told once and waited for alike — design spec

Card `e6a7b042`, the first part of plan card 4.6 (the telling of the reason). Card 4.6b holds the three more errors
that become refused reads and the refusals of finished work.

**Goal.** While a replan waits for a board it cannot plan, the reason it waits is in the event stream (a
`board_change_refused` notice) and on the milestone card (one comment), once for each distinct reason in one call.

## Sources and inherited constraints

The design is `docs/superpowers/specs/2026-12-28-live-board-3-design.md` and the plan is
`docs/superpowers/plans/2026-12-28-live-board-3.md`, both on the local branch `docs/live-board-3-spec`.
Where they differ from the card, the card is right.

- Design D4, lines 360-378: `BLOCKER_POLL_SECONDS` (60 s) between reads, `BOARD_WAIT_POLLS = 30` reads with one
  text, `BOARD_WAIT_LIMIT = 240` refused reads in one wait. The text of a refusal is `<error type name>: <message>`.
  This card keeps all of that unchanged.
- Design 6.2, lines 586-590 (the `replan_service.py` entry): "A refusal whose text is not yet told is told: the
  notice `board_change_refused` and the comment `compose_board_refused`, in one `waited` call. It counts as told
  when the comment was queued; a comment the store refuses to queue (`RecordsRefusedError`) leaves it untold, and
  the next read with that text tries both again (the notice may then be there twice; the comment is posted once, by
  its key). Then the limits; then `await pause(BLOCKER_POLL_SECONDS)`."
- Design section 7, line 748: `board_change_refused` is a `warning` event with `code` and `text` and no extra key;
  its comment goes on the milestone card. No new event kind (section 7, line 743).
- Plan card 4.6, lines 591-617: the signature `replan(pre, watch, stop, poster: RunCommentService, *, ...)` and the
  stop condition "the same reason is posted twice on the card" (line 617).
- Card 4.2 (already merged): `compose_board_refused` in
  `unlit/modules/runs/application/logic/replan_comments.py:7`. Its key is
  `<run_id>/<milestone_id>/board-refused:<token>:<digest of detail>`, so one lease token and one detail give one key.

## Behaviour

`ReplanService.replan` gains a third positional parameter:

```
async replan(pre, watch, stop, poster: RunCommentService, *, accepted, waited, commands, allow_no_verification)
```

`ReplanService.__init__` does not change. The poster is a call argument, never stored.

### A refused read

The refused errors and the text of a read are as today (`_REFUSED`, `f"{type(error).__name__}: {error}"`).

At every refused read, in this order:

1. **Tell, when the text is not yet told in this call.** One `waited` call runs both writes, on one worker thread:
   1. `self._records.record_notice("warning", {"code": "board_change_refused", "text": text})`; the payload has
      exactly these two keys. No story id, no card id.
   2. `poster.post(compose_board_refused(run_id=pre.run_id, token=poster.token, milestone_id=pre.milestone_card.id,
      detail=text, polls=BOARD_WAIT_POLLS, seconds=BLOCKER_POLL_SECONDS), pre.root)`. The warnings `post` answers
      are dropped (a comment the board refused stays in the outbox, and the run-end comment on the same card posts
      it).
2. **The counts and the limits**, unchanged: at the `BOARD_WAIT_POLLS`-th refused read in a row with one text, or
   the `BOARD_WAIT_LIMIT`-th refused read of the call, the answer is `PlanRefused(text)`, with no pause.
3. **The pause**, unchanged: `await self._pause(BLOCKER_POLL_SECONDS)`.

The telling comes before the limits, as design 6.2 line 589 orders it. So the read that gives up tells its text
when it is new (this only happens at `BOARD_WAIT_LIMIT` with a text never seen before, or after the store refused
every earlier try).

### When a text is told

- The text is **told** when `poster.post` returned, whatever warnings it answered. The call keeps a local set of
  told texts. The set belongs to the call: a second call starts empty (like the counts).
- A told text that comes back after another text is **not** told again in that call: no second notice, no second
  comment.
- `poster.post` raises `RecordsRefusedError` (the store refused to queue the comment, for example a busy store): the
  replan catches it, the text stays untold, and the read stays a refused read with its own text. The counts and the
  pause go on as for any refused read. The next read with that text tries the notice and the comment again.
  `record_notice` drops a store refusal without a word, so a notice alone never makes a text told; a retried tell
  can leave the notice in the store twice, while the comment is still queued once by its key.
- Any other exception of the tell propagates unchanged and ends the call: `LeaseLostError` or `ValueError` of
  `record_notice`, `LeaseLostError` of `post`, any non-board exception of the flush. `asyncio.CancelledError` is
  never caught; a cancellation during the tell waits for the `waited` call to end, then propagates.

### Comments across calls

Two calls in one hold with the same text each tell it once. Both comments have the same key (same run, milestone,
token and detail), so the outbox queues it once and the card shows it once. That is not the stop condition.

### Docstrings

- `replan`: name `poster`; replace "A refused read writes no notice" with the telling rule above (once per distinct
  text per call, notice then comment in one `waited` call, before the limits and the pause; told when `post`
  returned; `RecordsRefusedError` of `post` leaves it untold and the wait goes on; the warnings of `post` are
  dropped). Add the tell's exceptions to the paragraph of exceptions that propagate.
- The class docstring: its writes are now the `board_replan` notice of a replan that plans again, and the
  `board_change_refused` notice and the milestone card's comment of each told refusal, both through `waited`;
  nothing else is written to the board (the comment is posted through the poster's outbox) or to git.
- Contract only: no history, no milestone, no implementation.

## Tests

All tests are in `tests/modules/runs/application/services/test_replan_service.py`, the services tier: the real
program as `wired` builds it (real board, real run store, real `git` in the sandbox), only the edges faked. That
tier is where `ReplanService` already lives and is tested, and the behaviour needs the real outbox and the real
store's refusal.

### Harness change (no assertion changes)

- `replan_of` gains `poster: RunCommentService | None = None` and passes it as the fourth positional argument. When
  none is given it builds one as `bootstrap/` builds the engine's poster:
  `RunCommentService(CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, pre.run_id,
  TOKEN)`, `ports = w.app.ports.runs`, `TOKEN` a module constant string. The token only enters the comment key; the
  store fences the queueing by the hold the test opened, not by this token. `Wired._comments()` is private and
  `wired.py` is not in this card, so the test file builds it itself.
- `test_a_replan_makes_the_preflight_off_the_loop` calls `service.replan` directly: it passes the same poster (a
  call-site change only).

### Edited assertion (the only one)

- `test_a_wait_the_test_did_not_script_fails_it`: the `match` becomes
  `"the last board_change_refused notice says 'CardShapeError: "` (a regex: no character there needs escaping, but
  the planner may wrap the text in `re.escape`). It still proves an unscripted wait fails and names the reason.

### New tests

1. `test_the_reason_is_recorded_and_commented_once_per_distinct_refusal`, services tier (real board refusal, real
   outbox, real store notices).
   - `two_stories()`, `pre = fresh(w)`, inside `w.engine().recorded(pre)`: `with_unchained_a3(w)`; `first =
     refusal(w, pre)`.
   - `Pauses` steps: at pause 3, `added(w, [CardSeed("a4", parent="A")])` (keep its ids), so reads 4 onward give
     `second` (a different `CardShapeError` text, as `test_a_refusal_that_changed_is_counted_from_one_again` shows);
     at pause 4 the test reads `refusal(w, pre)` as `second`, then deletes `a4` (`deleted` on a `Wired` whose ids
     hold `a4`), so the reads 5 onward give `first` again (the test asserts that `refusal(w, pre) == first` inside
     that step); at pause 6, `rechained` `a3` after `a2`, so read 7 plans.
   - Asserts: the answer is a `MilestonePreflight`; the `board_change_refused` notices of the store, oldest first,
     have the texts `[first, second]` and each payload has exactly `code` and `text`; the comments of `M` that
     contain `unlit · board refused` are exactly `[compose_board_refused(..., detail=first).body,
     compose_board_refused(..., detail=second).body]` built with the run id, `TOKEN`, `M`'s id, `BOARD_WAIT_POLLS`
     and `BLOCKER_POLL_SECONDS`; six pauses of 60 s.
   - This test also covers "a reason that was told and comes back after another one is not told again" and the
     stop condition (no reason twice on the card).
   - If deleting `a4` does not give back exactly `first`, the planner uses another real board change that does and
     asserts the equality the same way; the deletion is preferred.
2. `test_a_refusal_the_store_could_not_take_is_told_at_the_next_read`, services tier (a real write lock on the real
   SQLite store).
   - `two_stories()`, `pre = fresh(w)`, inside `w.engine().recorded(pre)`: `with_unchained_a3(w)`; `text =
     refusal(w, pre)`.
   - Before the replan, a connection of the test's own: `sqlite3.connect(w.app.settings.data_dir / "runs.db",
     isolation_level=None)`, then `BEGIN IMMEDIATE` (as `tests/acceptance/test_composition.py:230-231`). Not
     `w.app.run_store.connect()`: it hands the same connection per thread. Every write is refused, every read goes
     through (WAL).
   - `Pauses` steps: at pause 1, take a snapshot (the `board_change_refused` notices, the board-refused comments of
     `M`, `outbox.pending_comments(None, None)`), then `ROLLBACK` and close the lock connection; at pause 2,
     `rechained` `a3` after `a2`, so read 3 plans.
   - Asserts: the snapshot is three empty lists (no notice, no comment, nothing queued); at the end exactly one
     `board_change_refused` notice with `text` and exactly one board-refused comment on `M`, its detail `text`; the
     answer is a `MilestonePreflight`; two pauses of 60 s.
   - The lock is released in a `try`/`finally` too, so a failure never leaves the store locked. A refused write
     takes the store's busy retry (about 5 tries of 0.25 s each); the test neither sleeps nor asserts on time.

## Review Focus

1. A `RecordsRefusedError` of `post` must not end the wait or change the count: the read is a refused read with its
   own text (test 2 pins it).
2. A told text that returns after another is not told again (test 1 pins it).
3. A board that refuses the post (a `BoardError` in the flush) still makes the text told: `post` answers a warning,
   the comment stays queued, nothing is retried at the next read. A test is optional; the docstring states it.
4. `LeaseLostError` of the tell propagates and ends the call; it must not be caught with `RecordsRefusedError`
   (catch `RecordsRefusedError` only).
5. The heartbeat of the hold also writes while test 2 holds the lock; the lock is held for one read only, well inside
   the lease's stale window, so the hold must stay. If the hold is lost, stop and report rather than lengthen any
   timeout.

## Out of scope

- `BoardError`, `WorkflowStepError` and `RecordsRefusedError` raised by a read (pick or preflight): they still
  propagate; card 4.6b makes them refused reads.
- The tests of built work that moved and of a finished card that is no link (card 4.6b).
- The text of a held card without the holder's pid, host and heartbeat age (card 4.7).
- The engine calling `replan` (no production caller exists yet), `reclaim` and `prepare` (later cards).
- No change to `wired.py`, `tests/fakes/`, stored shapes, event kinds, commands or options.

## Size and stop conditions

- Files: `unlit/modules/runs/application/services/replan_service.py` and
  `tests/modules/runs/application/services/test_replan_service.py`. About 230 changed lines. Stop and say where it
  would split above 400.
- Stop, and say so, if the same reason is posted twice on the milestone card within one call, or if any existing
  test other than `test_a_wait_the_test_did_not_script_fails_it` needs an assertion edit.
- In a step run only `uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`, `uv run
  ruff check` and `uv run xarch check --strict`; the verify step runs the full gate.

---

# 4.6 runs: every refusal is told once — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** While `ReplanService.replan` waits for a board it cannot plan, each distinct refusal text of one call is told once: a `board_change_refused` notice in the store and one comment on the milestone card, in one `waited` call.

**Architecture:** `replan` gains a positional `poster: RunCommentService`. At every refused read, before the counts and the pause, a text not yet in the call's local `told` set is told by one `waited` call that runs `record_notice` and then `poster.post(compose_board_refused(...), pre.root)`. The text joins `told` when `post` returned; a `RecordsRefusedError` of `post` leaves it untold (Task 2).

**Tech Stack:** Python 3.12+, asyncio, pytest (services tier: the real program as `wired` builds it, real board, real SQLite run store, real `git` in the sandbox), `uv`.

**Spec:** `docs/superpowers/specs/4-6-runs-every-refusal-e6a7b042.md` (prepended above).

## Global Constraints

- Only two files change: `unlit/modules/runs/application/services/replan_service.py` and `tests/modules/runs/application/services/test_replan_service.py`. No change to `wired.py`, `tests/fakes/`, stored shapes, event kinds, commands or options.
- About 230 changed lines; stop and say where it would split above 400.
- `BLOCKER_POLL_SECONDS` (60 s), `BOARD_WAIT_POLLS = 30`, `BOARD_WAIT_LIMIT = 240` and the refusal text `<error type name>: <message>` stay unchanged.
- The notice payload is exactly `{"code": "board_change_refused", "text": text}`; no story id, no card id.
- Catch `RecordsRefusedError` only (it is a `RuntimeError` subclass; never catch `RuntimeError`, `Exception` or `BaseException`). `asyncio.CancelledError` is never caught.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- Never loosen a guard, a gate or an existing test. The only existing assertion that changes is the `match` of `test_a_wait_the_test_did_not_script_fails_it`. Stop and say so if any other existing assertion needs an edit, or if the same reason is posted twice on the milestone card within one call.
- Tests write temp files only through `tempfile`/`tmp_path`; never sleep, never assert on time.
- In a step run only `uv run pytest -q tests/modules/runs/application/services/test_replan_service.py` (or one test of it), `uv run ruff check` and `uv run xarch check --strict`. Never run the whole suite.
- If the hold of the run is lost in Task 2's lock test, stop and report; never lengthen any timeout.

## Review Focus

1. A `RecordsRefusedError` of `post` (busy store) must not end the wait nor reset the counts: the read stays a refused read with its own text, and the next read tells again — pinned by `test_a_refusal_the_store_could_not_take_is_told_at_the_next_read` (Task 2).
2. A told text that returns after another text is not told again in that call (no second notice, no second comment) — pinned by `test_the_reason_is_recorded_and_commented_once_per_distinct_refusal` (Task 1).
3. Another exception of `post` (a `RuntimeError` that is not `RecordsRefusedError`, standing in for any non-board error of the flush) propagates and ends the call with no pause; a too-wide `except` would swallow it — pinned by `test_an_error_of_the_comment_other_than_a_store_refusal_ends_the_wait` (Task 2).
4. A board that refuses the post (`BoardError` in the flush) still makes the text told: `post` answers a warning, the comment stays queued, nothing is retried at the next read. Not tested (the spec makes it optional); the `replan` docstring states it.
5. `LeaseLostError` (a `BaseException`) of either write propagates unchanged; `except RecordsRefusedError` cannot catch it. Stated in the docstring's exceptions paragraph; no separate test.

---

### Task 1: A refused read tells its new text once: notice, then comment

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py` (imports at lines 1-26; class docstring lines 49-55; `replan` lines 71-141; add `_tell` after `_reread`)
- Test: `tests/modules/runs/application/services/test_replan_service.py` (imports lines 1-53; `replan_of` lines 97-111; direct `service.replan` calls at lines 330, 437, 519; `test_a_wait_the_test_did_not_script_fails_it` lines 616-623; new helpers and new test at the end)

**Interfaces:**
- Consumes: `compose_board_refused(*, run_id, token, milestone_id, detail, polls, seconds) -> Comment` from `unlit/modules/runs/application/logic/replan_comments.py`; `RunCommentService(outbox: CommentOutboxService, clock, run_id: str, token: str)` with `.token: str` and `.post(comment: Comment, repo_dir: Path) -> list[str]`; `CommentOutboxService(records, board, clock)`.
- Produces: `ReplanService.replan(pre, watch, stop, poster: RunCommentService, *, accepted, waited, commands, allow_no_verification) -> MilestonePreflight | PlanRefused | None`; private `ReplanService._tell(pre, poster, text, waited) -> None` (Task 2 changes its return to `bool`). Test helpers `TOKEN: str`, `poster_of(w, pre) -> RunCommentService`, `refusal_notices(w) -> list[dict[str, Any]]`, `refused_comments(w) -> list[str]`, `refused_body(w, pre, detail) -> str`, and `replan_of(..., poster: RunCommentService | None = None)`, all used by Task 2.

- [ ] **Step 1: Add the test imports**

In `tests/modules/runs/application/services/test_replan_service.py`, the import block becomes (changes: `import re`, `deleted` from `wired`, `compose_board_refused`, `BLOCKER_POLL_SECONDS`, `CommentOutboxService`, `RunCommentService`, `BOARD_WAIT_POLLS`):

```python
import asyncio
import re
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import NOW, REPO
from tests.modules.runs.application.services.milestone_program import (
    HANG_GUARD,
    PREFIX,
    Held,
    a_board,
    a_story,
    branch,
    finished,
    run_id,
    two_stories,
    written,
)
from tests.modules.runs.application.wired import (
    CardSeed,
    Wired,
    added,
    deleted,
    events,
    marked,
    moved,
    rechained,
    to_completion,
    unscripted,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.built_tree import missed_marks
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.replan_comments import compose_board_refused
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_milestone_service import BLOCKER_POLL_SECONDS, Pause
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import BOARD_WAIT_POLLS, ReplanService, WatchFactory
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    NotResumableError,
    StoryBlockedError,
)
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight, PlanRefused
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW
```

- [ ] **Step 2: Add `TOKEN` and `poster_of`, and pass the poster in `replan_of`**

Right after `Change = ...` and its docstring (line 57), add:

```python
TOKEN = "the-replan-lease-token"
"""The lease token of the poster `poster_of` builds; it only enters the comment key."""
```

Right before `def replan_of` (line 97), add:

```python
def poster_of(w: Wired, pre: MilestonePreflight) -> RunCommentService:
    """A poster of the run of `pre` under `TOKEN`, over the program's outbox, board and clock, as `bootstrap/` builds
    the engine's poster."""
    ports = w.app.ports.runs
    return RunCommentService(
        CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, pre.run_id, TOKEN,
    )
```

Replace `replan_of` (lines 97-111) with:

```python
def replan_of(
    w: Wired, pre: MilestonePreflight, watch: PlanWatchService | None = None, *, accepted: CardNode | None = None,
    pause: Pause | None = None, stop: StopSignal | None = None, service: ReplanService | None = None,
    poster: RunCommentService | None = None,
) -> MilestonePreflight | PlanRefused | None:
    """What one replan of the run of `pre` answers by `service` (`w.replans(pause)` when none is given) over `watch`
    (the service's `watch(pre)` when none is given), with the suite `true`, `stop` (a fresh `StopSignal` when none
    is given) and `poster` (`poster_of(w, pre)` when none is given)."""
    replans = w.replans(pause) if service is None else service
    watched = replans.watch(pre) if watch is None else watch
    return asyncio.run(
        replans.replan(
            pre, watched, StopSignal() if stop is None else stop, poster_of(w, pre) if poster is None else poster,
            accepted=accepted, waited=to_completion, commands=["true"], allow_no_verification=False,
        ),
    )
```

- [ ] **Step 3: Pass the poster at the three direct `service.replan` calls**

In `test_a_replan_reads_the_board_off_the_loop`, `test_a_replan_makes_the_preflight_off_the_loop` and `test_a_cancellation_during_the_notice_is_held_until_the_notice_is_written`, each call

```python
            service.replan(
                pre, watch, StopSignal(), accepted=None, waited=to_completion, commands=["true"],
                allow_no_verification=False,
            ),
```

becomes

```python
            service.replan(
                pre, watch, StopSignal(), poster_of(w, pre), accepted=None, waited=to_completion, commands=["true"],
                allow_no_verification=False,
            ),
```

No assertion of these tests changes.

- [ ] **Step 4: Edit the one assertion the spec names**

In `test_a_wait_the_test_did_not_script_fails_it`, replace

```python
        with pytest.raises(AssertionError, match="there is no board_change_refused notice yet"):
```

with (the `match` is a regex; `re.escape` keeps it literal):

```python
        expected = re.escape("the last board_change_refused notice says 'CardShapeError: ")
        with pytest.raises(AssertionError, match=expected):
```

- [ ] **Step 5: Add the read helpers and the new test at the end of the file**

```python
def refusal_notices(w: Wired) -> list[dict[str, Any]]:
    """The payload of each `board_change_refused` warning the store holds, of every run, oldest first."""
    return [payload for payload in written(w, "warning") if payload.get("code") == "board_change_refused"]


def refused_comments(w: Wired) -> list[str]:
    """The body of each comment on `M` that holds `unlit · board refused`, oldest first."""
    return [body for body in w.posts()["M"] if "unlit · board refused" in body]


def refused_body(w: Wired, pre: MilestonePreflight, detail: str) -> str:
    """The body of the milestone card's comment of the refusal `detail` in the run of `pre` under `TOKEN`."""
    return compose_board_refused(
        run_id=pre.run_id, token=TOKEN, milestone_id=w.ids["M"], detail=detail, polls=BOARD_WAIT_POLLS,
        seconds=BLOCKER_POLL_SECONDS,
    ).body


def test_the_reason_is_recorded_and_commented_once_per_distinct_refusal():
    w = two_stories()
    pre = fresh(w)
    seen: dict[str, str] = {}

    with w.engine().recorded(pre):
        ids = dict(with_unchained_a3(w))
        first = refusal(w, pre)

        def grown() -> Wired:
            return replace(w, ids={**w.ids, **ids})

        def add_a4() -> None:
            ids.update(added(grown(), [CardSeed("a4", parent="A")]))

        def delete_a4() -> None:
            seen["second"] = refusal(w, pre)
            deleted(grown(), "a4")
            assert refusal(w, pre) == first

        pauses = Pauses({3: add_a4, 4: delete_a4, 6: lambda: rechained(grown(), "a3", "a2")})
        answer = replan_of(w, pre, pause=pauses)

    second = seen["second"]
    notices = refusal_notices(w)
    assert isinstance(answer, MilestonePreflight)
    assert (first != second, [notice["text"] for notice in notices], [sorted(notice) for notice in notices]) == (
        True, [first, second], [["code", "text"], ["code", "text"]],
    )
    assert refused_comments(w) == [refused_body(w, pre, first), refused_body(w, pre, second)]
    assert pauses.seconds == [60.0] * 6
```

Reads in this test: 1-3 give `first` (told at 1), pause 3 adds `a4`, read 4 gives `second` (told), pause 4 deletes `a4`, reads 5-6 give `first` again (not told again), pause 6 chains `a3` after `a2`, read 7 plans. If the `assert refusal(w, pre) == first` inside `delete_a4` fails (deleting `a4` does not give back exactly `first`), stop and report: the spec prefers the deletion and asks for another real board change that does give `first` only then.

- [ ] **Step 6: Run the file to verify it fails**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: FAIL — nearly every test with `TypeError: ReplanService.replan() takes 4 positional arguments but 5 were given`.

- [ ] **Step 7: Implement the tell in `replan_service.py`**

Add these imports (keep the import block sorted as `ruff` wants):

```python
from unlit.modules.runs.application.logic.replan_comments import compose_board_refused
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
```

Replace the class docstring with:

```python
    """Answers, for a milestone run that is being driven, whether its plan still stands or what the new plan is.

    Holds no state of any run: every call takes all it needs from its arguments, so calls for different runs, on one
    event loop or on several threads, never see each other. Construction reads and writes nothing. Its only writes are
    the one `board_replan` notice of each replan that plans again, and the `board_change_refused` notice and the
    milestone card's comment of each told refusal, all made by the `waited` given, the notices through `records` and
    the comment through the poster's outbox; nothing else is written to the board, and nothing to git.
    """
```

Replace the whole `replan` method (signature, docstring and body) with:

```python
    async def replan(
        self,
        pre: MilestonePreflight,
        watch: PlanWatchService,
        stop: StopSignal,
        poster: RunCommentService,
        *,
        accepted: CardNode | None,
        waited: Waited,
        commands: Sequence[str],
        allow_no_verification: bool,
    ) -> MilestonePreflight | PlanRefused | None:
        """The preflight in force for the held run of `pre` once the board is read again, `watch` being that run's
        watch; `PlanRefused` when the board stays misshapen; `None` when a stop was requested on `stop`. `poster` posts
        the run's comments.

        Before every read, the first included, `stop.stop_requested()` is asked; when it answers true the answer is
        `None` and nothing more is read, written or paused.

        One read: when `watch.asked` is false, `watch.pick(None)` is made on a worker thread; when it answers `True`
        the answer is `pre` itself, nothing is recorded and `waited` is not called. Otherwise, with no pick when
        `watch.asked` is true, the resume preflight of the run `pre.run_id` at `pre.root` is made on a worker thread
        with `accepted`, `commands` and `allow_no_verification`, as `unlit resume` makes it. Then exactly one notice is
        recorded through `waited`, by `record_notice("warning", payload)` with no story id and no card id, in the run
        the calling context holds: the payload is exactly `code` `board_replan`, `text` (one plain sentence naming how
        many cards joined and how many left), and `added` and `removed`, the two sorted lists of `plan_changes(pre.plan,
        new plan, watch.taken)`. No comment is written. Only after the notice is `watch.replanned` given the new
        milestone node, the subtask ids of its `missed_marks` and the id of every remaining subtask of the new plan, in
        census order; and the answer is `pre` with `milestone_card`, `plan`, `levels`, `tips`, `keys` and `warnings` of
        the new preflight, every other field `pre`'s.

        A read is refused when its pick or its preflight raises `CensusOrderError`, `DependencyCycleError`,
        `CardShapeError`, `StoryBlockedError`, `ClaimedError` or `NotResumableError`; its text is `<error type name>:
        <message>`. A refused read leaves `watch` asked. A refused read whose text is not yet told in this call tells
        it first, in one `waited` call: `record_notice("warning", payload)` with no story id and no card id, the
        payload exactly `code` `board_change_refused` and `text`, then `poster.post` of `compose_board_refused` for
        `pre.run_id`, `poster.token`, the id of `pre.milestone_card`, the text, `BOARD_WAIT_POLLS` and
        `BLOCKER_POLL_SECONDS`, at `pre.root`. The text is told once `post` returned; the warnings `post` answers are
        dropped, so a comment the board refused stays queued in the outbox and is not tried again by this call. A told
        text that comes back after another text is not told again in this call. Then, when it is the
        `BOARD_WAIT_POLLS`-th refused read in a row with one text, or the `BOARD_WAIT_LIMIT`-th refused read of this
        call whatever the texts, the answer is `PlanRefused` of its text, with no pause after it; otherwise
        `pause(BLOCKER_POLL_SECONDS)` is awaited and the next read is made. The counts and the told texts belong to the
        call: a second call starts from zero and tells again.

        Any other exception, of the pick, the preflight, `record_notice` (`LeaseLostError`, `ValueError`), `post`
        (`LeaseLostError`, any error of the flush that is not a board refusal), `watch.replanned` or the pause,
        propagates unchanged and ends the call, with no notice written and `watch.replanned` not called when it came
        before them; a store refusal `record_notice` swallows lets the replan go on. `asyncio.CancelledError` is never
        caught. When the awaiting task is cancelled while a notice or a comment is written, the `waited` call ends
        first, then the cancellation propagates and `watch.replanned` is not called. The event loop stays free during
        both reads and the writes.
        """
        refused, in_a_row, last = 0, 0, ""
        told: set[str] = set()
        while not stop.stop_requested():
            try:
                new = await self._reread(
                    pre, watch, accepted=accepted, commands=commands, allow_no_verification=allow_no_verification,
                )
            except _REFUSED as error:
                text = f"{type(error).__name__}: {error}"
            else:
                return pre if new is None else await self._adopt(pre, watch, new, waited)
            if text not in told:
                await self._tell(pre, poster, text, waited)
                told.add(text)
            refused += 1
            in_a_row = in_a_row + 1 if text == last else 1
            last = text
            if in_a_row >= BOARD_WAIT_POLLS or refused >= BOARD_WAIT_LIMIT:
                return PlanRefused(text)
            await self._pause(BLOCKER_POLL_SECONDS)
        return None
```

Add this method right after `_reread`:

```python
    async def _tell(self, pre: MilestonePreflight, poster: RunCommentService, text: str, waited: Waited) -> None:
        comment = compose_board_refused(
            run_id=pre.run_id,
            token=poster.token,
            milestone_id=pre.milestone_card.id,
            detail=text,
            polls=BOARD_WAIT_POLLS,
            seconds=BLOCKER_POLL_SECONDS,
        )

        def both() -> None:
            self._records.record_notice("warning", {"code": "board_change_refused", "text": text})
            poster.post(comment, pre.root)

        await waited(both)
```

- [ ] **Step 8: Run the file to verify it passes**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: PASS, every test. If any existing test other than `test_a_wait_the_test_did_not_script_fails_it` fails on an assertion, stop and report (spec stop condition); do not edit its assertion.

- [ ] **Step 9: Lint and architecture**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean. Fix line lengths or import order if `ruff` reports them; no `# noqa` added.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a replan tells each new refusal once, as a notice and a milestone comment"
```

---

### Task 2: A store that refuses the comment leaves the text untold; other errors end the wait

**Files:**
- Modify: `unlit/modules/runs/application/services/replan_service.py` (the `RecordsRefusedError` import in the `domain.errors` import block; the `told` check in `replan`; `_tell`; one sentence of the `replan` docstring)
- Test: `tests/modules/runs/application/services/test_replan_service.py` (`import sqlite3`; two new tests at the end)

**Interfaces:**
- Consumes: from Task 1, `poster_of(w, pre)`, `refusal_notices(w)`, `refused_comments(w)`, `refused_body(w, pre, detail)`, `replan_of(..., pause=..., poster=...)`, `Pauses`, `refusal`, `with_unchained_a3`, `fresh`; `RecordsRefusedError` from `unlit/modules/runs/domain/errors.py` (raised by `RunstoreOutboxRecords.enqueue_comment` when the store refuses the write, e.g. `StoreBusyError`).
- Produces: `ReplanService._tell(pre, poster, text, waited) -> bool` (true when `post` returned).

- [ ] **Step 1: Add `import sqlite3` to the test imports**

The first lines become:

```python
import asyncio
import re
import sqlite3
from collections.abc import Callable, Collection, Mapping, Sequence
```

- [ ] **Step 2: Write the two failing tests at the end of the test file**

```python
def test_a_refusal_the_store_could_not_take_is_told_at_the_next_read():
    w = two_stories()
    pre = fresh(w)
    outbox = w.app.ports.runs.outbox
    snapshots: list[tuple[object, ...]] = []

    with w.engine().recorded(pre):
        ids = with_unchained_a3(w)
        text = refusal(w, pre)
        lock = sqlite3.connect(w.app.settings.data_dir / "runs.db", isolation_level=None)
        lock.execute("BEGIN IMMEDIATE")

        def released() -> None:
            snapshots.append((refusal_notices(w), refused_comments(w), outbox.pending_comments(None, None)))
            lock.execute("ROLLBACK")
            lock.close()

        pauses = Pauses({1: released, 2: lambda: rechained(replace(w, ids={**w.ids, **ids}), "a3", "a2")})
        try:
            answer = replan_of(w, pre, pause=pauses)
        finally:
            lock.close()

    [notice] = refusal_notices(w)
    assert snapshots == [([], [], [])]
    assert (notice, refused_comments(w), isinstance(answer, MilestonePreflight), pauses.seconds) == (
        {"code": "board_change_refused", "text": text}, [refused_body(w, pre, text)], True, [60.0, 60.0],
    )


def test_an_error_of_the_comment_other_than_a_store_refusal_ends_the_wait(monkeypatch: pytest.MonkeyPatch):
    w = two_stories()
    pre = fresh(w)
    poster = poster_of(w, pre)
    pauses = Pauses()

    def broken(*_: object) -> list[str]:
        raise RuntimeError("boom")

    monkeypatch.setattr(poster, "post", broken)

    with w.engine().recorded(pre):
        with_unchained_a3(w)
        text = refusal(w, pre)
        with pytest.raises(RuntimeError, match="boom"):
            replan_of(w, pre, pause=pauses, poster=poster)

    assert ([notice["text"] for notice in refusal_notices(w)], pauses.seconds) == ([text], [])
```

How the first test works: the test's own connection holds `BEGIN IMMEDIATE` on the real `runs.db`, so every write of the store is refused after its busy retry while reads still go through (WAL). Read 1 is refused; its tell's `record_notice` is dropped by the store and its `post` raises `RecordsRefusedError` from `enqueue_comment`. At pause 1 the test snapshots (no notice, no comment, nothing queued) and releases the lock; read 2, with the same text, tells it; pause 2 chains `a3` after `a2`, so read 3 plans. `lock.close()` in `finally` is safe when already closed, and closing a connection with an open transaction rolls it back, so a failure never leaves the store locked. Do not use `w.app.run_store.connect()` for the lock: it hands the same connection per thread. If the run's hold is lost while the lock is held, stop and report; do not lengthen any timeout.

The second test pins that only `RecordsRefusedError` is caught: `RecordsRefusedError` subclasses `RuntimeError`, so a plain `RuntimeError` must still end the call, after the notice and with no pause.

- [ ] **Step 3: Run the two tests to verify the first fails**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py -k "store_could_not_take or other_than_a_store_refusal"`
Expected: `test_a_refusal_the_store_could_not_take_is_told_at_the_next_read` FAILS with `RecordsRefusedError: StoreBusyError: ...` propagating out of `replan_of`; `test_an_error_of_the_comment_other_than_a_store_refusal_ends_the_wait` passes already (it guards the fix of Step 4 from catching too much).

- [ ] **Step 4: Catch the store's refusal of the comment**

In `replan_service.py`, add `RecordsRefusedError` to the `unlit.modules.runs.domain.errors` import:

```python
from unlit.modules.runs.domain.errors import (
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    NotResumableError,
    RecordsRefusedError,
    StoryBlockedError,
)
```

In `replan`, replace

```python
            if text not in told:
                await self._tell(pre, poster, text, waited)
                told.add(text)
```

with

```python
            if text not in told and await self._tell(pre, poster, text, waited):
                told.add(text)
```

Replace `_tell` with:

```python
    async def _tell(self, pre: MilestonePreflight, poster: RunCommentService, text: str, waited: Waited) -> bool:
        comment = compose_board_refused(
            run_id=pre.run_id,
            token=poster.token,
            milestone_id=pre.milestone_card.id,
            detail=text,
            polls=BOARD_WAIT_POLLS,
            seconds=BLOCKER_POLL_SECONDS,
        )

        def both() -> bool:
            self._records.record_notice("warning", {"code": "board_change_refused", "text": text})
            try:
                poster.post(comment, pre.root)
            except RecordsRefusedError:
                return False
            return True

        return await waited(both)
```

In the `replan` docstring, replace the sentence

```
        dropped, so a comment the board refused stays queued in the outbox and is not tried again by this call. A told
        text that comes back after another text is not told again in this call. Then, when it is the
```

with

```
        dropped, so a comment the board refused stays queued in the outbox and is not tried again by this call. When
        `post` raises `RecordsRefusedError` (the store did not queue the comment) the text stays untold, the read stays
        a refused read and the wait goes on, and the next read with that text tells it again, notice included; a
        notice alone never makes a text told. A told text that comes back after another text is not told again in this
        call. Then, when it is the
```

and keep the rest of the paragraph as Task 1 wrote it (re-wrap lines to the file's 140-character line length if needed).

- [ ] **Step 5: Run the test file to verify it passes**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_replan_service.py`
Expected: PASS, every test.

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/replan_service.py tests/modules/runs/application/services/test_replan_service.py
git commit -m "feat(runs): a refusal the store could not queue is told again at the next read"
```

---

## Self-review against the spec

- Signature `replan(pre, watch, stop, poster, *, ...)`, `__init__` unchanged, poster never stored — Task 1 Step 7.
- Tell before limits, before pause; one `waited` call; notice then comment; payload exactly `code`/`text` — Task 1 Step 7, pinned by `test_the_reason_is_recorded_and_commented_once_per_distinct_refusal` (`sorted(notice) == ["code", "text"]`).
- Told when `post` returned; warnings dropped — Task 1 Step 7 (return value ignored).
- `RecordsRefusedError` of `post` leaves untold, wait goes on, retried next read — Task 2 Step 4, pinned by the lock test.
- Other exceptions propagate; `CancelledError` never caught — no catch beyond `RecordsRefusedError`; pinned by `test_an_error_of_the_comment_other_than_a_store_refusal_ends_the_wait`; the existing `test_a_cancellation_during_the_pause_propagates` still passes with a tell before the pause.
- Told set belongs to the call — local `told` in `replan`.
- Docstrings: `replan` and class — Task 1 Step 7, Task 2 Step 4.
- Harness change: `replan_of(poster=None)` builds the poster as `bootstrap/` does; direct calls pass `poster_of(w, pre)` (three call sites, not one: `test_a_replan_reads_the_board_off_the_loop` and `test_a_cancellation_during_the_notice_is_held_until_the_notice_is_written` also call `service.replan` directly — call-site changes only, no assertion edits).
- Edited assertion: only `test_a_wait_the_test_did_not_script_fails_it` — Task 1 Step 4. `test_a_refused_replan_writes_no_notice` keeps passing unchanged: it reads only `board_replan` notices.
- New tests 1 and 2 as specified — Task 1 Step 5, Task 2 Step 2.
- Out of scope respected: no change to reads' error handling, `wired.py`, fakes, event kinds.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text b642ff30 -->
