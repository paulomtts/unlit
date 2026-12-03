# 03.3.2.2 harness: the isolation modes, the probe and the choice of launcher — spec

Card `1d1405df`, milestone 3 (`harness`) of phase 03, story `db984c84`. Built on card 03.3.2.1 (`6d5a7649`, done:
`ChildProcesses`, `DirectLauncher`, `LauncherFn`, `UnsupportedLauncherError`). Followed by card 03.3.2.3 (`5b8bca8a`,
replays the launcher's 72 recorded seam cases) and card 03.3.4.1 (`a6dd5cdb`, the milestone's map check).

- Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design*, by line.
- Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`:
  `src/agent_manager/harness/launcher.py` l. 183-434 (`BWRAP_PREFIX` l. 183, `UNSHARE_PREFIX` l. 205, `_PREFIXES`
  l. 219, `_UNKNOWN_REASON`/`_SEAM_REASON` l. 225-231, `wrap_argv` l. 234, `run_bwrap` l. 254, `run_unshare` l. 278,
  `LAUNCHERS` l. 296, `get_launcher` l. 311, `ProbeRunner` l. 328, `PROBE_TIMEOUT` l. 331, `_PROBEABLE` l. 334, `_probe_cache` l. 336,
  `default_probe_runner` l. 340, `probe` l. 359, `clear_probe_cache` l. 387, `IsolationRequest` l. 392,
  `ISOLATION_NONE_WARNING` l. 395, `Isolation` l. 401, `resolve_isolation` l. 408-434), and `tests/harness/test_launcher.py`
  l. 293-345 and l. 425-880. The card's "lines 225 to 434" begin at `_UNKNOWN_REASON`; the three prefix names
  above l. 225 come here too, as card 03.3.2.1 decided (its spec, B1; `test_launcher.md`, `## Where each name went`).
  Read, never edited, imported or installed.

## Intent

The engine picks, once per run, how a harness process is contained, and then gets the launcher for that mode:

1. **wrap**: the argv that runs a command under a mode is the mode's fixed prefix followed by the command, word for
   word, never a shell string (`direct` adds nothing; `bwrap` and `unshare` add their forms; `container` is a named
   seam that refuses; any other name is unknown);
2. **the isolating launchers**: `bwrap` and `unshare` run the wrapped argv through card 03.3.2.1's direct launcher,
   with every argument and the spawn hook passed on, so everything the direct launcher guarantees carries over;
3. **the choice of launcher**: a mode name gives its launcher, or `UnsupportedLauncherError` before anything runs;
4. **the probe**: whether this host can start `bwrap` or `unshare`, asked by running `<prefix> true` once, the
   answer (a failure too) remembered for the life of the object that asked;
5. **the resolution**: an isolation request (`auto`, `bwrap`, `unshare`, `none`) becomes the launcher mode the run
   uses and an optional warning, or a refusal when an explicitly named mode cannot start.

Behaviour is `am`'s, unchanged (design §6 l. 161-162). The layout changes, forced by the profile (Placement). The
setting `run.isolation` is not read here: `resolve_isolation` is handed the request (card; milestone 5 reads the
setting, design §5 l. 103-106).

## Inherited constraints

| Constraint | Source |
|---|---|
| `harness` is the only place a harness process is started; it probes for bwrap and unshare | design §6 l. 128-129, l. 145; card |
| Pure code to `domain/` or `application/logic/`; code that touches the outside to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller | design §6 l. 138-140; card |
| A split may move code, never change what it does | design §6 l. 161-162; card |
| The engine speaks as `unlit` where a person sees text (this range's messages name no `am`, `brd` or `AM_`: nothing renames) | design §5 l. 112-116; card |
| Tests reshaped into this repository's tiers, each in its tier's shape; no private names; nothing exempt; no new tier | design §7 l. 177-181; card |
| The test map: every `am` test against the `unlit` test that proves it, or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| Recordings are frozen; nothing under `tests/scenario/` is edited; the launcher's seam recordings are replayed by card 03.3.2.3 | design §7 l. 192-199; card; `CLAUDE.md` |
| `uv run pytest -q` runs unit, integration, acceptance, git; scenarios are a CI job; soak is opt-in | design §7 l. 201-204; `CLAUDE.md` |
| A port lands in the card whose own code first uses it; this card adds one port, `ProbeRunner`, used by its own service | card |
| No test asserts on the wall clock; a deadline wait is only `wait_until` of `tests/modules/runstore/wait.py` | card; `tests/architecture/test_no_wall_clock.py` |
| No `#` comments in `unlit/` or `tests/`; contract-only docstrings; nothing loosened | card; `CLAUDE.md` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, green at the end of every task | card; `CLAUDE.md` |

## Placement

Every path was checked with `uv run xarch where`. A throwaway probe of exactly this layout (every file below, as
skeletons, each reached by a skeleton test) left `uv run xarch check --strict` with **no violations** and
`uv run pytest -q` green (7428 passed); it was then removed. Run `xarch where` again before creating each file. What
the probe and the profile rule out, and so why the layout is what it is:

- **`adapters/` may not import `application/logic/`** (adapters may import their own `adapters/`, `application/ports/`,
  `domain/`, `kernel/`, `infra/`, any `contract/`). The isolating launchers and the probe both need the prefixes and
  the refusals, so those live in `domain/`, on a value (`LauncherForm`), which every part may reach. `wrap_argv`
  stays a pure function in `application/logic/`, kept with `am`'s order of checks, and its caller is the service.
- **`domain/` holds classes, never a public top-level function** (`holds`): the rule of a mode is a frozen value with a
  named constructor, `LauncherForm.of(mode)`, and a method, `wrap(argv)`.
- **`application/logic/` may not call a callable it is handed** (`no-callbacks`), and the probe must stay lazy (`auto`
  never probes `unshare` once `bwrap` works). So `resolve_isolation` cannot be a pure function over a probe callable:
  it is a service over a port, `ProbeRunner`, which is exactly `am`'s injection point (`runner: ProbeRunner`).
- **Only `bootstrap/` builds an adapter class** (`built-by`): the probe refused `Launchers` building its own
  `IsolatingLauncher`s, so `Launchers` takes them as constructor arguments.
- **`adapters/` hold classes and import from `infra/`** (`holds`, `must-import`): `default_probe_runner`'s
  `subprocess.run` goes into `infra/`'s `ChildProcesses` as a method; the adapter `SubprocessProbeRunner` translates
  its timeout into the module's error.
- A method of an adapter whose body is the one call `self._direct.run_direct(self._form.wrap(argv), ...)` was **not**
  reported by `pass-through` in the probe.

| File | Part / tier | Holds |
|---|---|---|
| `unlit/modules/harness/domain/published.py` (new) | `domain/` | `LauncherMode`, `IsolationRequest`, `ISOLATION_NONE_WARNING`, `Isolation` (B1) |
| `unlit/modules/harness/domain/launcher_form.py` (new) | `domain/` | `BWRAP_PREFIX`, `UNSHARE_PREFIX`, `SEAM_REASON`, `UNKNOWN_REASON`, `class LauncherForm` (B2) |
| `unlit/modules/harness/domain/errors.py` | `domain/` | gains `ProbeTimedOutError` (B6) |
| `unlit/modules/harness/application/logic/wrap_argv.py` (new) | `application/logic/` | `wrap_argv(mode, argv)` (B3) |
| `unlit/modules/harness/application/ports/probe_runner.py` (new) | `application/ports/` | `class ProbeRunner(Protocol)`, a read port (B7) |
| `unlit/modules/harness/application/services/isolation_service.py` (new) | `application/services/` | `class IsolationService`: `probe`, `resolve` (B8, B9) |
| `unlit/modules/harness/application/controller.py` | controller | gains `isolation: IsolationService` and `resolve_isolation` (B10) |
| `unlit/modules/harness/contract/commands.py`, `results.py`, `__init__.py` | `contract/` | `ResolveIsolation`; `IsolationResolved`, `IsolationUnavailable`, `ResolveIsolationResult`; re-exports of `published.py` (B10) |
| `unlit/infra/child_processes.py` | `infra/` | gains `ChildProcesses.run_silently` (B11) |
| `unlit/modules/harness/adapters/subprocess_probe_runner.py` (new) | `adapters/` | `PROBE_TIMEOUT`, `class SubprocessProbeRunner` (B11) |
| `unlit/modules/harness/adapters/isolating_launcher.py` (new) | `adapters/` | `class IsolatingLauncher` (B4) |
| `unlit/modules/harness/adapters/launchers.py` (new) | `adapters/` | `class Launchers` (B5) |
| `tests/fakes/fake_probe_runner.py` (new) | fake | `FakeProbeRunner` (B7) |
| `tests/modules/harness/application/helpers.py` | integration helper | `controller(log=None, clock=None, runner=None)` builds both services |
| tests: see Tests | unit, integration | |
| `docs/project/engine-test-map/test_launcher.md`, `README.md` | doc | B13 |

Why these places, beyond the forced moves above:

- `LauncherMode` and `Isolation` are values the module hands out as they are (milestone 5 records the mode on the run
  and prints the warning): `domain/published.py`, re-exported by `contract/`.
- `LauncherMode` is a `harness` Literal with the same four members as `runs`' `Launcher`
  (`unlit/modules/runs/domain/models.py:32`). `harness`'s `domain/` may not import `runs`, and `runs`' `domain/` may not
  import `harness`'s `contract/`; the two are kept equal by a test (T14), as `am`'s
  `test_every_launcher_literal_member_is_accounted_for` keeps `LAUNCHERS` equal to `models.Launcher`. Flagged.
- The probe cache is state: it lives on the `IsolationService` instance, not in a module global. `bootstrap/` builds
  one service per process, so production keeps `am`'s "once per process"; a new instance is `am`'s
  `clear_probe_cache()`, which is not brought over. Not a deviation: no caller can tell the difference.
- Real-tool tests (card: "marked by the tier machinery this repository already has"): **no test of this card runs
  `bwrap` or `unshare`.** Every `am` test of this range injects a runner or uses `sys.executable` children; so do these.
  The repository has no marker and no skip (`testing.skips`; `pyproject.toml` has only `norecursedirs`): a test's tier
  is its folder. Running the real tools is card 03.3.2.3's: its recorded cases `bwrap_exit_zero_captures_stdout`,
  `unshare_exit_zero_captures_stdout`, `bwrap_timeout_kills_the_tree` and `unshare_timeout_kills_the_tree` (in
  `tests/scenario/recordings/seams/launcher.json`, read only) need the tools, and that card's `Not replayed` section is
  where a host without them is written down, never a silent skip. Flagged.

## Behaviour

### B1. `domain/published.py`

- `LauncherMode = Literal["direct", "bwrap", "unshare", "container"]`.
- `IsolationRequest = Literal["auto", "bwrap", "unshare", "none"]`.
- `ISOLATION_NONE_WARNING = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"`,
  verbatim `am` l. 395-397.
- `@dataclass(frozen=True) class Isolation`: `mode: LauncherMode`, `warning: str | None`, in that order, positional;
  equal by value. Docstring: the launcher mode a run uses and the warning to show, if any.

### B2. `domain/launcher_form.py`

- `BWRAP_PREFIX = ("bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--unshare-pid",
  "--die-with-parent", "--new-session")` and `UNSHARE_PREFIX = ("unshare", "--user", "--map-root-user", "--pid",
  "--fork", "--mount-proc")`, `tuple[str, ...]`, verbatim `am` l. 183-216. Docstrings state the contract only (bwrap:
  the whole filesystem bound read-write, only the PID namespace new, the namespace dies with the process the launcher
  started; unshare: a user namespace mapping the caller to root, which lets an unprivileged user make the PID
  namespace). No design references, no `am`.
- `SEAM_REASON = "is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare"` and
  `UNKNOWN_REASON = "not a launcher mode; the modes are direct, bwrap, unshare and container"`, verbatim `am`
  l. 225-231, public (a second file reads them; `private-imports` forbids `_` names across files).
- `@dataclass(frozen=True) class LauncherForm`, one field `prefix: tuple[str, ...]`:
  - `LauncherForm.of(mode: str) -> LauncherForm`: `direct` → `()`, `bwrap` → `BWRAP_PREFIX`, `unshare` →
    `UNSHARE_PREFIX`; `container` → `UnsupportedLauncherError("container", reason=SEAM_REASON)`; anything else →
    `UnsupportedLauncherError(mode, reason=UNKNOWN_REASON)`.
  - `wrap(argv: list[str]) -> list[str]`: empty `argv` → `ValueError("launcher argv is empty: there is no program to
    run")`; otherwise a **new** list `[*prefix, *argv]`; `argv` is not changed; every element passes through as it is
    (no quoting, joining or splitting; an empty string stays an element).

### B3. `application/logic/wrap_argv.py`: `wrap_argv(mode: str, argv: list[str]) -> list[str]`

`am`'s `wrap_argv` (l. 234-251), checks in `am`'s order: empty `argv` first (the `ValueError` of B2, whatever the
mode, `container` and unknown names included), then the mode (B2's two refusals), then `LauncherForm.of(mode).wrap(argv)`.
Spawns nothing.

`am`'s third parameter `cwd` is **not** brought over: `am` accepts it and never reads it (l. 239-242). The answer for
every input is `am`'s; only the call drops an argument nobody reads. Flagged; the map notes it.

### B4. `adapters/isolating_launcher.py`: `IsolatingLauncher(direct: DirectLauncher, form: LauncherForm)`

`run(argv: list[str], *, cwd: Path, timeout: float, stdout_path: Path, on_spawn: Callable[[subprocess.Popen[bytes]],
None] | None = None) -> Outcome` (`am`'s `run_bwrap`/`run_unshare`, l. 254-293):

1. `form.wrap(argv)` first: an empty `argv` raises B2's `ValueError` and the direct launcher is never called (once
   wrapped the list is never empty, so `run_direct`'s own check would no longer see it).
2. Then `direct.run_direct(<wrapped>, cwd=cwd, timeout=timeout, stdout_path=stdout_path, on_spawn=on_spawn)`, every
   argument as given, and its answer returned unchanged: `Outcome.argv` is the **wrapped** argv. No probe: a missing
   `bwrap` is the direct launcher's `FileNotFoundError`.

`run` satisfies `LauncherFn`; `on_spawn` is keyword-only and defaults to `None` (milestone 4's bridge passes it).

### B5. `adapters/launchers.py`: `Launchers(direct: DirectLauncher, bwrap: IsolatingLauncher, unshare: IsolatingLauncher)`

`am`'s `LAUNCHERS` and `get_launcher` (l. 296-325). `get(kind: str) -> LauncherFn`:

- `"direct"` → `direct.run_direct`; `"bwrap"` → `bwrap.run`; `"unshare"` → `unshare.run` (each equal, `==`, to the
  bound method of the object given; asking twice gives equal answers);
- `"container"` → `UnsupportedLauncherError("container", reason=SEAM_REASON)`: named, known, not built;
- anything else → `UnsupportedLauncherError(kind, reason=UNKNOWN_REASON)`.

Never probes. `Launchers` does not check that the `bwrap` it is given was built with `BWRAP_PREFIX`: wiring is
`bootstrap/`'s (milestone 4/5). `am`'s `LAUNCHERS` dict is not exposed: its content is what `get` answers for the four
modes (T14).

### B6. `ProbeTimedOutError` (in `domain/errors.py`)

`class ProbeTimedOutError(TimeoutError)`, `__init__(self, seconds: float)`; `.seconds`; `str(error) == f"probe timed
out after {seconds:g}s"`. Raised by `SubprocessProbeRunner` (B11), caught by `IsolationService.probe` (B8).
Docstring: a probe did not end within `seconds`.

### B7. The port `ProbeRunner` and its fake

```python
class ProbeRunner(Protocol):
    def run(self, argv: list[str]) -> int:
        """The exit code of `argv`, negative when a signal ended it. Raises `OSError` when it cannot start and
        `ProbeTimedOutError` when it does not end in time."""
```

A read port (it returns a value), so `tests/fakes/fake_probe_runner.py` holds `FakeProbeRunner(answers: dict[str, int |
BaseException] | None = None, *, mutates: bool = False)`: `run(argv)` appends `list(argv)` to `calls`, then, when
`mutates`, appends `"--extra"` to the `argv` it was handed, then answers `answers[argv[0]]` (keyed by the probe's
first word, `bwrap` or `unshare`), raising it when it is an exception. A key it does not hold raises `KeyError`: a
probe nobody expected fails the test. `answers` is a public attribute a test may change between two calls.

### B8. `IsolationService(runner: ProbeRunner)`: `probe(mode: str) -> str | None`

`am`'s `probe` (l. 359-384). `None` when this host can start `mode`, else a one-line reason:

1. `mode` not `bwrap` or `unshare` → `ValueError(f"only bwrap and unshare can be probed, not {mode!r}")`; nothing
   runs.
2. An answer this instance already holds for `mode`, a failure included, is returned; nothing runs.
3. `argv = wrap_argv(mode, ["true"])`; `shown = " ".join(argv)`, computed **before** the runner is called, so a runner
   that changes the list it is handed does not change the reason.
4. `runner.run(argv)`: `0` → `None`; any other code `c`, negative included → `f"{shown} exited {c}"`;
   `ProbeTimedOutError e` → `f"{shown} timed out after {e.seconds:g}s"`; any other `OSError e` →
   `f"{shown} could not start: {e}"`. `ProbeTimedOutError` is an `OSError` (through `TimeoutError`), so it is caught
   **first**.
5. The reason is remembered for `mode` and returned.
6. Any other exception (a bug in the runner, not a host without the tool) propagates and **nothing is remembered**:
   the next call runs the probe again.

### B9. `IsolationService.resolve(requested: str) -> Isolation`

`am`'s `resolve_isolation` (l. 408-434):

- `"none"` → `Isolation("direct", None)`; probes nothing.
- `"bwrap"` or `"unshare"` → probes only that mode; a reason → `IsolationUnavailableError(requested, reason)`; never
  falls back; else `Isolation(requested, None)`.
- `"auto"` → `bwrap` works → `Isolation("bwrap", None)`, `unshare` never probed; else `unshare` works →
  `Isolation("unshare", None)` (still isolated: no warning); else `Isolation("direct", ISOLATION_NONE_WARNING)`.
- anything else (`"direct"`, `"container"`, `""`, `"AUTO"`) → `ValueError(f"isolation must be auto, bwrap, unshare or
  none, got {requested!r}")`; probes nothing.
- Every probe goes through `probe` (B8), so a second `resolve` on the same instance runs no probe already answered.

### B10. Through the controller

- `ResolveIsolation(requested: str)` (`contract/commands.py`, frozen dataclass; docstring: resolve the isolation
  request `requested` into the launcher mode this host can run).
- `IsolationResolved(isolation: Isolation)` and `IsolationUnavailable(mode: str, detail: str)` (`contract/results.py`,
  frozen dataclasses); `ResolveIsolationResult = IsolationResolved | IsolationUnavailable`.
- `contract/__init__.py` re-exports these and `Isolation`, `IsolationRequest`, `LauncherMode`,
  `ISOLATION_NONE_WARNING`, beside what it already exports.
- `HarnessController(limits: LimitService, isolation: IsolationService)`; `resolve_isolation(command) ->
  ResolveIsolationResult`: `IsolationResolved(service.resolve(command.requested))`; an `IsolationUnavailableError e` →
  `IsolationUnavailable(e.mode, e.detail)`. Only that error becomes a result: the unknown-request `ValueError` and a
  runner's bug propagate, as in `am` (a request is validated where it is read, `run.isolation` being `OneOf
  auto|bwrap|unshare|none`, `unlit/modules/profile/domain/settings.py:110`). Flagged.
- `read_limit` is unchanged; no `bootstrap/` wiring exists for `HarnessController` today and none is added.

### B11. The production probe runner

- `ChildProcesses.run_silently(argv: list[str], *, timeout: float) -> int` (`infra/`), verbatim `am`'s
  `default_probe_runner` body (l. 348-357): `subprocess.run(argv, stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL,
  cwd="/", start_new_session=True, timeout=timeout, check=False).returncode`. `cwd="/"` so the probe does not depend
  on the caller's cwd still existing; its own session, like every child of `ChildProcesses`. `OSError` and
  `subprocess.TimeoutExpired` propagate (`subprocess.run` kills the child on a timeout).
- `PROBE_TIMEOUT = 10.0` (`adapters/subprocess_probe_runner.py`, public, documented: seconds a probe gets).
- `SubprocessProbeRunner(processes: ChildProcesses, timeout: float = PROBE_TIMEOUT)` implements `ProbeRunner`:
  `run(argv)` → `processes.run_silently(argv, timeout=timeout)`; `subprocess.TimeoutExpired` →
  `ProbeTimedOutError(timeout)` raised from it; `OSError` (a missing binary: `FileNotFoundError`) propagates.

### B12. Deviations

None. Weighed and kept as `am`: the unknown-request `ValueError` raised, not a result; `inf`/`nan` never reach a
probe (the timeout is a constant); the `probe` guard kept though no caller of the controller reaches it (Finding 2).
Layout changes noted in the map only: `cwd` dropped from `wrap_argv`, the cache per instance, `clear_probe_cache` and
`LAUNCHERS` not brought over, the timeout injected into the production runner. If the implementer finds an obvious,
fixable defect, it is fixed and gets a section in `docs/project/engine-deviations.md` (the `am` behaviour, the `unlit`
behaviour, the `am` test or recording it differs from, the commit, a line that milestone 5's replay must expect it).

### B13. The test map and the README

`docs/project/engine-test-map/test_launcher.md`:

- `Source:` line: cards `6d5a7649` and `1d1405df`; drop "card 03.3.2.2 replaces the rows marked for it".
- Abbreviations line gains `W`, `I`, `G`, `S`, `R`, `P` (Tests section) beside `L`, `F`, `E`.
- `## Where each name went`: the `BWRAP_PREFIX`, `UNSHARE_PREFIX`, `_PREFIXES` row becomes `domain/launcher_form.py`
  (`_PREFIXES` → `LauncherForm.of`); new rows: `_UNKNOWN_REASON`, `_SEAM_REASON` → `UNKNOWN_REASON`, `SEAM_REASON`
  (public: two files read them); `wrap_argv(mode, argv, cwd)` → `wrap_argv(mode, argv)` (`cwd` was never read);
  `run_bwrap`, `run_unshare` → `IsolatingLauncher(direct, LauncherForm.of(mode)).run`; `LAUNCHERS`, `get_launcher` →
  `Launchers(direct, bwrap, unshare).get` (`LAUNCHERS` itself not exposed); `ProbeRunner` → the port
  `application/ports/probe_runner.py`; `PROBE_TIMEOUT`, `default_probe_runner` → `PROBE_TIMEOUT`,
  `SubprocessProbeRunner` over `ChildProcesses.run_silently`; `_PROBEABLE`, `_probe_cache`, `probe` →
  `IsolationService.probe`, the cache per instance; `clear_probe_cache` → none (a new `IsolationService` starts empty);
  `IsolationRequest`, `ISOLATION_NONE_WARNING`, `Isolation` → `domain/published.py`, re-exported by `contract/`;
  `resolve_isolation` → `IsolationService.resolve`, reached through `HarnessController.resolve_isolation`;
  `tests/harness/test_launcher.py`'s `BWRAP_FORM`, `UNSHARE_FORM`, `BWRAP_PROBE`, `UNSHARE_PROBE` → module constants of
  the tests that use them, written out by hand; `_Runner` → `FakeProbeRunner`; `_recording_run_direct` → the stub
  `ChildProcesses` of `I` and `G`; `_fresh_probe_cache` → none (each test builds its own service).
- `## Tests`: the 42 rows marked `card 03.3.2.2` are replaced by the verdicts of the Tests section below; the other 19
  rows and the 4 `added` rows of card 6d5a7649 stay; this card's `added` rows follow them.
- `## Findings`: Finding 1 stays; add Finding 2 (Tests section, "Findings").
- `## Added`: the sentence counts every `added` row.

`docs/project/engine-test-map/README.md`:

- `## Milestone 3: the files mapped`: the `test_launcher.md` row's card column becomes `` `6d5a7649`, `1d1405df` ``, and
  Tests 61, Mapped 58, Left 3, Added 4 + this card's added rows; the total row follows.
- `## Milestone 3: findings`: a `test_launcher.md` entry for Finding 2, in the short form with its link.
- `## Not yet brought over`: owner 3's source row drops "`harness/launcher.py` from `BWRAP_PREFIX` (l. 183) on"; owner
  3's test row drops `tests/harness/test_launcher.py`; the "Milestone 3 brought over" line says `harness/launcher.py`
  in full but the alias `_kill_tree` and `clear_probe_cache`.

## Tests

No test imports a private name, asserts on the wall clock, waits on a deadline, runs `bwrap` or `unshare`, or is
skipped or marked. Expected forms are written out by hand in each test file (`am`'s reason: comparing against
`BWRAP_PREFIX` would pass whatever it says): `BWRAP_FORM`, `UNSHARE_FORM`, and `BWRAP_PROBE = [*BWRAP_FORM, "true"]`,
`UNSHARE_PROBE = [*UNSHARE_FORM, "true"]`.

Files and tiers (each checked with `xarch where`):

| Key | File | Tier | Why this tier |
|---|---|---|---|
| `W` | `tests/modules/harness/application/logic/test_wrap_argv.py` | unit | a pure rule of `application/logic/` (and through it `LauncherForm`) |
| `P` | `tests/modules/harness/domain/test_published.py` | unit | the values of `domain/published.py` (no unit test would reach the file otherwise: `dead-code`) |
| `E` | `tests/modules/harness/domain/test_errors.py` (existing) | unit | an error's fields and message |
| `I` | `tests/modules/harness/adapters/test_isolating_launcher.py` | unit | an adapter's translation over a stub of its `infra/` client: a real `DirectLauncher` over a test-local `StubChildProcesses` (`start` records `(argv, cwd, stdout_path)` and returns a `StubProcess`; `wait` records the timeout and returns `0`; `kill_tree` records); `cwd` is `tmp_path`; the clock is a ticks helper |
| `G` | `tests/modules/harness/adapters/test_launchers.py` | unit | the same stub; `Launchers` built in the test from a `DirectLauncher` and two `IsolatingLauncher`s |
| `S` | `tests/modules/harness/adapters/test_subprocess_probe_runner.py` | unit | `SubprocessProbeRunner` over a real `ChildProcesses`, `sys.executable -c` children: the precedent of `L` (`test_direct_launcher.py`), card 03.3.2.1's spec, Placement |
| `R` | `tests/modules/harness/application/test_resolve_isolation.py` | integration | one use case through the real controller, `FakeProbeRunner` for the port; a `given/when/then` table whose rows cover both variants of `ResolveIsolationResult` (`scenario-coverage`), plus standalone tests for what the `Result` cannot say (which probes ran) |

`StubChildProcesses` and the ticks helper are local to each of `I` and `G` (a test imports no other test file).

### The tests

| # | Test | File | Proves | `am` row(s), verdict |
|---|---|---|---|---|
| T1 | table `test_wrap_argv`: `bwrap` + `["claude","-p","hi"]` → `[*BWRAP_FORM, "claude","-p","hi"]`; `unshare` → `[*UNSHARE_FORM, ...]`; `direct` → equal to the input | `W` | B2, B3 | `:450`, `:455` reshaped; `:488` reshaped (the whole list is compared: no `cwd`, no `--chdir`; the `cwd` parameter is not brought over) |
| T2 | `direct`: equal **and** `is not` the input | `W` | B2 | `:462` moved |
| T3 | per mode `direct`/`bwrap`/`unshare`: the input list unchanged after the call | `W` | B2 | `:470` moved |
| T4 | per mode: `["claude","-p","--weird value","it's \"quoted\"",""]` passes through one for one after the prefix | `W` | B2 | `:480` moved |
| T5 | table of refusals: `[]` for `direct`, `bwrap`, `unshare`, `container`, `docker` → `ValueError`, whole message; `container` + `["claude"]` → `UnsupportedLauncherError`, `.kind == "container"`, `.reason == SEAM_REASON` text written out, message names `direct`, `bwrap`, `unshare`; `docker` → `.kind == "docker"`, the unknown reason, message names all four | `W` | B3 order, B2 | `:498` reshaped (rows `container`, `docker` added: empty is checked first), `:505`, `:514` reshaped |
| T6 | `isinstance(ISOLATION_NONE_WARNING, str)` and its whole text; `Isolation("direct", None) == Isolation("direct", None)`; assigning `.mode` raises `FrozenInstanceError`; `get_args(LauncherMode)` is the four modes; `get_args(IsolationRequest)` is the four requests | `P` | B1 | added |
| T7 | `ProbeTimedOutError(10.0)`: `.seconds == 10.0`, `str() == "probe timed out after 10s"`, an instance of `TimeoutError` and so of `OSError` | `E` | B6 | added |
| T8 | per `(form, prefix)` of bwrap/unshare: `IsolatingLauncher(direct, LauncherForm.of(mode)).run(["claude","-p","hi"], cwd=tmp_path, timeout=12.5, stdout_path=log, on_spawn=hook)`: the stub's `start` got `([*FORM, "claude","-p","hi"], tmp_path, log)`, `wait` got `12.5`, `hook` was called once with the stub's process, and the `Outcome` has `exit_code == 0`, `stdout_path == log` | `I` | B4.2 | `:549` reshaped (a stub of `infra/` in place of a monkeypatched `run_direct`) |
| T9 | per mode: `outcome.argv == [*FORM, *argv]` | `I` | B4.2 | `:585` moved |
| T10 | per mode: `inspect.signature(launcher.run)`: `on_spawn` keyword-only, default `None`; binding `(argv, cwd=, timeout=, stdout_path=)` succeeds (`LauncherFn`'s shape) | `I` | B4 | `:597` reshaped (`am` asks `dispatch._spawn_kwargs`, milestone 4; the parameter it looks for is proved here) |
| T11 | per mode: `run([], ...)` → `ValueError` "argv is empty"; the stub's `start` was never called and the ticks never read | `I` | B4.1 | `:620` moved |
| T12 | `get("direct") == direct.run_direct`, `get("bwrap") == bwrap.run`, `get("unshare") == unshare.run`; `get("direct")` called through `LauncherFn`'s keyword shape returns the stub's `Outcome` with `exit_code == 0` | `G` | B5 | `:293` reshaped (stub, not a real child), `:604` moved |
| T13 | table: `container` → `UnsupportedLauncherError`, `.kind`, message names `direct`, `bwrap`, `unshare`; `docker` → same type, message names all four | `G` | B5 | `:309`, `:322` reshaped |
| T14 | the four modes agree: `set(get_args(runs.contract.Launcher)) == set(get_args(harness.contract.LauncherMode))`; for each: `direct`/`bwrap`/`unshare` answer (no raise), `container` raises with `SEAM_REASON` (never the unknown reason) | `G` (adapters' tests may import any `contract/`) | B1, B5 | `:333` reshaped, `:610` reshaped (`LAUNCHERS` is not exposed; what it mapped is what `get` answers) |
| T15 | `SubprocessProbeRunner(ChildProcesses()).run([python, "-c", "raise SystemExit(3)"]) == 3` | `S` | B11 | `:744` moved |
| T16 | `run([str(tmp_path / "no-such-bwrap"), "true"])` → `FileNotFoundError` | `S` | B11 | `:750` moved |
| T17 | a child exiting `0` only when `os.getcwd() == "/"` and `sys.stdin.read() == ""`, else `4`: `run(...) == 0` | `S` | B11 | `:848` moved |
| T18 | `SubprocessProbeRunner(ChildProcesses(), timeout=0.1)` on a child that sleeps 30: `ProbeTimedOutError` with `.seconds == 0.1`; no clock read | `S` | B11 | `:858` reshaped (timeout injected, not monkeypatched; `TimeoutExpired` becomes the module's error; the `< 10.0` wall-clock budget is gone) |
| T19 | a child exiting `0` only when `os.getsid(0) == os.getpid()`, else `5`: `run(...) == 0` | `S` | B11 | `:870` moved |
| T20 | `PROBE_TIMEOUT == 10.0` and `inspect.signature(SubprocessProbeRunner).parameters["timeout"].default == PROBE_TIMEOUT` | `S` | B11 | added |
| T21 | table `test_resolve_isolation` (given = the fake's answers, when = `ResolveIsolation(...)`, then = the result), rows with ids: `auto`, bwrap `0` → `IsolationResolved(Isolation("bwrap", None))`; `auto`, bwrap `1`, unshare `0` → `Isolation("unshare", None)`; `auto`, bwrap `1`, unshare `FileNotFoundError(2, "No such file or directory", "unshare")` → `Isolation("direct", ISOLATION_NONE_WARNING)`; `none`, `{}` → `Isolation("direct", None)`; `bwrap`, bwrap `0` → `Isolation("bwrap", None)`; `unshare`, `{bwrap: 0, unshare: 0}` → `Isolation("unshare", None)`; `bwrap`, bwrap `1` → `IsolationUnavailable("bwrap", f"{BWRAP_PROBE joined} exited 1")`; `unshare`, unshare `1` → `IsolationUnavailable("unshare", "... exited 1")`; `bwrap`, `FileNotFoundError(2, "No such file or directory", "bwrap")` → detail `"<probe> could not start: [Errno 2] No such file or directory: 'bwrap'"`; `PermissionError(13, "Permission denied", "bwrap")` → `"... could not start: [Errno 13] Permission denied: 'bwrap'"`; `ProbeTimedOutError(10.0)` → `"... timed out after 10s"`; `unshare`, `-9` → `"<unshare probe> exited -9"` | `R` | B8, B9, B10 | `:667`, `:673`, `:686`, `:692`, `:755`, `:763`, `:772`, `:782`, `:794`, `:805`, `:830` reshaped (rows of a table through the controller; the reason is read as `IsolationUnavailable.detail`, whole) |
| T22 | which probes ran (`runner.calls`), standalone, a sentence each: `auto` with bwrap `0` probes `[BWRAP_PROBE]` only; `auto` falling back probes `[BWRAP_PROBE, UNSHARE_PROBE]`; `none` probes nothing; explicit `bwrap`/`unshare` that fails probes only itself (`[BWRAP_PROBE]` / `[UNSHARE_PROBE]`, never the other); explicit `unshare` that works probes `[UNSHARE_PROBE]` | `R` | B9 | the "probes" halves of `:667`, `:755`, `:763`, `:782`, `:794`, `:805` |
| T23 | resolving `auto` twice on one controller (bwrap `1`, unshare `1`): `runner.calls == [BWRAP_PROBE, UNSHARE_PROBE]` and both results equal | `R` | B8.2 | `:823` moved |
| T24 | a cached failure: `bwrap` with bwrap `1` → unavailable; `runner.answers["bwrap"] = 0`; `bwrap` again → the same `IsolationUnavailable`, `len(runner.calls) == 1`; a **new** controller over a runner answering `0` → `IsolationResolved` | `R` | B8.2 | `:707` reshaped (a new service is `clear_probe_cache`; "a different runner does not reopen the question" becomes "one service asks once") |
| T25 | a runner bug: bwrap `RuntimeError("runner bug")` → `pytest.raises(RuntimeError, match="runner bug")`; then `answers["bwrap"] = 0` → `IsolationResolved(Isolation("bwrap", None))` (nothing was remembered) | `R` | B8.6 | `:699` moved |
| T26 | `FakeProbeRunner({"bwrap": 1}, mutates=True)`: the detail is exactly `f"{' '.join(BWRAP_PROBE)} exited 1"` | `R` | B8.3 | `:837` moved |
| T27 | requests `"direct"`, `"container"`, `""`, `"AUTO"` → `pytest.raises(ValueError)`, the message names `auto`, `bwrap`, `unshare`, `none`; `runner.calls == []` | `R` | B9, B10 | `:814` moved |

Rows left (`left`, with the reason in the note):

- `:725` `test_only_the_isolating_modes_can_be_probed`: no caller of the controller can reach `probe` with another
  mode (`resolve` probes only `bwrap` and `unshare`); the guard stays (B8.1). Finding 2.
- `:732` `test_probe_without_a_runner_uses_the_default_runner`: `unlit` has no default runner; the runner is a
  constructor argument of `IsolationService`, and the production runner is proved by T15-T20.

So of the 42 rows: 40 mapped, 2 left. Added: T6, T7, T20 (the plan may split T6 into one test per value; each is an
`added` row). The plan fixes the test names; the map names them as `W::...`, `R::test_resolve_isolation[<id>]`, etc.

### Findings (for `test_launcher.md`)

2. `IsolationService.probe` refuses a mode other than `bwrap` or `unshare` (`ValueError`, nothing runs), as `am`'s
   `probe` does; no integration test can reach it, since the controller only resolves requests and `resolve` probes
   only those two modes. Closed by card `5b8bca8a`, which replays the recorded cases `probe_refuses_direct`,
   `probe_refuses_container` and `probe_refuses_docker`.

## Error paths, summarised

| Input | Answer |
|---|---|
| `wrap_argv` / `IsolatingLauncher.run` with an empty argv | `ValueError` "launcher argv is empty...", first; nothing started |
| `container` to `wrap_argv`, `LauncherForm.of`, `Launchers.get` | `UnsupportedLauncherError`, `SEAM_REASON` |
| an unknown mode there | `UnsupportedLauncherError`, `UNKNOWN_REASON` |
| `bwrap` binary missing at launch | the direct launcher's `FileNotFoundError` (no probe at launch) |
| probe exits non-zero or by a signal | reason `"<probe argv> exited <code>"`, remembered |
| probe cannot start (`OSError`) | reason `"<probe argv> could not start: <error>"`, remembered |
| probe hangs | `ProbeTimedOutError` → reason `"<probe argv> timed out after 10s"`, remembered |
| runner raises anything else | propagates; nothing remembered |
| `probe` of a mode other than bwrap/unshare | `ValueError`; nothing runs |
| explicit `bwrap`/`unshare` unavailable | `IsolationUnavailable(mode, detail)` through the controller; no fallback |
| `auto` with neither tool | `IsolationResolved(Isolation("direct", ISOLATION_NONE_WARNING))` |
| unknown request | `ValueError` propagates through the controller; nothing probed |

## Out of scope

- Reading `run.isolation` or the `--isolation` flag, recording the mode on the run, printing the warning, re-probing
  on resume: milestone 5 (card).
- Wiring `HarnessController`, `IsolationService`, `Launchers` in `bootstrap/`; dispatch choosing and calling a
  launcher, the bridge's `on_spawn`: milestone 4/5.
- Running real `bwrap` or `unshare`, and replaying the 72 seam cases of `tests/scenario/recordings/seams/launcher.json`:
  card 03.3.2.3 (`5b8bca8a`). Nothing under `tests/scenario/` is edited.
- Moving `runs`' `Launcher` Literal: it stays in `runs`; `harness` gets its own, kept equal by T14.
- `DirectLauncher`, `run_direct`, `kill_tree`, `LauncherFn`, `UnsupportedLauncherError`, `IsolationUnavailableError`:
  unchanged (card 03.3.2.1 and milestone 1).
- The argv guard, detach, locks: their own cards (03.3.3.x).

## Calls flagged for the maintainer

1. **`LauncherForm` in `domain/`, `wrap_argv` in `application/logic/`**: forced by adapters not importing logic and
   domain holding classes only. The prefixes and refusals are one value both sides reach.
2. **`resolve_isolation` is a service over a new read port `ProbeRunner`**, reached through
   `HarnessController.resolve_isolation`, with `FakeProbeRunner`: forced by `no-callbacks` and the lazy probe order.
   The unknown-request `ValueError` is not turned into a result.
3. **The probe cache is per `IsolationService` instance**; `clear_probe_cache` is not brought over.
4. **`harness` has its own `LauncherMode` Literal**, equal to `runs`' `Launcher` by test T14, since neither domain may
   import the other.
5. **`wrap_argv` drops `am`'s unused `cwd` parameter.**
6. **No test of this card runs `bwrap` or `unshare`**; the real-tool cases are card 03.3.2.3's replay, where a host
   without the tools is written down under `Not replayed`, not skipped.
7. **The hung-probe test injects a 0.1 s timeout** and asserts only the error, no elapsed time.

## Hand-off to the planner

Follow `writing-plans.md`. Suggested task cut (each leaves all three gates green; run `uv run xarch where` before each
new file):

1. **The values**: `domain/published.py` (T6), `domain/launcher_form.py`, `application/logic/wrap_argv.py` (T1-T5),
   `ProbeTimedOutError` (T7).
2. **The launchers**: `adapters/isolating_launcher.py`, `adapters/launchers.py` (T8-T14).
3. **The probe runner**: `ChildProcesses.run_silently`, `adapters/subprocess_probe_runner.py` (T15-T20).
4. **The resolution**: the port, `FakeProbeRunner`, `IsolationService`, the contract, the controller, `helpers.py`
   (T21-T27); `test_read_limit.py` keeps passing unchanged (it calls `controller(FakeLogTail(given))` and
   `controller(log, clock)`).
5. **The map**: `test_launcher.md` and the README (B13), with the three meta-tests of `tests/architecture/` green.

Global constraints for the plan's header: no `#` comments in `unlit/` or `tests/` (tool directives stay; `am`'s inline
comments are dropped); contract-only docstrings (no design sections, D-numbers, card ids or `am` history; the messages
of B2, B8, B9 and B11 are data and stay verbatim); absolute imports only; public functions and methods annotated; lines
at most 120 characters as in the existing harness files; adapter tests never call `.resolve()`, `.absolute()`,
`os.getcwd()` or `os.environ` in the test process (a `-c` child's own `os.getcwd()` is a string of child code); no
`time.sleep` or deadline loop in a test; every child that must outlive a timeout sleeps 30 s, so a broken kill fails
instead of hanging.

Review focus candidates for the plan: `ProbeTimedOutError` caught after `OSError` would turn a timeout into "could not
start" (B8.4 order; T21's timeout row); a runner bug cached as "unavailable" (T25); `shown` computed after the runner
ran (T26); the controller catching `ValueError` broadly and swallowing the unknown request (T27: `IsolationUnavailableError`
is a `ValueError` subclass, so catch it by name only); `Launchers.get` answering `container` with the unknown reason
instead of the seam (T13, T14); `wrap_argv` validating the mode before the empty argv (T5's `container`/`docker` rows).
