# 5.2 runs: a card edited while it was built is flagged for review: design

Card `69c24e18` (milestone live-board-3, story 5). Plan card 5.2 of
`docs/superpowers/plans/2026-12-28-live-board-3.md` (line 888 on branch `docs/live-board-3-spec`). Parent spec:
`docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the same branch, called **LB3** below. Neither file is in
this checkout's tree: read them with `git show docs/live-board-3-spec:<path>`. Where the card and the plan or LB3
differ, the card is right.

## 1. Goal

A card whose title or description a person changed while the run was building it still ends `done`, and the board
and the run store both say it needs review: one `warning` notice `card_edited_while_running`, and one review comment
on the card, posted after its done comment.

Two files change, nothing else:

- `unlit/modules/runs/application/services/lane_service.py` (`LaneService`, about 30 lines with the docstring);
- `tests/modules/runs/application/services/test_lane_service.py` (four new tests, two small helpers, one existing
  assertion strengthened: section 6).

## 2. Inherited constraints

- LB3 line 214, `R-EDITED`: a card whose title or description changed while it was built ends `done` and gets one
  review comment and one `warning` notice naming the fields.
- LB3 line 213, `R-INHAND`: a card in hand is never stopped, paused or restarted because the board changed. The walk
  itself is not touched by this card; only what happens after a `done` drive is recorded.
- LB3 D7, lines 390-393: after a `done` drive the lane reads the card and its story once more and compares them with
  what it read before the drive; no watch and no shared state; a story run does the same.
- LB3 section 6.2, `S/lane_service.py`, lines 555-558: changed fields give the notice `card_edited_while_running` and
  the review comment, after the done comment; a `BoardError` of the re-read is one warning and the card stays `done`.
  The "card out of play" and "story out of play" branches of the same bullet are card 5.3's.
- LB3 section 7, lines 741-752, row `card_edited_while_running`: notices are `warning` events with `code` and `text`,
  this one with the extra key `fields`; no new event kind.
- LB3 section 8, line 762: `LaneService.run` contract: "a `done` card is read again".
- Plan "Rules for every card" (lines 45-86), `CLAUDE.md`, `AGENTS.md`: no `#` comments in `unlit/` or `tests/`;
  docstrings state the contract only; nothing stored changes shape (no field, table, column, event kind, run status,
  command, option, exit code); tests run real code wired as `bootstrap/` wires it, nothing added to `tests/fakes/`; no
  test sleeps or asserts on the wall clock; the three gates green on this card alone; at most about 300 changed lines.
- Card 5.1 (merged, `unlit/modules/runs/application/logic/in_hand_comments.py`): `changed_fields(before, after)`
  answers those of `("title", "description")`, in that order, that differ (`None` description as `""`);
  `compose_edited_while_running(*, run_id, card_id, fields, title, description)` builds the review comment, its key
  `<run_id>/<card_id>/edited:<digest of the text now>`. This card uses both as they are and changes neither.

## 3. Behaviour

All of it is inside `LaneService.run`, for each remaining subtask whose drive answers `done`.

### 3.1 The second read

1. The drive answers `done`; the lane records the subtask `done` (`recorder.subtask_done`) exactly as today.
2. Then, before the done comment is composed, the lane reads from `board`, with the same `repo_dir`, the subtask's
   card and then its story's card, once each (`board.show(subtask_id)`, `board.show(story_id)`).
3. It compares the card read now with the card it read before the drive, with `changed_fields(before, now)`. The
   story's card is read but not compared in this card (5.3 judges it).
4. The done comment is composed and posted as today, its warnings kept for every later outcome.
5. When the fields are not empty, see 3.2. Then the lane goes on to its next subtask, or to its end, as today.

An `escalated` drive and a `stopped` drive read nothing again: their paths raise before step 2, as today.

### 3.2 A card that changed

When `changed_fields` is not empty, in this order:

1. One notice, recorded at step 3 of 3.1 (before the done comment is posted):
   `records.record_notice("warning", payload, story_id=<story id>, card_id=<subtask id>)` with the payload
   ```
   {"code": "card_edited_while_running",
    "text": "card <subtask id> was edited while it was built: its <fields joined with ' and '> changed; it needs review",
    "fields": [<fields, in changed_fields order>]}
   ```
   (for example `its title and description changed`).
2. One comment, `compose_edited_while_running(run_id=<poster's run id>, card_id=<subtask id>, fields=<fields>,
   title=<card now>.title, description=<card now>.description)`, posted through the lane's poster (`comments.post`)
   immediately **after** the done comment, its warnings kept for every later outcome, exactly like the done
   comment's. A board refusal of it is one more warning, as for every comment.

The card's row stays `done`, the lane's outcome kind is unchanged, and the walk is not restarted.

When the fields are empty nothing is recorded or posted beyond what is done today.

### 3.3 A second read that fails

A `BoardError` from either read of 3.1 step 2 is caught there and becomes exactly one warning, kept for every later
outcome:

```
could not read <subtask id> again after its walk: <str(error)>
```

The card id in the text is always the subtask's, whichever of the two reads failed. Nothing is compared, no notice is
recorded, no review comment is posted; the done comment is still posted; the row stays `done`; the stop is not
triggered; the lane goes on to its next subtask. Only `BoardError` is caught: any other exception of the second read
takes the existing "any other `Exception`" path of `run`, unchanged.

### 3.4 With or without a watch

A lane given a `watch` and a lane given none behave the same in 3.1 to 3.3: the second read never asks the watch, so
a story run (no watch) flags its cards too, and the watch's `asked`/`taken` are not changed by it.

### 3.5 What the run itself writes

A run writes only a card's status and comments; neither is a field `changed_fields` compares, so the run's own
writes (`mark_in_progress`, `mark_done`, the mark repair, its comments) never flag a card.

### 3.6 Docstring of `run`

The sentence of `LaneService.run`'s docstring that begins "A `done` drive is recorded `done`" states, as contract:
after a `done` drive is recorded its card and its story's card are read from `board` once more; when the card's title
or description differs from the read before the drive, one `warning` notice `card_edited_while_running` (its `text`
and `fields`) is recorded at the card and the review comment is posted after the done comment, its warnings kept; a
`BoardError` of that read is one warning `could not read <card id> again after its walk: <message>`, the card staying
`done` and the lane going on; `escalated` and `stopped` drives read nothing again; with or without a `watch` alike.
The paragraph listing what the lane reads ("For each remaining subtask in order, its card and its story's card are
read") stays true and is not contradicted. No history, no milestone, no implementation.

## 4. Shape of the change (for the planner)

- `_run_subtask` answers the comments to post for a `done` drive, in order: `tuple[Comment, ...]`, the done comment
  first, then the review comment when there is one. `run` posts each, in order, through `self._comments.post`,
  adding each post's warnings to the recorder (the loop that today posts one `done`).
- The second read, the comparison, the notice and the `BoardError` warning live in one private helper of
  `LaneService` called from `_run_subtask` after `recorder.subtask_done`; it must not be a pass-through (guard
  `pass-through`) and must not repeat four statements of `_unless_stale` (guard `no-duplicates`).
- Imports: `changed_fields`, `compose_edited_while_running` from
  `unlit.modules.runs.application.logic.in_hand_comments`; `BoardError` from `unlit.modules.runs.domain.errors`
  (already the home of `BaseFailed`). No private name is imported (guard `private-imports`).
- No new file, no new public name, nothing in `domain/`, no change to `in_hand_comments.py`.

## 5. Tests

All in `tests/modules/runs/application/services/test_lane_service.py`, the **wired service** tier of this file: each
test runs the real `LaneService` as `bootstrap/` wires it (`held_lane(w)`), over the real board, run store, git
sandbox and comment outbox; only the agent child process is scripted (`playing(w, ..., calls=...)`). That tier is the
one that can prove the order of real comments on a real board and a notice in the real store, which a unit test of
the helper cannot. The card is changed from inside its own `implement` through the program's `update`
(`calls={launch_at("s1", "implement"): partial(unlit, w, "update", w.ids["s1"], ...)}`), as a person beside the run
would.

New helper: `edited_notices(lane) -> list[dict]`, the payload of each `card_edited_while_running` warning event of the
run (as `stale_notices` reads its code). If it would repeat four statements of `stale_notices`, generalize
`stale_notices` into one helper taking the code instead (guard `no-duplicates`), without changing what the existing
tests assert.

1. `test_a_card_edited_while_it_runs_ends_done_and_is_flagged_for_review`: `s1`'s description set to a new text in
   its `implement` (no watch). Asserts: `lane.stored()["s1"] == "done"` and the lane ends `done` with
   `completed == (s1, s2)`; `posted(w)["s1"] == [done_comment(lane, "s1"), <compose_edited_while_running(run_id=
   lane.run_id, card_id=w.ids["s1"], fields=["description"], title="s1", description=<the new text>).body>]` (the
   order); `edited_notices(lane) == [{"code": "card_edited_while_running", "text": <the sentence of 3.2 for
   description>, "fields": ["description"]}]`; `warning_events(lane)` holds it at `(story S, card s1)`;
   `posted(w)["s2"] == [done_comment(lane, "s2")]` (an untouched sibling gets no flag).
2. `test_an_untouched_card_gets_no_flag_and_no_notice`: a clean walk of `a_board()`, no edit. Asserts
   `posted(w) == {"s1": [done_comment(lane, "s1")], "s2": [done_comment(lane, "s2")]}`, `edited_notices(lane) == []`,
   and the outcome's warnings hold no `could not read` text.
3. `test_a_board_that_cannot_be_read_after_the_walk_is_a_warning_and_the_card_stays_done`: `s1` deleted in its
   `implement` (`without_the_subtask`). Asserts `lane.stored()["s1"] == "done"`; the lane's outcome (whatever its
   kind once `s2` is reached) carries exactly one warning equal to `could not read <s1 id> again after its walk:
   <NO_CARD-style message of the board>` (the text built from the `BoardError` the test can provoke with
   `w.app.ports.runs.board.show(w.ids["s1"], repo_dir=...)` under `pytest.raises`, so the test does not hard-code the
   board's wording); no review comment in the outbox for `s1` (`outbox(w)` has no key ending `/edited:...`);
   `edited_notices(lane) == []`; the stop is not triggered by the re-read (the lane is not escalated with `s1` in
   hand). Note: the done comment of `s1` is refused by the board (its card is gone), so it is a warning too; the
   test asserts on the `could not read` warning, not on the full tuple.
4. `test_an_escalated_card_is_not_read_again`: `s1`'s description changed in its `implement`, its `review` answering
   `BLOCKED`. Asserts the lane raises `LaneEscalated` at `s1`, `review`, `BLOCKED_DETAIL`; `posted(w) == {"s1":
   [escalation_comment(lane, "s1", BLOCKED_DETAIL, "b1")]}`; `edited_notices(lane) == []`. A second parametrized case
   deletes `s1` in its `implement` instead and asserts no warning of the outcome starts with `could not read`, which
   shows nothing was read again.

## 6. The existing test this card changes

`test_a_card_in_hand_is_driven_to_its_end_whatever_the_board_says` (line 1567) retitles `s1` to `s1 renamed` inside
its `review` (`renamed_s1_and_canceled_s2`) under a watch, and asserts at line 1580
`posted(w)["s1"] == [done_comment(lane, "s1")]`. With this card `s1` was changed by a person while it was built, so
`R-EDITED` requires a review comment after the done comment: that assertion fails by design.

This is not the card's stop condition ("an existing test that counts board reads or comments of a lane fails for a
card nobody changed"): the card was changed. The card's rule "edit no existing assertion; if an existing test fails,
stop and report it" exists to stop loosening; here the only change allowed is to make the assertion **stricter**:

```python
assert posted(w)["s1"] == [
    done_comment(lane, "s1"),
    compose_edited_while_running(
        run_id=lane.run_id, card_id=w.ids["s1"], fields=["title"], title="s1 renamed", description=None,
    ).body,
]
```

(the description argument is whatever the seeded card's description is; `a_board()` seeds none). Every other
assertion of that test stays as it is. This line is also the proof of 3.4 for a lane **with** a watch: the card is
still driven to its end, ends `done`, and is flagged. The implementer confirms, before changing it, that this test
fails only on line 1580 and only by the missing review comment; any other difference is a stop, reported as such.

Every other existing test is expected to stay green unchanged: the tests that edit `s1` (lines 1422, 1443, 1460,
1484) edit it before the run, so the reads before and after the drive agree; the tests that change a status (lines
1221, 1315, `marked`) change no compared field; `test_a_lane_whose_board_changed_stops_before_its_next_card` and
`test_a_lane_with_no_watch_reads_nothing_more_than_before` add `s3` and edit no text. If any of them fails for a card
nobody changed, that is the card's stop condition: stop and report, do not edit it.

## 7. Error paths, summarized

| Condition | Result |
|---|---|
| `done` drive, text unchanged | done comment only, no notice (today's behaviour) |
| `done` drive, title and/or description changed | row `done`; notice `card_edited_while_running` with `fields`; done comment, then review comment |
| `done` drive, `BoardError` on re-reading the card or the story | one warning `could not read <subtask id> again after its walk: <message>`; row `done`; done comment posted; lane goes on |
| `done` drive, any other exception of the re-read | the existing "any other `Exception`" path of `run`, unchanged |
| review comment refused by the board | one more warning, as for every comment |
| `escalated` or `stopped` drive | nothing read again; today's behaviour |

## 8. Out of scope

- A card canceled or archived while it was built, and a story out of play when its card's walk ends
  (`compose_canceled_while_running`, `compose_story_canceled_while_running`, notice `card_canceled_while_running`):
  card 5.3. This card reads the story's card but does not judge it.
- Any change to the walk, the watch (`PlanWatchService`), the supervisor, the engine, the replan, or the composers
  of 5.1.
- Comparing any field other than title and description (status, `blocked_by`, parent).
- Deduplicating the review comment across runs beyond what its key already gives.
- Any new stored shape, command, option or exit code; `pyproject.toml`, `uv.lock`.

## 9. Review focus (for the planner)

1. Both title and description changed: `fields == ["title", "description"]` and the text reads `its title and
   description changed`; worth a parametrized case of test 1.
2. A description changed from none to `""` or back is no change (`changed_fields` reads `None` as `""`): no notice.
3. The story's card read failing while the subtask's succeeds still gives the `could not read <subtask id>` warning,
   not the story id.
4. The order of comments on the board is done first, review second, even when the done comment is refused and
   queued for retry (the outbox keeps queue order).
5. The re-read happens after `subtask_done`, so a `BoardError` there must never reach the generic handler, which
   would escalate a lane whose card is already `done`.
