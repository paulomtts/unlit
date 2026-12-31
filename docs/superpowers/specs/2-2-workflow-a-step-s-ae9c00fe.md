# 2.2 workflow: a step's wait holds one place (plan card 11)

Card `ae9c00fe`. Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch
`docs/slot-line-spec` (read with `git show docs/slot-line-spec:<path>`). Line numbers below are of that file. Plan:
`docs/superpowers/plans/2026-12-29-slot-line.md` on the same branch, "Card 11".

## Goal

The line is live. Every wait for a governor slot through `SlotWaitService.holding` names one place in the line of its
class from its first refusal, keeps the same place at every later ask, and gives it up on every way the wait ends.
The suite verdict, which already waits through `holding`, waits in the same line with no code of its own.

## Inherited constraints

- **L1** (design line 27): while a step waits in line, no step refused after it starts before it (unless L4).
- **L7** (design line 33): one place per wait, given up on every way the wait can end: a grant, a stop, an error, the
  death of the process.
- **L11** (design line 37): nothing in `runs.db` changes shape; no new command, option, event kind or exit code. New
  and visible only: the reason `line`, the suffix `; line fault: <error>` in the existing waiting text, and the folder
  `<data dir>/governor/line/`.
- **L13** (design line 39): the verification of a merged base and of the integrated branch waits in the same line.
  Design line 360 and line 511: `SuiteVerdictService.judge` already waits through `holding`, so L13 needs no code,
  one test.
- **L14** (design line 40): a line that cannot be used is not silent: a waiting step shows the error in its waiting
  text.
- **D6** (design line 84): a place is taken at the first ask refused for any reason but `busy`, kept with the same
  number at every later ask, given up by the governor right after a grant, by the wait (`LeaveLine`) when it ends any
  other way, by the kernel when the process dies.
- **D7** (design lines 90-96): an ask names `None` (no place), `NEW_PLACE` (0) or the place a withheld answer gave. A
  place is a process counter never used twice, so leaving a place twice or an unknown place harms nothing.
- **D10** (design line 105): fairness is per step: each wait is a new place.
- **Section 4.7** (design lines 338-361): `_claim` names `NEW_PLACE` first and the answered place after, and leaves the
  place in a `finally` when it is neither `None` nor `NEW_PLACE`. The waiting text's format is unchanged.
- **Section 5** (design lines 372-404): scenarios 1, 2, 3, 6, 7, 8, 15, 17 are the ones this card's code path decides.

Where the card and the design differ, the card is right. They do not differ here.

## What exists already (no change)

- `unlit/modules/workflow/domain/slots.py:4`: `NEW_PLACE = 0`; `SlotAnswer.place` (the place to name next; `None` for a
  grant).
- `StepSlots.claim(kind, ceiling, place=None)` and `StepSlots.leave(place)`; `ResourcesStepSlots` passes the place both
  ways and sends one `LeaveLine`.
- The governor (`GovernorService._take`, `_in_process`): a grant leaves `cmd.place` itself; a `busy` answer gives back
  `cmd.place` unchanged (so a first `busy` answers `NEW_PLACE`, design scenario 15); a withheld answer whose ask named
  a place carries `"; line fault: <error>"` while the class's line has a fault. With the governor off, a claim is
  granted with no slot and nothing of the line is read.
- `slot_waiting_detail` prints the reason verbatim, so the fault suffix and the reason `line` reach the waiting text
  with no change.
- The line folder of a wired test app is `DATA / "unlit" / "governor" / "line"`, a class folder `.../line/gate`, a
  ticket `<n>.lock` numbered one above the highest there (the first ticket in an empty sandbox is `1.lock`). A ticket's
  file stays after its place is left; it is removed later by an ask that counts it and finds it dead.

## Observable behavior

### `unlit/modules/workflow/application/services/slot_wait.py`

1. `SlotWaitService._claim` keeps its signature. Its first claim is `self._slots.claim(kind, ceiling, NEW_PLACE)`;
   every later claim of the same wait names the `place` the previous answer gave. `place` is updated right after each
   claim returns, before any notice is recorded.
2. The whole loop sits in `try` / `finally`; the `finally` calls `self._slots.leave(place)` exactly once when `place` is
   truthy, i.e. never for `None` (after a grant, or a withheld answer holding no place) and never for `NEW_PLACE` (no
   place taken yet, e.g. a first ask answered `busy`).
3. The body of the loop is unchanged: the `governor_limit` notices, the give-back of a hold when a notice or
   `waiting(None)` raises, `waiting(None)` after a wait, the return on a grant, the waiting text shown only when it
   changes, the stop check and `SLOT_INTERRUPTED_DETAIL`, `SlotWaitInterrupted(seat.phase)`, `sleep(SLOT_POLL)`.
4. Consequences a caller can rely on:
   - a wait granted at the first ask takes no place and makes no line folder (scenario 1);
   - a withheld wait holds exactly one place (one ticket) for its whole duration (scenario 2);
   - a granted wait holds no place while its block runs (scenario 6);
   - a wait ended by a stop, by `waiting` raising, by the sleeper raising (also `KeyboardInterrupt`), by a limit
     notice of a withheld claim raising, or by a later claim raising `SlotsRefused`, gives its place up before the
     exception leaves `holding` (scenarios 7, 8); the exception propagates unchanged;
   - a claim that raises keeps the previous answer's place, so it is still left;
   - a line that cannot be used never fails the wait: the step shows `...(limit; line fault: <error>)` and still starts
     once a slot is free (scenario 17, L14).
5. The docstring of `holding` gains, without dropping any existing promise: a withheld step keeps one place in the line
   of its class from its first refusal, and gives it up when the wait ends, by a grant, a stop or any error.

### `unlit/modules/workflow/application/services/suite_verdict_service.py`

6. Only the docstring of `judge` changes: it says the suite waits in the same line of `gate` slots as every step (one
   place from its first refusal, given up when the wait ends). No code changes.

### Error paths

- The leave in the `finally` raises nothing for a place unknown or already left (port contract); it is the last thing
  the wait does, so the original exception or the hold is what the caller sees.
- `SlotsRefused` or `ValueError` from the first claim: `place` is still `NEW_PLACE`, nothing is left, the error
  propagates, nothing held (as today).

## Must not change

The waiting text's format and when it is recorded; `SLOT_POLL`; `SlotWaitInterrupted`; `agent_runner.py`,
`step_runner.py`; every existing assertion of `test_slot_wait.py`, `test_agent_runner.py`, `test_step_runner.py`,
`test_walk_task.py` and `test_verify_suite.py`, their texts and their counts of sleeps (each has one waiter and a
working line, so it reads `limit`, `project ceiling` or `busy` with no suffix). No file outside the four of the card.
Nothing in `tests/fakes/`, no fake of the line, no change to `runs.db`, events, commands, options or exit codes.

**Stop and report** if an existing test of those five files fails. Do not edit it.

## Tests

Tier for all of them: the application (use-case) tier under `tests/modules/workflow/application/`. Why: the behavior
is the wait's use of the real governor and the real line files, wired as `bootstrap/` wires them (`wired_app(...,
governed=True)` over `fake_edges()`); only edges (host files, sleeper, clock, journal store under the sandbox) are
faked. A unit test with a fake `StepSlots` would prove nothing about the line, and the card forbids a fake of it.
Each process-level property (kernel freeing a ticket on death) belongs to card 1.10, not here.

Conventions for all new tests: added to the end of the files, no existing test or helper edited; no `#` comments; no
sleeps and no wall clock; files only under the sandbox; a parametrised test has every row a `pytest.param` with an
`id`. "Gives the place up" is always proved the same way: once the slot is free, another app's
`slots.claim("gate", None, NEW_PLACE)` is granted (`hold is not None`), never answered `line`; its hold is released
after.

### Helpers added to `test_slot_wait.py`

- `LINE = DATA / "unlit" / "governor" / "line"` (the line folder of the wired app).
- `class ActingSleeper(FakeSleeper)`: records every sleep as `FakeSleeper` does, then runs `actions[n]` at its n-th
  sleep (0-based) when `actions` has one. `fake_edges(sleeper=...)` replaces the default sleeper, and
  `service(app, fakes)` sleeps on `fakes.sleeper`; since `governed(config)` builds its own fakes, the test either
  builds `write_machine(config)`, `fake_edges(sleeper=ActingSleeper())` and `wired_app(fakes, governed=True)` itself,
  or a new helper does it; the actions are set once the apps exist. An action may raise; the exception leaves
  `sleep`.
- `def free_ask(app) -> str | None`: through `app`'s port, `claim("gate", None, NEW_PLACE)`; on a grant release the
  hold and answer `None`; on a refusal leave the answered place (when truthy) and answer the reason. Used to prove
  "granted, never `line`".

### `tests/modules/workflow/application/services/test_slot_wait.py`

1. `test_a_waiting_step_keeps_one_place_until_it_is_granted`: `fixed(2, 1)`, a busy gate in another app; a sleeper
   that at each of its first three sleeps records `sorted(os.listdir(LINE / "gate"))` and at the third releases the
   holder. Then: every recorded listing is `["1.lock"]`, sleeps are `[5.0] * 3`, `told == [WITHHELD, None]`, the
   block ran once.
2. `test_a_later_step_does_not_take_the_slot_the_waiting_step_is_first_for`: `fixed(2, 1)`, busy gate; at the first
   sleep the holder releases and asks with `NEW_PLACE`: its answer is withheld with reason `line` (recorded; its place
   left after). Then the wait is granted at its next ask: sleeps `[5.0]`, `told == [WITHHELD, None]`, block ran.
   (Design scenario 3, L1.)
3. `test_a_granted_step_holds_no_place_while_it_runs`: `fixed(2, 2)`, two busy gates in two other apps; at the first
   sleep the first holder releases; the wait is granted. Inside the block the second holder releases and
   `free_ask(...)` answers `None` (granted, not `line`). (Scenario 6.)
4. `test_a_stop_gives_the_place_up`: `fixed(2, 1)`, busy gate, `stop=asked()`: `SlotWaitInterrupted` is raised, the
   block not run; then the holder releases and `free_ask(other)` is `None`. (Scenario 7.)
5. `test_an_error_while_waiting_gives_the_place_up`, parametrised, each row raising a distinct exception that
   `pytest.raises` catches with `raised.value is failure`; afterwards the holder releases and `free_ask(other)` is
   `None`; the block never ran:
   - id `the waiting callback raises`: `fixed(2, 1)`; `waiting` raises `RuntimeError` at `WITHHELD`;
   - id `the sleeper raises an interrupt`: `fixed(2, 1)`; the sleeper raises `KeyboardInterrupt` at its first sleep;
   - id `a limit notice of a withheld claim raises`: `adaptive()` (fixed mode gives no limit changes); `monkeypatch`
     of `app.ports.workflow.journal.record_notice` to raise `RuntimeError` (as
     `test_a_limit_notice_raising_after_a_grant_gives_the_slot_back_once` does);
   - id `a later claim is refused`: `fixed(2, 1)`; `monkeypatch` of `app.ports.workflow.slots.claim` with a wrapper
     that calls the real `claim` on its first call and raises `SlotsRefused("...")` on its second.
   (Scenario 8.) The row's setup may be a small callable taking `(app, fakes, monkeypatch)` and returning the
   `waiting` callback and the expected exception; one test function, one table.
6. `test_a_wait_that_was_never_refused_makes_no_line_folder`: `fixed(2, 1)`, no holder; the block runs with no sleep,
   and `LINE` does not exist afterwards. (Scenario 1.)
7. `test_a_line_fault_shows_in_the_waiting_text`: `fixed(2, 1)`; before the wait, `LINE.parent` is made and a regular
   file is written at `LINE`; busy gate; the sleeper releases the holder at its first sleep. Then: `told` has two
   entries, the first starting with `"waiting for a gate slot: 1 running, limit 1 (limit; line fault: "` and ending
   with `")"`, the second `None`; the block ran; sleeps `[5.0]`. (The error text after the prefix is the OS's and is
   not pinned.) (Scenario 17, L14.)

### `tests/modules/workflow/application/test_verify_suite.py`

8. `test_a_suite_waits_in_line_behind_a_step_that_asked_first`: `wired(commands=[(["pytest"], GREEN)], folders=[WT],
   governed=fixed(2, 1), sleeper=ReleasingSleeper())`; a holder app holds the gate; a step app asks
   `claim("gate", None, NEW_PLACE)` first and is withheld with a place. The `ReleasingSleeper`'s first action releases
   the holder and sets the next action (its `release` is replaced before it runs, so an action can set the next one);
   that next action, at the second sleep, is the step asking again with its place and being granted, recording
   `ran(w)` at that moment, then the third releases the step's hold. Then: the step's grant came with `ran(w) == []`
   (the suite had not run), the suite's verdict is `SuiteVerified()`, the suite ran once, sleeps `[5.0] * 3`, and the
   gate slots are free afterwards (`gates_free(w)`). (L13, scenario 3.) If a cleaner order of actions gives the same
   proof with fewer sleeps, the planner may use it; the asserted facts are: the step asked first, the slot freed while
   both waited, the step started before the suite.

## Out of scope

- The README (card 3.1); the place in `unlit status`; a shorter poll.
- Real processes in line, kernel freeing a ticket, frozen waiters (card 1.10, plan card 12).
- Anything in `unlit/modules/resources/`, the port, the adapter or the domain (cards 1.x and 2.1, done).
- `agent_runner.py`, `step_runner.py`, the waiting text's logic.

## Size

About 170 changed lines by `git diff -M --numstat` (code about 15, tests about 155). Stop and report at 350; the split
would be: code plus `test_slot_wait.py` tests 1-4 and 6 in one card, tests 5, 7 and the suite test in the next.

## Handoff to the planner

One task is natural (the code change is ~15 lines and every test exercises it); a planner may split it into two
tasks where a reviewer could reject one alone:

- **Task 1:** `slot_wait.py` (`_claim`, `holding` docstring) with tests 1, 2, 3, 4, 6, 7 and the `ActingSleeper` /
  `free_ask` / `LINE` helpers in `test_slot_wait.py`. Before the code, tests 1, 2, 4 and 6 fail or pass as follows:
  1 fails (no `1.lock`), 2 fails (the other's ask is granted, not `line`), 3 and 4 and 6 pass already (nothing holds a
  place yet), 7 fails (no suffix). The planner states this so the red step is honest.
- **Task 2:** the parametrised error test (5), the suite docstring and the suite test (8). Test 5 passes already
  before the code for the same reason as 4; it pins the `finally`. Test 8 fails before the code: a suite that names
  no place is decided without the line, so it takes the freed slot at its next ask and the step's later ask reads
  `limit`.

Step rule: inside a step run only
`uv run pytest -q tests/modules/workflow/application/services/test_slot_wait.py tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_walk_task.py tests/modules/workflow/application/services/test_step_runner.py tests/modules/workflow/application/services/test_agent_runner.py`,
`uv run ruff check` and `uv run xarch check --strict`. Never the whole suite; the verify step runs the gates.

## Review focus (inputs the tests above do not cover)

1. A first ask answered `busy` (gate lock held): the answer's place is `NEW_PLACE`, the next ask names `NEW_PLACE`
   again, nothing is left. Covered by `if place:`; no test forces `busy` here.
2. A wait whose claim raises after the line gave a new place inside the governor: the governor gives that place up
   itself and the wait leaves the old one; no double leave harms anything (D7).
3. An agent step tried again: a new `holding` call, a new place at the back (D10, scenario 25).
4. The governor off: `NEW_PLACE` is sent, the grant answers no place, nothing is left, no folder made (existing test
   `test_with_the_governor_off_nothing_is_claimed_or_slept`).
5. A place without a ticket (full disk, scenario 18): the wait shows the fault and its `finally` leaves the place with
   no file touched.
