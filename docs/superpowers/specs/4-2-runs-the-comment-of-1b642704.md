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
