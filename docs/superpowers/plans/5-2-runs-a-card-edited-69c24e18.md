# 5.2 runs: a card edited while it was built is flagged for review: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** After a `done` drive, `LaneService` reads the subtask's card and its story's card once more; a card whose
title or description changed while it was built stays `done` but gets one `warning` notice
`card_edited_while_running` and one review comment posted after its done comment; a `BoardError` of that second read
is one warning and nothing else.

**Architecture:** One private helper `LaneService._read_again` is called from `_run_subtask` right after
`recorder.subtask_done`. It does the two reads, compares with `changed_fields` (card 5.1), records the notice and
answers the review comment built by `compose_edited_while_running` (card 5.1). `_run_subtask` now answers a tuple of
comments (done first, review second) and `run` posts each in order through the run's poster.

**Tech Stack:** Python 3, pytest (+ xdist), ruff, xarch; the real board, run store, git sandbox and comment outbox
wired by `tests/modules/runs/application/wired.py`.

**Spec:** `docs/superpowers/specs/5-2-runs-a-card-edited-69c24e18.md` (prepended below, verbatim).

## Global Constraints

- Only two files change: `unlit/modules/runs/application/services/lane_service.py` and
  `tests/modules/runs/application/services/test_lane_service.py`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay).
- Docstrings state the contract only: no history, no milestone, no implementation, no comparison with `am`.
- Nothing stored changes shape: no field, table, column, event kind, run status, command, option or exit code.
- Tests run real code wired as `bootstrap/` wires it (`held_lane(w)`); nothing added to `tests/fakes/`; only the agent
  child process is scripted (`playing(w, ..., calls=...)`).
- No test sleeps or asserts on the wall clock.
- At most about 300 changed lines; no change to `in_hand_comments.py`, `domain/`, `pyproject.toml`, `uv.lock`.
- Imports: `changed_fields`, `compose_edited_while_running` from
  `unlit.modules.runs.application.logic.in_hand_comments`; `BoardError` from `unlit.modules.runs.domain.errors`. No
  private name imported. The helper must not be a pass-through and must not repeat four statements of `_unless_stale`.
- Edit no existing assertion except line 1580 of the test file, and only to make it stricter (spec section 6). If any
  other existing test fails for a card nobody changed, stop and report it; do not edit it.
- Gates (the verify step runs them; never run the whole suite or whole folders in a plan step):
  `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Temporary files only through `tempfile` or `tmp_path`; never `/tmp` or `/dev/shm` by name.

## Review Focus

1. Both title and description changed in one edit: `fields == ["title", "description"]`, text
   `its title and description changed` (Task 1, test 1, case `title and description`).
2. A description changed from none to `""` is no change: no notice, no review comment (Task 1, test 2, case
   `no description to an empty one`).
3. The story's card read failing while the subtask's succeeds gives `could not read <subtask id> ...`, not the story's
   id (Task 2, test 3, case `the story`).
4. Comments the board refuses stay queued in order: the done comment before the review comment (Task 1, test 5).
5. A `BoardError` of the second read never reaches the generic handler, which would escalate a lane whose card is
   already `done` (Task 2, test 3: `s1` is in `completed` and the row is `done`).

---

## File Structure

- `unlit/modules/runs/application/services/lane_service.py` — `LaneService`: `run` posts a tuple of comments per
  `done` subtask; `_run_subtask` answers `tuple[Comment, ...]`; new private `_read_again`; the docstring of `run`
  states the new contract.
- `tests/modules/runs/application/services/test_lane_service.py` — `stale_notices` generalized to `notices(lane,
  code)`; new helpers `edited_notice`, `review_comment`, `reworded`, `renamed_and_reworded`,
  `emptied`, `untouched`; five new tests; line 1580 strengthened.

---

### Task 1: a card edited while it was built gets a notice and a review comment after its done comment

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py:1-33` (imports), `:126-129` (docstring),
  `:176-183` (posting loop of `run`), `:252-295` (`_run_subtask`), new method after `_run_subtask`
- Test: `tests/modules/runs/application/services/test_lane_service.py` (imports at the top, `stale_notices` at
  line 1388 and its four callers at lines 1433, 1454, 1476, 1494, the assertion at line 1580, new tests at the end of
  the file)

**Interfaces:**
- Consumes (card 5.1, unchanged): `changed_fields(before: Card, after: Card) -> tuple[str, ...]`;
  `compose_edited_while_running(*, run_id: str, card_id: str, fields: Sequence[str], title: str, description: str |
  None) -> Comment` (its `.key` is `<run_id>/<card_id>/edited:<digest>`, its `.body` the comment text).
- Produces: `LaneService._run_subtask(...) -> tuple[Comment, ...]` (done comment first, then the review comment when
  there is one); `LaneService._read_again(self, story_id: str, before: Card, repo_dir: Path) -> tuple[Comment, ...]`
  (Task 2 adds a first parameter `recorder: StoryRecorderService`). Test helpers `notices(lane, code)` with
  `EDITED`, `review_comment(lane, fields, title, description)`, `reworded(w)` (over the existing `REWORDED`), used again
  by Task 2.

- [ ] **Step 1: Generalize `stale_notices` into `notices`**

In `tests/modules/runs/application/services/test_lane_service.py`, replace the function at line 1388:

```python
def stale_notices(lane: HeldLane) -> list[dict[str, Any]]:
    """The payload of each `stale_checkpoint_dropped` warning event of the run of `lane`, in order."""
    with lane.w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT payload FROM events WHERE run_id = ? AND kind = 'warning' ORDER BY seq", (lane.run_id,),
        ).fetchall()
    payloads = [json.loads(row["payload"]) for row in rows]
    return [each for each in payloads if each["code"] == "stale_checkpoint_dropped"]
```

with:

```python
STALE = "stale_checkpoint_dropped"
EDITED = "card_edited_while_running"


def notices(lane: HeldLane, code: str) -> list[dict[str, Any]]:
    """The payload of each `warning` event of the run of `lane` whose code is `code`, in order."""
    with lane.w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT payload FROM events WHERE run_id = ? AND kind = 'warning' ORDER BY seq", (lane.run_id,),
        ).fetchall()
    payloads = [json.loads(row["payload"]) for row in rows]
    return [each for each in payloads if each["code"] == code]
```

Then change the four callers, keeping their right-hand sides exactly as they are:

- line 1433: `assert stale_notices(lane) == [dropped(w, saved, "description")]` →
  `assert notices(lane, STALE) == [dropped(w, saved, "description")]`
- line 1454: `assert stale_notices(lane) == [dropped(w, plans[0], "title")]` →
  `assert notices(lane, STALE) == [dropped(w, plans[0], "title")]`
- line 1476: `assert stale_notices(lane) == []` → `assert notices(lane, STALE) == []`
- line 1494: `assert stale_notices(lane) == []` → `assert notices(lane, STALE) == []`

Check: `grep -n "stale_notices" tests/modules/runs/application/services/test_lane_service.py` prints nothing.

- [ ] **Step 2: Add the import of the composer to the test file**

After the line
`from unlit.modules.runs.application.logic.comments import compose_base_failed, compose_escalated` add:

```python
from unlit.modules.runs.application.logic.in_hand_comments import compose_edited_while_running
```

- [ ] **Step 3: Write the failing tests at the end of the test file**

Append to `tests/modules/runs/application/services/test_lane_service.py`:

```python
def edited_notice(w: Wired, *fields: str) -> dict[str, object]:
    """The payload of the notice that flags `s1`, whose `fields` changed while it was built."""
    return {
        "code": EDITED,
        "text": (
            f"card {w.ids['s1']} was edited while it was built: its {' and '.join(fields)} changed; it needs review"
        ),
        "fields": list(fields),
    }


def review_comment(lane: HeldLane, fields: Sequence[str], title: str, description: str | None) -> str:
    """The review comment of `s1` under the run of `lane`, its `fields` changed and its text now `title` and
    `description`."""
    return compose_edited_while_running(
        run_id=lane.run_id, card_id=lane.w.ids["s1"], fields=fields, title=title, description=description,
    ).body


def reworded(w: Wired) -> None:
    """The description of `s1` set to `REWORDED`, as a person beside the run does."""
    unlit(w, "update", w.ids["s1"], "--description", REWORDED)


def renamed_and_reworded(w: Wired) -> None:
    """The title of `s1` set to `s1 renamed` and its description to `REWORDED` in one `update`."""
    unlit(w, "update", w.ids["s1"], "--title", "s1 renamed", "--description", REWORDED)


def emptied(w: Wired) -> None:
    """The description of `s1`, which it had none of, set to the empty text."""
    unlit(w, "update", w.ids["s1"], "--description", "")


def untouched(w: Wired) -> None:
    """Nothing changed on the board."""


@pytest.mark.parametrize("change, fields, title", [
    pytest.param(reworded, ("description",), "s1", id="description"),
    pytest.param(renamed_and_reworded, ("title", "description"), "s1 renamed", id="title and description"),
])
def test_a_card_edited_while_it_runs_ends_done_and_is_flagged_for_review(change, fields, title):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    assert lane.stored()["s1"] == "done"
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert posted(w)["s1"] == [done_comment(lane, "s1"), review_comment(lane, fields, title, REWORDED)]
    assert notices(lane, EDITED) == [edited_notice(w, *fields)]
    assert warning_events(lane) == [(EDITED, w.ids[S], w.ids["s1"])]
    assert posted(w)["s2"] == [done_comment(lane, "s2")]


@pytest.mark.parametrize("change", [
    pytest.param(untouched, id="untouched"),
    pytest.param(emptied, id="no description to an empty one"),
])
def test_an_untouched_card_gets_no_flag_and_no_notice(change):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    assert posted(w) == {"s1": [done_comment(lane, "s1")], "s2": [done_comment(lane, "s2")]}
    assert notices(lane, EDITED) == []
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert not any(each.startswith("could not read") for each in finished[w.ids[S]].warnings)


def test_an_escalated_card_is_not_read_again():
    w = a_board()
    playing(w, {"review": [BLOCKED]}, calls={launch_at("s1", "implement"): partial(reworded, w)})

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(StopSignal(), {})

    escalated = caught.value.outcome
    assert (escalated.kind, escalated.subtask, escalated.failed_phase, escalated.detail) == (
        "escalated", w.ids["s1"], "review", BLOCKED_DETAIL,
    )
    assert posted(w) == {"s1": [escalation_comment(lane, "s1", BLOCKED_DETAIL, "b1")]}
    assert notices(lane, EDITED) == []


def test_a_review_comment_the_board_refuses_is_queued_after_the_done_comment():
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(reworded, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w, clock=CallingClock(partial(board_lock_refused, w))) as lane:
        ended(lane, finished)

    review = compose_edited_while_running(
        run_id=lane.run_id, card_id=w.ids["s1"], fields=["description"], title="s1", description=REWORDED,
    )
    assert outbox(w)[:2] == [(f"{lane.run_id}/{w.ids['s1']}/done", "pending"), (review.key, "pending")]
    event = review.key.removeprefix(f"{lane.run_id}/{w.ids['s1']}/")
    assert not_posted(lane, "s1", event) in finished[w.ids[S]].warnings
    assert notices(lane, EDITED) == [edited_notice(w, "description")]
```

Notes for the engineer:
- `posted`, `done_comment`, `escalation_comment`, `outbox`, `not_posted`, `board_lock_refused`, `ended`,
  `CallingClock`, `warning_events`, `outcome`, `launch_at`, `playing`, `held_lane`, `unlit`, `a_board`, `S`,
  `BLOCKED`, `BLOCKED_DETAIL` already exist in this file; do not redefine them. Do not use the name `NO_CARD`: the
  file binds it twice.
- `REWORDED` already exists in this file (line 1382, `"the card split off its second half"`, used by existing tests):
  use it as it is and do NOT define it again; a second binding would silently change the text those tests use.
- `w.ids` keeps the seeded titles, so `posted(w)["s1"]` is `s1`'s comments even after it is renamed.
- `unlit(...)` asserts the command exits 0; a failing `update` would end the `implement` launch, so a red test there
  is a stop to investigate, not a reason to loosen anything.

- [ ] **Step 4: Run the new tests to verify they fail**

Run:
`timeout 600 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py -k "edited_while_it_runs or untouched_card or escalated_card_is_not_read or review_comment_the_board_refuses"`

Expected: the two cases of `test_a_card_edited_while_it_runs_ends_done_and_is_flagged_for_review` and
`test_a_review_comment_the_board_refuses_is_queued_after_the_done_comment` FAIL (no review comment, no notice:
`posted(w)["s1"]` has only the done comment, `notices(lane, EDITED) == []`); `test_an_untouched_card_gets_no_flag_and_no_notice`
(both cases) and `test_an_escalated_card_is_not_read_again` PASS already (they pin behaviour that must not change).

- [ ] **Step 5: Confirm the one existing test that fails by design**

Run:
`timeout 300 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py -k "whatever_the_board_says"`

Expected now: PASS (nothing implemented yet). It will fail after Step 7 only at line 1580, only by the missing review
comment; Step 8 confirms that.

- [ ] **Step 6: Add the imports to `lane_service.py`**

In `unlit/modules/runs/application/services/lane_service.py`, after the line
`from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable, stale_fields` add:

```python
from unlit.modules.runs.application.logic.in_hand_comments import changed_fields, compose_edited_while_running
```

- [ ] **Step 7: Implement the second read, the notice and the review comment**

7a. In `run`, replace lines 176-183:

```python
                for position, subtask in enumerate(remaining):
                    current = subtask
                    done = self._run_subtask(
                        recorder, story.id, subtask, position == 0, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop, watch=watch,
                    )
                    current = None
                    recorder.add_warnings(self._comments.post(done, repo_dir))
```

with:

```python
                for position, subtask in enumerate(remaining):
                    current = subtask
                    comments = self._run_subtask(
                        recorder, story.id, subtask, position == 0, plan=plan, repo_dir=repo_dir, commands=suite,
                        allow_no_verification=allow_no_verification, task_digest=task_digest, stop=stop, watch=watch,
                    )
                    current = None
                    for comment in comments:
                        recorder.add_warnings(self._comments.post(comment, repo_dir))
```

7b. In `_run_subtask`, change the return annotation `) -> Comment:` to `) -> tuple[Comment, ...]:` and replace its
last lines (291-295):

```python
        recorder.subtask_done(subtask.id, row.branch)
        return compose_done(
            run_id=self._comments.run_id, card_id=subtask.id, results=result.results, branch=row.branch,
            resumed_at=result.resumed_at,
        )
```

with:

```python
        recorder.subtask_done(subtask.id, row.branch)
        review = self._read_again(story_id, card, repo_dir)
        done = compose_done(
            run_id=self._comments.run_id, card_id=subtask.id, results=result.results, branch=row.branch,
            resumed_at=result.resumed_at,
        )
        return (done, *review)
```

7c. Add this method right after `_run_subtask` (before `_open_checkpoint`):

```python
    def _read_again(self, story_id: str, before: Card, repo_dir: Path) -> tuple[Comment, ...]:
        now = self._board.show(before.id, repo_dir=repo_dir)
        self._board.show(story_id, repo_dir=repo_dir)
        fields = changed_fields(before, now)
        if not fields:
            return ()
        named = " and ".join(fields)
        self._records.record_notice(
            "warning",
            {
                "code": "card_edited_while_running",
                "text": f"card {before.id} was edited while it was built: its {named} changed; it needs review",
                "fields": list(fields),
            },
            story_id=story_id, card_id=before.id,
        )
        return (
            compose_edited_while_running(
                run_id=self._comments.run_id, card_id=before.id, fields=fields, title=now.title,
                description=now.description,
            ),
        )
```

7d. In the docstring of `run`, replace the sentence at lines 126-129 that begins "A `done` drive is recorded `done`"
up to and including "nothing else changed." — exactly this text:

```
        drive's phase with its detail and the comment's warnings appended. A `done` drive is recorded `done`, then its
        done comment is posted on the subtask card (its branch the started row's, `(resumed at <phase>)` only when the
        walk continued from a checkpoint), the comment's warnings kept for every later outcome. A board refusal of any
        comment is one more warning, nothing else changed. The story card gets no comment when the lane ends `done`.
```

with:

```
        drive's phase with its detail and the comment's warnings appended. A `done` drive is recorded `done`, then its
        card and its story's card are read from `board` once more, with or without a `watch` alike and without asking
        it; `escalated` and `stopped` drives read nothing again. When the card's title or description differs from the
        read before the drive, one `warning` notice `card_edited_while_running` is recorded at the card, its `text`
        `card <card id> was edited while it was built: its <fields joined with ' and '> changed; it needs review` and
        its `fields` those that differ, title before description, a missing description reading as `""`. Then its done
        comment is posted on the subtask card (its branch the started row's, `(resumed at <phase>)` only when the walk
        continued from a checkpoint) and, after it, when the card's text changed, the review comment naming the
        changed fields, each comment's warnings kept for every later outcome. The card stays `done` and the lane goes
        on. A board refusal of any comment is one more warning, nothing else changed. The story card gets no comment
        when the lane ends `done`.
```

Keep every line at most 120 characters (the file's limit); the paragraph "For each remaining subtask in order, its
card and its story's card are read" stays as it is.

- [ ] **Step 8: Run the new tests and the watch test**

Run:
`timeout 600 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py -k "edited_while_it_runs or untouched_card or escalated_card_is_not_read or review_comment_the_board_refuses or whatever_the_board_says"`

Expected: every new test PASSes; `test_a_card_in_hand_is_driven_to_its_end_whatever_the_board_says` FAILs at line
1580 only, the right-hand list missing the review comment of `s1` (`changed: title`). If it fails anywhere else or
with any other difference, stop and report it.

- [ ] **Step 9: Strengthen the assertion at line 1580**

In `test_a_card_in_hand_is_driven_to_its_end_whatever_the_board_says`, replace:

```python
    assert posted(w)["s1"] == [done_comment(lane, "s1")]
```

with (this line only; the seeded `s1` has no description):

```python
    assert posted(w)["s1"] == [done_comment(lane, "s1"), review_comment(lane, ["title"], "s1 renamed", None)]
```

Every other assertion of that test stays as it is.

- [ ] **Step 10: Run the whole test file and the linters on the two files**

Run:
`timeout 900 uv run pytest -q -n 4 tests/modules/runs/application/services/test_lane_service.py`
Expected: all PASS. If an existing test other than the one of Step 9 fails, stop and report it (spec section 6).

Run: `uv run ruff check unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py`
Expected: no findings.

Run: `uv run xarch check --strict`
Expected: no findings. If `no-duplicates` flags `_read_again` against `_unless_stale`, extract their common
`record_notice` call into one private method of `LaneService`,
`_notice(self, code: str, text: str, fields: Sequence[str], *, story_id: str, card_id: str) -> None` that records
`{"code": code, "text": text, "fields": list(fields)}` as a `warning`, and call it from both; do not loosen the guard.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): a card edited while it was built gets a notice and a review comment after its done comment"
```

(The commit needs the `Plan-Hash` trailer of this plan when made by hand, as every card branch commit does.)

---

### Task 2: a second read the board refuses is one warning, the card staying done

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py` (imports line 27, the call in `_run_subtask`,
  `_read_again`, the docstring sentence written in Task 1)
- Test: `tests/modules/runs/application/services/test_lane_service.py` (end of the file)

**Interfaces:**
- Consumes: from Task 1, `LaneService._read_again(self, story_id: str, before: Card, repo_dir: Path) ->
  tuple[Comment, ...]`; test helpers `notices(lane, code)` with `EDITED`, `outbox(w)`, `ended(lane, finished)`,
  `without_the_subtask(w)`, `without_the_story(w)`, `BLOCKED`, `BLOCKED_DETAIL`.
- Produces: `LaneService._read_again(self, recorder: StoryRecorderService, story_id: str, before: Card, repo_dir:
  Path) -> tuple[Comment, ...]`; a `BoardError` of either read becomes the warning
  `could not read <subtask id> again after its walk: <str(error)>` on `recorder`.

- [ ] **Step 1: Write the failing tests at the end of the test file**

Append:

```python
@pytest.mark.parametrize("change, unread", [
    pytest.param(without_the_subtask, "s1", id="the card"),
    pytest.param(without_the_story, S, id="the story"),
])
def test_a_board_that_cannot_be_read_after_the_walk_is_a_warning_and_the_card_stays_done(change, unread):
    w = a_board()
    playing(w, calls={launch_at("s1", "implement"): partial(change, w)})
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        ended(lane, finished)

    with pytest.raises(BoardError) as gone:
        w.app.ports.runs.board.show(w.ids[unread], repo_dir=w.repository)
    end = finished[w.ids[S]]
    assert [each for each in end.warnings if each.startswith("could not read")] == [
        f"could not read {w.ids['s1']} again after its walk: {gone.value}",
    ]
    assert lane.stored()["s1"] == "done"
    assert w.ids["s1"] in end.completed
    assert end.subtask != w.ids["s1"]
    keys = [key for key, _ in outbox(w)]
    assert f"{lane.run_id}/{w.ids['s1']}/done" in keys
    assert not any("/edited:" in key for key in keys)
    assert notices(lane, EDITED) == []


def test_a_card_deleted_before_its_escalation_is_not_read_again():
    w = a_board()
    playing(w, {"review": [BLOCKED]}, calls={launch_at("s1", "implement"): partial(without_the_subtask, w)})

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(StopSignal(), {})

    escalated = caught.value.outcome
    assert (escalated.kind, escalated.subtask, escalated.failed_phase, escalated.detail) == (
        "escalated", w.ids["s1"], "review", BLOCKED_DETAIL,
    )
    assert not any(each.startswith("could not read") for each in escalated.warnings)
    assert [key for key, _ in outbox(w)] == [f"{lane.run_id}/{w.ids['s1']}/escalated:{lane.token}"]
    assert notices(lane, EDITED) == []
```

Notes for the engineer:
- In case `the card`, `s1` is gone, so its done comment is refused (one more warning) and the repair of its mark may
  warn too; the test asserts on the `could not read` warning only, not on the whole tuple. The lane goes on to `s2`;
  whatever its outcome kind, `s1` is completed and not the subtask the lane ended on.
- In case `the story`, `without_the_story` moves `s1` under `M` and deletes `S` with `s2`; the re-read of `s1`
  succeeds and the story's read fails, so the warning still names `s1`. The lane then escalates at `s2` (its card is
  gone), which `ended` puts in `finished`.
- Do not call `posted(w)` in these tests: listing the comments of a deleted card raises.
- The expected message is built from the board's own `BoardError`, so the test does not hard-code its wording.

- [ ] **Step 2: Run the new tests to verify they fail**

Run:
`timeout 600 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py -k "cannot_be_read_after_the_walk or deleted_before_its_escalation"`

Expected: both cases of `test_a_board_that_cannot_be_read_after_the_walk_is_a_warning_and_the_card_stays_done` FAIL:
the `BoardError` of the second read takes the generic path, so the lane escalates at `s1` with detail
`BoardError: ...` and no `could not read` warning. `test_a_card_deleted_before_its_escalation_is_not_read_again`
PASSes already (an escalated drive reads nothing again).

- [ ] **Step 3: Catch the `BoardError` of the second read**

3a. In `lane_service.py`, change the import line

```python
from unlit.modules.runs.domain.errors import BaseFailed
```

to:

```python
from unlit.modules.runs.domain.errors import BaseFailed, BoardError
```

3b. In `_run_subtask`, change

```python
        review = self._read_again(story_id, card, repo_dir)
```

to:

```python
        review = self._read_again(recorder, story_id, card, repo_dir)
```

3c. Replace the first three lines of `_read_again`:

```python
    def _read_again(self, story_id: str, before: Card, repo_dir: Path) -> tuple[Comment, ...]:
        now = self._board.show(before.id, repo_dir=repo_dir)
        self._board.show(story_id, repo_dir=repo_dir)
```

with:

```python
    def _read_again(
        self, recorder: StoryRecorderService, story_id: str, before: Card, repo_dir: Path,
    ) -> tuple[Comment, ...]:
        try:
            now = self._board.show(before.id, repo_dir=repo_dir)
            self._board.show(story_id, repo_dir=repo_dir)
        except BoardError as error:
            recorder.add_warnings([f"could not read {before.id} again after its walk: {error}"])
            return ()
```

The rest of `_read_again` (from `fields = changed_fields(before, now)`) stays as Task 1 wrote it. Only `BoardError`
is caught; any other exception keeps the generic path of `run`.

3d. In the docstring sentence Task 1 wrote, replace

```
        changed fields, each comment's warnings kept for every later outcome. The card stays `done` and the lane goes
        on. A board refusal of any comment is one more warning, nothing else changed. The story card gets no comment
        when the lane ends `done`.
```

with:

```
        changed fields, each comment's warnings kept for every later outcome. A `BoardError` of either read is one
        warning `could not read <card id> again after its walk: <message>`, nothing compared, recorded or posted for it
        beyond the done comment. The card stays `done` and the lane goes on. A board refusal of any comment is one more
        warning, nothing else changed. The story card gets no comment when the lane ends `done`.
```

Keep every line at most 120 characters.

- [ ] **Step 4: Run the new tests to verify they pass**

Run:
`timeout 600 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py -k "cannot_be_read_after_the_walk or deleted_before_its_escalation or edited_while_it_runs"`

Expected: all PASS.

- [ ] **Step 5: Run the whole test file and the linters**

Run: `timeout 900 uv run pytest -q -n 4 tests/modules/runs/application/services/test_lane_service.py`
Expected: all PASS. An existing test failing for a card nobody changed is the card's stop condition: stop and report.

Run: `uv run ruff check unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py`
Expected: no findings.

Run: `uv run xarch check --strict`
Expected: no findings.

Run: `git diff --stat main...HEAD -- unlit tests` (or against the branch's base) and check that only the two files
changed and the total stays near 300 lines.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): a card the board cannot read again after its walk is a warning and stays done"
```

(The commit needs the `Plan-Hash` trailer of this plan when made by hand.)

---

## Self-review against the spec

- 3.1 second read after `subtask_done`, card then story, same `repo_dir`: Task 1 7b/7c. Done comment composed and
  posted as today: 7a/7b. `escalated`/`stopped` read nothing: unchanged paths raise before 7b; pinned by
  `test_an_escalated_card_is_not_read_again` and `test_a_card_deleted_before_its_escalation_is_not_read_again`.
- 3.2 notice payload and order (recorded before the done comment is posted, review comment after it): 7b/7c, tests 1
  and 5; row stays `done`, outcome kind unchanged: test 1.
- 3.3 `BoardError` of either read, one warning naming the subtask, done comment still posted, no stop: Task 2, test 3
  (both reads); other exceptions keep the generic path: only `BoardError` caught (3c).
- 3.4 with or without a watch: test 1 (no watch) and line 1580 (watch), Task 1 Step 9.
- 3.5 the run's own writes never flag a card: test 2 (`untouched`) and every existing clean-walk test.
- 3.6 docstring: Task 1 7d, Task 2 3d.
- Section 4 shape: tuple of comments, one private helper, imports, no new file or public name: Tasks 1-2.
- Section 5 tests 1-4 and the helper `edited_notices` replaced by the generalized `notices(lane, EDITED)` (a one-line wrapper would be a pass-through): Task 1 Steps 1-3, Task 2 Step 1.
  Test 4's deleted case is its own test (`posted(w)` cannot list a deleted card), asserting no `could not read`
  warning and only the escalation comment queued.
- Section 6: Task 1 Steps 5, 8, 9.
- Section 9 review focus: items 1-5 mapped in Review Focus above.
- Placeholders: none. Names: `_read_again`, `notices`, `edited_notice`, `review_comment`,
  `REWORDED`, `EDITED`, `STALE` used consistently.

---

# Spec (prepended): 5.2 runs: a card edited while it was built is flagged for review: design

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
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text fb740740 -->
