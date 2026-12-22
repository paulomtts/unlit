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
