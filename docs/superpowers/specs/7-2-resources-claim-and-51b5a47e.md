# 7.2 resources: claim and release, at the ceiling — design spec

Card `51b5a47e`, milestone M08 (run ergonomics, recut). Parent design:
`docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (below: "parent spec");
parent plan: `docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 7.2 (lines
712-743; below: "parent plan").

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit, and the whole suite with
the run's temp folder on disk does not fit in it. Run only the test files this spec names, plus `uv run ruff check`
and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.

The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

The tests a step may run in this card:

- `tests/modules/resources/application/test_claim_slot.py`
- `tests/modules/resources/application/test_release_slot.py`
- `tests/modules/resources/application/test_show_resources.py` (its helpers move, section 6, and the controller it
  builds gains a service)
- `tests/modules/resources/adapters/test_flock_slot_files.py` (the adapter now wired; it is not changed)

## 1. Goal

A step of a run will, from card 8.x on, ask the resources module for a slot before it starts and give it back when it
ends. This card builds the two use cases that do that, `ClaimSlot` and `ReleaseSlot`, for the governor switched off
and for `fixed` mode, where the limit of a class is the machine's ceiling (parent spec 8.7, lines 353-362), with the
per-process project ceiling (parent spec 8.2, lines 247-250). No caller in `runs` uses them yet.

## 2. Inherited constraints

- Two classes of slot, `agent` and `gate`, counted apart, against limits shared by every process of the user (parent
  spec 8.1, lines 190-199).
- `UNLIT_RESOURCES=off` (`Settings.resources` is `False`): the steps of that process take no slot and are not counted
  (parent spec 8.2, lines 224-225; 8.7 table row "off", line 359).
- `fixed` mode: the limit is the ceiling, slots are counted machine-wide, no sample is taken, no event is emitted
  (parent spec 8.7, line 358).
- The project ceiling counts the slots this process holds in the class: a claim is granted only when the
  machine-wide count is under the limit **and** this process holds fewer slots of the class than the project's
  ceiling (parent spec 8.2, lines 247-250; 9.1 step 2, lines 398-399).
- A machine file that breaks a rule is not read as its defaults: the first claim answers the file and the key
  (parent spec 8.2, lines 241-242). Parent plan Review Focus 2 (line 48): `gates_max = "two"` must fail naming the
  file and the key, not run ungoverned.
- A slot is a file `<data dir>/governor/slots/<class>/<n>.lock`; a claim takes `<class>/gate.lock` without waiting,
  and "not taken" means "try at the next poll" (parent spec 9.1, lines 389-400). The adapter `FlockSlotFiles`
  (card 7.1) already does this; this card wires it with the folder `settings.data_dir / "governor" / "slots"`.
- Parent plan Global Constraints (lines 20-42): at most about 300 changed lines; `uv run xarch where <path>` before
  creating a file; a port is named by another file of the app in the same card; no `#` comments in `unlit/` or
  `tests/`; docstrings state the contract only; tests fake only the edges and write `/proc` and `/sys` as files under
  `Settings.host_root`; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/`
  are not edited; nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1; temporary
  files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; no test asserts on the wall
  clock.

## 3. The contract (what callers can rely on)

All are frozen dataclasses exported from `unlit.modules.resources.contract`.

Commands (`contract/commands.py`):

| Name | Fields |
|---|---|
| `ClaimSlot` | `kind: SlotKind`, `ceiling: int \| None = None` |
| `ReleaseSlot` | `hold: int` |

`SlotKind` in the contract is `Literal["agent", "gate"]`. `xarch where unlit/modules/resources/contract/commands.py`
allows the contract to import only `contract/`, `domain/values:*Id`, `domain/published` and `kernel/`, so the contract
defines its own alias with the same two values instead of importing `domain/limits.SlotKind`.

Results (`contract/results.py`):

| Name | Fields | Meaning |
|---|---|---|
| `LimitChanged` | `kind: str`, `old: int \| None`, `new: int`, `reason: str`, `inputs: dict[str, object]` | a change of a class's limit; this card never produces one (adaptive mode, card 7.3, does) |
| `SlotGranted` | `hold: int`, `changes: tuple[LimitChanged, ...] = ()` | the step may start; `hold` is given back to `ReleaseSlot`; `0` means "no slot was taken" (governor off) |
| `SlotWithheld` | `limit: int`, `running: int`, `reason: str`, `changes: tuple[LimitChanged, ...] = ()` | the step must not start now; ask again later |
| `SlotRefused` | `kind: str`, `message: str` | the claim cannot be decided; the step fails with `message` |
| `SlotReleased` | (none) | the hold is given back, or there was nothing to give back |
| `SlotUnknown` | `hold: int` | the hold was not given by this process, or is already released |

Unions: `ClaimSlotResult = SlotGranted | SlotWithheld | SlotRefused`; `ReleaseSlotResult = SlotReleased | SlotUnknown`.

Controller (`ResourcesController`): `claim(cmd: ClaimSlot) -> ClaimSlotResult` and
`release(cmd: ReleaseSlot) -> ReleaseSlotResult`, next to the existing `show`. The controller is built with the
`MachineService` and a new `GovernorService`.

## 4. Behavior

### 4.1 Claim

Governor off (`Settings.resources` is `False`):

- `SlotGranted(0)`. The machine file is not read (a broken one is not noticed), the host files are not read, no
  slot file or folder is created, nothing is locked.

Governor on:

1. Read the machine config (`MachineService.config()`). A file that cannot be read, is not TOML or breaks a rule:
   `SlotRefused("MachineConfigError", "<path>: <key>: <message>")`, the text `MachineConfigError.at(config_path)`
   gives, exactly as `ShowResources` refuses (controller, `application/controller.py:10-14`). No slot is touched. The
   config is read again at the next claim, so a fixed file is used without a restart (`MachineService.config` keeps
   only a successful read).
2. The limit of the class is its ceiling: `ceilings(config, machine.facts()).of(kind)`
   (`application/logic/ceilings.py`; the facts are read once, host files that cannot be read are unknown facts).
   This card treats `adaptive` mode as `fixed`; card 7.3 replaces that. No sample is taken.
3. Ask the slot files: `slots.claim(kind, span=limit, decide)`. `decide(running)` says yes when
   `running < limit` and (`ceiling is None` or `slots.held(kind) < ceiling`).
4. Answer:

| Slot files answer | Result |
|---|---|
| `(hold, running)`, `hold` not `None` | `SlotGranted(hold)` |
| `(None, None)`: the class's gate lock is held elsewhere | `SlotWithheld(limit, -1, "busy")` |
| `(None, running)`, `running >= limit` | `SlotWithheld(limit, running, "limit")` |
| `(None, running)`, `running < limit`, the project ceiling reached | `SlotWithheld(limit, running, "project ceiling")` |

When both the limit and the project ceiling forbid the claim, the reason is `"limit"`. `running` counts every slot
held in the class's probe range, this process's own slots included (each slot is held through its own descriptor).
`changes` is always `()` in this card.

A `ceiling` of 0 or below is never satisfied: such a claim is always withheld (`"limit"` or `"project ceiling"`).
Validating the ceiling is the profile's job, not this card's.

`SlotLocksUnavailable` (a folder that cannot be locked) is not handled in this card: it propagates out of `claim`.
Card 7.3 turns it into an in-process grant (parent spec 8.7, line 360).

### 4.2 Release

- `ReleaseSlot(0)`: `SlotReleased()`, nothing touched, whether the governor is on or off (0 is the hold of a claim
  made while the governor was off).
- Any other hold: the slot files give it up (`slots.release(hold)`): `True` gives `SlotReleased()`, `False` gives
  `SlotUnknown(hold)` with nothing changed. A hold released twice is `SlotUnknown` the second time. With the
  governor off no hold other than 0 was given, so any other hold is `SlotUnknown`.
- A release reads no config and takes no sample in this card.

## 5. Wiring

- `ResourcesPorts` (`unlit/bootstrap/ports.py:81`) gains `slots: SlotFiles`; its docstring says "services" (now
  two).
- `_resources` (`unlit/bootstrap/app.py:326`) builds `FlockSlotFiles(settings.data_dir / "governor" / "slots",
  FlockFiles())` (`FlockFiles` from `unlit.infra.file_lock`), one `MachineService` shared by the controller and by
  `GovernorService(machine, slots, governed=settings.resources)`, and
  `ResourcesController(machine_service, governor_service)`.
- Building the app creates no folder and takes no lock (the adapter's constructor opens nothing).
- `governor_service.py` lives in `application/services/` (`xarch where`: may import its module's services, logic,
  domain, ports and contract; no `os.environ`, no `Path.cwd`/`resolve`). It names the port `SlotFiles`, which keeps
  the dead-code guard satisfied.

## 6. Tests

All in the integration tier, `tests/modules/resources/application/`: they drive the real app built by `build_app`
(`wired_app` of `tests/fakes/edges.py`), through `App.resources`, with the real `FlockSlotFiles` on real files in the
sandbox (`DATA / "unlit" / "governor" / "slots"`), a real machine file at `SANDBOX / "config" / "config.toml"` and
host files under `SANDBOX / "host"`. Why this tier: the behavior is the composition of the controller, the service,
the machine config, the ceilings and the flock adapter as `build_app` wires them; the slot files are a kernel edge
that runs for real in the sandbox, so nothing is faked. The `conftest.py` there empties the sandbox before every
test. Every test is a row of a `pytest.param` table whose `id` is the name below.

Shared helpers: `CONFIG`, `BROKEN` and `write_config` move from `test_show_resources.py` into
`tests/modules/resources/application/host_files.py` (whose docstring then covers the machine file too);
`test_show_resources.py` imports them from there and is otherwise unchanged. No test is renamed or removed, so no row
of `docs/project/engine-test-map/` changes (none names a resources test).

`FIXED(agents, gates)` below is the machine file
`version = 1\n[resources]\nmode = "fixed"\nagents_max = <agents>\ngates_max = <gates>\n`.

### 6.1 `test_claim_slot.py`

| id | given | when | then |
|---|---|---|---|
| `the governor off grants without a file` | governor off; machine file `BROKEN` | `ClaimSlot("gate")` | `SlotGranted(0)`; `DATA / "unlit" / "governor"` does not exist |
| `the first claim is granted` | governor on; `FIXED(2, 1)` | `ClaimSlot("gate")` | `SlotGranted(1)` |
| `a claim at the machine's ceiling is withheld` | governor on; `FIXED(2, 1)`; one `gate` claim granted | `ClaimSlot("gate")` | `SlotWithheld(1, 1, "limit")` |
| `a release lets the next claim through` | governor on; `FIXED(2, 1)`; one `gate` claim granted, then `ReleaseSlot` of its hold | `ClaimSlot("gate")` | `SlotGranted(2)` |
| `a project ceiling counts this process's own slots` | governor on; `FIXED(2, 4)`; one `ClaimSlot("gate", ceiling=1)` granted | `ClaimSlot("gate", ceiling=1)` | `SlotWithheld(4, 1, "project ceiling")` |
| `the two classes are counted apart` | governor on; `FIXED(1, 1)`; one `gate` claim granted | `ClaimSlot("agent")` | `SlotGranted(2)` |
| `a broken machine file refuses the claim` | governor on; machine file `BROKEN` | `ClaimSlot("gate")` | `SlotRefused("MachineConfigError", f'{CONFIG}: resources.gates_max: must be an integer from 1 to 64 or "auto"')`; `DATA / "unlit" / "governor"` does not exist |
| `a claim while the gate lock is held elsewhere is busy` | governor on; `FIXED(2, 1)`; the test holds `DATA / "unlit" / "governor" / "slots" / "gate" / "gate.lock"` with `fcntl.flock(fd, LOCK_EX)` on a descriptor it opened itself after creating the `gate` folder (closed in `finally`) | `ClaimSlot("gate")` | `SlotWithheld(1, -1, "busy")` |

The last row is not in the card's list; it pins the `busy` mapping (Review Focus 1). It uses `os.open` and
`fcntl.flock` directly, as `tests/modules/resources/adapters/test_flock_slot_files.py` does (`_hold`), not a new fake.

Holds are numbered from 1 by each app's slot files, and each test builds a fresh app, so the expected holds are exact.

**Fails with** (before the implementation): `ImportError: cannot import name 'ClaimSlot'`.

### 6.2 `test_release_slot.py`

| id | given | when | then |
|---|---|---|---|
| `a held slot is released` | governor on; `FIXED(2, 1)`; one `gate` claim granted (hold 1) | `ReleaseSlot(1)` | `SlotReleased()`; a following `ClaimSlot("gate")` is `SlotGranted(2)` |
| `an unknown hold` | governor on; `FIXED(2, 1)`; nothing claimed | `ReleaseSlot(7)` | `SlotUnknown(7)` |
| `the hold of the governor off` | governor off; a `ClaimSlot("gate")` answered `SlotGranted(0)` | `ReleaseSlot(0)` | `SlotReleased()`; `DATA / "unlit" / "governor"` does not exist |
| `a hold released twice is unknown the second time` | governor on; `FIXED(2, 1)`; one `gate` claim granted (hold 1) and released | `ReleaseSlot(1)` | `SlotUnknown(1)` |

The last row is not in the card's list; it pins Review Focus 3.

**Fails with**: `ImportError: cannot import name 'ReleaseSlot'`.

## 7. Review focus (inputs no card-listed test exercises)

1. **The gate lock held by another process** (`busy`): withheld with `running = -1`, not granted and not an error.
   Pinned by `a claim while the gate lock is held elsewhere is busy`.
2. **A machine file with a typo** (parent plan Review Focus 2): refused naming the file and the key, before any slot
   file is created, never run ungoverned. Pinned by `a broken machine file refuses the claim`.
3. **A hold released twice** (a step's cleanup run twice): the second release is `SlotUnknown`, the slot of a later
   claim is not freed. Pinned by `a hold released twice is unknown the second time`.
4. **Both the limit and the project ceiling reached**: the reason is `"limit"`. Covered by the rule in 4.1; the
   implementation checks `running < limit` first.
5. **The governor off with a broken machine file**: granted, the file not read. Pinned by `the governor off grants
   without a file`.

## 8. Out of scope

- `adaptive` mode, sampling, the ring, the admission check, the `memory` reason, `LimitChanged` values and
  `SlotLocksUnavailable` handling: card 7.3.
- What `ShowResources` shows of the slots: card 7.4.
- The project ceiling read from the profile (`unlit.toml` `[resources]`) and `gate_nice`: other cards of M08; here the
  ceiling is whatever the caller passes.
- Any step of `runs` claiming or releasing a slot, the slot wait and its phase detail (parent spec 9.2): cards 8.x.
- Changes to `FlockSlotFiles` or the `SlotFiles` port (card 7.1).

## 9. Delivery

- Files: create `unlit/modules/resources/application/services/governor_service.py`; modify
  `unlit/modules/resources/application/controller.py`, `contract/commands.py`, `contract/results.py`,
  `contract/__init__.py`, `unlit/bootstrap/app.py`, `unlit/bootstrap/ports.py`,
  `tests/modules/resources/application/host_files.py`, `tests/modules/resources/application/test_show_resources.py`;
  create `tests/modules/resources/application/test_claim_slot.py` and `test_release_slot.py`.
- About 300 changed lines in all.
- Gates before the commit, within the step limit of section 0: the four test files of section 0,
  `uv run ruff check`, `uv run xarch check --strict`.
- Commit message: `feat(resources): a step claims and releases a slot, machine-wide`.
