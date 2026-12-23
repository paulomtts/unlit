STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# Spec

# 2.3 cli: `unlit resume --max-concurrent` and `--max-limit-wait`: design

## 0. Step limit rule (read first)

STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and
xarch; the verify step runs the gate.

In every step of this card (spec, plan, implement, review) do not run `uv run pytest -q -n 4`, and do not run a whole
folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with the run's temp
folder on disk does not fit in it. Run only:

```
uv run pytest tests/cli/commands/test_resume.py -q
uv run ruff check
uv run xarch check --strict
```

The run's own verify step runs the full gate after review. The plan written from this spec must open with this exact
first line:

`STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`

## 1. What it delivers

`unlit resume RUN_ID` accepts two new options and passes their values, unchanged, into the `ResumeRun` command it
sends to the runs controller:

| Option | Typer type | Shape | Into `ResumeRun` |
|---|---|---|---|
| `--max-concurrent <int>` | `int \| None`, default `None` | `metavar="<int>"`, `parser=whole_number` | `max_concurrent` |
| `--max-limit-wait FLOAT` | `float \| None`, default `None` | `min=0` | `max_limit_wait_hours` |

Inherited from the parent design spec, section 5 (`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`
on branch `docs/m08-recut-spec`, lines 112-126): `--max-concurrent N` replaces `config.max_concurrent_stories` for a
milestone run; `--max-limit-wait HOURS` (a number of 0 or more) replaces `config.max_limit_wait_hours` for every run;
both are recorded so a later resume without them keeps them. The recording, the refusal for a card or story run, and
the refusal of a value below 1 are already done by the runs module (cards 2.1 and 2.2; `ResumeRun` at
`unlit/modules/runs/contract/commands.py:134-151`, the check at
`unlit/modules/runs/application/services/run_flags_service.py:57-62`). This card is the command line only.

The option shapes and help texts are fixed by the parent plan, Task 2.3
(`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on `docs/m08-recut-spec`, lines 248-269). Help texts,
verbatim:

- `--max-concurrent`: `How many stories run at once from here on, for a milestone run. Replaces the recorded value and
  is recorded; without it the run keeps the value it was started with.`
- `--max-limit-wait`: `Hours a phase may wait for a harness usage limit to reset before it escalates. Replaces the
  recorded value and is recorded; without it the run keeps the value it was started with.`

The shapes copy the same options of `unlit run` (`unlit/cli/commands/run.py:105-119`); `whole_number` is
`unlit/cli/terminal.py:131`.

## 2. Observable behavior

1. `unlit resume r1 --max-concurrent 4 --max-limit-wait 8` calls the controller's `resume` once with
   `ResumeRun("r1", Path("."), max_concurrent=4, max_limit_wait_hours=8.0)` and renders its answer as before.
2. `unlit resume r1` with neither option sends `max_concurrent=None` and `max_limit_wait_hours=None` ("not given").
3. `--max-limit-wait 0` sends `max_limit_wait_hours=0.0`, not `None`: a given 0 is a value (parent spec section 5,
   line 125-126: the option is how a run's wait is changed; 0 must stay distinguishable from absent).
   `--max-limit-wait 1.5` sends `1.5`.
4. `--max-concurrent 0` (or any whole number below 1) is not refused by the command line: it reaches the controller as
   typed. The controller's `RunFlagRefused("'--max-concurrent'", "--max-concurrent must be at least 1, got 0")` is
   rendered by the existing `RunFlagRefused` branch as a usage error: exit 2, no JSON envelope on stdout, and the
   output holds `Invalid value for '--max-concurrent': --max-concurrent must be at least 1, got 0`.
5. `--max-concurrent two` is a usage error before the controller is called: exit 2, the controller is not called, no
   `"ok"` on stdout, and the output (ANSI and box characters stripped) holds
   `Invalid value for '--max-concurrent': 'two' is not a valid int.`
6. `--max-limit-wait -1` is a usage error before the controller is called: exit 2, controller not called, no `"ok"`
   on stdout. `--max-limit-wait soon` is likewise a usage error.
7. `unlit resume --help` shows `--max-concurrent`, its metavar `<int>`, `--max-limit-wait`, and both help texts
   verbatim; every option it showed before is still shown.
8. The `resume()` docstring stays a contract; it needs no change, since it names no option list. Nothing else in
   `resume()` changes (error rendering, warnings, exit codes).

## 3. Tests

All in `tests/cli/commands/test_resume.py`, the CLI tier: the behavior is argument parsing and the mapping onto
`ResumeRun`, which is exactly what this tier owns; the runs controller is the edge, faked with the existing
`Mock(resume=...)` via the `client` fixture. No new `Fake*` class, no new file.

| # | Test | Shape | Proves |
|---|---|---|---|
| T1 | new params in `test_the_options_reach_the_command`: id `max-concurrent-and-limit-wait` (`--max-concurrent 4 --max-limit-wait 8` -> `ResumeRun("r1", Path("."), max_concurrent=4, max_limit_wait_hours=8.0)`), id `limit-wait-zero-is-given` (`--max-limit-wait 0` -> `max_limit_wait_hours=0.0`), id `limit-wait-fraction` (`--max-limit-wait 1.5` -> `1.5`), id `max-concurrent-zero-reaches-the-controller` (`--max-concurrent 0` -> `max_concurrent=0`) | parametrized | behaviors 1, 3, 4 (pass-through) |
| T2 | the existing `no-isolation` param of the same test, extended to `ResumeRun("r1", Path("."), isolation=None, harness_timeouts=(), max_concurrent=None, max_limit_wait_hours=None)` | edit of a param, id kept | behavior 2 |
| T3 | new params in `test_a_usage_error_calls_nothing`: ids `max-concurrent-two`, `max-limit-wait-negative` (`-1`), `max-limit-wait-word` (`soon`) | parametrized | behaviors 5, 6 (exit 2, nothing called) |
| T4 | new `test_a_max_concurrent_that_is_not_a_whole_number_is_refused_in_typers_words` | single | behavior 5's exact message |
| T5 | new param in `test_a_flag_refusal_is_a_usage_error_naming_the_option`: id `max-concurrent-below-one`, `RunFlagRefused("'--max-concurrent'", "--max-concurrent must be at least 1, got 0")` | parametrized | behavior 4 (rendering) |
| T6 | new `test_the_resume_help_shows_the_concurrency_and_the_limit_wait` with module constants `MAX_CONCURRENT_HELP`, `MAX_LIMIT_WAIT_HELP` | single | behavior 7 |

Fails with, before the implementation: `No such option: --max-concurrent` (T1, T4 and T6 fail; T3's new cases
already exit 2 for that reason and pass early, which is acceptable because T4 pins the real message).

No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes. No test touches the wall clock.

## 4. Out of scope

- The help of `unlit run --max-limit-wait` (task 4.2) and its default of five hours.
- The README and architecture pages (task 12.2).
- `ResumeRun`, the resume services, recording of the bounds, the card/story refusal and the below-1 check (tasks 2.1
  and 2.2, done).
- `--max-concurrent` on `unlit run` and the board, unchanged.

## 5. Constraints (every card of M08, parent plan "Global Constraints", lines 20-42)

- At most about 300 changed lines of code and tests; this card is about 60.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Lines up to 120 columns (ruff).
- Tests fake only the edges; no new `Fake*`; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are
  not edited. `tests/scenario/` untouched; no workflow digest change; `SCHEMA_VERSION` stays 1.
- No file is created or moved, so `xarch where` is not needed.
- Commit message: `feat(cli): unlit resume takes --max-concurrent and --max-limit-wait`.

## 6. Plan sketch for the planner

One task (the card is one task, about 60 lines):

1. Add T1-T6 to `tests/cli/commands/test_resume.py`; run
   `uv run pytest tests/cli/commands/test_resume.py -q`; see `No such option: --max-concurrent`.
2. In `unlit/cli/commands/resume.py`: import `whole_number` with the existing `unlit.cli.terminal` import; add
   `max_concurrent` and `max_limit_wait` options after `harness_timeouts` and before `pretty`, shaped as in section 1;
   pass `max_concurrent=max_concurrent, max_limit_wait_hours=max_limit_wait` into `ResumeRun`.
3. Run the named test file, `uv run ruff check`, `uv run xarch check --strict`; all green.
4. Commit with the message in section 5.

Review focus the planner should carry: a given `0` for `--max-limit-wait` must arrive as `0.0`, not `None` (T1); a
below-1 `--max-concurrent` must be passed through for the controller to refuse, not swallowed or remapped by the CLI
(T1, T5); a non-numeric value must never call the controller (T3).

---

# 2.3 cli: `unlit resume --max-concurrent` and `--max-limit-wait` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit resume RUN_ID` accepts `--max-concurrent <int>` and `--max-limit-wait FLOAT` and passes them, unchanged, into `ResumeRun(max_concurrent=..., max_limit_wait_hours=...)`.

**Architecture:** Command-line only. Two Typer options are added to `resume()` in `unlit/cli/commands/resume.py`, shaped like the same options of `unlit run` (`unlit/cli/commands/run.py:105-119`). The runs module already records the bounds, refuses a concurrency for a card or story run and refuses a value below 1 (cards 2.1 and 2.2); the CLI does no checking beyond Typer's parsing.

**Tech Stack:** Python 3, Typer, pytest (`client` fixture of `tests/cli/`, `unittest.mock.Mock` for the runs controller), ruff, xarch.

**Spec:** `docs/superpowers/specs/2-3-cli-unlit-resume-ca9f7abb.md` (prepended above in full).

## Global Constraints

- STEP LIMIT: run only `uv run pytest tests/cli/commands/test_resume.py -q`, `uv run ruff check`, `uv run xarch check --strict`. Never `uv run pytest -q -n 4`, never a whole folder.
- At most about 300 changed lines of code and tests; this card is about 60.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Lines up to 120 columns (ruff).
- Tests fake only the edges; no new `Fake*`; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited. `tests/scenario/` untouched; no workflow digest change; `SCHEMA_VERSION` stays 1.
- No file is created or moved.
- No test is renamed or removed (so no `docs/project/engine-test-map/` row changes). No test touches the wall clock.
- Commit message: `feat(cli): unlit resume takes --max-concurrent and --max-limit-wait`.

## Review Focus

1. `--max-limit-wait 0` must arrive as `max_limit_wait_hours=0.0`, not `None` (no `or None`, no truthiness test) — pinned by T1 `limit-wait-zero-is-given`.
2. `--max-concurrent 0` must be passed through to the controller as `0`, not refused, clamped or remapped by the CLI (no `min=1` on the option) — pinned by T1 `max-concurrent-zero-reaches-the-controller`; its refusal is rendered as a usage error — pinned by T5 `max-concurrent-below-one`.
3. A non-numeric `--max-concurrent` or `--max-limit-wait`, or a negative `--max-limit-wait`, must never call the controller — pinned by T3.
4. The `--max-concurrent` parse error uses `whole_number`'s words (`'two' is not a valid int.`), not Typer/pydantic's default (`Input should be ...`) — pinned by T4.
5. The options not given must send `None` for both fields (not a default such as 4 or 5 hours from the profile) — pinned by T2 `no-isolation`.

---

## File Structure

- Modify: `unlit/cli/commands/resume.py` — the `resume` command: import `whole_number`, add two options, pass them into `ResumeRun`.
- Modify: `tests/cli/commands/test_resume.py` — T1–T6.

---

### Task 1: `unlit resume` takes `--max-concurrent` and `--max-limit-wait`

**Files:**
- Modify: `unlit/cli/commands/resume.py:7` (import), `:45-55` (options), `:62-65` (`ResumeRun` call)
- Test: `tests/cli/commands/test_resume.py:48-52` (help constants), `:85-101`, `:104-117`, `:162-177`, new tests at the end

**Interfaces:**
- Consumes: `ResumeRun(run_id, repo_dir, ..., max_concurrent: int | None = None, max_limit_wait_hours: float | None = None)` from `unlit/modules/runs/contract/commands.py:134-151`; `whole_number(value: str) -> int` from `unlit/cli/terminal.py:131`; `RunFlagRefused(option, message)` from `unlit.modules.runs.contract`.
- Produces: CLI options `--max-concurrent <int>` (Python parameter `max_concurrent: int | None`) and `--max-limit-wait FLOAT` (Python parameter `max_limit_wait: float | None`) on `resume()`.

- [ ] **Step 1: Add the help constants**

In `tests/cli/commands/test_resume.py`, directly after the `HARNESS_HELP = (...)` block (ends at line 52), add:

```python
MAX_CONCURRENT_HELP = (
    "How many stories run at once from here on, for a milestone run. Replaces the recorded value and is recorded;"
    " without it the run keeps the value it was started with."
)
MAX_LIMIT_WAIT_HELP = (
    "Hours a phase may wait for a harness usage limit to reset before it escalates. Replaces the recorded value and is"
    " recorded; without it the run keeps the value it was started with."
)
```

- [ ] **Step 2: Extend `test_the_options_reach_the_command` (T1, T2)**

Replace the parameter list of `test_the_options_reach_the_command` (lines 85-95) so it reads:

```python
@pytest.mark.parametrize("args, sent", [
    pytest.param(["resume", "r1", "--repo-dir", "rel/dir"], ResumeRun("r1", Path("rel/dir")), id="repo-dir"),
    pytest.param(["resume", "r1", "--verify", "uv run pytest", "--verify", "ruff check"],
                 ResumeRun("r1", Path("."), verify=("uv run pytest", "ruff check")), id="verify-repeated-in-order"),
    pytest.param(["resume", "r1", "--verify", ""], ResumeRun("r1", Path("."), verify=("",)), id="verify-empty-string"),
    pytest.param(["resume", "r1", "--allow-no-verification"], ResumeRun("r1", Path("."), allow_no_verification=True),
                 id="opt-out"),
    pytest.param(["resume", "r1", "--isolation", "none"], ResumeRun("r1", Path("."), isolation="none"),
                 id="isolation-none"),
    pytest.param(["resume", "r1"],
                 ResumeRun("r1", Path("."), isolation=None, harness_timeouts=(), max_concurrent=None,
                           max_limit_wait_hours=None),
                 id="no-isolation"),
    pytest.param(["resume", "r1", "--max-concurrent", "4", "--max-limit-wait", "8"],
                 ResumeRun("r1", Path("."), max_concurrent=4, max_limit_wait_hours=8.0),
                 id="max-concurrent-and-limit-wait"),
    pytest.param(["resume", "r1", "--max-limit-wait", "0"], ResumeRun("r1", Path("."), max_limit_wait_hours=0.0),
                 id="limit-wait-zero-is-given"),
    pytest.param(["resume", "r1", "--max-limit-wait", "1.5"], ResumeRun("r1", Path("."), max_limit_wait_hours=1.5),
                 id="limit-wait-fraction"),
    pytest.param(["resume", "r1", "--max-concurrent", "0"], ResumeRun("r1", Path("."), max_concurrent=0),
                 id="max-concurrent-zero-reaches-the-controller"),
])
def test_the_options_reach_the_command(client, args, sent):
```

The test body stays unchanged. Note: `ResumeRun` equality compares `0.0 == None` as unequal, so `limit-wait-zero-is-given` fails if the CLI ever maps `0` to `None`.

- [ ] **Step 3: Extend `test_a_usage_error_calls_nothing` (T3)**

Replace the parameter list of `test_a_usage_error_calls_nothing` (lines 104-111) so it reads:

```python
@pytest.mark.parametrize("args", [
    pytest.param(["resume"], id="no-run-id"),
    pytest.param(["resume", "r1", "--isolation", "bwrap"], id="isolation-bwrap"),
    pytest.param(["resume", "r1", "--isolation", "unshare"], id="isolation-unshare"),
    pytest.param(["resume", "r1", "--isolation", "auto"], id="isolation-auto"),
    pytest.param(["resume", "r1", "--isolation", "bogus"], id="isolation-bogus"),
    pytest.param(["resume", "r1", "--engine", "pygents"], id="engine-flag"),
    pytest.param(["resume", "r1", "--max-concurrent", "two"], id="max-concurrent-two"),
    pytest.param(["resume", "r1", "--max-limit-wait", "-1"], id="max-limit-wait-negative"),
    pytest.param(["resume", "r1", "--max-limit-wait", "soon"], id="max-limit-wait-word"),
])
def test_a_usage_error_calls_nothing(client, args):
```

The test body stays unchanged.

- [ ] **Step 4: Extend `test_a_flag_refusal_is_a_usage_error_naming_the_option` (T5)**

Replace the parameter list of that test (lines 162-168) so it reads:

```python
@pytest.mark.parametrize("refusal", [
    pytest.param(RunFlagRefused("'--harness-timeout'", "'59': seconds must be from 60 to 86400 inclusive"), id="timeout"),
    pytest.param(RunFlagRefused("'--harness-timeout'",
                                "run r1 cannot dispatch phase 'resolve'; its agent phases are: explore, spec, review"),
                 id="undispatchable"),
    pytest.param(RunFlagRefused("--verify-from-env", "UNLIT_VERIFY_JSON is not a JSON list of strings"), id="from-env"),
    pytest.param(RunFlagRefused("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"),
                 id="max-concurrent-below-one"),
])
def test_a_flag_refusal_is_a_usage_error_naming_the_option(client, refusal):
```

The test body stays unchanged (it asserts exit 2, no `"ok"`, and `Invalid value for '--max-concurrent': --max-concurrent must be at least 1, got 0` in the plain output).

- [ ] **Step 5: Add T4 and T6 at the end of the file**

Append to `tests/cli/commands/test_resume.py`:

```python


def test_a_max_concurrent_that_is_not_a_whole_number_is_refused_in_typers_words(client):
    runs = Mock()

    result = client(runs=runs)(["resume", "r1", "--max-concurrent", "two"])

    assert (
        result.exit_code, runs.resume.called, '"ok"' in result.stdout,
        "Invalid value for '--max-concurrent': 'two' is not a valid int." in _plain(result.output),
    ) == (2, False, False, True)


def test_the_resume_help_shows_the_concurrency_and_the_limit_wait(client):
    shown = _plain(client()(["resume", "--help"]).output)
    flags = (
        "RUN_ID", "--repo-dir", "--allow-no-verification", "--verify", "--isolation", "--harness-timeout", "--pretty",
        "--max-concurrent", "<int>", "--max-limit-wait",
    )

    assert (MAX_CONCURRENT_HELP in shown, MAX_LIMIT_WAIT_HELP in shown, [flag in shown for flag in flags]) == (
        True, True, [True] * 10,
    )
```

(The file ends with `test_the_resume_isolation_option_shows_none_in_the_help`; keep exactly two blank lines between top-level definitions and one trailing newline.)

- [ ] **Step 6: Run the tests to verify they fail**

Run: `timeout 600 uv run pytest tests/cli/commands/test_resume.py -q`
Expected: FAIL. The new T1 params (`max-concurrent-and-limit-wait`, `limit-wait-zero-is-given`, `limit-wait-fraction`, `max-concurrent-zero-reaches-the-controller`) fail with exit code 2 (`No such option: --max-concurrent` / `--max-limit-wait`); T4 fails (message is `No such option`); T6 fails (help lacks the options). T2 (`no-isolation`) and T5 (`max-concurrent-below-one`) already pass, since `ResumeRun`'s defaults are `None` and the refusal is returned by the mock; the T3 params pass early (exit 2 for `No such option`), which the spec accepts because T4 pins the real message.

- [ ] **Step 7: Implement the options**

In `unlit/cli/commands/resume.py`, change line 7 to:

```python
from unlit.cli.terminal import engine_fail, engine_report, one_of, whole_number, with_warnings
```

Between the `harness_timeouts` option (ends line 54) and the `pretty` option (line 55), insert:

```python
    max_concurrent: int | None = typer.Option(
        None,
        "--max-concurrent",
        metavar="<int>",
        parser=whole_number,
        help=(
            "How many stories run at once from here on, for a milestone run. Replaces the recorded value and is"
            " recorded; without it the run keeps the value it was started with."
        ),
    ),
    max_limit_wait: float | None = typer.Option(
        None,
        "--max-limit-wait",
        min=0,
        help=(
            "Hours a phase may wait for a harness usage limit to reset before it escalates. Replaces the recorded value"
            " and is recorded; without it the run keeps the value it was started with."
        ),
    ),
```

Replace the `ResumeRun(...)` construction (lines 62-65) with:

```python
    cmd = ResumeRun(
        run_id, repo_dir, verify=tuple(verify), allow_no_verification=allow_no_verification, isolation=isolation,
        harness_timeouts=tuple(harness_timeouts), verify_from_env=verify_from_env, verify_json=verify_json(ctx),
        max_concurrent=max_concurrent, max_limit_wait_hours=max_limit_wait,
    )
```

Do not add `min=1` to `--max-concurrent` (the controller refuses below 1) and do not map `0` to `None` anywhere. The `resume()` docstring is unchanged. Nothing else in the function changes.

- [ ] **Step 8: Run the tests to verify they pass**

Run: `timeout 600 uv run pytest tests/cli/commands/test_resume.py -q`
Expected: PASS, all tests.

If `max-limit-wait-negative` passes but for an unexpected reason, that is fine: the assertion is exit 2, controller not called, no `"ok"`. If T6 fails because Rich wraps a help text across a box line, `_plain` already joins whitespace and drops `│`; check the rendered help with `uv run unlit resume --help` before changing anything, and never loosen an assertion.

- [ ] **Step 9: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If ruff reports a line over 120 columns, re-wrap that line (do not add `# noqa`).

- [ ] **Step 10: Commit**

```bash
git add unlit/cli/commands/resume.py tests/cli/commands/test_resume.py
git commit -m "feat(cli): unlit resume takes --max-concurrent and --max-limit-wait"
```

---

## Self-review against the spec

- §1 options and shapes, verbatim help texts → Task 1 Step 7; help texts pinned by Step 1 constants and T6.
- §2.1 → T1 `max-concurrent-and-limit-wait`. §2.2 → T2 `no-isolation`. §2.3 → T1 `limit-wait-zero-is-given`, `limit-wait-fraction`. §2.4 → T1 `max-concurrent-zero-reaches-the-controller`, T5. §2.5 → T3 `max-concurrent-two`, T4. §2.6 → T3 `max-limit-wait-negative`, `max-limit-wait-word`. §2.7 → T6 (all earlier flags plus the new ones). §2.8 → Step 7 leaves docstring and rendering alone.
- §3 tests T1–T6 all present, in `tests/cli/commands/test_resume.py`, ids as named; no rename or removal.
- §5 constraints → Global Constraints; commit message in Step 10.
<!-- task-pipeline: validated -->
