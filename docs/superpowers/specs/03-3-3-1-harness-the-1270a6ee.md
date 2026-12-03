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
