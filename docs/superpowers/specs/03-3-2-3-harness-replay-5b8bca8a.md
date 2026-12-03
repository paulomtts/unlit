# 03.3.2.3 harness: replay the launcher's recorded cases

Card `5b8bca8a`, story `db984c84`, blocked by `1d1405df` (landed: `f22361b` and the four commits before it).

Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below, "design"), sections 5 (l. 95-119),
6 (l. 121-162) and 7 (l. 164-204).

## 1. Goal

Every one of the 72 cases of `tests/scenario/recordings/seams/launcher.json` (`am` `74cc2a0`, format 1) is either
replayed against `unlit`'s launcher, probe and isolation code, with the test asserting what `am` returned, raised and
observed, or listed in the map's `Not replayed` section with the reason. A reader of
`docs/project/engine-test-map/launcher_seam.md` sees one row per case and can run the named test.

No production code changes. The card adds tests, one test support module, one map file, and edits three documents.
If a replay shows that `unlit` differs from the recording in a way that is a defect (not a shape decided by cards
`6d5a7649` or `1d1405df`), the engineer stops and reports it; the explorer compared all 72 recorded messages with the
code and found none.

## 2. Inherited constraints

- The seam recordings are replayed by milestone 3; a seam that cannot be driven without `am`'s private parts is listed,
  not forced (design l. 173, l. 193-199).
- Tests are reshaped to this repository's tiers, each in its folder's shape; nothing is exempt; no test reaches a
  private name (design l. 177-181). Nothing is skipped or marked `xfail` (card rules).
- `harness` is the only place a harness process starts (design l. 145); pure code goes to `domain/` or
  `application/logic/`, code that touches the outside to `adapters/` (design l. 138-140).
- The engine speaks as `unlit` (design l. 112-118): the recording's `unlit-no-such-program` already is `unlit`'s name;
  no recorded text in this seam names `am`, `brd` or `AM_`.
- `tests/scenario/` is frozen: the recording is read by path, never imported, never written (CLAUDE.md, "Rules for
  every card").
- The three meta-tests of `tests/architecture/` hold: every non-`left` map row names a test that exists; every Findings
  entry ends with its closing; no test asserts on the wall clock or waits on a deadline outside
  `tests/modules/runstore/wait.py`'s `wait_until` (CLAUDE.md, "The audit").
- `tests/modules/harness/` tests import test code from `tests/modules/harness/` only (`xarch where`), and the
  integration tier also from `tests/fakes/`. So `tests/modules/runstore/wait.py` cannot be imported here: any wait in
  this card is event-based (a blocking read or a blocking `flock`), as `L::test_a_timeout_kills_the_processes_the_child_started`
  already does.
- Aliases of the existing harness tests used below, as `test_launcher.md` defines them: `L` is
  `tests/modules/harness/adapters/test_direct_launcher.py`, `I` is
  `tests/modules/harness/adapters/test_isolating_launcher.py`, `S` is
  `tests/modules/harness/adapters/test_subprocess_probe_runner.py`. The new map defines its own aliases (section 6.2)
  and refers to these three by path, never by `Abbreviations: as in`, so no alias is defined twice.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. No `#` comments; docstrings state the
  contract only.

## 3. Out of scope

- Any change under `unlit/`. Any change to the existing harness tests of cards `6d5a7649` and `1d1405df` (their local
  `Ticks`, `RecordingProcess` and `StubChildProcesses` stay where they are).
- The steps' seam recording (`tests/scenario/recordings/seams/steps.json`): milestone 4.
- The outer recordings: milestone 5.
- `argv_guard`, `detach`, `locks` and the other cards of story 03.3.x.
- Running `bwrap` or `unshare` for real in a gate (see 5.6).

## 4. The recording and how a case is read

Each case has `id`, `call`, `given`, `returned`, `raised` (`{type, message}` or null) and `observed`. Milestone 0's
driver (`tests/scenario/seams/launcher_driver.py`, `tests/scenario/seam_recorder.py`) gave each case its own folder
`<work>/<id>/`, expanded `<python>` to the interpreter and `<case>` to that folder in every string of `given`, and
masked the output: the folder became `<tmp>/work/<id>`, the interpreter `<python>`, every duration `<duration>`.

The replay undoes this per case, with the case folder `tmp_path / <id>` (created before the call):

| placeholder | becomes |
|---|---|
| `<python>` | `sys.executable` |
| `<case>` | the case folder |
| `<tmp>/work/<id>` (this case's id) | the case folder |
| `"nan"` as a `timeout` | `float("nan")` |
| `<duration>` | not compared as a value; see 5.1 |

`given.files` (path to text) is written before the call. `given.stdin` is not fed: `am`'s child never read it (the
case `direct_stdin_is_at_eof` proves the child sees EOF) and `unlit`'s `ChildProcesses.start` gives the child
`/dev/null` whatever the caller's stdin is; the row says so.

## 5. Observable behaviour each replay asserts

The counts by `call`: `run_direct` 18, `kill_tree` 1, `get_launcher` 5, `launchers` 1, `wrap_argv` 11, `run_bwrap` 3,
`run_unshare` 3, `probe` 13, `default_probe_runner` 5, `resolve_isolation` 12. Total 72.

For every raised case the test asserts the exception's class name equals `raised.type` and `str(error)` equals the
expanded `raised.message`, except where 5.7 and 5.9 name a decided difference.

### 5.1 `run_direct` (18 cases)

Driven: `DirectLauncher(ChildProcesses(), clock).run_direct(argv, cwd=..., timeout=..., stdout_path=..., on_spawn=...)`
with the expanded `given`, where `clock` is an injected two-reading clock (readings `100.0` and `101.5`).

- A returned case: the answer equals `Outcome(argv=<expanded returned.argv>, exit_code=returned.exit_code,
  timed_out=returned.timed_out, duration=1.5, stdout_path=<case folder>/stdout.log)`. `duration` is the injected
  difference: the recording masked it, and the no-wall-clock guard forbids comparing a measured one.
- A raised case: type and message as above; `am`'s refusal order (empty argv, then cwd, then timeout) is what each
  case's single fault exercises.
- `observed.log`: the text of `<case folder>/stdout.log`, or `None` when the file does not exist, equals the expanded
  recorded value. So the refusals create no log, and `direct_missing_executable_raises` leaves an empty one.
- `on_spawn`: `None` or absent passes nothing (or `None`); `"record"` passes a hook that counts its calls and notes
  `process.poll() is None` and `process.args[0]`; afterwards the test asserts `spawn_calls`, `spawn_saw_live_process`,
  `spawn_args0` (expanded) and `spawn_returncode` (the process's `returncode` after the call). `"raise"` passes a hook
  that keeps the process and raises `RuntimeError("hook broke")`; afterwards `spawn_calls` and `child_exited`
  (`process.poll() is not None`).
- A tree case (`given.lock` and `given.ready` present: `direct_timeout_kills_the_tree`): `observed.ready` is whether the
  ready file exists after the call, and `observed.tree_gone` is proved by taking a blocking `fcntl.flock(LOCK_EX)` on
  the lock file after the call: it returns only once the grandchild holding it is dead. No deadline loop.
- The recorded timeouts (`1.0` for `direct_timeout_keeps_the_partial_log`, `2.0` for the tree case) are used as given;
  they are inputs, not observations.

### 5.2 `kill_tree` (1 case)

`ChildProcesses().kill_tree(stand_in)` where `stand_in` has `pid == os.getpid()` and `kill`/`wait` that only record
they ran. Asserts `observed.killed` and `observed.waited` (both true): the caller's own group is never signalled.

### 5.3 `get_launcher` (5 cases) and `launchers` (1 case)

Driven: `Launchers(direct, bwrap, unshare).get(kind)` over `direct = DirectLauncher(<stub ChildProcesses>, clock)` and
`bwrap`/`unshare = IsolatingLauncher(direct, LauncherForm.of(<mode>))`. The stub starts nothing.

- `am` returned module functions by name (`run_direct`, `run_bwrap`, `run_unshare`); `unlit` returns bound methods (a
  layout change of card `6d5a7649`, already in `test_launcher.md`'s `Where each name went`). The replay maps a recorded
  name to the launcher `unlit` built for it (`run_direct` to `direct.run_direct`, `run_bwrap` to `bwrap.run`,
  `run_unshare` to `unshare.run`) and asserts `get(kind) == <that bound method>`.
- `container` and `docker`: `UnsupportedLauncherError`, message equal to the recorded one.
- `launchers_map` (`{bwrap: run_bwrap, container: null, direct: run_direct, unshare: run_unshare}`): `unlit` has no
  `LAUNCHERS` map. Replayed as: for every key, a non-null value is what `get(key)` answers (as above), and `null` means
  `get(key)` raises `UnsupportedLauncherError` whose `reason` is `SEAM_REASON`. The row's note says the map itself is
  not exposed.

### 5.4 `wrap_argv` (11 cases)

Driven: `wrap_argv(mode, argv)`, pure. The recorded `cwd` (`<case>/missing`) is dropped: `unlit`'s `wrap_argv` has no
`cwd` parameter (card `1d1405df`), and the recording's missing folder shows `am` never read it.

- A returned case: the answer equals `returned` word for word (the awkward argv `["prog", "", "a b", "$HOME", "'q'",
  "--", "ü"]` included), `observed.new_list` is `wrapped is not argv`.
- Every case: `observed.input_unchanged` is the argv equal to a copy taken before the call.
- Raised: an empty argv is `ValueError` for every mode, `container` and `docker` are `UnsupportedLauncherError`.

### 5.5 `run_bwrap` and `run_unshare`: the empty-argv refusals (2 cases)

`bwrap_empty_argv_is_refused`, `unshare_empty_argv_is_refused`: `IsolatingLauncher(direct, LauncherForm.of(mode)).run([], ...)`
raises the recorded `ValueError`, the stub `ChildProcesses` starts nothing, and no log exists (`observed.log` null).
Verdict `replayed`.

### 5.6 `run_bwrap` and `run_unshare`: the four real runs (4 cases)

`bwrap_exit_zero_captures_stdout`, `unshare_exit_zero_captures_stdout`, `bwrap_timeout_kills_the_tree`,
`unshare_timeout_kills_the_tree` start the real `bwrap` or `unshare`. CI's `ubuntu-latest` installs no `bwrap` and may
refuse unprivileged user namespaces, and a test may be neither skipped nor conditional on the machine, so the real run
cannot be a gate. These four rows are `left` and are listed under `Not replayed`. What can be proved without the tool
is still proved, and the `left` row names the test:

- the isolating launcher, over a real `DirectLauncher` with a stub `ChildProcesses` whose `wait` answers `0` for the
  exit cases and `None` (timed out) for the tree cases, returns `Outcome(argv=<expanded returned.argv>, exit_code=...,
  timed_out=..., duration=1.5, stdout_path=<case folder>/stdout.log)`: the wrapped argv `am` handed its child is the
  one `unlit` hands its child;
- not proved: `observed.log`, `observed.ready`, `observed.tree_gone` (the isolated child's output and the tree kill
  under the tool). The tree kill itself is proved for the direct launcher by `direct_timeout_kills_the_tree`, and
  `IsolatingLauncher` passes through `DirectLauncher.run_direct` (`I::test_the_isolating_launcher_hands_the_direct_launcher_the_wrapped_argv`).

The stub `ChildProcesses` must not be asked to `start` a recorded argv it would run: it returns a stand-in process.
The existing `StubChildProcesses` of `I` always answers `0` from `wait` and is a test module's own class, so it is not
imported: `A` defines its own public stub (`start` records and returns a stand-in process, `wait` answers a value given
at construction, `0` or `None`, `kill_tree` records), used by 5.3, 5.5 and 5.6.

### 5.7 `default_probe_runner` (5 cases)

Driven: `SubprocessProbeRunner(ChildProcesses()).run(argv)` with the expanded argv.

- `default_runner_returns_the_exit_code` returns `3`; `default_runner_root_and_stdin_eof` and
  `default_runner_own_session` return `0` (the child checks `/`, stdin EOF and its own session); 
  `default_runner_missing_binary_raises` raises `FileNotFoundError` with the recorded message.
- `default_runner_gives_up_on_a_hung_probe`: `am` raised `subprocess.TimeoutExpired` after its fixed 10 s; `unlit`'s
  runner raises `ProbeTimedOutError(seconds)` with message `probe timed out after <seconds>s` (card `1d1405df`, commit
  `b0e2f49`). The replay injects `timeout=0.1` (so the gate does not wait 10 s) with the recorded 30 s sleeper and
  asserts `ProbeTimedOutError` with message `probe timed out after 0.1s`. Verdict `replayed`, the note names the
  difference, and the difference gets a section in `docs/project/engine-deviations.md` (section 8).

### 5.8 `probe` (13 cases)

Driven: `IsolationService(runner).probe(mode)`, one service per case, its steps in order. Each step has its own runner
script but the service, and so its cache, is shared across the case's steps. The runner is one `FakeProbeRunner`
(`tests/fakes/fake_probe_runner.py`) whose `answers`, `mutates` and `calls` are set afresh before each step.

A step's runner script maps a probe's first word to `{"exit": n}` (answer `n`), `{"raise": name}` or adds
`"mutate": true` (set `mutates`). The raised names become what `unlit`'s `ProbeRunner` port raises:

| recorded | the fake raises |
|---|---|
| `FileNotFoundError` | `FileNotFoundError(2, "No such file or directory", argv0)` |
| `PermissionError` | `PermissionError(13, "Permission denied", argv0)` |
| `TimeoutExpired` | `ProbeTimedOutError(10.0)`: the port's timeout error; `10.0` is `am`'s and `unlit`'s `PROBE_TIMEOUT` |
| `RuntimeError` | `RuntimeError("runner broke")` |

Per step: a `{"returned": value}` step answers `value` (`None` or the reason text); a `{"raised": ...}` step raises the
recorded type and message; the step's `runner.calls` equals `observed.runner_calls[step]`.

`probe_refuses_direct`, `probe_refuses_container` and `probe_refuses_docker` prove the refusal `test_launcher.md`
Finding 2 names; that Finding's text says so (section 7).

### 5.9 `resolve_isolation` (12 cases)

Driven: the real `HarnessController` from `tests/modules/harness/application/helpers.py` `controller(runner=runner)`,
one per case, `resolve_isolation(ResolveIsolation(requested))` per step, the runner set per step as in 5.8.

- `{"returned": {mode, warning}}`: the result equals `IsolationResolved(Isolation(mode, warning))`.
- `{"raised": {type: IsolationUnavailableError, message}}`: `am` raised; `unlit`'s controller answers
  `IsolationUnavailable(mode, detail)` (the contract result of card `1d1405df`). The replay asserts the result is
  `IsolationUnavailable` and that `str(IsolationUnavailableError(result.mode, result.detail))` equals the recorded
  message, so mode and detail carry exactly what `am` printed. Not a deviation: the same error becomes a result at the
  controller, as design l. 139-140 requires.
- `{"raised": {type: ValueError}}` (unknown requests `direct`, `container`, `""`, `AUTO`): the `ValueError` propagates
  from the controller with the recorded message.
- `runner.calls` per step equals `observed.runner_calls[step]` (`resolve_twice_probes_once`: the second step makes no
  call).

## 6. Files and tests

Placements were checked with `uv run xarch where`.

| file | kind | holds |
|---|---|---|
| `tests/modules/harness/launcher_recording.py` | support | the loader and the placeholder expander |
| `tests/modules/harness/application/logic/test_wrap_replay.py` | unit tier, pure | 5.4 |
| `tests/modules/harness/adapters/test_launcher_replay.py` | unit tier, adapters | 5.1, 5.2, 5.3, 5.5, 5.6, 5.7, the completeness test |
| `tests/modules/harness/application/services/__init__.py` | package marker (empty) | |
| `tests/modules/harness/application/services/test_probe_replay.py` | integration tier, mirrors `services/` | 5.8 |
| `tests/modules/harness/application/test_resolve_replay.py` | integration tier, mirrors `controller.py` | 5.9 |

### 6.1 The support module

`tests/modules/harness/launcher_recording.py` gives, with contract-only docstrings:

- `RECORDING: Path`: `Path(__file__).parents[2] / "scenario" / "recordings" / "seams" / "launcher.json"`;
- `Case` (frozen dataclass: `id: str`, `call: str`, `given: dict[str, Any]`, `returned: Any`, `raised: dict[str, str] |
  None`, `observed: dict[str, Any]`);
- `CASES: tuple[Case, ...]`: every case of the recording, in its order, read once;
- `REPLAYED_CALLS: frozenset[str]`: the ten `call` values of section 5;
- `cases(*calls: str) -> list[ParameterSet]`: `pytest.param(case, id=case.id)` for each case whose `call` is one of
  `calls`, in recording order;
- `expand(value: Any, case: Case, folder: Path) -> Any`: the value with the placeholders of section 4 undone in every
  string, recursively through lists and dicts, the `"nan"` timeout left to the caller;
- `RECORDED_PROBE_TIMEOUT = 10.0` and `runner_answers(script: dict[str, dict]) -> dict[str, int | BaseException]`: a
  step's runner script as `FakeProbeRunner` answers, per the table of 5.8 (the `mutate` flag is read by the caller).

It never writes and never imports `tests.scenario`.

### 6.2 Tests

Aliases for the map: `A` is `tests/modules/harness/adapters/test_launcher_replay.py`, `WR` is
`tests/modules/harness/application/logic/test_wrap_replay.py`, `PR` is
`tests/modules/harness/application/services/test_probe_replay.py`, `RR` is
`tests/modules/harness/application/test_resolve_replay.py`. Each replay test is parametrised by `cases(...)`, so a
case's pytest id is its recorded id.

| test | tier | why that tier | cases |
|---|---|---|---|
| `WR::test_wrap_argv_answers_what_am_recorded` | unit, pure | `wrap_argv` is a pure rule of `application/logic/` | 11 `wrap_argv` |
| `A::test_a_direct_run_answers_what_am_recorded` | unit, adapters | an adapter over its real `infra/` client, as `L` already does | 18 `run_direct` |
| `A::test_kill_tree_spares_the_callers_own_group` | unit, adapters | `infra/`'s `ChildProcesses` with a stand-in process | 1 `kill_tree` |
| `A::test_get_answers_the_launcher_am_named` | unit, adapters | `Launchers` over a stub `ChildProcesses` | 5 `get_launcher` |
| `A::test_the_launchers_map_is_what_get_answers` | unit, adapters | same | 1 `launchers` |
| `A::test_an_isolated_run_answers_what_am_recorded` | unit, adapters | `IsolatingLauncher` over a stub client: argv translation | 6 `run_bwrap`/`run_unshare` |
| `A::test_the_probe_runner_answers_what_am_recorded` | unit, adapters | `SubprocessProbeRunner` over its real `infra/` client | 5 `default_probe_runner` |
| `A::test_every_recorded_case_is_replayed` | unit, adapters | reads only the recording: the 72 ids are unique, every `call` is in `REPLAYED_CALLS`, every `REPLAYED_CALLS` member has a case, and the per-call counts are those of section 5 | all |
| `PR::test_each_probe_step_answers_what_am_recorded` | integration | the service through its port, faked by `tests/fakes/`; the controller cannot reach `probe` alone | 13 `probe` |
| `RR::test_each_resolve_step_answers_what_am_recorded` | integration | one use case through the real controller, result asserted | 12 `resolve_isolation` |

No test asserts on the wall clock: `duration` comes from the injected clock, the hung probe asserts the type and the
message only, the tree kill waits on a blocking `flock`.

## 7. Documents

1. **New `docs/project/engine-test-map/launcher_seam.md`**, shaped like `outside_proof.md`:
   - a title, a `Source:` line (card `5b8bca8a`; `tests/scenario/recordings/seams/launcher.json`, `am` at `74cc2a0`;
     design l. 193-199), a line that the card names no `am` test file;
   - `## Findings`:
     1. The isolated runs under the real `bwrap` and `unshare` (the log, the ready file and the tree kill of the four
        cases in 5.6) are proved by no gate test; the wrapped argv is. Ends `Milestone 3, the maintainer's call.`
   - `## Tests`: the aliases line (`` `A` is `tests/...` ``) and one table, columns `case | verdict | unlit test | note`,
     one row per case id in recording order, verdict `replayed` or `left`; the `unlit test` cell names
     `<alias>::<function>[<case id>]`. Notes name the shape differences of section 5: `get` returns bound methods
     (5.3), no `LAUNCHERS` map (5.3), no `cwd` (5.4), stdin not fed (section 4), `IsolationUnavailable` as a result
     (5.9), `TimeoutExpired` as `ProbeTimedOutError(10.0)` (5.8), and the hung probe's deviation with a link to
     `engine-deviations.md` (5.7);
   - `## Not replayed`: one bullet per `left` case (the four of 5.6) with its reason and what is proved instead.
2. **`docs/project/engine-test-map/test_launcher.md`**, Finding 2: rewrite to say the refusal is proved by
   `PR::test_each_probe_step_answers_what_am_recorded[probe_refuses_direct]`, `[probe_refuses_container]`,
   `[probe_refuses_docker]`, keeping the closing `Closed by card` `` `5b8bca8a` `` as the entry's last sentence.
3. **`docs/project/engine-test-map/README.md`**: in `## Milestone 3: the files mapped`, a row for `launcher_seam.md`
   (`am` test file `— (the launcher's seam recording)`, card `5b8bca8a`, Tests `—`, Mapped 68, Left 4, Added 0) and a
   sentence, as under milestone 2's table for `outside_proof.md`, that the row counts recorded cases and is not summed
   in the total; in `## Milestone 3: findings`, a `**launcher_seam.md**` entry for Finding 1 with its closing and link;
   the `test_launcher.md` Finding 2 entry updated to match item 2.
4. **`docs/project/engine-deviations.md`**: a section `## A hung probe raises ProbeTimedOutError`, in the file's shape:
   - **`am`.** `default_probe_runner` lets `subprocess.TimeoutExpired` out after its fixed `PROBE_TIMEOUT` of 10 s.
   - **`unlit`.** `SubprocessProbeRunner` kills the probe and raises `ProbeTimedOutError(seconds)`
     (`probe timed out after <seconds>s`), the timeout injected; `IsolationService.probe` reports it as the same
     reason text as `am` (`... timed out after 10s`).
   - **Differs from.** The seam case `default_runner_gives_up_on_a_hung_probe`; the `unlit` pins are
     `S::test_a_hung_probe_raises_probe_timed_out` and `A::test_the_probe_runner_answers_what_am_recorded[default_runner_gives_up_on_a_hung_probe]`.
   - **Commit.** `b0e2f49`.
   - **Milestone 5.** The replay need expect nothing: no outer recording holds the runner's exception, and the probe's
     reason text is unchanged.

## 8. Review focus

1. A case whose `given` holds the case folder in a nested string (the tree argv's `<case>/lock` and `<case>/ready`,
   the `files` keys): the expander must reach lists inside `given` and dict keys, or the child writes to a literal
   `<case>` path.
2. A step-scripted runner: resetting `FakeProbeRunner.calls` and `answers` before each step, not building a new
   service, is what makes `probe_caches_a_failure`, `probe_other_error_propagates_uncached` and
   `resolve_twice_probes_once` mean anything; a fresh service per step would pass the first two wrongly.
3. The tree case leaves a grandchild if the kill fails: the blocking `flock` then hangs the gate instead of failing.
   Acceptable (as the FIFO read of `L`), but the test must take the lock only after the call returns.
4. `direct_runs_in_its_cwd` compares the child's `os.getcwd()` with the case folder as text; `tmp_path` is already a
   real path under pytest, so no `.resolve()` (forbidden in the adapters tier) is needed.
5. The completeness test is what turns a 73rd case or a renamed `call` into a red gate; it must count per call, not
   only the total.

## 9. Done when

- The 68 replayed cases pass under `uv run pytest -q`; the 4 of 5.6 are `left` rows and `Not replayed` bullets.
- `launcher_seam.md` has 72 rows; the meta-tests pass.
- `uv run ruff check` and `uv run xarch check --strict` are green.
