# test-quality — examples

Each example says what went wrong, where, the fix, and the test or map line that now proves it. An example of
something that was already right is marked "positive" and says what to copy. An item the map flags for the maintainer
carries "Status: open" and is not a confirmed finding.

## TQ1 no-failure-story

Positive: a spy replaced by behaviour. `am`'s `test_close_closes_the_connection_after_the_writer_has_stopped:2105`
spied `Store._conn.close` (`docs/project/engine-test-map/test_store.md`, Finding 2). `unlit` proves the same thing by
what happens: the writer thread is joined, then the writing connection reports closed. Copy this: assert the state a
change leaves, not the call that made it. Proved by `test_close_stops_the_writer_and_closes_both_connections`
(`tests/modules/runstore/adapters/test_db_run_store.py`).

Positive: eighteen delegation spies left behind. `am`'s eighteen delegation ids checked, by a spy, that `Store`
forwarded each call to a leaf (`docs/project/engine-test-map/test_leases.md`, Finding 4). The row stays `left`, a spy
being what this repository's rules forbid, and each delegation is proved by what the store writes, starting with
`test_a_first_take_lease_writes_one_lease_acquired_event` (`tests/modules/runstore/adapters/test_db_run_store.py`).
Copy this: when the old test was a spy, prove the outcome and leave the spy behind.

Positive: the fence proved through `record_*`. A store that lost its lease must write nothing, and `unlit` proves it by
recording through such a store and reading back that no event and no row landed
(`docs/project/engine-test-map/test_store.md`, Finding 1). Proved by
`test_a_record_of_a_store_that_lost_its_lease_writes_no_event_and_no_row`
(`tests/modules/runstore/adapters/test_db_run_store.py`).

## TQ2 wall-clock-budget

Positive: an injected clock and sleep. `RunsDatabase` (`unlit/modules/runstore/adapters/runs_database.py`) is given
the WAL retry's clock and sleep, and `BusyRetry` (`unlit/modules/runstore/adapters/busy_retry.py`) its clock, sleep and
random draw, so their tests count pauses instead of timing them (`docs/project/engine-test-map/test_db.md`, Findings 3
and 8). Copy this: give the code its clock and sleep, and assert on the pauses it asked for.

Positive: the soak tests run by hand. `tests/soak/` holds a run long on purpose; `norecursedirs` in `pyproject.toml`
keeps it out of `uv run pytest -q`, and it is run with `uv run pytest tests/soak -q`
(`docs/project/engine-test-map/test_contention.md`, Finding 2).

Positive: one helper waits for the writer thread. `_wait_enqueued`
(`tests/modules/runstore/adapters/test_db_run_store.py`) polls until the store holds the jobs, under a deadline, and
nothing asserts how long that took. Card AUD.1.3's meta-test makes a named helper like it the only allowed form of a
polling deadline.

## TQ3 duplicate-or-wrong-tier

Duplication forced by the tier, recorded, so not a finding. A soak test may import only `adapters/` and `bootstrap/`,
so `tests/soak/runstore/test_contention.py` writes with its own `_write_story` and checks
`sqlite_errorcode == SQLITE_BUSY`, where `immediate` and `is_busy` are proved in
`tests/modules/runstore/adapters/test_runs_database.py` and `tests/modules/runstore/adapters/test_busy_retry.py`
(`docs/project/engine-test-map/test_contention.md`, Finding 4). Status: open, the maintainer's call; the map records
it, so an audit cites that finding instead of reporting it again.

Positive: the acceptance test proves only the wiring. `tests/acceptance/test_status.py::test_status` row
`newer-runs-db` seeds `data/unlit/runs.db`, and the built app refuses that file by name, which proves `runs.db` is
opened beside `unlit.db` (`docs/project/engine-test-map/test_db.md`, Finding 5). Copy this: an acceptance row proves
one piece of wiring, not the rule the lower tiers already prove.

## TQ4 fake-unlike-adapter

Missing contract, today's state. `FakePolls` (`tests/fakes/fake_polls.py`) and `SleepingPolls`
(`unlit/modules/runstore/adapters/sleeping_polls.py`) both stand for the port `Polls`
(`unlit/modules/runstore/application/ports/polls.py`), whose docstring says `wait` pauses and returns `True`, or
returns `False`, without pausing, once the stream must stop polling. Both agree: `FakePolls` answers `True` while it
has actions left, `SleepingPolls` while it is under `max_polls`, and each then answers `False` without sleeping. That
agreement is what a contract test would pin, and none exists: `test_sleeping_polls`
(`tests/modules/runstore/adapters/test_sleeping_polls.py`) proves the adapter side only. Status: open, the
maintainer's call, because the profile allows no test that imports both.

Missing contract: `FakeCardRepo` (`tests/fakes/fake_card_repo.py`) and `DbCardRepo`
(`unlit/modules/board/adapters/db_card_repo.py`) share the port `CardRepo`
(`unlit/modules/board/application/ports/card_repo.py`) and no contract test;
`tests/modules/board/adapters/test_db_card_repo.py` proves the adapter side only. Status: open, the maintainer's call.

The risk a divergence carries. The store's `SqliteClient` (`unlit/infra/sql/client.py`) enforces the `projects`
foreign key, so the adapters refuse a comment, a lease or a control request naming no `projects` row, where `am` stored
it (`docs/project/engine-test-map/test_outbox.md`, Finding 3; `docs/project/engine-test-map/test_leases.md`,
Finding 3). No fake of these adapters exists yet, because `DbOutbox` and `DbLeases` have no port (`test_outbox.md`,
Finding 1; `test_leases.md`, Finding 1). When the first such port lands, its fake must refuse the same row, or an
integration test will pass on a write production refuses. The adapter side is proved by
`test_enqueue_comment_refuses_a_project_with_no_row` (`tests/modules/runstore/adapters/test_db_outbox.py`),
`test_take_lease_refuses_a_project_with_no_row` and `test_add_control_refuses_a_project_with_no_row`
(`tests/modules/runstore/adapters/test_db_leases.py`).
