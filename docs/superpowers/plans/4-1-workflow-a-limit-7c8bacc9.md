STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 4.1 workflow: a limit with no reset time is retried hourly, five waits at most — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Change three usage-limit constants of `unlit/modules/workflow/domain/dispatch.py` (`MAX_LIMIT_WAITS` 6 -> 5, `UNKNOWN_RESET_RETRIES` 4 -> 5, `UNKNOWN_RESET_BACKOFF` 900.0 -> 3600.0) and move the tests and the test map that pin them.

**Architecture:** The constants live in the workflow domain; the pure rules `limit_deadline` and `turn_allowance` (`unlit/modules/workflow/application/logic/limit_wait.py`) and `RunnerSettings.unknown_reset_backoff` read them, so their behavior follows with no edit. Tests change first (RED: the domain pin fails), then the three constants (GREEN).

**Tech Stack:** Python 3, pytest (parametrized tables with `id`s), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-1-workflow-a-limit-7c8bacc9.md` (prepended below, verbatim).

---

## The spec

> # 4.1 workflow: a limit with no reset time is retried hourly, five waits at most: design
>
> Card `7c8bacc9`, story 4 of M08 (re-cut). Parent design:
> `git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (below "the
> parent", cited as section and line). Parent plan: `git show
> docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 4.1 (l. 343-361).
>
> ## 1. Step limit rule (read first)
>
> Every step of this card (plan, implement, review) has a 30-minute limit. In no step run the whole suite
> (`uv run pytest -q -n 4`) or a whole folder (`tests/`, `tests/modules`, ...): with the run's temp folder on disk it
> does not fit, and steps of two earlier milestones were killed for it. Run only the three test files this spec names,
> plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
>
> The plan must open with this exact first line:
>
> ```
> STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
> ```
>
> The three test files to run:
>
> ```
> uv run pytest -q tests/modules/workflow/domain/test_dispatch.py tests/modules/workflow/application/logic/test_limit_wait.py tests/modules/workflow/application/services/test_agent_runner.py
> ```
>
> `tests/architecture/test_map_rows_name_real_tests.py` may also be run alone (it is one file) after the test-map edit.
>
> ## 2. What changes, observably
>
> Three constants of `unlit/modules/workflow/domain/dispatch.py` change (parent section 7, l. 171-176; parent plan
> Global Constraints, l. 36-37, "verbatim from the spec"):
>
> | Constant | Today | New |
> |---|---|---|
> | `MAX_LIMIT_WAITS` | `6` | `5` |
> | `UNKNOWN_RESET_RETRIES` | `4` | `5` |
> | `UNKNOWN_RESET_BACKOFF` | `900.0` | `3600.0` |
>
> Nothing else in `unlit/` is edited. `limit_deadline` and `turn_allowance`
> (`unlit/modules/workflow/application/logic/limit_wait.py`) are not edited (parent section 7, l. 179-180; parent plan
> l. 352-353); they read the constants, so their behavior follows. `RunnerSettings.unknown_reset_backoff` defaults to
> `UNKNOWN_RESET_BACKOFF` and so becomes 3600.0 with no edit.
>
> The behavior a caller sees, with a cap (`max_limit_wait_hours`) above 0 (parent section 7, l. 178-180):
>
> 1. **A hit with no reset time waits one hour** (`now + 3600 s`) and dispatches again, unless the settings give another
>    `unknown_reset_backoff`.
> 2. **A hit with a stated reset** waits until the reset plus 60 s when that is within the cap; unchanged.
> 3. **The sixth hit of one phase call escalates**, whatever its kind: `limit_deadline(hit, waits=6, ...)` returns
>    `(None, "<prefix>; the limit was still hit after 5 waits")`. The fifth hit still waits. For hits with no reset
>    time, `unknown_waits = 6` escalates with the same text and `unknown_waits = 5` still waits. Since
>    `UNKNOWN_RESET_RETRIES == MAX_LIMIT_WAITS`, the no-reset count never escalates before the total count would; both
>    counts stay in the rule unchanged.
> 4. **A cap of 0 or less never waits**, as today (parent l. 180).
> 5. **`turn_allowance`** becomes `5 * (max(cap * 3600, 3600) + 60)` seconds for a cap above 0: for a cap of 5 hours,
>    `5 * (18000.0 + 60.0) = 90300.0` (parent section 7, l. 183); for a cap under one hour, the backoff of 3600 s is used;
>    0.0 when the cap is 0 or less.
> 6. **The agent runner** (`AgentRunnerService`), with a cap of 8 hours and a harness that always prints a usage-limit
>    line with no reset time: it launches 6 times, sleeps 5 x 3600 = 18000.0 s in total (in slices of at most
>    `LIMIT_POLL` = 5 s), and the phase fails as a harness error with the detail
>    `usage limit hit (session, reset time unknown): You've hit your session limit; the limit was still hit after 5 waits`.
>    With a stated reset already past (no sleep), it launches 6 times, sleeps 0 s, and fails with
>    `...; the limit was still hit after 5 waits`.
>
> ### Error paths
>
> The only error path touched is escalation: the `why` text and the hit on which it happens (the sixth, not the seventh;
> the sixth no-reset hit, not the fifth). The prefix `usage limit hit (<kind>, <reset>): <raw>` and every other `why`
> (`waiting is disabled (--max-limit-wait 0)`, `that is <h>h away, over --max-limit-wait <cap>h`) are unchanged.
>
> ### Docstrings
>
> The docstrings of the three constants and of `limit_deadline`/`turn_allowance` carry no numbers; they stay true and
> are not edited. If the implementer edits a docstring, it states the contract only (CLAUDE.md, "Rules for every card").
>
> ## 3. Tests that prove it
>
> All three files are unit-tier tests of real code: the domain pin and the pure rule `limit_deadline`/`turn_allowance` run
> with no edge at all; `test_agent_runner.py` runs the real `AgentRunnerService` with only the edges faked (the launcher
> plays the harness, `FakeClock`, `FakeSleeper` that moves the fake clock). No test asserts on the wall clock. No new
> `Fake*` class. The expected first failure (parent plan l. 359): the pin in `test_dispatch.py` fails with
> `assert 6 == 5`-style output (the tuple `(5, 60.0, 3600.0, 5, 5.0)` against `(6, 60.0, 900.0, 4, 5.0)`).
>
> ### 3.1 `tests/modules/workflow/domain/test_dispatch.py` (domain tier: pins the constants)
>
> `test_the_runner_settings_limit_defaults` (l. 131-135) expects:
>
> - `(SETTINGS.max_limit_wait_hours, SETTINGS.limit_margin, SETTINGS.unknown_reset_backoff, SETTINGS.poll_interval) ==
>   (0.0, 60.0, 3600.0, 5.0)`; the 0.0 cap stays (out of scope, section 4);
> - `(MAX_LIMIT_WAITS, LIMIT_MARGIN, UNKNOWN_RESET_BACKOFF, UNKNOWN_RESET_RETRIES, LIMIT_POLL) == (5, 60.0, 3600.0, 5, 5.0)`.
>
> ### 3.2 `tests/modules/workflow/application/logic/test_limit_wait.py` (logic tier: the pure rule)
>
> `test_limit_deadline` rows (all with `WAITING`, cap 8 h, unless stated). Rows changed or renamed:
>
> | Old id | New id | `hit, waits, unknown_waits` | Expected |
> |---|---|---|---|
> | `the seventh known-reset hit names 6 waits` | `the sixth hit escalates` | `SESSION, 6, 0` | `(None, f"{SESSION_PREFIX}; the limit was still hit after 5 waits")` |
> | `the fifth unknown hit names 4 waits` | `the sixth hit with no reset escalates` | `UNKNOWN, 6, 6` | `(None, f"{UNKNOWN_PREFIX}; the limit was still hit after 5 waits")` |
> | `the sixth known-reset hit still waits` | `the fifth hit still waits` | `SESSION, 5, 0` | `(SESSION_RESET + timedelta(seconds=60), "")` |
> | `an unknown reset backs off 900 s` | `a hit with no reset waits an hour` | `UNKNOWN, 5, 5` | `(NOW + timedelta(seconds=3600), "")` |
>
> Every other row is unchanged (`the backoff comes from the settings` overrides the backoff to 30 and still gives
> `NOW + 30 s`).
>
> `test_turn_allowance` rows:
>
> | id | cap | Expected |
> |---|---|---|
> | `a cap of 2h` | 2 | `5 * (7200 + 60)` |
> | `a cap of 5h` (added) | 5 | `5 * (18000.0 + 60.0)` |
> | `a cap of 0` | 0 | `0.0` (unchanged) |
> | `a negative cap` | -1 | `0.0` (unchanged) |
> | `a cap under the backoff uses the backoff` | 0.1 | `5 * (3600 + 60)` |
> | `a cap of one hour equals the backoff` (added) | 1 | `5 * (3600 + 60)` |
>
> ### 3.3 `tests/modules/workflow/application/services/test_agent_runner.py` (service tier: the runner with faked edges)
>
> - `test_limit_waits`, row `an unknown reset backs off a fixed time` (l. 958-959): expects
>   `(PRODUCED, 2, 3600.0, NOW + timedelta(seconds=3600))`. The id is kept (named by
>   `docs/project/engine-test-map/test_dispatch.md` l. 220, and still true).
> - `test_a_limit_hit_escalates`, row `an unknown reset that keeps coming back escalates` (l. 985-988): detail ends
>   `the limit was still hit after 5 waits`, launches `6`, slept `18000.0`. The id is kept (named by
>   `test_dispatch.md` l. 221).
> - `test_a_limit_hit_escalates`, row `a limit hit after six waits escalates` (l. 989-992): renamed
>   `a limit hit after five waits escalates`; detail ends `the limit was still hit after 5 waits`, launches `6`,
>   slept `0`.
>
> No other row of the file depends on the constants: the known-reset rows (5460.0, 14460.0 s) and the stop rows are
> unchanged.
>
> ### 3.4 Test map
>
> `docs/project/engine-test-map/test_dispatch.md` l. 270 names
> `R::test_a_limit_hit_escalates[a limit hit after six waits escalates]` (wrapped over the line): it becomes
> `R::test_a_limit_hit_escalates[a limit hit after five waits escalates]`. No other test-map line names a renamed id
> (the renamed `test_limit_wait.py` rows are named only as `W::test_limit_deadline`/`W::test_turn_allowance`, without a
> row id). `tests/architecture/test_map_rows_name_real_tests.py` must stay green; it is not edited.
>
> ## 4. Out of scope
>
> - `DEFAULT_MAX_LIMIT_WAIT_HOURS` (`runs/domain/models.py`, 0.0 -> 5.0) and the help of `--max-limit-wait`: Task 4.2,
>   sibling card (parent section 7, l. 173 and l. 180-181).
> - A service's own parameter default `max_limit_wait_hours: float = 0.0`, including `RunnerSettings.max_limit_wait_hours`:
>   not touched (parent section 7, l. 185-186).
> - `limit_deadline`, `turn_allowance` and every other file of `unlit/`: not edited.
> - The near-limit flag: Task 4.3. The governor's slots around a launch (parent section 9.1): stories 5-8.
> - The section in `docs/project/engine-deviations.md` for the changed constants: Task 12.1 ("the deviations of M08").
> - README and architecture pages: Task 12.2.
>
> ## 5. Inherited constraints
>
> From the parent plan's Global Constraints (l. 20-42) and the card:
>
> - At most about 300 changed lines of code and tests; the card is green on its own. This card changes about 30.
> - No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
> - Tests run real code and fake only the edges; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
>   `tests/architecture/` are not edited.
> - `tests/scenario/` is not edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
> - Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
> - A renamed test: every row of `docs/project/engine-test-map/` that names it is updated in this card.
> - No test asserts on the wall clock.
> - Gates before the commit: the named test files, `uv run ruff check`, `uv run xarch check --strict` (section 1); the
>   full suite runs in the run's verify step.
> - Commit message: `feat(workflow): a usage limit with no reset is retried hourly, five waits at most`, with the
>   `Plan-Hash` trailer the card's branch needs.
>
> ## 6. Plan shape
>
> One task (the card is one change of about 30 lines): write the test changes of section 3, run the three files and see
> the pin fail (`assert 6 == 5`-style), change the three constants, run the three files, the test-map meta-test, ruff
> and xarch, commit.

---

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/` or any whole folder; run only the three named test files, `tests/architecture/test_map_rows_name_real_tests.py`, `uv run ruff check`, `uv run xarch check --strict`.
- `MAX_LIMIT_WAITS = 5`, `UNKNOWN_RESET_RETRIES = 5`, `UNKNOWN_RESET_BACKOFF = 3600.0`; `LIMIT_MARGIN = 60.0` and `LIMIT_POLL = 5.0` unchanged.
- Nothing else in `unlit/` is edited: not `limit_wait.py`, not `RunnerSettings.max_limit_wait_hours` (stays `0.0`), not `runs/domain/models.py`.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (the constants' docstrings carry no numbers and stay as they are).
- No new `Fake*` class; `tests/architecture/`, `architecture/unlit/unlit.yaml`, `tests/scenario/`, `tests/recordings/` are not edited.
- No test asserts on the wall clock.
- Every test-map row naming a renamed test id is updated in this card.
- `docs/project/engine-deviations.md` is not edited (Task 12.1).
- Commit message: `feat(workflow): a usage limit with no reset is retried hourly, five waits at most`, with the `Plan-Hash` trailer.

## Review Focus

1. **Five no-reset hits in a row still wait, the sixth escalates** — a reviewer should check the `UNKNOWN, 5, 5` row waits (`NOW + 3600 s`) and `UNKNOWN, 6, 6` escalates naming "5 waits"; both are rows of Task 1, Step 2.
2. **A mix of known and unknown hits** (e.g. `waits=6, unknown_waits=1`) escalates on the total count — covered by `SESSION, 6, 0` escalating; since `UNKNOWN_RESET_RETRIES == MAX_LIMIT_WAITS` the unknown count can never exceed the total first. Pinned by the `the sixth hit escalates` row.
3. **A cap of exactly one hour** — `turn_allowance` must use 3600 either way: the added row `a cap of one hour equals the backoff` (Task 1, Step 2) pins `5 * (3600 + 60)`.
4. **A settings override of the backoff still wins** over the new 3600 default — the unchanged row `the backoff comes from the settings` (30 s) keeps it pinned; the reviewer checks it was not edited.
5. **A cap of 0 never waits even with the larger backoff** — unchanged rows `a cap of 0 with no reset` (logic) and `a cap of zero never waits` (runner) keep it pinned; `turn_allowance` stays `0.0` for caps 0 and -1.

---

### Task 1: The usage-limit constants: five waits, an hour's backoff with no reset time

**Files:**
- Modify: `unlit/modules/workflow/domain/dispatch.py:19-28`
- Test: `tests/modules/workflow/domain/test_dispatch.py:131-135`
- Test: `tests/modules/workflow/application/logic/test_limit_wait.py:31-77`
- Test: `tests/modules/workflow/application/services/test_agent_runner.py:958-992`
- Modify: `docs/project/engine-test-map/test_dispatch.md:270`

**Interfaces:**
- Consumes: `limit_deadline(hit: LimitHit, waits: int, unknown_waits: int, now: datetime, settings: RunnerSettings) -> tuple[datetime | None, str]` and `turn_allowance(settings: RunnerSettings) -> float` from `unlit/modules/workflow/application/logic/limit_wait.py` (unchanged); `RunnerSettings` from `unlit/modules/workflow/domain/dispatch.py` (unchanged).
- Produces: `MAX_LIMIT_WAITS: int = 5`, `UNKNOWN_RESET_RETRIES: int = 5`, `UNKNOWN_RESET_BACKOFF: float = 3600.0` in `unlit.modules.workflow.domain.dispatch`.

- [ ] **Step 1: Change the domain pin**

In `tests/modules/workflow/domain/test_dispatch.py`, replace the body of `test_the_runner_settings_limit_defaults` (lines 131-134):

```python
def test_the_runner_settings_limit_defaults():
    assert ((SETTINGS.max_limit_wait_hours, SETTINGS.limit_margin, SETTINGS.unknown_reset_backoff, SETTINGS.poll_interval),
            (MAX_LIMIT_WAITS, LIMIT_MARGIN, UNKNOWN_RESET_BACKOFF, UNKNOWN_RESET_RETRIES, LIMIT_POLL)) == (
        (0.0, 60.0, 3600.0, 5.0), (5, 60.0, 3600.0, 5, 5.0))
```

- [ ] **Step 2: Change the pure-rule rows**

In `tests/modules/workflow/application/logic/test_limit_wait.py`, replace these four rows of `test_limit_deadline`:

```python
    pytest.param(SESSION, 7, 0, WAITING, (None, f"{SESSION_PREFIX}; the limit was still hit after 6 waits"),
                 id="the seventh known-reset hit names 6 waits"),
    pytest.param(UNKNOWN, 5, 5, WAITING, (None, f"{UNKNOWN_PREFIX}; the limit was still hit after 4 waits"),
                 id="the fifth unknown hit names 4 waits"),
    pytest.param(SESSION, 6, 0, WAITING, (SESSION_RESET + timedelta(seconds=60), ""),
                 id="the sixth known-reset hit still waits"),
    pytest.param(UNKNOWN, 4, 4, WAITING, (NOW + timedelta(seconds=900), ""), id="an unknown reset backs off 900 s"),
```

with:

```python
    pytest.param(SESSION, 6, 0, WAITING, (None, f"{SESSION_PREFIX}; the limit was still hit after 5 waits"),
                 id="the sixth hit escalates"),
    pytest.param(UNKNOWN, 6, 6, WAITING, (None, f"{UNKNOWN_PREFIX}; the limit was still hit after 5 waits"),
                 id="the sixth hit with no reset escalates"),
    pytest.param(SESSION, 5, 0, WAITING, (SESSION_RESET + timedelta(seconds=60), ""),
                 id="the fifth hit still waits"),
    pytest.param(UNKNOWN, 5, 5, WAITING, (NOW + timedelta(seconds=3600), ""), id="a hit with no reset waits an hour"),
```

Leave every other row of `test_limit_deadline` as it is (in particular `the backoff comes from the settings` with `unknown_reset_backoff=30`).

Replace the whole parametrize list of `test_turn_allowance`:

```python
@pytest.mark.parametrize("cap, then", [
    pytest.param(2, 6 * (7200 + 60), id="a cap of 2h"),
    pytest.param(0, 0.0, id="a cap of 0"),
    pytest.param(-1, 0.0, id="a negative cap"),
    pytest.param(0.1, 6 * (900 + 60), id="a cap under the backoff uses the backoff"),
])
```

with:

```python
@pytest.mark.parametrize("cap, then", [
    pytest.param(2, 5 * (7200 + 60), id="a cap of 2h"),
    pytest.param(5, 5 * (18000.0 + 60.0), id="a cap of 5h"),
    pytest.param(0, 0.0, id="a cap of 0"),
    pytest.param(-1, 0.0, id="a negative cap"),
    pytest.param(0.1, 5 * (3600 + 60), id="a cap under the backoff uses the backoff"),
    pytest.param(1, 5 * (3600 + 60), id="a cap of one hour equals the backoff"),
])
```

- [ ] **Step 3: Change the runner rows**

In `tests/modules/workflow/application/services/test_agent_runner.py`, in `test_limit_waits`, replace:

```python
    pytest.param(explore(passing), (limited(UNKNOWN_LINE), Garbles(VALID)), {"settings": WAITING},
                 (PRODUCED, 2, 900.0, NOW + timedelta(seconds=900)), id="an unknown reset backs off a fixed time"),
```

with:

```python
    pytest.param(explore(passing), (limited(UNKNOWN_LINE), Garbles(VALID)), {"settings": WAITING},
                 (PRODUCED, 2, 3600.0, NOW + timedelta(seconds=3600)), id="an unknown reset backs off a fixed time"),
```

In `test_a_limit_hit_escalates`, replace:

```python
    pytest.param((limited(UNKNOWN_LINE),), {"settings": WAITING},
                 (f"usage limit hit (session, reset time unknown): {UNKNOWN_LINE}; the limit was still hit after 4 waits",
                  5, 3600.0),
                 id="an unknown reset that keeps coming back escalates"),
    pytest.param((limited(SESSION_LINE),), {"settings": WAITING, "late": True},
                 (f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): {SESSION_LINE}; the limit was still"
                  " hit after 6 waits", 7, 0),
                 id="a limit hit after six waits escalates"),
```

with:

```python
    pytest.param((limited(UNKNOWN_LINE),), {"settings": WAITING},
                 (f"usage limit hit (session, reset time unknown): {UNKNOWN_LINE}; the limit was still hit after 5 waits",
                  6, 18000.0),
                 id="an unknown reset that keeps coming back escalates"),
    pytest.param((limited(SESSION_LINE),), {"settings": WAITING, "late": True},
                 (f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): {SESSION_LINE}; the limit was still"
                  " hit after 5 waits", 6, 0),
                 id="a limit hit after five waits escalates"),
```

(The play `limited(UNKNOWN_LINE)` alone repeats for every launch: the existing rows rely on it, nothing new is needed.)

- [ ] **Step 4: Update the test map row naming the renamed id**

In `docs/project/engine-test-map/test_dispatch.md`, line 270 reads:

```
- `R::test_a_limit_hit_escalates[a limit hit after six waits escalates]`, `R::test_limit_waits[a reset already past
```

Change it to:

```
- `R::test_a_limit_hit_escalates[a limit hit after five waits escalates]`, `R::test_limit_waits[a reset already past
```

Check no other test-map line names an old id:

Run: `grep -rn "six waits\|seventh known-reset\|fifth unknown hit\|sixth known-reset\|backs off 900" docs/project/engine-test-map/`
Expected: no output.

- [ ] **Step 5: Run the three files to see the RED**

Run: `timeout 900 uv run pytest -q tests/modules/workflow/domain/test_dispatch.py tests/modules/workflow/application/logic/test_limit_wait.py tests/modules/workflow/application/services/test_agent_runner.py`
Expected: FAIL. `test_the_runner_settings_limit_defaults` fails comparing `((0.0, 60.0, 900.0, 5.0), (6, 60.0, 900.0, 4, 5.0))` with `((0.0, 60.0, 3600.0, 5.0), (5, 60.0, 3600.0, 5, 5.0))`; the changed `test_limit_deadline`, `test_turn_allowance`, `test_limit_waits` and `test_a_limit_hit_escalates` rows fail too. No error other than assertion failures (no import or collection error).

- [ ] **Step 6: Change the three constants**

In `unlit/modules/workflow/domain/dispatch.py`, change only the values; keep the docstrings:

```python
MAX_LIMIT_WAITS = 5
"""Usage-limit waits one phase call accepts before escalating."""

LIMIT_MARGIN = 60.0
"""Seconds past a stated reset the phase waits before dispatching again."""

UNKNOWN_RESET_BACKOFF = 3600.0
"""Seconds waited when a limit hit names no reset time."""

UNKNOWN_RESET_RETRIES = 5
"""Waits a phase call spends on limit hits with no reset time."""
```

- [ ] **Step 7: Run the three files to see GREEN**

Run: `timeout 900 uv run pytest -q tests/modules/workflow/domain/test_dispatch.py tests/modules/workflow/application/logic/test_limit_wait.py tests/modules/workflow/application/services/test_agent_runner.py`
Expected: PASS, no failures.

- [ ] **Step 8: Run the test-map meta-test, ruff and xarch**

Run: `timeout 600 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: PASS.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violations (exit 0).

Do not run the full suite or any whole folder: the run's verify step runs the gate.

- [ ] **Step 9: Commit**

Find the branch's `Plan-Hash` value (from the `docs: add spec and plan` commit the workflow made):

Run: `git log --format=%B -n 20 | grep -m1 '^Plan-Hash:'`

Then commit, putting that exact line as the last trailer:

```bash
git add unlit/modules/workflow/domain/dispatch.py \
  tests/modules/workflow/domain/test_dispatch.py \
  tests/modules/workflow/application/logic/test_limit_wait.py \
  tests/modules/workflow/application/services/test_agent_runner.py \
  docs/project/engine-test-map/test_dispatch.md
git commit -m "feat(workflow): a usage limit with no reset is retried hourly, five waits at most" \
  -m "Co-Authored-By: Claude <noreply@anthropic.com>
Plan-Hash: <the value printed by the grep above>"
```
<!-- task-pipeline: validated -->
