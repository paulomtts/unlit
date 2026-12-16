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

## TQ4 fake-not-an-edge

Positive: the board runs for real. A fake of the board's port held its own copy of the board's rules and drifted
from them: it stored a status the board refuses and answered `blocked_by` out of order
(`docs/project/engine-test-map/test_fake_board.md`, Finding 2). Its cases now run on the real board through
`BoardModuleBoard` (`tests/acceptance/test_workflow_board.py`), and the one case only the fake could reach, a blocker
id the board does not hold, was dropped as `fake-only` (`docs/project/engine-test-map/test_board.md`, Finding 6).
Copy this: run the real adapter, and drop by name what only a stand-in could show.

Positive: a failure injected as a real condition. `am`'s plan-check tests injected a `read=` callable that raised;
`unlit`'s give the plan file mode `000`, so the real read in the sandbox refuses it
(`docs/project/engine-test-map/test_plan_check.md`, Finding 2). Copy this: when no edge fake can fail the call, make
the sandbox refuse it.

Positive: an edge fake that is scripted, not modelled. `FakeGitPort` (`tests/fakes/fake_git.py`) answers each argv
with what the test scripted and records the argv it was asked; it holds no rule of `unlit`'s, so it has nothing to
drift from. What real `git` does with the same argv is proved on real repositories by the git tier
(`tests/git/modules/workflow/adapters/test_git_cli.py`).

Not a finding: the rendering tier's injected controller. A `tests/cli/` test proves only what the terminal shows for a
`Result`, and builds the entry point around the controller it is given (`docs/project/testing.md`, section 1, the
`rendering` row); that controller is the rendering tier's stand-in, not a fake of a port.
