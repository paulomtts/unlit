# 03.3.2.3 harness: replay the launcher's recorded cases — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replay all 72 cases of `tests/scenario/recordings/seams/launcher.json` against `unlit`'s launcher, probe and
isolation code (68 replayed, 4 `left` with their reason), and map every case in
`docs/project/engine-test-map/launcher_seam.md`.

**Architecture:** One test support module (`tests/modules/harness/launcher_recording.py`) reads the recording once,
undoes its placeholders per case and turns a probe step's runner script into `FakeProbeRunner` answers. Four test
files, each in the tier `xarch where` gives it, are parametrised by `cases(<call>...)` so each pytest id is the recorded
case id. No production code changes; four documents record the result.

**Tech Stack:** Python 3.13, pytest 9.2 (`pytest.ParameterSet` is public), ruff, xarch 0.4.0, `uv run`.

**Spec:** `docs/superpowers/specs/03-3-2-3-harness-replay-5b8bca8a.md` (copied in full under "The spec" below).

## Global Constraints

- Gates, all three green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No change under `unlit/`. No change to existing tests (`test_direct_launcher.py`, `test_isolating_launcher.py`,
  `test_subprocess_probe_runner.py`, `test_resolve_isolation.py`, `helpers.py`, `tests/fakes/fake_probe_runner.py`).
- `tests/scenario/` is frozen: the recording is read by path, never imported, never written.
- No `#` comments in `tests/` (tool directives like `# noqa` are allowed, none is needed here). Docstrings state the
  contract only.
- Nothing is skipped or marked `xfail`. No test asserts on the wall clock or loops on a deadline; the only wait is a
  blocking `fcntl.flock` taken after the call returns.
- `tests/modules/harness/` tests import test code from `tests/modules/harness/` only; the integration tier
  (`application/`, `application/services/`) may also import `tests/fakes/`. The unit tier may not import fakes.
- No test reaches a private name of `unlit` (names starting with `_`).
- If a replay fails because `unlit` answers something other than the recording, and the difference is not one the spec
  names (5.3 bound methods, 5.4 no `cwd`, 5.7 hung probe, 5.8 `ProbeTimedOutError(10.0)`, 5.9 `IsolationUnavailable`),
  **stop and report it**; do not change the expectation or `unlit/`.
- Never `git stash` bare; never `pkill`/`killall`; stop a stuck run with `timeout 300 uv run pytest ...`.

## Review Focus

1. **A placeholder inside a dict key or a nested list** (`given.files` keys, the tree argv's `<case>/lock` and
   `<case>/ready`): `expand` must reach dict keys and lists, or the child writes under a literal `<case>` folder. Pinned
   by the replays `direct_file_cwd_is_refused`, `direct_old_log_is_truncated` (keys: an unexpanded key makes
   `Path("<case>/...").write_text` raise `FileNotFoundError`) and `direct_timeout_kills_the_tree` (list) in Task 2.
2. **Step-scripted runners across one service**: resetting `FakeProbeRunner.answers`, `mutates` and `calls` before each
   step, never building a new service per step, is what makes `probe_caches_a_failure`,
   `probe_other_error_propagates_uncached` and `resolve_twice_probes_once` meaningful. Task 4 Step 3 proves the replay
   catches a missing reset by breaking it on purpose and watching those rows fail.
3. **The tree case and a failed kill**: if the grandchild survives, the blocking `flock` hangs the gate instead of
   failing. Acceptable (as `L`'s FIFO read), provided the lock is taken only after `run_direct` returns. Task 2 takes it
   inside the assertion after the call; run that test under `timeout 300`.
4. **`direct_runs_in_its_cwd` compares text**: pytest's `tmp_path` is already a real path, so the child's `os.getcwd()`
   equals the case folder as text; no `.resolve()` (forbidden in the adapters tier). Pinned by that row in Task 2.
5. **A 73rd case or a renamed `call`** must turn the gate red: `test_every_recorded_case_is_replayed` (Task 3) asserts 72
   unique ids, the count per `call`, and that the set of calls equals `REPLAYED_CALLS`.

Known timing input, not a review item to fix: `direct_timeout_keeps_the_partial_log` (1.0 s) and
`direct_timeout_kills_the_tree` (2.0 s) use the recorded timeouts as given (spec 5.1); the child must print within
them. Both took the full timeout and passed locally in a dry run of this plan.

---

## The spec

````markdown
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
````

---

## File Structure

| file | create/modify | responsibility |
|---|---|---|
| `tests/modules/harness/launcher_recording.py` | create | support: `RECORDING`, `Case`, `CASES`, `REPLAYED_CALLS`, `cases`, `expand`, `RECORDED_PROBE_TIMEOUT`, `runner_answers`, `mutates` |
| `tests/modules/harness/application/logic/test_wrap_replay.py` | create | unit, pure: the 11 `wrap_argv` cases (`WR`) |
| `tests/modules/harness/adapters/test_launcher_replay.py` | create | unit, adapters: `run_direct`, `kill_tree`, `get_launcher`, `launchers`, `run_bwrap`/`run_unshare`, `default_probe_runner`, completeness (`A`) |
| `tests/modules/harness/application/services/__init__.py` | create (empty) | package marker |
| `tests/modules/harness/application/services/test_probe_replay.py` | create | integration: the 13 `probe` cases (`PR`) |
| `tests/modules/harness/application/test_resolve_replay.py` | create | integration: the 12 `resolve_isolation` cases (`RR`) |
| `docs/project/engine-test-map/launcher_seam.md` | create | the map: 72 rows, Findings, Not replayed |
| `docs/project/engine-test-map/test_launcher.md` | modify (Finding 2) | the refusal is now proved by `PR` |
| `docs/project/engine-test-map/README.md` | modify (milestone 3 table and findings) | the new map's row and finding |
| `docs/project/engine-deviations.md` | modify (append) | the hung probe's deviation |

Facts the code relies on (read from the code, all verified):

- `DirectLauncher(processes, monotonic).run_direct(argv, *, cwd, timeout, stdout_path, on_spawn=None) -> Outcome`
  refuses empty argv, then a non-directory `cwd`, then `not timeout > 0`; it reads the clock twice only on a run.
- `IsolatingLauncher(direct, LauncherForm.of(mode)).run(...)` forwards `form.wrap(argv)` to `run_direct`; `wrap` raises
  `ValueError("launcher argv is empty: there is no program to run")` before anything starts.
- `Launchers(direct, bwrap, unshare).get(kind)` answers `direct.run_direct`, `bwrap.run`, `unshare.run`, else raises
  `UnsupportedLauncherError(kind, reason=SEAM_REASON | UNKNOWN_REASON)`; bound methods compare equal by
  `(__self__, __func__)`.
- `ChildProcesses().kill_tree(process)` calls only `process.kill()` and `process.wait()` when the process's group is this
  process's own group.
- `SubprocessProbeRunner(processes, timeout=PROBE_TIMEOUT)` raises `ProbeTimedOutError(timeout)`, whose message is
  `f"probe timed out after {seconds:g}s"`.
- `FakeProbeRunner` (`tests/fakes/fake_probe_runner.py`) has public, assignable `answers`, `mutates`, `calls`; it records
  a copy of the argv before it mutates it.
- `controller(runner=...)` in `tests/modules/harness/application/helpers.py` builds a real `HarnessController`;
  `resolve_isolation` turns `IsolationUnavailableError` into `IsolationUnavailable(mode, detail)` and lets
  `ValueError` out.

---

### Task 1: The support module and the `wrap_argv` replay

**Files:**
- Create: `tests/modules/harness/launcher_recording.py`
- Test: `tests/modules/harness/application/logic/test_wrap_replay.py`

**Interfaces:**
- Consumes: `wrap_argv(mode: str, argv: list[str]) -> list[str]` (`unlit/modules/harness/application/logic/wrap_argv.py`),
  `UnsupportedLauncherError`, `ProbeTimedOutError(seconds: float)` (`unlit/modules/harness/domain/errors.py`).
- Produces (used by Tasks 2-4):
  - `RECORDING: Path`
  - `REPLAYED_CALLS: frozenset[str]`
  - `RECORDED_PROBE_TIMEOUT: float = 10.0`
  - `Case` frozen dataclass: `id: str`, `call: str`, `given: dict[str, Any]`, `returned: Any`,
    `raised: dict[str, str] | None`, `observed: dict[str, Any]`
  - `CASES: tuple[Case, ...]`
  - `cases(*calls: str) -> list[pytest.ParameterSet]`
  - `expand(value: Any, case: Case, folder: Path) -> Any`
  - `runner_answers(script: dict[str, dict[str, Any]]) -> dict[str, int | BaseException]`
  - `mutates(script: dict[str, dict[str, Any]]) -> bool`

- [ ] **Step 1: Write the failing test**

Create `tests/modules/harness/application/logic/test_wrap_replay.py`:

```python
"""The `wrap_argv` cases of the launcher's seam recording, replayed against `wrap_argv`."""

import re

import pytest

from tests.modules.harness.launcher_recording import Case, cases
from unlit.modules.harness.application.logic.wrap_argv import wrap_argv
from unlit.modules.harness.domain.errors import UnsupportedLauncherError

ERRORS = {error.__name__: error for error in (ValueError, UnsupportedLauncherError)}


@pytest.mark.parametrize("case", cases("wrap_argv"))
def test_wrap_argv_answers_what_am_recorded(case: Case):
    argv = list(case.given["argv"])
    before = list(argv)

    if case.raised is None:
        wrapped = wrap_argv(case.given["mode"], argv)
        assert (wrapped, wrapped is not argv) == (case.returned, case.observed["new_list"])
    else:
        with pytest.raises(ERRORS[case.raised["type"]], match=f"^{re.escape(case.raised['message'])}$") as raised:
            wrap_argv(case.given["mode"], argv)
        assert type(raised.value).__name__ == case.raised["type"]

    assert (argv == before) == case.observed["input_unchanged"]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/logic/test_wrap_replay.py`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.modules.harness.launcher_recording'`.

- [ ] **Step 3: Write the support module**

Create `tests/modules/harness/launcher_recording.py`:

```python
"""The launcher's seam recording (`tests/scenario/recordings/seams/launcher.json`) as its replay reads it: every case,
its placeholders undone, and a probe step's runner script as `FakeProbeRunner` answers it.

The recording is read from `tests/scenario/` and never written.
"""

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from unlit.modules.harness.domain.errors import ProbeTimedOutError

RECORDING = Path(__file__).parents[2] / "scenario" / "recordings" / "seams" / "launcher.json"
"""The launcher's seam recording, as `am` made it."""

REPLAYED_CALLS = frozenset({
    "run_direct", "kill_tree", "get_launcher", "launchers", "wrap_argv", "run_bwrap", "run_unshare", "probe",
    "default_probe_runner", "resolve_isolation",
})
"""Every `call` a case of the recording may have; a test replays each."""

RECORDED_PROBE_TIMEOUT = 10.0
"""The seconds a recorded `TimeoutExpired` stands for: the probe timeout of `am` and of `unlit`."""


@dataclass(frozen=True)
class Case:
    """One case of the recording, as stored: `raised` is `{type, message}` or `None`."""

    id: str
    call: str
    given: dict[str, Any]
    returned: Any
    raised: dict[str, str] | None
    observed: dict[str, Any]


CASES: tuple[Case, ...] = tuple(Case(**entry) for entry in json.loads(RECORDING.read_text(encoding="utf-8"))["cases"])
"""Every case of the recording, in its order."""


def cases(*calls: str) -> list[pytest.ParameterSet]:
    """A `pytest.param` of each case whose `call` is one of `calls`, in recording order, with the case's id as its id."""
    return [pytest.param(case, id=case.id) for case in CASES if case.call in calls]


def expand(value: Any, case: Case, folder: Path) -> Any:
    """`value` with every string's placeholders undone, through lists, dict keys and dict values: `<python>` is
    `sys.executable`, `<case>` and `<tmp>/work/<case id>` are `folder`. Any other text, `"nan"` included, is kept."""
    if isinstance(value, str):
        return (
            value.replace(f"<tmp>/work/{case.id}", str(folder))
            .replace("<case>", str(folder))
            .replace("<python>", sys.executable)
        )
    if isinstance(value, list):
        return [expand(each, case, folder) for each in value]
    if isinstance(value, dict):
        return {expand(key, case, folder): expand(each, case, folder) for key, each in value.items()}
    return value


_RAISED: dict[str, Callable[[str], BaseException]] = {
    "FileNotFoundError": lambda word: FileNotFoundError(2, "No such file or directory", word),
    "PermissionError": lambda word: PermissionError(13, "Permission denied", word),
    "TimeoutExpired": lambda word: ProbeTimedOutError(RECORDED_PROBE_TIMEOUT),
    "RuntimeError": lambda word: RuntimeError("runner broke"),
}


def runner_answers(script: dict[str, dict[str, Any]]) -> dict[str, int | BaseException]:
    """A step's runner script as `FakeProbeRunner.answers`: per probe's first word, `{"exit": n}` is `n` and
    `{"raise": name}` the error `unlit`'s `ProbeRunner` raises for it (`TimeoutExpired` is
    `ProbeTimedOutError(RECORDED_PROBE_TIMEOUT)`). A `mutate` flag is not read here."""
    return {word: entry["exit"] if "exit" in entry else _RAISED[entry["raise"]](word) for word, entry in script.items()}


def mutates(script: dict[str, dict[str, Any]]) -> bool:
    """Whether a step's runner script asks the runner to change the argv it is handed."""
    return any(entry.get("mutate", False) for entry in script.values())
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/logic/test_wrap_replay.py -v`
Expected: 11 passed, ids `wrap_bwrap` … `wrap_unknown_is_refused`.

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
Expected: `All checks passed!`, `OK: no violations`, every test passes.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/harness/launcher_recording.py tests/modules/harness/application/logic/test_wrap_replay.py
git commit -m "harness tests: read the launcher's seam recording and replay its wrap_argv cases (card 5b8bca8a)"
```

---

### Task 2: The direct runs and `kill_tree`, replayed

**Files:**
- Create: `tests/modules/harness/adapters/test_launcher_replay.py`

**Interfaces:**
- Consumes: `Case`, `cases`, `expand` from Task 1; `ChildProcesses` (`unlit/infra/child_processes.py`),
  `DirectLauncher` (`unlit/modules/harness/adapters/direct_launcher.py`), `Outcome`
  (`unlit/modules/harness/domain/outcome.py`).
- Produces (used by Task 3, same file): `ERRORS: dict[str, type[BaseException]]`, `Ticks(*readings)`,
  `_folder(tmp_path, case) -> Path`, `_log(path) -> str | None`, `_expected_outcome(case, folder) -> Outcome`.

- [ ] **Step 1: Write the test file**

Create `tests/modules/harness/adapters/test_launcher_replay.py`:

```python
"""The launcher's seam recording, replayed against the launchers, `ChildProcesses.kill_tree` and the probe runner: every
case but the probes and the resolves, and the check that every recorded case has a replay."""

import fcntl
import os
import re
from pathlib import Path

import pytest

from tests.modules.harness.launcher_recording import Case, cases, expand
from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.domain.outcome import Outcome

ERRORS = {error.__name__: error for error in (ValueError, NotADirectoryError, FileNotFoundError, RuntimeError)}


class Ticks:
    """A monotonic clock that returns the given readings in order and fails the test when read once more."""

    def __init__(self, *readings: float) -> None:
        self._readings = list(readings)

    def __call__(self) -> float:
        if not self._readings:
            pytest.fail("the clock was read once more than the case allows")
        return self._readings.pop(0)


class OwnGroupProcess:
    """Stands in for a child process in this process's own group: `kill` and `wait` only record that they ran."""

    def __init__(self) -> None:
        self.pid = os.getpid()
        self.killed = False
        self.waited = False

    def kill(self) -> None:
        self.killed = True

    def wait(self) -> None:
        self.waited = True


class SpawnHook:
    """The recorded `on_spawn`: `record` notes the live process, `raise` keeps it and raises `RuntimeError("hook broke")`."""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.calls = 0
        self.process = None
        self.saw_live_process: bool | None = None
        self.args0: str | None = None

    def __call__(self, process) -> None:
        self.calls += 1
        self.process = process
        self.saw_live_process = process.poll() is None
        self.args0 = process.args[0]
        if self.kind == "raise":
            raise RuntimeError("hook broke")


def _folder(tmp_path: Path, case: Case) -> Path:
    folder = tmp_path / case.id
    folder.mkdir()
    return folder


def _timeout(recorded: float | str) -> float:
    return float("nan") if recorded == "nan" else recorded


def _log(path: Path) -> str | None:
    return path.read_text() if path.exists() else None


def _lock_is_free(lock: Path) -> bool:
    with lock.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        fcntl.flock(handle, fcntl.LOCK_UN)
    return True


def _expected_outcome(case: Case, folder: Path) -> Outcome:
    returned = expand(case.returned, case, folder)
    return Outcome(
        argv=returned["argv"],
        exit_code=returned["exit_code"],
        timed_out=returned["timed_out"],
        duration=1.5,
        stdout_path=Path(returned["stdout_path"]),
    )


@pytest.mark.parametrize("case", cases("run_direct"))
def test_a_direct_run_answers_what_am_recorded(tmp_path, case: Case):
    folder = _folder(tmp_path, case)
    given = expand(case.given, case, folder)
    for path, text in given.get("files", {}).items():
        Path(path).write_text(text)
    hook = SpawnHook(given["on_spawn"]) if given.get("on_spawn") else None
    launcher = DirectLauncher(ChildProcesses(), Ticks(100.0, 101.5))

    def run() -> Outcome:
        return launcher.run_direct(
            given["argv"], cwd=Path(given["cwd"]), timeout=_timeout(given["timeout"]),
            stdout_path=Path(given["stdout_path"]), on_spawn=hook,
        )

    if case.raised is None:
        assert run() == _expected_outcome(case, folder)
    else:
        message = expand(case.raised["message"], case, folder)
        with pytest.raises(ERRORS[case.raised["type"]], match=f"^{re.escape(message)}$") as raised:
            run()
        assert type(raised.value).__name__ == case.raised["type"]

    observed = expand(case.observed, case, folder)
    assert _log(Path(given["stdout_path"])) == observed["log"]
    if "ready" in observed:
        assert ((folder / "ready").exists(), _lock_is_free(Path(given["lock"]))) == (
            observed["ready"], observed["tree_gone"],
        )
    if hook is not None and hook.kind == "record":
        assert (hook.calls, hook.saw_live_process, hook.args0, hook.process.returncode) == (
            observed["spawn_calls"], observed["spawn_saw_live_process"], observed["spawn_args0"],
            observed["spawn_returncode"],
        )
    if hook is not None and hook.kind == "raise":
        assert (hook.calls, hook.process.poll() is not None) == (observed["spawn_calls"], observed["child_exited"])


@pytest.mark.parametrize("case", cases("kill_tree"))
def test_kill_tree_spares_the_callers_own_group(case: Case):
    process = OwnGroupProcess()

    ChildProcesses().kill_tree(process)

    assert (process.killed, process.waited) == (case.observed["killed"], case.observed["waited"])
```

- [ ] **Step 2: Run it**

Run: `timeout 300 uv run pytest -q tests/modules/harness/adapters/test_launcher_replay.py -v`
Expected: 19 passed (18 `run_direct` ids and `kill_tree_spares_the_own_group`). This card replays behaviour already
built, so the tests pass on first run; a failure is a difference from `am`'s recording: stop and report it (Global
Constraints). `direct_timeout_kills_the_tree` takes about 2 s, `direct_timeout_keeps_the_partial_log` about 1 s.

- [ ] **Step 3: Watch the replay fail on a wrong expectation, then restore it**

In `test_a_direct_run_answers_what_am_recorded`, change `Ticks(100.0, 101.5)` to `Ticks(100.0, 102.0)`.
Run: `timeout 300 uv run pytest -q tests/modules/harness/adapters/test_launcher_replay.py`
Expected: 10 failed, 9 passed: each of the 10 returned `run_direct` cases now gets `duration=2.0`, not `1.5`; the 8
raised cases and `kill_tree` pass. Change it back to `Ticks(100.0, 101.5)` and rerun: 19 passed.

- [ ] **Step 4: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/harness/adapters/test_launcher_replay.py
git commit -m "harness tests: replay the launcher seam's run_direct and kill_tree cases (card 5b8bca8a)"
```

---

### Task 3: The launchers, the isolated runs, the probe runner and completeness

**Files:**
- Modify: `tests/modules/harness/adapters/test_launcher_replay.py` (replace the whole file)

**Interfaces:**
- Consumes: everything of Task 2; `CASES`, `REPLAYED_CALLS` from Task 1; `IsolatingLauncher`
  (`unlit/modules/harness/adapters/isolating_launcher.py`), `Launchers` (`unlit/modules/harness/adapters/launchers.py`),
  `SubprocessProbeRunner`, `PROBE_TIMEOUT` (`unlit/modules/harness/adapters/subprocess_probe_runner.py`),
  `ProbeTimedOutError`, `UnsupportedLauncherError` (`unlit/modules/harness/domain/errors.py`), `SEAM_REASON`,
  `LauncherForm` (`unlit/modules/harness/domain/launcher_form.py`).
- Produces: the test ids the map of Task 5 names: `test_get_answers_the_launcher_am_named`,
  `test_the_launchers_map_is_what_get_answers`, `test_an_isolated_run_answers_what_am_recorded`,
  `test_the_probe_runner_answers_what_am_recorded`, `test_every_recorded_case_is_replayed`.

- [ ] **Step 1: Write the completeness test first**

Add `from collections import Counter` between `import re` and `from pathlib import Path`, change the support import to
`from tests.modules.harness.launcher_recording import CASES, REPLAYED_CALLS, Case, cases, expand`, and add to the end of
`tests/modules/harness/adapters/test_launcher_replay.py`:

```python
RECORDED_COUNTS = {
    "run_direct": 18, "kill_tree": 1, "get_launcher": 5, "launchers": 1, "wrap_argv": 11, "run_bwrap": 3,
    "run_unshare": 3, "probe": 13, "default_probe_runner": 5, "resolve_isolation": 12,
}


def test_every_recorded_case_is_replayed():
    ids = [case.id for case in CASES]

    assert (len(ids), len(set(ids))) == (72, 72)
    assert Counter(case.call for case in CASES) == RECORDED_COUNTS
    assert set(RECORDED_COUNTS) == REPLAYED_CALLS
```

- [ ] **Step 2: Run it and watch it catch a wrong count**

Run: `timeout 300 uv run pytest -q "tests/modules/harness/adapters/test_launcher_replay.py::test_every_recorded_case_is_replayed"`
Expected: PASS (the file now holds 20 tests, all passing). Then change `"probe": 13` to `"probe": 12`, rerun: FAIL on
the `Counter` comparison. Restore `13`, rerun: PASS.

- [ ] **Step 3: Write the whole file in its final form**

Replace the whole content of `tests/modules/harness/adapters/test_launcher_replay.py` with (it keeps everything of
Task 2 and Step 1, moves `RECORDED_COUNTS` up with the other constants, and adds the stand-ins and four tests):

```python
"""The launcher's seam recording, replayed against the launchers, `ChildProcesses.kill_tree` and the probe runner: every
case but the probes and the resolves, and the check that every recorded case has a replay."""

import fcntl
import os
import re
from collections import Counter
from pathlib import Path

import pytest

from tests.modules.harness.launcher_recording import CASES, REPLAYED_CALLS, Case, cases, expand
from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.adapters.launchers import Launchers
from unlit.modules.harness.adapters.subprocess_probe_runner import PROBE_TIMEOUT, SubprocessProbeRunner
from unlit.modules.harness.domain.errors import ProbeTimedOutError, UnsupportedLauncherError
from unlit.modules.harness.domain.launcher_form import SEAM_REASON, LauncherForm
from unlit.modules.harness.domain.outcome import Outcome

ERRORS = {error.__name__: error for error in (ValueError, NotADirectoryError, FileNotFoundError, RuntimeError)}

RECORDED_COUNTS = {
    "run_direct": 18, "kill_tree": 1, "get_launcher": 5, "launchers": 1, "wrap_argv": 11, "run_bwrap": 3,
    "run_unshare": 3, "probe": 13, "default_probe_runner": 5, "resolve_isolation": 12,
}

HUNG_PROBE = "default_runner_gives_up_on_a_hung_probe"
HUNG_PROBE_TIMEOUT = 0.1
HUNG_PROBE_MESSAGE = "probe timed out after 0.1s"

MODES = {"run_bwrap": "bwrap", "run_unshare": "unshare"}


class Ticks:
    """A monotonic clock that returns the given readings in order and fails the test when read once more."""

    def __init__(self, *readings: float) -> None:
        self._readings = list(readings)

    def __call__(self) -> float:
        if not self._readings:
            pytest.fail("the clock was read once more than the case allows")
        return self._readings.pop(0)


class StandInProcess:
    """Stands in for a started child process; nothing runs."""


class StandInChildProcesses:
    """Stands in for `ChildProcesses`; nothing is started. `start` records the argv and returns a `StandInProcess`,
    `wait` answers `exit_code` (`None` is a timeout), `kill_tree` records the process."""

    def __init__(self, exit_code: int | None) -> None:
        self.exit_code = exit_code
        self.started: list[list[str]] = []
        self.killed: list[StandInProcess] = []

    def start(self, argv: list[str], *, cwd: Path, stdout_path: Path) -> StandInProcess:
        self.started.append(list(argv))
        return StandInProcess()

    def wait(self, process: StandInProcess, timeout: float) -> int | None:
        return self.exit_code

    def kill_tree(self, process: StandInProcess) -> None:
        self.killed.append(process)


class OwnGroupProcess:
    """Stands in for a child process in this process's own group: `kill` and `wait` only record that they ran."""

    def __init__(self) -> None:
        self.pid = os.getpid()
        self.killed = False
        self.waited = False

    def kill(self) -> None:
        self.killed = True

    def wait(self) -> None:
        self.waited = True


class SpawnHook:
    """The recorded `on_spawn`: `record` notes the live process, `raise` keeps it and raises `RuntimeError("hook broke")`."""

    def __init__(self, kind: str) -> None:
        self.kind = kind
        self.calls = 0
        self.process = None
        self.saw_live_process: bool | None = None
        self.args0: str | None = None

    def __call__(self, process) -> None:
        self.calls += 1
        self.process = process
        self.saw_live_process = process.poll() is None
        self.args0 = process.args[0]
        if self.kind == "raise":
            raise RuntimeError("hook broke")


def _folder(tmp_path: Path, case: Case) -> Path:
    folder = tmp_path / case.id
    folder.mkdir()
    return folder


def _timeout(recorded: float | str) -> float:
    return float("nan") if recorded == "nan" else recorded


def _log(path: Path) -> str | None:
    return path.read_text() if path.exists() else None


def _lock_is_free(lock: Path) -> bool:
    with lock.open("a") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        fcntl.flock(handle, fcntl.LOCK_UN)
    return True


def _expected_outcome(case: Case, folder: Path) -> Outcome:
    returned = expand(case.returned, case, folder)
    return Outcome(
        argv=returned["argv"],
        exit_code=returned["exit_code"],
        timed_out=returned["timed_out"],
        duration=1.5,
        stdout_path=Path(returned["stdout_path"]),
    )


def _launchers() -> tuple[Launchers, dict[str, object]]:
    direct = DirectLauncher(StandInChildProcesses(0), Ticks())
    bwrap = IsolatingLauncher(direct, LauncherForm.of("bwrap"))
    unshare = IsolatingLauncher(direct, LauncherForm.of("unshare"))
    named = {"run_direct": direct.run_direct, "run_bwrap": bwrap.run, "run_unshare": unshare.run}
    return Launchers(direct, bwrap, unshare), named


@pytest.mark.parametrize("case", cases("run_direct"))
def test_a_direct_run_answers_what_am_recorded(tmp_path, case: Case):
    folder = _folder(tmp_path, case)
    given = expand(case.given, case, folder)
    for path, text in given.get("files", {}).items():
        Path(path).write_text(text)
    hook = SpawnHook(given["on_spawn"]) if given.get("on_spawn") else None
    launcher = DirectLauncher(ChildProcesses(), Ticks(100.0, 101.5))

    def run() -> Outcome:
        return launcher.run_direct(
            given["argv"], cwd=Path(given["cwd"]), timeout=_timeout(given["timeout"]),
            stdout_path=Path(given["stdout_path"]), on_spawn=hook,
        )

    if case.raised is None:
        assert run() == _expected_outcome(case, folder)
    else:
        message = expand(case.raised["message"], case, folder)
        with pytest.raises(ERRORS[case.raised["type"]], match=f"^{re.escape(message)}$") as raised:
            run()
        assert type(raised.value).__name__ == case.raised["type"]

    observed = expand(case.observed, case, folder)
    assert _log(Path(given["stdout_path"])) == observed["log"]
    if "ready" in observed:
        assert ((folder / "ready").exists(), _lock_is_free(Path(given["lock"]))) == (
            observed["ready"], observed["tree_gone"],
        )
    if hook is not None and hook.kind == "record":
        assert (hook.calls, hook.saw_live_process, hook.args0, hook.process.returncode) == (
            observed["spawn_calls"], observed["spawn_saw_live_process"], observed["spawn_args0"],
            observed["spawn_returncode"],
        )
    if hook is not None and hook.kind == "raise":
        assert (hook.calls, hook.process.poll() is not None) == (observed["spawn_calls"], observed["child_exited"])


@pytest.mark.parametrize("case", cases("kill_tree"))
def test_kill_tree_spares_the_callers_own_group(case: Case):
    process = OwnGroupProcess()

    ChildProcesses().kill_tree(process)

    assert (process.killed, process.waited) == (case.observed["killed"], case.observed["waited"])


@pytest.mark.parametrize("case", cases("get_launcher"))
def test_get_answers_the_launcher_am_named(case: Case):
    launchers, named = _launchers()

    if case.raised is None:
        assert launchers.get(case.given["kind"]) == named[case.returned]
    else:
        with pytest.raises(UnsupportedLauncherError, match=f"^{re.escape(case.raised['message'])}$") as raised:
            launchers.get(case.given["kind"])
        assert type(raised.value).__name__ == case.raised["type"]


@pytest.mark.parametrize("case", cases("launchers"))
def test_the_launchers_map_is_what_get_answers(case: Case):
    launchers, named = _launchers()

    for kind, name in case.returned.items():
        if name is None:
            with pytest.raises(UnsupportedLauncherError) as raised:
                launchers.get(kind)
            assert raised.value.reason == SEAM_REASON
        else:
            assert launchers.get(kind) == named[name]


@pytest.mark.parametrize("case", cases("run_bwrap", "run_unshare"))
def test_an_isolated_run_answers_what_am_recorded(tmp_path, case: Case):
    folder = _folder(tmp_path, case)
    given = expand(case.given, case, folder)
    processes = StandInChildProcesses(None if case.returned and case.returned["timed_out"] else 0)
    launcher = IsolatingLauncher(DirectLauncher(processes, Ticks(100.0, 101.5)), LauncherForm.of(MODES[case.call]))

    def run() -> Outcome:
        return launcher.run(
            given["argv"], cwd=Path(given["cwd"]), timeout=given["timeout"], stdout_path=Path(given["stdout_path"])
        )

    if case.raised is None:
        expected = _expected_outcome(case, folder)
        assert (run(), processes.started) == (expected, [expected.argv])
    else:
        with pytest.raises(ValueError, match=f"^{re.escape(case.raised['message'])}$") as raised:
            run()
        assert type(raised.value).__name__ == case.raised["type"]
        assert (processes.started, _log(Path(given["stdout_path"]))) == ([], case.observed["log"])


@pytest.mark.parametrize("case", cases("default_probe_runner"))
def test_the_probe_runner_answers_what_am_recorded(tmp_path, case: Case):
    argv = expand(case.given["argv"], case, tmp_path)

    if case.id == HUNG_PROBE:
        with pytest.raises(ProbeTimedOutError, match=f"^{re.escape(HUNG_PROBE_MESSAGE)}$"):
            SubprocessProbeRunner(ChildProcesses(), timeout=HUNG_PROBE_TIMEOUT).run(argv)
    elif case.raised is None:
        assert SubprocessProbeRunner(ChildProcesses(), timeout=PROBE_TIMEOUT).run(argv) == case.returned
    else:
        with pytest.raises(ERRORS[case.raised["type"]], match=f"^{re.escape(case.raised['message'])}$") as raised:
            SubprocessProbeRunner(ChildProcesses(), timeout=PROBE_TIMEOUT).run(argv)
        assert type(raised.value).__name__ == case.raised["type"]


def test_every_recorded_case_is_replayed():
    ids = [case.id for case in CASES]

    assert (len(ids), len(set(ids))) == (72, 72)
    assert Counter(case.call for case in CASES) == RECORDED_COUNTS
    assert set(RECORDED_COUNTS) == REPLAYED_CALLS
```

- [ ] **Step 4: Run the file**

Run: `timeout 300 uv run pytest -q tests/modules/harness/adapters/test_launcher_replay.py -v`
Expected: 37 passed: 18 `run_direct`, 1 `kill_tree`, 5 `get_launcher`, 1 `launchers`, 6 isolated runs, 5
`default_probe_runner`, 1 completeness. `default_runner_gives_up_on_a_hung_probe` takes about 0.1 s.

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/harness/adapters/test_launcher_replay.py
git commit -m "harness tests: replay the launcher seam's launchers, isolated runs and probe runner, and check every case is replayed (card 5b8bca8a)"
```

---

### Task 4: The probe and resolve steps, replayed through a shared service

**Files:**
- Create: `tests/modules/harness/application/services/__init__.py` (empty)
- Create: `tests/modules/harness/application/services/test_probe_replay.py`
- Create: `tests/modules/harness/application/test_resolve_replay.py`

**Interfaces:**
- Consumes: `Case`, `cases`, `runner_answers`, `mutates` (Task 1); `FakeProbeRunner` (`tests/fakes/fake_probe_runner.py`:
  `answers`, `mutates`, `calls` are public attributes); `IsolationService(runner).probe(mode) -> str | None`;
  `controller(runner=...) -> HarnessController` (`tests/modules/harness/application/helpers.py`);
  `ResolveIsolation`, `IsolationResolved`, `IsolationUnavailable`, `Isolation` (`unlit.modules.harness.contract`);
  `IsolationUnavailableError(mode, detail)` (`unlit/modules/harness/domain/errors.py`).
- Produces: `test_each_probe_step_answers_what_am_recorded`, `test_each_resolve_step_answers_what_am_recorded`.

- [ ] **Step 1: Write the two test files**

Create the empty `tests/modules/harness/application/services/__init__.py`:

```bash
: > tests/modules/harness/application/services/__init__.py
```

Create `tests/modules/harness/application/services/test_probe_replay.py`:

```python
"""The `probe` cases of the launcher's seam recording, replayed against `IsolationService.probe` over a fake runner:
one service per case, its steps in order, the runner's script and calls set afresh before each step."""

import re

import pytest

from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.modules.harness.launcher_recording import Case, cases, mutates, runner_answers
from unlit.modules.harness.application.services.isolation_service import IsolationService

ERRORS = {error.__name__: error for error in (ValueError, RuntimeError)}


@pytest.mark.parametrize("case", cases("probe"))
def test_each_probe_step_answers_what_am_recorded(case: Case):
    runner = FakeProbeRunner()
    service = IsolationService(runner)

    for step, answer, calls in zip(case.given["steps"], case.returned, case.observed["runner_calls"], strict=True):
        runner.answers, runner.mutates, runner.calls = runner_answers(step["runner"]), mutates(step["runner"]), []
        if "raised" in answer:
            expected = answer["raised"]
            with pytest.raises(ERRORS[expected["type"]], match=f"^{re.escape(expected['message'])}$") as raised:
                service.probe(step["mode"])
            assert type(raised.value).__name__ == expected["type"]
        else:
            assert service.probe(step["mode"]) == answer["returned"]
        assert runner.calls == calls
```

Create `tests/modules/harness/application/test_resolve_replay.py`:

```python
"""The `resolve_isolation` cases of the launcher's seam recording, replayed through `HarnessController.resolve_isolation`
over a fake runner: one controller per case, its steps in order, the runner's script and calls set afresh before each
step."""

import re

import pytest

from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.modules.harness.application.helpers import controller
from tests.modules.harness.launcher_recording import Case, cases, mutates, runner_answers
from unlit.modules.harness.contract import Isolation, IsolationResolved, IsolationUnavailable, ResolveIsolation
from unlit.modules.harness.domain.errors import IsolationUnavailableError


@pytest.mark.parametrize("case", cases("resolve_isolation"))
def test_each_resolve_step_answers_what_am_recorded(case: Case):
    runner = FakeProbeRunner()
    harness = controller(runner=runner)

    for step, answer, calls in zip(case.given["steps"], case.returned, case.observed["runner_calls"], strict=True):
        runner.answers, runner.mutates, runner.calls = runner_answers(step["runner"]), mutates(step["runner"]), []
        command = ResolveIsolation(step["requested"])
        if "returned" in answer:
            expected = answer["returned"]
            assert harness.resolve_isolation(command) == IsolationResolved(Isolation(expected["mode"], expected["warning"]))
        elif answer["raised"]["type"] == "IsolationUnavailableError":
            result = harness.resolve_isolation(command)
            assert isinstance(result, IsolationUnavailable)
            assert str(IsolationUnavailableError(result.mode, result.detail)) == answer["raised"]["message"]
        else:
            with pytest.raises(ValueError, match=f"^{re.escape(answer['raised']['message'])}$") as raised:
                harness.resolve_isolation(command)
            assert type(raised.value).__name__ == answer["raised"]["type"]
        assert runner.calls == calls
```

- [ ] **Step 2: Run them**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/services/test_probe_replay.py tests/modules/harness/application/test_resolve_replay.py -v`
Expected: 25 passed (13 `probe`, 12 `resolve_isolation`). A failure is a difference from the recording: stop and report.

- [ ] **Step 3: Watch a missing per-step reset fail, then restore it**

In both files change the reset line's `runner.calls = ...[]` part by deleting `, runner.calls` and `, []` so the line
reads `runner.answers, runner.mutates = runner_answers(step["runner"]), mutates(step["runner"])`.
Run the command of Step 2.
Expected: FAIL for `probe_other_error_propagates_uncached`, `probe_caches_a_failure` (the second step's calls
accumulate the first's) and `resolve_twice_probes_once`. Restore the original line
`runner.answers, runner.mutates, runner.calls = runner_answers(step["runner"]), mutates(step["runner"]), []` in both
files and rerun: 25 passed.

- [ ] **Step 4: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/harness/application/services/__init__.py tests/modules/harness/application/services/test_probe_replay.py tests/modules/harness/application/test_resolve_replay.py
git commit -m "harness tests: replay the launcher seam's probe and resolve_isolation steps (card 5b8bca8a)"
```

---

### Task 5: The map, the finding it closes, the README and the deviation

**Files:**
- Create: `docs/project/engine-test-map/launcher_seam.md`
- Modify: `docs/project/engine-test-map/test_launcher.md` (Finding 2, the entry starting `2. \`IsolationService.probe\` refuses`)
- Modify: `docs/project/engine-test-map/README.md` (the `## Milestone 3: the files mapped` table and `## Milestone 3: findings`)
- Modify: `docs/project/engine-deviations.md` (append a section at the end)

**Interfaces:**
- Consumes: the test functions of Tasks 1-4, by the names in the rows below.
- Produces: nothing code reads; the meta-tests `tests/architecture/test_map_rows_name_real_tests.py` and
  `tests/architecture/test_findings_name_their_closing.py` read these files.

- [ ] **Step 1: Write the map**

Create `docs/project/engine-test-map/launcher_seam.md`:

````markdown
# Seam map: the launcher's recorded cases

Source: card `5b8bca8a`; the launcher's seam recording, `tests/scenario/recordings/seams/launcher.json`, made by `am`
at `74cc2a0` (format 1); design l. 193-199. The card names no `am` test file, so this page has no `am` test rows: one
row per recorded case, in the recording's order.

Each replay undoes the recording's masks per case, with the case folder `tmp_path / <id>`: `<python>` is
`sys.executable`, `<case>` and `<tmp>/work/<id>` are the case folder, a `"nan"` timeout is `float("nan")`. A masked
`<duration>` is not compared as a value: the launcher is given a clock whose two readings are `100.0` and `101.5`, and
`duration` is `1.5`. A raised case is asserted by its class name and its whole message.

## Findings

1. **The real isolation tools.** The isolated runs under the real `bwrap` and `unshare` (the log, the ready file and
   the tree kill of `bwrap_exit_zero_captures_stdout`, `unshare_exit_zero_captures_stdout`,
   `bwrap_timeout_kills_the_tree` and `unshare_timeout_kills_the_tree`) are proved by no gate test: CI's
   `ubuntu-latest` installs no `bwrap` and may refuse unprivileged user namespaces, and a test may be neither skipped
   nor conditional on the machine. The wrapped argv `am` handed its child is proved to be the one `unlit` hands its
   child, and the tree kill is proved for the direct launcher. Milestone 3, the maintainer's call.

## Tests

Abbreviations: `A` is `tests/modules/harness/adapters/test_launcher_replay.py`; `WR` is
`tests/modules/harness/application/logic/test_wrap_replay.py`; `PR` is
`tests/modules/harness/application/services/test_probe_replay.py`; `RR` is
`tests/modules/harness/application/test_resolve_replay.py`.

`A::test_every_recorded_case_is_replayed` fails the gate when the recording's cases change: 72 unique ids, and per
`call` `run_direct` 18, `kill_tree` 1, `get_launcher` 5, `launchers` 1, `wrap_argv` 11, `run_bwrap` 3, `run_unshare`
3, `probe` 13, `default_probe_runner` 5 and `resolve_isolation` 12.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `direct_exit_zero_captures_stdout` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_exit_zero_captures_stdout]` | |
| `direct_stderr_is_merged_into_the_log` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_stderr_is_merged_into_the_log]` | |
| `direct_non_zero_exit_is_a_value` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_non_zero_exit_is_a_value]` | |
| `direct_timeout_keeps_the_partial_log` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_timeout_keeps_the_partial_log]` | |
| `direct_timeout_kills_the_tree` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_timeout_kills_the_tree]` | `tree_gone`: a blocking `flock` on the grandchild's lock file, taken after the call, returns |
| `direct_runs_in_its_cwd` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_runs_in_its_cwd]` | the child's `os.getcwd()` compared as text with the case folder |
| `direct_missing_cwd_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_missing_cwd_is_refused]` | |
| `direct_file_cwd_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_file_cwd_is_refused]` | `given.files` writes the file first |
| `direct_zero_timeout_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_zero_timeout_is_refused]` | |
| `direct_negative_timeout_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_negative_timeout_is_refused]` | |
| `direct_nan_timeout_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_nan_timeout_is_refused]` | |
| `direct_empty_argv_is_refused` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_empty_argv_is_refused]` | |
| `direct_missing_executable_raises` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_missing_executable_raises]` | the empty log is created before the start |
| `direct_stdin_is_at_eof` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_stdin_is_at_eof]` | `given.stdin` is not fed: `ChildProcesses.start` gives the child `/dev/null` whatever the caller's stdin is |
| `direct_old_log_is_truncated` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_old_log_is_truncated]` | `given.files` writes the old log first |
| `direct_on_spawn_sees_the_live_process` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_on_spawn_sees_the_live_process]` | `on_spawn` `record`: calls, `poll() is None`, `args[0]`, `returncode` after the call |
| `direct_no_on_spawn_is_plain` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_no_on_spawn_is_plain]` | |
| `direct_raising_on_spawn_kills_the_child` | replayed | `A::test_a_direct_run_answers_what_am_recorded[direct_raising_on_spawn_kills_the_child]` | `on_spawn` `raise`: calls, and `poll() is not None` after the call |
| `kill_tree_spares_the_own_group` | replayed | `A::test_kill_tree_spares_the_callers_own_group[kill_tree_spares_the_own_group]` | a stand-in process with this process's pid |
| `get_launcher_direct` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_direct]` | `get` returns the bound method `direct.run_direct`, not a module function |
| `get_launcher_bwrap` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_bwrap]` | `get` returns the bound method `bwrap.run` of the `bwrap` launcher, not a module function |
| `get_launcher_unshare` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_unshare]` | `get` returns the bound method `unshare.run` of the `unshare` launcher, not a module function |
| `get_launcher_container_is_refused` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_container_is_refused]` | |
| `get_launcher_unknown_is_refused` | replayed | `A::test_get_answers_the_launcher_am_named[get_launcher_unknown_is_refused]` | |
| `launchers_map` | replayed | `A::test_the_launchers_map_is_what_get_answers[launchers_map]` | no `LAUNCHERS` map: each named entry is what `get` answers; `container`'s `null` is `UnsupportedLauncherError` with `SEAM_REASON` |
| `wrap_bwrap` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_bwrap]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_unshare` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_unshare]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_direct` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_direct]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_awkward_bwrap` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_awkward_bwrap]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_awkward_unshare` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_awkward_unshare]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_awkward_direct` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_awkward_direct]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_empty_argv_bwrap` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_empty_argv_bwrap]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_empty_argv_unshare` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_empty_argv_unshare]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_empty_argv_direct` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_empty_argv_direct]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_container_is_refused` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_container_is_refused]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `wrap_unknown_is_refused` | replayed | `WR::test_wrap_argv_answers_what_am_recorded[wrap_unknown_is_refused]` | no `cwd` parameter: the recorded `<case>/missing` is dropped |
| `bwrap_exit_zero_captures_stdout` | left | `A::test_an_isolated_run_answers_what_am_recorded[bwrap_exit_zero_captures_stdout]` | the real `bwrap` is not a gate: Not replayed |
| `unshare_exit_zero_captures_stdout` | left | `A::test_an_isolated_run_answers_what_am_recorded[unshare_exit_zero_captures_stdout]` | the real `unshare` is not a gate: Not replayed |
| `bwrap_timeout_kills_the_tree` | left | `A::test_an_isolated_run_answers_what_am_recorded[bwrap_timeout_kills_the_tree]` | the real `bwrap` is not a gate: Not replayed |
| `unshare_timeout_kills_the_tree` | left | `A::test_an_isolated_run_answers_what_am_recorded[unshare_timeout_kills_the_tree]` | the real `unshare` is not a gate: Not replayed |
| `bwrap_empty_argv_is_refused` | replayed | `A::test_an_isolated_run_answers_what_am_recorded[bwrap_empty_argv_is_refused]` | nothing started, no log |
| `unshare_empty_argv_is_refused` | replayed | `A::test_an_isolated_run_answers_what_am_recorded[unshare_empty_argv_is_refused]` | nothing started, no log |
| `probe_available_bwrap` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_available_bwrap]` | |
| `probe_available_unshare` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_available_unshare]` | |
| `probe_non_zero_names_argv_and_code` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_non_zero_names_argv_and_code]` | |
| `probe_missing_binary_is_a_reason` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_missing_binary_is_a_reason]` | the runner raises `FileNotFoundError(2, "No such file or directory", "bwrap")` |
| `probe_permission_denied_is_a_reason` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_permission_denied_is_a_reason]` | the runner raises `PermissionError(13, "Permission denied", "bwrap")` |
| `probe_timeout_is_a_reason` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_timeout_is_a_reason]` | `TimeoutExpired` is `ProbeTimedOutError(10.0)`, the `ProbeRunner` port's timeout error |
| `probe_other_error_propagates_uncached` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_other_error_propagates_uncached]` | one service across both steps |
| `probe_caches_a_failure` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_caches_a_failure]` | one service across both steps: the second makes no call |
| `probe_refuses_direct` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_refuses_direct]` | closes [test_launcher.md, Finding 2](test_launcher.md#findings) |
| `probe_refuses_container` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_refuses_container]` | closes [test_launcher.md, Finding 2](test_launcher.md#findings) |
| `probe_refuses_docker` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_refuses_docker]` | closes [test_launcher.md, Finding 2](test_launcher.md#findings) |
| `probe_killed_by_a_signal` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_killed_by_a_signal]` | |
| `probe_runner_mutating_argv` | replayed | `PR::test_each_probe_step_answers_what_am_recorded[probe_runner_mutating_argv]` | the runner appends to the argv it is handed; the reason is unchanged |
| `default_runner_returns_the_exit_code` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_returns_the_exit_code]` | |
| `default_runner_missing_binary_raises` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_missing_binary_raises]` | |
| `default_runner_root_and_stdin_eof` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_root_and_stdin_eof]` | |
| `default_runner_gives_up_on_a_hung_probe` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_gives_up_on_a_hung_probe]` | `ProbeTimedOutError` (`probe timed out after 0.1s`, the timeout injected), not `TimeoutExpired` after 10 s: [engine-deviations.md](../engine-deviations.md#a-hung-probe-raises-probetimedouterror) |
| `default_runner_own_session` | replayed | `A::test_the_probe_runner_answers_what_am_recorded[default_runner_own_session]` | |
| `auto_takes_bwrap` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[auto_takes_bwrap]` | |
| `auto_falls_back_to_unshare` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[auto_falls_back_to_unshare]` | |
| `auto_lands_on_direct_with_a_warning` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[auto_lands_on_direct_with_a_warning]` | |
| `none_probes_nothing` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[none_probes_nothing]` | |
| `explicit_bwrap_unavailable_raises` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[explicit_bwrap_unavailable_raises]` | the controller answers `IsolationUnavailable(mode, detail)`; `IsolationUnavailableError(mode, detail)` prints the recorded message |
| `explicit_unshare_unavailable_raises` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[explicit_unshare_unavailable_raises]` | the controller answers `IsolationUnavailable(mode, detail)`; `IsolationUnavailableError(mode, detail)` prints the recorded message |
| `explicit_bwrap_available` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[explicit_bwrap_available]` | |
| `unknown_request_direct` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[unknown_request_direct]` | the `ValueError` propagates from the controller |
| `unknown_request_container` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[unknown_request_container]` | the `ValueError` propagates from the controller |
| `unknown_request_empty` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[unknown_request_empty]` | the `ValueError` propagates from the controller |
| `unknown_request_upper_auto` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[unknown_request_upper_auto]` | the `ValueError` propagates from the controller |
| `resolve_twice_probes_once` | replayed | `RR::test_each_resolve_step_answers_what_am_recorded[resolve_twice_probes_once]` | one controller across both steps: the second makes no call |

## Not replayed

- `bwrap_exit_zero_captures_stdout`: it runs the real `bwrap`, which no gate machine is sure to have (Finding 1).
  `A::test_an_isolated_run_answers_what_am_recorded[bwrap_exit_zero_captures_stdout]` proves instead that the isolating
  launcher, over a real `DirectLauncher` and a stand-in `ChildProcesses` whose `wait` answers `0`, starts and returns
  the recorded wrapped argv, exit code `0`, not timed out, and the case's log path. Not proved: the log's `hello`.
- `unshare_exit_zero_captures_stdout`: it runs the real `unshare` in a new user namespace, which a gate machine may
  refuse (Finding 1). `A::test_an_isolated_run_answers_what_am_recorded[unshare_exit_zero_captures_stdout]` proves the
  recorded wrapped argv, exit code `0`, not timed out, and the case's log path, as above. Not proved: the log's `hello`.
- `bwrap_timeout_kills_the_tree`: it runs the real `bwrap` (Finding 1).
  `A::test_an_isolated_run_answers_what_am_recorded[bwrap_timeout_kills_the_tree]` proves, with a stand-in `wait` that
  answers `None`, the recorded wrapped argv, no exit code and `timed_out`. Not proved: the log, the ready file and the
  tree kill under `bwrap`; the tree kill is proved for the direct launcher by
  `A::test_a_direct_run_answers_what_am_recorded[direct_timeout_kills_the_tree]`, and the isolating launcher passes
  through `DirectLauncher.run_direct`
  (`tests/modules/harness/adapters/test_isolating_launcher.py::test_the_isolating_launcher_hands_the_direct_launcher_the_wrapped_argv`).
- `unshare_timeout_kills_the_tree`: it runs the real `unshare` (Finding 1).
  `A::test_an_isolated_run_answers_what_am_recorded[unshare_timeout_kills_the_tree]` proves the recorded wrapped argv,
  no exit code and `timed_out`, as above. Not proved: the log, the ready file and the tree kill under `unshare`; the
  direct launcher's tree kill and the pass-through are proved as for `bwrap_timeout_kills_the_tree`.
````

- [ ] **Step 2: Run the map meta-tests**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: PASS. Check the row count: `grep -c '^| \`' docs/project/engine-test-map/launcher_seam.md` prints `72`.

- [ ] **Step 3: Rewrite Finding 2 of `test_launcher.md`**

In `docs/project/engine-test-map/test_launcher.md`, replace:

```markdown
2. `IsolationService.probe` refuses a mode other than `bwrap` or `unshare` (`ValueError`, nothing runs), as `am`'s
   `probe` does; no integration test can reach it, since the controller only resolves requests and `resolve` probes
   only those two modes. Closed by card `5b8bca8a`, which replays the recorded cases `probe_refuses_direct`,
   `probe_refuses_container` and `probe_refuses_docker`.
```

with:

```markdown
2. `IsolationService.probe` refuses a mode other than `bwrap` or `unshare` (`ValueError`, nothing runs), as `am`'s
   `probe` does; no test through the controller can reach it, since the controller only resolves requests and
   `resolve` probes only those two modes. The service's replay of the seam recording proves it:
   `tests/modules/harness/application/services/test_probe_replay.py::test_each_probe_step_answers_what_am_recorded[probe_refuses_direct]`,
   `[probe_refuses_container]` and `[probe_refuses_docker]` ([launcher_seam.md](launcher_seam.md#tests)). Closed by
   card `5b8bca8a`.
```

- [ ] **Step 4: Update the README's milestone 3 table and findings**

In `docs/project/engine-test-map/README.md`, replace:

```markdown
| **Total** | | | 100 | 92 | 8 | 18 |
```

with:

```markdown
| **Total** | | | 100 | 92 | 8 | 18 |
| [launcher_seam.md](launcher_seam.md) | — (the launcher's seam recording) | `5b8bca8a` | — | 68 | 4 | 0 |

The `launcher_seam.md` row counts recorded cases, not tests, and is not summed in the total: it maps no `am` test file,
so `Tests` is `—`; `Mapped` is its 68 replayed cases and `Left` its 4 cases under the real `bwrap` and `unshare`.
```

(That `Total` line occurs once in the file, under `## Milestone 3: the files mapped`; milestone 2's total reads
`1403 | 866 | 537 | 168`.)

Then replace:

```markdown
2. `IsolationService.probe`'s refusal of a mode other than `bwrap` or `unshare` cannot be reached through the
   controller. Closed by card `5b8bca8a`. [test_launcher.md, Finding 2](test_launcher.md#findings)
```

with:

```markdown
2. `IsolationService.probe`'s refusal of a mode other than `bwrap` or `unshare` cannot be reached through the
   controller; the service's replay of `probe_refuses_direct`, `probe_refuses_container` and `probe_refuses_docker`
   proves it. Closed by card `5b8bca8a`. [test_launcher.md, Finding 2](test_launcher.md#findings)

**launcher_seam.md**

1. The isolated runs under the real `bwrap` and `unshare` (the log, the ready file and the tree kill of four cases) are
   proved by no gate test; the wrapped argv is. Milestone 3, the maintainer's call.
   [launcher_seam.md, Finding 1](launcher_seam.md#findings)
```

- [ ] **Step 5: Append the deviation**

Append to the end of `docs/project/engine-deviations.md` (one blank line before the heading):

```markdown
## A hung probe raises `ProbeTimedOutError`

- **`am`.** `default_probe_runner` lets `subprocess.TimeoutExpired` out after its fixed `PROBE_TIMEOUT` of 10 s.
- **`unlit`.** `SubprocessProbeRunner` (`unlit/modules/harness/adapters/subprocess_probe_runner.py`) kills the probe and
  raises `ProbeTimedOutError(seconds)` (`probe timed out after <seconds>s`), the timeout injected;
  `IsolationService.probe` reports it as the same reason text as `am` (`... timed out after 10s`).
- **Differs from.** The seam case `default_runner_gives_up_on_a_hung_probe`; the `unlit` pins are
  `tests/modules/harness/adapters/test_subprocess_probe_runner.py::test_a_hung_probe_raises_probe_timed_out` and
  `tests/modules/harness/adapters/test_launcher_replay.py::test_the_probe_runner_answers_what_am_recorded[default_runner_gives_up_on_a_hung_probe]`.
- **Commit.** `b0e2f49`.
- **Milestone 5.** The replay need expect nothing: no outer recording holds the runner's exception, and the probe's
  reason text is unchanged.
```

The map row of `default_runner_gives_up_on_a_hung_probe` links `../engine-deviations.md#a-hung-probe-raises-probetimedouterror`,
the anchor of this heading.

- [ ] **Step 6: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict && timeout 600 uv run pytest -q`
Expected: all green, the three `tests/architecture/` meta-tests included.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/launcher_seam.md docs/project/engine-test-map/test_launcher.md docs/project/engine-test-map/README.md docs/project/engine-deviations.md
git commit -m "docs: map the launcher seam's 72 recorded cases, close test_launcher Finding 2, record the hung probe's deviation (card 5b8bca8a)"
```

---

## Self-review against the spec

- Spec 1 (72 cases replayed or listed): Tasks 1-4 replay 68, Task 5's map lists all 72 with 4 `left` and their
  `Not replayed` bullets; Task 3's completeness test guards the count.
- Spec 4 (placeholders, `files`, `nan`, stdin not fed): `expand` and `_timeout` (Tasks 1-2); `files` written in Task 2;
  stdin noted in the `direct_stdin_is_at_eof` row.
- Spec 5.1-5.7: Tasks 2-3. 5.8: Task 4 `PR`. 5.9: Task 4 `RR`.
- Spec 6 (files, tiers, aliases): File Structure; placements checked with `uv run xarch where`, and the whole plan was
  dry-run against `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (all green) before writing.
- Spec 7 (documents 1-4): Task 5 Steps 1, 3, 4, 5.
- Spec 8 (review focus): Review Focus above, each pinned in its task.
- Spec 9 (done when): Task 5 Step 6.
- Additions beyond spec 6.1: `mutates(script)` in the support module, so `PR` and `RR` read the `mutate` flag the
  same way; the stand-ins of `A` are named `StandInChildProcesses`/`StandInProcess`/`OwnGroupProcess`/`SpawnHook`.
<!-- task-pipeline: validated -->
