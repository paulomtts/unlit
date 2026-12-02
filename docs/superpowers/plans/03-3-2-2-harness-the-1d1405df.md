# 03.3.2.2 harness: the isolation modes, the probe and the choice of launcher — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s isolation modes (`wrap_argv`, the `bwrap`/`unshare` launchers, `get_launcher`), its probe and `resolve_isolation` into `unlit`'s `harness` module, behaviour unchanged, and finish the test map of `am`'s `tests/harness/test_launcher.py`.

**Architecture:** The prefixes and refusals are one frozen domain value, `LauncherForm` (`domain/launcher_form.py`); the published values (`LauncherMode`, `IsolationRequest`, `ISOLATION_NONE_WARNING`, `Isolation`) live in `domain/published.py`, re-exported by `contract/`. `wrap_argv` is a pure function in `application/logic/`. The isolating launchers and the mode lookup are adapter classes (`IsolatingLauncher`, `Launchers`) over card 03.3.2.1's `DirectLauncher`. The probe and the resolution are a service, `IsolationService`, over a new read port `ProbeRunner`; its production implementation `SubprocessProbeRunner` sits on a new `ChildProcesses.run_silently`. `HarnessController.resolve_isolation` turns `IsolationUnavailableError` into a result.

**Tech Stack:** Python 3.13 (`subprocess.run`, `dataclasses`, `typing.Literal`/`Protocol`/`get_args`, `inspect.signature`), pytest, ruff, `xarch` (`uv run xarch where`, `uv run xarch check --strict`).

**Spec:** `docs/superpowers/specs/03-3-2-2-harness-the-1d1405df.md` (reproduced in full below, before the tasks).

**Where this plan departs from the letter of the spec, and why** (each keeps the spec's intent):

1. **The contract re-exports of `domain/published.py` land in Task 1, not with the controller (Task 4).** T14 (Task 2) imports `LauncherMode` from `unlit.modules.harness.contract`, so the re-export must exist before Task 2.
2. **T5 is two tests, not one table:** `test_an_empty_argv_is_refused_first_whatever_the_mode` (`:498`, rows `direct`, `bwrap`, `unshare`, `container`, `docker`) and `test_a_mode_that_cannot_run_is_refused` (`:505`, `:514`, rows `container-is-a-seam`, `docker-is-unknown`): the two raise different types with different fields, and each `am` row maps to one of them. Every row the spec lists is there.
3. **T6 is split into three tests** (the spec allows it): three `added` rows, so this card adds 5 `added` rows (T6 ×3, T7, T20) and the map's Added becomes 4 + 5 = 9.
4. **T22's "explicit mode that works probes only itself" is parametrised over `bwrap` and `unshare`** (the spec names `unshare`); `am`'s `:667` also checks `runner.calls == [probe_argv]` for both.

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. `am`'s inline comments are dropped.
- Docstrings state the contract only: no design sections, D-numbers, card ids or `am` history. The messages of B2, B8, B9 and B11 are data and stay verbatim.
- Absolute imports only (`ruff.toml`, `TID252`). Public functions and methods in `unlit/` annotated with a return type (`ANN201`).
- `ruff` `PT` rules: `parametrize` names as one comma-separated string, values as a list, rows as `pytest.param(..., id=...)`; `pytest.raises(ValueError)` and `pytest.raises(OSError)` always carry `match=`; one simple statement inside a `pytest.raises` block. Lines at most 120 characters, as in the existing harness files (ruff allows 140).
- Adapter tests never call `.resolve()`, `.absolute()`, `os.getcwd()` or `os.environ` in the test process (a `-c` child's own `os.getcwd()` is a string of child code).
- No `time.sleep` or deadline loop in a test; no test asserts on the wall clock (`tests/architecture/test_no_wall_clock.py`); every child that must outlive a timeout sleeps 30 s.
- No test runs `bwrap` or `unshare`; no test imports a private name; nothing is skipped or marked; every `pytest.param` has an `id`.
- Nothing under `tests/scenario/` is edited; the `am` pin (`/home/mtts/Code/agent-manager-pin`) is read, never edited.
- `run.isolation` is not read; nothing is wired in `bootstrap/`.
- Gates at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Run `uv run xarch where <path>` before creating each new file.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. **`ProbeTimedOutError` caught after `OSError`** (it *is* an `OSError` through `TimeoutError`) would turn a hung probe into "could not start": a person sees the wrong reason. Pinned by T21's row `bwrap-times-out` (Task 4) and T18 (Task 3, the production runner raises `ProbeTimedOutError`, not `TimeoutExpired`).
2. **The controller catching `ValueError` broadly** (`IsolationUnavailableError` subclasses `ValueError`) would swallow an unknown request such as `"AUTO"` as "unavailable" instead of refusing it. Pinned by T27 (Task 4: `pytest.raises(ValueError)` through the controller, no probe ran).
3. **A runner bug cached as "unavailable"** would hide the bug and refuse `bwrap` for the rest of the process. Pinned by T25 (Task 4: after the bug, the same controller resolves `bwrap` once the runner answers `0`).
4. **`Launchers.get("container")` answering the unknown reason** (or `LauncherForm.of`/`wrap_argv` doing so) would tell an operator `container` is not a mode. Pinned by T5's `container-is-a-seam` (Task 1), T13 and T14 (Task 2).
5. **`wrap_argv` checking the mode before the empty argv** would give `UnsupportedLauncherError` for `container`/`docker` with `[]`; and an `IsolatingLauncher` calling `run_direct` before wrapping would start nothing but report the wrong error path. Pinned by T5's `empty-container`/`empty-docker` rows (Task 1) and T11 (Task 2: `start` never called, the clock never read).

---

## The spec

### 03.3.2.2 harness: the isolation modes, the probe and the choice of launcher — spec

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

#### Intent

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

#### Inherited constraints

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

#### Placement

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

#### Behaviour

##### B1. `domain/published.py`

- `LauncherMode = Literal["direct", "bwrap", "unshare", "container"]`.
- `IsolationRequest = Literal["auto", "bwrap", "unshare", "none"]`.
- `ISOLATION_NONE_WARNING = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"`,
  verbatim `am` l. 395-397.
- `@dataclass(frozen=True) class Isolation`: `mode: LauncherMode`, `warning: str | None`, in that order, positional;
  equal by value. Docstring: the launcher mode a run uses and the warning to show, if any.

##### B2. `domain/launcher_form.py`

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

##### B3. `application/logic/wrap_argv.py`: `wrap_argv(mode: str, argv: list[str]) -> list[str]`

`am`'s `wrap_argv` (l. 234-251), checks in `am`'s order: empty `argv` first (the `ValueError` of B2, whatever the
mode, `container` and unknown names included), then the mode (B2's two refusals), then `LauncherForm.of(mode).wrap(argv)`.
Spawns nothing.

`am`'s third parameter `cwd` is **not** brought over: `am` accepts it and never reads it (l. 239-242). The answer for
every input is `am`'s; only the call drops an argument nobody reads. Flagged; the map notes it.

##### B4. `adapters/isolating_launcher.py`: `IsolatingLauncher(direct: DirectLauncher, form: LauncherForm)`

`run(argv: list[str], *, cwd: Path, timeout: float, stdout_path: Path, on_spawn: Callable[[subprocess.Popen[bytes]],
None] | None = None) -> Outcome` (`am`'s `run_bwrap`/`run_unshare`, l. 254-293):

1. `form.wrap(argv)` first: an empty `argv` raises B2's `ValueError` and the direct launcher is never called (once
   wrapped the list is never empty, so `run_direct`'s own check would no longer see it).
2. Then `direct.run_direct(<wrapped>, cwd=cwd, timeout=timeout, stdout_path=stdout_path, on_spawn=on_spawn)`, every
   argument as given, and its answer returned unchanged: `Outcome.argv` is the **wrapped** argv. No probe: a missing
   `bwrap` is the direct launcher's `FileNotFoundError`.

`run` satisfies `LauncherFn`; `on_spawn` is keyword-only and defaults to `None` (milestone 4's bridge passes it).

##### B5. `adapters/launchers.py`: `Launchers(direct: DirectLauncher, bwrap: IsolatingLauncher, unshare: IsolatingLauncher)`

`am`'s `LAUNCHERS` and `get_launcher` (l. 296-325). `get(kind: str) -> LauncherFn`:

- `"direct"` → `direct.run_direct`; `"bwrap"` → `bwrap.run`; `"unshare"` → `unshare.run` (each equal, `==`, to the
  bound method of the object given; asking twice gives equal answers);
- `"container"` → `UnsupportedLauncherError("container", reason=SEAM_REASON)`: named, known, not built;
- anything else → `UnsupportedLauncherError(kind, reason=UNKNOWN_REASON)`.

Never probes. `Launchers` does not check that the `bwrap` it is given was built with `BWRAP_PREFIX`: wiring is
`bootstrap/`'s (milestone 4/5). `am`'s `LAUNCHERS` dict is not exposed: its content is what `get` answers for the four
modes (T14).

##### B6. `ProbeTimedOutError` (in `domain/errors.py`)

`class ProbeTimedOutError(TimeoutError)`, `__init__(self, seconds: float)`; `.seconds`; `str(error) == f"probe timed
out after {seconds:g}s"`. Raised by `SubprocessProbeRunner` (B11), caught by `IsolationService.probe` (B8).
Docstring: a probe did not end within `seconds`.

##### B7. The port `ProbeRunner` and its fake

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

##### B8. `IsolationService(runner: ProbeRunner)`: `probe(mode: str) -> str | None`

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

##### B9. `IsolationService.resolve(requested: str) -> Isolation`

`am`'s `resolve_isolation` (l. 408-434):

- `"none"` → `Isolation("direct", None)`; probes nothing.
- `"bwrap"` or `"unshare"` → probes only that mode; a reason → `IsolationUnavailableError(requested, reason)`; never
  falls back; else `Isolation(requested, None)`.
- `"auto"` → `bwrap` works → `Isolation("bwrap", None)`, `unshare` never probed; else `unshare` works →
  `Isolation("unshare", None)` (still isolated: no warning); else `Isolation("direct", ISOLATION_NONE_WARNING)`.
- anything else (`"direct"`, `"container"`, `""`, `"AUTO"`) → `ValueError(f"isolation must be auto, bwrap, unshare or
  none, got {requested!r}")`; probes nothing.
- Every probe goes through `probe` (B8), so a second `resolve` on the same instance runs no probe already answered.

##### B10. Through the controller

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

##### B11. The production probe runner

- `ChildProcesses.run_silently(argv: list[str], *, timeout: float) -> int` (`infra/`), verbatim `am`'s
  `default_probe_runner` body (l. 348-357): `subprocess.run(argv, stdin=DEVNULL, stdout=DEVNULL, stderr=DEVNULL,
  cwd="/", start_new_session=True, timeout=timeout, check=False).returncode`. `cwd="/"` so the probe does not depend
  on the caller's cwd still existing; its own session, like every child of `ChildProcesses`. `OSError` and
  `subprocess.TimeoutExpired` propagate (`subprocess.run` kills the child on a timeout).
- `PROBE_TIMEOUT = 10.0` (`adapters/subprocess_probe_runner.py`, public, documented: seconds a probe gets).
- `SubprocessProbeRunner(processes: ChildProcesses, timeout: float = PROBE_TIMEOUT)` implements `ProbeRunner`:
  `run(argv)` → `processes.run_silently(argv, timeout=timeout)`; `subprocess.TimeoutExpired` →
  `ProbeTimedOutError(timeout)` raised from it; `OSError` (a missing binary: `FileNotFoundError`) propagates.

##### B12. Deviations

None. Weighed and kept as `am`: the unknown-request `ValueError` raised, not a result; `inf`/`nan` never reach a
probe (the timeout is a constant); the `probe` guard kept though no caller of the controller reaches it (Finding 2).
Layout changes noted in the map only: `cwd` dropped from `wrap_argv`, the cache per instance, `clear_probe_cache` and
`LAUNCHERS` not brought over, the timeout injected into the production runner. If the implementer finds an obvious,
fixable defect, it is fixed and gets a section in `docs/project/engine-deviations.md` (the `am` behaviour, the `unlit`
behaviour, the `am` test or recording it differs from, the commit, a line that milestone 5's replay must expect it).

##### B13. The test map and the README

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

#### Tests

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

##### The tests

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

##### Findings (for `test_launcher.md`)

2. `IsolationService.probe` refuses a mode other than `bwrap` or `unshare` (`ValueError`, nothing runs), as `am`'s
   `probe` does; no integration test can reach it, since the controller only resolves requests and `resolve` probes
   only those two modes. Closed by card `5b8bca8a`, which replays the recorded cases `probe_refuses_direct`,
   `probe_refuses_container` and `probe_refuses_docker`.

#### Error paths, summarised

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

#### Out of scope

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

#### Calls flagged for the maintainer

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

#### Hand-off to the planner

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

---

## File map

| File | Task | What it holds |
|---|---|---|
| `unlit/modules/harness/domain/published.py` (new) | 1 | `LauncherMode`, `IsolationRequest`, `ISOLATION_NONE_WARNING`, `Isolation` |
| `unlit/modules/harness/domain/launcher_form.py` (new) | 1 | `BWRAP_PREFIX`, `UNSHARE_PREFIX`, `SEAM_REASON`, `UNKNOWN_REASON`, `LauncherForm` |
| `unlit/modules/harness/domain/errors.py` | 1 | gains `ProbeTimedOutError` |
| `unlit/modules/harness/application/logic/wrap_argv.py` (new) | 1 | `wrap_argv(mode, argv)` |
| `unlit/modules/harness/contract/__init__.py` | 1, 4 | re-exports `published.py` (1), then the command and results (4) |
| `tests/modules/harness/domain/test_published.py` (new) | 1 | `P`: T6 |
| `tests/modules/harness/domain/test_errors.py` | 1 | `E`: T7 |
| `tests/modules/harness/application/logic/test_wrap_argv.py` (new) | 1 | `W`: T1-T5 |
| `unlit/modules/harness/adapters/isolating_launcher.py` (new) | 2 | `IsolatingLauncher` |
| `unlit/modules/harness/adapters/launchers.py` (new) | 2 | `Launchers` |
| `tests/modules/harness/adapters/test_isolating_launcher.py` (new) | 2 | `I`: T8-T11 |
| `tests/modules/harness/adapters/test_launchers.py` (new) | 2 | `G`: T12-T14 |
| `unlit/infra/child_processes.py` | 3 | gains `ChildProcesses.run_silently` |
| `unlit/modules/harness/adapters/subprocess_probe_runner.py` (new) | 3 | `PROBE_TIMEOUT`, `SubprocessProbeRunner` |
| `tests/modules/harness/adapters/test_subprocess_probe_runner.py` (new) | 3 | `S`: T15-T20 |
| `unlit/modules/harness/application/ports/probe_runner.py` (new) | 4 | `ProbeRunner` |
| `tests/fakes/fake_probe_runner.py` (new) | 4 | `FakeProbeRunner` |
| `unlit/modules/harness/application/services/isolation_service.py` (new) | 4 | `IsolationService` |
| `unlit/modules/harness/contract/commands.py`, `results.py` | 4 | `ResolveIsolation`; `IsolationResolved`, `IsolationUnavailable`, `ResolveIsolationResult` |
| `unlit/modules/harness/application/controller.py` | 4 | `isolation: IsolationService`, `resolve_isolation` |
| `tests/modules/harness/application/helpers.py` | 4 | `controller(log=None, clock=None, runner=None)` |
| `tests/modules/harness/application/test_resolve_isolation.py` (new) | 4 | `R`: T21-T27 |
| `docs/project/engine-test-map/test_launcher.md`, `README.md` | 5 | B13 |

The expected forms, written out by hand in every test file that uses them (never imported from `unlit`):

```python
BWRAP_FORM = [
    "bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--unshare-pid", "--die-with-parent",
    "--new-session",
]
UNSHARE_FORM = ["unshare", "--user", "--map-root-user", "--pid", "--fork", "--mount-proc"]
```

---

### Task 1: The values — `published.py`, `LauncherForm`, `wrap_argv`, `ProbeTimedOutError`

**Files:**
- Create: `unlit/modules/harness/domain/published.py`
- Create: `unlit/modules/harness/domain/launcher_form.py`
- Create: `unlit/modules/harness/application/logic/wrap_argv.py`
- Modify: `unlit/modules/harness/domain/errors.py` (append a class)
- Modify: `unlit/modules/harness/contract/__init__.py`
- Create: `tests/modules/harness/domain/test_published.py`
- Create: `tests/modules/harness/application/logic/test_wrap_argv.py`
- Modify: `tests/modules/harness/domain/test_errors.py` (append a test)

**Interfaces:**
- Consumes: `UnsupportedLauncherError(kind: str, *, reason: str)` from `unlit/modules/harness/domain/errors.py` (exists; `.kind`, `.reason`, `str() == f"launcher {kind!r}: {reason}"`).
- Produces:
  - `unlit.modules.harness.domain.published`: `LauncherMode = Literal["direct", "bwrap", "unshare", "container"]`, `IsolationRequest = Literal["auto", "bwrap", "unshare", "none"]`, `ISOLATION_NONE_WARNING: str`, `@dataclass(frozen=True) class Isolation(mode: LauncherMode, warning: str | None)`.
  - `unlit.modules.harness.contract` re-exports `Isolation`, `IsolationRequest`, `LauncherMode`, `ISOLATION_NONE_WARNING`.
  - `unlit.modules.harness.domain.launcher_form`: `BWRAP_PREFIX: tuple[str, ...]`, `UNSHARE_PREFIX: tuple[str, ...]`, `SEAM_REASON: str`, `UNKNOWN_REASON: str`, `@dataclass(frozen=True) class LauncherForm(prefix: tuple[str, ...])` with `LauncherForm.of(mode: str) -> LauncherForm` (classmethod) and `wrap(self, argv: list[str]) -> list[str]`.
  - `unlit.modules.harness.application.logic.wrap_argv.wrap_argv(mode: str, argv: list[str]) -> list[str]`.
  - `unlit.modules.harness.domain.errors.ProbeTimedOutError(seconds: float)`, a `TimeoutError`, `.seconds`.

- [ ] **Step 1: Check the new paths with `xarch where`**

Run:
```bash
uv run xarch where unlit/modules/harness/domain/published.py
uv run xarch where unlit/modules/harness/domain/launcher_form.py
uv run xarch where unlit/modules/harness/application/logic/wrap_argv.py
uv run xarch where tests/modules/harness/domain/test_published.py
uv run xarch where tests/modules/harness/application/logic/test_wrap_argv.py
```
Expected: `domain/` in module 'harness' (unit tier: `tests/modules/harness/domain/test_published.py`), `application/logic/` (unit tier), and unit-tier test paths. If a part differs, stop and report.

- [ ] **Step 2: Write the failing tests for `published.py`**

Create `tests/modules/harness/domain/test_published.py`:

```python
from dataclasses import FrozenInstanceError
from typing import get_args

import pytest

from unlit.modules.harness.domain.published import ISOLATION_NONE_WARNING, Isolation, IsolationRequest, LauncherMode


def test_the_none_warning_is_its_whole_text():
    assert isinstance(ISOLATION_NONE_WARNING, str)
    assert ISOLATION_NONE_WARNING == (
        "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
    )


def test_isolation_is_a_frozen_value_equal_by_value():
    isolation = Isolation("direct", None)

    assert (isolation == Isolation("direct", None), isolation == Isolation("bwrap", None)) == (True, False)
    assert (isolation.mode, isolation.warning) == ("direct", None)
    with pytest.raises(FrozenInstanceError):
        isolation.mode = "bwrap"


def test_the_modes_and_the_requests_are_four_names_each():
    assert get_args(LauncherMode) == ("direct", "bwrap", "unshare", "container")
    assert get_args(IsolationRequest) == ("auto", "bwrap", "unshare", "none")
```

- [ ] **Step 3: Write the failing tests for `wrap_argv`**

Create `tests/modules/harness/application/logic/test_wrap_argv.py`:

```python
import re

import pytest

from unlit.modules.harness.application.logic.wrap_argv import wrap_argv
from unlit.modules.harness.domain.errors import UnsupportedLauncherError

BWRAP_FORM = [
    "bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--unshare-pid", "--die-with-parent",
    "--new-session",
]
UNSHARE_FORM = ["unshare", "--user", "--map-root-user", "--pid", "--fork", "--mount-proc"]

EMPTY_ARGV = "launcher argv is empty: there is no program to run"

AWKWARD = ["claude", "-p", "--weird value", "it's \"quoted\"", ""]


@pytest.mark.parametrize("mode, argv, wrapped", [
    pytest.param("bwrap", ["claude", "-p", "hi"], [*BWRAP_FORM, "claude", "-p", "hi"], id="bwrap"),
    pytest.param("unshare", ["claude", "-p", "hi"], [*UNSHARE_FORM, "claude", "-p", "hi"], id="unshare"),
    pytest.param("direct", ["claude", "-p", "hi"], ["claude", "-p", "hi"], id="direct"),
])
def test_wrap_argv(mode, argv, wrapped):
    assert wrap_argv(mode, argv) == wrapped


def test_direct_gives_an_equal_new_list():
    argv = ["claude", "-p", "hi"]

    wrapped = wrap_argv("direct", argv)

    assert (wrapped == argv, wrapped is argv) == (True, False)


@pytest.mark.parametrize("mode", [
    pytest.param("direct", id="direct"),
    pytest.param("bwrap", id="bwrap"),
    pytest.param("unshare", id="unshare"),
])
def test_the_input_argv_is_not_changed(mode):
    argv = ["claude", "-p", "hi"]

    wrap_argv(mode, argv)

    assert argv == ["claude", "-p", "hi"]


@pytest.mark.parametrize("mode, prefix", [
    pytest.param("direct", [], id="direct"),
    pytest.param("bwrap", BWRAP_FORM, id="bwrap"),
    pytest.param("unshare", UNSHARE_FORM, id="unshare"),
])
def test_awkward_elements_pass_through_one_for_one(mode, prefix):
    assert wrap_argv(mode, list(AWKWARD)) == [*prefix, *AWKWARD]


@pytest.mark.parametrize("mode", [
    pytest.param("direct", id="direct"),
    pytest.param("bwrap", id="bwrap"),
    pytest.param("unshare", id="unshare"),
    pytest.param("container", id="container"),
    pytest.param("docker", id="docker"),
])
def test_an_empty_argv_is_refused_first_whatever_the_mode(mode):
    with pytest.raises(ValueError, match=f"^{re.escape(EMPTY_ARGV)}$"):
        wrap_argv(mode, [])


@pytest.mark.parametrize("mode, reason, message", [
    pytest.param(
        "container",
        "is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare",
        "launcher 'container': is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare",
        id="container-is-a-seam",
    ),
    pytest.param(
        "docker",
        "not a launcher mode; the modes are direct, bwrap, unshare and container",
        "launcher 'docker': not a launcher mode; the modes are direct, bwrap, unshare and container",
        id="docker-is-unknown",
    ),
])
def test_a_mode_that_cannot_run_is_refused(mode, reason, message):
    with pytest.raises(UnsupportedLauncherError) as raised:
        wrap_argv(mode, ["claude"])

    assert (raised.value.kind, raised.value.reason, str(raised.value)) == (mode, reason, message)
```

- [ ] **Step 4: Write the failing test for `ProbeTimedOutError`**

In `tests/modules/harness/domain/test_errors.py`, change the import line to:

```python
from unlit.modules.harness.domain.errors import IsolationUnavailableError, ProbeTimedOutError, UnsupportedLauncherError
```

and append:

```python


def test_probe_timed_out_names_the_seconds_and_is_a_timeout():
    error = ProbeTimedOutError(10.0)

    assert (error.seconds, str(error)) == (10.0, "probe timed out after 10s")
    assert (isinstance(error, TimeoutError), isinstance(error, OSError)) == (True, True)
```

- [ ] **Step 5: Run the tests to see them fail**

Run: `uv run pytest -q tests/modules/harness/domain/test_published.py tests/modules/harness/application/logic/test_wrap_argv.py tests/modules/harness/domain/test_errors.py`
Expected: collection errors — `ModuleNotFoundError: No module named 'unlit.modules.harness.domain.published'`, `... 'unlit.modules.harness.application.logic.wrap_argv'`, and `ImportError: cannot import name 'ProbeTimedOutError'`.

- [ ] **Step 6: Write `domain/published.py`**

Create `unlit/modules/harness/domain/published.py`:

```python
from dataclasses import dataclass
from typing import Literal

LauncherMode = Literal["direct", "bwrap", "unshare", "container"]
"""How a harness process is contained: run as it is, under `bwrap`, under `unshare`, or in a container (named, not
implemented)."""

IsolationRequest = Literal["auto", "bwrap", "unshare", "none"]
"""The isolation an operator can ask for; resolving it gives the `LauncherMode` a run uses."""

ISOLATION_NONE_WARNING = "isolation: none (bwrap and unshare are unavailable): agents can signal the engine"
"""The warning shown when `auto` finds neither `bwrap` nor `unshare` and the run goes uncontained."""


@dataclass(frozen=True)
class Isolation:
    """The launcher mode a run uses and the warning to show, if any."""

    mode: LauncherMode
    warning: str | None
```

- [ ] **Step 7: Re-export it from `contract/`**

Replace `unlit/modules/harness/contract/__init__.py` with:

```python
from unlit.modules.harness.contract.commands import ReadLimit
from unlit.modules.harness.contract.results import LimitReached, NoLimitReached, ReadLimitResult
from unlit.modules.harness.domain.published import ISOLATION_NONE_WARNING, Isolation, IsolationRequest, LauncherMode

__all__ = [
    "ReadLimit",
    "LimitReached",
    "NoLimitReached",
    "ReadLimitResult",
    "ISOLATION_NONE_WARNING",
    "Isolation",
    "IsolationRequest",
    "LauncherMode",
]
```

- [ ] **Step 8: Write `domain/launcher_form.py`**

Create `unlit/modules/harness/domain/launcher_form.py`:

```python
from dataclasses import dataclass

from unlit.modules.harness.domain.errors import UnsupportedLauncherError

BWRAP_PREFIX: tuple[str, ...] = (
    "bwrap",
    "--bind",
    "/",
    "/",
    "--dev-bind",
    "/dev",
    "/dev",
    "--proc",
    "/proc",
    "--unshare-pid",
    "--die-with-parent",
    "--new-session",
)
"""The `bwrap` form: the whole filesystem is bound read-write, so the process sees every file it would see uncontained;
only the PID namespace is new, and it dies with the process the launcher started."""

UNSHARE_PREFIX: tuple[str, ...] = (
    "unshare",
    "--user",
    "--map-root-user",
    "--pid",
    "--fork",
    "--mount-proc",
)
"""The `unshare` form: a user namespace mapping the caller to root, which lets an unprivileged user make the new PID
namespace."""

SEAM_REASON = "is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare"
"""Why `container` cannot run: it is named but not built."""

UNKNOWN_REASON = "not a launcher mode; the modes are direct, bwrap, unshare and container"
"""Why a name that is not one of the four launcher modes cannot run."""


@dataclass(frozen=True)
class LauncherForm:
    """The words a launcher mode puts before a command: `prefix`, empty for `direct`."""

    prefix: tuple[str, ...]

    @classmethod
    def of(cls, mode: str) -> "LauncherForm":
        """The form of `mode`: `direct`, `bwrap` or `unshare`. `container` raises `UnsupportedLauncherError` with
        `SEAM_REASON`; any other name raises it with `UNKNOWN_REASON`."""
        if mode == "direct":
            return cls(())
        if mode == "bwrap":
            return cls(BWRAP_PREFIX)
        if mode == "unshare":
            return cls(UNSHARE_PREFIX)
        if mode == "container":
            raise UnsupportedLauncherError(mode, reason=SEAM_REASON)
        raise UnsupportedLauncherError(mode, reason=UNKNOWN_REASON)

    def wrap(self, argv: list[str]) -> list[str]:
        """A new list: `prefix` followed by every element of `argv` as it is (no quoting, joining or splitting; an empty
        string stays an element). `argv` is not changed. An empty `argv` raises `ValueError`."""
        if not argv:
            raise ValueError("launcher argv is empty: there is no program to run")
        return [*self.prefix, *argv]
```

- [ ] **Step 9: Write `application/logic/wrap_argv.py`**

Create `unlit/modules/harness/application/logic/wrap_argv.py`:

```python
from unlit.modules.harness.domain.launcher_form import LauncherForm


def wrap_argv(mode: str, argv: list[str]) -> list[str]:
    """The argv that runs `argv` under launcher `mode`: the mode's prefix, then `argv` word for word, as a new list;
    never a shell string. Spawns nothing.

    Refused in this order: an empty `argv` (`ValueError`, whatever the mode), then `container` and any name that is not
    a launcher mode (`UnsupportedLauncherError`).
    """
    if not argv:
        raise ValueError("launcher argv is empty: there is no program to run")
    return LauncherForm.of(mode).wrap(argv)
```

- [ ] **Step 10: Add `ProbeTimedOutError` to `domain/errors.py`**

Append to `unlit/modules/harness/domain/errors.py`:

```python


class ProbeTimedOutError(TimeoutError):
    """A probe did not end within `seconds`."""

    def __init__(self, seconds: float) -> None:
        self.seconds = seconds
        super().__init__(f"probe timed out after {seconds:g}s")
```

- [ ] **Step 11: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/harness/domain/test_published.py tests/modules/harness/application/logic/test_wrap_argv.py tests/modules/harness/domain/test_errors.py`
Expected: all pass (3 + 17 + 4 = 24 passed).

- [ ] **Step 12: Run the gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green. If `xarch check --strict` reports `unlit/modules/harness/domain/launcher_form.py` as a file no test reaches, create `tests/modules/harness/domain/test_launcher_form.py` (check it first with `uv run xarch where`) holding:

```python
from unlit.modules.harness.domain.launcher_form import LauncherForm


def test_a_form_puts_its_prefix_before_a_new_list():
    argv = ["claude", "-p", "hi"]

    wrapped = LauncherForm(("x", "--y")).wrap(argv)

    assert (wrapped, wrapped is argv, argv) == (["x", "--y", "claude", "-p", "hi"], False, ["claude", "-p", "hi"])
```

and in Task 5 add its row `| — | added | \`tests/modules/harness/domain/test_launcher_form.py::test_a_form_puts_its_prefix_before_a_new_list\` | a form's prefix, then a new list; the input unchanged |` after the other `added` rows, making this card's added rows 6 (map Added 10, README total Added 18). For any other finding, follow its `fix:` line; never loosen a rule.

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/harness/domain/published.py unlit/modules/harness/domain/launcher_form.py \
  unlit/modules/harness/domain/errors.py unlit/modules/harness/application/logic/wrap_argv.py \
  unlit/modules/harness/contract/__init__.py tests/modules/harness/domain/test_published.py \
  tests/modules/harness/domain/test_errors.py tests/modules/harness/application/logic/test_wrap_argv.py
git commit -m "harness: the launcher forms, wrap_argv, the published isolation values and ProbeTimedOutError (card 1d1405df)"
```
(Add `tests/modules/harness/domain/test_launcher_form.py` to `git add` if Step 12 created it.)

---

### Task 2: The launchers — `IsolatingLauncher` and `Launchers`

**Files:**
- Create: `unlit/modules/harness/adapters/isolating_launcher.py`
- Create: `unlit/modules/harness/adapters/launchers.py`
- Create: `tests/modules/harness/adapters/test_isolating_launcher.py`
- Create: `tests/modules/harness/adapters/test_launchers.py`

**Interfaces:**
- Consumes: `DirectLauncher(processes: ChildProcesses, monotonic: Callable[[], float])` and `DirectLauncher.run_direct(argv, *, cwd, timeout, stdout_path, on_spawn=None) -> Outcome` (`unlit/modules/harness/adapters/direct_launcher.py`; reads `monotonic` twice per run; calls `processes.start(argv, cwd=, stdout_path=)`, `processes.wait(process, timeout)`, `processes.kill_tree(process)`); `LauncherForm.of`, `LauncherForm.wrap`, `SEAM_REASON`, `UNKNOWN_REASON` (Task 1); `LauncherFn` (`unlit/modules/harness/domain/launcher.py`); `Outcome` (`domain/outcome.py`); `LauncherMode` from `unlit.modules.harness.contract` (Task 1); `Launcher` from `unlit.modules.runs.contract` (exists).
- Produces:
  - `unlit.modules.harness.adapters.isolating_launcher.IsolatingLauncher(direct: DirectLauncher, form: LauncherForm)` with `run(self, argv: list[str], *, cwd: Path, timeout: float, stdout_path: Path, on_spawn: Callable[[subprocess.Popen[bytes]], None] | None = None) -> Outcome`.
  - `unlit.modules.harness.adapters.launchers.Launchers(direct: DirectLauncher, bwrap: IsolatingLauncher, unshare: IsolatingLauncher)` with `get(self, kind: str) -> LauncherFn`.

- [ ] **Step 1: Check the new paths with `xarch where`**

Run:
```bash
uv run xarch where unlit/modules/harness/adapters/isolating_launcher.py
uv run xarch where unlit/modules/harness/adapters/launchers.py
uv run xarch where tests/modules/harness/adapters/test_isolating_launcher.py
uv run xarch where tests/modules/harness/adapters/test_launchers.py
```
Expected: `adapters/` in module 'harness'; tests in the unit tier, which "may import ... any module's `contract/`".

- [ ] **Step 2: Write the failing tests for `IsolatingLauncher`**

Create `tests/modules/harness/adapters/test_isolating_launcher.py`:

```python
import inspect
import re
from pathlib import Path

import pytest

from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.domain.launcher import LauncherFn
from unlit.modules.harness.domain.launcher_form import LauncherForm

BWRAP_FORM = [
    "bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--unshare-pid", "--die-with-parent",
    "--new-session",
]
UNSHARE_FORM = ["unshare", "--user", "--map-root-user", "--pid", "--fork", "--mount-proc"]

EMPTY_ARGV = "launcher argv is empty: there is no program to run"

MODES = [
    pytest.param("bwrap", BWRAP_FORM, id="bwrap"),
    pytest.param("unshare", UNSHARE_FORM, id="unshare"),
]


class Ticks:
    """A monotonic clock that returns the given readings in order and fails the test when read once more."""

    def __init__(self, *readings: float) -> None:
        self._readings = list(readings)
        self.reads = 0

    def __call__(self) -> float:
        if not self._readings:
            pytest.fail(f"the clock was read more than {self.reads} times")
        self.reads += 1
        return self._readings.pop(0)


class StubProcess:
    """Stands in for a started child process; nothing runs."""


class StubChildProcesses:
    """Stands in for `ChildProcesses`: `start` records `(argv, cwd, stdout_path)` and returns `process`; `wait` records
    the timeout and answers `0`; `kill_tree` records the process."""

    def __init__(self) -> None:
        self.process = StubProcess()
        self.started: list[tuple[list[str], Path, Path]] = []
        self.waited: list[float] = []
        self.killed: list[StubProcess] = []

    def start(self, argv: list[str], *, cwd: Path, stdout_path: Path) -> StubProcess:
        self.started.append((list(argv), cwd, stdout_path))
        return self.process

    def wait(self, process: StubProcess, timeout: float) -> int:
        self.waited.append(timeout)
        return 0

    def kill_tree(self, process: StubProcess) -> None:
        self.killed.append(process)


def _isolating(processes: StubChildProcesses, mode: str, ticks: Ticks | None = None) -> IsolatingLauncher:
    direct = DirectLauncher(processes, monotonic=Ticks(100.0, 107.5) if ticks is None else ticks)
    return IsolatingLauncher(direct, LauncherForm.of(mode))


@pytest.mark.parametrize("mode, form", MODES)
def test_the_isolating_launcher_hands_the_direct_launcher_the_wrapped_argv(tmp_path, mode, form):
    processes = StubChildProcesses()
    log = tmp_path / "stdout.log"
    spawned: list[StubProcess] = []

    outcome = _isolating(processes, mode).run(
        ["claude", "-p", "hi"], cwd=tmp_path, timeout=12.5, stdout_path=log, on_spawn=spawned.append
    )

    assert processes.started == [([*form, "claude", "-p", "hi"], tmp_path, log)]
    assert (processes.waited, spawned, processes.killed) == ([12.5], [processes.process], [])
    assert (outcome.exit_code, outcome.timed_out, outcome.stdout_path, outcome.duration) == (0, False, log, 7.5)


@pytest.mark.parametrize("mode, form", MODES)
def test_the_outcome_argv_is_the_wrapped_argv(tmp_path, mode, form):
    argv = ["claude", "-p", "hi"]

    outcome = _isolating(StubChildProcesses(), mode).run(
        argv, cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log"
    )

    assert (outcome.argv, argv) == ([*form, "claude", "-p", "hi"], ["claude", "-p", "hi"])


@pytest.mark.parametrize("mode, form", MODES)
def test_run_takes_the_spawn_hook_and_has_the_launcher_call_shape(tmp_path, mode, form):
    run = inspect.signature(_isolating(StubChildProcesses(), mode).run)
    shape = inspect.signature(LauncherFn.__call__)

    run.bind(["claude"], cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log")

    assert [(each.name, each.kind) for each in list(run.parameters.values())[:4]] == [
        (each.name, each.kind) for each in list(shape.parameters.values())[1:]
    ]
    on_spawn = run.parameters["on_spawn"]
    assert (on_spawn.kind, on_spawn.default) == (inspect.Parameter.KEYWORD_ONLY, None)


@pytest.mark.parametrize("mode, form", MODES)
def test_an_empty_argv_never_reaches_the_direct_launcher(tmp_path, mode, form):
    processes, ticks = StubChildProcesses(), Ticks()

    with pytest.raises(ValueError, match=f"^{re.escape(EMPTY_ARGV)}$"):
        _isolating(processes, mode, ticks).run([], cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log")

    assert (processes.started, ticks.reads) == ([], 0)
```

- [ ] **Step 3: Write the failing tests for `Launchers`**

Create `tests/modules/harness/adapters/test_launchers.py`:

```python
from pathlib import Path
from typing import get_args

import pytest

from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.adapters.launchers import Launchers
from unlit.modules.harness.contract import LauncherMode
from unlit.modules.harness.domain.errors import UnsupportedLauncherError
from unlit.modules.harness.domain.launcher import LauncherFn
from unlit.modules.harness.domain.launcher_form import SEAM_REASON, LauncherForm
from unlit.modules.runs.contract import Launcher


class Ticks:
    """A monotonic clock that returns the given readings in order and fails the test when read once more."""

    def __init__(self, *readings: float) -> None:
        self._readings = list(readings)
        self.reads = 0

    def __call__(self) -> float:
        if not self._readings:
            pytest.fail(f"the clock was read more than {self.reads} times")
        self.reads += 1
        return self._readings.pop(0)


class StubProcess:
    """Stands in for a started child process; nothing runs."""


class StubChildProcesses:
    """Stands in for `ChildProcesses`: `start` records `(argv, cwd, stdout_path)` and returns `process`; `wait` records
    the timeout and answers `0`; `kill_tree` records the process."""

    def __init__(self) -> None:
        self.process = StubProcess()
        self.started: list[tuple[list[str], Path, Path]] = []
        self.waited: list[float] = []
        self.killed: list[StubProcess] = []

    def start(self, argv: list[str], *, cwd: Path, stdout_path: Path) -> StubProcess:
        self.started.append((list(argv), cwd, stdout_path))
        return self.process

    def wait(self, process: StubProcess, timeout: float) -> int:
        self.waited.append(timeout)
        return 0

    def kill_tree(self, process: StubProcess) -> None:
        self.killed.append(process)


def _build(
    processes: StubChildProcesses | None = None,
) -> tuple[DirectLauncher, IsolatingLauncher, IsolatingLauncher, Launchers]:
    direct = DirectLauncher(StubChildProcesses() if processes is None else processes, monotonic=Ticks(100.0, 107.5))
    bwrap = IsolatingLauncher(direct, LauncherForm.of("bwrap"))
    unshare = IsolatingLauncher(direct, LauncherForm.of("unshare"))
    return direct, bwrap, unshare, Launchers(direct, bwrap, unshare)


def test_each_implemented_mode_gives_its_launcher():
    direct, bwrap, unshare, launchers = _build()

    assert (launchers.get("direct"), launchers.get("bwrap"), launchers.get("unshare")) == (
        direct.run_direct, bwrap.run, unshare.run,
    )
    assert launchers.get("bwrap") == launchers.get("bwrap")


def test_the_direct_launcher_runs_through_the_launcher_call_shape(tmp_path):
    processes = StubChildProcesses()
    launcher: LauncherFn = _build(processes)[3].get("direct")

    outcome = launcher(["claude", "-p", "hi"], cwd=tmp_path, timeout=30.0, stdout_path=tmp_path / "stdout.log")

    assert (outcome.exit_code, outcome.argv) == (0, ["claude", "-p", "hi"])
    assert processes.started == [(["claude", "-p", "hi"], tmp_path, tmp_path / "stdout.log")]


@pytest.mark.parametrize("kind, reason, message", [
    pytest.param(
        "container",
        "is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare",
        "launcher 'container': is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare",
        id="container-is-a-seam",
    ),
    pytest.param(
        "docker",
        "not a launcher mode; the modes are direct, bwrap, unshare and container",
        "launcher 'docker': not a launcher mode; the modes are direct, bwrap, unshare and container",
        id="docker-is-unknown",
    ),
])
def test_a_mode_that_cannot_run_is_refused(kind, reason, message):
    launchers = _build()[3]

    with pytest.raises(UnsupportedLauncherError) as raised:
        launchers.get(kind)

    assert (raised.value.kind, raised.value.reason, str(raised.value)) == (kind, reason, message)


def test_the_four_modes_agree_with_the_runs_launcher_names():
    launchers = _build()[3]

    assert set(get_args(LauncherMode)) == set(get_args(Launcher)) == {"direct", "bwrap", "unshare", "container"}
    answered = [launchers.get(mode) for mode in ("direct", "bwrap", "unshare")]
    with pytest.raises(UnsupportedLauncherError) as raised:
        launchers.get("container")
    assert (len(answered), raised.value.reason) == (3, SEAM_REASON)
```

- [ ] **Step 4: Run the tests to see them fail**

Run: `uv run pytest -q tests/modules/harness/adapters/test_isolating_launcher.py tests/modules/harness/adapters/test_launchers.py`
Expected: collection errors — `ModuleNotFoundError: No module named 'unlit.modules.harness.adapters.isolating_launcher'` (and `... adapters.launchers`).

- [ ] **Step 5: Write `adapters/isolating_launcher.py`**

Create `unlit/modules/harness/adapters/isolating_launcher.py`:

```python
import subprocess
from collections.abc import Callable
from pathlib import Path

from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.domain.launcher_form import LauncherForm
from unlit.modules.harness.domain.outcome import Outcome


class IsolatingLauncher:
    """Runs a harness process under an isolating form (`bwrap` or `unshare`) through the direct launcher, so everything
    the direct launcher guarantees holds here too."""

    def __init__(self, direct: DirectLauncher, form: LauncherForm) -> None:
        self._direct = direct
        self._form = form

    def run(
        self,
        argv: list[str],
        *,
        cwd: Path,
        timeout: float,
        stdout_path: Path,
        on_spawn: Callable[[subprocess.Popen[bytes]], None] | None = None,
    ) -> Outcome:
        """The direct launcher's answer for the form's prefix followed by `argv`, every other argument passed on as given.

        An empty `argv` raises `ValueError` before anything is started or timed. `Outcome.argv` is the wrapped argv. A
        missing isolation tool is the direct launcher's `FileNotFoundError`: nothing is probed here.
        """
        return self._direct.run_direct(
            self._form.wrap(argv), cwd=cwd, timeout=timeout, stdout_path=stdout_path, on_spawn=on_spawn
        )
```

- [ ] **Step 6: Write `adapters/launchers.py`**

Create `unlit/modules/harness/adapters/launchers.py`:

```python
from unlit.modules.harness.adapters.direct_launcher import DirectLauncher
from unlit.modules.harness.adapters.isolating_launcher import IsolatingLauncher
from unlit.modules.harness.domain.errors import UnsupportedLauncherError
from unlit.modules.harness.domain.launcher import LauncherFn
from unlit.modules.harness.domain.launcher_form import SEAM_REASON, UNKNOWN_REASON


class Launchers:
    """The launcher of each launcher mode: `direct`, `bwrap` and `unshare` run; `container` is named but not built."""

    def __init__(self, direct: DirectLauncher, bwrap: IsolatingLauncher, unshare: IsolatingLauncher) -> None:
        self._direct = direct
        self._bwrap = bwrap
        self._unshare = unshare

    def get(self, kind: str) -> LauncherFn:
        """The launcher of mode `kind`: the direct launcher's `run_direct` for `direct`, the `run` of the `bwrap` or
        `unshare` launcher given. `container` raises `UnsupportedLauncherError` with `SEAM_REASON`, any other name with
        `UNKNOWN_REASON`. Never probes and never starts anything."""
        if kind == "direct":
            return self._direct.run_direct
        if kind == "bwrap":
            return self._bwrap.run
        if kind == "unshare":
            return self._unshare.run
        if kind == "container":
            raise UnsupportedLauncherError(kind, reason=SEAM_REASON)
        raise UnsupportedLauncherError(kind, reason=UNKNOWN_REASON)
```

- [ ] **Step 7: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/harness/adapters/test_isolating_launcher.py tests/modules/harness/adapters/test_launchers.py`
Expected: 8 + 5 = 13 passed.

- [ ] **Step 8: Run the gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green. If `pass-through` lists `IsolatingLauncher.run`, report it rather than reshaping the class (the spec's probe found it is not listed); for any other finding follow its `fix:` line.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/harness/adapters/isolating_launcher.py unlit/modules/harness/adapters/launchers.py \
  tests/modules/harness/adapters/test_isolating_launcher.py tests/modules/harness/adapters/test_launchers.py
git commit -m "harness: the bwrap and unshare launchers over the direct one, and the launcher of each mode (card 1d1405df)"
```

---

### Task 3: The production probe runner — `ChildProcesses.run_silently` and `SubprocessProbeRunner`

**Files:**
- Modify: `unlit/infra/child_processes.py` (add a method to `ChildProcesses`)
- Create: `unlit/modules/harness/adapters/subprocess_probe_runner.py`
- Create: `tests/modules/harness/adapters/test_subprocess_probe_runner.py`

**Interfaces:**
- Consumes: `ChildProcesses` (`unlit/infra/child_processes.py`); `ProbeTimedOutError(seconds)` (Task 1).
- Produces:
  - `ChildProcesses.run_silently(self, argv: list[str], *, timeout: float) -> int`.
  - `unlit.modules.harness.adapters.subprocess_probe_runner.PROBE_TIMEOUT = 10.0` and `SubprocessProbeRunner(processes: ChildProcesses, timeout: float = PROBE_TIMEOUT)` with `run(self, argv: list[str]) -> int` (satisfies Task 4's `ProbeRunner` by shape).

- [ ] **Step 1: Check the new paths with `xarch where`**

Run:
```bash
uv run xarch where unlit/modules/harness/adapters/subprocess_probe_runner.py
uv run xarch where tests/modules/harness/adapters/test_subprocess_probe_runner.py
```
Expected: `adapters/` in module 'harness'; the test in the unit tier.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/harness/adapters/test_subprocess_probe_runner.py`:

```python
import inspect
import sys

import pytest

from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.adapters.subprocess_probe_runner import PROBE_TIMEOUT, SubprocessProbeRunner
from unlit.modules.harness.domain.errors import ProbeTimedOutError

IN_ROOT_WITH_STDIN_AT_EOF = "import os, sys\nraise SystemExit(0 if os.getcwd() == '/' and sys.stdin.read() == '' else 4)\n"

IN_A_SESSION_OF_ITS_OWN = "import os\nraise SystemExit(0 if os.getsid(0) == os.getpid() else 5)\n"


def _python(code: str) -> list[str]:
    return [sys.executable, "-c", code]


def test_the_exit_code_is_returned():
    assert SubprocessProbeRunner(ChildProcesses()).run(_python("raise SystemExit(3)")) == 3


def test_a_missing_binary_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        SubprocessProbeRunner(ChildProcesses()).run([str(tmp_path / "no-such-bwrap"), "true"])


def test_the_probe_runs_in_root_with_stdin_at_eof():
    assert SubprocessProbeRunner(ChildProcesses()).run(_python(IN_ROOT_WITH_STDIN_AT_EOF)) == 0


def test_a_hung_probe_raises_probe_timed_out():
    runner = SubprocessProbeRunner(ChildProcesses(), timeout=0.1)

    with pytest.raises(ProbeTimedOutError) as raised:
        runner.run(_python("import time; time.sleep(30)"))

    assert raised.value.seconds == 0.1


def test_the_probe_runs_in_a_session_of_its_own():
    assert SubprocessProbeRunner(ChildProcesses()).run(_python(IN_A_SESSION_OF_ITS_OWN)) == 0


def test_the_default_timeout_is_ten_seconds():
    default = inspect.signature(SubprocessProbeRunner).parameters["timeout"].default

    assert (PROBE_TIMEOUT, default) == (10.0, PROBE_TIMEOUT)
```

- [ ] **Step 3: Run the tests to see them fail**

Run: `uv run pytest -q tests/modules/harness/adapters/test_subprocess_probe_runner.py`
Expected: collection error — `ModuleNotFoundError: No module named 'unlit.modules.harness.adapters.subprocess_probe_runner'`.

- [ ] **Step 4: Add `run_silently` to `ChildProcesses`**

In `unlit/infra/child_processes.py`, add this method to `ChildProcesses`, after `kill_tree`:

```python

    def run_silently(self, argv: list[str], *, timeout: float) -> int:
        """Run `argv` to its end in `/`, as the leader of a new session, with no shell and stdin, stdout and stderr all
        on the null device, and return its exit code, negative when a signal ended it.

        `OSError` (a missing executable is `FileNotFoundError`) propagates. When `timeout` seconds pass first, the child
        is killed and `subprocess.TimeoutExpired` is raised.
        """
        return subprocess.run(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd="/",
            start_new_session=True,
            timeout=timeout,
            check=False,
        ).returncode
```

- [ ] **Step 5: Write `adapters/subprocess_probe_runner.py`**

Create `unlit/modules/harness/adapters/subprocess_probe_runner.py`:

```python
import subprocess

from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.domain.errors import ProbeTimedOutError

PROBE_TIMEOUT = 10.0
"""Seconds a probe gets before it is killed and reported as timed out."""


class SubprocessProbeRunner:
    """Runs a probe as a real child process: silently, in `/`, in a session of its own, for at most `timeout`
    seconds."""

    def __init__(self, processes: ChildProcesses, timeout: float = PROBE_TIMEOUT) -> None:
        self._processes = processes
        self._timeout = timeout

    def run(self, argv: list[str]) -> int:
        """The exit code of `argv`, negative when a signal ended it. `OSError` propagates when it cannot start;
        `ProbeTimedOutError` (with `seconds` the timeout) is raised when it does not end in time, after it is killed."""
        try:
            return self._processes.run_silently(argv, timeout=self._timeout)
        except subprocess.TimeoutExpired as error:
            raise ProbeTimedOutError(self._timeout) from error
```

- [ ] **Step 6: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/harness/adapters/test_subprocess_probe_runner.py`
Expected: 6 passed (the hung-probe test ends in about 0.1 s; a broken kill shows as a 30 s run).

- [ ] **Step 7: Run the gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/infra/child_processes.py unlit/modules/harness/adapters/subprocess_probe_runner.py \
  tests/modules/harness/adapters/test_subprocess_probe_runner.py
git commit -m "harness: run a probe silently in / with a timeout: ChildProcesses.run_silently, SubprocessProbeRunner (card 1d1405df)"
```

---

### Task 4: The resolution — the port, the fake, `IsolationService`, the contract and the controller

**Files:**
- Create: `unlit/modules/harness/application/ports/probe_runner.py`
- Create: `tests/fakes/fake_probe_runner.py`
- Create: `unlit/modules/harness/application/services/isolation_service.py`
- Modify: `unlit/modules/harness/contract/commands.py`, `unlit/modules/harness/contract/results.py`, `unlit/modules/harness/contract/__init__.py`
- Modify: `unlit/modules/harness/application/controller.py`
- Modify: `tests/modules/harness/application/helpers.py`
- Create: `tests/modules/harness/application/test_resolve_isolation.py`
- Unchanged, must keep passing: `tests/modules/harness/application/test_read_limit.py`

**Interfaces:**
- Consumes: `wrap_argv(mode, argv)` (Task 1); `Isolation`, `ISOLATION_NONE_WARNING` (Task 1); `ProbeTimedOutError` (Task 1, `.seconds`); `IsolationUnavailableError(mode, detail)` (exists, `.mode`, `.detail`, subclasses `ValueError`); `LimitService` (exists).
- Produces:
  - `unlit.modules.harness.application.ports.probe_runner.ProbeRunner(Protocol)` with `run(self, argv: list[str]) -> int`.
  - `tests.fakes.fake_probe_runner.FakeProbeRunner(answers: dict[str, int | BaseException] | None = None, *, mutates: bool = False)`; public `answers`, `mutates`, `calls: list[list[str]]`.
  - `unlit.modules.harness.application.services.isolation_service.IsolationService(runner: ProbeRunner)` with `probe(self, mode: str) -> str | None` and `resolve(self, requested: str) -> Isolation`.
  - `unlit.modules.harness.contract`: `ResolveIsolation(requested: str)`, `IsolationResolved(isolation: Isolation)`, `IsolationUnavailable(mode: str, detail: str)`, `ResolveIsolationResult = IsolationResolved | IsolationUnavailable`.
  - `HarnessController(limits: LimitService, isolation: IsolationService)` with `resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult`.
  - `tests.modules.harness.application.helpers.controller(log: FakeLogTail | None = None, clock: FakeClock | None = None, runner: FakeProbeRunner | None = None) -> HarnessController`.

- [ ] **Step 1: Check the new paths with `xarch where`**

Run:
```bash
uv run xarch where unlit/modules/harness/application/ports/probe_runner.py
uv run xarch where unlit/modules/harness/application/services/isolation_service.py
uv run xarch where tests/fakes/fake_probe_runner.py
uv run xarch where tests/modules/harness/application/test_resolve_isolation.py
```
Expected: `application/ports/`, `application/services/`, a fake, and an integration-tier test that "may import tests/fakes/".

- [ ] **Step 2: Write the fake**

Create `tests/fakes/fake_probe_runner.py`:

```python
class FakeProbeRunner:
    """`ProbeRunner` over `answers`, keyed by a probe's first word (`bwrap` or `unshare`): `run(argv)` appends a copy of
    `argv` to `calls`, then, when `mutates`, appends `"--extra"` to the `argv` it was handed, then answers
    `answers[argv[0]]`, raising it when it is an exception. A first word it holds no answer for raises `KeyError`.
    `answers` may be changed between two calls."""

    def __init__(self, answers: dict[str, int | BaseException] | None = None, *, mutates: bool = False) -> None:
        self.answers = dict(answers or {})
        self.mutates = mutates
        self.calls: list[list[str]] = []

    def run(self, argv: list[str]) -> int:
        self.calls.append(list(argv))
        if self.mutates:
            argv.append("--extra")
        answer = self.answers[argv[0]]
        if isinstance(answer, BaseException):
            raise answer
        return answer
```

- [ ] **Step 3: Extend the test helper**

Replace `tests/modules/harness/application/helpers.py` with:

```python
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_log_tail import FakeLogTail
from tests.fakes.fake_probe_runner import FakeProbeRunner
from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.limit_service import LimitService

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

LOG = Path("/d/unlit/runs/r1/card/plan.1/stdout.log")


def controller(
    log: FakeLogTail | None = None, clock: FakeClock | None = None, runner: FakeProbeRunner | None = None
) -> HarnessController:
    return HarnessController(
        LimitService(log or FakeLogTail(), clock or FakeClock(NOON_ISH)),
        IsolationService(FakeProbeRunner() if runner is None else runner),
    )
```

- [ ] **Step 4: Write the failing use-case tests**

Create `tests/modules/harness/application/test_resolve_isolation.py`:

```python
"""Use case: resolve an isolation request into the launcher mode this host can run."""
import re

import pytest

from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.modules.harness.application.helpers import controller
from unlit.modules.harness.contract import (
    ISOLATION_NONE_WARNING,
    Isolation,
    IsolationResolved,
    IsolationUnavailable,
    ResolveIsolation,
)
from unlit.modules.harness.domain.errors import ProbeTimedOutError

BWRAP_FORM = [
    "bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--unshare-pid", "--die-with-parent",
    "--new-session",
]
UNSHARE_FORM = ["unshare", "--user", "--map-root-user", "--pid", "--fork", "--mount-proc"]
BWRAP_PROBE = [*BWRAP_FORM, "true"]
UNSHARE_PROBE = [*UNSHARE_FORM, "true"]
SHOWN_BWRAP = " ".join(BWRAP_PROBE)
SHOWN_UNSHARE = " ".join(UNSHARE_PROBE)

UNKNOWN_REQUEST = "isolation must be auto, bwrap, unshare or none, got {requested!r}"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"bwrap": 0}, ResolveIsolation("auto"), IsolationResolved(Isolation("bwrap", None)),
                 id="auto-takes-bwrap"),
    pytest.param({"bwrap": 1, "unshare": 0}, ResolveIsolation("auto"), IsolationResolved(Isolation("unshare", None)),
                 id="auto-falls-back-to-unshare"),
    pytest.param(
        {"bwrap": 1, "unshare": FileNotFoundError(2, "No such file or directory", "unshare")}, ResolveIsolation("auto"),
        IsolationResolved(Isolation("direct", ISOLATION_NONE_WARNING)), id="auto-lands-on-direct-with-the-warning",
    ),
    pytest.param({}, ResolveIsolation("none"), IsolationResolved(Isolation("direct", None)), id="none-is-direct"),
    pytest.param({"bwrap": 0}, ResolveIsolation("bwrap"), IsolationResolved(Isolation("bwrap", None)),
                 id="bwrap-works"),
    pytest.param({"bwrap": 0, "unshare": 0}, ResolveIsolation("unshare"), IsolationResolved(Isolation("unshare", None)),
                 id="unshare-works"),
    pytest.param({"bwrap": 1}, ResolveIsolation("bwrap"), IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1"),
                 id="bwrap-exits-non-zero"),
    pytest.param({"unshare": 1}, ResolveIsolation("unshare"),
                 IsolationUnavailable("unshare", f"{SHOWN_UNSHARE} exited 1"), id="unshare-exits-non-zero"),
    pytest.param(
        {"bwrap": FileNotFoundError(2, "No such file or directory", "bwrap")}, ResolveIsolation("bwrap"),
        IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} could not start: [Errno 2] No such file or directory: 'bwrap'"),
        id="bwrap-cannot-start",
    ),
    pytest.param(
        {"bwrap": PermissionError(13, "Permission denied", "bwrap")}, ResolveIsolation("bwrap"),
        IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} could not start: [Errno 13] Permission denied: 'bwrap'"),
        id="bwrap-permission-denied",
    ),
    pytest.param({"bwrap": ProbeTimedOutError(10.0)}, ResolveIsolation("bwrap"),
                 IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} timed out after 10s"), id="bwrap-times-out"),
    pytest.param({"unshare": -9}, ResolveIsolation("unshare"),
                 IsolationUnavailable("unshare", f"{SHOWN_UNSHARE} exited -9"), id="unshare-killed-by-a-signal"),
])
def test_resolve_isolation(given, when, then):
    assert controller(runner=FakeProbeRunner(given)).resolve_isolation(when) == then


def test_auto_takes_bwrap_without_probing_unshare():
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    controller(runner=runner).resolve_isolation(ResolveIsolation("auto"))

    assert runner.calls == [BWRAP_PROBE]


def test_auto_falls_back_through_both_probes():
    runner = FakeProbeRunner({"bwrap": 1, "unshare": 0})

    controller(runner=runner).resolve_isolation(ResolveIsolation("auto"))

    assert runner.calls == [BWRAP_PROBE, UNSHARE_PROBE]


def test_none_probes_nothing():
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    controller(runner=runner).resolve_isolation(ResolveIsolation("none"))

    assert runner.calls == []


@pytest.mark.parametrize("mode, probe", [
    pytest.param("bwrap", BWRAP_PROBE, id="bwrap"),
    pytest.param("unshare", UNSHARE_PROBE, id="unshare"),
])
def test_an_explicit_mode_that_cannot_start_probes_only_itself(mode, probe):
    runner = FakeProbeRunner({"bwrap": 1, "unshare": 1})

    result = controller(runner=runner).resolve_isolation(ResolveIsolation(mode))

    assert (type(result), runner.calls) == (IsolationUnavailable, [probe])


@pytest.mark.parametrize("mode, probe", [
    pytest.param("bwrap", BWRAP_PROBE, id="bwrap"),
    pytest.param("unshare", UNSHARE_PROBE, id="unshare"),
])
def test_an_explicit_mode_that_starts_probes_only_itself(mode, probe):
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    controller(runner=runner).resolve_isolation(ResolveIsolation(mode))

    assert runner.calls == [probe]


def test_resolving_twice_probes_each_mode_once_in_total():
    runner = FakeProbeRunner({"bwrap": 1, "unshare": 1})
    harness = controller(runner=runner)

    first = harness.resolve_isolation(ResolveIsolation("auto"))
    second = harness.resolve_isolation(ResolveIsolation("auto"))

    assert (runner.calls, first == second) == ([BWRAP_PROBE, UNSHARE_PROBE], True)


def test_a_cached_failure_is_answered_again_without_a_probe():
    runner = FakeProbeRunner({"bwrap": 1})
    harness = controller(runner=runner)
    unavailable = IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1")

    first = harness.resolve_isolation(ResolveIsolation("bwrap"))
    runner.answers["bwrap"] = 0
    second = harness.resolve_isolation(ResolveIsolation("bwrap"))

    assert (first, second, len(runner.calls)) == (unavailable, unavailable, 1)
    fresh = controller(runner=FakeProbeRunner({"bwrap": 0}))
    assert fresh.resolve_isolation(ResolveIsolation("bwrap")) == IsolationResolved(Isolation("bwrap", None))


def test_a_runner_bug_propagates_and_is_not_remembered():
    runner = FakeProbeRunner({"bwrap": RuntimeError("runner bug")})
    harness = controller(runner=runner)

    with pytest.raises(RuntimeError, match="runner bug"):
        harness.resolve_isolation(ResolveIsolation("bwrap"))

    runner.answers["bwrap"] = 0
    assert harness.resolve_isolation(ResolveIsolation("bwrap")) == IsolationResolved(Isolation("bwrap", None))


def test_a_runner_that_changes_its_argv_does_not_change_the_detail():
    runner = FakeProbeRunner({"bwrap": 1}, mutates=True)

    result = controller(runner=runner).resolve_isolation(ResolveIsolation("bwrap"))

    assert result == IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1")


@pytest.mark.parametrize("requested", [
    pytest.param("direct", id="direct"),
    pytest.param("container", id="container"),
    pytest.param("", id="empty"),
    pytest.param("AUTO", id="upper-case-auto"),
])
def test_an_unknown_request_is_refused_and_probes_nothing(requested):
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})
    harness = controller(runner=runner)

    with pytest.raises(ValueError, match=f"^{re.escape(UNKNOWN_REQUEST.format(requested=requested))}$"):
        harness.resolve_isolation(ResolveIsolation(requested))

    assert runner.calls == []
```

- [ ] **Step 5: Run the tests to see them fail**

Run: `uv run pytest -q tests/modules/harness/application/`
Expected: collection errors — `ModuleNotFoundError: No module named 'unlit.modules.harness.application.services.isolation_service'` (from `helpers.py`, so `test_read_limit.py` fails to collect too until Step 10).

- [ ] **Step 6: Write the port**

Create `unlit/modules/harness/application/ports/probe_runner.py`:

```python
from typing import Protocol


class ProbeRunner(Protocol):
    def run(self, argv: list[str]) -> int:
        """The exit code of `argv`, negative when a signal ended it. Raises `OSError` when it cannot start and
        `ProbeTimedOutError` when it does not end in time."""
        ...
```

- [ ] **Step 7: Write the service**

Create `unlit/modules/harness/application/services/isolation_service.py`:

```python
from unlit.modules.harness.application.logic.wrap_argv import wrap_argv
from unlit.modules.harness.application.ports.probe_runner import ProbeRunner
from unlit.modules.harness.domain.errors import IsolationUnavailableError, ProbeTimedOutError
from unlit.modules.harness.domain.published import ISOLATION_NONE_WARNING, Isolation


class IsolationService:
    def __init__(self, runner: ProbeRunner) -> None:
        self._runner = runner
        self._answers: dict[str, str | None] = {}

    def probe(self, mode: str) -> str | None:
        """`None` when this host can start `mode` (`bwrap` or `unshare`), else a one-line reason that starts with the
        probe's argv (`<prefix> true`), so an operator can rerun it by hand.

        A mode other than `bwrap` or `unshare` raises `ValueError` and runs nothing. The probe runs at most once per
        mode on this instance: the first answer, a failure included, is returned again without running anything. A
        runner error other than `OSError` propagates and nothing is remembered.
        """
        if mode not in ("bwrap", "unshare"):
            raise ValueError(f"only bwrap and unshare can be probed, not {mode!r}")
        if mode in self._answers:
            return self._answers[mode]
        argv = wrap_argv(mode, ["true"])
        shown = " ".join(argv)
        try:
            exit_code = self._runner.run(argv)
            reason = None if exit_code == 0 else f"{shown} exited {exit_code}"
        except ProbeTimedOutError as error:
            reason = f"{shown} timed out after {error.seconds:g}s"
        except OSError as error:
            reason = f"{shown} could not start: {error}"
        self._answers[mode] = reason
        return reason

    def resolve(self, requested: str) -> Isolation:
        """The launcher mode a request gives on this host, and the warning to show.

        `none` is `direct` and probes nothing. `bwrap` or `unshare` probes only itself and never falls back: when it
        cannot start, `IsolationUnavailableError(requested, reason)`. `auto` takes `bwrap`, else `unshare` (no warning),
        else `direct` with `ISOLATION_NONE_WARNING`, probing `unshare` only when `bwrap` cannot start. Any other request
        raises `ValueError` and probes nothing.
        """
        if requested == "none":
            return Isolation("direct", None)
        if requested == "bwrap" or requested == "unshare":
            reason = self.probe(requested)
            if reason is not None:
                raise IsolationUnavailableError(requested, reason)
            return Isolation(requested, None)
        if requested == "auto":
            if self.probe("bwrap") is None:
                return Isolation("bwrap", None)
            if self.probe("unshare") is None:
                return Isolation("unshare", None)
            return Isolation("direct", ISOLATION_NONE_WARNING)
        raise ValueError(f"isolation must be auto, bwrap, unshare or none, got {requested!r}")
```

- [ ] **Step 8: Add the command and the results to `contract/`**

Append to `unlit/modules/harness/contract/commands.py`:

```python


@dataclass(frozen=True)
class ResolveIsolation:
    """Resolve the isolation request `requested` into the launcher mode this host can run."""

    requested: str
```

Replace `unlit/modules/harness/contract/results.py` with:

```python
from dataclasses import dataclass

from unlit.kernel.limits import LimitHit
from unlit.modules.harness.domain.published import Isolation


@dataclass(frozen=True)
class LimitReached:
    """The log reports a usage-limit hit: `hit`, the last limit line of its end."""

    hit: LimitHit


@dataclass(frozen=True)
class NoLimitReached:
    """The log reports no usage-limit hit: its end holds no limit line, or it cannot be read."""


ReadLimitResult = LimitReached | NoLimitReached


@dataclass(frozen=True)
class IsolationResolved:
    """The request resolved: `isolation` is the launcher mode the run uses and the warning to show, if any."""

    isolation: Isolation


@dataclass(frozen=True)
class IsolationUnavailable:
    """The isolation mode `mode` was asked for by name and cannot start on this host; `detail` is the failed probe's
    reason, which starts with the probe's argv."""

    mode: str
    detail: str


ResolveIsolationResult = IsolationResolved | IsolationUnavailable
```

Replace `unlit/modules/harness/contract/__init__.py` with:

```python
from unlit.modules.harness.contract.commands import ReadLimit, ResolveIsolation
from unlit.modules.harness.contract.results import (
    IsolationResolved,
    IsolationUnavailable,
    LimitReached,
    NoLimitReached,
    ReadLimitResult,
    ResolveIsolationResult,
)
from unlit.modules.harness.domain.published import ISOLATION_NONE_WARNING, Isolation, IsolationRequest, LauncherMode

__all__ = [
    "ReadLimit",
    "ResolveIsolation",
    "LimitReached",
    "NoLimitReached",
    "ReadLimitResult",
    "IsolationResolved",
    "IsolationUnavailable",
    "ResolveIsolationResult",
    "ISOLATION_NONE_WARNING",
    "Isolation",
    "IsolationRequest",
    "LauncherMode",
]
```

- [ ] **Step 9: Extend the controller**

Replace `unlit/modules/harness/application/controller.py` with:

```python
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.contract import (
    IsolationResolved,
    IsolationUnavailable,
    LimitReached,
    NoLimitReached,
    ReadLimit,
    ReadLimitResult,
    ResolveIsolation,
    ResolveIsolationResult,
)
from unlit.modules.harness.domain.errors import IsolationUnavailableError


class HarnessController:
    def __init__(self, limits: LimitService, isolation: IsolationService) -> None:
        self._limits = limits
        self._isolation = isolation

    def read_limit(self, command: ReadLimit) -> ReadLimitResult:
        hit = self._limits.read_limit(command.log)
        return NoLimitReached() if hit is None else LimitReached(hit)

    def resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult:
        try:
            return IsolationResolved(self._isolation.resolve(command.requested))
        except IsolationUnavailableError as error:
            return IsolationUnavailable(error.mode, error.detail)
```

(Catch `IsolationUnavailableError` by name only: it subclasses `ValueError`, and the unknown-request `ValueError` must propagate.)

- [ ] **Step 10: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/harness/application/`
Expected: all pass — `test_resolve_isolation.py` 12 + 1 + 1 + 1 + 2 + 2 + 1 + 1 + 1 + 1 + 4 = 27 passed, and `test_read_limit.py`'s 6 unchanged.

- [ ] **Step 11: Run the gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green (`dead-code`: `ProbeRunner` is named by the service; `FakeProbeRunner` is used by `R`).

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/harness/application/ports/probe_runner.py tests/fakes/fake_probe_runner.py \
  unlit/modules/harness/application/services/isolation_service.py unlit/modules/harness/contract/commands.py \
  unlit/modules/harness/contract/results.py unlit/modules/harness/contract/__init__.py \
  unlit/modules/harness/application/controller.py tests/modules/harness/application/helpers.py \
  tests/modules/harness/application/test_resolve_isolation.py
git commit -m "harness: probe bwrap and unshare once and resolve an isolation request through the controller (card 1d1405df)"
```

---

### Task 5: The test map — `test_launcher.md` and the README

**Files:**
- Modify: `docs/project/engine-test-map/test_launcher.md`
- Modify: `docs/project/engine-test-map/README.md`

**Interfaces:**
- Consumes: every test name of Tasks 1-4 (the map names them; `tests/architecture/test_map_rows_name_real_tests.py` checks each exists).
- Produces: no code.

- [ ] **Step 1: Update the `Source:` line of `test_launcher.md`**

Replace:
```
Source: `am` at `74cc2a0`, `tests/harness/test_launcher.py`. Card `6d5a7649`; card 03.3.2.2 replaces the rows marked
for it.
```
with:
```
Source: `am` at `74cc2a0`, `tests/harness/test_launcher.py`. Cards `6d5a7649` and `1d1405df`.
```

- [ ] **Step 2: Add Finding 2**

In `## Findings`, after Finding 1's paragraph, add (blank line before it):

```
2. `IsolationService.probe` refuses a mode other than `bwrap` or `unshare` (`ValueError`, nothing runs), as `am`'s
   `probe` does; no integration test can reach it, since the controller only resolves requests and `resolve` probes
   only those two modes. Closed by card `5b8bca8a`, which replays the recorded cases `probe_refuses_direct`,
   `probe_refuses_container` and `probe_refuses_docker`.
```

Its last sentence, `Closed by card \`5b8bca8a\`, which replays ...`, is a closing statement for `tests/architecture/test_findings_name_their_closing.py` (checked with its `_closes` while planning).

- [ ] **Step 3: Update `## Where each name went`**

Replace the row
```
| `harness/launcher.py`: `BWRAP_PREFIX`, `UNSHARE_PREFIX`, `_PREFIXES` | card 03.3.2.2, with `wrap_argv`, their only reader |
```
with these rows (in this order), and append the four test-helper rows after the existing `_marks` row:

```
| `harness/launcher.py`: `BWRAP_PREFIX`, `UNSHARE_PREFIX`, `_PREFIXES` | `BWRAP_PREFIX`, `UNSHARE_PREFIX` in `unlit/modules/harness/domain/launcher_form.py`; `_PREFIXES` is `LauncherForm.of(mode)`: the isolating launchers (adapters) and the probe (a service) both need the prefixes, and `adapters/` may not import `application/logic/` |
| `harness/launcher.py`: `_UNKNOWN_REASON`, `_SEAM_REASON` | `UNKNOWN_REASON`, `SEAM_REASON` in `domain/launcher_form.py`; public, since two files read them |
| `harness/launcher.py`: `wrap_argv(mode, argv, cwd)` | `wrap_argv(mode, argv)` in `unlit/modules/harness/application/logic/wrap_argv.py`; `cwd` was accepted and never read, so it is not brought over |
| `harness/launcher.py`: `run_bwrap`, `run_unshare` | `IsolatingLauncher(direct, LauncherForm.of(mode)).run` in `unlit/modules/harness/adapters/isolating_launcher.py` |
| `harness/launcher.py`: `LAUNCHERS`, `get_launcher` | `Launchers(direct, bwrap, unshare).get` in `unlit/modules/harness/adapters/launchers.py`; `LAUNCHERS` itself is not exposed, what it mapped is what `get` answers |
| `harness/launcher.py`: `ProbeRunner` | the port `unlit/modules/harness/application/ports/probe_runner.py` |
| `harness/launcher.py`: `PROBE_TIMEOUT`, `default_probe_runner` | `PROBE_TIMEOUT` and `SubprocessProbeRunner(processes, timeout=PROBE_TIMEOUT)` in `unlit/modules/harness/adapters/subprocess_probe_runner.py`, over `ChildProcesses.run_silently` in `unlit/infra/child_processes.py`; the timeout is injected |
| `harness/launcher.py`: `_PROBEABLE`, `_probe_cache`, `probe` | `IsolationService.probe` in `unlit/modules/harness/application/services/isolation_service.py`; the cache is per instance |
| `harness/launcher.py`: `clear_probe_cache` | none: a new `IsolationService` starts empty |
| `harness/launcher.py`: `IsolationRequest`, `ISOLATION_NONE_WARNING`, `Isolation` | `unlit/modules/harness/domain/published.py`, re-exported by `unlit.modules.harness.contract` |
| `harness/launcher.py`: `resolve_isolation` | `IsolationService.resolve`, reached through `HarnessController.resolve_isolation` (`ResolveIsolation` → `IsolationResolved` or `IsolationUnavailable`) |
```

Rows to append after `| \`tests/harness/test_launcher.py\`: \`_marks\` | none: its test is left |`:

```
| `tests/harness/test_launcher.py`: `BWRAP_FORM`, `UNSHARE_FORM`, `BWRAP_PROBE`, `UNSHARE_PROBE` | module constants of the tests that use them, written out by hand |
| `tests/harness/test_launcher.py`: `_Runner` | `FakeProbeRunner` in `tests/fakes/fake_probe_runner.py` |
| `tests/harness/test_launcher.py`: `_recording_run_direct` | `StubChildProcesses`, local to `I` and to `G` |
| `tests/harness/test_launcher.py`: `_fresh_probe_cache` | none: each test builds its own service |
```

- [ ] **Step 4: Update the abbreviations line**

Replace:
```
Abbreviations: `L` is `tests/modules/harness/adapters/test_direct_launcher.py`; `F` is
`tests/modules/harness/domain/test_launcher.py`; `E` is `tests/modules/harness/domain/test_errors.py`.
```
with:
```
Abbreviations: `L` is `tests/modules/harness/adapters/test_direct_launcher.py`; `F` is
`tests/modules/harness/domain/test_launcher.py`; `E` is `tests/modules/harness/domain/test_errors.py`; `W` is
`tests/modules/harness/application/logic/test_wrap_argv.py`; `I` is
`tests/modules/harness/adapters/test_isolating_launcher.py`; `G` is `tests/modules/harness/adapters/test_launchers.py`;
`S` is `tests/modules/harness/adapters/test_subprocess_probe_runner.py`; `R` is
`tests/modules/harness/application/test_resolve_isolation.py`; `P` is `tests/modules/harness/domain/test_published.py`.
```

- [ ] **Step 5: Replace the 42 `card 03.3.2.2` rows of `## Tests`**

Replace each row whose note is `card 03.3.2.2` (they start with the `am` tests below) by the row given here, in the same place:

```
| `test_get_launcher_direct_returns_the_direct_launcher:293` | reshaped | `G::test_the_direct_launcher_runs_through_the_launcher_call_shape` | `get("direct")` is called through `LauncherFn`'s keyword shape over a stub `ChildProcesses`, not a real child |
| `test_the_unimplemented_modes_are_named_and_refuse:309` | reshaped | `G::test_a_mode_that_cannot_run_is_refused[container-is-a-seam]` | the whole message, `.kind` and `.reason` |
| `test_an_unknown_launcher_name_raises_the_same_error_type:322` | reshaped | `G::test_a_mode_that_cannot_run_is_refused[docker-is-unknown]` | the whole message, `.kind` and `.reason` |
| `test_every_launcher_literal_member_is_accounted_for:333` | reshaped | `G::test_the_four_modes_agree_with_the_runs_launcher_names` | `harness`'s `LauncherMode` and `runs`' `Launcher` have the same four members; `get` answers each |
```

```
| `test_wrap_argv_bwrap_is_the_design_form_then_the_argv:450` | reshaped | `W::test_wrap_argv[bwrap]` | a table row; no `cwd` argument |
| `test_wrap_argv_unshare_is_the_design_form_then_the_argv:455` | reshaped | `W::test_wrap_argv[unshare]` | a table row; no `cwd` argument |
| `test_wrap_argv_direct_is_an_equal_new_list:462` | moved | `W::test_direct_gives_an_equal_new_list` | |
| `test_wrap_argv_does_not_mutate_its_input:470` | moved | `W::test_the_input_argv_is_not_changed` | |
| `test_wrap_argv_passes_awkward_elements_through_one_for_one:480` | moved | `W::test_awkward_elements_pass_through_one_for_one` | |
| `test_wrap_argv_neither_uses_nor_validates_cwd:488` | reshaped | `W::test_wrap_argv[bwrap]`, `W::test_wrap_argv[unshare]`, `W::test_wrap_argv[direct]` | the `cwd` parameter is not brought over; the whole list is compared, so no `--chdir` or path is added |
| `test_wrap_argv_refuses_an_empty_argv_for_every_mode:498` | reshaped | `W::test_an_empty_argv_is_refused_first_whatever_the_mode` | rows `container` and `docker` added: the empty argv is checked before the mode; the whole message |
| `test_wrap_argv_refuses_container_as_the_seam_it_is:505` | reshaped | `W::test_a_mode_that_cannot_run_is_refused[container-is-a-seam]` | the whole message, `.kind` and `.reason` |
| `test_wrap_argv_refuses_an_unknown_mode_naming_all_four:514` | reshaped | `W::test_a_mode_that_cannot_run_is_refused[docker-is-unknown]` | the whole message, `.kind` and `.reason` |
| `test_the_isolating_launchers_hand_run_direct_the_wrapped_argv:549` | reshaped | `I::test_the_isolating_launcher_hands_the_direct_launcher_the_wrapped_argv` | a real `DirectLauncher` over a stub `ChildProcesses`, in place of a monkeypatched `run_direct`: the wrapped argv, `cwd`, log, timeout and the spawn hook reach it |
| `test_the_outcome_argv_is_the_wrapped_argv:585` | moved | `I::test_the_outcome_argv_is_the_wrapped_argv` | |
| `test_the_isolating_launchers_receive_the_bridge_spawn_hook:597` | reshaped | `I::test_run_takes_the_spawn_hook_and_has_the_launcher_call_shape`, `I::test_the_isolating_launcher_hands_the_direct_launcher_the_wrapped_argv` | `am` asks `dispatch._spawn_kwargs` (milestone 4); here `on_spawn` is keyword-only with default `None`, and a given hook is called once with the process |
| `test_get_launcher_returns_each_implemented_mode:604` | moved | `G::test_each_implemented_mode_gives_its_launcher` | |
| `test_the_launchers_map_is_exactly_the_four_modes:610` | reshaped | `G::test_the_four_modes_agree_with_the_runs_launcher_names` | `LAUNCHERS` is not exposed; what it mapped is what `get` answers |
| `test_an_empty_argv_never_reaches_run_direct:620` | moved | `I::test_an_empty_argv_never_reaches_the_direct_launcher` | nothing started and the clock never read |
```

```
| `test_a_probe_that_exits_zero_means_available:667` | reshaped | `R::test_resolve_isolation[bwrap-works]`, `R::test_resolve_isolation[unshare-works]`, `R::test_an_explicit_mode_that_starts_probes_only_itself` | through the controller: `IsolationResolved`; the probe argv is the one run |
| `test_a_probe_that_exits_non_zero_names_the_argv_and_the_code:673` | reshaped | `R::test_resolve_isolation[bwrap-exits-non-zero]`, `R::test_resolve_isolation[unshare-exits-non-zero]` | the reason read whole as `IsolationUnavailable.detail` |
| `test_a_probe_that_cannot_start_is_a_reason_not_an_exception:686` | reshaped | `R::test_resolve_isolation[bwrap-cannot-start]`, `R::test_resolve_isolation[bwrap-permission-denied]` | the reason read whole as `IsolationUnavailable.detail` |
| `test_a_probe_that_times_out_is_a_reason:692` | reshaped | `R::test_resolve_isolation[bwrap-times-out]` | the runner raises `ProbeTimedOutError(10.0)`, the port's timeout; the reason read whole |
| `test_any_other_runner_error_propagates_and_is_not_cached:699` | moved | `R::test_a_runner_bug_propagates_and_is_not_remembered` | |
| `test_a_probe_result_is_cached_per_process_including_a_failure:707` | reshaped | `R::test_a_cached_failure_is_answered_again_without_a_probe` | the cache is per `IsolationService`: one service asks once, a new one asks again (`clear_probe_cache` is not brought over) |
| `test_only_the_isolating_modes_can_be_probed:725` | left | — | no caller of the controller can reach `probe` with another mode: `resolve` probes only `bwrap` and `unshare`. The guard stays. Finding 2 |
| `test_probe_without_a_runner_uses_the_default_runner:732` | left | — | `unlit` has no default runner: the runner is a constructor argument of `IsolationService`; the production runner is proved by `S` |
| `test_the_default_runner_returns_the_exit_code:744` | moved | `S::test_the_exit_code_is_returned` | |
| `test_the_default_runner_lets_a_missing_binary_raise:750` | moved | `S::test_a_missing_binary_raises` | |
| `test_auto_takes_bwrap_without_probing_unshare:755` | reshaped | `R::test_resolve_isolation[auto-takes-bwrap]`, `R::test_auto_takes_bwrap_without_probing_unshare` | the result is a table row; which probes ran is its own test |
| `test_auto_falls_back_to_unshare_without_a_warning:763` | reshaped | `R::test_resolve_isolation[auto-falls-back-to-unshare]`, `R::test_auto_falls_back_through_both_probes` | the result is a table row; which probes ran is its own test |
| `test_auto_lands_on_direct_with_the_design_warning:772` | reshaped | `R::test_resolve_isolation[auto-lands-on-direct-with-the-warning]` | a table row; the warning compared whole |
| `test_none_is_direct_and_probes_nothing:782` | reshaped | `R::test_resolve_isolation[none-is-direct]`, `R::test_none_probes_nothing` | the result is a table row; which probes ran is its own test |
| `test_an_explicit_mode_that_cannot_start_raises_and_never_falls_back:794` | reshaped | `R::test_resolve_isolation[bwrap-exits-non-zero]`, `R::test_resolve_isolation[unshare-exits-non-zero]`, `R::test_an_explicit_mode_that_cannot_start_probes_only_itself` | the error is the result `IsolationUnavailable` through the controller |
| `test_an_explicit_mode_that_starts_is_used_and_probes_only_itself:805` | reshaped | `R::test_resolve_isolation[unshare-works]`, `R::test_an_explicit_mode_that_starts_probes_only_itself` | the result is a table row; which probes ran is its own test, for `bwrap` and `unshare` |
| `test_an_unknown_isolation_request_is_refused:814` | moved | `R::test_an_unknown_request_is_refused_and_probes_nothing` | through the controller: the `ValueError` propagates, not a result; the whole message |
| `test_resolving_twice_probes_each_mode_once_in_total:823` | moved | `R::test_resolving_twice_probes_each_mode_once_in_total` | |
| `test_a_probe_killed_by_a_signal_is_unavailable:830` | reshaped | `R::test_resolve_isolation[unshare-killed-by-a-signal]` | a table row; the reason read whole |
| `test_a_runner_that_mutates_its_argv_does_not_change_the_reason:837` | moved | `R::test_a_runner_that_changes_its_argv_does_not_change_the_detail` | |
| `test_the_default_runner_runs_in_root_with_stdin_at_eof:848` | moved | `S::test_the_probe_runs_in_root_with_stdin_at_eof` | |
| `test_the_default_runner_gives_up_on_a_hung_probe:858` | reshaped | `S::test_a_hung_probe_raises_probe_timed_out` | a 0.1 s timeout injected, not monkeypatched; `TimeoutExpired` becomes `ProbeTimedOutError`; no elapsed-time assertion |
| `test_the_default_runner_puts_the_probe_in_a_session_of_its_own:870` | moved | `S::test_the_probe_runs_in_a_session_of_its_own` | |
```

Then, after the last of the four existing `added` rows (`L::test_the_outcome_holds_a_copy_of_the_argv`), append:

```
| — | added | `P::test_the_none_warning_is_its_whole_text` | `ISOLATION_NONE_WARNING`, whole |
| — | added | `P::test_isolation_is_a_frozen_value_equal_by_value` | `Isolation` is frozen and equal by value |
| — | added | `P::test_the_modes_and_the_requests_are_four_names_each` | `LauncherMode` and `IsolationRequest`, each its four names in order |
| — | added | `E::test_probe_timed_out_names_the_seconds_and_is_a_timeout` | `ProbeTimedOutError`: `.seconds`, the message, a `TimeoutError` and so an `OSError` |
| — | added | `S::test_the_default_timeout_is_ten_seconds` | `PROBE_TIMEOUT` is 10 s and is `SubprocessProbeRunner`'s default |
```

(Plus the `test_launcher_form.py` row if Task 1 Step 12 created that file.)

- [ ] **Step 6: Update `## Added`**

Replace:
```
The four `added` rows of `## Tests`: none has an `am` test behind it.
```
with:
```
The nine `added` rows of `## Tests`: none has an `am` test behind it.
```
(`ten` if the `test_launcher_form.py` row was added.)

- [ ] **Step 7: Check the counts of `test_launcher.md`**

Run:
```bash
grep -cE '^\| `test_.*:[0-9]+` \|' docs/project/engine-test-map/test_launcher.md
grep -cE '^\| `test_.*:[0-9]+` \| left \|' docs/project/engine-test-map/test_launcher.md
grep -cE '^\| — \| added \|' docs/project/engine-test-map/test_launcher.md
grep -c 'card 03.3.2.2' docs/project/engine-test-map/test_launcher.md
```
Expected: `61`, `3`, `9` (or `10`), `0`.

- [ ] **Step 8: Update `README.md`, `## Milestone 3: the files mapped`**

Replace:
```
| [test_launcher.md](test_launcher.md) | `tests/harness/test_launcher.py` | `6d5a7649` | 61 | 18 | 43 | 4 |
| **Total** | | | 100 | 52 | 48 | 12 |
```
with:
```
| [test_launcher.md](test_launcher.md) | `tests/harness/test_launcher.py` | `6d5a7649`, `1d1405df` | 61 | 58 | 3 | 9 |
| **Total** | | | 100 | 92 | 8 | 17 |
```
(With the `test_launcher_form.py` row: Added `10` and total `18`.)

- [ ] **Step 9: Update `README.md`, `## Milestone 3: findings`**

After the `test_launcher.md` Finding 1 entry (ending `[test_launcher.md, Finding 1](test_launcher.md#findings)`), add (blank line before it):

```
2. `IsolationService.probe`'s refusal of a mode other than `bwrap` or `unshare` cannot be reached through the
   controller. Closed by card `5b8bca8a`. [test_launcher.md, Finding 2](test_launcher.md#findings)
```

- [ ] **Step 10: Update `README.md`, `## Not yet brought over`**

Replace the owner-3 source row:
```
| 3, `harness` | `harness/launcher.py` from `BWRAP_PREFIX` (l. 183) on, `argv_guard.py`, `detach.py`, `locks.py`, `paths.py`'s `project_lock_path` |
```
with:
```
| 3, `harness` | `argv_guard.py`, `detach.py`, `locks.py`, `paths.py`'s `project_lock_path` |
```

Replace the owner-3 test row:
```
| 3 | `tests/harness/test_launcher.py`, `tests/test_argv_guard.py`, `tests/test_detach.py`, `tests/test_locks.py`, `tests/lockhelpers.py` (helper) |
```
with:
```
| 3 | `tests/test_argv_guard.py`, `tests/test_detach.py`, `tests/test_locks.py`, `tests/lockhelpers.py` (helper) |
```

Replace:
```
Milestone 3 brought over: `harness/claude_limits.py`, `harness/base.py`, `harness/claude.py` and `harness/registry.py`
in full, `harness/limits.py`'s `read_tail` and `TAIL_BYTES` (so `harness/limits.py` is now brought over in full), and
`harness/launcher.py` up to `run_direct` (l. 1-181), without the alias `_kill_tree`.
```
with:
```
Milestone 3 brought over: `harness/claude_limits.py`, `harness/base.py`, `harness/claude.py` and `harness/registry.py`
in full, `harness/limits.py`'s `read_tail` and `TAIL_BYTES` (so `harness/limits.py` is now brought over in full), and
`harness/launcher.py` in full but the alias `_kill_tree` and `clear_probe_cache`.
```

- [ ] **Step 11: Run the map meta-tests and the gates**

Run:
```bash
uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green. A reported reference (`R::test_...: no function ...`) means a name in Step 5 differs from the test file: fix the map row to the test's real name.

- [ ] **Step 12: Commit**

```bash
git add docs/project/engine-test-map/test_launcher.md docs/project/engine-test-map/README.md
git commit -m "docs: test map of am's test_launcher.py, the isolation modes and the probe (card 1d1405df)"
```

---

## Self-review (done while writing)

- **Spec coverage.** B1 → Task 1 (`published.py`, T6); B2 → Task 1 (`launcher_form.py`, through T1-T5); B3 → Task 1 (T1-T5, the order by T5's `empty-container`/`empty-docker`); B4 → Task 2 (T8-T11); B5 → Task 2 (T12-T14); B6 → Task 1 (T7); B7 → Task 4 (port, fake); B8 → Task 4 (T21 rows, T23-T26); B9 → Task 4 (T21, T22, T27); B10 → Task 4 (contract, controller, T21, T27); B11 → Task 3 (T15-T20); B12 → no deviation, none added; B13 → Task 5. Out of scope respected: no `bootstrap/` wiring, no `run.isolation`, no real `bwrap`/`unshare`, nothing under `tests/scenario/`.
- **Placeholders.** None: every code step carries the code; the only conditional is Task 1 Step 12's `test_launcher_form.py`, given in full with its map row and counts.
- **Type consistency.** `LauncherForm.of`/`wrap`, `wrap_argv(mode, argv)`, `IsolatingLauncher(direct, form).run`, `Launchers(direct, bwrap, unshare).get`, `ProbeRunner.run`, `FakeProbeRunner(answers, *, mutates)`, `IsolationService(runner).probe/resolve`, `HarnessController(limits, isolation).resolve_isolation`, `controller(log, clock, runner)` are spelled the same in every task.
- **Review Focus.** Each of the five lines has its test in the owning task (T21 `bwrap-times-out` and T18; T27; T25; T5, T13, T14; T5 and T11).
<!-- task-pipeline: validated -->
