STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 7.2 resources: claim and release, at the ceiling — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the `ClaimSlot` and `ReleaseSlot` use cases of the resources module, for the governor off and for a
limit that is the machine's ceiling, with the per-process project ceiling, wired to the real `FlockSlotFiles`.

**Architecture:** A new `GovernorService` (`application/services/governor_service.py`) holds the shared
`MachineService` and the `SlotFiles` port; it reads the machine config and facts, takes the class's ceiling as its
limit and asks the slot files for a slot with a `decide` callback. `ResourcesController` gains `claim` and `release`
and turns a `MachineConfigError` into `SlotRefused`. `build_app` wires `FlockSlotFiles(data_dir / "governor" /
"slots", FlockFiles())` into `ResourcesPorts.slots`.

**Tech Stack:** Python 3.13, frozen dataclasses, `fcntl.flock` (through `FlockSlotFiles`, card 7.1), pytest
integration tier over `build_app`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/7-2-resources-claim-and-51b5a47e.md` (prepended in full below, then the plan).

---

## The spec

# 7.2 resources: claim and release, at the ceiling — design spec

Card `51b5a47e`, milestone M08 (run ergonomics, recut). Parent design:
`docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (below: "parent spec");
parent plan: `docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 7.2 (lines
712-743; below: "parent plan").

### 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit, and the whole suite with
the run's temp folder on disk does not fit in it. Run only the test files this spec names, plus `uv run ruff check`
and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.

The tests a step may run in this card:

- `tests/modules/resources/application/test_claim_slot.py`
- `tests/modules/resources/application/test_release_slot.py`
- `tests/modules/resources/application/test_show_resources.py` (its helpers move, section 6, and the controller it
  builds gains a service)
- `tests/modules/resources/adapters/test_flock_slot_files.py` (the adapter now wired; it is not changed)

### 1. Goal

A step of a run will, from card 8.x on, ask the resources module for a slot before it starts and give it back when it
ends. This card builds the two use cases that do that, `ClaimSlot` and `ReleaseSlot`, for the governor switched off
and for `fixed` mode, where the limit of a class is the machine's ceiling (parent spec 8.7, lines 353-362), with the
per-process project ceiling (parent spec 8.2, lines 247-250). No caller in `runs` uses them yet.

### 2. Inherited constraints

- Two classes of slot, `agent` and `gate`, counted apart, against limits shared by every process of the user.
- `UNLIT_RESOURCES=off` (`Settings.resources` is `False`): the steps of that process take no slot and are not counted.
- `fixed` mode: the limit is the ceiling, slots are counted machine-wide, no sample is taken, no event is emitted.
- The project ceiling counts the slots this process holds in the class: a claim is granted only when the
  machine-wide count is under the limit **and** this process holds fewer slots of the class than the project's
  ceiling.
- A machine file that breaks a rule is not read as its defaults: the first claim answers the file and the key.
  `gates_max = "two"` must fail naming the file and the key, not run ungoverned.
- A slot is a file `<data dir>/governor/slots/<class>/<n>.lock`; a claim takes `<class>/gate.lock` without waiting,
  and "not taken" means "try at the next poll". The adapter `FlockSlotFiles` (card 7.1) already does this; this card
  wires it with the folder `settings.data_dir / "governor" / "slots"`.
- Parent plan Global Constraints: at most about 300 changed lines; `uv run xarch where <path>` before creating a file;
  a port is named by another file of the app in the same card; no `#` comments in `unlit/` or `tests/`; docstrings
  state the contract only; tests fake only the edges and write `/proc` and `/sys` as files under `Settings.host_root`;
  no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited; nothing
  under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1; temporary files only through
  `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; no test asserts on the wall clock.

### 3. The contract

Commands (`contract/commands.py`): `ClaimSlot(kind: SlotKind, ceiling: int | None = None)`, `ReleaseSlot(hold: int)`.
`SlotKind` in the contract is its own `Literal["agent", "gate"]`.

Results (`contract/results.py`): `LimitChanged(kind: str, old: int | None, new: int, reason: str, inputs: dict[str,
object])` (never produced in this card); `SlotGranted(hold: int, changes: tuple[LimitChanged, ...] = ())` (`hold`
`0` = no slot taken); `SlotWithheld(limit: int, running: int, reason: str, changes: tuple[LimitChanged, ...] = ())`;
`SlotRefused(kind: str, message: str)`; `SlotReleased()`; `SlotUnknown(hold: int)`. Unions
`ClaimSlotResult = SlotGranted | SlotWithheld | SlotRefused`, `ReleaseSlotResult = SlotReleased | SlotUnknown`.

Controller: `claim(cmd: ClaimSlot) -> ClaimSlotResult`, `release(cmd: ReleaseSlot) -> ReleaseSlotResult`, next to
`show`; built with the `MachineService` and a new `GovernorService`.

### 4. Behavior

**Claim, governor off:** `SlotGranted(0)`; the machine file and host files are not read, no slot file or folder is
created, nothing is locked.

**Claim, governor on:**

1. `MachineService.config()`; a `MachineConfigError` gives `SlotRefused("MachineConfigError",
   error.at(config_path))`, no slot touched; the config is read again at the next claim.
2. The limit is `ceilings(config, machine.facts()).of(kind)`; `adaptive` is treated as `fixed`; no sample.
3. `slots.claim(kind, span=limit, decide)`, `decide(running)` = `running < limit and (ceiling is None or
   slots.held(kind) < ceiling)`.
4. `(hold, running)` → `SlotGranted(hold)`; `(None, None)` → `SlotWithheld(limit, -1, "busy")`; `(None, running)`
   with `running >= limit` → `SlotWithheld(limit, running, "limit")`; otherwise →
   `SlotWithheld(limit, running, "project ceiling")`. Both forbidding → `"limit"`. `changes` is always `()`. A
   `ceiling` of 0 or below is never satisfied. `SlotLocksUnavailable` propagates.

**Release:** `ReleaseSlot(0)` → `SlotReleased()`, nothing touched, governor on or off. Any other hold:
`slots.release(hold)`: `True` → `SlotReleased()`, `False` → `SlotUnknown(hold)`. Released twice → `SlotUnknown`.
Governor off: any hold other than 0 is `SlotUnknown`. Reads no config, takes no sample.

### 5. Wiring

`ResourcesPorts` gains `slots: SlotFiles` (docstring says "services"); `_resources` builds `FlockSlotFiles(...)`, one
`MachineService` shared by the controller and `GovernorService(machine, slots, governed=settings.resources)`, and
`ResourcesController(machine_service, governor_service)`. Building the app creates no folder and takes no lock.

### 6. Tests

Integration tier, `tests/modules/resources/application/`, through `wired_app` / `App.resources`, real
`FlockSlotFiles` on files in the sandbox, real machine file at `SANDBOX / "config" / "config.toml"`. Every test is a
`pytest.param` row whose `id` is its name. `CONFIG`, `BROKEN`, `write_config` move into `host_files.py`.
`FIXED(agents, gates)` = `version = 1\n[resources]\nmode = "fixed"\nagents_max = <agents>\ngates_max = <gates>\n`.

`test_claim_slot.py` rows: `the governor off grants without a file`, `the first claim is granted`,
`a claim at the machine's ceiling is withheld`, `a release lets the next claim through`,
`a project ceiling counts this process's own slots`, `the two classes are counted apart`,
`a broken machine file refuses the claim`, `a claim while the gate lock is held elsewhere is busy`.

`test_release_slot.py` rows: `a held slot is released`, `an unknown hold`, `the hold of the governor off`,
`a hold released twice is unknown the second time`.

(Full tables: see the spec file; every row is reproduced as code in Task 1 below.)

### 7. Review focus

1. Gate lock held elsewhere → `busy`, `running = -1`. 2. Machine file typo → refused naming file and key, no slot
file created. 3. Hold released twice → second is `SlotUnknown`, a later claim's slot not freed. 4. Limit and project
ceiling both reached → `"limit"`. 5. Governor off with a broken machine file → granted, file not read.

### 8. Out of scope

Adaptive mode, sampling, ring, admission, `memory` reason, `LimitChanged` values, `SlotLocksUnavailable` handling
(7.3); `ShowResources` slots (7.4); profile ceiling and `gate_nice`; any `runs` caller (8.x); changes to
`FlockSlotFiles` or `SlotFiles`.

### 9. Delivery

Create `unlit/modules/resources/application/services/governor_service.py`; modify `application/controller.py`,
`contract/commands.py`, `contract/results.py`, `contract/__init__.py`, `unlit/bootstrap/app.py`,
`unlit/bootstrap/ports.py`, `tests/modules/resources/application/host_files.py`, `test_show_resources.py`; create
`test_claim_slot.py` and `test_release_slot.py`. About 300 changed lines. Commit message:
`feat(resources): a step claims and releases a slot, machine-wide`.

---

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, `tests/` or any whole folder; run only the four test files named in
  spec section 0, plus `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines (code and tests; the plan not counted).
- Run `uv run xarch where <path>` before creating a file.
- A port is named by another file of the app in the same card (`SlotFiles` is named by `governor_service.py` and
  `bootstrap/ports.py`).
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay).
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- Tests fake only the edges; no new `Fake*` class; the slot files run for real in the sandbox.
- Do not edit `architecture/unlit/unlit.yaml`, the guards, `tests/architecture/`, anything under `tests/scenario/`,
  `tests/recordings/`, or `FlockSlotFiles` / the `SlotFiles` port.
- No workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; never `/tmp` by name.
- No test asserts on the wall clock.
- Line length 140 (`ruff.toml`); public functions declare their return type (`ANN201`).
- Never `pkill`/`killall`/pattern `kill`; stop a stuck test with `timeout 300 uv run pytest ...`.
- Never loosen a guard, a gate or an existing test; no test of `test_show_resources.py` is renamed or removed.

## Review Focus

1. **The gate lock held by another descriptor** (`busy`): withheld with `running = -1`, not granted, not an error —
   pinned by `a claim while the gate lock is held elsewhere is busy` (Task 1, Step 3).
2. **A machine file with a typo** (`gates_max = "two"`): refused naming the file and the key, before any slot folder
   is made, never run ungoverned — pinned by `a broken machine file refuses the claim` (Task 1, Step 3); and once the
   file is fixed the next claim is granted without a restart — pinned by the added row
   `a fixed machine file is used at the next claim` (Task 1, Step 3).
3. **A hold released twice** (a step's cleanup run twice): the second release is `SlotUnknown` and a later claim's
   slot stays held — pinned by `a hold released twice is unknown the second time` (Task 1, Step 4), whose `given`
   takes a second slot after the first release so that the stray release could only free that one.
4. **Both the limit and the project ceiling reached**: the reason is `"limit"` — pinned by the added row
   `the limit and the project ceiling both reached give the limit` (Task 1, Step 3).
5. **The governor off**: with a broken machine file the claim is granted and nothing is made — pinned by
   `the governor off grants without a file` (Task 1, Step 3); and a hold it never gave is `SlotUnknown` — pinned by
   the added row `a hold the governor off never gave is unknown` (Task 1, Step 4). A `ceiling` of 0 is always withheld
   — pinned by the added row `a project ceiling of zero never grants` (Task 1, Step 3).

---

## File structure

| File | Responsibility |
|---|---|
| `unlit/modules/resources/contract/commands.py` | `SlotKind`, `ClaimSlot`, `ReleaseSlot` next to `ShowResources` |
| `unlit/modules/resources/contract/results.py` | `LimitChanged`, `SlotGranted`, `SlotWithheld`, `SlotRefused`, `SlotReleased`, `SlotUnknown`, the two unions |
| `unlit/modules/resources/contract/__init__.py` | exports the new names |
| `unlit/modules/resources/application/services/governor_service.py` (new) | `GovernorService.claim` / `.release`: config → ceiling → slot files → result |
| `unlit/modules/resources/application/controller.py` | `claim` / `release`; `MachineConfigError` → `SlotRefused` |
| `unlit/bootstrap/ports.py` | `ResourcesPorts.slots: SlotFiles` |
| `unlit/bootstrap/app.py` | wires `FlockSlotFiles` and `GovernorService` |
| `tests/modules/resources/application/host_files.py` | gains `CONFIG`, `BROKEN`, `write_config` (moved) and `fixed` |
| `tests/modules/resources/application/test_show_resources.py` | imports the moved helpers; otherwise unchanged |
| `tests/modules/resources/application/test_claim_slot.py` (new) | the claim table |
| `tests/modules/resources/application/test_release_slot.py` (new) | the release table |

One task: the claim table needs `ReleaseSlot` (`a release lets the next claim through`) and the release table needs
`ClaimSlot`, so neither use case is testable alone; the spec gives one commit message.

---

### Task 1: Claim and release a slot, machine-wide

**Files:**
- Modify: `tests/modules/resources/application/host_files.py` (whole file, 17 lines)
- Modify: `tests/modules/resources/application/test_show_resources.py` (imports) and the `CONFIG`/`BROKEN` and `write_config` definitions (remove; found by their text, not by line)
- Create: `tests/modules/resources/application/test_claim_slot.py`
- Create: `tests/modules/resources/application/test_release_slot.py`
- Modify: `unlit/modules/resources/contract/commands.py` (whole file)
- Modify: `unlit/modules/resources/contract/results.py` (whole file)
- Modify: `unlit/modules/resources/contract/__init__.py` (whole file)
- Create: `unlit/modules/resources/application/services/governor_service.py`
- Modify: `unlit/modules/resources/application/controller.py` (whole file)
- Modify: `unlit/bootstrap/ports.py:23-25` (imports) and `:80-86` (`ResourcesPorts`)
- Modify: `unlit/bootstrap/app.py:53` and `:99-103` (imports) and `:326-337` (`_resources`)

**Interfaces:**
- Consumes (existing, do not change):
  - `MachineService.config() -> MachineConfig` (raises `MachineConfigError`), `MachineService.facts() -> HostFacts`,
    `MachineService.config_path: str` — `unlit/modules/resources/application/services/machine_service.py`
  - `ceilings(config: MachineConfig, facts: HostFacts) -> Ceilings`, `Ceilings.of(kind) -> int` —
    `application/logic/ceilings.py`, `domain/limits.py`
  - `SlotFiles.claim(kind, span: int, decide: Callable[[int], bool]) -> tuple[int | None, int | None]`,
    `SlotFiles.release(hold: int) -> bool`, `SlotFiles.held(kind) -> int` — `application/ports/slot_files.py`
  - `FlockSlotFiles(folder: Path, flocks: FlockFiles)` — `adapters/flock_slot_files.py`; `FlockFiles()` —
    `unlit/infra/file_lock.py`
  - `MachineConfigError.at(path: str) -> str` — `domain/errors.py`
  - `wired_app(*, governed: bool)` via `tests/modules/resources/application/wired.py:controller(*, governed: bool)
    -> ResourcesController`; `DATA`, `SANDBOX` from `tests/fakes/edges.py`
- Produces (for cards 7.3, 7.4, 8.x):
  - `unlit.modules.resources.contract`: `SlotKind`, `ClaimSlot`, `ReleaseSlot`, `LimitChanged`, `SlotGranted`,
    `SlotWithheld`, `SlotRefused`, `SlotReleased`, `SlotUnknown`, `ClaimSlotResult`, `ReleaseSlotResult`
  - `GovernorService(machine: MachineService, slots: SlotFiles, governed: bool)` with
    `claim(cmd: ClaimSlot) -> SlotGranted | SlotWithheld` and `release(cmd: ReleaseSlot) -> SlotReleased | SlotUnknown`
    (`release` is only called with a hold other than `NO_SLOT`; the controller answers `SlotReleased()` for 0)
  - `ResourcesController(service: MachineService, governor: GovernorService)` with `claim(cmd: ClaimSlot) ->
    ClaimSlotResult` and `release(cmd: ReleaseSlot) -> ReleaseSlotResult`
  - `ResourcesPorts.slots: SlotFiles`
  - test helpers in `host_files.py`: `CONFIG: Path`, `BROKEN: str`, `write_config(text: str | None) -> None`,
    `fixed(agents: int, gates: int) -> str`

- [ ] **Step 1: Check where the new files go**

Run:

```bash
uv run xarch where unlit/modules/resources/application/services/governor_service.py
uv run xarch where tests/modules/resources/application/test_claim_slot.py
uv run xarch where tests/modules/resources/application/test_release_slot.py
```

Expected: the service is `application/services/ in module 'resources'` (may import its module's services, logic,
domain, ports, contract; no `os.environ`, no `Path.cwd`/`resolve`); both tests are `test, integration tier` mirroring
`application/controller.py`, allowed to import `tests/fakes/` and `bootstrap/`.

- [ ] **Step 2: Move the machine-file helpers into `host_files.py`**

Replace the whole of `tests/modules/resources/application/host_files.py` with:

```python
"""The host files and the machine file a test's machine has, written under the wired app's host root and config
folder."""
from collections.abc import Mapping
from pathlib import Path

from tests.fakes.edges import SANDBOX

HOST: Path = SANDBOX / "host"
"""The host root of `wired_app()`: `/proc/meminfo` is read from `HOST / "proc/meminfo"`."""

CONFIG: Path = SANDBOX / "config" / "config.toml"
"""The machine file of `wired_app()`."""

BROKEN = 'version = 1\n[resources]\ngates_max = "two"\n'
"""A machine file whose `resources.gates_max` breaks a rule."""


def write_host(root: Path, files: Mapping[str, str]) -> None:
    """Write each relative path of `files` under `root` with its text, making the folders it needs."""
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def write_config(text: str | None) -> None:
    """Write `text` as the machine file, making its folder; `None` writes nothing."""
    if text is not None:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(text, encoding="utf-8")


def fixed(agents: int, gates: int) -> str:
    """A machine file of `fixed` mode whose ceilings are `agents` agents and `gates` gates."""
    return f'version = 1\n[resources]\nmode = "fixed"\nagents_max = {agents}\ngates_max = {gates}\n'
```

In `tests/modules/resources/application/test_show_resources.py`:

1. Replace the import line

```python
from tests.modules.resources.application.host_files import HOST, write_host
```

with

```python
from tests.modules.resources.application.host_files import BROKEN, CONFIG, HOST, write_config, write_host
```

2. Delete these lines (now in `host_files.py`):

```python
CONFIG: Path = SANDBOX / "config" / "config.toml"
"""The machine file of `wired_app()`."""

BROKEN = 'version = 1\n[resources]\ngates_max = "two"\n'

```

and

```python
def write_config(text: str | None) -> None:
    """Write `text` as the machine file, making its folder; `None` writes nothing."""
    if text is not None:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(text, encoding="utf-8")


```

3. `SANDBOX` is then unused in `test_show_resources.py`: delete the line `from tests.fakes.edges import SANDBOX`.
   Keep `from pathlib import Path` (still used by `test_the_temp_folder_checked_is_the_one_of_the_settings`).

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/test_show_resources.py && uv run ruff check tests/modules/resources/application`
Expected: all tests of `test_show_resources.py` PASS, ruff `All checks passed!`.

- [ ] **Step 3: Write the failing claim table**

Create `tests/modules/resources/application/test_claim_slot.py`:

```python
"""Use case: claim a slot of a class before a step starts."""
import contextlib
import fcntl
import os
from collections.abc import Iterator

import pytest

from tests.fakes.edges import DATA
from tests.modules.resources.application.host_files import BROKEN, CONFIG, fixed, write_config
from tests.modules.resources.application.wired import controller
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import ClaimSlot, ReleaseSlot, SlotGranted, SlotRefused, SlotWithheld

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""

GATE_LOCK = GOVERNOR / "slots" / "gate" / "gate.lock"
"""The gate lock of the `gate` class."""


def nothing(resources: ResourcesController) -> None:
    """Claim nothing before the claim of the test."""


def one_gate_claim(resources: ResourcesController) -> None:
    """Claim one `gate` slot."""
    resources.claim(ClaimSlot("gate"))


def one_gate_claim_released(resources: ResourcesController) -> None:
    """Claim one `gate` slot and give it back."""
    resources.release(ReleaseSlot(resources.claim(ClaimSlot("gate")).hold))


def one_gate_claim_under_a_ceiling_of_one(resources: ResourcesController) -> None:
    """Claim one `gate` slot under a project ceiling of one."""
    resources.claim(ClaimSlot("gate", ceiling=1))


def a_refused_claim_then_the_file_fixed(resources: ResourcesController) -> None:
    """Claim a `gate` slot over the machine file as it is, then write a good machine file."""
    resources.claim(ClaimSlot("gate"))
    write_config(fixed(2, 1))


@contextlib.contextmanager
def gate_lock_held_elsewhere() -> Iterator[None]:
    """Hold the `gate` class's gate lock through a descriptor of the test's own while the block runs."""
    GATE_LOCK.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(GATE_LOCK, os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": False, "config": BROKEN}, ClaimSlot("gate"), SlotGranted(0),
                 id="the governor off grants without a file"),
    pytest.param({"governed": True, "config": fixed(2, 1)}, ClaimSlot("gate"), SlotGranted(1),
                 id="the first claim is granted"),
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": one_gate_claim}, ClaimSlot("gate"),
                 SlotWithheld(1, 1, "limit"),
                 id="a claim at the machine's ceiling is withheld"),
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": one_gate_claim_released}, ClaimSlot("gate"),
                 SlotGranted(2),
                 id="a release lets the next claim through"),
    pytest.param({"governed": True, "config": fixed(2, 4), "seed": one_gate_claim_under_a_ceiling_of_one},
                 ClaimSlot("gate", ceiling=1), SlotWithheld(4, 1, "project ceiling"),
                 id="a project ceiling counts this process's own slots"),
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": one_gate_claim_under_a_ceiling_of_one},
                 ClaimSlot("gate", ceiling=1), SlotWithheld(1, 1, "limit"),
                 id="the limit and the project ceiling both reached give the limit"),
    pytest.param({"governed": True, "config": fixed(2, 4)}, ClaimSlot("gate", ceiling=0),
                 SlotWithheld(4, 0, "project ceiling"),
                 id="a project ceiling of zero never grants"),
    pytest.param({"governed": True, "config": fixed(1, 1), "seed": one_gate_claim}, ClaimSlot("agent"),
                 SlotGranted(2),
                 id="the two classes are counted apart"),
    pytest.param({"governed": True, "config": BROKEN}, ClaimSlot("gate"),
                 SlotRefused("MachineConfigError",
                             f'{CONFIG}: resources.gates_max: must be an integer from 1 to 64 or "auto"'),
                 id="a broken machine file refuses the claim"),
    pytest.param({"governed": True, "config": BROKEN, "seed": a_refused_claim_then_the_file_fixed}, ClaimSlot("gate"),
                 SlotGranted(1),
                 id="a fixed machine file is used at the next claim"),
    pytest.param({"governed": True, "config": fixed(2, 1), "around": gate_lock_held_elsewhere}, ClaimSlot("gate"),
                 SlotWithheld(1, -1, "busy"),
                 id="a claim while the gate lock is held elsewhere is busy"),
])
def test_claim_slot(given, when, then):
    write_config(given["config"])
    resources = controller(governed=given["governed"])
    given.get("seed", nothing)(resources)

    with given.get("around", contextlib.nullcontext)():
        claimed = resources.claim(when)

    assert claimed == then


def test_the_governor_off_makes_no_governor_folder():
    write_config(BROKEN)

    assert controller(governed=False).claim(ClaimSlot("gate")) == SlotGranted(0)
    assert not GOVERNOR.exists()


def test_a_broken_machine_file_makes_no_governor_folder():
    write_config(BROKEN)

    assert isinstance(controller(governed=True).claim(ClaimSlot("gate")), SlotRefused)
    assert not GOVERNOR.exists()
```

Each `then` is the claim's result alone: the `scenario-coverage` guard of `xarch check --strict` reads the `then`
column for a bare `Result` variant, so a tuple (result, folder flag) in it fails the guard. The two "no governor folder"
facts are the two standalone tests at the end of the file. Holds are numbered from 1 by each app's slot files and each
row builds a fresh app in an emptied sandbox (the `conftest.py` there), so the holds are exact. In `the two classes are
counted apart` the agent claim's hold is 2 because the hold counter is shared by both classes of one app.

- [ ] **Step 4: Write the failing release table**

Create `tests/modules/resources/application/test_release_slot.py`:

```python
"""Use case: give back the slot of a step that ended."""
import pytest

from tests.fakes.edges import DATA
from tests.modules.resources.application.host_files import fixed, write_config
from tests.modules.resources.application.wired import controller
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import ClaimSlot, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""


def nothing(resources: ResourcesController) -> None:
    """Claim nothing before the release of the test."""


def one_gate_claim(resources: ResourcesController) -> None:
    """Claim one `gate` slot."""
    resources.claim(ClaimSlot("gate"))


def released_then_claimed_again(resources: ResourcesController) -> None:
    """Claim one `gate` slot (hold 1), give it back, and claim another (hold 2)."""
    resources.release(ReleaseSlot(resources.claim(ClaimSlot("gate")).hold))
    resources.claim(ClaimSlot("gate"))


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": one_gate_claim}, ReleaseSlot(1), SlotReleased(),
                 id="a held slot is released"),
    pytest.param({"governed": True, "config": fixed(2, 1)}, ReleaseSlot(7), SlotUnknown(7),
                 id="an unknown hold"),
    pytest.param({"governed": False, "config": None, "seed": one_gate_claim}, ReleaseSlot(0), SlotReleased(),
                 id="the hold of the governor off"),
    pytest.param({"governed": False, "config": None}, ReleaseSlot(7), SlotUnknown(7),
                 id="a hold the governor off never gave is unknown"),
    pytest.param({"governed": True, "config": fixed(2, 1), "seed": released_then_claimed_again}, ReleaseSlot(1),
                 SlotUnknown(1),
                 id="a hold released twice is unknown the second time"),
])
def test_release_slot(given, when, then):
    write_config(given["config"])
    resources = controller(governed=given["governed"])
    given.get("seed", nothing)(resources)

    assert resources.release(when) == then


def test_a_hold_released_twice_frees_no_slot_of_a_later_claim():
    write_config(fixed(2, 1))
    resources = controller(governed=True)
    released_then_claimed_again(resources)

    assert resources.release(ReleaseSlot(1)) == SlotUnknown(1)
    assert resources.claim(ClaimSlot("gate")) == SlotWithheld(1, 1, "limit")


def test_a_released_slot_is_free_for_the_next_claim():
    write_config(fixed(2, 1))
    resources = controller(governed=True)
    one_gate_claim(resources)

    assert resources.release(ReleaseSlot(1)) == SlotReleased()
    assert resources.claim(ClaimSlot("gate")) == SlotGranted(2)


def test_the_governor_off_releases_without_a_governor_folder():
    resources = controller(governed=False)
    one_gate_claim(resources)

    assert resources.release(ReleaseSlot(0)) == SlotReleased()
    assert not GOVERNOR.exists()
```

Each `then` is the release's result alone (`scenario-coverage`, as in Step 3). The effects after a release (the next
claim, the governor folder) are the three standalone tests: `a_hold_released_twice_frees_no_slot_of_a_later_claim`
withholds the following claim at the limit of 1, which shows the stray release of hold 1 did not free the slot of
hold 2.

- [ ] **Step 5: Run both tables to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_release_slot.py`
Expected: both FAIL at collection with `ImportError: cannot import name 'ClaimSlot' from 'unlit.modules.resources.contract'`
(both files import `ClaimSlot` first; Python names the first missing name).

- [ ] **Step 6: Add the contract**

Replace the whole of `unlit/modules/resources/contract/commands.py` with:

```python
from dataclasses import dataclass
from typing import Literal

SlotKind = Literal["agent", "gate"]
"""The two classes of slot: an agent step and a gate (verification) step."""


@dataclass(frozen=True)
class ShowResources:
    pass


@dataclass(frozen=True)
class ClaimSlot:
    """Ask for a slot of the class `kind` for one step; `ceiling` is the most slots of the class this process may hold
    at once, `None` for no such ceiling."""

    kind: SlotKind
    ceiling: int | None = None


@dataclass(frozen=True)
class ReleaseSlot:
    """Give back the slot of `hold`, the hold a `SlotGranted` answered."""

    hold: int
```

Replace the whole of `unlit/modules/resources/contract/results.py` with:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class ResourcesShown:
    view: dict[str, object]


@dataclass(frozen=True)
class ResourcesRefused:
    kind: str
    message: str


ShowResourcesResult = ResourcesShown | ResourcesRefused


@dataclass(frozen=True)
class LimitChanged:
    """The limit of the class `kind` went from `old` to `new` for `reason`, judged on `inputs`; `old` is `None` for the
    first limit."""

    kind: str
    old: int | None
    new: int
    reason: str
    inputs: dict[str, object]


@dataclass(frozen=True)
class SlotGranted:
    """The step may start; `hold` is given back to `ReleaseSlot` when it ends, `0` meaning no slot was taken.
    `changes` are the limit changes seen by this claim."""

    hold: int
    changes: tuple[LimitChanged, ...] = ()


@dataclass(frozen=True)
class SlotWithheld:
    """The step must not start now and may ask again later: `running` steps of the class run against its `limit`
    (`-1` when they could not be counted), for `reason`. `changes` are the limit changes seen by this claim."""

    limit: int
    running: int
    reason: str
    changes: tuple[LimitChanged, ...] = ()


@dataclass(frozen=True)
class SlotRefused:
    """The claim cannot be decided; the step fails with `message`."""

    kind: str
    message: str


@dataclass(frozen=True)
class SlotReleased:
    """The hold is given back, or there was nothing to give back."""


@dataclass(frozen=True)
class SlotUnknown:
    """The hold was not given by this process, or is already released; nothing changed."""

    hold: int


ClaimSlotResult = SlotGranted | SlotWithheld | SlotRefused

ReleaseSlotResult = SlotReleased | SlotUnknown
```

Replace the whole of `unlit/modules/resources/contract/__init__.py` with:

```python
from unlit.modules.resources.contract.commands import ClaimSlot, ReleaseSlot, ShowResources, SlotKind
from unlit.modules.resources.contract.results import (
    ClaimSlotResult,
    LimitChanged,
    ReleaseSlotResult,
    ResourcesRefused,
    ResourcesShown,
    ShowResourcesResult,
    SlotGranted,
    SlotRefused,
    SlotReleased,
    SlotUnknown,
    SlotWithheld,
)

__all__ = [
    "ShowResources",
    "ResourcesShown",
    "ResourcesRefused",
    "ShowResourcesResult",
    "SlotKind",
    "ClaimSlot",
    "ReleaseSlot",
    "LimitChanged",
    "SlotGranted",
    "SlotWithheld",
    "SlotRefused",
    "SlotReleased",
    "SlotUnknown",
    "ClaimSlotResult",
    "ReleaseSlotResult",
]
```

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/test_claim_slot.py`
Expected: FAIL — every row with `AttributeError: 'ResourcesController' object has no attribute 'claim'`.

- [ ] **Step 7: Write the governor service**

Create `unlit/modules/resources/application/services/governor_service.py`:

```python
from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.contract import ClaimSlot, ReleaseSlot, SlotGranted, SlotReleased, SlotUnknown, SlotWithheld

NO_SLOT = 0
"""The hold of a claim granted while the governor is off: no slot was taken."""

UNCOUNTED = -1
"""The `running` of a claim withheld because another claim of the class holds its gate lock."""


class GovernorService:
    def __init__(self, machine: MachineService, slots: SlotFiles, governed: bool) -> None:
        self._machine = machine
        self._slots = slots
        self._governed = governed

    def claim(self, cmd: ClaimSlot) -> SlotGranted | SlotWithheld:
        """`SlotGranted(0)` when the governor is off, reading and locking nothing. Otherwise the limit is the class's
        ceiling under `machine.config()` on `machine.facts()`, and a slot is kept when the slots held machine-wide in
        the class are fewer than the limit and this process holds fewer than `cmd.ceiling` of them (any number when it
        is `None`): `SlotGranted(hold)`. Else `SlotWithheld(limit, running, reason)` with `reason` `"busy"` and
        `running` -1 when another claim holds the class's gate lock, `"limit"` when the class is at its limit,
        `"project ceiling"` when only the project ceiling forbids it. Raises the `MachineConfigError` of
        `machine.config()` before any slot file is touched, and `SlotLocksUnavailable` when the slots cannot be
        locked."""
        if not self._governed:
            return SlotGranted(NO_SLOT)
        limit = ceilings(self._machine.config(), self._machine.facts()).of(cmd.kind)
        ceiling = cmd.ceiling

        def decide(running: int) -> bool:
            return running < limit and (ceiling is None or self._slots.held(cmd.kind) < ceiling)

        hold, running = self._slots.claim(cmd.kind, limit, decide)
        if hold is not None:
            return SlotGranted(hold)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy")
        return SlotWithheld(limit, running, "limit" if running >= limit else "project ceiling")

    def release(self, cmd: ReleaseSlot) -> SlotReleased | SlotUnknown:
        """`SlotReleased()` when the slot of `cmd.hold` is given up, and `SlotUnknown(cmd.hold)`, changing nothing, for
        a hold this process did not give or has already released. Reads no config."""
        if self._slots.release(cmd.hold):
            return SlotReleased()
        return SlotUnknown(cmd.hold)
```

- [ ] **Step 8: Give the controller `claim` and `release`**

Replace the whole of `unlit/modules/resources/application/controller.py` with:

```python
from unlit.modules.resources.application.services.governor_service import NO_SLOT, GovernorService
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.contract import (
    ClaimSlot,
    ClaimSlotResult,
    ReleaseSlot,
    ReleaseSlotResult,
    ResourcesRefused,
    ResourcesShown,
    ShowResources,
    ShowResourcesResult,
    SlotRefused,
    SlotReleased,
)
from unlit.modules.resources.domain.errors import MachineConfigError


class ResourcesController:
    def __init__(self, service: MachineService, governor: GovernorService) -> None:
        self._service = service
        self._governor = governor

    def show(self, cmd: ShowResources) -> ShowResourcesResult:
        try:
            return ResourcesShown(self._service.view())
        except MachineConfigError as error:
            return ResourcesRefused("MachineConfigError", error.at(self._service.config_path))

    def claim(self, cmd: ClaimSlot) -> ClaimSlotResult:
        try:
            return self._governor.claim(cmd)
        except MachineConfigError as error:
            return SlotRefused("MachineConfigError", error.at(self._service.config_path))

    def release(self, cmd: ReleaseSlot) -> ReleaseSlotResult:
        if cmd.hold == NO_SLOT:
            return SlotReleased()
        return self._governor.release(cmd)
```

`ResourcesController.release` answers hold 0 itself: with `return self._governor.release(cmd)` as its whole body,
`xarch check --strict` fails on its `pass-through` guard. `NO_SLOT` comes from `governor_service.py`.

- [ ] **Step 9: Wire the slot files and the service in `bootstrap`**

In `unlit/bootstrap/ports.py`, after the line
`from unlit.modules.resources.application.ports.machine_file import MachineFile` add:

```python
from unlit.modules.resources.application.ports.slot_files import SlotFiles
```

and replace `ResourcesPorts` with:

```python
@dataclass(frozen=True)
class ResourcesPorts:
    """The adapters the resources module's services run on, one object each: the very objects they hold."""

    reader: HostReader
    machine_file: MachineFile
    step_costs: StepCosts
    slots: SlotFiles
```

In `unlit/bootstrap/app.py`:

1. Before the line `from unlit.infra.files import LocalFiles` add:

```python
from unlit.infra.file_lock import FlockFiles
```

2. Before the line `from unlit.modules.resources.adapters.folder_host_reader import FolderHostReader` add:

```python
from unlit.modules.resources.adapters.flock_slot_files import FlockSlotFiles
```

3. Before the line `from unlit.modules.resources.application.services.machine_service import MachineService` add:

```python
from unlit.modules.resources.application.services.governor_service import GovernorService
```

4. Replace the body of `_resources` (keep its signature) so the function reads:

```python
def _resources(
    *, settings: Settings, files: LocalFiles, runstore: RunstoreController
) -> tuple[ResourcesPorts, ResourcesController]:
    ports = ResourcesPorts(
        reader=FolderHostReader(files, settings.host_root),
        machine_file=TomlMachineFile(files, settings.config_dir),
        step_costs=RunstoreStepCosts(runstore),
        slots=FlockSlotFiles(settings.data_dir / "governor" / "slots", FlockFiles()),
    )

    machine_service = MachineService(
        ports.reader, ports.machine_file, settings.resources, str(settings.temp_dir), ports.step_costs
    )
    governor_service = GovernorService(machine_service, ports.slots, governed=settings.resources)

    return ports, ResourcesController(machine_service, governor_service)
```

(`FlockSlotFiles.__init__` opens nothing and creates no folder, so building the app still makes nothing.)

- [ ] **Step 10: Run the card's tests to verify they pass**

Run:

```bash
timeout 600 uv run pytest -q tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_release_slot.py tests/modules/resources/application/test_show_resources.py tests/modules/resources/adapters/test_flock_slot_files.py
```

Expected: all PASS (11 rows and 2 tests of `test_claim_slot`, 5 rows and 3 tests of `test_release_slot`, every test of `test_show_resources` and
`test_flock_slot_files` as before). If `the two classes are counted apart` shows a hold other than 2, the hold counter
is per class: re-read `FlockSlotFiles.claim` (`self._last` is shared) rather than changing the expectation.

- [ ] **Step 11: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and xarch clean. If ruff reports `I001` (import order) in a touched file, run
`uv run ruff check --fix <that file>` and re-run. If xarch's dead-code guard reports a name as untested, the name is
in the four test files above through the controller; re-check the import of that name rather than loosening a guard.

- [ ] **Step 12: Count the changed lines**

Run: `git add -N tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_release_slot.py unlit/modules/resources/application/services/governor_service.py && git diff --stat`
Expected: about 300 changed lines in all (plan not counted).

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/resources/contract/commands.py unlit/modules/resources/contract/results.py \
  unlit/modules/resources/contract/__init__.py \
  unlit/modules/resources/application/services/governor_service.py \
  unlit/modules/resources/application/controller.py \
  unlit/bootstrap/ports.py unlit/bootstrap/app.py \
  tests/modules/resources/application/host_files.py \
  tests/modules/resources/application/test_show_resources.py \
  tests/modules/resources/application/test_claim_slot.py \
  tests/modules/resources/application/test_release_slot.py
git commit -m "feat(resources): a step claims and releases a slot, machine-wide"
```

---

## Self-review (against the spec)

- **Spec coverage:** §3 contract → Step 6; §4.1 claim (off, config refusal, ceiling as limit, decide, the four answer
  rows, `"limit"` first, ceiling ≤ 0) → Steps 7-8, rows of Step 3; config re-read after a fix → row
  `a fixed machine file is used at the next claim`; `SlotLocksUnavailable` propagates (not caught in Step 7/8);
  §4.2 release (0, known, unknown, twice, governor off) → Step 7 `release`, rows of Step 4; §5 wiring → Step 9;
  §6 helpers moved → Step 2, every spec row present by its exact id in Steps 3-4; §0 step limit → first line and
  every Run command; §9 files and commit message → Steps 2-13.
- **Additions beyond the spec's tables:** three claim rows (both limits reached, ceiling zero, file fixed) and one
  release row (governor off, unknown hold) pin Review Focus lines; the release table also
  asserts a following claim and the governor folder, and its "released twice" row takes a second slot after the
  first release, so the stray second release is shown to free nothing. No spec row is changed in what it claims.
- **Placeholders:** none; every code step has its full code.
- **Type consistency:** `GovernorService(machine, slots, governed)`, `claim(cmd) -> SlotGranted | SlotWithheld`,
  `release(cmd) -> SlotReleased | SlotUnknown`, `ResourcesController(service, governor)`, `ResourcesPorts.slots`,
  `fixed(agents, gates)`, `write_config`, `CONFIG`, `BROKEN` are used with the same names in every step.
<!-- task-pipeline: validated -->
