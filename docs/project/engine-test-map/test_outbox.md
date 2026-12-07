# Test map: `am` `tests/store/test_outbox.py`

Source: `am` at `74cc2a0`, `tests/store/test_outbox.py`. Cards `2e6e336b`, `8842d47a`.

## Findings

1. `DbOutbox` has no port: `runstore`'s own adapters use it, and `runs` names its need as `OutboxRecords` (card
   `bf93cdf1`). Closed by card `67fd98f3`: `OutboxRecords` is `RunstoreOutboxRecords` in `unlit/bootstrap/`, over
   `runstore`'s outbox use cases and `DbOutbox`, and
   `tests/acceptance/test_composition.py::test_a_queued_comment_is_pending_with_the_fields_it_was_queued_with` queues
   one through the real wiring.
2. `DbOutbox` takes the `SqliteClient` and joins the caller's transaction, as `DbLeases` does; alone, a write is rolled
   back when the block it opens ends (`T::test_a_write_outside_a_callers_block_leaves_no_row`). Milestone 2, the
   maintainer's call.
3. `SqliteClient` enforces `board_comments.project_id`'s foreign key; `am` never did. A comment naming no `projects`
   row is refused (`T::test_enqueue_comment_refuses_a_project_with_no_row`). Milestone 2, the maintainer's call.
4. `am:231`'s comparison with `Store.pending_comments`. Closed by card `8842d47a`
   (`S::test_the_store_readers_answer_as_the_adapters`).
5. `am:258` passed a closed connection; with the `connection` keyword (card `8842d47a`) it is proved as written
   (`T::test_pending_comments_with_no_card_ids_never_queries_a_given_connection`), and without it as "never opens the
   database" (`T::test_pending_comments_with_no_card_ids_never_opens_the_database`). None, by design.
6. `mark_comment_posted` posts an `abandoned` row, and `record_comment_failure` keeps counting an `abandoned` or
   `posted` row, as in `am` (`T::test_record_comment_failure_on_an_abandoned_row_counts_on_and_it_stays_abandoned`,
   `T::test_mark_comment_posted_posts_an_abandoned_row`). The flush reads only `pending` rows, so it never posts an
   abandoned comment (`tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush`, row `an
   abandoned comment is never posted`); a row abandoned by one flush while another, which read it still pending, posts
   it ends `posted`, which is right: the comment is on the board. None, by design.
7. Five source-scan tests are left; `xarch check --strict` holds what they held. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `COMMENT_ATTEMPTS`, `CommentRow` | `unlit/modules/runstore/domain/comment_row.py` |
| `_comment_from_row` | private to `unlit/modules/runstore/adapters/db_outbox.py` |
| `enqueue_comment`, `pending_comments`, `mark_comment_posted`, `record_comment_failure` | methods of `DbOutbox(store)` in `unlit/modules/runstore/adapters/db_outbox.py` (Finding 2) |
| `store_db.iso` | `iso` in `unlit/kernel/logic/iso.py` |
| the `board_comments` DDL of `store/db.py` | `unlit/infra/sql/tables/board_comments.py` (card 03.2.1.2) |
| the `conns` fixture | two `SqliteClient`s on one file with `Migration(1, SCHEMA)` (`_client`, `_pair` in `T`) |
| the `project_id` / `other_project_id` fixtures | `_projects(connection)`: `/repo` and `/other-repo`, ids `P` and `Q` in `T` |
| `_enqueue`, `_count`, `_state`, `_comment` | test-local helpers of `T` |
| the scan helpers | left with their tests |

## Tests

`D` is `tests/modules/runstore/domain/test_comment_row.py`, `T` is `tests/modules/runstore/adapters/test_db_outbox.py`,
`S` is `tests/modules/runstore/adapters/test_db_run_store.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_outbox_is_a_leaf_module_of_the_store_package:44` | left | | a source scan of `am`'s package; `unlit` has no `store` package, and `xarch check --strict` holds placement (Finding 7) |
| `test_the_store_package_does_not_re_export_outbox_names:50` | left | | a source scan of `am`'s package `__init__`; `unlit` has no `store` package (Finding 7) |
| `test_outbox_imports_only_the_stdlib_and_store_db:84` | left | | a source scan; `xarch check --strict` holds each part's imports and libraries (Finding 7) |
| `test_outbox_never_commits_or_opens_a_transaction:110` | left | | a source scan; that no method commits is proved by the `in_transaction` and observer assertions of `T::test_enqueue_comment_queues_a_key_once_without_committing`, `T::test_mark_comment_posted_records_the_board_id_without_committing`, `T::test_record_comment_failure_counts_abandons_at_the_cap_and_keeps_posted_rows` and by `T::test_a_write_outside_a_callers_block_leaves_no_row` (Finding 7) |
| `test_no_caller_reaches_an_outbox_name_through_the_store_package:133` | left | | a source scan of `am`'s callers; `unlit` has no `store` package (Finding 7) |
| `test_enqueue_comment_queues_a_key_once_without_committing:182` | reshaped | `T::test_enqueue_comment_queues_a_key_once_without_committing` | the observer is a second `DbOutbox` on the file; the writer runs inside one `connect()` block |
| `test_enqueue_comment_with_no_body_raises_and_leaves_nothing_once_rolled_back:217` | reshaped | `T::test_enqueue_comment_with_no_body_raises_and_leaves_nothing_once_rolled_back` | the message is matched: `NOT NULL constraint failed` |
| `test_pending_comments_filters_and_orders_like_the_store:231` | reshaped | `T::test_pending_comments_filters_and_orders`, `S::test_the_store_readers_answer_as_the_adapters` | one table: `no-filter`, `by-run`, `by-card`, `both-anded`, `no-cards`; the `Store` half is `S`'s, over the same rows (Finding 4) |
| `test_pending_comments_with_no_card_ids_never_queries:258` | reshaped | `T::test_pending_comments_with_no_card_ids_never_opens_the_database`, `T::test_pending_comments_with_no_card_ids_never_queries_a_given_connection` | the second is `am`'s closed connection as written; the first, a never-connected client whose folder stays absent (Finding 5) |
| `test_mark_comment_posted_records_the_board_id_without_committing:265` | reshaped | `T::test_mark_comment_posted_records_the_board_id_without_committing` | `am`'s `# unknown key` call stays, uncommented |
| `test_record_comment_failure_counts_abandons_at_the_cap_and_keeps_posted_rows:279` | reshaped | `T::test_record_comment_failure_counts_abandons_at_the_cap_and_keeps_posted_rows` | also: `pending_comments()` no longer lists the abandoned key |
| `test_the_same_comment_key_in_two_projects_queues_twice:320` | moved | `T::test_the_same_comment_key_in_two_projects_queues_twice` | |
| `test_mark_posted_and_record_failure_touch_only_their_project:339` | moved | `T::test_mark_posted_and_record_failure_touch_only_their_project` | |
| `test_a_key_only_another_project_has_is_unknown_to_this_one:358` | moved | `T::test_a_key_only_another_project_has_is_unknown_to_this_one` | `am`'s `# Review Focus 3.` comment is dropped |

## Added

- `D::test_a_comment_row_is_frozen_and_equal_by_fields`.
- `D::test_a_comment_is_abandoned_after_three_failed_posts`: pins `COMMENT_ATTEMPTS == 3`.
- `T::test_enqueue_comment_refuses_a_project_with_no_row`: Finding 3.
- `T::test_pending_comments_reads_a_one_shot_card_iterator_once`.
- `T::test_record_comment_failure_on_an_abandoned_row_counts_on_and_it_stays_abandoned`: Finding 6.
- `T::test_mark_comment_posted_posts_an_abandoned_row`: Finding 6.
- `T::test_a_write_outside_a_callers_block_leaves_no_row`: alone, a write is rolled back (Finding 2).
- `T::test_enqueuing_a_posted_key_again_leaves_it_posted`: a replay's enqueue of a posted key is a no-op.
- `T::test_pending_comments_lists_a_row_once_when_its_card_is_named_twice`.
- `T::test_pending_comments_reads_through_a_given_connection`: the given connection answers, the client's file is
  never created, and the given connection is left with no transaction open.
