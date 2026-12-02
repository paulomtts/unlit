# 03.3.3.1 harness: the argv guard — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s argv guard into the `harness` module: the pure rewrite `neutralize`, the re-exec behind a port
(`Reexec`, adapter `InterpreterReexec`, infra `replace_process`), one use case `reexec_neutral` through
`ReexecNeutralService` and `HarnessController`, the bootstrap wiring, a guard that pins the one exec site, and the test
map `test_argv_guard.md`.

**Architecture:** `neutralize` is carried verbatim from `am` into `application/logic/argv_guard.py`, with the variable
renamed `UNLIT_VERIFY_JSON`. The `os.execve` call moves to `unlit/infra/process_exec.py` (`replace_process`), wrapped by
the adapter `InterpreterReexec`, which implements the fire-only port `Reexec`. The service calls `neutralize` and then
the port; the controller turns an `OSError` into `ArgvVisible(ARGV_VISIBLE_WARNING)` and a normal return into
`ArgvLeftAlone()`. Bootstrap builds it all into `App.harness`; no command calls it (milestone 5).

**Tech Stack:** Python 3.13 standard library (`json`, `os`, `ast`, `unittest.mock`, `types`), pytest, ruff, `xarch`.

**Spec:** `docs/superpowers/specs/03-3-3-1-harness-the-1270a6ee.md`, prepended verbatim below under "The spec".

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (the `no-comments` guard); tool directives (`# noqa`, `# type: ignore`, `# pragma:`) only.
- Docstrings state the contract only: what a caller can rely on, never history, implementation or a comparison with `am`.
- Names a caller relies on, exactly: `VERIFY_ENV = "UNLIT_VERIFY_JSON"`, `FROM_ENV_FLAG = "--verify-from-env"`, `VERIFY_FLAG = "--verify"`, `COMMANDS = ("run", "resume")`, `ARGV_VISIBLE_WARNING = "argv: verification commands visible in the process command line"`.
- `AM_` names are not kept; the engine speaks as `unlit`.
- The rewrite is carried exactly; no deviation from `am`, so no section is added to `docs/project/engine-deviations.md`.
- `tests/scenario/` is frozen; never edit it. The `am` pin (`/home/mtts/Code/agent-manager-pin`, `74cc2a0`) is read, never edited.
- Never loosen the profile (`architecture/unlit/unlit.yaml`), a guard, a gate or an existing test; never skip or xfail a test.
- No test asserts on or waits on the wall clock.
- In `unlit/`, only `unlit/infra/process_exec.py` names `execve`.
- Wiring into `run`/`resume` (reading `UNLIT_VERIFY_JSON` under `--verify-from-env`, calling the guard from `main`) is milestone 5: no command calls the use case.
- Keep every addition additive (one controller method, one command, one result union, one bootstrap builder `_harness`): card 03.3.1.1 runs in parallel and may add to `HarnessController`, `contract/commands.py`, `contract/results.py`, `App.harness` and the README's milestone 3 section.
- Line length is 140 (ruff `E501`); `pytest.raises` of a broad exception (`OSError`) needs `match=` (ruff `PT011`).
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Process safety: never `pkill`, `killall` or `kill` by pattern; bound long runs with `timeout` (`timeout 1200 uv run pytest -q`).

## A decision the planner made against the spec's letter

Spec §3.3 types the port `Reexec.exec(...) -> NoReturn`. The planner built the layout on a scratch copy and ran
`uv run xarch check --strict`: the `stand-ins` guard classes any port method whose return annotation is not `None` as a
read port, and reports both "`Reexec` is a read port with no fake" and "`Mock(spec=Reexec)` stands in for Reexec, a read
port". The spec also requires `Mock(spec=Reexec)` and no `tests/fakes/` file. So the port is annotated `-> None`
(fire-only, which it is: nothing is read back), and its docstring still says it does not return when the exec succeeds.
The adapter and `replace_process` keep `-> NoReturn`. With that one change the full layout of this plan was checked
clean by `xarch check --strict` and `ruff check` before the scratch files were removed. No rule is loosened.

## Review Focus

1. **An `OSError` subclass from the exec** (`FileNotFoundError` for a missing interpreter, `PermissionError`) must give `ArgvVisible`, not a crash: Task 3 rows `visible-interpreter-missing` and `visible-permission-denied`.
2. **An `environ` that is a `Mapping` but not a `dict`** (`types.MappingProxyType`) must reach `execve` as a plain `dict`: Task 2, A1 passes a `MappingProxyType` and asserts `type(env) is dict`.
3. **`argv` given as a `tuple`** (the command's type) must reach the port and `execve` as a `list`: Task 2, A1 passes a tuple and asserts `list`; Task 3, I1 passes a tuple through `ReexecNeutral` and asserts the port got a `list` (`call([...])` does not equal a call with a tuple).
4. **`--verify` whose next token is `--`** (`["unlit","run","--verify","--"]`) is a trailing bare `--verify`: `None`. Task 1, U11 third case.
5. **An operator's `UNLIT_VERIFY_JSON` with `--verify-from-env` in argv** must stay untouched and the port never called: Task 3 row `left-alone-already-neutral` carries `{VERIFY_ENV: '["operator"]'}` and expects no port call.

---

## The spec (prepended verbatim)

# 03.3.3.1 harness: the argv guard — design spec

Card `1270a6ee` (story S3 `2ba40d86`, milestone 3). Source: `am` at `74cc2a0`, `src/agent_manager/argv_guard.py`
(93 lines) and `tests/test_argv_guard.py` (20 test functions).

## 1. Purpose

An agent that runs `pkill -f "<verify command>"` matches every process whose command line holds that text. The
engine's own `run`/`resume` command line holds the `--verify` values, so such a `pkill` would kill the engine. The argv
guard moves every `--verify` value out of argv into the environment variable `UNLIT_VERIFY_JSON` and re-execs the
interpreter with `--verify-from-env` in their place. This card brings that guard into the `harness` module: the pure
rewrite, the re-exec behind a port, one use case that joins them, and the test map. It does not wire the guard into a
command.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `harness` takes `argv_guard`; it is "the only place a harness process is started". | design §6, l. 145 (table row `harness`) |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller. | design §6, l. 138-140 |
| The engine speaks as `unlit`: the internal variable becomes `UNLIT_VERIFY_JSON`; `AM_` names are not kept. | design §5, l. 112-116 |
| Code is brought over as it is; layout may change, behaviour may not, except an obvious defect, which gets a section in `docs/project/engine-deviations.md`. | design §6, l. 161-162 (split may move code, never change what it does); card rules |
| Tests reshaped to this repository's tiers and shapes; a test map row for every `am` test; a behaviour no `unlit` test proves is a finding. | design §7, l. 177-191 |
| Milestone 3 lands "the argv guard" with reshaped tests and the test map. | design §7, l. 173 |
| Wiring into `run`/`resume` (reading the variable under `--verify-from-env`, calling the guard first in `main`) is milestone 5. | design §7, l. 175; card |
| No `#` comments; contract-only docstrings; never loosen the profile, a guard, a gate or an existing test. | `CLAUDE.md` "Rules for every card" |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. | `CLAUDE.md` "Gates" |

## 3. Observable behaviour

### 3.1 Names (values a caller may rely on)

| Name | Value |
|---|---|
| `VERIFY_ENV` | `"UNLIT_VERIFY_JSON"` |
| `FROM_ENV_FLAG` | `"--verify-from-env"` |
| `VERIFY_FLAG` | `"--verify"` |
| `COMMANDS` | `("run", "resume")` |
| `ARGV_VISIBLE_WARNING` | `"argv: verification commands visible in the process command line"` (exact text, unchanged from `am`: it names no tool) |

### 3.2 `neutralize(argv, environ)` — pure

Input: `argv` (sequence of strings, `argv[0]` is the program), `environ` (mapping of strings). Output: `None` ("leave
the process alone") or the pair `(new_argv: list[str], new_environ: dict[str, str])`.

Let `end` be the index of the first `--` in `argv`, or `len(argv)` when there is none. Only `argv[2:end]` is read.

Returns `None` when any of:

1. `len(argv) < 2`, or `argv[1]` is not in `COMMANDS` (`status`, `logs`, `[]`, `["unlit"]` …);
2. `--verify-from-env` is already in `argv[2:end]` (anywhere, even with a `--verify` beside it): re-execing would
   overwrite the operator's `UNLIT_VERIFY_JSON`;
3. a bare `--verify` is the last token before `end` (`[..., "--verify"]` or `[..., "--verify", "--", "x"]`): the
   command-line parser reports the missing value itself;
4. no `--verify X` and no `--verify=X` occurs in `argv[2:end]` (a `--verify` only after `--` counts as none).

Otherwise:

- a bare `--verify` takes the next token as its value whatever it looks like (`--verify --card x` gives the value
  `--card` and keeps `x`);
- `--verify=X` takes everything after the first `=` (`--verify=a=b` gives `a=b`; `--verify=` gives `""`);
- every `--verify` and its value leave argv; every other token of `argv[2:end]` keeps its order; identity options and
  positionals (`resume R`) stay;
- `new_argv == [argv[0], argv[1], "--verify-from-env", *kept, *argv[end:]]`: tokens from `--` on are copied as they
  are and never read;
- `new_environ` is a copy of `environ` with `UNLIT_VERIFY_JSON` set to `json.dumps(values)`, values in command-line
  order; an existing `UNLIT_VERIFY_JSON` is overwritten, every other key kept;
- values with quotes, backslashes, newlines, non-ASCII or the empty string round-trip through `json.loads`;
- neither `argv` nor `environ` is mutated.

No deviation from `am`: the rewrite is carried exactly. (Known, kept: a `--` consumed as some other option's value is
still read as the terminator, so the guard then leaves `--verify` visible; this fails safe and no `am` test or
recording pins otherwise. Not a defect fix for this card.)

### 3.3 The re-exec port and its adapter

- Port `Reexec` (Protocol, `application/ports/reexec.py`), one method
  `exec(argv: Sequence[str], environ: Mapping[str, str]) -> NoReturn`: replace this process with the interpreter
  running `argv` under `environ`; does not return when the exec succeeds; raises `OSError` when it fails, and then this
  process goes on unchanged.
- Adapter `InterpreterReexec(executable: str, replace_process: Callable[[str, Sequence[str], Mapping[str, str]], NoReturn] = <infra replace_process>)`
  (`adapters/interpreter_reexec.py`): `exec(argv, environ)` calls
  `replace_process(executable, [executable, *argv], dict(environ))` once and lets an `OSError` from it propagate. It reads no
  ambient state (no `os.environ`, no `sys.argv`); `executable` is handed in by bootstrap (`sys.executable`). `argv[0]`
  of the console script is the script's path, so the interpreter runs the same script again.
- Infra client `unlit/infra/process_exec.py`: `def replace_process(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn`,
  a thin call of `os.execve`, docstring "Replace this process, as `os.execve` does." It is the only place in `unlit/`
  that names `execve` (see §3.6); its own name is `replace_process`, not `execve`, so the adapter that imports it is not
  a second site (guard G1 flags any import of a name `execve`).

### 3.4 The use case: re-exec with a neutral argv

- Contract (`unlit/modules/harness/contract/`):
  - command `ReexecNeutral(argv: tuple[str, ...], environ: Mapping[str, str])` (frozen dataclass): `argv` as the
    process received it, `environ` the process's current environment; the caller reads both (bootstrap/`main` in
    milestone 5), the module never does;
  - results: `ArgvLeftAlone()` (nothing to move: the process goes on with its argv and no warning) and
    `ArgvVisible(warning: str)` (the exec failed: the process goes on with its original argv and environment, and
    `warning` is `ARGV_VISIBLE_WARNING`); `ReexecNeutralResult = ArgvLeftAlone | ArgvVisible`.
  - exported from `contract/__init__.py`.
- Service `ReexecNeutralService(reexec: Reexec)` (`application/services/reexec_neutral_service.py`), method
  `reexec_neutral(argv, environ) -> None`: calls `neutralize`; when it is `None`, returns without touching the port;
  otherwise calls `reexec.exec(new_argv, new_environ)` (which does not return on success, raises `OSError` on
  failure).
- Controller `HarnessController(reexec_neutral: ReexecNeutralService)` (`application/controller.py`), method
  `reexec_neutral(cmd: ReexecNeutral) -> ReexecNeutralResult`: an `OSError` from the service becomes
  `ArgvVisible(ARGV_VISIBLE_WARNING)`; a normal return becomes `ArgvLeftAlone()`; any other exception propagates. On a
  successful exec nothing comes back: the process is replaced.
- Bootstrap (`unlit/bootstrap/app.py`) builds `InterpreterReexec(sys.executable)`, the service and the controller, and
  `App` gains `harness: HarnessController`, because the profile requires every `*Service`, `*Controller` and adapter
  class to be built by bootstrap (`architecture/unlit/unlit.yaml` l. 79, 98, 117). No command calls it.

### 3.5 Error paths

| Condition | Observable result |
|---|---|
| `argv` not a `run`/`resume` command, already neutral, bare trailing `--verify`, or no `--verify` | `ArgvLeftAlone()`; the port is never called |
| The exec raises `OSError` (e.g. `ENOEXEC`, `ENOENT`, `E2BIG`) | `ArgvVisible("argv: verification commands visible in the process command line")`; the environment the caller passed is not mutated |
| The exec raises anything other than `OSError` | propagates out of the controller unchanged |
| The exec succeeds | the process is replaced; no result |

### 3.6 Exactly one exec site

`am` pinned "only `argv_guard` calls `os.execve`". In `unlit` the property is: in `unlit/`, only
`unlit/infra/process_exec.py` names `execve` (an attribute `.execve` or an import alias `execve`). A new guard test in
`tests/architecture/` pins it.

## 4. File structure (each path checked with `uv run xarch where`)

| Path | Part | Responsibility |
|---|---|---|
| `unlit/modules/harness/application/logic/argv_guard.py` | logic (pure, no libraries) | the five names of §3.1 and `neutralize` |
| `unlit/modules/harness/application/ports/reexec.py` | ports | `Reexec` Protocol |
| `unlit/infra/process_exec.py` | infra | `replace_process` |
| `unlit/modules/harness/adapters/interpreter_reexec.py` | adapters (must import infra: it imports `unlit.infra.process_exec.replace_process` as the default) | `InterpreterReexec` |
| `unlit/modules/harness/application/services/reexec_neutral_service.py` | services | `ReexecNeutralService` |
| `unlit/modules/harness/application/controller.py` (0 bytes today) | controller | `HarnessController` |
| `unlit/modules/harness/contract/commands.py`, `contract/results.py`, `contract/__init__.py` | contract | `ReexecNeutral`, `ArgvLeftAlone`, `ArgvVisible`, `ReexecNeutralResult` |
| `unlit/bootstrap/app.py` | bootstrap | build the above; `App.harness` |
| `tests/modules/harness/application/logic/test_argv_guard.py` | unit | `neutralize` |
| `tests/modules/harness/adapters/test_interpreter_reexec.py` | unit | the adapter's translation, with an injected stub `replace_process` |
| `tests/modules/harness/application/test_reexec_neutral.py` | integration | one row per `ReexecNeutralResult` variant through the controller; the file name is what the `scenario-coverage` guard expects for `ReexecNeutralResult` |
| `tests/architecture/test_one_exec_site.py` | guard | §3.6 |
| `docs/project/engine-test-map/test_argv_guard.md` | doc | the map (§6) |
| `docs/project/engine-test-map/README.md` | doc | a `## Milestone 3: the files mapped` section with this map's row (create it if absent, else add the row); `argv_guard.py` and `tests/test_argv_guard.py` moved out of "Not yet brought over" (l. 779, 819) into a "Milestone 3 brought over" line; the row's counts are Tests 20, Mapped 19, Left 1, Added 4 (counted as the Milestone 1 rules say) |

`Reexec` is a fire-only port (nothing is read back), so the integration test uses `Mock(spec=Reexec)` with a
`side_effect` (AGENTS.md "How tests are written"); no `tests/fakes/` file is added.

If `xarch check --strict` reports a finding this layout cannot clear without loosening a rule (for example
`pass-through` on the controller or the adapter, or `dead-code` on the port), stop and report it; do not work around it.

**Parallel sibling.** Card 03.3.1.1 (branch `m033/task-03-3-1-1-harness-54029bf4`) runs at the same time and may also
create `HarnessController`, `contract/commands.py`, `contract/results.py`, `App.harness` and the README's milestone 3
section. Keep every addition additive (one method, one command, one result union, one bootstrap builder function
`_harness`) so the integrate merge is a union of both.

## 5. Tests

### 5.1 Unit: `tests/modules/harness/application/logic/test_argv_guard.py`

Unit tier because `neutralize` is a pure function in `application/logic/`: no port, no I/O, no fakes. Program name
`"unlit"`. Helper (module-level public function, not prefixed `_` if other files might use it; local is fine):
`json.loads(env[VERIFY_ENV])`.

| # | Test | Proves |
|---|---|---|
| U1 | `test_a_verify_pair_moves_to_the_environment` | `["unlit","run","--card","c","--branch-prefix","p","--verify","uv run pytest"]` → `["unlit","run",FROM_ENV_FLAG,"--card","c","--branch-prefix","p"]`, values `["uv run pytest"]` |
| U2 | `test_the_equals_spelling_moves_to_the_environment` | same with `--verify=uv run pytest` |
| U3 | `test_repeated_and_mixed_spellings_keep_command_line_order` | values `["a","b","c2"]`, argv `[..., FROM_ENV_FLAG, "--card","c"]` |
| U4 | `test_resume_keeps_the_run_id_positional` | `["unlit","resume","R","--verify=a","--verify","b"]` → `["unlit","resume",FROM_ENV_FLAG,"R"]`, `["a","b"]` |
| U5 | `test_awkward_values_round_trip_through_json` (parametrized over the six values of `am`, each in both spellings) | quotes, double quotes, backslash, newline, `café`, `""` |
| U6 | `test_the_equals_spelling_splits_on_the_first_equals_only` | `a=b` |
| U7 | `test_a_bare_verify_consumes_a_following_dash_token` | value `--card`, argv keeps `x` |
| U8 | `test_no_verify_returns_none` (3 params) | identity options alone, `resume R`, bare `run` |
| U9 | `test_an_already_neutral_argv_returns_none` (3 params) | `--verify-from-env` anywhere before `--`, with or without `--verify` |
| U10 | `test_other_subcommands_and_short_argv_return_none` (4 params) | `status`, `logs`, `["unlit"]`, `[]` |
| U11 | `test_a_trailing_bare_verify_returns_none` (2 params) | at the end; before `--` |
| U12 | `test_tokens_after_a_terminator_are_copied_and_never_read` | `[..., "--", "--verify", "b", FROM_ENV_FLAG]` copied; values `["a"]` |
| U13 | `test_only_a_terminator_after_it_returns_none` | a `--verify` only after `--` |
| U14 | `test_an_existing_variable_is_overwritten_and_the_rest_kept` | `{UNLIT_VERIFY_JSON: '["fresh"]', PATH, HOME}` exactly |
| U15 | `test_neither_input_is_mutated` | argv and environ equal their copies after the call |
| U16 (added) | `test_the_names_are_the_unlit_ones` | `VERIFY_ENV == "UNLIT_VERIFY_JSON"`, `FROM_ENV_FLAG == "--verify-from-env"`, `COMMANDS == ("run","resume")`, `ARGV_VISIBLE_WARNING` exact text |

### 5.2 Unit: `tests/modules/harness/adapters/test_interpreter_reexec.py`

Unit tier: an adapter handed a stub of its infra client (the `replace_process` callable) and checked for what it translates.
The stub records `(path, list(args), dict(env))` and raises a test-local exception `Execed` to stand for "does not
return". No monkeypatch of `os`.

| # | Test | Proves |
|---|---|---|
| A1 | `test_exec_runs_the_interpreter_on_the_script_and_argv` | `InterpreterReexec("/py", stub).exec(["/usr/bin/unlit","run",FROM_ENV_FLAG,"--card","c"], {"UNLIT_VERIFY_JSON":'["x"]',"UNLIT_TEST_KEPT":"yes"})` raises `Execed`; one call `("/py", ["/py","/usr/bin/unlit","run",FROM_ENV_FLAG,"--card","c"], {...same env...})` |
| A2 | `test_an_exec_failure_propagates_as_os_error` | stub raises `OSError("exec format error")` → `exec` raises that `OSError` |

### 5.3 Integration: `tests/modules/harness/application/test_reexec_neutral.py`

Integration tier: one use case driven through the real `HarnessController` and `ReexecNeutralService`, its port a
`Mock(spec=Reexec)`. One Given/When/Then table, one row per `ReexecNeutralResult` variant (each with an `id`), plus the
path with no result. `given` is the port's `side_effect`; `when` a `ReexecNeutral`; `then` the result; the table also
lists the port calls expected (the Result cannot say what was execed). The table test is
`test_reexec_neutral_result`, parametrized over the rows (a row's reference in the map is
`tests/modules/harness/application/test_reexec_neutral.py::test_reexec_neutral_result[<row id>]`).

| Row id | given | when (argv) | then | port calls |
|---|---|---|---|---|
| `left-alone-no-verify` | — | `("unlit","run","--card","c")` | `ArgvLeftAlone()` | none |
| `left-alone-already-neutral` | — | `("unlit","run",FROM_ENV_FLAG,"--verify","x")` | `ArgvLeftAlone()` | none |
| `left-alone-other-command` | — | `("unlit","status","--verify","x")` | `ArgvLeftAlone()` | none |
| `visible-exec-failed` | `OSError("exec format error")` | `("/usr/bin/unlit","run","--verify","x")` | `ArgvVisible("argv: verification commands visible in the process command line")` | one, with the neutral argv and env |

Separate tests (not table rows, since no Result comes back):

| # | Test | Proves |
|---|---|---|
| I1 | `test_a_neutralizable_argv_reaches_the_port_neutral` | `side_effect` a test-local `Execed`; `ReexecNeutral(("/usr/bin/unlit","run","--card","c","--verify","uv run pytest"), {"UNLIT_TEST_KEPT":"yes"})` raises `Execed`; the port got `(["/usr/bin/unlit","run",FROM_ENV_FLAG,"--card","c"], {"UNLIT_TEST_KEPT":"yes","UNLIT_VERIFY_JSON":'["uv run pytest"]'})` |
| I2 | `test_an_error_the_controller_does_not_handle_propagates` | `side_effect=RuntimeError("boom")` → `pytest.raises(RuntimeError)` |
| I3 | `test_the_callers_environment_is_not_mutated_when_the_exec_fails` | the environ dict passed in equals its copy after `ArgvVisible` |

### 5.4 Guard: `tests/architecture/test_one_exec_site.py`

Guard tier: reads the source tree, fails on a rule whatever the app does.

| # | Test | Proves |
|---|---|---|
| G1 | `test_only_the_infra_exec_client_names_execve` | an `ast` scan of every `*.py` under `unlit/` finds `.execve` attributes or `execve` import aliases only in `infra/process_exec.py` |

No test asserts on or waits on the wall clock; nothing is skipped or marked xfail.

## 6. The test map: `docs/project/engine-test-map/test_argv_guard.md`

Layout as `test_limits.md`: `Source:` line (`am` at `74cc2a0`, `tests/test_argv_guard.py`, card `1270a6ee`),
`## Findings`, `## Where each name went`, `## Tests` (`am test | verdict | unlit test | note`, the `am` test named with
its line, as `test_limits.md` does). This card alone names the file, so every row is this card's.

Where each name went: `VERIFY_ENV` (now `"UNLIT_VERIFY_JSON"`), `FROM_ENV_FLAG`, `VERIFY_FLAG`, `COMMANDS`,
`ARGV_VISIBLE_WARNING`, `neutralize` → `application/logic/argv_guard.py`; `reexec_neutral` → `ReexecNeutralService` +
`HarnessController.reexec_neutral` (the `OSError` → warning) + port `Reexec` + adapter `InterpreterReexec` + infra
`replace_process` (the only caller of `os.execve`).

| `am` test (line) | verdict | `unlit` test |
|---|---|---|
| `test_a_verify_pair_moves_to_the_environment:23` | moved | U1 |
| `test_the_equals_spelling_moves_to_the_environment:33` | moved | U2 |
| `test_repeated_and_mixed_spellings_keep_command_line_order:43` | moved | U3 |
| `test_resume_keeps_the_run_id_positional:53` | moved | U4 |
| `test_awkward_values_round_trip_through_json:72` | moved | U5 |
| `test_the_equals_spelling_splits_on_the_first_equals_only:84` | moved | U6 |
| `test_a_bare_verify_consumes_a_following_dash_token:91` | moved | U7 |
| `test_no_verify_returns_none:107` | moved | U8 |
| `test_an_already_neutral_argv_returns_none:120` | moved | U9 |
| `test_other_subcommands_and_short_argv_return_none:129` | moved | U10 |
| `test_a_trailing_bare_verify_returns_none:141` | moved | U11 |
| `test_tokens_after_a_terminator_are_copied_and_never_read:146` | moved | U12 |
| `test_only_a_terminator_after_it_returns_none:156` | moved | U13 |
| `test_an_existing_variable_is_overwritten_and_the_rest_kept:161` | moved | U14 |
| `test_neither_input_is_mutated:170` | moved | U15 |
| `test_the_module_imports_only_the_stdlib:182` | left | the profile gives `application/logic/` no libraries and `xarch check --strict` (run by `tests/architecture/test_rules.py`) refuses any other import |
| `test_reexec_neutral_execs_the_interpreter_on_the_neutral_argv:198` | reshaped | I1 (the neutral argv and env reach the port) and A1 (the interpreter path, the script and the kept variable) |
| `test_reexec_neutral_leaves_a_neutral_argv_alone:220` | reshaped | rows `left-alone-*` of `test_reexec_neutral` |
| `test_reexec_neutral_returns_the_warning_when_the_exec_fails:231` | reshaped | row `visible-exec-failed` of `test_reexec_neutral`, A2, U16 |
| `test_only_argv_guard_calls_os_execve:245` | reshaped | G1 |

The `U1`..`G1` labels of §5 are shorthand: in the map's `unlit test` cell write the full
`tests/modules/harness/...::<function>` reference (or an alias the map defines as `` `U` is `tests/...` ``, as
`test_journal.md` does); a label such as `U1` is not a reference the meta-test reads. Plus `added` rows for U16, A2, I2,
I3. Non-`left` rows name real test functions (or `file::function[row-id]`
in the form the meta-test `test_map_rows_name_real_tests.py` accepts; `path::function[row-id]`, the form `test_journal.md` l. 57 uses for a table row).

Findings (each ends with what closes it):

1. Nothing yet reads `UNLIT_VERIFY_JSON` back under `--verify-from-env`, and no command calls the guard first:
   `am`'s `cli.py` l. 698-704 and l. 1771-1798. Milestone 5.

## 7. Out of scope

- Reading and decoding `UNLIT_VERIFY_JSON` under `--verify-from-env`, the hidden flag on `run`/`resume`, and calling
  the guard from `main` (milestone 5); publishing `VERIFY_ENV`/`FROM_ENV_FLAG` through `domain/published.py` and
  `contract/` for that use (milestone 5, when a caller exists).
- `detach.py` (card 03.3.3.2) and `locks.py` (card 03.3.3.3); the launcher, isolation, timeouts and limits (stories
  S1, S2 of milestone 3).
- `am`'s `tests/test_readme.py` rows on the guard (l. 670-673): README work is not this card's.
- Any change to `tests/scenario/`.

## 8. Deviations

None. The rename `AM_VERIFY_JSON` → `UNLIT_VERIFY_JSON` is the design's decision (design §5, l. 112-116), not a
deviation; no section is added to `docs/project/engine-deviations.md`.

## 9. Review focus for the planner

1. `OSError` subclasses (`FileNotFoundError` for a missing interpreter, `PermissionError`) must all give
   `ArgvVisible`: add a row or parametrize `visible-exec-failed` over `FileNotFoundError` and `PermissionError`.
2. An `environ` passed as a non-`dict` `Mapping` (e.g. `types.MappingProxyType`) must still give a plain `dict` to
   `execve`: assert in A1 with a `MappingProxyType` input.
3. `argv` passed as a `tuple` (the command's type) must give `list` argv to the port and to `execve`.
4. A `--verify` value equal to `--` before the terminator (`["unlit","run","--verify","--"]`) is a trailing bare
   `--verify`: `None` (covered by U11's second case; keep it).
5. `UNLIT_VERIFY_JSON` already in the caller's environment with `--verify-from-env` in argv must stay untouched
   (`ArgvLeftAlone`, port not called): row `left-alone-already-neutral` with that variable in `environ`.

---

## File structure

| Path | Action | Responsibility |
|---|---|---|
| `unlit/modules/harness/application/logic/argv_guard.py` | create | the five names and `neutralize` (pure, stdlib `json` only) |
| `unlit/infra/process_exec.py` | create | `replace_process`, the only `os.execve` call |
| `unlit/modules/harness/adapters/interpreter_reexec.py` | create | `InterpreterReexec`: prepends the interpreter, copies env to a `dict` |
| `unlit/modules/harness/application/ports/reexec.py` | create | `Reexec` Protocol (fire-only) |
| `unlit/modules/harness/application/services/reexec_neutral_service.py` | create | `ReexecNeutralService.reexec_neutral` |
| `unlit/modules/harness/application/controller.py` | modify (0 bytes today) | `HarnessController.reexec_neutral` |
| `unlit/modules/harness/contract/commands.py` | create | `ReexecNeutral` |
| `unlit/modules/harness/contract/results.py` | create | `ArgvLeftAlone`, `ArgvVisible`, `ReexecNeutralResult` |
| `unlit/modules/harness/contract/__init__.py` | modify (0 bytes today) | re-export the four names |
| `unlit/bootstrap/app.py` | modify | `_harness()`, `App.harness` |
| `tests/modules/harness/application/__init__.py` | create (empty) | package |
| `tests/modules/harness/application/logic/__init__.py` | create (empty) | package |
| `tests/modules/harness/adapters/__init__.py` | create (empty) | package |
| `tests/modules/harness/application/logic/test_argv_guard.py` | create | unit: U1–U16 |
| `tests/modules/harness/adapters/test_interpreter_reexec.py` | create | unit: A1, A2 |
| `tests/modules/harness/application/test_reexec_neutral.py` | create | integration: the table and I1–I3 |
| `tests/architecture/test_one_exec_site.py` | create | guard: G1 |
| `docs/project/engine-test-map/test_argv_guard.md` | create | the map |
| `docs/project/engine-test-map/README.md` | modify | milestone 3 section; "Not yet brought over" lines |

Four tasks: (1) the pure rewrite; (2) the exec site, its adapter and the guard; (3) the use case and its wiring;
(4) the test map. Each leaves the three gates green (the planner checked that a logic file used only by its tests, and
an infra file with no test, raise no `xarch --strict` finding).

---

### Task 1: The pure rewrite `neutralize`

**Files:**
- Create: `unlit/modules/harness/application/logic/argv_guard.py`
- Create: `tests/modules/harness/application/__init__.py` (empty)
- Create: `tests/modules/harness/application/logic/__init__.py` (empty)
- Test: `tests/modules/harness/application/logic/test_argv_guard.py`

**Interfaces:**
- Consumes: nothing.
- Produces (module `unlit.modules.harness.application.logic.argv_guard`):
  - `VERIFY_ENV: str = "UNLIT_VERIFY_JSON"`
  - `FROM_ENV_FLAG: str = "--verify-from-env"`
  - `VERIFY_FLAG: str = "--verify"`
  - `COMMANDS: tuple[str, str] = ("run", "resume")`
  - `ARGV_VISIBLE_WARNING: str = "argv: verification commands visible in the process command line"`
  - `def neutralize(argv: Sequence[str], environ: Mapping[str, str]) -> tuple[list[str], dict[str, str]] | None`

- [ ] **Step 1: Create the two empty test package files**

```bash
mkdir -p tests/modules/harness/application/logic
touch tests/modules/harness/application/__init__.py tests/modules/harness/application/logic/__init__.py
```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/harness/application/logic/test_argv_guard.py`:

```python
"""Unit: `neutralize` moves every `--verify` value of `unlit run` and `unlit resume` out of argv."""
import json

import pytest

from unlit.modules.harness.application.logic.argv_guard import (
    ARGV_VISIBLE_WARNING,
    COMMANDS,
    FROM_ENV_FLAG,
    VERIFY_ENV,
    VERIFY_FLAG,
    neutralize,
)


def _moved(argv: list[str]) -> tuple[list[str], list[str]]:
    neutral = neutralize(argv, {})
    assert neutral is not None
    new_argv, new_env = neutral
    return new_argv, json.loads(new_env[VERIFY_ENV])


def test_a_verify_pair_moves_to_the_environment():
    moved = _moved(["unlit", "run", "--card", "c", "--branch-prefix", "p", "--verify", "uv run pytest"])
    assert moved == (["unlit", "run", FROM_ENV_FLAG, "--card", "c", "--branch-prefix", "p"], ["uv run pytest"])


def test_the_equals_spelling_moves_to_the_environment():
    moved = _moved(["unlit", "run", "--card", "c", "--branch-prefix", "p", "--verify=uv run pytest"])
    assert moved == (["unlit", "run", FROM_ENV_FLAG, "--card", "c", "--branch-prefix", "p"], ["uv run pytest"])


def test_repeated_and_mixed_spellings_keep_command_line_order():
    moved = _moved(["unlit", "run", "--verify", "a", "--card", "c", "--verify=b", "--verify", "c2"])
    assert moved == (["unlit", "run", FROM_ENV_FLAG, "--card", "c"], ["a", "b", "c2"])


def test_resume_keeps_the_run_id_positional():
    moved = _moved(["unlit", "resume", "R", "--verify=a", "--verify", "b"])
    assert moved == (["unlit", "resume", FROM_ENV_FLAG, "R"], ["a", "b"])


@pytest.mark.parametrize("spell", [
    pytest.param(lambda value: [VERIFY_FLAG, value], id="as a bare verify and its value"),
    pytest.param(lambda value: [f"{VERIFY_FLAG}={value}"], id="as the equals spelling"),
])
@pytest.mark.parametrize("value", [
    pytest.param("uv run pytest -k 'not slow'", id="single quotes round-trip"),
    pytest.param('echo "double"', id="double quotes round-trip"),
    pytest.param("back\\slash", id="a backslash round-trips"),
    pytest.param("line one\nline two", id="a newline round-trips"),
    pytest.param("pytest -k café", id="non-ascii round-trips"),
    pytest.param("", id="the empty string round-trips"),
])
def test_awkward_values_round_trip_through_json(spell, value):
    assert _moved(["unlit", "run", "--card", "c", *spell(value)]) == (["unlit", "run", FROM_ENV_FLAG, "--card", "c"], [value])


def test_the_equals_spelling_splits_on_the_first_equals_only():
    assert _moved(["unlit", "run", "--verify=a=b"]) == (["unlit", "run", FROM_ENV_FLAG], ["a=b"])


def test_a_bare_verify_consumes_a_following_dash_token():
    assert _moved(["unlit", "run", "--verify", "--card", "x"]) == (["unlit", "run", FROM_ENV_FLAG, "x"], ["--card"])


@pytest.mark.parametrize("argv", [
    pytest.param(["unlit", "run", "--story", "M", "--branch-prefix", "p"], id="identity options alone are left alone"),
    pytest.param(["unlit", "resume", "R"], id="a resume with only its run id is left alone"),
    pytest.param(["unlit", "run"], id="a bare run is left alone"),
])
def test_no_verify_returns_none(argv):
    assert neutralize(argv, {}) is None


@pytest.mark.parametrize("argv", [
    pytest.param(["unlit", "run", FROM_ENV_FLAG, "--card", "c"], id="the flag alone leaves argv alone"),
    pytest.param(["unlit", "run", FROM_ENV_FLAG, "--card", "c", "--verify", "x"], id="the flag beside a verify leaves argv alone"),
    pytest.param(["unlit", "resume", "R", "--verify=x", FROM_ENV_FLAG], id="the flag last leaves argv alone"),
])
def test_an_already_neutral_argv_returns_none(argv):
    assert neutralize(argv, {}) is None


@pytest.mark.parametrize("argv", [
    pytest.param(["unlit", "status", "--verify", "x"], id="status is left alone"),
    pytest.param(["unlit", "logs", "--verify=x"], id="logs is left alone"),
    pytest.param(["unlit"], id="the program alone is left alone"),
    pytest.param([], id="an empty argv is left alone"),
])
def test_other_subcommands_and_short_argv_return_none(argv):
    assert neutralize(argv, {}) is None


@pytest.mark.parametrize("argv", [
    pytest.param(["unlit", "run", "--card", "c", "--verify"], id="a verify last is left to the parser"),
    pytest.param(["unlit", "run", "--card", "c", "--verify", "--", "x"], id="a verify just before the terminator is left to the parser"),
    pytest.param(["unlit", "run", "--verify", "--"], id="a verify whose next token is the terminator is left to the parser"),
])
def test_a_trailing_bare_verify_returns_none(argv):
    assert neutralize(argv, {}) is None


def test_tokens_after_a_terminator_are_copied_and_never_read():
    moved = _moved(["unlit", "run", "--verify", "a", "--", "--verify", "b", FROM_ENV_FLAG])
    assert moved == (["unlit", "run", FROM_ENV_FLAG, "--", "--verify", "b", FROM_ENV_FLAG], ["a"])


def test_only_a_terminator_after_it_returns_none():
    assert neutralize(["unlit", "run", "--card", "c", "--", "--verify", "x"], {}) is None


def test_an_existing_variable_is_overwritten_and_the_rest_kept():
    neutral = neutralize(["unlit", "run", "--verify", "fresh"], {VERIFY_ENV: '["stale"]', "PATH": "/bin", "HOME": "/h"})
    assert neutral is not None
    assert neutral[1] == {VERIFY_ENV: '["fresh"]', "PATH": "/bin", "HOME": "/h"}


def test_neither_input_is_mutated():
    argv = ["unlit", "run", "--card", "c", "--verify", "x"]
    environ = {VERIFY_ENV: '["stale"]', "PATH": "/bin"}
    argv_before, environ_before = list(argv), dict(environ)
    neutralize(argv, environ)
    assert (argv, environ) == (argv_before, environ_before)


def test_the_names_are_the_unlit_ones():
    assert (VERIFY_ENV, FROM_ENV_FLAG, VERIFY_FLAG, COMMANDS, ARGV_VISIBLE_WARNING) == (
        "UNLIT_VERIFY_JSON",
        "--verify-from-env",
        "--verify",
        ("run", "resume"),
        "argv: verification commands visible in the process command line",
    )
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/harness/application/logic/test_argv_guard.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.harness.application.logic.argv_guard'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/harness/application/logic/argv_guard.py`:

```python
import json
from collections.abc import Mapping, Sequence

VERIFY_ENV = "UNLIT_VERIFY_JSON"
"""Carries the verification commands across the re-exec, as a JSON list of strings."""

FROM_ENV_FLAG = "--verify-from-env"
"""The hidden `run`/`resume` flag that reads the commands from `VERIFY_ENV`."""

VERIFY_FLAG = "--verify"
"""The option whose values leave argv."""

COMMANDS = ("run", "resume")
"""The subcommands that take `--verify`; argv for any other is left alone."""

ARGV_VISIBLE_WARNING = "argv: verification commands visible in the process command line"
"""The warning given when the re-exec failed and the original argv stands."""


def neutralize(argv: Sequence[str], environ: Mapping[str, str]) -> tuple[list[str], dict[str, str]] | None:
    """The neutral argv and environment for `argv`, or `None` to leave the process alone.

    `argv[0]` is the program; only the tokens between `argv[1]` and the first `--` are read. `None` unless `argv[1]`
    is in `COMMANDS` and at least one `--verify X` or `--verify=X` comes before any `--`; also `None` when
    `--verify-from-env` is already there, or a bare `--verify` is the last token read. A bare `--verify` takes the next
    token whatever it looks like; `--verify=X` takes everything after the first `=`. Otherwise every `--verify` and its
    value are removed, `--verify-from-env` is inserted at index 2, every other token keeps its order, the tokens from
    `--` on are copied as they are, and the returned environment is a copy of `environ` with `UNLIT_VERIFY_JSON` set to
    the JSON list of the values in command-line order. Neither input is mutated.
    """
    if len(argv) < 2 or argv[1] not in COMMANDS:
        return None
    end = argv.index("--") if "--" in argv else len(argv)
    if FROM_ENV_FLAG in argv[2:end]:
        return None
    kept: list[str] = []
    values: list[str] = []
    index = 2
    while index < end:
        token = argv[index]
        if token == VERIFY_FLAG:
            if index + 1 == end:
                return None
            values.append(argv[index + 1])
            index += 2
            continue
        if token.startswith(VERIFY_FLAG + "="):
            values.append(token.partition("=")[2])
        else:
            kept.append(token)
        index += 1
    if not values:
        return None
    new_argv = [argv[0], argv[1], FROM_ENV_FLAG, *kept, *argv[end:]]
    return new_argv, {**environ, VERIFY_ENV: json.dumps(values)}
```

Note for the implementer: `argv.index("--")` on a `Sequence` works for both `list` and `tuple`.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/harness/application/logic/test_argv_guard.py -q`
Expected: `36 passed` (U1–U4: 4, U5: 12, U6–U7: 2, U8: 3, U9: 3, U10: 4, U11: 3, U12–U16: 5); none skipped.

- [ ] **Step 6: Run the gates**

Run: `timeout 1200 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch` prints `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/harness/application/logic/argv_guard.py tests/modules/harness/application/__init__.py tests/modules/harness/application/logic/__init__.py tests/modules/harness/application/logic/test_argv_guard.py
git commit -m "harness: the argv guard's pure rewrite, neutralize"
```

---

### Task 2: The exec site, its adapter, and the one-exec-site guard

**Files:**
- Create: `unlit/infra/process_exec.py`
- Create: `unlit/modules/harness/adapters/interpreter_reexec.py`
- Create: `tests/modules/harness/adapters/__init__.py` (empty)
- Test: `tests/modules/harness/adapters/test_interpreter_reexec.py`
- Test: `tests/architecture/test_one_exec_site.py`

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces:
  - `unlit.infra.process_exec.replace_process(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn`
  - `unlit.modules.harness.adapters.interpreter_reexec.InterpreterReexec(executable: str, replace_process: Callable[[str, Sequence[str], Mapping[str, str]], NoReturn] = <infra replace_process>)`
    with `exec(self, argv: Sequence[str], environ: Mapping[str, str]) -> NoReturn`: calls
    `replace_process(executable, [executable, *argv], dict(environ))` once; an `OSError` propagates.

- [ ] **Step 1: Write the failing guard test**

Create `tests/architecture/test_one_exec_site.py`:

```python
"""Guard: in `unlit/`, only the infra exec client names `execve`."""

import ast
from pathlib import Path

PACKAGE = Path(__file__).parents[2] / "unlit"


def _names_execve(tree: ast.AST) -> bool:
    return any(
        (isinstance(node, ast.Attribute) and node.attr == "execve")
        or (isinstance(node, ast.alias) and "execve" in (node.name, node.asname))
        for node in ast.walk(tree)
    )


def test_only_the_infra_exec_client_names_execve():
    sites = {
        path.relative_to(PACKAGE).as_posix()
        for path in PACKAGE.rglob("*.py")
        if _names_execve(ast.parse(path.read_text(encoding="utf-8")))
    }
    assert sites == {"infra/process_exec.py"}
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/architecture/test_one_exec_site.py -q`
Expected: FAIL, `AssertionError: assert set() == {'infra/process_exec.py'}`.

- [ ] **Step 3: Write the failing adapter tests**

```bash
touch tests/modules/harness/adapters/__init__.py
```

Create `tests/modules/harness/adapters/test_interpreter_reexec.py`:

```python
"""Unit: `InterpreterReexec` hands its `replace_process` the interpreter, the script and argv, and a plain environment."""
from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import NoReturn

import pytest

from unlit.modules.harness.adapters.interpreter_reexec import InterpreterReexec


class Execed(Exception):
    """Stands in for `replace_process` not returning: the stub raises it after recording its call."""


def test_exec_runs_the_interpreter_on_the_script_and_argv():
    seen: list[tuple[str, Sequence[str], Mapping[str, str]]] = []

    def stub(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn:
        seen.append((path, args, env))
        raise Execed

    environ = MappingProxyType({"UNLIT_VERIFY_JSON": '["x"]', "UNLIT_TEST_KEPT": "yes"})
    with pytest.raises(Execed):
        InterpreterReexec("/py", stub).exec(("/usr/bin/unlit", "run", "--verify-from-env", "--card", "c"), environ)
    ((path, args, env),) = seen
    assert (path, args, type(args), env, type(env)) == (
        "/py",
        ["/py", "/usr/bin/unlit", "run", "--verify-from-env", "--card", "c"],
        list,
        {"UNLIT_VERIFY_JSON": '["x"]', "UNLIT_TEST_KEPT": "yes"},
        dict,
    )


def test_an_exec_failure_propagates_as_os_error():
    def stub(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn:
        raise OSError("exec format error")

    with pytest.raises(OSError, match="exec format error"):
        InterpreterReexec("/py", stub).exec(["/usr/bin/unlit", "run", "--verify-from-env"], {"UNLIT_VERIFY_JSON": '["x"]'})
```

- [ ] **Step 4: Run them to verify they fail**

Run: `uv run pytest tests/modules/harness/adapters/test_interpreter_reexec.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.harness.adapters.interpreter_reexec'`.

- [ ] **Step 5: Write the infra client**

Create `unlit/infra/process_exec.py`:

```python
import os
from collections.abc import Mapping, Sequence
from typing import NoReturn


def replace_process(path: str, args: Sequence[str], env: Mapping[str, str]) -> NoReturn:
    """Replace this process, as `os.execve` does."""
    os.execve(path, args, env)
```

- [ ] **Step 6: Write the adapter**

Create `unlit/modules/harness/adapters/interpreter_reexec.py`:

```python
from collections.abc import Callable, Mapping, Sequence
from typing import NoReturn

from unlit.infra.process_exec import replace_process as system_replace_process


class InterpreterReexec:
    """Replaces this process with the interpreter `executable` running the given argv; reads no ambient state."""

    def __init__(
        self,
        executable: str,
        replace_process: Callable[[str, Sequence[str], Mapping[str, str]], NoReturn] = system_replace_process,
    ) -> None:
        self._executable = executable
        self._replace_process = replace_process

    def exec(self, argv: Sequence[str], environ: Mapping[str, str]) -> NoReturn:
        """Run `executable` on `argv` under a plain copy of `environ`, in place of this process.

        `argv[0]` is the script the interpreter runs. Does not return when the exec succeeds; an `OSError` from it
        propagates, and this process then goes on unchanged.
        """
        self._replace_process(self._executable, [self._executable, *argv], dict(environ))
```

- [ ] **Step 7: Run both test files to verify they pass**

Run: `uv run pytest tests/modules/harness/adapters/test_interpreter_reexec.py tests/architecture/test_one_exec_site.py -q`
Expected: `3 passed`.

- [ ] **Step 8: Run the gates**

Run: `timeout 1200 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch` prints `OK: no violations` (no `pass-through` finding on `exec`: it reshapes its arguments).

- [ ] **Step 9: Commit**

```bash
git add unlit/infra/process_exec.py unlit/modules/harness/adapters/interpreter_reexec.py tests/modules/harness/adapters/__init__.py tests/modules/harness/adapters/test_interpreter_reexec.py tests/architecture/test_one_exec_site.py
git commit -m "harness: the re-exec adapter over infra's replace_process, the one exec site"
```

---

### Task 3: The use case `reexec_neutral` and its wiring

**Files:**
- Create: `unlit/modules/harness/application/ports/reexec.py`
- Create: `unlit/modules/harness/application/services/reexec_neutral_service.py`
- Create: `unlit/modules/harness/contract/commands.py`
- Create: `unlit/modules/harness/contract/results.py`
- Modify: `unlit/modules/harness/contract/__init__.py` (0 bytes today)
- Modify: `unlit/modules/harness/application/controller.py` (0 bytes today)
- Modify: `unlit/bootstrap/app.py` (imports at l. 1-2 and l. 46-47, `App` at l. 87-97, `build_app` at l. 100-123, new `_harness` before `_cli` at l. 346)
- Test: `tests/modules/harness/application/test_reexec_neutral.py`

**Interfaces:**
- Consumes: `neutralize`, `ARGV_VISIBLE_WARNING`, `VERIFY_ENV`, `FROM_ENV_FLAG` (Task 1); `InterpreterReexec(executable)` (Task 2).
- Produces:
  - `unlit.modules.harness.application.ports.reexec.Reexec` (Protocol): `exec(self, argv: Sequence[str], environ: Mapping[str, str]) -> None`
  - `unlit.modules.harness.contract.ReexecNeutral(argv: tuple[str, ...], environ: Mapping[str, str])` (frozen dataclass)
  - `unlit.modules.harness.contract.ArgvLeftAlone()`, `ArgvVisible(warning: str)` (frozen dataclasses), `ReexecNeutralResult = ArgvLeftAlone | ArgvVisible`
  - `ReexecNeutralService(reexec: Reexec)` with `reexec_neutral(self, argv: Sequence[str], environ: Mapping[str, str]) -> None`
  - `HarnessController(reexec_neutral: ReexecNeutralService)` with `reexec_neutral(self, cmd: ReexecNeutral) -> ReexecNeutralResult`
  - `App.harness: HarnessController`

- [ ] **Step 1: Write the failing integration test**

Create `tests/modules/harness/application/test_reexec_neutral.py`:

```python
"""Use case: re-exec this process with no verification text in its argv."""
from unittest.mock import Mock, call

import pytest

from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.logic.argv_guard import FROM_ENV_FLAG, VERIFY_ENV
from unlit.modules.harness.application.ports.reexec import Reexec
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService
from unlit.modules.harness.contract import ArgvLeftAlone, ArgvVisible, ReexecNeutral

WARNING = "argv: verification commands visible in the process command line"
VISIBLE = ReexecNeutral(("/usr/bin/unlit", "run", "--verify", "x"), {})
NEUTRAL = call(["/usr/bin/unlit", "run", FROM_ENV_FLAG], {VERIFY_ENV: '["x"]'})


class Execed(Exception):
    """Stands in for an exec that succeeded and so never returned."""


def _controller(reexec: Reexec) -> HarnessController:
    return HarnessController(reexec_neutral=ReexecNeutralService(reexec))


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param(None, ReexecNeutral(("unlit", "run", "--card", "c"), {}), ArgvLeftAlone(), [], id="left-alone-no-verify"),
    pytest.param(
        None, ReexecNeutral(("unlit", "run", FROM_ENV_FLAG, "--verify", "x"), {VERIFY_ENV: '["operator"]'}), ArgvLeftAlone(), [],
        id="left-alone-already-neutral",
    ),
    pytest.param(None, ReexecNeutral(("unlit", "status", "--verify", "x"), {}), ArgvLeftAlone(), [], id="left-alone-other-command"),
    pytest.param(OSError("exec format error"), VISIBLE, ArgvVisible(WARNING), [NEUTRAL], id="visible-exec-failed"),
    pytest.param(FileNotFoundError("no interpreter"), VISIBLE, ArgvVisible(WARNING), [NEUTRAL], id="visible-interpreter-missing"),
    pytest.param(PermissionError("not executable"), VISIBLE, ArgvVisible(WARNING), [NEUTRAL], id="visible-permission-denied"),
])
def test_reexec_neutral_result(given, when, then, calls):
    reexec = Mock(spec=Reexec)
    reexec.exec.side_effect = given
    result = _controller(reexec).reexec_neutral(when)
    assert (result, reexec.exec.call_args_list) == (then, calls)


def test_a_neutralizable_argv_reaches_the_port_neutral():
    reexec = Mock(spec=Reexec)
    reexec.exec.side_effect = Execed
    command = ReexecNeutral(("/usr/bin/unlit", "run", "--card", "c", "--verify", "uv run pytest"), {"UNLIT_TEST_KEPT": "yes"})
    with pytest.raises(Execed):
        _controller(reexec).reexec_neutral(command)
    assert reexec.exec.call_args_list == [
        call(["/usr/bin/unlit", "run", FROM_ENV_FLAG, "--card", "c"], {"UNLIT_TEST_KEPT": "yes", VERIFY_ENV: '["uv run pytest"]'}),
    ]


def test_an_error_the_controller_does_not_handle_propagates():
    reexec = Mock(spec=Reexec)
    reexec.exec.side_effect = RuntimeError("boom")
    with pytest.raises(RuntimeError, match="boom"):
        _controller(reexec).reexec_neutral(VISIBLE)


def test_the_callers_environment_is_not_mutated_when_the_exec_fails():
    reexec = Mock(spec=Reexec)
    reexec.exec.side_effect = OSError("exec format error")
    environ = {"PATH": "/bin", VERIFY_ENV: '["stale"]'}
    before = dict(environ)
    result = _controller(reexec).reexec_neutral(ReexecNeutral(("/usr/bin/unlit", "run", "--verify", "x"), environ))
    assert (result, environ) == (ArgvVisible(WARNING), before)
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/harness/application/test_reexec_neutral.py -q`
Expected: collection error, `ImportError: cannot import name 'HarnessController' from 'unlit.modules.harness.application.controller'`.

- [ ] **Step 3: Write the port**

Create `unlit/modules/harness/application/ports/reexec.py`:

```python
from collections.abc import Mapping, Sequence
from typing import Protocol


class Reexec(Protocol):
    def exec(self, argv: Sequence[str], environ: Mapping[str, str]) -> None:
        """Replace this process with the interpreter running `argv` under `environ`.

        Does not return when the exec succeeds. Raises `OSError` when it fails, and this process then goes on unchanged.
        """
        ...
```

(`-> None`, not `-> NoReturn`: see "A decision the planner made against the spec's letter" above.)

- [ ] **Step 4: Write the contract**

Create `unlit/modules/harness/contract/commands.py`:

```python
from collections.abc import Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class ReexecNeutral:
    """Re-exec this process with no verification text in its argv: `argv` as the process received it, `argv[0]` the
    program, and `environ` the process's current environment. Neither is mutated."""

    argv: tuple[str, ...]
    environ: Mapping[str, str]
```

Create `unlit/modules/harness/contract/results.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class ArgvLeftAlone:
    """Nothing to move: the process goes on with its argv, and there is no warning."""


@dataclass(frozen=True)
class ArgvVisible:
    """The re-exec failed: the process goes on with its original argv and environment, and `warning` says the
    verification commands are visible in its command line."""

    warning: str


ReexecNeutralResult = ArgvLeftAlone | ArgvVisible
```

Replace the empty `unlit/modules/harness/contract/__init__.py` with:

```python
from unlit.modules.harness.contract.commands import ReexecNeutral
from unlit.modules.harness.contract.results import ArgvLeftAlone, ArgvVisible, ReexecNeutralResult

__all__ = [
    "ReexecNeutral",
    "ArgvLeftAlone",
    "ArgvVisible",
    "ReexecNeutralResult",
]
```

- [ ] **Step 5: Write the service**

Create `unlit/modules/harness/application/services/reexec_neutral_service.py`:

```python
from collections.abc import Mapping, Sequence

from unlit.modules.harness.application.logic.argv_guard import neutralize
from unlit.modules.harness.application.ports.reexec import Reexec


class ReexecNeutralService:
    def __init__(self, reexec: Reexec) -> None:
        self._reexec = reexec

    def reexec_neutral(self, argv: Sequence[str], environ: Mapping[str, str]) -> None:
        """Return without touching `Reexec` when `neutralize` leaves `argv` alone; otherwise exec the neutral argv and
        environment through `Reexec.exec`, which does not return on success. Its `OSError`, and any other error, raises
        as it is."""
        neutral = neutralize(argv, environ)
        if neutral is None:
            return
        new_argv, new_environ = neutral
        self._reexec.exec(new_argv, new_environ)
```

- [ ] **Step 6: Write the controller**

Replace the empty `unlit/modules/harness/application/controller.py` with:

```python
from unlit.modules.harness.application.logic.argv_guard import ARGV_VISIBLE_WARNING
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService
from unlit.modules.harness.contract import ArgvLeftAlone, ArgvVisible, ReexecNeutral, ReexecNeutralResult


class HarnessController:
    def __init__(self, reexec_neutral: ReexecNeutralService) -> None:
        self._reexec_neutral = reexec_neutral

    def reexec_neutral(self, cmd: ReexecNeutral) -> ReexecNeutralResult:
        """Re-exec this process with no verification text in its argv; nothing comes back when the exec succeeds.

        `ArgvLeftAlone()` when there is nothing to move. `ArgvVisible(ARGV_VISIBLE_WARNING)` when the exec raised
        `OSError`: the process goes on with its argv and environment as they were. Any other exception propagates.
        """
        try:
            self._reexec_neutral.reexec_neutral(cmd.argv, cmd.environ)
        except OSError:
            return ArgvVisible(ARGV_VISIBLE_WARNING)
        return ArgvLeftAlone()
```

- [ ] **Step 7: Run the integration test to verify it passes**

Run: `uv run pytest tests/modules/harness/application/test_reexec_neutral.py -q`
Expected: `9 passed` (6 rows and 3 standalone tests).

- [ ] **Step 8: Wire the use case in bootstrap**

In `unlit/bootstrap/app.py`, make four edits.

(a) Imports at the top. Replace:

```python
import importlib.metadata
from dataclasses import dataclass
```

with:

```python
import importlib.metadata
import sys
from dataclasses import dataclass
```

(b) Module imports. Replace:

```python
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
```

with:

```python
from unlit.modules.harness.adapters.interpreter_reexec import InterpreterReexec
from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
```

(c) The `App` field and its construction. Replace:

```python
    runstore: RunstoreController
    run_store: SqliteClient


def build_app(settings: Settings) -> App:
```

with:

```python
    runstore: RunstoreController
    run_store: SqliteClient
    harness: HarnessController


def build_app(settings: Settings) -> App:
```

Replace:

```python
    runstore, run_store = _runstore(settings=settings, files=files, clock=clock, ids=ids, version=version)
    cli = _cli()
```

with:

```python
    runstore, run_store = _runstore(settings=settings, files=files, clock=clock, ids=ids, version=version)
    harness = _harness()
    cli = _cli()
```

Replace:

```python
        runstore=runstore,
        run_store=run_store,
    )
```

with:

```python
        runstore=runstore,
        run_store=run_store,
        harness=harness,
    )
```

(d) The builder. Replace:

```python
def _cli() -> Typer:
```

with:

```python
def _harness() -> HarnessController:
    reexec = InterpreterReexec(sys.executable)

    reexec_neutral_service = ReexecNeutralService(reexec)

    return HarnessController(reexec_neutral=reexec_neutral_service)


def _cli() -> Typer:
```

- [ ] **Step 9: Run the gates**

Run: `timeout 1200 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass (the acceptance tests build the app through `build_app`, so `_harness` runs); `xarch` prints
`OK: no violations`. If `xarch` reports any finding this layout cannot clear without loosening a rule
(`pass-through`, `dead-code`, `stand-ins`), stop and report it; do not work around it.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/harness/application/ports/reexec.py unlit/modules/harness/application/services/reexec_neutral_service.py unlit/modules/harness/application/controller.py unlit/modules/harness/contract/__init__.py unlit/modules/harness/contract/commands.py unlit/modules/harness/contract/results.py unlit/bootstrap/app.py tests/modules/harness/application/test_reexec_neutral.py
git commit -m "harness: the reexec_neutral use case, wired into App.harness"
```

---

### Task 4: The test map

**Files:**
- Create: `docs/project/engine-test-map/test_argv_guard.md`
- Modify: `docs/project/engine-test-map/README.md` (before `## Not yet brought over`, l. 769; the source row l. 779; the "Milestone 2 brought over" list ending l. 811; the test row l. 819)

**Interfaces:**
- Consumes: the test function names of Tasks 1-3 (`U`, `A`, `I`, `G` below).
- Produces: nothing code reads, except the meta-tests `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py`, which read every map.

- [ ] **Step 1: Write the map**

Create `docs/project/engine-test-map/test_argv_guard.md`:

````markdown
# Test map: `am` `tests/test_argv_guard.py`

Source: `am` at `74cc2a0`, `tests/test_argv_guard.py`. Card `1270a6ee`.

Abbreviations: `U` is `tests/modules/harness/application/logic/test_argv_guard.py`, `A` is
`tests/modules/harness/adapters/test_interpreter_reexec.py`, `I` is
`tests/modules/harness/application/test_reexec_neutral.py`, `G` is `tests/architecture/test_one_exec_site.py`.

## Findings

1. Nothing yet reads `UNLIT_VERIFY_JSON` back under `--verify-from-env`, and no command calls the guard first, as
   `am`'s `cli.py` l. 698-704 and l. 1771-1798 do. `bootstrap/` builds `HarnessController.reexec_neutral` and nothing
   calls it. Milestone 5.
2. A `--` taken as another option's value (`unlit run --card -- --verify x`) is still read as the terminator, so the
   guard leaves that `--verify` in argv. This fails safe (the process goes on as it was started), it is `am`'s
   behaviour, and no `am` test or recording pins otherwise. None, by design.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `argv_guard.py`: `VERIFY_ENV` (now `"UNLIT_VERIFY_JSON"`), `FROM_ENV_FLAG`, `VERIFY_FLAG`, `COMMANDS`, `ARGV_VISIBLE_WARNING`, `neutralize` | `unlit/modules/harness/application/logic/argv_guard.py` |
| `argv_guard.py`: `reexec_neutral` | `ReexecNeutralService.reexec_neutral` (`application/services/reexec_neutral_service.py`) runs `neutralize` and then the port; `HarnessController.reexec_neutral` (`application/controller.py`) turns an `OSError` into `ArgvVisible(ARGV_VISIBLE_WARNING)` and a return into `ArgvLeftAlone()`; the port `Reexec` (`application/ports/reexec.py`, fire-only, so annotated `-> None`); the adapter `InterpreterReexec` (`adapters/interpreter_reexec.py`) puts the interpreter in front of argv; `unlit/infra/process_exec.py`'s `replace_process` is the only caller of `os.execve` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_verify_pair_moves_to_the_environment:23` | moved | `U::test_a_verify_pair_moves_to_the_environment` | |
| `test_the_equals_spelling_moves_to_the_environment:33` | moved | `U::test_the_equals_spelling_moves_to_the_environment` | |
| `test_repeated_and_mixed_spellings_keep_command_line_order:43` | moved | `U::test_repeated_and_mixed_spellings_keep_command_line_order` | |
| `test_resume_keeps_the_run_id_positional:53` | moved | `U::test_resume_keeps_the_run_id_positional` | |
| `test_awkward_values_round_trip_through_json:72` | moved | `U::test_awkward_values_round_trip_through_json` | the two spellings are a second parameter, not a loop |
| `test_the_equals_spelling_splits_on_the_first_equals_only:84` | moved | `U::test_the_equals_spelling_splits_on_the_first_equals_only` | |
| `test_a_bare_verify_consumes_a_following_dash_token:91` | moved | `U::test_a_bare_verify_consumes_a_following_dash_token` | |
| `test_no_verify_returns_none:107` | moved | `U::test_no_verify_returns_none` | |
| `test_an_already_neutral_argv_returns_none:120` | moved | `U::test_an_already_neutral_argv_returns_none` | |
| `test_other_subcommands_and_short_argv_return_none:129` | moved | `U::test_other_subcommands_and_short_argv_return_none` | |
| `test_a_trailing_bare_verify_returns_none:141` | moved | `U::test_a_trailing_bare_verify_returns_none` | one case added: `--verify` whose next token is `--` |
| `test_tokens_after_a_terminator_are_copied_and_never_read:146` | moved | `U::test_tokens_after_a_terminator_are_copied_and_never_read` | |
| `test_only_a_terminator_after_it_returns_none:156` | moved | `U::test_only_a_terminator_after_it_returns_none` | |
| `test_an_existing_variable_is_overwritten_and_the_rest_kept:161` | moved | `U::test_an_existing_variable_is_overwritten_and_the_rest_kept` | |
| `test_neither_input_is_mutated:170` | moved | `U::test_neither_input_is_mutated` | |
| `test_the_module_imports_only_the_stdlib:182` | left | — | the profile gives `application/logic/` no libraries, and `xarch check --strict` (run by `tests/architecture/test_rules.py`) refuses any other import |
| `test_reexec_neutral_execs_the_interpreter_on_the_neutral_argv:198` | reshaped | `I::test_a_neutralizable_argv_reaches_the_port_neutral`, `A::test_exec_runs_the_interpreter_on_the_script_and_argv` | the neutral argv and environment reach the port; the adapter puts the interpreter and the script in front and keeps every variable |
| `test_reexec_neutral_leaves_a_neutral_argv_alone:220` | reshaped | `I::test_reexec_neutral_result[left-alone-no-verify]`, `I::test_reexec_neutral_result[left-alone-already-neutral]`, `I::test_reexec_neutral_result[left-alone-other-command]` | the port is never called |
| `test_reexec_neutral_returns_the_warning_when_the_exec_fails:231` | reshaped | `I::test_reexec_neutral_result[visible-exec-failed]`, `A::test_an_exec_failure_propagates_as_os_error`, `U::test_the_names_are_the_unlit_ones` | also rows `visible-interpreter-missing` and `visible-permission-denied` |
| `test_only_argv_guard_calls_os_execve:245` | reshaped | `G::test_only_the_infra_exec_client_names_execve` | the one site is `infra/process_exec.py` |
| — | added | `U::test_the_names_are_the_unlit_ones` | the five names a caller relies on, with their `unlit` values |
| — | added | `A::test_an_exec_failure_propagates_as_os_error` | the adapter lets an `OSError` through for the controller |
| — | added | `I::test_an_error_the_controller_does_not_handle_propagates` | only `OSError` becomes `ArgvVisible` |
| — | added | `I::test_the_callers_environment_is_not_mutated_when_the_exec_fails` | |
````

- [ ] **Step 2: Add the milestone 3 section to the README**

In `docs/project/engine-test-map/README.md`, replace:

```markdown
Here "design" means `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`.

## Not yet brought over
```

with:

```markdown
Here "design" means `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`.

## Milestone 3: the files mapped

Counted as in milestone 1 (the rules above milestone 1's table).

| Map | `am` test file | Card | Tests | Mapped | Left | Added |
|---|---|---|---|---|---|---|
| [test_argv_guard.md](test_argv_guard.md) | `tests/test_argv_guard.py` | `1270a6ee` | 20 | 19 | 1 | 4 |

## Not yet brought over
```

- [ ] **Step 3: Move `argv_guard.py` out of "Not yet brought over"**

In the same file, replace:

```markdown
`harness/limits.py` (`read_tail`, `TAIL_BYTES`), `argv_guard.py`, `detach.py`
```

with:

```markdown
`harness/limits.py` (`read_tail`, `TAIL_BYTES`), `detach.py`
```

Replace:

```markdown
`tests/test_argv_guard.py`, `tests/test_detach.py`
```

with:

```markdown
`tests/test_detach.py`
```

Replace:

```markdown
- `runs.py`'s `resolve_repo_dir`, `RepoDirError` and `UnknownRunError`, and `paths.py` in part.

**Test files**
```

with:

```markdown
- `runs.py`'s `resolve_repo_dir`, `RepoDirError` and `UnknownRunError`, and `paths.py` in part.

Milestone 3 brought over:

- `argv_guard.py` in full, with its tests `tests/test_argv_guard.py` ([test_argv_guard.md](test_argv_guard.md)): the
  rewrite as `harness`'s `application/logic/argv_guard.py`, and `reexec_neutral` as `ReexecNeutralService`,
  `HarnessController.reexec_neutral`, the port `Reexec`, the adapter `InterpreterReexec` and `infra/`'s
  `replace_process`.

**Test files**
```

Each text replaced in Steps 2 and 3 occurs exactly once in the README before its edit (the planner checked). Before
the edits, `grep -c "argv_guard" docs/project/engine-test-map/README.md` prints `2` (the two table rows of "Not yet
brought over").

Run: `grep -n "argv_guard" docs/project/engine-test-map/README.md`
Expected: exactly 3 lines: the milestone 3 table row and the first two lines of the "Milestone 3 brought over" bullet;
none in the two tables of "Not yet brought over".

- [ ] **Step 4: Run the map meta-tests**

Run: `uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py -q`
Expected: all pass. A failure names the map line and the reference that does not resolve, or the finding whose last
sentence is not a closing statement: fix the map, never the meta-test.

- [ ] **Step 5: Run the gates**

Run: `timeout 1200 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch` prints `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/test_argv_guard.md docs/project/engine-test-map/README.md
git commit -m "docs: the test map of the argv guard"
```

---

## Self-review against the spec

**Spec coverage.**

| Spec | Task |
|---|---|
| §3.1 the five names | Task 1 (U16 pins them) |
| §3.2 `neutralize`, every return-`None` case and every rewrite rule | Task 1, U1–U15 |
| §3.3 port `Reexec` | Task 3, Step 3 (annotated `-> None`, see the decision above) |
| §3.3 adapter `InterpreterReexec`, no ambient state, `dict(environ)` | Task 2, A1, A2 |
| §3.3 infra `replace_process` | Task 2, Step 5 |
| §3.4 contract, service, controller, bootstrap `App.harness` | Task 3 |
| §3.5 error paths: left alone; `OSError` → `ArgvVisible`, environ not mutated; other exceptions propagate; success replaces the process | Task 3 rows, I3, I2, I1 |
| §3.6 one exec site | Task 2, G1 |
| §4 file structure | the "File structure" table above, path for path |
| §5 tests U1–U16, A1–A2, the table, I1–I3, G1 | Tasks 1, 2, 3 |
| §6 the test map, aliases, findings with closings, README section and "brought over" lines, counts 20/19/1/4 | Task 4 |
| §8 no deviation, nothing in `engine-deviations.md` | Global Constraints |
| §9 review focus 1–5 | Review Focus above, each pinned in its task |

**Placeholder scan.** No "TBD", no "similar to", every code step has its code.

**Dry run.** The planner extracted every code block of Tasks 1-4 verbatim into the worktree, applied the bootstrap and
README edits by exact text (each old text found exactly once), and ran the gates: `uv run pytest -q` 7361 passed (the
new files: 36, 2, 9 and 1), `uv run ruff check` clean, `uv run xarch check --strict` `OK: no violations`. The scratch
files were then removed; the worktree held only the spec and this plan.

**Type consistency.** `neutralize(argv: Sequence[str], environ: Mapping[str, str])` is called by the service with
`cmd.argv: tuple[str, ...]` and `cmd.environ: Mapping[str, str]`; it returns `list[str]` and `dict[str, str]`, which
the service passes to `Reexec.exec(argv: Sequence[str], environ: Mapping[str, str])`. `InterpreterReexec.exec` has the
same parameters. `HarnessController(reexec_neutral=...)` is built that way in the test helper and in `_harness`. The
row ids in the map (`left-alone-no-verify`, `left-alone-already-neutral`, `left-alone-other-command`,
`visible-exec-failed`) match the `id=` of Task 3's rows; every `U::`, `A::`, `I::`, `G::` function name in the map
matches a function defined in Tasks 1-3.

**Review Focus.** Five lines, each with its test in the owning task (Task 1 U11 third case; Task 2 A1; Task 3 rows
`visible-interpreter-missing`, `visible-permission-denied`, `left-alone-already-neutral`, and I1).
<!-- task-pipeline: validated -->
