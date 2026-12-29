# 4.2 runs: the comment of a refused board, and the run-end line: design

Card `1b642704` (milestone live-board-3, story S4, plan card 4.2, `Plan-Key: live-board-3/replan-comments`).
Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md`, called **LB3** below, and the plan
`docs/superpowers/plans/2026-12-28-live-board-3.md`, called **PLAN**. Neither is in this checkout's tree: read them
with `git show docs/live-board-3-spec:<path>`. Where this spec and LB3 or PLAN differ, the card is right, and this
spec follows the card.

## 1. Goal

A person who reads the milestone card learns why the run waits, what happens next, and what to type when the run
gave up. This card adds two pure texts. Nothing posts the first one yet (card 4.6).

- `compose_board_refused(*, run_id: str, token: str, milestone_id: str, detail: str, polls: int, seconds: float)
  -> Comment` in `unlit/modules/runs/application/logic/replan_comments.py` (new).
- `compose_run_end` in `unlit/modules/runs/application/logic/comments.py` reads an escalated `replan` payload as a
  refused board, with `unlit resume <run_id>` as the next command.

## 2. Inherited constraints

- LB3 requirement table, row `R-WAIT` (line 223): while the board cannot be planned no new card starts; the reason is
  commented once per distinct refusal; the board is read again every `BLOCKER_POLL_SECONDS`; after `BOARD_WAIT_POLLS`
  reads with the same refusal the run ends `escalated` and can be resumed. This card writes that comment's text.
- LB3 row `R-REPORT` (line 226): "a refused end reports them". This card writes the run-end line of a refused end.
- LB3 D4 (lines 360-378): `BLOCKER_POLL_SECONDS` is 60 s, `BOARD_WAIT_POLLS = 30`; two refusals are the same when
  `refusal_text` gives the same text. The comment takes `polls` and `seconds` as arguments, so it states the limit
  the caller uses; it imports no constant.
- LB3 section 7, line 748: notice `board_change_refused`, comment on the milestone card: "the refusal, that no new
  card starts, that the board is read every minute, and `unlit resume <run>` after 30 minutes".
- LB3 6.2, lines 586-591: the replan service queues `compose_board_refused` when a refusal text is not yet told; a
  comment the store refuses to queue is tried again and "posted once, by its key". The key therefore holds a digest
  of the detail and the lease token (card text: the token makes a resumed run post its own).
- LB3 6.2, lines 613-616: the `PlanRefused` end writes
  `integrate_escalated_payload(run_id, IntegrateEscalation(None, (), detail, phase="replan"), warnings)` with
  `completed` added; "only `compose_run_end` reads `phase`". `integrate_escalated_payload`
  (`unlit/modules/runs/application/logic/integrate_escalated_payload.py`) has no `failed_phase` key.
- PLAN "Card 4.2" and the card description: the signature, the key rule, the cut, the run-end line and the test names
  below, verbatim.
- `CLAUDE.md` / card rules: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the
  docstring of every function whose contract changes; no `@` before a name in a comment, commit message or test text;
  at most about 300 changed lines; nothing stored changes shape; existing assertions of `test_comments.py` unedited;
  nothing added to `tests/fakes/`.
- `uv run xarch where unlit/modules/runs/application/logic/replan_comments.py`: `application/logic/` of module
  `runs`, pure functions, no clock and no I/O; may import its own module's `application/logic/` and `domain/`,
  `kernel/`, `kernel/logic/`; tested by the unit tier at
  `tests/modules/runs/application/logic/test_replan_comments.py`. `hashlib` is not in the never-uses list.
- Guard `private-imports`: `_render` and `_unlink` of `comments.py` cannot be imported from another file.

## 3. Behavior

### 3.1 `render`, the public name of `_render`

`comments.py`'s `_render` is renamed `render`, with the same signature, the same behavior and the same docstring
(contract only). Its five callers in `comments.py` call `render`. Nothing else changes in that function. `_unlink`
stays private: `render` already breaks `[[` in the quoted text, which is the only place the refused board's detail
goes.

### 3.2 `compose_board_refused`

`compose_board_refused(*, run_id, token, milestone_id, detail, polls, seconds) -> Comment`. Pure; never raises for
`str` arguments, an `int` `polls` and a `float` `seconds`.

- `card_id` is `milestone_id`.
- `key` is `key(run_id, milestone_id, f"board-refused:{token}:{digest}")`, `digest` the first 12 hex digits of
  `hashlib.sha256(detail.encode()).hexdigest()`. The detail itself is never in the key (it has no bound, and the key
  line is never cut).
- `body` is `render(first, before, last, see=f"unlit status {run_id}", quote=("detail", detail), after=after)` with:
  - `first`: `unlit · board refused · run <run_id>`
  - `before`: one line, `the board cannot be planned; no new card starts until it can.`
  - the quoted line (by `render`): `detail: "<detail with every [[ broken to [ [>"`
  - `after`, three lines:
    - `the board is read again every minute.`
    - `after <polls> reads with this refusal (<minutes> minutes) the run ends escalated.`
    - `once the board is fixed, go on with: `unlit resume <run_id>``
  - `last`: `unlit-key: <key>`

  `<minutes>` is `polls * seconds / 60` written with the `g` format (`30.0` reads `30`, `0.5` reads `0.5`); the word
  stays `minutes` for every value (`1 minutes` is accepted; no plural rule).

Golden body for `run_id="r1"`, `token="tok-1"`, `milestone_id="ms-21f4cf06"`,
`detail="CardShapeError: card c1 has no title"`, `polls=30`, `seconds=60.0`:

```
unlit · board refused · run r1
the board cannot be planned; no new card starts until it can.
detail: "CardShapeError: card c1 has no title"
the board is read again every minute.
after 30 reads with this refusal (30 minutes) the run ends escalated.
once the board is fixed, go on with: `unlit resume r1`
unlit-key: r1/ms-21f4cf06/board-refused:tok-1:9376a91542de
```

(`9376a91542de` is the first 12 hex digits of the sha256 of that detail; the test may compute it with `hashlib` or
hold the literal.)

**The cut.** The body is at most `CAP` (1500) characters. When it would be longer, only the detail is cut: `render`
keeps the detail's head and follows it with its marker `… (truncated; see `unlit status <run_id>`)`, which opens with
`ELLIPSIS`; the first line, the `before` line, the three `after` lines and the key line are whole, and the body is
then exactly `CAP` characters. (A `run_id` so long that the frame lines alone pass `CAP` is `render`'s documented
fallback; the card does not test it.)

**`[[`.** Every `[[` in the detail is broken to `[ [` (by `render`), so the board reads no link. The key's digest is
of the detail as given, before that break.

Docstring of `compose_board_refused` states: what the body says, the key rule, the cut, and the `[[` break.

### 3.3 `compose_run_end`

An `escalated` payload with a `phase` key equal to `"replan"` and no `failed_phase` key is a refused board:

- in place of the line `integrate failed at ...`, the line `the board could not be planned: <detail>` (detail
  read with `str` and every `[[` broken); `the board could not be planned` alone when `detail` is absent or falsy;
- the next command is `unlit resume <run_id>` (not the relaunch command);
- the header, the done count, the escalated card, the parked cards, the integrated branch and the key are as for any
  payload.

Every other payload composes exactly as today, including an escalated payload with any other `phase` (still `integrate
failed at <phase>` with the relaunch command). The docstring of `compose_run_end` says both: the replan reading, and
that every other payload composes as before.

Golden body for `run_end(payload)` of `test_comments.py` with payload
`{"escalated": True, "phase": "replan", "story": None, "files": [], "detail": "StoryBlockedError: story s2 is blocked
by [[s1]]", "run_id": "r1", "completed": ["sub-1", "sub-2"], "total": 5, "warnings": []}`:

```
unlit · escalated · run r1
done: 2 of 5
the board could not be planned: StoryBlockedError: story s2 is blocked by [ [s1]]
next: `unlit resume r1`
unlit-key: r1/ms-21f4cf06/run-end:tok-1
```

## 4. Error paths

- No new exception. Both functions are total over the inputs above.
- An empty `detail` in `compose_board_refused` gives the quoted line `detail: ""` and a digest of the empty string.
- A payload whose `phase` is `"replan"` but which has a `failed_phase` key, or is not `escalated`, is not a refused
  board: it composes as today.

## 5. Tests

All unit tier (`tests/modules/runs/application/logic/`): both functions are pure rules in `application/logic/`, and
`xarch where` names the unit tier as their test home. No fake, no `tmp_path`, no clock.

`tests/modules/runs/application/logic/test_replan_comments.py` (new), one `pytest.mark.parametrize` table in the style
of `test_board_change_comment.py`, ids exactly:

| id | Proves |
|---|---|
| `plain` | the golden body of 3.2, `card_id == "ms-21f4cf06"`, `key == "r1/ms-21f4cf06/board-refused:tok-1:9376a91542de"` |
| `a_long_detail_is_cut` | detail `"[[x]] " * 1000`: body length exactly `CAP`; no `[[` in the body; the detail line starts `detail: "[ [x]] ` and ends with `… (truncated; see `unlit status r1`)`; the first, `before`, three `after` and key lines equal the golden ones |
| `the_key_differs_per_token` | same arguments, tokens `tok-1` and `tok-2`: the two keys differ, and each key line is `unlit-key: <its key>` |
| `the_key_differs_per_detail` | same arguments, two different details: the two keys differ |
| `the_same_detail_gives_the_same_key` | two calls with equal arguments give equal keys (and equal comments) |
| `the_last_line_is_the_key` | for a short and an over-cap detail, `body.split("\n")[-1] == f"unlit-key: {comment.key}"` and the detail text is not in the key |

`tests/modules/runs/application/logic/test_comments.py`: one new case `a_board_that_could_not_be_planned` (a test
function `test_a_board_that_could_not_be_planned`, or a `pytest.param` with that id in a new table) asserting the
golden body of 3.3. No existing case, table or assertion is edited.

The existing cases of `test_comments.py` prove "every other payload composes as today" (notably
`test_run_end_reports_an_integrate_failure`, phase `verify`, and
`test_run_end_names_the_story_an_integrate_conflict_stopped_at`, phase `resolve`) and that the rename of `_render`
changed no text.

Commands of a step (never the whole suite in a step):

- `uv run pytest -q tests/modules/runs/application/logic/test_replan_comments.py tests/modules/runs/application/logic/test_comments.py`
- `uv run ruff check`
- `uv run xarch check --strict`

## 6. Files

- `unlit/modules/runs/application/logic/replan_comments.py` (new): `compose_board_refused`.
- `unlit/modules/runs/application/logic/comments.py`: `_render` renamed `render`; the replan reading in
  `compose_run_end` and its docstring.
- `tests/modules/runs/application/logic/test_replan_comments.py` (new).
- `tests/modules/runs/application/logic/test_comments.py`: one new case.

About 150-200 changed lines.

## 7. Out of scope

- When and by whom the comment is posted, the notice `board_change_refused`, the "told" bookkeeping and the wait
  limits: card 4.6 (the replan service) and the engine cards.
- `refusal_text` (the `detail` the caller passes) and the constants `BOARD_WAIT_POLLS`, `BOARD_WAIT_LIMIT`.
- The `PlanRefused` end that writes the payload, and the run-end total `run_total`: engine cards (4.16 for the total).
- `milestone_status`, the report's `warnings` and every other composer of `comments.py`.
- No stored shape changes: no field, table, event kind, run status, command, option or exit code.

## 8. Stop conditions

- An existing case of `test_comments.py` needs another expected text: stop and report (the card's stop rule).
- The change passes 300 changed lines (`git diff -M --numstat`): stop; it would split into (a) the rename and
  `compose_run_end` with its case, and (b) `replan_comments.py` with its table.
- `xarch` refuses `render` as a public name no test reaches (`dead-code.untested`): every existing composer test
  reaches it through the composers; if the guard still bites, follow its `fix:` line, never loosen the guard.

---

# 4.2 runs: the comment of a refused board, and the run-end line Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the pure text `compose_board_refused` (the milestone-card comment of a board that cannot be planned) and teach `compose_run_end` to read an escalated `replan` payload as a refused board whose next command is `unlit resume <run_id>`.

**Architecture:** Both are pure rules in `unlit/modules/runs/application/logic/`. `comments.py`'s private `_render` becomes the public `render` so the new file `replan_comments.py` can build its body with the same cut and `[[` break as every other composer. `compose_run_end` splits its "escalated with `phase`, no `failed_phase`" reading into a refused board (`phase == "replan"`) and an integrate failure (every other `phase`).

**Tech Stack:** Python 3, `hashlib` (stdlib), pytest (unit tier), ruff, xarch.

**Spec:** `docs/superpowers/specs/4-2-runs-the-comment-of-1b642704.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (guard `no-comments`); tool directives such as `# noqa` stay allowed.
- Docstrings state the contract only (what a caller can rely on), not history or implementation; update the docstring of every function whose contract changes.
- No `@` before a name in a comment, commit message or test text.
- At most about 300 changed lines (`git diff -M --numstat`); spec estimate 150-200.
- Nothing stored changes shape: no field, table, event kind, run status, command, option or exit code.
- Existing assertions of `tests/modules/runs/application/logic/test_comments.py` are never edited; nothing added to `tests/fakes/`.
- `replan_comments.py`: pure, no clock, no I/O; imports only its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`, plus stdlib `hashlib`.
- `CAP` is 1500; the key is `key(run_id, milestone_id, f"board-refused:{token}:{digest}")`, `digest` = first 12 hex digits of `hashlib.sha256(detail.encode()).hexdigest()`; the detail is never in the key.
- `_unlink` stays private; only `_render` is renamed (to `render`).
- A step never runs the whole suite or whole folders; it runs only the two test files named, `uv run ruff check`, and `uv run xarch check --strict`.
- Stop conditions (spec 8): an existing `test_comments.py` case needs another text → stop and report; over 300 changed lines → stop; `xarch` `dead-code.untested` on `render` → follow its `fix:` line, never loosen the guard.

## Review Focus

1. An empty `detail` in `compose_board_refused` must still give a well-formed comment: the quoted line `detail: ""` and the key digest of the empty string (`e3b0c44298fc`). Test: `test_an_empty_detail_is_quoted_empty_and_keyed_by_its_digest` in Task 2.
2. Limits other than 30 × 60 s must state their real minutes with the `g` format (`polls=1, seconds=30.0` → `(0.5 minutes)`; `polls=3, seconds=60.0` → `(3 minutes)`). Test: `test_the_minutes_follow_the_polls_and_seconds` in Task 2.
3. A detail that itself contains `[[` but is short must still be broken in the body while the digest is of the raw detail. Covered by `a_long_detail_is_cut` (body has no `[[`, key digest computed from the raw text) in Task 2.
4. An escalated payload with `phase == "replan"` but no `detail` must read `the board could not be planned` alone, and one with a `failed_phase` key must compose as before. The spec limits `test_comments.py` to one new case, so these are guarded by the code shape in Task 1 (the same `if detail` branch as the integrate line, and `refused` derived from the existing `stopped` condition that already excludes `failed_phase`); the reviewer checks them by reading Step 3 of Task 1.
5. Every other escalated `phase` (`verify`, `resolve`) must keep `integrate failed at …` with the relaunch command. Covered by the unedited existing cases `test_run_end_reports_an_integrate_failure` and `test_run_end_names_the_story_an_integrate_conflict_stopped_at`, run in Task 1 Step 4.

---

## File Structure

- Modify `unlit/modules/runs/application/logic/comments.py`: rename `_render` → `render` (definition and five callers); add the refused-board reading in `compose_run_end` and its docstring.
- Modify `tests/modules/runs/application/logic/test_comments.py`: append one test `test_a_board_that_could_not_be_planned`.
- Create `unlit/modules/runs/application/logic/replan_comments.py`: `compose_board_refused`.
- Create `tests/modules/runs/application/logic/test_replan_comments.py`: the parametrize table with the spec's six ids, plus the two Review Focus tests.

Task 1 lands the rename (which Task 2 imports) together with the run-end reading; Task 2 adds the new composer.

---

### Task 1: `render` public, and the refused-board run-end line

**Files:**
- Modify: `unlit/modules/runs/application/logic/comments.py:66-99` (`_render`), callers at lines 123, 203, 225, 243, 335; `compose_run_end` at lines 280-339
- Test: `tests/modules/runs/application/logic/test_comments.py` (append at end of file)

**Interfaces:**
- Consumes: nothing new.
- Produces: `render(first: str, before: Sequence[str], last: str, *, see: str, quote: tuple[str, str] | None = None, after: Sequence[str] = ()) -> str` in `unlit.modules.runs.application.logic.comments` (same behavior and docstring as the old `_render`). Also existing public names Task 2 uses: `CAP`, `ELLIPSIS`, `key(run_id: str, card_id: str, event: str) -> str`, and `Comment(card_id: str, key: str, body: str)` from `unlit.modules.runs.domain.comment`.

- [ ] **Step 1: Write the failing test**

Append to the end of `tests/modules/runs/application/logic/test_comments.py` (the helpers `run_end`, `RUN`, `RUN_END_KEY` already exist in that file; do not touch any existing line):

```python


def test_a_board_that_could_not_be_planned():
    payload = {
        "escalated": True,
        "phase": "replan",
        "story": None,
        "files": [],
        "detail": "StoryBlockedError: story s2 is blocked by [[s1]]",
        "run_id": RUN,
        "completed": ["sub-1", "sub-2"],
        "total": 5,
        "warnings": [],
    }
    assert run_end(payload).body == "\n".join([
        "unlit · escalated · run r1",
        "done: 2 of 5",
        "the board could not be planned: StoryBlockedError: story s2 is blocked by [ [s1]]",
        "next: `unlit resume r1`",
        RUN_END_KEY,
    ])
```

- [ ] **Step 2: Run test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_comments.py::test_a_board_that_could_not_be_planned`
Expected: FAIL — the body holds `integrate failed at replan: …` and ``next: `unlit run --milestone ms-21f4cf06` `` instead of the two expected lines.

- [ ] **Step 3: Rename `_render` and add the refused-board reading**

3a. In `unlit/modules/runs/application/logic/comments.py`, rename the definition `def _render(` to `def render(` (keep the signature and docstring byte for byte), and change each of its five call sites `body = _render(` to `body = render(` (in `compose_escalated`, `compose_done`, `compose_canceled`, `compose_base_failed`, `compose_run_end`). Check none is left:

Run: `grep -n "_render" unlit/modules/runs/application/logic/comments.py`
Expected: no output.

3b. In `compose_run_end`, replace the docstring and the body from the `integrate_failed = …` line through the end of the `if integrate_failed:` block. The function's full new text is:

```python
def compose_run_end(
    *,
    run_id: str,
    milestone_id: str,
    token: str,
    payload: Mapping[str, Any],
    story_id: str | None = None,
    branch_prefix: str | None = None,
    base_branch: str | None = None,
    workflow: str | None = None,
) -> Comment:
    """The milestone card's run-end comment, read from the milestone run's outcome `payload`. `story_id` is the story
    of a story run: its relaunch is `unlit run --story`, any other run's `unlit run --milestone`, each followed by
    `--branch-prefix`, `--base-branch` and `--workflow` as given (`with_run_flags`).

    The outcome is `canceled` when `canceled` or `cancelled` holds a truthy value, else the first truthy of
    `escalated`, `paused`, `done`, else `ended`. An `escalated` payload with a `phase` key equal to `"replan"` and no
    `failed_phase` key is a refused board: its line is `the board could not be planned`, followed by `: <detail>`
    when `detail` is truthy, and its next command is `unlit resume <run_id>`. An `escalated` payload with any other
    `phase` key and no `failed_phase` key is an integrate failure, whose next command is the relaunch. Lines: the done
    count (`of <total>` when `total` is an `int`), the escalated card, the parked cards, the integrated branch, the
    refused board or the integrate failure, and the next command. Every `[[` of a detail is broken. A payload of any
    shape composes; an unreadable value reads as absent. The key is scoped to the lease `token`.
    """
    if any(payload.get(name) for name in CANCELED_STATUSES):
        outcome = CANCELED
    else:
        outcome = next((name for name in _RUN_OUTCOMES if payload.get(name)), "ended")
    stopped = outcome == "escalated" and "phase" in payload and "failed_phase" not in payload
    refused = stopped and payload["phase"] == "replan"
    integrate_failed = stopped and not refused
    completed = payload.get("completed") or []
    total = payload.get("total")
    lines = [f"done: {len(completed)} of {total}" if isinstance(total, int) else f"done: {len(completed)}"]
    escalation = _escalation(payload)
    if escalation is not None:
        card, phase = escalation
        lines.append(f"escalated: {_ref(card)} at {phase}")
    parked = [_field(row, "subtask") or _field(row, "story") for row in payload.get("stopped") or []]
    parked = [card for card in parked if card]
    if parked:
        lines.append("parked: " + ", ".join(_ref(card) for card in parked))
    integrated = _field(payload.get("integrated"), "branch")
    if integrated:
        lines.append(f"integrated: {integrated}")
    detail = payload.get("detail")
    if refused:
        line = "the board could not be planned"
        lines.append(f"{line}: {_unlink(str(detail))}" if detail else line)
    if integrate_failed:
        story = payload.get("story")
        where = f"{payload['phase']} on {_ref(story)}" if story else str(payload["phase"])
        line = f"integrate failed at {where}"
        lines.append(f"{line}: {_unlink(str(detail))}" if detail else line)
    following = _next_command(
        outcome, integrate_failed=integrate_failed, run_id=run_id, integrated=integrated,
        relaunch=with_run_flags(
            f"unlit run --milestone {milestone_id}" if story_id is None else f"unlit run --story {story_id}",
            branch_prefix, base_branch, workflow,
        ),
    )
    if following:
        lines.append(f"next: {_cmd(following)}")
    comment_key = key(run_id, milestone_id, f"run-end:{token}")
    body = render(
        f"unlit · {outcome} · run {run_id}", lines, f"unlit-key: {comment_key}", see=f"unlit status {run_id}"
    )
    return Comment(card_id=milestone_id, key=comment_key, body=body)
```

`_next_command` is unchanged: a refused board passes `integrate_failed=False` with outcome `escalated`, so it returns `unlit resume <run_id>`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_comments.py`
Expected: PASS, every case (the new one, and all existing cases unchanged, notably `test_run_end_reports_an_integrate_failure` and `test_run_end_names_the_story_an_integrate_conflict_stopped_at`). If an existing case fails, stop and report (spec 8); do not edit it.

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: passes. If it reports `dead-code.untested` for `render`, follow its `fix:` line; never loosen the guard.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/comments.py tests/modules/runs/application/logic/test_comments.py
git commit -m "feat(runs): compose_run_end reads an escalated replan payload as a refused board"
```

---

### Task 2: `compose_board_refused`

**Files:**
- Create: `unlit/modules/runs/application/logic/replan_comments.py`
- Test: `tests/modules/runs/application/logic/test_replan_comments.py`

**Interfaces:**
- Consumes (Task 1): `render(first, before, last, *, see, quote=None, after=()) -> str`, `key(run_id, card_id, event) -> str`, `CAP` (1500), `ELLIPSIS` (`"…"`) from `unlit.modules.runs.application.logic.comments`; `Comment(card_id, key, body)` from `unlit.modules.runs.domain.comment`.
- Produces: `compose_board_refused(*, run_id: str, token: str, milestone_id: str, detail: str, polls: int, seconds: float) -> Comment` in `unlit.modules.runs.application.logic.replan_comments` (card 4.6 posts it).

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/logic/test_replan_comments.py`:

```python
import hashlib

import pytest

from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS
from unlit.modules.runs.application.logic.replan_comments import compose_board_refused

DETAIL = "CardShapeError: card c1 has no title"
MILESTONE = "ms-21f4cf06"
KEY = "r1/ms-21f4cf06/board-refused:tok-1:9376a91542de"
LONG = "[[x]] " * 1000
MARKER = f"{ELLIPSIS} (truncated; see `unlit status r1`)"
GOLDEN = [
    "unlit · board refused · run r1",
    "the board cannot be planned; no new card starts until it can.",
    f'detail: "{DETAIL}"',
    "the board is read again every minute.",
    "after 30 reads with this refusal (30 minutes) the run ends escalated.",
    "once the board is fixed, go on with: `unlit resume r1`",
    f"unlit-key: {KEY}",
]


def digest(detail):
    return hashlib.sha256(detail.encode()).hexdigest()[:12]


def refused(*, token="tok-1", detail=DETAIL, polls=30, seconds=60.0):
    return compose_board_refused(
        run_id="r1", token=token, milestone_id=MILESTONE, detail=detail, polls=polls, seconds=seconds,
    )


def plain():
    comment = refused()
    return (comment.card_id, comment.key, comment.body), (MILESTONE, KEY, "\n".join(GOLDEN))


def a_long_detail_is_cut():
    comment = refused(detail=LONG)
    lines = comment.body.split("\n")
    observed = (
        len(comment.body),
        "[[" in comment.body,
        lines[2].startswith('detail: "[ [x]] '),
        lines[2].endswith(MARKER),
        lines[:2] + lines[3:],
    )
    key_line = f"unlit-key: r1/ms-21f4cf06/board-refused:tok-1:{digest(LONG)}"
    return observed, (CAP, False, True, True, [*GOLDEN[:2], *GOLDEN[3:6], key_line])


def the_key_differs_per_token():
    first, second = refused(token="tok-1"), refused(token="tok-2")
    observed = (first.key, second.key, first.body.split("\n")[-1], second.body.split("\n")[-1])
    tok_2 = "r1/ms-21f4cf06/board-refused:tok-2:9376a91542de"
    return observed, (KEY, tok_2, f"unlit-key: {KEY}", f"unlit-key: {tok_2}")


def the_key_differs_per_detail():
    observed = (refused(detail="first refusal").key, refused(detail="second refusal").key)
    expected = (
        f"r1/ms-21f4cf06/board-refused:tok-1:{digest('first refusal')}",
        f"r1/ms-21f4cf06/board-refused:tok-1:{digest('second refusal')}",
    )
    return (observed, observed[0] != observed[1]), (expected, True)


def the_same_detail_gives_the_same_key():
    first, second = refused(), refused()
    return (first.key, first), (second.key, second)


def the_last_line_is_the_key():
    observed = []
    for detail in (DETAIL, LONG):
        comment = refused(detail=detail)
        observed.append((comment.body.split("\n")[-1] == f"unlit-key: {comment.key}", detail in comment.key))
    return observed, [(True, False), (True, False)]


@pytest.mark.parametrize("case", [
    pytest.param(plain, id="plain"),
    pytest.param(a_long_detail_is_cut, id="a_long_detail_is_cut"),
    pytest.param(the_key_differs_per_token, id="the_key_differs_per_token"),
    pytest.param(the_key_differs_per_detail, id="the_key_differs_per_detail"),
    pytest.param(the_same_detail_gives_the_same_key, id="the_same_detail_gives_the_same_key"),
    pytest.param(the_last_line_is_the_key, id="the_last_line_is_the_key"),
])
def test_compose_board_refused(case):
    observed, expected = case()

    assert observed == expected


def test_an_empty_detail_is_quoted_empty_and_keyed_by_its_digest():
    comment = refused(detail="")

    assert (comment.body.split("\n")[2], comment.key) == (
        'detail: ""', "r1/ms-21f4cf06/board-refused:tok-1:e3b0c44298fc",
    )


@pytest.mark.parametrize("polls, seconds, line", [
    pytest.param(1, 30.0, "after 1 reads with this refusal (0.5 minutes) the run ends escalated.", id="half_a_minute"),
    pytest.param(3, 60.0, "after 3 reads with this refusal (3 minutes) the run ends escalated.", id="whole_minutes"),
])
def test_the_minutes_follow_the_polls_and_seconds(polls, seconds, line):
    assert refused(polls=polls, seconds=seconds).body.split("\n")[4] == line
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_replan_comments.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.replan_comments'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/runs/application/logic/replan_comments.py`:

```python
import hashlib

from unlit.modules.runs.application.logic.comments import key, render
from unlit.modules.runs.domain.comment import Comment


def compose_board_refused(
    *,
    run_id: str,
    token: str,
    milestone_id: str,
    detail: str,
    polls: int,
    seconds: float,
) -> Comment:
    """The milestone card's comment of a board that cannot be planned.

    The body says that no new card starts until the board can be planned, quotes `detail`, says the board is read
    again every minute, that after `polls` reads with this refusal (`polls * seconds / 60` minutes, written with the
    `g` format) the run ends escalated, and names `unlit resume <run_id>` as the command once the board is fixed; its
    last line is `unlit-key: <key>`. The key is `<run_id>/<milestone_id>/board-refused:<token>:<digest>`, `<digest>`
    the first 12 hex digits of the sha256 of `detail` as given, so it differs per lease token and per detail and
    never holds the detail. Every `[[` of the quoted detail is broken to `[ [`. The body is at most `CAP` characters:
    when longer, only the detail is cut, followed by a marker naming `unlit status <run_id>`. Never raises.
    """
    digest = hashlib.sha256(detail.encode()).hexdigest()[:12]
    comment_key = key(run_id, milestone_id, f"board-refused:{token}:{digest}")
    minutes = f"{polls * seconds / 60:g}"
    body = render(
        f"unlit · board refused · run {run_id}",
        ["the board cannot be planned; no new card starts until it can."],
        f"unlit-key: {comment_key}",
        see=f"unlit status {run_id}",
        quote=("detail", detail),
        after=[
            "the board is read again every minute.",
            f"after {polls} reads with this refusal ({minutes} minutes) the run ends escalated.",
            f"once the board is fixed, go on with: `unlit resume {run_id}`",
        ],
    )
    return Comment(card_id=milestone_id, key=comment_key, body=body)
```

Why the cut works with `render`: with a `quote`, `render` first tries the whole body; when it is over `CAP` it builds the frame with an empty quote plus the marker `… (truncated; see `unlit status r1`)`, and keeps `CAP - len(frame)` characters of the (already `[[`-broken) detail, so the body is exactly `CAP` characters and only the detail line changed.

- [ ] **Step 4: Run tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_replan_comments.py tests/modules/runs/application/logic/test_comments.py`
Expected: PASS (10 cases in the new file, all of `test_comments.py`).

- [ ] **Step 5: Lint, architecture and size**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: passes.

Run: `git diff -M --numstat HEAD~1; git diff -M --numstat --cached; git status --short`
Expected: Task 1 + Task 2 together well under 300 changed lines (about 200). If over 300, stop (spec 8).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/replan_comments.py tests/modules/runs/application/logic/test_replan_comments.py
git commit -m "feat(runs): compose_board_refused tells the milestone card why the run waits"
```

---

## Self-review against the spec

- 3.1 rename `_render` → `render`, five callers, `_unlink` private: Task 1 Step 3a.
- 3.2 signature, `card_id`, key with 12-hex sha256 digest, body lines, `g` minutes, cut, `[[` break, docstring: Task 2 Step 3; golden body and all six ids: Task 2 Step 1 (`plain`, `a_long_detail_is_cut`, `the_key_differs_per_token`, `the_key_differs_per_detail`, `the_same_detail_gives_the_same_key`, `the_last_line_is_the_key`). Digest `9376a91542de` was computed with `hashlib` for the golden detail.
- 3.3 refused-board line, falsy detail alone, `unlit resume`, other phases unchanged, docstring says both: Task 1 Step 3b; golden case: Task 1 Step 1.
- 4 empty detail: Review Focus 1, test in Task 2; `failed_phase` / not-escalated payloads: the `stopped` condition (Review Focus 4).
- 5 tests in the unit tier, no fake, no `tmp_path`, no clock; `test_comments.py` gets exactly one new case and no edits: Task 1 Step 1.
- 6 files: exactly the four listed.
- 8 stop conditions: Global Constraints and Task 1 Step 4/5, Task 2 Step 5.
- Placeholders: none. Names consistent: `render`, `key`, `CAP`, `ELLIPSIS`, `Comment`, `compose_board_refused` match across tasks.
- Departure noted: the new test file has two small tests besides the spec's table (Review Focus 1 and 2); the table keeps exactly the spec's ids.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text e8c2f120 -->
