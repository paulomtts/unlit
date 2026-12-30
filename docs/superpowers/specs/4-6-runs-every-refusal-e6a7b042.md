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
