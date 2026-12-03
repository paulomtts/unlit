# Test map: `am` `tests/harness/test_claude_limits.py`

Source: `am` at `74cc2a0`, `tests/harness/test_claude_limits.py`. Card `54029bf4`.

## Findings

1. `ClaudeAdapter.limit_hit` is the `claude` adapter's `limit_hit(text, now)`, which takes the log's end as text: a hit
   and a clean log are proved by `C::test_limit_hit_reports_a_hit_from_a_log_and_nothing_from_a_clean_one`, and a
   missing log, which never reaches the adapter, by the `unreadable-log` row of `I::test_read_limit`. Closed by card
   `07d3f60d`.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `harness/claude_limits.py`: `parse_limit`, `_LINE`, `_RESETS`, `_TIME`, `_DATE`, `_MONTHS`, `_resets_at`, `_wall` | `unlit/modules/harness/application/logic/claude_limits.py` (the helpers stay private) |
| `harness/claude_limits.py`: `read_limit` | `LimitService.read_limit` in `unlit/modules/harness/application/services/limit_service.py`, offered as `HarnessController.read_limit` (command `ReadLimit`, result `ReadLimitResult`) |
| `harness/limits.py`: `read_tail`, `TAIL_BYTES` | `LocalLogTail.tail` and `TAIL_BYTES` in `unlit/modules/harness/adapters/local_log_tail.py`, behind the port `LogTail`; the byte read is `LocalFiles.read_end` in `unlit/infra/files.py` |

## Tests

Abbreviations: `L` is `tests/modules/harness/application/logic/test_claude_limits.py`; `A` is
`tests/modules/harness/adapters/test_local_log_tail.py`; `I` is `tests/modules/harness/application/test_read_limit.py`;
`C` is `tests/modules/harness/application/logic/test_claude.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_real_lines:32` | moved | `L::test_the_real_lines` | the same 7 rows, each with an id |
| `test_a_reset_time_already_past_today_means_tomorrow:38` | moved | `L::test_a_reset_time_already_past_today_means_tomorrow` | |
| `test_the_anchor_is_read_in_the_named_zone_not_utc:50` | moved | `L::test_the_anchor_is_read_in_the_named_zone_not_utc` | its `#` comment is the docstring |
| `test_a_date_already_past_this_year_means_next_year:59` | moved | `L::test_a_date_already_past_this_year_means_next_year` | |
| `test_an_unusable_reset_is_a_hit_with_no_time:79` | moved | `L::test_an_unusable_reset_is_a_hit_with_no_time` | the same 7 rows, each with an id |
| `test_text_that_is_not_the_limit_line_is_none:96` | moved | `L::test_text_that_is_not_the_limit_line_is_none` | the same 5 rows, each with an id |
| `test_the_limit_line_among_other_output_is_found_and_the_last_one_wins:100` | moved | `L::test_the_limit_line_among_other_output_is_found_and_the_last_one_wins` | |
| `test_read_limit_reads_only_the_tail_and_tolerates_a_missing_file:110` | reshaped | `A::test_the_tail_is_only_the_end`, `A::test_a_log_that_cannot_be_read_is_none`, `I::test_read_limit` | only the tail and a missing file are the adapter's; a hit, a clean log and an unreadable log are rows of the use case's table |
| `test_a_limit_of_another_kind_is_reported_as_other:123` | moved | `L::test_a_limit_of_another_kind_is_reported_as_other` | |
| `test_the_adapter_reports_a_hit_from_a_log_and_nothing_from_a_clean_one:130` | reshaped | `C::test_limit_hit_reports_a_hit_from_a_log_and_nothing_from_a_clean_one`, `I::test_read_limit` | the adapter takes the log's end as text (a hit, a clean log, an empty one); a missing log is the `unreadable-log` row of the use case's table, answered `NoLimitReached()` before the adapter is asked; card `07d3f60d` (Finding 1) |

## Added

- `L::test_a_raw_line_keeps_its_text_stripped_of_surrounding_whitespace`: an indented limit line with trailing spaces is
  still a hit, and `raw` is stripped; untested in `am`.
- `A::test_a_file_within_the_window_comes_back_whole`: a file shorter than `TAIL_BYTES` comes back whole, an empty one
  as `""`.
- `A::test_a_character_cut_at_the_window_start_is_replaced_not_raised`: a multi-byte character cut by the window
  decodes as U+FFFD.
- `A::test_reading_the_tail_creates_and_changes_nothing`: the tail of a present and of a missing log leaves the folder
  as it was.
- `I::test_the_clock_is_read_once_and_only_for_a_readable_log`: the clock is read once for a readable log and never for
  an unreadable one, and the port is asked for the command's path only.
