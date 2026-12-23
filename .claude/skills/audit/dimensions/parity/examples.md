# parity — examples

Each example says what went wrong, where, the fix, and the test or map line that now proves it. An example of
something that was already right is marked "positive" and says what to copy. An item the map flags for the maintainer,
or one this axis would raise today, carries "Status: open" and is not a confirmed finding.

## PA1 unaccounted-behaviour

Positive: each `left` row names its command and milestone. The rows of `am`'s `run` and `resume` helpers in
`docs/project/engine-test-map/test_cli.md` (lines 176-208) are `left` with the note `` `run`: milestone 5 `` or
`` `resume`: milestone 5 ``. Copy this: the note says what brings the behaviour and when.

Weak note: `test_not_resumable_is_a_cli_error_and_rides_the_handled_tuple:461`
(`docs/project/engine-test-map/test_cli.md`, line 192) is `left` with the note "milestone 5" and no reason, between
`resume` rows. Its neighbours imply the reason, so the severity is low. Fix: correct the note to
`` `resume`: milestone 5 `` when the map is next edited. Status: open; card AUD.2.2 reports it and does not edit the map.

Positive: a "never" reason with no milestone. `test_cli.md`, Finding 6: the `MigrationRequiredError` rows are `left`
because no legacy database exists in `unlit`, "None, by design".

Positive: whole files left once. `test_task.md`, `test_declared.md` and `test_integrate.md` are `left` as a whole, for
milestone 4, and the README says so once (`docs/project/engine-test-map/README.md`, lines 52-53). Copy this: when a whole
file waits for a milestone, say it once rather than on every row.

## PA2 unlisted-deviation

Positive: a deviation listed with the recording it differs from. `docs/project/engine-test-map/test_contention.md`,
Finding 3, was closed by commit `78fa7bf`, and the section "The writer's busy timeout is 250 ms" of
`docs/project/engine-deviations.md` names the recording `store_busy_exit_3`, the commit, and what milestone 5's replay
had to expect (the replay left with M11). Proved by
`test_the_writer_waits_for_a_lock_a_quarter_second_so_the_retries_do_the_waiting`
(`tests/modules/runstore/adapters/test_db_run_store.py`). Copy this: one section per deviation, naming the recording or
`am` test it differs from.

Candidate: foreign keys `am` never had. `SqliteClient` enforces the `projects` foreign key on `board_comments`,
`run_leases`, `run_claims` and `run_controls`, so `unlit` refuses a row naming no `projects` row where `am` stored it
(`docs/project/engine-test-map/test_outbox.md`, Finding 3; `docs/project/engine-test-map/test_leases.md`, Finding 3).
`docs/project/engine-deviations.md` has no section for it. Status: open, the maintainer's call ("Flagged for the
maintainer"); if it is kept, it gets a section. Proof: `test_enqueue_comment_refuses_a_project_with_no_row`
(`tests/modules/runstore/adapters/test_db_outbox.py`), `test_take_lease_refuses_a_project_with_no_row` and
`test_add_control_refuses_a_project_with_no_row` (`tests/modules/runstore/adapters/test_db_leases.py`).

Candidate: `backup`'s text. The refusal message starts `unlit backup refused` and the `--out` help names
`unlit-<UTC stamp>.db`, while `contract_backup.json` keeps `am`'s text
(`docs/project/engine-test-map/test_backup.md`, Finding 1). `docs/project/engine-deviations.md` has no section for it.
Status: open, the maintainer's call ("story S6's outside proof maps it").

## PA3 docs-unlike-code

Candidate: the roadmap's decision Q3. In `docs/roadmap.html` (the `decisions` list of `roadmap-data`, id `Q3`), the
question "Does unlit run audits?" is answered "No. Audits stay something the owner starts by hand; they can be a later
roadmap." The audit milestone adds an audit suite and a rule that runs it when a milestone finishes. Status: open;
reported in card AUD.2.2's result note, not edited there.

Candidate: closings that later work overtook. `docs/project/engine-test-map/test_leases.md`, Finding 1, says "No
production code uses `DbLeases` yet", but `unlit/bootstrap/app.py` builds a `DbLeases` for the read side, and
`DbStatusReader`, `DbRunsReader` and `DbRunStore` each take one. `docs/project/engine-test-map/test_outbox.md`,
Finding 1, says the same of `DbOutbox`, which `DbRunStore` (`unlit/modules/runstore/adapters/db_run_store.py`) now
takes. A grep that finds a name only under `adapters/` does not settle it: an adapter is production code. Fix: each
closing names the callers it has today, or is closed by the card that brought them. Status: open; reported in card
AUD.2.2's result note, not edited there. Lesson: re-run the check a closing rests on before trusting it.
