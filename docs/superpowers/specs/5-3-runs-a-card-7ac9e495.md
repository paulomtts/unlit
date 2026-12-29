# 5.3 runs: a card canceled while it was built keeps its work and says how to drop it

Card `7ac9e495`, plan key `live-board-3/lane-canceled`. About 170 changed lines, code and tests together.

## Goal

A card that a person cancels or archives while the run builds it ends with its run row `done`, its board status
still `canceled` (or `archived`), its place in the story's stack kept, and a comment that names its branch and how
to drop the work. A card whose story a person cancels or archives while the card is built gets a comment that says
so. Nothing else of the lane changes.

## Inherited constraints

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec`.

- `R-KEPT` (design line 216): a card canceled or archived while it was built stays `canceled`, stays a link of its
  story's stack, and gets one comment naming its branch and how to drop the work. The plan rule is built already;
  only the comment is new.
- `R-INHAND` (design line 213): a card in hand is never stopped, paused or restarted because the board changed.
- D7 (design lines 390-393): after a `done` drive the lane reads the card and its story once more and compares
  them with what it read before the drive. No watch, no shared state.
- Section 6.2, `S/lane_service.py` (design lines 555-558): card out of play gives the notice
  `card_canceled_while_running` and its comment; story out of play gives its comment; each after the done comment;
  a `BoardError` of the re-read is one warning and the card stays `done`.
- Section 7 (design lines 743, 751-752): notices are `warning` events with `code` and `text`, no new event kind.
  `card_canceled_while_running` has the extra keys `status` and `branch`. The story case has no notice, only the
  comment.
- Plan card 5.3 (plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, section `### Card 5.3`): order edited,
  canceled, story canceled; run row `done` in every case; add no rule against writing over `canceled`.
- Where the card text and the plan or design differ, the card text is right.

## Current state (HEAD 23000e9f)

- `LaneService._run_subtask` records `recorder.subtask_done(subtask.id, row.branch)`, then calls
  `_read_again(recorder, story_id, card, repo_dir)`, then answers `(done, *review)`. `run()` posts the comments in
  that order through `self._comments.post`, keeping each one's warnings.
- `_read_again` reads the card again and reads the story again but drops the story's answer. A `BoardError` of either
  read is the warning `could not read <card id> again after its walk: <message>` and answers `()`. When no field
  changed it answers `()` at once; otherwise it records `card_edited_while_running` and answers the review comment.
- Already built and not touched by this card:
  - `is_out_of_play(status)` in `unlit/modules/runs/application/logic/card_status.py`: true for `canceled` or
    `archived`, in any case.
  - `compose_canceled_while_running(*, run_id, card_id, status, branch)` (key event `canceled-while-running`) and
    `compose_story_canceled_while_running(*, run_id, card_id, story_id, branch)` (key event
    `story-canceled-while-running`) in `unlit/modules/runs/application/logic/in_hand_comments.py`.
  - The walk's `mark_done` phase writes through `RollupService.set_status`
    (`unlit/modules/workflow/application/services/rollup.py`), which never writes a card or ancestor whose status
    only a person sets (`merged`, `canceled`, `archived`). The lane's final mark repair skips every landed status
    (`logic/missing_marks.py`). So the board keeps `canceled` with no new rule.

## Required behavior

All of it is in `LaneService`, after a `done` drive has been recorded `done`. `escalated` and `stopped` drives read
nothing again, as today.

1. The card and its story's card are read again from the board, once each, as today. Both answers are kept.
2. A `BoardError` of either read: unchanged. One warning `could not read <card id> again after its walk: <message>`,
   no notice, no comment beyond the done comment, and the lane goes on.
3. The three checks are independent. A card can get any combination of them, and the comments come in this order:
   1. edited (unchanged): when the title or description changed, the `card_edited_while_running` notice and the
      review comment;
   2. canceled: when the card read again is out of play (`is_out_of_play(now.status)`), one `warning` notice
      recorded at the story and the card with the payload
      `{"code": "card_canceled_while_running", "text": <text>, "status": <now.status>, "branch": <branch>}`, and the
      comment `compose_canceled_while_running(run_id=<poster run id>, card_id=<card id>, status=<now.status>,
      branch=<branch>)`;
   3. story canceled: when the story read again is out of play, the comment
      `compose_story_canceled_while_running(run_id=<poster run id>, card_id=<card id>, story_id=<story id>,
      branch=<branch>)`, and no notice.
4. `<branch>` is the branch of the subtask's `started` row, the same branch the done comment names.
5. `<now.status>` is the status exactly as the board answers it, not changed in case.
6. `<text>` is `card <card id> went <status> while it was built: it was finished and its work is kept on branch
   <branch>`.
7. The done comment comes first, then the comments of step 3 in their order. Each comment's warnings are kept as
   today. A board refusal of one of them is one more warning, as for every comment.
8. The run row of the card is `done` in every case. The board status of a canceled or archived card stays as the
   person set it. The lane writes no status for it, and no rule for this is added.
9. The lane goes on with the next subtask as it does today. A subtask blocked by the canceled card is still driven,
   and its branch is cut from the canceled card's branch (the stack is kept).
10. The docstring of `LaneService.run` states the new contract: the canceled notice and comment, the story-canceled
    comment, their order after the review comment, that the card stays `done`, and that the run never writes over
    `canceled` or `archived`. Contract only, no history, no `#` comments.

### Error paths

- A board read fails after the walk: behavior 2. Nothing about cancel is said.
- A board refuses the canceled or story-canceled comment: the comment is queued (key as the composer gives it), one
  warning, the lane goes on, as for every other comment.
- The story is out of play but the card is not: no notice, only the story comment.

## Tests

All in `tests/modules/runs/application/services/test_lane_service.py`, the service tier: `LaneService` wired as
`bootstrap/` wires it on the `wired` sandbox (real board, real run store, real `git`), with only edges faked (the
agent through `playing`, the clock, the ids). This is the tier because the behavior is the lane reading the real
board after a real walk and posting through the real poster; a unit test of `_read_again` would fake the board it is
about. The change during the walk is made with `playing(w, calls={launch_at("s1", "implement"): ...})`, a person's
`unlit update` through the program, so nothing sleeps and nothing reads the wall clock. The board is `a_board()`
(milestone `M`, story `S`, subtasks `s1` and `s2`, `s2` blocked by `s1`).

New helpers (beside the 5.2 helpers): a constant `CANCELED = "card_canceled_while_running"`; changes that set `s1` or
`S` to a status with `marked(w, title, status)`; the expected notice payload; and the expected comment bodies built
with `compose_canceled_while_running` and `compose_story_canceled_while_running` (imported beside
`compose_edited_while_running`). The branch is read from the stored `s1` row (`subtasks_of(w, lane.plan)["s1"].branch`
or the run's rows), never written by hand.

1. `test_a_card_canceled_while_it_runs_stays_canceled_and_its_comment_names_the_branch`, parametrized over
   `canceled` and `archived`, plus one case where `s1` is first reworded and then canceled during the walk.
   - `lane.stored()["s1"] == "done"`;
   - `w.app.ports.runs.board.show(w.ids["s1"], repo_dir=w.repository).status` is the status set (the stop check of
     the card: if it shows `done`, stop and report);
   - `finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}`;
   - `notices(lane, CANCELED) == [<payload with status as set and the s1 branch>]`;
   - the `warning` events hold `(CANCELED, w.ids[S], w.ids["s1"])` once;
   - `posted(w)["s1"] == [done_comment(lane, "s1"), <canceled comment>]`; in the reworded case
     `[done_comment, review_comment, canceled comment]` (order edited, canceled);
   - `posted(w)["s2"] == [done_comment(lane, "s2")]`.
2. `test_the_card_after_a_canceled_one_is_still_stacked_on_it`: `s1` canceled during its walk.
   - `lane.stored()["s2"] == "done"`;
   - `holds(w, rows["s2"].branch, rows["s1"].branch)` (the `s2` branch holds every commit of `s1`), or the
     merge-base check of `test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip`;
   - the lane answers `rows["s2"].branch` as its tip;
   - the board still shows `s1` canceled after the lane ended.
3. `test_a_story_canceled_while_its_card_runs_is_said_on_the_card`, with two cases: only `S` canceled, and both `S`
   and `s1` canceled during the walk of `s1`.
   - only `S`: `posted(w)["s1"] == [done_comment(lane, "s1"), <story comment of s1>]`, `notices(lane, CANCELED) ==
     []`, `notices(lane, EDITED) == []`, `lane.stored()["s1"] == "done"`;
   - both: `posted(w)["s1"] == [done_comment, canceled comment, story comment]` (order canceled, story canceled) and
     exactly one `CANCELED` notice;
   - `s2` is driven too, because these lanes run without a watch. Its walk also ends with `S` out of play, so by
     rule 3 it gets the story comment after its done comment. The planner checks what the lane really does before
     asserting on `s2`. If the lane does anything other than rule 3 says, stop and report.

All existing tests stay untouched and green, in particular the 5.2 tests
`test_a_card_edited_while_it_runs_ends_done_and_is_flagged_for_review`, `test_an_untouched_card_gets_no_flag_and_no_notice`
and `test_a_board_that_cannot_be_read_after_the_walk_is_a_warning_and_the_card_stays_done` (the `BoardError` path).

Step commands: `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py`, `uv run ruff check`,
`uv run xarch check --strict`. The verify step runs the full gate.

## Files

- Modify `unlit/modules/runs/application/services/lane_service.py`: `_read_again` gets the started row's `branch`
  (passed from `_run_subtask` as `row.branch`), keeps the story read, collects the three checks in order without the
  early return, and records the canceled notice. New imports: `is_out_of_play`, `compose_canceled_while_running`,
  `compose_story_canceled_while_running`. Update the `run` docstring.
- Modify `tests/modules/runs/application/services/test_lane_service.py`: the helpers and the three tests above.

No file is created.

## Out of scope

- The plan that keeps a canceled card as a link of its story's stack in later plans: it is built.
- Stopping the other cards of a canceled story, and not merging its tip: that belongs to the watch and replan cards
  (`PlanWatchService`, `ReplanService`, story 4). Here a lane with no watch goes on as today.
- Any change to `RollupService`, `MarkRepairService`, `missing_marks`, `in_hand_comments.py` or `card_status.py`.
- Every file the card forbids (`runs/domain/models.py`, `runstore/domain/`, `recorded_work.py`, `built_tree.py`,
  `built_work.py`, `stack_links.py`, `left_out*.py`, `integration_service.py`, `live_board_service.py`,
  `board_*_service.py`, `milestone_preflight_service.py`, `architecture/`, `tests/architecture/`, `ruff.toml`,
  `tests/recordings/`, `tests/fakes/`).
- Nothing stored changes shape: no new field, event kind, status, command, option or exit code.

## Stop conditions

- The board shows the canceled card `done` after its walk.
- An existing test fails.
- The change passes 300 changed lines (`git diff -M --numstat`). The split would then be: the card-canceled notice and
  comment with tests 1 and 2, then the story-canceled comment with test 3.

## Notes for the planner (Review Focus candidates)

- Edited and canceled in one walk: the order is done, review, canceled (covered in test 1).
- Card and story both canceled: done, canceled, story canceled, one notice (covered in test 3).
- `archived` is treated like `canceled` and printed as the board gives it (covered in test 1).
- A refused canceled comment is queued after the done comment, one warning (behavior as for the review comment; a
  test like `test_a_review_comment_the_board_refuses_is_queued_after_the_done_comment` may be added if the budget
  allows).
- The canceled card's `blocked_by` edges and its branch stay; `s2` still stands on it (test 2).
- `xarch` guards: the two `record_notice` calls must not make four equal statements in two places; no private name
  imported across modules; no pass-through method.
