# Outside proof: the recordings of milestone 0

Source: card `f2717cab`; the recordings of milestone 0, `tests/recordings/*.json` (not `seams/`); design §7
l. 172. The card names no `am` test file, so this page has no `am` test rows.

The proof was two tests chained through the recorded view that `tests/modules/runstore/recordings.py` builds from what
`am` printed. `P1` was deleted on 2026-12-10, when the owner retired the replay of `am` (milestone M09 removes the
fakes it read through); `L1` stays because the recordings stay in `tests/recordings/` as data, and this page stays as the record of the proof:

- `L1` is `tests/modules/runstore/adapters/test_recording_loads.py::test_a_recordings_events_load_into_the_recorded_view`.
  The recording's events are inserted into a fresh `runs.db` through `DbEvents.insert`, every run's projection is
  rebuilt through `DbRunStore.rebuild_from_events`, and the reader the wiring uses answers with the recorded view.
- `P1` was `test_recording_reads.py::test_a_driven_read_prints_what_am_printed`: the real `RunstoreController`, given
  the recorded view by `tests/fakes/` readers, returned the `…Shown` variant whose printed `data` was `as_unlit` of what
  `am` printed. Deleted with the fakes it read through.

Of the 436 reads the recordings hold, 46 are refusals (`exit_code` 3, all of
them `logs`), 309 are driven, and 81 are not proved (69
`NOT_PROVED` entries, a recording's entry covering each of its reads). `L0`
(`test_every_answered_read_with_a_blocker_is_not_proved_for_one_of_its_blockers` and its two neighbours) fails the
gate for a read that is neither.

## Findings

1. **Story order across a resume.** `resume_killed_milestone`'s status, read after the run was killed and resumed,
   lists story `<uuid:5>` before `<uuid:4>`. The events give `<uuid:4>` first (`gseq` 104 before 161), and a
   projection rebuilt from them, `am`'s or `unlit`'s, keeps that order: `am`'s order came from rows its live run wrote
   across the resume, which no event records. The read is not proved (`STORY_ORDER`). Milestone 5: its replay of the
   run itself is where `unlit`'s live order can be held to `am`'s.
2. **The split proof.** No tier both loads through the store and runs the controller, so the proof was `L1` and `P1`
   chained through the recorded view, not one test (spec, Calls flagged 1). The last link, `{"ok": true, "data"}`
   and exit 0, is `engine_show`'s, proved by `tests/acceptance/test_{status,runs,events,logs}.py`; it was checked
   against the recordings by `test_every_driven_read_was_printed_ok_with_exit_code_0`, deleted with `P1`. Since
   2026-12-10 only `L1` remains: `P1` and its neighbours were deleted with the replay of `am`, which the owner retired.
   None, by design.
3. **Rows that are not events.** A lease row (8 reads) and a control-request row (10 reads) are written beside the
   events, never rebuilt from them, so a read that shows one is not proved. A later card could write them through
   `DbLeases` and give the controller a clock and processes that reproduce the recorded liveness. Milestone 2, the
   maintainer's call.
4. **Reads before the last event.** The `feed_*` family reads each run's status and events before the next run
   starts (34 reads). A store holding every event answers them with a later head, so they are not proved; the card
   proves the end-of-scenario reads. None, by design.
5. **The lane form.** A lane-form recording leaves every time unranked (`<lane-time:FORM>`), so the newest-first order
   of a listing of two runs cannot be rebuilt (10 listings). Its other reads are driven: every lane time stands for
   one instant. None, by design.
6. **`contract_reset` is driven.** The spec expected its whole recording in `NOT_PROVED`; its runs' `gseq` interleave
   (`51..133` beside `87..130`) but together are exactly `1..133`, so one store holds them, and every read but one
   (a control request) is proved. None, by design.
7. **`am`'s data folder.** Attempt paths read `<tmp>/sandbox/data/agent-manager/...` because they come from the loaded
   events, so the store prints them as recorded and no rename is needed on the expected side
   ([test_paths.md, Finding 3](test_paths.md#findings)). An `unlit` run writes `data/unlit/...`; milestone 5's replay
   maps it. None, by design.
8. **No rename beyond `as_unlit`.** No driven read holds `am`, `AM_X` or `am-key:`, so `as_unlit` changes nothing in
   them, and no further rename was needed. None, by design.

## Proved

The `P1` column names print rows deleted on 2026-12-10; it stays as the record of what they proved until this
page goes with the scenario tier.

| recording | run | read | load row (`L1` id) | print row (`P1` id) |
|---|---|---|---|---|
| `board_blocked_pair` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[board_blocked_pair/1/status]` | `P1[board_blocked_pair/1/status]` |
| `board_blocked_pair` | `<run:1>` | `events <run:1>` | `L1[board_blocked_pair/1/events]` | `P1[board_blocked_pair/1/events]` |
| `board_blocked_pair` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[board_blocked_pair/2/status]` | `P1[board_blocked_pair/2/status]` |
| `board_blocked_pair` | `<run:2>` | `events <run:2>` | `L1[board_blocked_pair/2/events]` | `P1[board_blocked_pair/2/events]` |
| `board_blocked_pair` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[board_blocked_pair/listing]` | `P1[board_blocked_pair/listing]` |
| `board_claim_refused` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[board_claim_refused/1/status]` | `P1[board_claim_refused/1/status]` |
| `board_claim_refused` | `<run:1>` | `events <run:1>` | `L1[board_claim_refused/1/events]` | `P1[board_claim_refused/1/events]` |
| `board_claim_refused` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[board_claim_refused/listing]` | `P1[board_claim_refused/listing]` |
| `board_down_comments` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[board_down_comments/1/status]` | `P1[board_down_comments/1/status]` |
| `board_down_comments` | `<run:1>` | `events <run:1>` | `L1[board_down_comments/1/events]` | `P1[board_down_comments/1/events]` |
| `board_down_comments` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[board_down_comments/2/status]` | `P1[board_down_comments/2/status]` |
| `board_down_comments` | `<run:2>` | `events <run:2>` | `L1[board_down_comments/2/events]` | `P1[board_down_comments/2/events]` |
| `board_down_comments` | `<run:3>` | `status <run:3> --repo-dir <tmp>/sandbox/project` | `L1[board_down_comments/3/status]` | `P1[board_down_comments/3/status]` |
| `board_down_comments` | `<run:3>` | `events <run:3>` | `L1[board_down_comments/3/events]` | `P1[board_down_comments/3/events]` |
| `board_down_comments` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[board_down_comments/listing]` | `P1[board_down_comments/listing]` |
| `board_escalated_blocks_dependent` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[board_escalated_blocks_dependent/1/status]` | `P1[board_escalated_blocks_dependent/1/status]` |
| `board_escalated_blocks_dependent` | `<run:1>` | `events <run:1>` | `L1[board_escalated_blocks_dependent/1/events]` | `P1[board_escalated_blocks_dependent/1/events]` |
| `board_escalated_blocks_dependent` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[board_escalated_blocks_dependent/2/status]` | `P1[board_escalated_blocks_dependent/2/status]` |
| `board_escalated_blocks_dependent` | `<run:2>` | `events <run:2>` | `L1[board_escalated_blocks_dependent/2/events]` | `P1[board_escalated_blocks_dependent/2/events]` |
| `board_one_slot` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[board_one_slot/1/status]` | `P1[board_one_slot/1/status]` |
| `board_one_slot` | `<run:1>` | `events <run:1>` | `L1[board_one_slot/1/events]` | `P1[board_one_slot/1/events]` |
| `board_one_slot` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[board_one_slot/2/status]` | `P1[board_one_slot/2/status]` |
| `board_one_slot` | `<run:2>` | `events <run:2>` | `L1[board_one_slot/2/events]` | `P1[board_one_slot/2/events]` |
| `board_relaunch_stacks` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[board_relaunch_stacks/1/status]` | `P1[board_relaunch_stacks/1/status]` |
| `board_relaunch_stacks` | `<run:1>` | `events <run:1>` | `L1[board_relaunch_stacks/1/events]` | `P1[board_relaunch_stacks/1/events]` |
| `board_relaunch_stacks` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[board_relaunch_stacks/2/status]` | `P1[board_relaunch_stacks/2/status]` |
| `board_relaunch_stacks` | `<run:2>` | `events <run:2>` | `L1[board_relaunch_stacks/2/events]` | `P1[board_relaunch_stacks/2/events]` |
| `board_relaunch_stacks` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[board_relaunch_stacks/listing]` | `P1[board_relaunch_stacks/listing]` |
| `board_stacks_on_blocker` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[board_stacks_on_blocker/1/status]` | `P1[board_stacks_on_blocker/1/status]` |
| `board_stacks_on_blocker` | `<run:1>` | `events <run:1>` | `L1[board_stacks_on_blocker/1/events]` | `P1[board_stacks_on_blocker/1/events]` |
| `board_stacks_on_blocker` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[board_stacks_on_blocker/2/status]` | `P1[board_stacks_on_blocker/2/status]` |
| `board_stacks_on_blocker` | `<run:2>` | `events <run:2>` | `L1[board_stacks_on_blocker/2/events]` | `P1[board_stacks_on_blocker/2/events]` |
| `board_stacks_on_blocker` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[board_stacks_on_blocker/listing]` | `P1[board_stacks_on_blocker/listing]` |
| `board_three_chain` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[board_three_chain/1/status]` | `P1[board_three_chain/1/status]` |
| `board_three_chain` | `<run:1>` | `events <run:1>` | `L1[board_three_chain/1/events]` | `P1[board_three_chain/1/events]` |
| `board_three_chain` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[board_three_chain/2/status]` | `P1[board_three_chain/2/status]` |
| `board_three_chain` | `<run:2>` | `events <run:2>` | `L1[board_three_chain/2/events]` | `P1[board_three_chain/2/events]` |
| `board_three_chain` | `<run:3>` | `status <run:3> --repo-dir <tmp>/sandbox/project` | `L1[board_three_chain/3/status]` | `P1[board_three_chain/3/status]` |
| `board_three_chain` | `<run:3>` | `events <run:3>` | `L1[board_three_chain/3/events]` | `P1[board_three_chain/3/events]` |
| `board_three_chain` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[board_three_chain/listing]` | `P1[board_three_chain/listing]` |
| `board_two_independent` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[board_two_independent/1/status]` | `P1[board_two_independent/1/status]` |
| `board_two_independent` | `<run:1>` | `events <run:1>` | `L1[board_two_independent/1/events]` | `P1[board_two_independent/1/events]` |
| `board_two_independent` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[board_two_independent/2/status]` | `P1[board_two_independent/2/status]` |
| `board_two_independent` | `<run:2>` | `events <run:2>` | `L1[board_two_independent/2/events]` | `P1[board_two_independent/2/events]` |
| `contract_backup` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_backup/1/status]` | `P1[contract_backup/1/status]` |
| `contract_backup` | `<run:1>` | `events <run:1>` | `L1[contract_backup/1/events]` | `P1[contract_backup/1/events]` |
| `contract_backup` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[contract_backup/listing]` | `P1[contract_backup/listing]` |
| `contract_cancel` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_cancel/1/status]` | `P1[contract_cancel/1/status]` |
| `contract_cancel` | `<run:1>` | `events <run:1>` | `L1[contract_cancel/1/events]` | `P1[contract_cancel/1/events]` |
| `contract_cancel` | `<run:2>` | `events <run:2>` | `L1[contract_cancel/2/events]` | `P1[contract_cancel/2/events]` |
| `contract_cancel` | `<run:3>` | `events <run:3>` | `L1[contract_cancel/3/events]` | `P1[contract_cancel/3/events]` |
| `contract_cancel` | `<run:4>` | `events <run:4>` | `L1[contract_cancel/4/events]` | `P1[contract_cancel/4/events]` |
| `contract_events` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_events/1/status]` | `P1[contract_events/1/status]` |
| `contract_events` | `<run:1>` | `events <run:1>` | `L1[contract_events/1/events]` | `P1[contract_events/1/events]` |
| `contract_events` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[contract_events/listing]` | `P1[contract_events/listing]` |
| `contract_logs` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_logs/1/status]` | `P1[contract_logs/1/status]` |
| `contract_logs` | `<run:1>` | `events <run:1>` | `L1[contract_logs/1/events]` | `P1[contract_logs/1/events]` |
| `contract_logs` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[contract_logs/listing]` | `P1[contract_logs/listing]` |
| `contract_pause` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_pause/1/status]` | `P1[contract_pause/1/status]` |
| `contract_pause` | `<run:1>` | `events <run:1>` | `L1[contract_pause/1/events]` | `P1[contract_pause/1/events]` |
| `contract_pause` | `<run:2>` | `events <run:2>` | `L1[contract_pause/2/events]` | `P1[contract_pause/2/events]` |
| `contract_reset` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_reset/1/status]` | `P1[contract_reset/1/status]` |
| `contract_reset` | `<run:1>` | `events <run:1>` | `L1[contract_reset/1/events]` | `P1[contract_reset/1/events]` |
| `contract_reset` | `<run:3>` | `status <run:3> --repo-dir <tmp>/sandbox/project` | `L1[contract_reset/2/status]` | `P1[contract_reset/2/status]` |
| `contract_reset` | `<run:3>` | `events <run:3>` | `L1[contract_reset/2/events]` | `P1[contract_reset/2/events]` |
| `contract_reset` | `<run:2>` | `events <run:2>` | `L1[contract_reset/3/events]` | `P1[contract_reset/3/events]` |
| `contract_reset` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[contract_reset/listing]` | `P1[contract_reset/listing]` |
| `contract_resume` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_resume/1/status]` | `P1[contract_resume/1/status]` |
| `contract_resume` | `<run:1>` | `events <run:1>` | `L1[contract_resume/1/events]` | `P1[contract_resume/1/events]` |
| `contract_resume` | `<run:2>` | `events <run:2>` | `L1[contract_resume/2/events]` | `P1[contract_resume/2/events]` |
| `contract_resume` | `<run:4>` | `events <run:4>` | `L1[contract_resume/3/events]` | `P1[contract_resume/3/events]` |
| `contract_resume` | `<run:3>` | `status <run:3> --repo-dir <tmp>/sandbox/project` | `L1[contract_resume/4/status]` | `P1[contract_resume/4/status]` |
| `contract_resume` | `<run:3>` | `events <run:3>` | `L1[contract_resume/4/events]` | `P1[contract_resume/4/events]` |
| `contract_resume` | `<run:5>` | `status <run:5> --repo-dir <tmp>/sandbox/project` | `L1[contract_resume/5/status]` | `P1[contract_resume/5/status]` |
| `contract_resume` | `<run:5>` | `events <run:5>` | `L1[contract_resume/5/events]` | `P1[contract_resume/5/events]` |
| `contract_run` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_run/1/status]` | `P1[contract_run/1/status]` |
| `contract_run` | `<run:1>` | `events <run:1>` | `L1[contract_run/1/events]` | `P1[contract_run/1/events]` |
| `contract_run` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[contract_run/2/status]` | `P1[contract_run/2/status]` |
| `contract_run` | `<run:2>` | `events <run:2>` | `L1[contract_run/2/events]` | `P1[contract_run/2/events]` |
| `contract_run` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[contract_run/listing]` | `P1[contract_run/listing]` |
| `contract_runs` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_runs/1/status]` | `P1[contract_runs/1/status]` |
| `contract_runs` | `<run:1>` | `events <run:1>` | `L1[contract_runs/1/events]` | `P1[contract_runs/1/events]` |
| `contract_runs` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/second` | `L1[contract_runs/2/status]` | `P1[contract_runs/2/status]` |
| `contract_runs` | `<run:2>` | `events <run:2>` | `L1[contract_runs/2/events]` | `P1[contract_runs/2/events]` |
| `contract_runs` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[contract_runs/listing]` | `P1[contract_runs/listing]` |
| `contract_status` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_status/1/status]` | `P1[contract_status/1/status]` |
| `contract_status` | `<run:1>` | `events <run:1>` | `L1[contract_status/1/events]` | `P1[contract_status/1/events]` |
| `contract_status` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/second` | `L1[contract_status/2/status]` | `P1[contract_status/2/status]` |
| `contract_status` | `<run:2>` | `events <run:2>` | `L1[contract_status/2/events]` | `P1[contract_status/2/events]` |
| `contract_status` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[contract_status/listing]` | `P1[contract_status/listing]` |
| `contract_watch` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[contract_watch/1/status]` | `P1[contract_watch/1/status]` |
| `contract_watch` | `<run:1>` | `events <run:1>` | `L1[contract_watch/1/events]` | `P1[contract_watch/1/events]` |
| `contract_watch` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[contract_watch/listing]` | `P1[contract_watch/listing]` |
| `detached_board` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[detached_board/1/status]` | `P1[detached_board/1/status]` |
| `detached_board` | `<run:1>` | `events <run:1>` | `L1[detached_board/1/events]` | `P1[detached_board/1/events]` |
| `detached_board` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[detached_board/listing]` | `P1[detached_board/listing]` |
| `detached_board_pause_resume` | `<run:1>` | `events <run:1>` | `L1[detached_board_pause_resume/1/events]` | `P1[detached_board_pause_resume/1/events]` |
| `detached_board_pause_resume` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[detached_board_pause_resume/2/status]` | `P1[detached_board_pause_resume/2/status]` |
| `detached_board_pause_resume` | `<run:2>` | `events <run:2>` | `L1[detached_board_pause_resume/2/events]` | `P1[detached_board_pause_resume/2/events]` |
| `detached_milestone` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[detached_milestone/1/status]` | `P1[detached_milestone/1/status]` |
| `detached_milestone` | `<run:1>` | `events <run:1>` | `L1[detached_milestone/1/events]` | `P1[detached_milestone/1/events]` |
| `detached_milestone` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[detached_milestone/listing]` | `P1[detached_milestone/listing]` |
| `detached_milestone_pause_resume` | `<run:1>` | `events <run:1>` | `L1[detached_milestone_pause_resume/1/events]` | `P1[detached_milestone_pause_resume/1/events]` |
| `detached_milestone_pause_resume` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[detached_milestone_pause_resume/listing]` | `P1[detached_milestone_pause_resume/listing]` |
| `feed_cursor_above_head` | `<run:4>` | `status <run:4> --repo-dir <tmp>/sandbox/project` | `L1[feed_cursor_above_head/4/status]` | `P1[feed_cursor_above_head/4/status]` |
| `feed_cursor_above_head` | `<run:4>` | `events <run:4>` | `L1[feed_cursor_above_head/4/events]` | `P1[feed_cursor_above_head/4/events]` |
| `feed_cursor_above_head` | — | `runs --all-projects` | `L1[feed_cursor_above_head/listing]` | `P1[feed_cursor_above_head/listing]` |
| `feed_cursor_at_head` | `<run:4>` | `status <run:4> --repo-dir <tmp>/sandbox/project` | `L1[feed_cursor_at_head/4/status]` | `P1[feed_cursor_at_head/4/status]` |
| `feed_cursor_at_head` | `<run:4>` | `events <run:4>` | `L1[feed_cursor_at_head/4/events]` | `P1[feed_cursor_at_head/4/events]` |
| `feed_cursor_at_head` | — | `runs --all-projects` | `L1[feed_cursor_at_head/listing]` | `P1[feed_cursor_at_head/listing]` |
| `feed_from_now` | `<run:5>` | `status <run:5> --repo-dir <tmp>/sandbox/project` | `L1[feed_from_now/5/status]` | `P1[feed_from_now/5/status]` |
| `feed_from_now` | `<run:5>` | `events <run:5>` | `L1[feed_from_now/5/events]` | `P1[feed_from_now/5/events]` |
| `feed_from_now` | — | `runs --all-projects` | `L1[feed_from_now/listing]` | `P1[feed_from_now/listing]` |
| `feed_refusals` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[feed_refusals/1/status]` | `P1[feed_refusals/1/status]` |
| `feed_refusals` | `<run:1>` | `events <run:1>` | `L1[feed_refusals/1/events]` | `P1[feed_refusals/1/events]` |
| `feed_refusals` | — | `runs --all-projects` | `L1[feed_refusals/listing]` | `P1[feed_refusals/listing]` |
| `feed_since_seq_resume` | `<run:7>` | `status <run:7> --repo-dir <tmp>/sandbox/project` | `L1[feed_since_seq_resume/7/status]` | `P1[feed_since_seq_resume/7/status]` |
| `feed_since_seq_resume` | `<run:7>` | `events <run:7>` | `L1[feed_since_seq_resume/7/events]` | `P1[feed_since_seq_resume/7/events]` |
| `feed_since_seq_resume` | — | `runs --all-projects` | `L1[feed_since_seq_resume/listing]` | `P1[feed_since_seq_resume/listing]` |
| `feed_snapshot_race` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[feed_snapshot_race/2/status]` | `P1[feed_snapshot_race/2/status]` |
| `feed_snapshot_race` | `<run:2>` | `events <run:2>` | `L1[feed_snapshot_race/2/events]` | `P1[feed_snapshot_race/2/events]` |
| `feed_snapshot_race` | — | `runs --all-projects` | `L1[feed_snapshot_race/listing]` | `P1[feed_snapshot_race/listing]` |
| `integrate_clean` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[integrate_clean/1/status]` | `P1[integrate_clean/1/status]` |
| `integrate_clean` | `<run:1>` | `events <run:1>` | `L1[integrate_clean/1/events]` | `P1[integrate_clean/1/events]` |
| `integrate_clean` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[integrate_clean/listing]` | `P1[integrate_clean/listing]` |
| `integrate_conflict_resolved` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[integrate_conflict_resolved/1/status]` | `P1[integrate_conflict_resolved/1/status]` |
| `integrate_conflict_resolved` | `<run:1>` | `events <run:1>` | `L1[integrate_conflict_resolved/1/events]` | `P1[integrate_conflict_resolved/1/events]` |
| `integrate_conflict_resolved` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[integrate_conflict_resolved/listing]` | `P1[integrate_conflict_resolved/listing]` |
| `integrate_red_suite` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[integrate_red_suite/1/status]` | `P1[integrate_red_suite/1/status]` |
| `integrate_red_suite` | `<run:1>` | `events <run:1>` | `L1[integrate_red_suite/1/events]` | `P1[integrate_red_suite/1/events]` |
| `integrate_red_suite` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[integrate_red_suite/listing]` | `P1[integrate_red_suite/listing]` |
| `live_cancel_relaunch` | `<run:1>` | `events <run:1>` | `L1[live_cancel_relaunch/1/events]` | `P1[live_cancel_relaunch/1/events]` |
| `live_cancel_relaunch` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[live_cancel_relaunch/2/status]` | `P1[live_cancel_relaunch/2/status]` |
| `live_cancel_relaunch` | `<run:2>` | `events <run:2>` | `L1[live_cancel_relaunch/2/events]` | `P1[live_cancel_relaunch/2/events]` |
| `live_pause_resume` | `<run:1>` | `events <run:1>` | `L1[live_pause_resume/1/events]` | `P1[live_pause_resume/1/events]` |
| `live_pause_resume` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[live_pause_resume/listing]` | `P1[live_pause_resume/listing]` |
| `live_reset_relaunch` | `<run:1>` | `events <run:1>` | `L1[live_reset_relaunch/1/events]` | `P1[live_reset_relaunch/1/events]` |
| `live_reset_relaunch` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[live_reset_relaunch/2/status]` | `P1[live_reset_relaunch/2/status]` |
| `live_reset_relaunch` | `<run:2>` | `events <run:2>` | `L1[live_reset_relaunch/2/events]` | `P1[live_reset_relaunch/2/events]` |
| `milestone_card_killed_in_plan` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[milestone_card_killed_in_plan/1/status]` | `P1[milestone_card_killed_in_plan/1/status]` |
| `milestone_card_killed_in_plan` | `<run:1>` | `events <run:1>` | `L1[milestone_card_killed_in_plan/1/events]` | `P1[milestone_card_killed_in_plan/1/events]` |
| `milestone_card_killed_in_plan` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[milestone_card_killed_in_plan/listing]` | `P1[milestone_card_killed_in_plan/listing]` |
| `milestone_parked_continues` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[milestone_parked_continues/1/status]` | `P1[milestone_parked_continues/1/status]` |
| `milestone_parked_continues` | `<run:1>` | `events <run:1>` | `L1[milestone_parked_continues/1/events]` | `P1[milestone_parked_continues/1/events]` |
| `milestone_parked_continues` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[milestone_parked_continues/2/status]` | `P1[milestone_parked_continues/2/status]` |
| `milestone_parked_continues` | `<run:2>` | `events <run:2>` | `L1[milestone_parked_continues/2/events]` | `P1[milestone_parked_continues/2/events]` |
| `milestone_review_fail_relaunch` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[milestone_review_fail_relaunch/1/status]` | `P1[milestone_review_fail_relaunch/1/status]` |
| `milestone_review_fail_relaunch` | `<run:1>` | `events <run:1>` | `L1[milestone_review_fail_relaunch/1/events]` | `P1[milestone_review_fail_relaunch/1/events]` |
| `milestone_review_fail_relaunch` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[milestone_review_fail_relaunch/2/status]` | `P1[milestone_review_fail_relaunch/2/status]` |
| `milestone_review_fail_relaunch` | `<run:2>` | `events <run:2>` | `L1[milestone_review_fail_relaunch/2/events]` | `P1[milestone_review_fail_relaunch/2/events]` |
| `milestone_review_fail_relaunch` | `<run:3>` | `status <run:3> --repo-dir <tmp>/sandbox/project` | `L1[milestone_review_fail_relaunch/3/status]` | `P1[milestone_review_fail_relaunch/3/status]` |
| `milestone_review_fail_relaunch` | `<run:3>` | `events <run:3>` | `L1[milestone_review_fail_relaunch/3/events]` | `P1[milestone_review_fail_relaunch/3/events]` |
| `milestone_review_fail_relaunch` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[milestone_review_fail_relaunch/listing]` | `P1[milestone_review_fail_relaunch/listing]` |
| `multi_claimed_card_refused` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[multi_claimed_card_refused/1/status]` | `P1[multi_claimed_card_refused/1/status]` |
| `multi_claimed_card_refused` | `<run:1>` | `events <run:1>` | `L1[multi_claimed_card_refused/1/events]` | `P1[multi_claimed_card_refused/1/events]` |
| `multi_claimed_card_refused` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[multi_claimed_card_refused/listing]` | `P1[multi_claimed_card_refused/listing]` |
| `multi_prefix_in_use_refused` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[multi_prefix_in_use_refused/1/status]` | `P1[multi_prefix_in_use_refused/1/status]` |
| `multi_prefix_in_use_refused` | `<run:1>` | `events <run:1>` | `L1[multi_prefix_in_use_refused/1/events]` | `P1[multi_prefix_in_use_refused/1/events]` |
| `multi_prefix_in_use_refused` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[multi_prefix_in_use_refused/listing]` | `P1[multi_prefix_in_use_refused/listing]` |
| `multi_resume_takes_over` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[multi_resume_takes_over/1/status]` | `P1[multi_resume_takes_over/1/status]` |
| `multi_resume_takes_over` | `<run:1>` | `events <run:1>` | `L1[multi_resume_takes_over/1/events]` | `P1[multi_resume_takes_over/1/events]` |
| `multi_resume_takes_over` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[multi_resume_takes_over/listing]` | `P1[multi_resume_takes_over/listing]` |
| `multi_two_prefixes` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[multi_two_prefixes/1/status]` | `P1[multi_two_prefixes/1/status]` |
| `multi_two_prefixes` | `<run:1>` | `events <run:1>` | `L1[multi_two_prefixes/1/events]` | `P1[multi_two_prefixes/1/events]` |
| `multi_two_prefixes` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[multi_two_prefixes/2/status]` | `P1[multi_two_prefixes/2/status]` |
| `multi_two_prefixes` | `<run:2>` | `events <run:2>` | `L1[multi_two_prefixes/2/events]` | `P1[multi_two_prefixes/2/events]` |
| `one_card_run` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[one_card_run/1/status]` | `P1[one_card_run/1/status]` |
| `one_card_run` | `<run:1>` | `events <run:1>` | `L1[one_card_run/1/events]` | `P1[one_card_run/1/events]` |
| `one_card_run` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[one_card_run/runs]` | `P1[one_card_run/runs]` |
| `one_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project` | `L1[one_card_run/logs/0]` | `P1[one_card_run/logs/0]` |
| `one_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 1` | `L1[one_card_run/logs/2]` | `P1[one_card_run/logs/2]` |
| `one_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 1` | `L1[one_card_run/logs/5]` | `P1[one_card_run/logs/5]` |
| `one_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 1` | `L1[one_card_run/logs/6]` | `P1[one_card_run/logs/6]` |
| `one_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase plan --attempt 1` | `L1[one_card_run/logs/7]` | `P1[one_card_run/logs/7]` |
| `one_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_plan --attempt 1` | `L1[one_card_run/logs/8]` | `P1[one_card_run/logs/8]` |
| `one_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase implement --attempt 1` | `L1[one_card_run/logs/11]` | `P1[one_card_run/logs/11]` |
| `one_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase review --attempt 1` | `L1[one_card_run/logs/12]` | `P1[one_card_run/logs/12]` |
| `one_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase verify` | `L1[one_card_run/logs/13]` | `P1[one_card_run/logs/13]` |
| `parallel_one_lane` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[parallel_one_lane/1/status]` | `P1[parallel_one_lane/1/status]` |
| `parallel_one_lane` | `<run:1>` | `events <run:1>` | `L1[parallel_one_lane/1/events]` | `P1[parallel_one_lane/1/events]` |
| `parallel_one_lane` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[parallel_one_lane/listing]` | `P1[parallel_one_lane/listing]` |
| `parallel_relaunch_after_escalation` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[parallel_relaunch_after_escalation/1/status]` | `P1[parallel_relaunch_after_escalation/1/status]` |
| `parallel_relaunch_after_escalation` | `<run:1>` | `events <run:1>` | `L1[parallel_relaunch_after_escalation/1/events]` | `P1[parallel_relaunch_after_escalation/1/events]` |
| `parallel_relaunch_after_escalation` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[parallel_relaunch_after_escalation/2/status]` | `P1[parallel_relaunch_after_escalation/2/status]` |
| `parallel_relaunch_after_escalation` | `<run:2>` | `events <run:2>` | `L1[parallel_relaunch_after_escalation/2/events]` | `P1[parallel_relaunch_after_escalation/2/events]` |
| `parallel_two_lanes` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[parallel_two_lanes/1/status]` | `P1[parallel_two_lanes/1/status]` |
| `parallel_two_lanes` | `<run:1>` | `events <run:1>` | `L1[parallel_two_lanes/1/events]` | `P1[parallel_two_lanes/1/events]` |
| `parallel_two_lanes` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[parallel_two_lanes/listing]` | `P1[parallel_two_lanes/listing]` |
| `resume_killed_milestone` | `<run:1>` | `events <run:1>` | `L1[resume_killed_milestone/1/events]` | `P1[resume_killed_milestone/1/events]` |
| `resume_killed_milestone` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[resume_killed_milestone/listing]` | `P1[resume_killed_milestone/listing]` |
| `signals_bwrap_detached` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[signals_bwrap_detached/1/status]` | `P1[signals_bwrap_detached/1/status]` |
| `signals_bwrap_detached` | `<run:1>` | `events <run:1>` | `L1[signals_bwrap_detached/1/events]` | `P1[signals_bwrap_detached/1/events]` |
| `signals_bwrap_detached` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[signals_bwrap_detached/listing]` | `P1[signals_bwrap_detached/listing]` |
| `signals_bwrap_foreground` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[signals_bwrap_foreground/1/status]` | `P1[signals_bwrap_foreground/1/status]` |
| `signals_bwrap_foreground` | `<run:1>` | `events <run:1>` | `L1[signals_bwrap_foreground/1/events]` | `P1[signals_bwrap_foreground/1/events]` |
| `signals_bwrap_foreground` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[signals_bwrap_foreground/listing]` | `P1[signals_bwrap_foreground/listing]` |
| `signals_unisolated_detached` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[signals_unisolated_detached/1/status]` | `P1[signals_unisolated_detached/1/status]` |
| `signals_unisolated_detached` | `<run:1>` | `events <run:1>` | `L1[signals_unisolated_detached/1/events]` | `P1[signals_unisolated_detached/1/events]` |
| `signals_unisolated_detached` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[signals_unisolated_detached/listing]` | `P1[signals_unisolated_detached/listing]` |
| `store_busy_exit_3` | `<run:1>` | `events <run:1>` | `L1[store_busy_exit_3/1/events]` | `P1[store_busy_exit_3/1/events]` |
| `store_two_processes_in_order` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[store_two_processes_in_order/1/status]` | `P1[store_two_processes_in_order/1/status]` |
| `store_two_processes_in_order` | `<run:1>` | `events <run:1>` | `L1[store_two_processes_in_order/1/events]` | `P1[store_two_processes_in_order/1/events]` |
| `store_two_processes_in_order` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[store_two_processes_in_order/2/status]` | `P1[store_two_processes_in_order/2/status]` |
| `store_two_processes_in_order` | `<run:2>` | `events <run:2>` | `L1[store_two_processes_in_order/2/events]` | `P1[store_two_processes_in_order/2/events]` |
| `story_detached_pause_resume` | `<run:1>` | `events <run:1>` | `L1[story_detached_pause_resume/1/events]` | `P1[story_detached_pause_resume/1/events]` |
| `story_detached_pause_resume` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[story_detached_pause_resume/listing]` | `P1[story_detached_pause_resume/listing]` |
| `story_two_in_sequence` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[story_two_in_sequence/1/status]` | `P1[story_two_in_sequence/1/status]` |
| `story_two_in_sequence` | `<run:1>` | `events <run:1>` | `L1[story_two_in_sequence/1/events]` | `P1[story_two_in_sequence/1/events]` |
| `story_two_in_sequence` | `<run:2>` | `status <run:2> --repo-dir <tmp>/sandbox/project` | `L1[story_two_in_sequence/2/status]` | `P1[story_two_in_sequence/2/status]` |
| `story_two_in_sequence` | `<run:2>` | `events <run:2>` | `L1[story_two_in_sequence/2/events]` | `P1[story_two_in_sequence/2/events]` |
| `story_two_in_sequence` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[story_two_in_sequence/listing]` | `P1[story_two_in_sequence/listing]` |
| `timeout_killed_and_resumed` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[timeout_killed_and_resumed/1/status]` | `P1[timeout_killed_and_resumed/1/status]` |
| `timeout_killed_and_resumed` | `<run:1>` | `events <run:1>` | `L1[timeout_killed_and_resumed/1/events]` | `P1[timeout_killed_and_resumed/1/events]` |
| `timeout_killed_and_resumed` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[timeout_killed_and_resumed/listing]` | `P1[timeout_killed_and_resumed/listing]` |
| `wiring_card_run` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[wiring_card_run/1/status]` | `P1[wiring_card_run/1/status]` |
| `wiring_card_run` | `<run:1>` | `events <run:1>` | `L1[wiring_card_run/1/events]` | `P1[wiring_card_run/1/events]` |
| `wiring_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project` | `L1[wiring_card_run/logs/0]` | `P1[wiring_card_run/logs/0]` |
| `wiring_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 1` | `L1[wiring_card_run/logs/2]` | `P1[wiring_card_run/logs/2]` |
| `wiring_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 1` | `L1[wiring_card_run/logs/5]` | `P1[wiring_card_run/logs/5]` |
| `wiring_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 1` | `L1[wiring_card_run/logs/6]` | `P1[wiring_card_run/logs/6]` |
| `wiring_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase plan --attempt 1` | `L1[wiring_card_run/logs/7]` | `P1[wiring_card_run/logs/7]` |
| `wiring_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_plan --attempt 1` | `L1[wiring_card_run/logs/8]` | `P1[wiring_card_run/logs/8]` |
| `wiring_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase implement --attempt 1` | `L1[wiring_card_run/logs/11]` | `P1[wiring_card_run/logs/11]` |
| `wiring_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase review --attempt 1` | `L1[wiring_card_run/logs/12]` | `P1[wiring_card_run/logs/12]` |
| `wiring_card_run` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase verify` | `L1[wiring_card_run/logs/13]` | `P1[wiring_card_run/logs/13]` |
| `wiring_card_run` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[wiring_card_run/listing]` | `P1[wiring_card_run/listing]` |
| `wiring_critic_both_once` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_both_once/1/status]` | `P1[wiring_critic_both_once/1/status]` |
| `wiring_critic_both_once` | `<run:1>` | `events <run:1>` | `L1[wiring_critic_both_once/1/events]` | `P1[wiring_critic_both_once/1/events]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_both_once/logs/0]` | `P1[wiring_critic_both_once/logs/0]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 1` | `L1[wiring_critic_both_once/logs/2]` | `P1[wiring_critic_both_once/logs/2]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 1` | `L1[wiring_critic_both_once/logs/5]` | `P1[wiring_critic_both_once/logs/5]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 2` | `L1[wiring_critic_both_once/logs/6]` | `P1[wiring_critic_both_once/logs/6]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 1` | `L1[wiring_critic_both_once/logs/7]` | `P1[wiring_critic_both_once/logs/7]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 2` | `L1[wiring_critic_both_once/logs/8]` | `P1[wiring_critic_both_once/logs/8]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase plan --attempt 1` | `L1[wiring_critic_both_once/logs/9]` | `P1[wiring_critic_both_once/logs/9]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase plan --attempt 2` | `L1[wiring_critic_both_once/logs/10]` | `P1[wiring_critic_both_once/logs/10]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_plan --attempt 1` | `L1[wiring_critic_both_once/logs/11]` | `P1[wiring_critic_both_once/logs/11]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_plan --attempt 2` | `L1[wiring_critic_both_once/logs/12]` | `P1[wiring_critic_both_once/logs/12]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase implement --attempt 1` | `L1[wiring_critic_both_once/logs/15]` | `P1[wiring_critic_both_once/logs/15]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase review --attempt 1` | `L1[wiring_critic_both_once/logs/16]` | `P1[wiring_critic_both_once/logs/16]` |
| `wiring_critic_both_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase verify` | `L1[wiring_critic_both_once/logs/17]` | `P1[wiring_critic_both_once/logs/17]` |
| `wiring_critic_both_once` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_both_once/listing]` | `P1[wiring_critic_both_once/listing]` |
| `wiring_critic_plan_once` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_plan_once/1/status]` | `P1[wiring_critic_plan_once/1/status]` |
| `wiring_critic_plan_once` | `<run:1>` | `events <run:1>` | `L1[wiring_critic_plan_once/1/events]` | `P1[wiring_critic_plan_once/1/events]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_plan_once/logs/0]` | `P1[wiring_critic_plan_once/logs/0]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 1` | `L1[wiring_critic_plan_once/logs/2]` | `P1[wiring_critic_plan_once/logs/2]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 1` | `L1[wiring_critic_plan_once/logs/5]` | `P1[wiring_critic_plan_once/logs/5]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 1` | `L1[wiring_critic_plan_once/logs/6]` | `P1[wiring_critic_plan_once/logs/6]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase plan --attempt 1` | `L1[wiring_critic_plan_once/logs/7]` | `P1[wiring_critic_plan_once/logs/7]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase plan --attempt 2` | `L1[wiring_critic_plan_once/logs/8]` | `P1[wiring_critic_plan_once/logs/8]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_plan --attempt 1` | `L1[wiring_critic_plan_once/logs/9]` | `P1[wiring_critic_plan_once/logs/9]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_plan --attempt 2` | `L1[wiring_critic_plan_once/logs/10]` | `P1[wiring_critic_plan_once/logs/10]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase implement --attempt 1` | `L1[wiring_critic_plan_once/logs/13]` | `P1[wiring_critic_plan_once/logs/13]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase review --attempt 1` | `L1[wiring_critic_plan_once/logs/14]` | `P1[wiring_critic_plan_once/logs/14]` |
| `wiring_critic_plan_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase verify` | `L1[wiring_critic_plan_once/logs/15]` | `P1[wiring_critic_plan_once/logs/15]` |
| `wiring_critic_plan_once` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_plan_once/listing]` | `P1[wiring_critic_plan_once/listing]` |
| `wiring_critic_spec_once` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_spec_once/1/status]` | `P1[wiring_critic_spec_once/1/status]` |
| `wiring_critic_spec_once` | `<run:1>` | `events <run:1>` | `L1[wiring_critic_spec_once/1/events]` | `P1[wiring_critic_spec_once/1/events]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_spec_once/logs/0]` | `P1[wiring_critic_spec_once/logs/0]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 1` | `L1[wiring_critic_spec_once/logs/2]` | `P1[wiring_critic_spec_once/logs/2]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 1` | `L1[wiring_critic_spec_once/logs/5]` | `P1[wiring_critic_spec_once/logs/5]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 2` | `L1[wiring_critic_spec_once/logs/6]` | `P1[wiring_critic_spec_once/logs/6]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 1` | `L1[wiring_critic_spec_once/logs/7]` | `P1[wiring_critic_spec_once/logs/7]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 2` | `L1[wiring_critic_spec_once/logs/8]` | `P1[wiring_critic_spec_once/logs/8]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase plan --attempt 1` | `L1[wiring_critic_spec_once/logs/9]` | `P1[wiring_critic_spec_once/logs/9]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_plan --attempt 1` | `L1[wiring_critic_spec_once/logs/10]` | `P1[wiring_critic_spec_once/logs/10]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase implement --attempt 1` | `L1[wiring_critic_spec_once/logs/13]` | `P1[wiring_critic_spec_once/logs/13]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase review --attempt 1` | `L1[wiring_critic_spec_once/logs/14]` | `P1[wiring_critic_spec_once/logs/14]` |
| `wiring_critic_spec_once` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase verify` | `L1[wiring_critic_spec_once/logs/15]` | `P1[wiring_critic_spec_once/logs/15]` |
| `wiring_critic_spec_once` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_spec_once/listing]` | `P1[wiring_critic_spec_once/listing]` |
| `wiring_critic_spec_twice` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_spec_twice/1/status]` | `P1[wiring_critic_spec_twice/1/status]` |
| `wiring_critic_spec_twice` | `<run:1>` | `events <run:1>` | `L1[wiring_critic_spec_twice/1/events]` | `P1[wiring_critic_spec_twice/1/events]` |
| `wiring_critic_spec_twice` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_spec_twice/logs/0]` | `P1[wiring_critic_spec_twice/logs/0]` |
| `wiring_critic_spec_twice` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 1` | `L1[wiring_critic_spec_twice/logs/2]` | `P1[wiring_critic_spec_twice/logs/2]` |
| `wiring_critic_spec_twice` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 1` | `L1[wiring_critic_spec_twice/logs/5]` | `P1[wiring_critic_spec_twice/logs/5]` |
| `wiring_critic_spec_twice` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 2` | `L1[wiring_critic_spec_twice/logs/6]` | `P1[wiring_critic_spec_twice/logs/6]` |
| `wiring_critic_spec_twice` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 1` | `L1[wiring_critic_spec_twice/logs/7]` | `P1[wiring_critic_spec_twice/logs/7]` |
| `wiring_critic_spec_twice` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 2` | `L1[wiring_critic_spec_twice/logs/8]` | `P1[wiring_critic_spec_twice/logs/8]` |
| `wiring_critic_spec_twice` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[wiring_critic_spec_twice/listing]` | `P1[wiring_critic_spec_twice/listing]` |
| `wiring_ignored_documents` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[wiring_ignored_documents/1/status]` | `P1[wiring_ignored_documents/1/status]` |
| `wiring_ignored_documents` | `<run:1>` | `events <run:1>` | `L1[wiring_ignored_documents/1/events]` | `P1[wiring_ignored_documents/1/events]` |
| `wiring_ignored_documents` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project` | `L1[wiring_ignored_documents/logs/0]` | `P1[wiring_ignored_documents/logs/0]` |
| `wiring_ignored_documents` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 1` | `L1[wiring_ignored_documents/logs/2]` | `P1[wiring_ignored_documents/logs/2]` |
| `wiring_ignored_documents` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 1` | `L1[wiring_ignored_documents/logs/5]` | `P1[wiring_ignored_documents/logs/5]` |
| `wiring_ignored_documents` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 1` | `L1[wiring_ignored_documents/logs/6]` | `P1[wiring_ignored_documents/logs/6]` |
| `wiring_ignored_documents` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase plan --attempt 1` | `L1[wiring_ignored_documents/logs/7]` | `P1[wiring_ignored_documents/logs/7]` |
| `wiring_ignored_documents` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_plan --attempt 1` | `L1[wiring_ignored_documents/logs/8]` | `P1[wiring_ignored_documents/logs/8]` |
| `wiring_ignored_documents` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase implement --attempt 1` | `L1[wiring_ignored_documents/logs/11]` | `P1[wiring_ignored_documents/logs/11]` |
| `wiring_ignored_documents` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase review --attempt 1` | `L1[wiring_ignored_documents/logs/12]` | `P1[wiring_ignored_documents/logs/12]` |
| `wiring_ignored_documents` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase verify` | `L1[wiring_ignored_documents/logs/13]` | `P1[wiring_ignored_documents/logs/13]` |
| `wiring_ignored_documents` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[wiring_ignored_documents/listing]` | `P1[wiring_ignored_documents/listing]` |
| `wiring_usage_limit_far` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[wiring_usage_limit_far/1/status]` | `P1[wiring_usage_limit_far/1/status]` |
| `wiring_usage_limit_far` | `<run:1>` | `events <run:1>` | `L1[wiring_usage_limit_far/1/events]` | `P1[wiring_usage_limit_far/1/events]` |
| `wiring_usage_limit_far` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project` | `L1[wiring_usage_limit_far/logs/0]` | `P1[wiring_usage_limit_far/logs/0]` |
| `wiring_usage_limit_far` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 1` | `L1[wiring_usage_limit_far/logs/2]` | `P1[wiring_usage_limit_far/logs/2]` |
| `wiring_usage_limit_far` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[wiring_usage_limit_far/listing]` | `P1[wiring_usage_limit_far/listing]` |
| `wiring_usage_limit_waited` | `<run:1>` | `status <run:1> --repo-dir <tmp>/sandbox/project` | `L1[wiring_usage_limit_waited/1/status]` | `P1[wiring_usage_limit_waited/1/status]` |
| `wiring_usage_limit_waited` | `<run:1>` | `events <run:1>` | `L1[wiring_usage_limit_waited/1/events]` | `P1[wiring_usage_limit_waited/1/events]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project` | `L1[wiring_usage_limit_waited/logs/0]` | `P1[wiring_usage_limit_waited/logs/0]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 1` | `L1[wiring_usage_limit_waited/logs/2]` | `P1[wiring_usage_limit_waited/logs/2]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase explore --attempt 2` | `L1[wiring_usage_limit_waited/logs/3]` | `P1[wiring_usage_limit_waited/logs/3]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase spec --attempt 1` | `L1[wiring_usage_limit_waited/logs/6]` | `P1[wiring_usage_limit_waited/logs/6]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_spec --attempt 1` | `L1[wiring_usage_limit_waited/logs/7]` | `P1[wiring_usage_limit_waited/logs/7]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase plan --attempt 1` | `L1[wiring_usage_limit_waited/logs/8]` | `P1[wiring_usage_limit_waited/logs/8]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase validate_plan --attempt 1` | `L1[wiring_usage_limit_waited/logs/9]` | `P1[wiring_usage_limit_waited/logs/9]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase implement --attempt 1` | `L1[wiring_usage_limit_waited/logs/12]` | `P1[wiring_usage_limit_waited/logs/12]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase review --attempt 1` | `L1[wiring_usage_limit_waited/logs/13]` | `P1[wiring_usage_limit_waited/logs/13]` |
| `wiring_usage_limit_waited` | `<run:1>` | `logs <run:1> <uuid:3> --repo-dir <tmp>/sandbox/project --phase verify` | `L1[wiring_usage_limit_waited/logs/14]` | `P1[wiring_usage_limit_waited/logs/14]` |
| `wiring_usage_limit_waited` | — | `runs --repo-dir <tmp>/sandbox/project` | `L1[wiring_usage_limit_waited/listing]` | `P1[wiring_usage_limit_waited/listing]` |

## Not proved

| recording | read | reason |
|---|---|---|
| `board_escalated_blocks_dependent` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `board_one_slot` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `board_two_blockers_refused` | every read | no run was recorded: the run was refused, or the scenario ran no run; there are no events to load |
| `board_two_independent` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `contract_am` | every read | no run was recorded: the run was refused, or the scenario ran no run; there are no events to load |
| `contract_cancel` | `2/status` | the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time |
| `contract_cancel` | `3/status` | the control request row is not an event; a store rebuilt from the events holds none |
| `contract_cancel` | `4/status` | the control request row is not an event; a store rebuilt from the events holds none |
| `contract_cancel` | `listing` | the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time |
| `contract_pause` | `2/status` | the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time |
| `contract_pause` | `listing` | the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time |
| `contract_reset` | `3/status` | the control request row is not an event; a store rebuilt from the events holds none |
| `contract_resume` | `2/status` | the control request row is not an event; a store rebuilt from the events holds none |
| `contract_resume` | `3/status` | the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time |
| `contract_resume` | `listing` | the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time |
| `detached_board_pause_resume` | `1/status` | the control request row is not an event; a store rebuilt from the events holds none |
| `detached_board_pause_resume` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `detached_milestone_pause_resume` | `1/status` | the control request row is not an event; a store rebuilt from the events holds none |
| `feed_cursor_above_head` | `1/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_above_head` | `1/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_above_head` | `2/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_above_head` | `2/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_above_head` | `3/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_above_head` | `3/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_at_head` | `1/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_at_head` | `1/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_at_head` | `2/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_at_head` | `2/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_at_head` | `3/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_cursor_at_head` | `3/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_from_now` | `1/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_from_now` | `1/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_from_now` | `2/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_from_now` | `2/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_from_now` | `3/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_from_now` | `3/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_from_now` | `4/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_from_now` | `4/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_replaced_larger` | every read | the store was replaced during the scenario, so gseq repeats across runs; one store cannot hold both |
| `feed_replaced_smaller` | every read | the store was replaced during the scenario, so gseq repeats across runs; one store cannot hold both |
| `feed_since_seq_resume` | `1/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `1/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `2/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `2/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `3/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `3/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `4/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `4/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `5/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `5/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `6/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_since_seq_resume` | `6/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_snapshot_race` | `1/events` | read before the scenario's last event: a store holding every event answers with a later head |
| `feed_snapshot_race` | `1/status` | read before the scenario's last event: a store holding every event answers with a later head |
| `live_cancel_relaunch` | `1/status` | the control request row is not an event; a store rebuilt from the events holds none |
| `live_cancel_relaunch` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `live_pause_resume` | `1/status` | the control request row is not an event; a store rebuilt from the events holds none |
| `live_reset_relaunch` | `1/status` | the control request row is not an event; a store rebuilt from the events holds none |
| `live_reset_relaunch` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `milestone_parked_continues` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `multi_repo_dir_refused` | every read | no run was recorded: the run was refused, or the scenario ran no run; there are no events to load |
| `multi_two_prefixes` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `parallel_relaunch_after_escalation` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `resume_killed_milestone` | `1/status` | am's projection, written live across the resume, lists story <uuid:5> before <uuid:4>; the events give them in the order of their first event, <uuid:4> first, and a projection rebuilt from them keeps that order (Findings) |
| `store_busy_exit_3` | `1/status` | the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time |
| `store_busy_exit_3` | `listing` | the lease row is not an event; its heartbeat, pid and liveness were the recording host's at recording time |
| `store_two_processes_in_order` | `listing` | the lane form leaves every time unranked, so the newest-first order of the listing's runs cannot be rebuilt |
| `story_blocked_refused` | every read | no run was recorded: the run was refused, or the scenario ran no run; there are no events to load |
| `story_detached_pause_resume` | `1/status` | the control request row is not an event; a store rebuilt from the events holds none |

These classes are not reads in the sense of the spec (B1), so they have no `NOT_PROVED` entry:

- every `commands[]` entry: it ran mid-scenario against a store whose state at that moment the final events do not
  pin down; its argument and refusal variants are proved per command by `tests/acceptance/test_{status,runs,events,logs}.py`;
- the refusals: the 46 `logs` reads whose `exit_code` is 3 (`one_card_run` and the `wiring_*` recordings), proved by
  `tests/acceptance/test_logs.py`;
- `streams` (`watch --follow`) and `watch` commands, which belong to `watch`;
- the write-side commands (`run`, `resume`, `pause`, `cancel`, `reset`), which belong to milestone 5 (design §7 l. 175);
- `store_busy_exit_3`'s exit 3, which comes from a held write lock, not from events;
- `contract_backup`'s `backup` command, proved by card 03.2.5.7 (its final reads are driven here);
- each run's `final_status`, `board` and `git`, which are not read-command output (`board` and `git` belong to
  milestone 5).
