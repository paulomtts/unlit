# 4.7 runs: a held card is one refusal however old its holder's heartbeat is — design spec

Card `2be524c4`, plan card 4.7 (`Plan-Key: live-board-3/refusal-text`). It comes after 4.6b (`17baa41b`, on this
branch as `f5cc2370`), which made a board, a repository or a store that refuses a read a refused read.

**Goal.** Waiting for a card another run holds, or for a card outside the milestone, ends after 30 reads like any
other wait. Today the text of a `ClaimedError` carries the holder's heartbeat age, which changes between two reads, so
the count of refused reads in a row starts again at every read and every read can post one more comment.

## Sources and inherited constraints

The design is `docs/superpowers/specs/2026-12-28-live-board-3-design.md` and the plan is
`docs/superpowers/plans/2026-12-28-live-board-3.md`, both on the local branch `docs/live-board-3-spec` (read with
`git show docs/live-board-3-spec:<path>`). Where they differ from the card, the card is right.

- Design D4, lines 362-366: `BLOCKER_POLL_SECONDS` (60 s) between reads; `BOARD_WAIT_POLLS = 30` reads with the same
  refusal; the count starts again when the refusal changes; `BOARD_WAIT_LIMIT = 240`. "Two refusals are the same when
  `refusal_text` gives the same text: `<error type name>: <message>`, and for a `ClaimedError` the message without the
  holder's pid, host and heartbeat age, which change between two reads." This card builds `refusal_text`.
- Design D4, lines 368-371: the list of refused errors. Unchanged by this card.
- Design D9, lines 408-412: "A card another run holds is a refusal like any other; nothing is parked. The whole run
  starts nothing, the comment names the card and the holder, and after 30 reads the run ends `escalated`."
- Design requirement `R-WAIT`, line 223: the reason is recorded and commented once per distinct refusal; after
  `BOARD_WAIT_POLLS` reads with the same refusal the run ends `escalated`.
- Plan card 4.7: the function, its text, the test names and the stop condition.
- Plan, Rules for every card (from line 45): tests run real code wired as `bootstrap/` wires it, only edges faked,
  nothing added to `tests/fakes/`; no test sleeps or asserts on the wall clock.
- `CLAUDE.md` and `AGENTS.md`: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; temporary
  files only through `tempfile` or `tmp_path`; `uv run xarch where <path>` before a new file.

## Files

- `unlit/modules/runs/application/logic/refusal_text.py` (new; `xarch where` places it in `application/logic`: pure
  functions, no clock, no I/O, imports from the runs domain only; its test is
  `tests/modules/runs/application/logic/test_refusal_text.py`, unit tier)
- `unlit/modules/runs/application/services/replan_service.py` (change)
- `tests/modules/runs/application/logic/test_refusal_text.py` (new)
- `tests/modules/runs/application/services/test_replan_service.py` (three new tests and small local helpers)

No other file changes. `unlit/modules/runs/domain/errors.py`, `tests/modules/runs/application/wired.py` and
`tests/fakes/` are not edited.

## Behaviour

### `refusal_text(error: Exception) -> str`

In `unlit/modules/runs/application/logic/refusal_text.py`. Pure: it reads nothing, writes nothing, never raises for
an exception it is given.

- For any error that is not a `ClaimedError` (of `unlit.modules.runs.domain.errors`), the answer is exactly
  `f"{type(error).__name__}: {error}"`, the text `replan` makes today.
- For a `ClaimedError` (or a subclass), with `kind, _, name = error.key.partition(":")`, the answer is exactly
  ``f"{type(error).__name__}: {kind} {name} is being driven by run {error.run_id}; wait for it, or `unlit pause {error.run_id}`"``.
  For a `ClaimedError` itself that starts `ClaimedError: `. It is built from the error's `key` and `run_id`, never by
  cutting or searching `str(error)`. A key whose name holds a further `:` or a `/` keeps it all after the first `:`
  (for example `branch:lb3/a:b` gives `branch lb3/a:b`).
- Two `ClaimedError`s of one holder (same key, run id, pid, host, heartbeat) built at two different `now` values give
  one text, though their `str` differ. Two holders that differ only in pid, host or heartbeat give one text too.
- The answer never holds the holder's pid, host or heartbeat age.

The docstring states this contract.

### `ReplanService.replan`

`replan` keeps its signature. At the one place a refused read's text is made (today
`text = f"{type(error).__name__}: {error}"` in the `except _REFUSED as error` branch), the text is
`refusal_text(error)`. That one text then feeds everything the call does with a refusal, unchanged otherwise:

- the told set (a text is told once per call),
- the comparison with the last text and the count of refused reads in a row,
- the `board_change_refused` notice's `text`,
- the `detail` of the `compose_board_refused` comment (and so its comment key),
- the answer `PlanRefused(text)`.

So a card held by a live other run whose heartbeat age changes from read to read is one refusal: told once (one
notice, one comment), counted 1, 2, … 30 in a row, and the 30th read answers `PlanRefused` with no pause after it.
A different holder run or a different held key is a different text, and the count starts again as for any changed
refusal.

The `replan` docstring's sentence "its text is `<error type name>: <message>`" becomes: its text is
`refusal_text(error)`: `<error type name>: <message>`, and for a `ClaimedError` the message without the holder's pid,
host and heartbeat age. No other docstring changes contract; `BOARD_WAIT_POLLS` and `BOARD_WAIT_LIMIT` stay as they
are.

### Error paths

Nothing new. Any exception that is not in `_REFUSED` still propagates unchanged; `refusal_text` is called only for a
refused read.

## Tests

### `tests/modules/runs/application/logic/test_refusal_text.py` (unit tier)

Unit tier because `refusal_text` is a pure function of an exception: no store, no board, no clock beyond the `now`
handed to `ClaimedError`. One table test, parametrized with these ids, in the style of
`tests/modules/runs/application/logic/test_replan_comments.py`. `ClaimHolder` comes from
`unlit.modules.runs.domain.claims`, `NOW` from `tests.fakes.edges`.

| id | input | expected |
|---|---|---|
| `a_shape_error` | `CardShapeError("card shape: not one chain")` | `"CardShapeError: card shape: not one chain"` |
| `a_held_card` | `ClaimedError(ClaimHolder("card:c1", "r9", 4242, "elsewhere", NOW - 12 s), NOW)` | ``"ClaimedError: card c1 is being driven by run r9; wait for it, or `unlit pause r9`"`` |
| `a_held_branch` | `ClaimedError(ClaimHolder("branch:lb3/a:b", "r9", 4242, "elsewhere", NOW), NOW)` | ``"ClaimedError: branch lb3/a:b is being driven by run r9; wait for it, or `unlit pause r9`"`` |
| `two_ages_of_one_holder_give_one_text` | one holder, `ClaimedError(holder, NOW + 3 s)` and `ClaimedError(holder, NOW + 25 s)` | the two `refusal_text` equal, and the two `str` differ |

The last row may be its own small test if a table row cannot hold two errors; its name keeps the id.

### `tests/modules/runs/application/services/test_replan_service.py` (service tier, wired)

Service tier because the behaviour is what the real `ReplanService` does over the real resume preflight, the real
store and the real board, wired as `bootstrap/` wires them; only the clock, the pause and the process edge are fakes.
Each test holds a fresh run of `two_stories()` with `w.engine().recorded(pre)` and calls `replan_of(w, pre,
pause=pauses)` with a `Pauses` script; nothing sleeps, nothing reads the wall clock.

The other run's hold is two rows written straight into `w`'s store: `a_lease_row(w, LeaseHolder(OTHER, os.getpid(),
HERE, heartbeat))` of `tests/modules/runs/application/wired.py` writes its lease under the token `their-token`, and a
helper local to `test_replan_service.py` writes beside it the `run_claims` row `(project_id, key, run_id, token,
claimed_at)` = (the project of `w.repository`, `card:<id of a1>`, `OTHER`, `their-token`, the clock's time) through
`w.app.run_store.connect()`, committed. `OTHER` is a run id other than the held run's. The held card is a subtask the
resume preflight would claim (`a1`), so the resume preflight raises `ClaimedError` for it. The heartbeat is always
less than `LEASE_STALE_SECONDS` (30 s) before the fake clock's time, so the holder stays live.

1. `test_a_held_card_whose_holders_heartbeat_age_changes_is_one_refusal` — the hold is written inside the held run;
   the scripted pause, at every pause, advances `w.fakes.clock` by 60 s and writes the lease row again with a
   heartbeat a different number of seconds before the new time (each under 30 s, for example cycling 3, 11, 19,
   27 s), so two reads see two heartbeat ages. Asserts: the answer is `PlanRefused` of
   ``"ClaimedError: card <a1 id> is being driven by run <OTHER>; wait for it, or `unlit pause <OTHER>`"``;
   `pauses.seconds == [60.0] * 29` (thirty reads); exactly one `board_change_refused` notice with that text
   (`refusal_notices(w)`); exactly one refused comment, equal to `refused_body(w, pre, text)` (`refused_comments(w)`).
   It also shows, inside the run, that two direct resume preflights at two heartbeat ages raise `ClaimedError`s whose
   `str` differ, so the test would fail with the old text.
2. `test_a_held_card_never_freed_answers_refused_after_thirty_reads_naming_the_card_and_the_run` — the hold is written
   once, with a heartbeat 12 s before the clock's time, and never changed; the pause is a plain `Pauses()` that does
   not move the clock, so the holder stays live. Asserts: the answer is `PlanRefused(text)` where `text` contains the id of `a1` and `OTHER`, and
   equals `refusal_text` of the `ClaimedError` a direct resume preflight raises; `pauses.seconds == [60.0] * 29`;
   no `board_replan` notice (`replan_notices(w) == []`).
3. `test_a_story_blocked_from_outside_by_a_card_nobody_runs_answers_refused_after_thirty_reads` — inside the held run
   a card outside the milestone `M` is added (open, no run claims it) and story `B` is made blocked by it
   (`added`, `rechained` of `wired.py`). The resume preflight raises `StoryBlockedError`. Asserts: the answer is
   `PlanRefused(text)` with `text` equal to `refusal_text` of the `StoryBlockedError` a direct resume preflight
   raises (it starts `StoryBlockedError: ` and names `B` and the outside card); `pauses.seconds == [60.0] * 29`; one
   notice and one comment.

The existing tests of `test_replan_service.py` stay as they are and keep passing; in particular
`test_each_refusal_of_the_board_is_waited_for` still raises a `ClaimedError` and is waited for.

## Stop condition

Stop, and say so, if a refusal other than `ClaimedError` holds something that changes between two reads of an
unchanged board. Exploration found none: `CensusOrderError`, `DependencyCycleError`, `CardShapeError` and
`StoryBlockedError` are built from ids and titles; `NotResumableError` from the run id and card ids; `ClaimedError` is
the only refusal built with the clock (`board_preflight_service.py` and `milestone_preflight_service.py:171`). The
messages of `BoardError`, `WorkflowStepError` and `RecordsRefusedError` come from adapters; if a test shows one of them
changing between two reads, stop, and say it would split into a card that gives that error its own stable text.

Size: stop and say where it would split if `git diff -M --numstat` exceeds 400 changed lines (specs and plans not
counted); aim at about 210.

## Out of scope

- Moving this run's own claims during a replan (card 4.8).
- Any change to `ClaimedError` or its message (`domain/errors.py` is not edited); `unlit` commands still show the full
  message with pid, host and heartbeat age wherever they show it today.
- New refused errors (`BoardLockError` of D4 belongs to the step that prepares the next round, a sibling card), the
  limits `BOARD_WAIT_POLLS` / `BOARD_WAIT_LIMIT`, the comment's wording (`replan_comments.py`), the escalation of the
  run after `PlanRefused` (the milestone driver's cards).
- Parking: the run does not go on with other stories while a card is held (D9, rejected alternative).
- Nothing stored changes shape: no new field, table, column, migration, event kind, run status, command, option or
  exit code. No `pyproject.toml` or `uv.lock` change.

## Hand-off to the planner

Plan in the writing-plans format. Two tasks are natural: (1) `refusal_text` with its table test; (2) `replan` uses it,
its docstring, and the three service tests. Task 2 consumes `refusal_text(error: Exception) -> str` from
`unlit.modules.runs.application.logic.refusal_text`. In a step run only
`uv run pytest -q tests/modules/runs/application/logic/test_refusal_text.py tests/modules/runs/application/services/test_replan_service.py`,
`uv run ruff check` and `uv run xarch check --strict`; never the whole suite. `xarch` guards to mind:
`dead-code.untested` (the new file is reached by its test), `no-duplicates` (the claim-row helper must not repeat
`a_lease_row`'s statements four times over; keep it short or share the project lookup inside the test file),
`private-imports`.
