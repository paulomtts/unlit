# Test map: `am` `tests/store/test_leases.py`

Source: `am` at `74cc2a0`, `tests/store/test_leases.py`. Cards `67ce9cf4`, `0eefeca7`, `8842d47a`, `ec1565e2`.

## Findings

1. No production code uses `DbLeases` yet: in `am` its callers are `store/writer.py` and `control.py`, which come with
   later cards. It has no port; the card that first uses it adds one. None, by design.
2. `DbLeases` takes the `SqliteClient`, not a connection, because an adapter must import an `infra/` client
   (`parts.adapters.imports.must`). It works on the calling thread's connection and joins the caller's transaction, as
   `DbEvents` does. `am`'s readers were free functions so a second process could read without a `Store`; in `unlit`
   that process builds its own `DbLeases`. Alone, a write is rolled back when the block it opens ends
   (`T::test_a_write_outside_a_callers_block_leaves_no_row`). Milestone 2, the maintainer's call.
3. `SqliteClient` enforces `project_id REFERENCES projects(id)` on `run_leases`, `run_claims` and `run_controls`; `am`
   never did. A lease or a control request naming no `projects` row is refused
   (`T::test_take_lease_refuses_a_project_with_no_row`, `T::test_add_control_refuses_a_project_with_no_row`); `am`
   stored it. No `am` caller does this. Milestone 2, the maintainer's call.
4. `am:431`'s check that `Store.pending_controls` returns what the leaf returns, and `am:670`'s eighteen delegation
   ids, are proved by behaviour, not a spy. The checkpoint and outbox ids came with card `8842d47a`; the lease ids
   with card `ec1565e2` (`test_db_run_store.py::test_a_first_take_lease_writes_one_lease_acquired_event` through
   `::test_the_new_owner_continues_the_sequence`), and `pending_controls`' read through the read connection
   (`test_db_run_store.py::test_the_read_methods_do_not_use_the_writer`, row `pending_controls`,
   `::test_pending_controls_sees_only_committed_requests`, and
   `T::test_pending_controls_reads_through_a_given_connection`). The row stays `left`, a spy being what this
   repository's rules forbid. Closed by card `ec1565e2`.
5. `LeaseLostError` is raised by `DbRunStore`'s fence. Closed by card `0eefeca7`
   (`test_db_run_store.py::test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing`).
6. `is_live` stays an injected callable of `DbLeases.take_lease`; `am`'s `control.lease_is_live` is
   `LeaseRow.is_live`, wired by `Lease` (`test_live_control.py::test_a_lease_takes_over_a_holder_that_is_stale_at_its_own_clock`,
   `::test_a_lease_refuses_a_live_holder_and_leaves_no_trace`,
   `::test_a_lease_refuses_a_same_host_holder_only_while_its_pid_lives`). Closed by card `ec1565e2`.
7. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `LeaseRow`, `ClaimRow`, `ControlRow`, `LeaseTake` | `unlit/modules/runstore/domain/lease_row.py` |
| `LeaseHeldError`, `ClaimHeldError`, `LeaseLostError` | `unlit/modules/runstore/domain/errors.py` |
| `_lease_from_row`, `_claim_from_row`, `_control_from_row` | private functions of `unlit/modules/runstore/adapters/db_leases.py` |
| `read_lease`, `read_leases`, `claim_conflicts`, `held_claims`, `control_requests`, `add_control`, `take_lease`, `release_claims`, `beat`, `close_window`, `release_lease`, `set_lease_holder`, `pending_controls`, `mark_control_handled` | methods of `DbLeases(store)` in `unlit/modules/runstore/adapters/db_leases.py` (Finding 2) |
| `store_db.iso` | `iso` in `unlit/kernel/logic/iso.py` |
| the `run_leases`, `run_claims`, `run_controls` DDL of `store/db.py` | `unlit/infra/sql/tables/run_leases.py`, `run_claims.py`, `run_controls.py` (card 03.2.1.2) |
| the `conns` fixture | two `SqliteClient`s on one file with `Migration(1, SCHEMA)` (`_client`, `_pair` in `T`) |
| the `project_id` / `other_project_id` fixtures | `_projects(connection)`: `/repo` and `/other-repo`, ids `P` and `Q` in `T` |
| `_seed_lease`, `_seed_claim`, `_seed_control`, `_claim_keys`, `_take_in`, `_claim_rows` | test-local helpers of `T` |
| `_outside_imports`, `_transaction_control`, `_hits`, `_DELEGATIONS`, `_no_setup`, `_take`, `_save_checkpoint`, `_READ_LEAVES`, `_run` | left with their tests |

## Tests

`D` is `tests/modules/runstore/domain/test_lease_row.py`, `E` is `tests/modules/runstore/domain/test_errors.py`, `T` is
`tests/modules/runstore/adapters/test_db_leases.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_leases_is_a_leaf_module_of_the_store_package:70` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement. Its `BaseException` half is `E::test_the_lease_lost_error_is_no_exception` (Finding 7) |
| `test_the_store_package_does_not_re_export_lease_names:78` | left | | a source scan of `am`'s package `__init__`; `unlit` has no `store` package (Finding 7) |
| `test_leases_imports_only_the_stdlib_and_store_db:118` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries (Finding 7) |
| `test_leases_never_commits_or_opens_a_transaction:144` | left | | a source scan; that no method commits is proved in part by the `in_transaction` and observer assertions of `T`'s `..._without_committing` tests and by `T::test_a_write_outside_a_callers_block_leaves_no_row` (Finding 7) |
| `test_no_caller_reaches_a_lease_name_through_the_store_package:172` | left | | a source scan of `am`'s callers; `unlit` has no `store` package (Finding 7) |
| `test_read_leases_lists_every_lease_row_in_run_id_order:205` | moved | `T::test_read_leases_lists_every_lease_row_in_run_id_order` | the first row is also compared field by field |
| `test_take_lease_upserts_the_lease_and_every_claim_without_committing:259` | reshaped | `T::test_take_lease_upserts_the_lease_and_every_claim_without_committing` | the observer is a second `SqliteClient` on the file; the writer runs inside one `connect()` block |
| `test_take_lease_of_a_free_run_displaces_nothing_and_claims_nothing_by_default:298` | moved | `T::test_take_lease_of_a_free_run_displaces_nothing_and_claims_nothing_by_default` | |
| `test_take_lease_refuses_a_live_lease_under_another_token_and_writes_nothing:312` | reshaped | `T::test_take_lease_refuses_a_live_lease_under_another_token_and_writes_nothing` | also: no transaction is open after the refusal |
| `test_take_lease_refuses_a_key_another_live_run_holds_and_writes_nothing:336` | reshaped | `T::test_take_lease_refuses_a_key_another_live_run_holds_and_writes_nothing` | also: no transaction is open after the refusal |
| `test_release_claims_deletes_only_this_tokens_claims_without_committing:361` | reshaped | `T::test_release_claims_deletes_only_this_tokens_claims_without_committing` | |
| `test_beat_moves_only_the_matching_tokens_heartbeat_without_committing:375` | reshaped | `T::test_beat_moves_only_the_matching_tokens_heartbeat_without_committing` | |
| `test_close_window_stops_accepting_without_committing:390` | reshaped | `T::test_close_window_stops_accepting_without_committing` | |
| `test_release_lease_deletes_only_the_holders_row_without_committing:402` | reshaped | `T::test_release_lease_deletes_only_the_holders_row_without_committing` | |
| `test_set_lease_holder_renames_the_holder_without_committing:417` | reshaped | `T::test_set_lease_holder_renames_the_holder_without_committing` | |
| `test_pending_controls_reads_this_tokens_unhandled_requests_like_the_store:431` | reshaped | `T::test_pending_controls_are_this_tokens_unhandled_requests_by_seq` | the "like the Store" half is left (Finding 4) |
| `test_mark_control_handled_marks_only_this_runs_request_without_committing:450` | reshaped | `T::test_mark_control_handled_marks_only_this_runs_request_without_committing` | |
| `test_mark_control_handled_reports_the_row_it_handled_and_only_once:464` | moved | `T::test_mark_control_handled_reports_the_row_it_handled_and_only_once` | |
| `test_add_control_numbers_requests_without_committing:487` | reshaped | `T::test_add_control_numbers_requests_without_committing` | |
| `test_add_control_refuses_an_unknown_command:502` | reshaped | `T::test_add_control_refuses_an_unknown_command` | the message is matched: `CHECK constraint failed` |
| `test_store_methods_call_the_leaf_through_the_module:670` | left | | eighteen ids (`leases.*`, `checkpoints.*`, `outbox.*`): a spy on a module attribute, which this repository's rules forbid (a test asserting how a collaborator was called); `Store` is not brought over (Finding 4) |
| `test_fence_reads_the_lease_through_store_leases:710` | reshaped | `test_db_run_store.py::test_a_fenced_job_lands_while_its_token_holds_the_lease` | the fence reads `DbLeases.read_lease` inside the job's transaction, as `test_a_fenced_job_of_a_store_that_lost_its_lease_raises_and_writes_nothing` and `test_the_fence_sees_an_earlier_batch_jobs_uncommitted_write` also show; the spy is not carried |
| `test_the_same_claim_key_in_two_projects_does_not_clash:762` | moved | `T::test_the_same_claim_key_in_two_projects_does_not_clash` | |
| `test_claim_conflicts_only_looks_within_its_project:776` | moved | `T::test_claim_conflicts_only_looks_within_its_project` | the three assertions as one list |
| `test_a_claim_held_in_the_same_project_is_still_refused:794` | moved | `T::test_a_claim_held_in_the_same_project_is_still_refused` | |
| `test_a_dead_claim_is_taken_over_within_its_project_only:811` | moved | `T::test_a_dead_claim_is_taken_over_within_its_project_only` | |
| `test_release_claims_leaves_the_other_projects_key:835` | moved | `T::test_release_claims_leaves_the_other_projects_key` | |
| `test_take_lease_and_add_control_write_project_id:847` | moved | `T::test_take_lease_and_add_control_write_project_id` | written under the second project, `Q`, so a default of 1 would fail |

## Added

- `D::test_the_rows_are_frozen`: assigning the first field of each of the four rows raises `FrozenInstanceError`.
- `D::test_rows_with_equal_fields_are_equal`: equal fields mean equal rows and equal `LeaseTake`s; `accepting` counts.
- `E::test_the_lease_held_error_names_the_run_and_its_holder`: `am`'s message, `holder`, a `RuntimeError`.
- `E::test_the_claim_held_error_names_the_key_the_run_and_its_holder`: `am`'s message, `key`, `holder`, a
  `RuntimeError`.
- `E::test_the_lease_lost_error_names_who_holds_the_run_now`: both messages, `run_id`, `holder`.
- `E::test_the_lease_lost_error_is_no_exception`: a `BaseException` that escapes `except Exception` (Finding 5).
- `T::test_read_lease_of_a_run_with_no_lease_is_none`.
- `T::test_held_claims_are_this_runs_claims_under_this_token_by_key`.
- `T::test_control_requests_return_every_request_by_seq_or_one_leases`: rows `every-lease`, `one-lease`.
- `T::test_take_lease_retakes_its_own_live_token`: the old row is `displaced`, the new one carries the new holder.
- `T::test_take_lease_checks_the_lease_before_the_claims`: a live foreign lease and a held key give `LeaseHeldError`.
- `T::test_take_lease_refuses_a_project_with_no_row`: Finding 3.
- `T::test_take_lease_with_a_repeated_claim_key_stores_it_once`.
- `T::test_retaking_a_runs_lease_moves_only_the_claims_it_names_to_the_new_token`.
- `T::test_claim_conflicts_skip_a_claim_whose_token_left_its_runs_lease_without_asking_is_live`.
- `T::test_claim_conflicts_skip_a_dead_lease`: read-only, the claim row unchanged.
- `T::test_a_write_outside_a_callers_block_leaves_no_row`: alone, a write is rolled back (Finding 2).
- `T::test_add_control_numbers_on_from_the_highest_seq_of_its_run`: `seq` is per run.
- `T::test_a_rolled_back_control_request_frees_its_seq`.
- `T::test_add_control_refuses_a_project_with_no_row`: Finding 3.
- `T::test_pending_controls_reads_through_a_given_connection`: given a connection on another file, the rows are that
  file's; the client's file is never created; the connection is left out of a transaction (Finding 4).
