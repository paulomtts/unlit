# AUD.1.3: no wall-clock assertion in the tests — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A guard test under `tests/architecture/` that fails when any test outside `tests/scenario/` asserts on the wall clock, compares a duration with a literal budget, or loops on a deadline outside the one shared helper `wait_until`; and the one existing deadline loop moved into that helper.

**Architecture:** One pure reader, `_problems(files: dict[str, str]) -> list[str]`, parses each file with `ast`, finds the file's clock names from its imports, taints names per function scope, and reports offences; it is proved by a `pytest.param` table with no disk access. The guard runs the reader on the real tree. `tests/modules/runstore/wait.py` holds `wait_until`, the only exempt wall-clock wait; `_wait_enqueued` in `test_db_run_store.py` calls it.

**Tech Stack:** Python 3 standard library `ast`, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/aud-1-3-tests-no-wall-e3a5abae.md` (copied in full below, under "The spec").

## Global Constraints

- Scan `tests/`, not `tests/scenario/` (frozen); report each offender with file and line.
- The guard reads each file with `ast`, never with a regular expression.
- Fix a real offender by counting work or injecting the clock; never loosen the test.
- No `#` comments in Python under `unlit/` and `tests/`; contract-only docstrings; no wall-clock assertions.
- A table test: one function, every row a `pytest.param(..., id="<sentence stating the outcome>")`, no branch or loop in the body.
- Never loosen the profile, a guard, a gate or an existing test; never edit `tests/scenario/`, `tests/architecture/test_rules.py`, the other two `tests/architecture/` guards, `pyproject.toml`, the profile, anything under `unlit/`; create nothing under `.claude/`; never `uv tool install`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green when this card ends.
- A rule that blocks the work: stop and say so; do not work around it.

## Review Focus

1. **Bool literals.** `assert ready_seconds > True` must not count as a number literal (`bool` subclasses `int`); `_is_number` checks `type(...) in (int, float)`. Pinned by the row "a seconds name against a bool is not reported" (Task 1).
2. **Function-level `import time`.** Clock names come from imports anywhere in the file, not only the top. Pinned by the row "a clock read through a function-level import is reported" (Task 1).
3. **Sorting by line as a number.** A report sorted as strings puts `:10` before `:2`; the reader sorts `(key, line, message)` tuples. Pinned by the row "offences of two files come back sorted by file and by line as a number" (Task 1).
4. **Taint leaking across tests.** `start` tainted in one test must not flag `assert start.wait(TIMEOUT)` on an `Event` in another (real case in `test_db_run_store.py`). Pinned by the row "a name tainted in one test is not reported when asserted in another" (Task 1), and by the guard on the real tree (Task 2).
5. **One report per assert.** An assert that both reads the clock and compares `elapsed` with a literal is reported once, as reading the clock (row "an elapsed name from the clock under a literal budget is reported once ..."); a `while` on a predicate is no deadline loop (row "the enqueued wait of today ...") (Task 1).

## Prototype note

Every piece of code in this plan was run before the plan was written: Task 1's file passes `uv run ruff check` and its 28 rows; with Task 2 applied, the guard before the helper reported exactly `tests/modules/runstore/adapters/test_db_run_store.py:269: assert reads the wall clock`, and after it `uv run pytest -q` (7298 passed), `uv run ruff check` and `uv run xarch check --strict` (`OK: no violations`) were green. The prototype was then removed; the tree is as the spec found it.

## File map

| File | Task | Responsibility |
|---|---|---|
| `tests/architecture/test_no_wall_clock.py` (new) | 1, 2 | the reader, its table (Task 1), the guard on the real tree (Task 2) |
| `tests/modules/runstore/wait.py` (new) | 2 | `wait_until`, the one wall-clock wait (xarch kind: support) |
| `tests/modules/runstore/adapters/test_db_run_store.py` | 2 | `_wait_enqueued` calls `wait_until`; `import time` goes |
| `docs/project/artifacts/guards/no-wall-clock.md` (new) | 2 | the guard's write-up from `_template.md` |
| `docs/project/testing.md` | 2 | one row in section 8.1 for `wait_until` |

---

## The spec

### AUD.1.3 tests: no wall-clock assertion in the tests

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

### 1. Inherited constraints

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

### 2. Scope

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

### 3. Definitions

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

### 4. The wait helper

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

### 5. Behaviour of the guard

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

### 6. Tests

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

### 7. Documents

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

### 8. Done when

- `uv run pytest -q tests/architecture/test_no_wall_clock.py` passes, and with section 4 undone reports exactly the one
  line of section 5.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- `grep -rn "time.monotonic\|perf_counter" tests --include=*.py | grep -v ^tests/scenario/` shows only
  `tests/modules/runstore/wait.py` (and the guard's string table).
- Nothing under `unlit/`, `tests/scenario/`, `tests/architecture/test_rules.py`, the other two
  `tests/architecture/` guards, `pyproject.toml` or the profile changed; nothing under `.claude/` was created; no
  existing test's assertions changed.

### 9. Review focus for the planner

- Rows 3 and 12 (one report per assert even when two offences match; a `while` on a predicate is not a deadline loop):
  the de-duplication is by line and the precedence of offence 1 over 2 must hold.
- Taint by scope (rows 17, 18): a module-wide taint would flag `assert start.wait(TIMEOUT)` in `test_db_run_store.py`,
  where `start` is an `Event`; run the guard on the real tree to catch it.
- Aliased imports (rows 9, 10, 11) and a function-level `import time`: the clock names come from the file's imports,
  not from the spelling `time.`.
- `bool` is a subclass of `int`: `assert ready_seconds > True` must not count as a number literal.
- The helper's exemption is by file key and top-level function name together (rows 14-16); a nested `wait_until` or one
  in another file is not exempt.

---

### Spec check (self-review)

| Spec section | Where |
|---|---|
| 2.1, 4 `wait.py` / `wait_until` contract | Task 2, Step 3 |
| 2.2, 4 `_wait_enqueued` through `wait_until`, `import time` gone, call sites untouched | Task 2, Step 4 |
| 2.3, 3, 5, 6 guard and reader | Task 1 (reader, table rows 1-26 of spec 6 plus three Review Focus rows), Task 2 Steps 1-2, 5 (guard) |
| 2.4, 7 guard write-up | Task 2, Step 7 |
| 2.5, 7 `testing.md` 8.1 row | Task 2, Step 8 |
| 5 "before section 4 reports exactly one line" | Task 2, Step 2 |
| 8 Done when (gates, grep, untouched files) | Task 2, Steps 9-11 |

Spec row 13 ("a `while time.monotonic() < deadline:` loop in a test function is reported as a deadline loop") uses the same loop body as rows 14-16 ("the same loop and assert"), which holds an `assert time.monotonic() < deadline`, so the row expects the deadline loop at the `while` line and the assert as reading the wall clock: two lines. Row 12's expected line (7) was checked against the parser.

---

### Task 1: The wall-clock reader and the table that proves it

**Files:**
- Create: `tests/architecture/test_no_wall_clock.py`

**Interfaces:**
- Consumes: nothing.
- Produces (Task 2 relies on these names in the same file): `HELPER_FILE = "tests/modules/runstore/wait.py"`, `HELPER = "wait_until"`, `_problems(files: dict[str, str]) -> list[str]` returning sorted, distinct lines `<key>:<line>: <message>` with messages `_READS = "assert reads the wall clock"`, `_BUDGET = "assert compares a duration with a literal budget"`, `_LOOP = "deadline loop outside wait_until"`.

Background for the engineer: `xarch where tests/architecture/test_no_wall_clock.py` says "test, guard tier", fakes not importable, test code from `tests/architecture/` only. Shape it like `tests/architecture/test_findings_name_their_closing.py`: module docstring starting `Guard:`, private pure helpers, the guard test, then a `pytest.param` table whose body is one `assert` with no branch or loop. No `#` comments. The table's snippets are Python source held in strings, so the reader (which uses `ast`) never sees them as code: the guard cannot flag its own table.

- [ ] **Step 1: Write the failing table test**

Create `tests/architecture/test_no_wall_clock.py` with exactly this content (constants and table; the reader comes in Step 3):

```python
"""Guard: no test outside `tests/scenario/` asserts on the wall clock, and none waits on it outside `wait_until`."""

import ast
from collections.abc import Iterator

import pytest

HELPER_FILE = "tests/modules/runstore/wait.py"
HELPER = "wait_until"

_READS = "assert reads the wall clock"
_BUDGET = "assert compares a duration with a literal budget"
_LOOP = f"deadline loop outside {HELPER}"
_CLOCK_FUNCTIONS = frozenset({"monotonic", "monotonic_ns", "perf_counter", "perf_counter_ns", "time", "time_ns"})
_NOW = frozenset({"now", "utcnow", "today"})
_ORDERING = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)
_DURATIONS = frozenset({"elapsed", "duration"})
_DURATION_SUFFIXES = ("_seconds", "_elapsed", "_duration")
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)



_T = "tests/t.py"
_W = HELPER_FILE
_LOOP_BODY = (
    "    deadline = time.monotonic() + 5\n"
    "    while time.monotonic() < deadline:\n"
    "        assert time.monotonic() < deadline\n"
)
_ENQUEUED = (
    "import time\n"
    "\n"
    "\n"
    "def _wait_enqueued(store, count):\n"
    "    deadline = time.monotonic() + TIMEOUT\n"
    "    while store.waiting < count:\n"
    "        assert time.monotonic() < deadline, f\"{count} job(s) were never enqueued\"\n"
    "        time.sleep(0.001)\n"
)


@pytest.mark.parametrize("files, problems", [
    pytest.param({_T: "import time\n\ndef test_a(start):\n    assert time.monotonic() - start < 1.0\n"},
                 [f"{_T}:4: {_READS}"],
                 id="an assert on a monotonic difference is reported as reading the wall clock"),
    pytest.param({_T: "import time\n\ndef test_a():\n    start = time.perf_counter()\n"
                      "    assert time.perf_counter() - start < 2\n"},
                 [f"{_T}:5: {_READS}"],
                 id="an assert on a perf counter difference is reported as reading the wall clock"),
    pytest.param({_T: "import time\n\ndef test_a(start):\n    elapsed = time.time() - start\n    assert elapsed < 0.5\n"},
                 [f"{_T}:5: {_READS}"],
                 id="an elapsed name from the clock under a literal budget is reported once as reading the wall clock"),
    pytest.param({_T: "def test_a(elapsed):\n    assert elapsed < 0.5\n"},
                 [f"{_T}:2: {_BUDGET}"],
                 id="an elapsed parameter under a literal budget is reported as a literal budget"),
    pytest.param({_T: "def test_a(run):\n    assert run.duration <= 2\n"},
                 [f"{_T}:2: {_BUDGET}"],
                 id="a duration attribute under a literal budget is reported as a literal budget"),
    pytest.param({_T: "def test_a(poll_seconds):\n    assert 0 < poll_seconds < 1\n"},
                 [f"{_T}:2: {_BUDGET}"],
                 id="a seconds name inside a chained comparison is reported as a literal budget"),
    pytest.param({_T: "def test_a(timeout_seconds):\n    assert timeout_seconds > -1\n"},
                 [f"{_T}:2: {_BUDGET}"],
                 id="a seconds name against a negative literal is reported as a literal budget"),
    pytest.param({_T: "from datetime import UTC, datetime\n\ndef test_a():\n    before = datetime.now(UTC)\n"
                      "    assert (datetime.now(UTC) - before).total_seconds() < 1\n"},
                 [f"{_T}:5: {_READS}"],
                 id="an assert on a datetime now difference is reported as reading the wall clock"),
    pytest.param({_T: "import datetime as dt\n\ndef test_a(t):\n    assert dt.datetime.now() > t\n"},
                 [f"{_T}:4: {_READS}"],
                 id="now through an aliased datetime module is reported as reading the wall clock"),
    pytest.param({_T: "from time import monotonic as clock\n\ndef test_a(deadline):\n    assert clock() < deadline\n"},
                 [f"{_T}:4: {_READS}"],
                 id="an aliased monotonic function is reported as reading the wall clock"),
    pytest.param({_T: "import time as t\n\ndef test_a(deadline):\n    while t.monotonic() < deadline:\n        pass\n"},
                 [f"{_T}:4: {_LOOP}"],
                 id="a loop on an aliased time module is reported as a deadline loop"),
    pytest.param({_T: _ENQUEUED},
                 [f"{_T}:7: {_READS}"],
                 id="the enqueued wait of today is reported once at its assert as reading the wall clock"),
    pytest.param({_T: "import time\n\ndef test_a():\n" + _LOOP_BODY},
                 [f"{_T}:5: {_LOOP}", f"{_T}:6: {_READS}"],
                 id="a deadline loop in a test is reported as a deadline loop"),
    pytest.param({_W: "import time\n\ndef wait_until():\n" + _LOOP_BODY},
                 [],
                 id="the loop inside wait_until of the helper file is not reported"),
    pytest.param({_W: "import time\n\ndef wait_for():\n" + _LOOP_BODY},
                 [f"{_W}:5: {_LOOP}", f"{_W}:6: {_READS}"],
                 id="the loop inside another function of the helper file is reported"),
    pytest.param({_T: "import time\n\ndef wait_until():\n" + _LOOP_BODY},
                 [f"{_T}:5: {_LOOP}", f"{_T}:6: {_READS}"],
                 id="the loop inside a wait_until of another file is reported"),
    pytest.param({_T: "import time\n\ndef test_a():\n    start = time.monotonic()\n\n    def check():\n"
                      "        assert start > 0\n"},
                 [f"{_T}:7: {_READS}"],
                 id="a name tainted in a test and asserted in a nested function is reported"),
    pytest.param({_T: "import time\n\ndef test_a():\n    start = time.monotonic()\n\ndef test_b(start):\n"
                      "    assert start.wait(TIMEOUT)\n"},
                 [],
                 id="a name tainted in one test is not reported when asserted in another"),
    pytest.param({_T: "def test_a(attempt):\n    assert attempt.duration == 4.5\n"},
                 [],
                 id="an equality on a duration is not reported"),
    pytest.param({_T: "def test_a():\n    assert LEASE_STALE_SECONDS == 30\n"},
                 [],
                 id="an equality on a seconds constant is not reported"),
    pytest.param({_T: "import pytest\n\ndef test_a(error):\n    assert error.elapsed == pytest.approx(12.075)\n"},
                 [],
                 id="an approximate equality on an elapsed value is not reported"),
    pytest.param({_T: "import time\n\ndef test_a(clock):\n    assert clock.monotonic() == 12.0\n"},
                 [],
                 id="a monotonic read on a fake clock object is not reported"),
    pytest.param({_T: "import time\n\ndef test_a():\n    time.tzset()\n    assert time.sleep(0) is None\n"},
                 [],
                 id="tzset and sleep are not reported"),
    pytest.param({_T: "def test_a(elapsed):\n    assert elapsed < BUDGET\n"},
                 [],
                 id="an elapsed name under a named constant is not reported"),
    pytest.param({_T: "import time\n\nSNIPPET = \"assert time.monotonic() < 1\"\n"},
                 [],
                 id="code inside a string literal is not reported"),
    pytest.param({_T: "def test_a(ready_seconds):\n    assert ready_seconds > True\n"},
                 [],
                 id="a seconds name against a bool is not reported"),
    pytest.param({_T: "def test_a():\n    import time\n    assert time.monotonic() > 0\n"},
                 [f"{_T}:3: {_READS}"],
                 id="a clock read through a function-level import is reported"),
    pytest.param({"tests/b.py": "def test_a(elapsed):\n    assert elapsed < 1\n    assert elapsed < 2\n",
                  "tests/a.py": "def test_a(elapsed):\n    assert elapsed < 1\n\n\n\n\n\n\n\n    assert elapsed < 2\n"},
                 [f"tests/a.py:2: {_BUDGET}", f"tests/a.py:10: {_BUDGET}",
                  f"tests/b.py:2: {_BUDGET}", f"tests/b.py:3: {_BUDGET}"],
                 id="offences of two files come back sorted by file and by line as a number"),
])
def test_the_wall_clock_reader_reports_each_budget_and_each_wait_outside_the_helper(files, problems):
    assert _problems(files) == problems
```

- [ ] **Step 2: Run the table to verify it fails**

Run: `timeout 300 uv run pytest -q tests/architecture/test_no_wall_clock.py`
Expected: 28 FAILED, each with `NameError: name '_problems' is not defined`.

- [ ] **Step 3: Write the reader**

In `tests/architecture/test_no_wall_clock.py`, insert these functions between the line `_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)` and the line `_T = "tests/t.py"` (two blank lines before each top-level `def` and before `_T`):

```python
def _clocks(tree: ast.Module) -> dict[str, str]:
    """Every name the file's imports bind to the clock, anywhere in it, mapped to its kind.

    The kinds are `time` (the time module), `clock` (a clock function of it), `datetime` (the datetime module) and
    `class` (its `datetime` or `date` class).
    """
    clocks: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            clocks.update({alias.asname or alias.name: alias.name for alias in node.names
                           if alias.name in ("time", "datetime")})
        elif isinstance(node, ast.ImportFrom) and node.module == "time":
            clocks.update({alias.asname or alias.name: "clock" for alias in node.names
                           if alias.name in _CLOCK_FUNCTIONS})
        elif isinstance(node, ast.ImportFrom) and node.module == "datetime":
            clocks.update({alias.asname or alias.name: "class" for alias in node.names
                           if alias.name in ("datetime", "date")})
    return clocks


def _reads_clock(call: ast.Call, clocks: dict[str, str]) -> bool:
    """Whether a call reads the clock through one of the file's clock names."""
    function = call.func
    if isinstance(function, ast.Name):
        return clocks.get(function.id) == "clock"
    if not isinstance(function, ast.Attribute):
        return False
    owner = function.value
    if isinstance(owner, ast.Name):
        kind = clocks.get(owner.id)
        return (kind == "time" and function.attr in _CLOCK_FUNCTIONS) or (kind == "class" and function.attr in _NOW)
    return (isinstance(owner, ast.Attribute) and isinstance(owner.value, ast.Name)
            and clocks.get(owner.value.id) == "datetime"
            and ((owner.attr == "datetime" and function.attr in _NOW)
                 or (owner.attr == "date" and function.attr == "today")))


def _clocked(expression: ast.AST, clocks: dict[str, str], tainted: frozenset[str]) -> bool:
    """Whether an expression holds a clock read or a clock-tainted name."""
    return any((isinstance(node, ast.Call) and _reads_clock(node, clocks))
               or (isinstance(node, ast.Name) and node.id in tainted)
               for node in ast.walk(expression))


def _is_duration(node: ast.expr) -> bool:
    """Whether an operand is a name or attribute named like a duration."""
    name = node.id if isinstance(node, ast.Name) else node.attr if isinstance(node, ast.Attribute) else ""
    return name in _DURATIONS or name.endswith(_DURATION_SUFFIXES)


def _is_number(node: ast.expr) -> bool:
    """Whether an operand is an int or float literal, not a bool, optionally negated."""
    inner = node.operand if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) else node
    return isinstance(inner, ast.Constant) and type(inner.value) in (int, float)


def _is_budget(compare: ast.Compare) -> bool:
    """Whether an ordering operator of a comparison has a duration on one side and a number literal on the other."""
    operands = [compare.left, *compare.comparators]
    return any(isinstance(operator, _ORDERING)
               and ((_is_duration(left) and _is_number(right)) or (_is_number(left) and _is_duration(right)))
               for operator, left, right in zip(compare.ops, operands[:-1], operands[1:], strict=True))


def _budgeted(expression: ast.AST) -> bool:
    """Whether an expression holds a budget comparison."""
    return any(isinstance(node, ast.Compare) and _is_budget(node) for node in ast.walk(expression))


def _own(scope: ast.AST) -> list[ast.AST]:
    """Every node of a scope, a nested function's node included but not what is inside it."""
    nodes: list[ast.AST] = []
    pending = list(ast.iter_child_nodes(scope))
    while pending:
        node = pending.pop()
        nodes.append(node)
        if not isinstance(node, _FUNCTIONS):
            pending.extend(ast.iter_child_nodes(node))
    return nodes


def _names(target: ast.expr) -> frozenset[str]:
    """The names a target binds: a name, or the names inside a tuple, list or starred target."""
    if isinstance(target, ast.Name):
        return frozenset({target.id})
    if isinstance(target, (ast.Tuple, ast.List)):
        return frozenset(name for element in target.elts for name in _names(element))
    if isinstance(target, ast.Starred):
        return _names(target.value)
    return frozenset()


def _bindings(nodes: list[ast.AST]) -> list[tuple[frozenset[str], ast.expr]]:
    """Every assignment of a scope, as the names it binds and the value it binds them to."""
    bindings: list[tuple[frozenset[str], ast.expr]] = []
    for node in nodes:
        if isinstance(node, ast.Assign):
            bindings.append((frozenset(name for target in node.targets for name in _names(target)), node.value))
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign, ast.NamedExpr)) and node.value is not None:
            bindings.append((_names(node.target), node.value))
    return bindings


def _taint(bindings: list[tuple[frozenset[str], ast.expr]], clocks: dict[str, str],
           tainted: frozenset[str]) -> frozenset[str]:
    """The tainted names, grown by every binding whose value is clocked until no new name is added."""
    grown = tainted.union(*(names for names, value in bindings if _clocked(value, clocks, tainted)))
    return tainted if grown == tainted else _taint(bindings, clocks, grown)


def _offences(nodes: list[ast.AST], clocks: dict[str, str], tainted: frozenset[str]) -> Iterator[tuple[int, str]]:
    """Every offence among a scope's own nodes, as its line and message."""
    for node in nodes:
        if isinstance(node, ast.Assert) and _clocked(node.test, clocks, tainted):
            yield node.lineno, _READS
        elif isinstance(node, ast.Assert) and _budgeted(node.test):
            yield node.lineno, _BUDGET
        elif isinstance(node, ast.While) and _clocked(node.test, clocks, tainted):
            yield node.lineno, _LOOP


def _scope_offences(scope: ast.AST, clocks: dict[str, str], inherited: frozenset[str],
                    exempt: list[ast.AST]) -> Iterator[tuple[int, str]]:
    """Every offence of a scope and of the functions nested in it, those in `exempt` and inside them left out."""
    nodes = _own(scope)
    tainted = _taint(_bindings(nodes), clocks, inherited)
    yield from _offences(nodes, clocks, tainted)
    for node in nodes:
        if isinstance(node, _FUNCTIONS) and not any(node is helper for helper in exempt):
            yield from _scope_offences(node, clocks, tainted, exempt)


def _file_offences(key: str, source: str) -> Iterator[tuple[int, str]]:
    """Every offence of one scanned file, the top-level `wait_until` of the helper file left out."""
    tree = ast.parse(source)
    exempt: list[ast.AST] = [node for node in tree.body if isinstance(node, _FUNCTIONS) and node.name == HELPER
                             and key == HELPER_FILE]
    return _scope_offences(tree, _clocks(tree), frozenset(), exempt)


def _problems(files: dict[str, str]) -> list[str]:
    """Every offence of the scanned files, as sorted, distinct report lines `<key>:<line>: <message>`."""
    found = {(key, line, message) for key, source in files.items() for line, message in _file_offences(key, source)}
    return [f"{key}:{line}: {message}" for key, line, message in sorted(found)]
```

For reference, the whole file after this step is the Step 1 header (through `_FUNCTIONS = ...`), two blank lines, the functions above, two blank lines, then the table from `_T = "tests/t.py"` to the end.

- [ ] **Step 4: Run the table to verify it passes, and lint**

Run: `timeout 300 uv run pytest -q tests/architecture/test_no_wall_clock.py`
Expected: `28 passed`.

Run: `uv run ruff check tests/architecture/test_no_wall_clock.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add tests/architecture/test_no_wall_clock.py
git commit -m "test: a reader of wall-clock asserts and deadline loops in the tests, proved by a table"
```

---

### Task 2: The guard on the real tree, the one wait helper, and its write-up

**Files:**
- Modify: `tests/architecture/test_no_wall_clock.py` (imports, two constants, `_scanned`, the guard test)
- Create: `tests/modules/runstore/wait.py`
- Modify: `tests/modules/runstore/adapters/test_db_run_store.py:9` (`import time` goes), `:20` area (new import), `:266-270` (`_wait_enqueued`)
- Create: `docs/project/artifacts/guards/no-wall-clock.md`
- Modify: `docs/project/testing.md:310` (section 8.1 table, after the `fakes` row)

**Interfaces:**
- Consumes: `_problems(files: dict[str, str]) -> list[str]`, `HELPER_FILE`, `HELPER` from Task 1.
- Produces: `tests.modules.runstore.wait.wait_until(condition: Callable[[], bool], timeout: float, message: str) -> None`.

Background: `xarch where tests/modules/runstore/wait.py` gives kind "support". It cannot live in `tests/fakes/`: `test_db_run_store.py` is a unit-tier test, which may not import fakes, and a wait is no fake of a port. Other support files in that folder are imported the same way (`from tests.modules.runstore.recordings import ...` in `tests/modules/runstore/adapters/test_recording_loads.py`). `_wait_enqueued` reads a real thread's progress, so it keeps the real clock: a fake clock would never advance while the thread runs. Its call sites (l. 433, 448, 710-714, 797, 799, 1057, 1164, 1183, 1543) do not change.

- [ ] **Step 1: Write the failing guard**

In `tests/architecture/test_no_wall_clock.py`, add `from pathlib import Path` to the imports so they read:

```python
import ast
from collections.abc import Iterator
from pathlib import Path

import pytest
```

Add these two constants directly above `HELPER_FILE = "tests/modules/runstore/wait.py"`:

```python
PROJECT = Path(__file__).parents[2]
FROZEN = "tests/scenario/"
```

Then, after the `_problems` function and before the line `_T = "tests/t.py"`, add (two blank lines around each top-level definition):

```python
def _scanned() -> dict[str, str]:
    """Every `*.py` file under `tests/` but `tests/scenario/`, keyed by its path from the repository root."""
    paths = ((path.relative_to(PROJECT).as_posix(), path) for path in (PROJECT / "tests").rglob("*.py"))
    return {key: path.read_text() for key, path in paths if not key.startswith(FROZEN)}


def test_no_test_asserts_on_the_wall_clock():
    problems = _problems(_scanned())
    assert problems == [], "\n".join(problems)
```

- [ ] **Step 2: Run the guard to verify it fails with exactly one line**

Run: `timeout 300 uv run pytest -q tests/architecture/test_no_wall_clock.py`
Expected: `1 failed, 28 passed`; the failure's message is exactly the one line

```
tests/modules/runstore/adapters/test_db_run_store.py:269: assert reads the wall clock
```

If any other line appears, it is a false positive of the reader or a real offender not listed in spec section 5: stop and report it rather than editing the guard to hide it.

- [ ] **Step 3: Create the wait helper**

Create `tests/modules/runstore/wait.py`:

```python
"""The one wall-clock wait of the tests: poll a condition another thread makes true, failing after a timeout."""

import time
from collections.abc import Callable


def wait_until(condition: Callable[[], bool], timeout: float, message: str) -> None:
    """Return as soon as `condition()` holds; raise `AssertionError(message)` once `timeout` seconds pass first.

    The condition is checked before the clock is read, so one already true returns at once, and the timeout only
    expires on failure.
    """
    if condition():
        return
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() >= deadline:
            raise AssertionError(message)
        time.sleep(0.001)
```

- [ ] **Step 4: Make `_wait_enqueued` wait through the helper**

In `tests/modules/runstore/adapters/test_db_run_store.py`:

1. Delete line 9, `import time` (nothing else in the file uses `time`).
2. Add the import after `import pytest` and its blank line, as the first line of the first-party block (ruff's isort puts `tests` before `unlit`):

```python
import pytest

from tests.modules.runstore.wait import wait_until
from unlit.infra.files import LocalFiles
```

3. Replace (today l. 266-270)

```python
def _wait_enqueued(store: DbRunStore, count: int) -> None:
    deadline = time.monotonic() + TIMEOUT
    while store.waiting < count:
        assert time.monotonic() < deadline, f"{count} job(s) were never enqueued"
        time.sleep(0.001)
```

with

```python
def _wait_enqueued(store: DbRunStore, count: int) -> None:
    wait_until(lambda: store.waiting >= count, TIMEOUT, f"{count} job(s) were never enqueued")
```

Same predicate, timeout (`TIMEOUT = 5.0`, l. 58) and message as before; no assertion of any test changes.

- [ ] **Step 5: Run the guard and the store's tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/architecture/test_no_wall_clock.py`
Expected: `29 passed`.

Run: `timeout 600 uv run pytest -q tests/modules/runstore/adapters/test_db_run_store.py`
Expected: all pass (312 tests), none skipped.

- [ ] **Step 6: Lint and check the architecture**

Run: `uv run ruff check`
Expected: `All checks passed!` (if isort complains about the new import's place, run `uv run ruff check --fix` and re-run; it only moves the import).

Run: `uv run xarch check --strict`
Expected: `OK: no violations`, and no `strict:` finding.

- [ ] **Step 7: Write the guard's write-up**

Create `docs/project/artifacts/guards/no-wall-clock.md`:

```markdown
# Guard: no wall clock in the tests

> What does this guard refuse, and why?

## Refuses

An `assert` in `tests/` (not `tests/scenario/`) that reads the wall clock (`time.monotonic()`, `time.time()`,
`time.perf_counter()`, `datetime.now()` and their kin, directly or through a name set from one in the same function or
an enclosing one) or compares an `elapsed`, `duration` or `*_seconds` value with a literal budget, and a `while` loop on
the wall clock, anywhere outside `wait_until` in `tests/modules/runstore/wait.py`.

## Why

A budget fails on a slow or loaded machine and passes on a fast one, so it proves the machine, not the code. A deadline
loop scattered in tests hides a budget among the waits.

## Caught by

`tests/architecture/test_no_wall_clock.py`

## Standard

Review only.

## When it fires

The message lists every offence, one per line, as `<file>:<line>: assert reads the wall clock`, `<file>:<line>: assert
compares a duration with a literal budget` or `<file>:<line>: deadline loop outside wait_until`. To wait for another
thread, call `wait_until` (or a `join` or `Event.wait` with a timeout). For a budget, count the work (calls, pauses,
rows) or inject a clock (`FakeClock`, as `BusyRetry` is given one: see `docs/project/engine-test-map/README.md`
l. 303). Never loosen the guard, and never add a second exempt helper.
```

- [ ] **Step 8: Add the helper's row to `docs/project/testing.md` section 8.1**

In `docs/project/testing.md`, the section 8.1 table ends (l. 310) with

```markdown
| fakes | `tests/fakes/` | one per port (section 6) |
```

Add this row directly under it:

```markdown
| `wait_until(...)` | `tests/modules/runstore/wait.py` | the one wall-clock wait of the tests: polls a condition until it holds, fails with a message after a timeout that only expires on failure; any other wait uses a `join` or `Event.wait`, and no test asserts on elapsed time (`tests/architecture/test_no_wall_clock.py`) |
```

- [ ] **Step 9: Run every gate**

Run: `timeout 600 uv run pytest -q`
Expected: all pass (7298 at the time of planning), none skipped or xfailed by this card.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: `OK: no violations`.

- [ ] **Step 10: Check the clock reads left in the tests and the untouched files**

Run: `grep -rn "time.monotonic\|perf_counter" tests --include=*.py | grep -v ^tests/scenario/`
Expected: only `tests/modules/runstore/wait.py` (l. 15, 17) and `tests/architecture/test_no_wall_clock.py` (the `_CLOCK_FUNCTIONS` constant and the table's strings).

Run: `git status --short && git diff --stat`
Expected: changes only in the five files of this task's **Files** list (plus the spec and plan under `docs/superpowers/`); nothing under `unlit/`, `tests/scenario/`, `.claude/`, nor in `tests/architecture/test_rules.py`, `tests/architecture/test_findings_name_their_closing.py`, `tests/architecture/test_map_rows_name_real_tests.py` or `pyproject.toml`.

- [ ] **Step 11: Commit**

```bash
git add tests/architecture/test_no_wall_clock.py tests/modules/runstore/wait.py tests/modules/runstore/adapters/test_db_run_store.py docs/project/artifacts/guards/no-wall-clock.md docs/project/testing.md
git commit -m "test: no test asserts on the wall clock; the one deadline wait moves into wait_until"
```
<!-- task-pipeline: validated -->
