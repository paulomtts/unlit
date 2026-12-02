# AUD.1.3 tests: no wall-clock assertion in the tests

Card `e3a5abae`, the third subtask of story S1 ("The three meta-tests", `5d0c205a`) of the audit milestone (`c2ae8a53`,
"Audits: three axes, three meta-tests, and a run of them when a milestone finishes"). The milestone has no design
document under `docs/superpowers/specs/`; its card description is the parent design and is cited below as "milestone
l. N" (the lines of `brd show c2ae8a53-d192-4ef0-afd7-c08e03663982`'s `description`). The story card says only:
"Mechanical checks that run on every gate through `uv run pytest -q`, in `tests/architecture/`." The sibling specs
`docs/superpowers/specs/aud-1-1-tests-every-42bb1425.md` (AUD.1.1) and
`docs/superpowers/specs/aud-1-2-tests-every-2fde2a40.md` (AUD.1.2, the card this one is blocked by) set the shape this
card follows.

This card adds one guard test under `tests/architecture/`, one shared wait helper, its write-up and a row in
`docs/project/testing.md`, and moves the one wall-clock deadline loop in `tests/` into that helper. It changes nothing
under `unlit/`, nothing in the profile, nothing under `tests/scenario/`, and no assertion of an existing test.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| Three meta-tests live in `tests/architecture/`, so `uv run pytest -q` runs them on every card and on integrate; this card is the third: "no wall-clock assertion in `tests/`" | milestone l. 10; story S1 |
| The test-quality axis names "no wall-clock budgets" as a check; this card makes it mechanical | milestone l. 7 |
| What `xarch` can enforce, `xarch` enforces; no check here repeats a profile check (`never-use` covers clock reads in the app's pure parts and their unit tests, not a test's assertions, `docs/project/testing.md` l. 377) | milestone l. 3; card |
| Scan `tests/`, not `tests/scenario/` (frozen); flag an `assert` whose expression involves `time.monotonic()`, `time.time()`, `time.perf_counter()`, `datetime.now()` differences, or a `*_seconds`/`elapsed`/`duration` comparison against a literal budget; report each offender with file and line | card |
| A polling loop with a deadline that waits for a thread is allowed only through one named helper; add one shared helper in `tests/fakes/` or the place `xarch where` gives, and make the existing ones use it | card |
| Fix a real offender by counting work or injecting the clock; never loosen the test | card |
| The guard tier reads the source tree and fails on a rule, whatever the app does; it lives in `tests/architecture/` | `docs/project/testing.md` l. 44, l. 102-105 |
| A guard the project adds itself is a check under `tests/architecture/`, written up from `artifacts/guards/_template.md` | `docs/project/testing.md` l. 402 |
| A test under `tests/architecture/` is shaped like `tests/architecture/test_rules.py`; in practice like its siblings `test_findings_name_their_closing.py` and `test_map_rows_name_real_tests.py` (module docstring `Guard: ...`, `PROJECT = Path(__file__).parents[2]`, private pure helpers, one guard test with one `assert problems == [], "\n".join(problems)`, then a `pytest.param` table proving the reader) | card; `tests/architecture/test_findings_name_their_closing.py` l. 1-69 |
| A table test: one function, every row a `pytest.param(..., id="<sentence stating the outcome>")`, no branch or loop in the body | `docs/project/testing.md` l. 188-197 |
| Where a test helper lives is listed in `docs/project/testing.md` section 8.1 | `docs/project/testing.md` l. 303-310 |
| `tiers`: only a test whose tier tests `application/ports/` imports `tests/fakes/`; no file of the app or tests imports a `_` name from another (`private-imports`) | `docs/project/testing.md` l. 378, l. 400 |
| No `#` comments in Python under `unlit/` and `tests/`; contract-only docstrings; no wall-clock assertions | card |
| Never loosen the profile, a guard, a gate or an existing test; never edit `tests/scenario/`, `tests/architecture/test_rules.py`, `/home/mtts/Code/agent-manager-pin`, `~/.local`; never `uv tool install` | card; `AGENTS.md` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green when this card ends | card |
| A rule that blocks the work: stop and say so; do not work around it | card; `AGENTS.md` |

## 2. Scope

In scope:

1. `tests/modules/runstore/wait.py` (new): the one sanctioned wall-clock wait, `wait_until` (section 4).
2. `tests/modules/runstore/adapters/test_db_run_store.py`: `_wait_enqueued` waits through `wait_until`; `import time`
   goes (nothing else in the file uses it).
3. `tests/architecture/test_no_wall_clock.py` (new): the guard and the table test of its reader (sections 3, 5, 6).
4. `docs/project/artifacts/guards/no-wall-clock.md` (new): the guard's write-up, from `_template.md`.
5. `docs/project/testing.md` section 8.1: one row for the wait helper.

Out of scope:

- AUD.1.1 (`42bb1425`) and AUD.1.2 (`2fde2a40`), both done: the test-map rows and the findings closings. Their guard
  files are not edited.
- The audit skill, its `CHECKLIST.md` files and `.claude/workflows/audit.js` (stories S2, S3); this card creates nothing
  under `.claude/`. The test-quality axis's judgment checks (a budget the guard's syntax cannot see) belong there.
- `tests/scenario/`: not scanned, not edited.
- Waits that use thread primitives with a timeout (`thread.join(TIMEOUT)`, `event.wait(TIMEOUT)`, as in
  `test_db_run_store.py` l. 237, 249, 253): they read no clock in the test and stay as they are.
- Fake clocks (`_Clock` in `tests/modules/runstore/adapters/test_busy_retry.py` l. 23, `FakeClock` in
  `tests/fakes/fake_clock.py`, the clock of `tests/soak/runstore/test_lease_race.py`): injected clocks are the fix, not
  an offender.
- Budgets written with `timedelta` (`assert d < timedelta(seconds=1)`), with an event loop's `loop.time()`, or reached
  through `getattr`: not detected (section 3, "not seen"); none exists today. The test-quality axis judges them.
- Making `wait_until` importable from outside `tests/modules/runstore/` (section 4 says why it lives there). A second
  module that needs a thread wait is a later card's stop-and-say, not this card's.

## 3. Definitions

The guard reads each file with `ast`, never with a regular expression, so its own table (code held in strings) cannot
flag itself.

- **Scanned file.** Every `*.py` file under `tests/`, recursively, except those under `tests/scenario/`. Its key is its
  path relative to the repository root, with `/` separators (`tests/modules/runstore/wait.py`).
- **Clock name.** A name bound in the file by an import:
  - `import time` or `import time as <x>`: the name `time` (or `<x>`) is a **time module**;
  - `from time import <f>` or `... as <x>`, for `<f>` one of `monotonic`, `monotonic_ns`, `perf_counter`,
    `perf_counter_ns`, `time`, `time_ns`: the bound name is a **clock function**;
  - `import datetime` or `... as <x>`: a **datetime module**;
  - `from datetime import datetime` or `date` (or `... as <x>`): a **datetime class**.
  Imports anywhere in the file count (a function-level import too).
- **Clock read.** A call whose function is one of:
  - `<time module>.<f>` with `<f>` in the clock-function list above;
  - a bare clock function (`monotonic()` after `from time import monotonic`);
  - `<datetime class>.now`, `.utcnow` or `.today`;
  - `<datetime module>.datetime.now|utcnow|today` or `<datetime module>.date.today`.
  `time.sleep`, `time.tzset` (`tests/modules/runstore/domain/test_store_layout.py` l. 55, 61) and `datetime(...)` are
  not clock reads. `clock.monotonic()` on any other object (a fake clock) is not one.
- **Clock-tainted name.** In a scope (the module body, or one function's body without its nested functions), a name
  that is the target (`Name`, or a `Name` inside a tuple or list target) of an `=`, annotated `=`, augmented `=` or
  `:=` whose value contains a clock read or a clock-tainted name, repeated until no new name is added. A nested
  function sees the tainted names of every scope that encloses it, plus its own. So `deadline = time.monotonic() + 5`
  taints `deadline`, and `elapsed = time.monotonic() - start` taints `elapsed`.
- **Budget comparison.** A `Compare` with an ordering operator (`<`, `<=`, `>`, `>=`) where, for one such operator,
  one operand next to it is a `Name` or `Attribute` whose identifier is `elapsed` or `duration` or ends in `_seconds`,
  `_elapsed` or `_duration`, and the other operand next to it is a number literal (an `int` or `float` constant, not a
  `bool`, optionally under a unary `-`). `==`, `!=`, `in`, `is` are never budget comparisons: `assert attempt.duration
  == 4.5` (data on a row, as in `test_db_run_rows.py`), `assert LEASE_STALE_SECONDS == 30`
  (`test_lease_row.py` l. 53) and the tuple equalities of `test_busy_retry.py` l. 172-179 are not flagged. In a chain
  (`0 < elapsed < 1`), each operator is judged with its two neighbours.
- **The helper.** The function `wait_until` defined at the top level of `tests/modules/runstore/wait.py`. Nothing inside
  its body is reported. Anything outside it, in that file or any other, is.
- **Offences.** Outside the helper:
  1. an `assert` whose test contains a clock read or a clock-tainted name: `assert reads the wall clock`;
  2. an `assert` whose test contains a budget comparison: `assert compares a duration with a literal budget`;
  3. a `while` loop whose condition contains a clock read or a clock-tainted name: `deadline loop outside
     wait_until`.
  An `assert` that is both 1 and 2 is reported once, as 1. An offence is reported at the line of its `assert` or
  `while` statement.
- **Not seen** (by design, kept for the audit's judgment): a clock read that reaches an assert through a call's return
  value, an attribute (`self.start`) or another file; a budget compared against a named constant (`elapsed <
  BUDGET`); `timedelta` budgets.

## 4. The wait helper

`tests/modules/runstore/wait.py`, kind "support" by `uv run xarch where tests/modules/runstore/wait.py`. It cannot
live in `tests/fakes/`: `test_db_run_store.py` is a unit-tier test ("fakes: may not import them", `xarch where`;
`tiers`, `testing.md` l. 378), and a wait is no fake of a port. `tests/modules/runstore/` is where its only users are,
and support files there are already shared (`tests/modules/runstore/recordings.py`).

```python
def wait_until(condition: Callable[[], bool], timeout: float, message: str) -> None:
```

Contract: returns as soon as `condition()` is true (checked first, before any clock read, so a condition already true
returns at once); otherwise polls it about every millisecond and fails with `AssertionError(message)` once `timeout`
seconds have passed on `time.monotonic()` with the condition still false. The timeout only expires on failure; a
passing test never depends on how long the wait took. It is the only wall-clock wait in `tests/` outside
`tests/scenario/`.

`_wait_enqueued(store, count)` in `test_db_run_store.py` keeps its name and every call site (l. 433, 448, 710-714, 797,
799, 1057, 1164, 1183, 1543 today) and its body becomes
`wait_until(lambda: store.waiting >= count, TIMEOUT, f"{count} job(s) were never enqueued")`. Same predicate, timeout
and message as today (l. 266-270), so no test's meaning changes. It reads a real thread's progress, so it keeps the real
clock: a fake clock would never advance while the thread runs. A prototype of exactly this change passed
`uv run ruff check`, `uv run xarch check --strict` (no `pass-through` or `dead-code` finding: those apply to the app's
parts, and the helper is reached by the test) and the 312 tests of `test_db_run_store.py`.

## 5. Behaviour of the guard

The guard parses every scanned file and fails when any offence exists. Its single assertion message lists every
offence, one per line, sorted, without duplicates:

```
tests/<path>.py:<line>: assert reads the wall clock
tests/<path>.py:<line>: assert compares a duration with a literal budget
tests/<path>.py:<line>: deadline loop outside wait_until
```

On today's tree (before section 4) it reports exactly one line,
`tests/modules/runstore/adapters/test_db_run_store.py:269: assert reads the wall clock` (the `while` at l. 268 tests
`store.waiting < count`, which holds no clock); after section 4 it reports nothing. No false positive exists today among the cases listed in section 3 (`test_busy_retry.py`,
`test_runs_database.py` l. 147-151, `test_db_run_rows.py`, `test_models.py`, `test_run_replay.py`, `test_lease_row.py`,
`tests/soak/runstore/test_contention.py`, `tests/soak/runstore/test_lease_race.py`, `test_store_layout.py`); the
implementer confirms it by running the guard before section 4 and checking that the line above is the whole report.

## 6. Tests

All in `tests/architecture/test_no_wall_clock.py`, guard tier: it reads the source tree and fails on a rule of the
project, whatever the app does (`testing.md` l. 102-105); `uv run xarch where tests/architecture/test_no_wall_clock.py`
gives "test, guard tier", fakes not importable, test code "from tests/architecture/ only". The reader is private
helpers in the same file around one pure function, so it is tested without the disk:

- `_problems(files: dict[str, str]) -> list[str]`: `files` maps a scanned file's key (section 3) to its source. It
  answers the sorted, de-duplicated report lines of section 5, and reads nothing from the disk. The helper exemption
  matches on the key `tests/modules/runstore/wait.py` and the top-level function name `wait_until`, both module
  constants.

Tests:

1. `test_no_test_asserts_on_the_wall_clock` (standalone, the guard): builds `files` from
   `(PROJECT / "tests").rglob("*.py")` minus `tests/scenario/`, keyed per section 3, then
   `assert problems == [], "\n".join(problems)`. Guard tier: the rule run on the real tree.
2. `test_the_wall_clock_reader_reports_each_budget_and_each_wait_outside_the_helper` (a table,
   `pytest.mark.parametrize("files, problems", [...])`, body `assert _problems(files) == problems`, no branch): proves
   the reader is not vacuous, since test 1 passing on a clean tree proves nothing alone. Guard tier, beside the guard
   it proves; it reads no disk. One `pytest.param` per row, each `id` a lower-case sentence stating the outcome:
   1. `assert time.monotonic() - start < 1.0` is reported as reading the wall clock;
   2. `start = time.perf_counter()` then `assert time.perf_counter() - start < 2` is reported;
   3. `elapsed = time.time() - start` then `assert elapsed < 0.5` is reported once, as reading the wall clock;
   4. `assert elapsed < 0.5` with `elapsed` from no clock (a parameter) is reported as a literal budget;
   5. `assert run.duration <= 2` is reported as a literal budget;
   6. `assert 0 < poll_seconds < 1` is reported as a literal budget;
   7. `assert timeout_seconds > -1` (a unary minus literal) is reported as a literal budget;
   8. `assert (datetime.now(UTC) - before).total_seconds() < 1` after `from datetime import UTC, datetime` is reported;
   9. `import datetime as dt` then `assert dt.datetime.now() > t` is reported;
   10. `from time import monotonic as clock` then `assert clock() < deadline` is reported;
   11. `import time as t` then `while t.monotonic() < deadline:` is reported as a deadline loop;
   12. the `_wait_enqueued` loop of today (a `while` on a predicate, `assert time.monotonic() < deadline` inside, with
       `deadline = time.monotonic() + TIMEOUT`) in a test file is reported once, at its assert line, as reading the
       wall clock: the `while` condition `store.waiting < count` holds no clock, so the loop itself is no offence;
   13. a `while time.monotonic() < deadline:` loop in a test function is reported as a deadline loop;
   14. the same loop and assert inside `wait_until` of `tests/modules/runstore/wait.py` is not reported;
   15. the same loop inside a function of another name in `tests/modules/runstore/wait.py` is reported;
   16. the same loop inside a function named `wait_until` in another file is reported;
   17. a tainted name set in a test and asserted in a nested function is reported;
   18. a name `start` tainted in one test function and an `assert start.wait(TIMEOUT)` on an `Event` named `start` in
       another is not reported;
   19. `assert attempt.duration == 4.5` (equality on data) is not reported;
   20. `assert LEASE_STALE_SECONDS == 30` is not reported;
   21. `assert error.elapsed == pytest.approx(12.075)` on a fake clock's value is not reported;
   22. `clock.monotonic()` on a fake clock object inside an assert is not reported;
   23. `time.tzset()` and `time.sleep(0)` are not reported;
   24. `assert elapsed < BUDGET` (a named constant) is not reported (section 3, "not seen");
   25. code inside a string literal (`"assert time.monotonic() < 1"`) is not reported;
   26. offences from two files come back sorted by file and line, each once.

   Row 12 pins how a real deadline loop reads: its `while` tests the predicate, so only the assert is offence 1. The
   implementer must check row 12's expected line against the parser, not against this text, if the snippet's layout
   differs.

No test asserts on time. Nothing is faked: the reader takes text.

## 7. Documents

- `docs/project/artifacts/guards/no-wall-clock.md`, the template's headings:
  - Refuses: an `assert` in `tests/` (not `tests/scenario/`) that reads the wall clock or compares an `elapsed`,
    `duration` or `*_seconds` value with a literal budget, and a `while` loop on the wall clock, anywhere outside
    `wait_until` in `tests/modules/runstore/wait.py`.
  - Why: a budget fails on a slow or loaded machine and passes on a fast one, so it proves the machine, not the code; a
    deadline loop scattered in tests hides a budget among the waits.
  - Caught by: `tests/architecture/test_no_wall_clock.py`.
  - Standard: review only.
  - When it fires: wait for another thread through `wait_until` (or a `join`/`Event.wait` with a timeout); for a
    budget, count the work (calls, pauses, rows) or inject a clock (`FakeClock`, as `BusyRetry` is given one: see
    `docs/project/engine-test-map/README.md` l. 303); never loosen the guard, never add a second exempt helper.
- `docs/project/testing.md` section 8.1 (l. 305-310): one row, `wait_until(...)` | `tests/modules/runstore/wait.py` |
  the one wall-clock wait of the tests: polls a condition until it holds, fails with a message after a timeout that
  only expires on failure; any other wait uses a `join` or `Event.wait`, and no test asserts on elapsed time
  (`tests/architecture/test_no_wall_clock.py`).

## 8. Done when

- `uv run pytest -q tests/architecture/test_no_wall_clock.py` passes, and with section 4 undone reports exactly the one
  line of section 5.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- `grep -rn "time.monotonic\|perf_counter" tests --include=*.py | grep -v ^tests/scenario/` shows only
  `tests/modules/runstore/wait.py` (and the guard's string table).
- Nothing under `unlit/`, `tests/scenario/`, `tests/architecture/test_rules.py`, the other two
  `tests/architecture/` guards, `pyproject.toml` or the profile changed; nothing under `.claude/` was created; no
  existing test's assertions changed.

## 9. Review focus for the planner

- Rows 3 and 12 (one report per assert even when two offences match; a `while` on a predicate is not a deadline loop):
  the de-duplication is by line and the precedence of offence 1 over 2 must hold.
- Taint by scope (rows 17, 18): a module-wide taint would flag `assert start.wait(TIMEOUT)` in `test_db_run_store.py`,
  where `start` is an `Event`; run the guard on the real tree to catch it.
- Aliased imports (rows 9, 10, 11) and a function-level `import time`: the clock names come from the file's imports,
  not from the spelling `time.`.
- `bool` is a subclass of `int`: `assert ready_seconds > True` must not count as a number literal.
- The helper's exemption is by file key and top-level function name together (rows 14-16); a nested `wait_until` or one
  in another file is not exempt.
