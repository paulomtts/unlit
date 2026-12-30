STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 5.3 runs: a card canceled while it was built keeps its work and says how to drop it: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After a `done` drive, `LaneService` also says, on the subtask card, when the card itself went `canceled` or
`archived` while it was built (one `warning` notice `card_canceled_while_running` and one comment naming its branch and
how to drop the work) and when its story's card went out of play (one comment, no notice); the card's run row stays
`done`, its board status stays as the person set it, and the lane goes on.

**Architecture:** Only `LaneService._read_again` changes. It now gets the started row's `branch` from `_run_subtask`,
keeps the story card it reads again, and collects up to three comments in a fixed order (edited, canceled, story
canceled) with no early return. A small private helper `_warn` records a `warning` notice so the two notices of
`_read_again` do not repeat the same `record_notice` statement. The composers (`compose_canceled_while_running`,
`compose_story_canceled_while_running`) and `is_out_of_play` are built already; the board already keeps `canceled`
(`RollupService.set_status` and `missing_marks` skip person-set statuses), so no rule is added for that.

**Tech Stack:** Python 3, pytest (+ xdist), ruff, xarch; the real board, run store, git sandbox and comment outbox
wired by `tests/modules/runs/application/wired.py`.

**Spec:** `docs/superpowers/specs/5-3-runs-a-card-7ac9e495.md` (copied verbatim at the end of this plan).

## Global Constraints

- The only step commands: `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py` (or one
  test of it with `-k`), `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite, never a folder.
- Files changed: exactly `unlit/modules/runs/application/services/lane_service.py` and
  `tests/modules/runs/application/services/test_lane_service.py`. No file is created.
- At most 300 changed lines in total (`git diff -M --numstat`); this plan's change is about 170.
- No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- Never edit `in_hand_comments.py`, `card_status.py`, `RollupService`, `MarkRepairService`, `missing_marks`,
  `runs/domain/models.py`, `runstore/domain/`, `tests/recordings/`, `tests/fakes/`, `architecture/`,
  `tests/architecture/`, `ruff.toml`.
- Nothing stored changes shape: no new field, event kind, status, command, option or exit code. Notices are `warning`
  events with `code` and `text`; `card_canceled_while_running` has the extra keys `status` and `branch`.
- `<status>` is printed exactly as the board answers it (no case change). `<branch>` is the started row's branch (the
  one the done comment names).
- Comment order on a subtask card: done, review (edited), canceled, story canceled.
- The run row of the card is `done` in every case; the lane writes no board status for a canceled card.
- Every existing test stays untouched and green, in particular
  `test_a_card_edited_while_it_runs_ends_done_and_is_flagged_for_review`,
  `test_an_untouched_card_gets_no_flag_and_no_notice`,
  `test_a_board_that_cannot_be_read_after_the_walk_is_a_warning_and_the_card_stays_done`,
  `test_a_card_in_hand_is_driven_to_its_end_whatever_the_board_says` (it cancels `s2`, not `s1`, and stops before
  `s2`, so it is not affected).
- Stop and report (do not work around) when: the board shows the canceled card `done` after its walk; an existing test
  fails; the change passes 300 lines; or the lane does anything for `s2` other than spec rule 3 says.

## Review Focus

1. Edited and canceled in one walk: the comments are done, review, canceled, and both notices are recorded (Task 1,
   case `reworded then canceled`).
2. `archived` is treated like `canceled` and printed as the board gives it, in the notice and in the comment (Task 1,
   case `archived`).
3. A board that refuses the canceled comment: it is queued after the done comment under the composer's key
   (`.../canceled-while-running`), one warning, the notice still recorded, the lane ends (Task 1,
   `test_a_canceled_comment_the_board_refuses_is_queued_after_the_done_comment`).
4. The card after a canceled one still stands on it: `s2` is driven, cut from `s1`'s branch, and is the lane's tip
   (Task 1, `test_the_card_after_a_canceled_one_is_still_stacked_on_it`).
5. Card and story both canceled: done, canceled, story canceled, exactly one `card_canceled_while_running` notice and
   none for the story; `s2`, driven after, gets its own story comment (Task 2).

## File Structure

- `unlit/modules/runs/application/services/lane_service.py`: `_run_subtask` passes `row.branch` to `_read_again`;
  `_read_again(recorder, story_id, before, branch, repo_dir)` collects the comments; new private `_warn`; three new
  imports; the `run` docstring paragraph on the second read is rewritten.
- `tests/modules/runs/application/services/test_lane_service.py`: one import line grows, new helpers at the end of the
  file, four new tests (three in Task 1, one in Task 2).

---

### Task 1: a card canceled or archived while it was built gets a notice and a comment after its done comment

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py` (imports at lines 13-14; `run` docstring lines
  127-138; `_run_subtask` line `review = self._read_again(...)`; `_read_again` whole method)
- Test: `tests/modules/runs/application/services/test_lane_service.py` (import at line 34; append at end of file)

**Interfaces:**
- Consumes (built already, do not change):
  - `is_out_of_play(status: str | None) -> bool` from `unlit.modules.runs.application.logic.card_status`
  - `compose_canceled_while_running(*, run_id: str, card_id: str, status: str, branch: str) -> Comment` from
    `unlit.modules.runs.application.logic.in_hand_comments` (key event `canceled-while-running`)
  - test helpers already in the test file: `a_board`, `playing`, `launch_at`, `held_lane`, `HeldLane`, `subtasks_of`,
    `outcome`, `posted`, `done_comment`, `review_comment`, `reworded`, `REWORDED`, `notices`, `EDITED`,
    `warning_events`, `holds`, `outbox`, `not_posted`, `board_lock_refused`, `CallingClock`, `ended`, `S`, and
    `marked(w, title, status)` imported from `tests.modules.runs.application.wired`.
- Produces (Task 2 relies on these):
  - `LaneService._read_again(self, recorder: StoryRecorderService, story_id: str, before: Card, branch: str,
    repo_dir: Path) -> tuple[Comment, ...]`
  - `LaneService._warn(self, story_id: str, card_id: str, code: str, text: str, **extra: object) -> None`
  - test helpers `CANCELED: str`, `s1_branch(lane) -> str`, `canceled_notice(lane, status) -> dict[str, object]`,
    `canceled_comment(lane, status) -> str`, `s1_canceled(w) -> None`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_lane_service.py`, replace line 34

```python
from unlit.modules.runs.application.logic.in_hand_comments import compose_edited_while_running
```

with

```python
from unlit.modules.runs.application.logic.in_hand_comments import (
    compose_canceled_while_running,
    compose_edited_while_running,
)
```

Then append at the end of the file:

```python


CANCELED = "card_canceled_while_running"


def s1_branch(lane: HeldLane) -> str:
    """The branch the run of `lane` builds `s1` on, as its plan stores it."""
    return subtasks_of(lane.w, lane.plan)["s1"].branch


def canceled_notice(lane: HeldLane, status: str) -> dict[str, object]:
    """The payload of the notice that says `s1` went `status` while it was built."""
    branch = s1_branch(lane)
    return {
        "code": CANCELED,
        "text": (
            f"card {lane.w.ids['s1']} went {status} while it was built: it was finished and its work is kept on branch"
            f" {branch}"
        ),
        "status": status,
        "branch": branch,
    }


def canceled_comment(lane: HeldLane, status: str) -> str:
    """The comment of `s1`, gone `status` while the run of `lane` built it."""
    return compose_canceled_while_running(
        run_id=lane.run_id, card_id=lane.w.ids["s1"], status=status, branch=s1_branch(lane),
    ).body


def s1_canceled(w: Wired) -> None:
    """The card `s1` marked `canceled`, as a person beside the run does."""
    marked(w, "s1", "canceled")


def s1_archived(w: Wired) -> None:
    """The card `s1` marked `archived`, as a person beside the run does."""
    marked(w, "s1", "archived")


def reworded_then_canceled(w: Wired) -> None:
    """The description of `s1` set to `REWORDED`, then `s1` marked `canceled`."""
    reworded(w)
    marked(w, "s1", "canceled")


@pytest.mark.parametrize("change, status, reviewed", [
    pytest.param(s1_canceled, "canceled", False, id="canceled"),
    pytest.param(s1_archived, "archived", False, id="archived"),
    pytest.param(reworded_then_canceled, "canceled", True, id="reworded then canceled"),
])
def test_a_card_canceled_while_it_runs_stays_canceled_and_its_comment_names_the_branch(change, status, reviewed):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    review = [review_comment(lane, ["description"], "s1", REWORDED)] if reviewed else []
    assert w.app.ports.runs.board.show(w.ids["s1"], repo_dir=w.repository).status == status
    assert lane.stored()["s1"] == "done"
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert notices(lane, CANCELED) == [canceled_notice(lane, status)]
    assert warning_events(lane).count((CANCELED, w.ids[S], w.ids["s1"])) == 1
    assert posted(w)["s1"] == [done_comment(lane, "s1"), *review, canceled_comment(lane, status)]
    assert posted(w)["s2"] == [done_comment(lane, "s2")]


def test_the_card_after_a_canceled_one_is_still_stacked_on_it():
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(s1_canceled, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        tip = lane.run(StopSignal(), finished)

    rows = subtasks_of(w, lane.plan)
    assert lane.stored()["s2"] == "done"
    assert tip == rows["s2"].branch
    assert holds(w, rows["s2"].branch, rows["s1"].branch)
    assert w.app.ports.runs.board.show(w.ids["s1"], repo_dir=w.repository).status == "canceled"


def test_a_canceled_comment_the_board_refuses_is_queued_after_the_done_comment():
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(s1_canceled, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, clock=CallingClock(partial(board_lock_refused, w))) as lane:
        ended(lane, finished)

    canceled = compose_canceled_while_running(
        run_id=lane.run_id, card_id=w.ids["s1"], status="canceled", branch=s1_branch(lane),
    )
    assert outbox(w)[:2] == [(f"{lane.run_id}/{w.ids['s1']}/done", "pending"), (canceled.key, "pending")]
    assert not_posted(lane, "s1", "canceled-while-running") in finished[w.ids[S]].warnings
    assert notices(lane, CANCELED) == [canceled_notice(lane, "canceled")]
```

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py -k "canceled_while_it_runs or after_a_canceled_one or canceled_comment_the_board_refuses"`

Expected: `test_a_card_canceled_while_it_runs_...` (3 cases) and `test_a_canceled_comment_the_board_refuses_...` FAIL
on the `notices(lane, CANCELED)` / `posted(w)["s1"]` / `outbox(w)[:2]` assertions (no notice, no canceled comment yet).
`test_the_card_after_a_canceled_one_is_still_stacked_on_it` may already PASS (the stack is built already); that is
expected, it pins the behavior. If the first assertion on the board status fails because the board shows `done`, stop
and report (spec stop condition).

- [ ] **Step 3: Implement**

In `unlit/modules/runs/application/services/lane_service.py`:

(a) Replace the import line

```python
from unlit.modules.runs.application.logic.in_hand_comments import changed_fields, compose_edited_while_running
```

with

```python
from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.in_hand_comments import (
    changed_fields,
    compose_canceled_while_running,
    compose_edited_while_running,
)
```

(the `card_status` import goes between the `builds_a_base_alone` import and the `comments` import block, so the block
stays sorted; `uv run ruff check` fails with I001 if it sits anywhere else, and `uv run ruff check --fix` sorts it).

(b) In `_run_subtask`, replace

```python
        review = self._read_again(recorder, story_id, card, repo_dir)
```

with

```python
        review = self._read_again(recorder, story_id, card, row.branch, repo_dir)
```

(c) Replace the whole `_read_again` method with:

```python
    def _read_again(
        self, recorder: StoryRecorderService, story_id: str, before: Card, branch: str, repo_dir: Path,
    ) -> tuple[Comment, ...]:
        try:
            now = self._board.show(before.id, repo_dir=repo_dir)
            self._board.show(story_id, repo_dir=repo_dir)
        except BoardError as error:
            recorder.add_warnings([f"could not read {before.id} again after its walk: {error}"])
            return ()
        run_id = self._comments.run_id
        comments: list[Comment] = []
        fields = changed_fields(before, now)
        if fields:
            named = " and ".join(fields)
            self._warn(
                story_id, before.id, "card_edited_while_running",
                f"card {before.id} was edited while it was built: its {named} changed; it needs review",
                fields=list(fields),
            )
            comments.append(
                compose_edited_while_running(
                    run_id=run_id, card_id=before.id, fields=fields, title=now.title, description=now.description,
                ),
            )
        if is_out_of_play(now.status):
            self._warn(
                story_id, before.id, "card_canceled_while_running",
                f"card {before.id} went {now.status} while it was built: it was finished and its work is kept on branch"
                f" {branch}",
                status=now.status, branch=branch,
            )
            comments.append(
                compose_canceled_while_running(run_id=run_id, card_id=before.id, status=now.status, branch=branch),
            )
        return tuple(comments)

    def _warn(self, story_id: str, card_id: str, code: str, text: str, **extra: object) -> None:
        self._records.record_notice(
            "warning", {"code": code, "text": text, **extra}, story_id=story_id, card_id=card_id,
        )
```

(d) In the `run` docstring, replace these lines (currently lines 129-137, from `it; \`escalated\` and \`stopped\``
through `beyond the done comment. The card stays \`done\` and the lane goes on. A board refusal of any comment is one more`):

```
        it; `escalated` and `stopped` drives read nothing again. When the card's title or description differs from the
        read before the drive, one `warning` notice `card_edited_while_running` is recorded at the card, its `text`
        `card <card id> was edited while it was built: its <fields joined with ' and '> changed; it needs review` and
        its `fields` those that differ, title before description, a missing description reading as `""`. Then its done
        comment is posted on the subtask card (its branch the started row's, `(resumed at <phase>)` only when the walk
        continued from a checkpoint) and, after it, when the card's text changed, the review comment naming the
        changed fields, each comment's warnings kept for every later outcome. A `BoardError` of either read is one
        warning `could not read <card id> again after its walk: <message>`, nothing compared, recorded or posted for it
        beyond the done comment. The card stays `done` and the lane goes on. A board refusal of any comment is one more
```

with:

```
        it; `escalated` and `stopped` drives read nothing again. When the card's title or description differs from the
        read before the drive, one `warning` notice `card_edited_while_running` is recorded at the card, its `text`
        `card <card id> was edited while it was built: its <fields joined with ' and '> changed; it needs review` and
        its `fields` those that differ, title before description, a missing description reading as `""`. When the card
        read again is `canceled` or `archived`, in any case, one `warning` notice `card_canceled_while_running` is
        recorded at the card after it, its `text` `card <card id> went <status> while it was built: it was finished and
        its work is kept on branch <branch>`, its `status` the board's as printed and its `branch` the started row's.
        Then its done comment is posted on the subtask card (its branch the started row's, `(resumed at <phase>)` only
        when the walk continued from a checkpoint) and, after it and in this order, the review comment naming the
        changed fields when the card's text changed, and the canceled comment naming its status, its branch and how to
        drop its work when the card is out of play, each comment's warnings kept for every later outcome. A
        `BoardError` of either read is one warning `could not read <card id> again after its walk: <message>`, nothing
        compared, recorded or posted for it beyond the done comment. The card stays `done` in every case, the run never
        writes over a `canceled` or `archived` status, and the lane goes on. A board refusal of any comment is one more
```

The next line (`warning, nothing else changed. The story card gets no comment when the lane ends \`done\`.`) stays.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py`
Expected: every test PASSES, the new ones and every existing one (in particular the 5.2 tests named in Global
Constraints). If an existing test fails, stop and report.

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: both clean. If xarch flags `_warn` as a pass-through, it is not one (it builds the payload); report the exact
guard message rather than loosening anything.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py \
        tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): a card canceled while it was built gets a notice and a comment naming its branch"
```

(The commit needs the `Plan-Hash` trailer of this plan when made by hand, as every card branch commit does.)

---

### Task 2: a card whose story is canceled while it is built says so after its other comments

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py` (in-hand import; `run` docstring; `_read_again`)
- Test: `tests/modules/runs/application/services/test_lane_service.py` (in-hand import; append at end of file)

**Interfaces:**
- Consumes: from Task 1, `LaneService._read_again(self, recorder, story_id, before, branch, repo_dir)`, test helpers
  `CANCELED`, `canceled_notice(lane, status)`, `canceled_comment(lane, status)`; built already,
  `compose_story_canceled_while_running(*, run_id: str, card_id: str, story_id: str, branch: str) -> Comment`
  (key event `story-canceled-while-running`) and `is_out_of_play`.
- Produces: test helper `story_comment(lane: HeldLane, subtask: str) -> str`; nothing else.

- [ ] **Step 1: Write the failing test**

In the test file, replace the in-hand import (as left by Task 1)

```python
from unlit.modules.runs.application.logic.in_hand_comments import (
    compose_canceled_while_running,
    compose_edited_while_running,
)
```

with

```python
from unlit.modules.runs.application.logic.in_hand_comments import (
    compose_canceled_while_running,
    compose_edited_while_running,
    compose_story_canceled_while_running,
)
```

Then append at the end of the file:

```python


def story_comment(lane: HeldLane, subtask: str) -> str:
    """The comment of `subtask`, finished under the run of `lane` while its story `S` was out of play."""
    return compose_story_canceled_while_running(
        run_id=lane.run_id, card_id=lane.w.ids[subtask], story_id=lane.w.ids[S],
        branch=subtasks_of(lane.w, lane.plan)[subtask].branch,
    ).body


def story_canceled(w: Wired) -> None:
    """The story `S` marked `canceled`, as a person beside the run does."""
    marked(w, S, "canceled")


def story_and_s1_canceled(w: Wired) -> None:
    """The story `S`, then its card `s1`, marked `canceled`."""
    marked(w, S, "canceled")
    marked(w, "s1", "canceled")


@pytest.mark.parametrize("change, card_canceled", [
    pytest.param(story_canceled, False, id="the story"),
    pytest.param(story_and_s1_canceled, True, id="the story and the card"),
])
def test_a_story_canceled_while_its_card_runs_is_said_on_the_card(change, card_canceled):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    canceled = [canceled_comment(lane, "canceled")] if card_canceled else []
    assert posted(w)["s1"] == [done_comment(lane, "s1"), *canceled, story_comment(lane, "s1")]
    assert notices(lane, CANCELED) == ([canceled_notice(lane, "canceled")] if card_canceled else [])
    assert notices(lane, EDITED) == []
    assert lane.stored()["s1"] == "done"
    assert lane.stored()["s2"] == "done"
    assert posted(w)["s2"] == [done_comment(lane, "s2"), story_comment(lane, "s2")]
    assert w.app.ports.runs.board.show(w.ids[S], repo_dir=w.repository).status == "canceled"
```

`s2` is driven too: these lanes run with no watch, and its walk also ends with `S` out of play, so by spec rule 3 it
gets the story comment after its done comment.

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py -k story_canceled_while_its_card_runs`
Expected: both cases FAIL on the `posted(w)["s1"]` assertion: the story comment is missing (the `both` case shows
`[done, canceled]`). If either case fails anywhere else first (for example an escalation because `unlit update
--status canceled` on the story was refused, or `s2` not driven), stop and report: the lane does not do what rule 3
says.

- [ ] **Step 3: Implement**

In `unlit/modules/runs/application/services/lane_service.py`:

(a) Replace the in-hand import (as left by Task 1)

```python
from unlit.modules.runs.application.logic.in_hand_comments import (
    changed_fields,
    compose_canceled_while_running,
    compose_edited_while_running,
)
```

with

```python
from unlit.modules.runs.application.logic.in_hand_comments import (
    changed_fields,
    compose_canceled_while_running,
    compose_edited_while_running,
    compose_story_canceled_while_running,
)
```

(b) In `_read_again`, replace

```python
            now = self._board.show(before.id, repo_dir=repo_dir)
            self._board.show(story_id, repo_dir=repo_dir)
```

with

```python
            now = self._board.show(before.id, repo_dir=repo_dir)
            story = self._board.show(story_id, repo_dir=repo_dir)
```

and replace the last line of the method

```python
        return tuple(comments)
```

with

```python
        if is_out_of_play(story.status):
            comments.append(
                compose_story_canceled_while_running(
                    run_id=run_id, card_id=before.id, story_id=story_id, branch=branch,
                ),
            )
        return tuple(comments)
```

(c) In the `run` docstring, replace the lines (as left by Task 1) from `Then its done comment is posted on the
subtask card` through `warning, nothing else changed. The story card gets no comment when the lane ends \`done\`.`,
that is:

```
        Then its done comment is posted on the subtask card (its branch the started row's, `(resumed at <phase>)` only
        when the walk continued from a checkpoint) and, after it and in this order, the review comment naming the
        changed fields when the card's text changed, and the canceled comment naming its status, its branch and how to
        drop its work when the card is out of play, each comment's warnings kept for every later outcome. A
        `BoardError` of either read is one warning `could not read <card id> again after its walk: <message>`, nothing
        compared, recorded or posted for it beyond the done comment. The card stays `done` in every case, the run never
        writes over a `canceled` or `archived` status, and the lane goes on. A board refusal of any comment is one more
        warning, nothing else changed. The story card gets no comment when the lane ends `done`.
```

with:

```
        Then its done comment is posted on the subtask card (its branch the started row's, `(resumed at <phase>)` only
        when the walk continued from a checkpoint) and, after it and in this order, the review comment naming the
        changed fields when the card's text changed, the canceled comment naming its status, its branch and how to
        drop its work when the card is out of play, and the story-canceled comment naming the story and the branch,
        with no notice, when its story's card is `canceled` or `archived`, each comment's warnings kept for every later
        outcome. A `BoardError` of either read is one warning `could not read <card id> again after its walk:
        <message>`, nothing compared, recorded or posted for it beyond the done comment. The card stays `done` in every
        case, the run never writes over a `canceled` or `archived` status, and the lane goes on. A board refusal of any
        comment is one more warning, nothing else changed. The story card gets no comment when the lane ends `done`.
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py`
Expected: every test PASSES.

- [ ] **Step 5: Lint, architecture, size**

Run: `uv run ruff check`, `uv run xarch check --strict`, then `git diff -M --numstat 23000e9f`
Expected: ruff and xarch clean; the two files together change at most 300 lines (about 170 expected). Over 300: stop
and report.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py \
        tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): a card whose story is canceled while it is built says so after its other comments"
```

(The commit needs the `Plan-Hash` trailer of this plan when made by hand.)

---

## Self-review against the spec

- Required behavior 1 (both reads kept): Task 1 keeps the card read, Task 2 keeps `story`.
- 2 (`BoardError` unchanged): the `try` block is untouched; the 5.2 test
  `test_a_board_that_cannot_be_read_after_the_walk_is_a_warning_and_the_card_stays_done` keeps it pinned.
- 3 (three independent checks, order edited, canceled, story): `_read_again` appends in that order with no early
  return; Task 1 case `reworded then canceled`, Task 2 case `the story and the card`.
- 4 (branch of the started row): `row.branch` passed from `_run_subtask`; tests read it from the stored plan row, never
  by hand.
- 5 (status as printed): `now.status` passed unchanged; case `archived`.
- 6 (notice text): `canceled_notice` asserts the exact text.
- 7 (done first, warnings kept, refusal one warning): `run()` already posts in order; Task 1 refused-comment test.
- 8 (row `done`, board status kept, no new rule): `lane.stored()["s1"] == "done"` and the board-status assertions; no
  rule added.
- 9 (lane goes on, stack kept): `test_the_card_after_a_canceled_one_is_still_stacked_on_it`; `s2` driven in Task 2.
- 10 (docstring): Task 1 step 3(d), Task 2 step 3(c).
- Error paths: read fails (existing test); refused comment (Task 1); story out, card not (Task 2 case `the story`).
- Spec tests 1, 2, 3: Task 1 has 1 and 2 (plus the refused-comment test the spec allows), Task 2 has 3.
- Placeholders: none. Names used across tasks (`_read_again` with `branch`, `_warn`, `CANCELED`, `canceled_notice`,
  `canceled_comment`, `story_comment`) match their definitions.

---

# Spec (copied verbatim): 5.3 runs: a card canceled while it was built keeps its work and says how to drop it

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
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 417333e8 -->
