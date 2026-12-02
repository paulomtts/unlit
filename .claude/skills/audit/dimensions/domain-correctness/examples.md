# domain-correctness — examples

Each example says what went wrong, where, the fix, and the test that now proves it. An example of behaviour that was
already right is marked "positive" and says what to copy. A sketch is not a recorded finding: it shows the shape with
this repository's names.

## DC1 unguarded-transition

None recorded.

Sketch, not a recorded finding. Bad: a story is marked done with no read of its current status, so a `canceled` story
comes back to life.

```python
def finish_story(store: DbRunStore, story: StoryRun) -> None:
    store.record_story(story.model_copy(update={"status": "done"}))
```

Good: the transition is refused from any state but `started`.

```python
def finish_story(store: DbRunStore, story: StoryRun) -> None:
    if story.status != "started":
        raise ValueError(f"story {story.card_id} cannot go from {story.status} to done")
    store.record_story(story.model_copy(update={"status": "done"}))
```

## DC2 mutation-no-save

None recorded.

Sketch, not a recorded finding. Bad: the checkpoint the next resume needs is never saved; only the in-memory value
changes.

```python
def park(store: DbRunStore, card_id: str) -> Checkpoint | None:
    latest = store.latest_checkpoint(card_id)
    if latest is None:
        return None
    return dataclasses.replace(latest, reason="parked")
```

Good: the change is written, and what is returned is what was written.

```python
def park(store: DbRunStore, card_id: str, *, now: datetime) -> Checkpoint | None:
    latest = store.latest_checkpoint(card_id)
    if latest is None:
        return None
    return store.save_checkpoint(
        card_id, workflow=latest.workflow, digest=latest.digest, reason="parked", agent=latest.agent, saved_at=now
    )
```

## DC3 duplicate-side-effect

Positive: a busy re-run writes one event. Each `record_*` and `take_lease` of `DbRunStore`
(`unlit/modules/runstore/adapters/db_run_store.py`) is one transaction that `BusyRetry` re-runs whole, so a busy retry
leaves only the committed attempt's event and row. Copy this: put every write a retry may repeat inside the one
transaction it re-runs. Proved by `test_a_busy_re_run_of_a_record_writes_one_event_and_one_row` and
`test_a_busy_re_run_of_take_lease_commits_one_event_and_every_claim` (`tests/modules/runstore/adapters/test_db_run_store.py`).

Positive: a board comment is queued once per key. `DbOutbox.enqueue_comment`
(`unlit/modules/runstore/adapters/db_outbox.py`) inserts by `(project_id, key)`; a key already queued is not queued
again, and a posted key stays posted. Copy this: mint the key once, before the effect, from what identifies the effect.
Proved by `test_enqueue_comment_queues_a_key_once_without_committing` and
`test_enqueuing_a_posted_key_again_leaves_it_posted` (`tests/modules/runstore/adapters/test_db_outbox.py`).

To come: lease adoption and the checkpoint mismatch on resume. `am`'s detached child adopts the lease
(`docs/project/engine-test-map/test_cli.md:661`) and a resume refuses a changed workflow as a checkpoint mismatch
(`docs/project/engine-test-map/test_cli.md:480`); both are left for milestone 5. The store half exists:
`test_an_adopting_lease_refuses_a_token_that_no_longer_holds_the_run`
(`tests/modules/runstore/adapters/test_live_control.py`). When milestone 5 lands, check that adoption happens once and
that a resume never runs a card twice.

## DC4 stop-not-honoured

`test_control.md` Finding 12. In `am`, `apply_pending` and the close of the window ran synchronously on the event loop,
so a busy database stalled the run's own tasks. In `unlit/modules/runstore/adapters/live_control.py`, `LiveControl.watch`
and `LiveControl.controlled` now run every database call in a worker thread (`apply_pending_off_loop`,
`asyncio.to_thread`) and keep the order: request then mark each row, watcher stopped, window closed, one final sweep.
Proved by `test_controls_touch_the_database_off_the_event_loop_thread`
(`tests/modules/runstore/adapters/test_live_control.py`).

`test_contention.md` Finding 3. A contended `BEGIN IMMEDIATE` waited about 30 s inside SQLite, which blocked the single
writer thread, so a queued heartbeat landed late against `LEASE_STALE_SECONDS = 30.0`. The write connection's busy
timeout is now `WRITER_BUSY_TIMEOUT_SECONDS = 0.25` (`unlit/modules/runstore/adapters/db_run_store.py`) and the retries
do the waiting (commit `78fa7bf`; deviation "The writer's busy timeout is 250 ms" in
`docs/project/engine-deviations.md`). Proved by `test_a_foreign_hold_ends_in_exactly_one_write[won-by-a-retry]` and
`test_a_foreign_hold_ends_in_exactly_one_write[past-the-budget]` (`tests/soak/runstore/test_contention.py`, run with
`uv run pytest tests/soak/runstore/test_contention.py`, outside `uv run pytest -q`) and by
`test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting`
(`tests/modules/runstore/adapters/test_db_run_store.py`).

## DC5 half-state-on-interrupt

`test_writer.md` Finding 6. A `COMMIT` that failed left the transaction open, because `immediate`
(`unlit/infra/sql/transactions.py`) committed outside its `try`. It now commits inside the `try` and rolls back on
failure, so the next job starts clean. Proved by `test_immediate_rolls_back_when_the_commit_itself_fails`
(`tests/modules/runstore/adapters/test_runs_database.py`) and
`test_a_failure_outside_every_savepoint_fails_the_whole_batch` (`tests/modules/runstore/adapters/test_db_run_store.py`).

`test_control.md` Finding 11. In `am`, a heartbeat error other than busy ended the heartbeat thread silently, and the
lease went stale under a live run. `Lease` (`unlit/modules/runstore/adapters/live_control.py`) now logs it as an error
naming the token and keeps beating; only a `LeaseLostError` ends the thread. Proved by
`test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat`
(`tests/modules/runstore/adapters/test_live_control.py`).

Positive: the lease's exit order (`test_control.md` Finding 8). `Lease.__exit__` releases the claims while the lease row
still stands, then the lease, so no instant shows claims with no holder. Copy this: release what depends on a holder
before the holder. Proved by `test_lease_exit_releases_claims_while_the_lease_still_stands_then_the_lease`; a lease that
cannot be taken leaves nothing behind, `test_a_lease_refuses_a_live_holder_and_leaves_no_trace` (both in
`tests/modules/runstore/adapters/test_live_control.py`).

Positive: a writer killed between the event insert and the row write leaves no partial write, because both are one
transaction. Copy this: an event and the row it describes commit together or not at all. Proved by
`test_a_writer_killed_between_event_insert_and_row_write_leaves_no_partial_write`
(`tests/soak/runstore/test_contention.py`) and `test_a_failed_row_write_leaves_no_event_and_spends_no_run_seq`
(`tests/modules/runstore/adapters/test_db_run_store.py`).

`test_checkpoints.md` Finding 3. `am` stored a checkpoint naming no `projects` row; the connection here enforces the
foreign key, so `DbCheckpoints` (`unlit/modules/runstore/adapters/db_checkpoints.py`) refuses it and leaves the caller's
transaction to roll back. Proved by `test_insert_checkpoint_refuses_a_project_with_no_row`
(`tests/modules/runstore/adapters/test_db_checkpoints.py`).

## DC6 cross-lane-coupling

None recorded: no lane code exists yet (milestone 5).

Sketch, not a recorded finding. Bad: a lane builds its worktree from a sibling's id, so two lanes running at once write
into one tree.

```python
def worktree_for(run_dir: Path, story: StoryRun, siblings: list[StoryRun]) -> Path:
    return run_dir / "worktrees" / siblings[0].card_id
```

Good: a lane's state is keyed by its own id only; it reads another lane's work through the merged base.

```python
def worktree_for(run_dir: Path, story: StoryRun) -> Path:
    return run_dir / "worktrees" / story.card_id
```
