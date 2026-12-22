STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 7.4 resources: what `ShowResources` shows — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `ShowResources` answers the governor's live view (mode, ring state, newest sample time, limits now, slots
running machine-wide, ceilings, costs, pressure, facts) without appending a sample or taking a slot.

**Architecture:** A new pure rule `resources_view` (`application/logic/resources_view.py`) builds the nine-key dict
from domain values. `GovernorService.view()` gathers those values: the machine's config, facts, costs and load, the
slots running counted without the gate lock (`SlotFiles.running`), and in `adaptive` mode `read_limits` of the ring
read through a new `SamplerService.read()` that appends nothing. `ResourcesController.show` calls the governor's view
and refuses `SlotLocksUnavailable`; `MachineService.view()` loses its only caller and is removed.

**Tech Stack:** Python 3.13, frozen dataclasses, `typing.Protocol` ports, pytest (unit tier for `logic/`,
integration tier over `wired_app` in `tests/fakes/edges.py`), `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/7-4-resources-what-42dd0bc1.md` (prepended in full below, then the plan).

---

## The spec

### 7.4 resources: what `ShowResources` shows — design

Card `42dd0bc1`, milestone M08 (re-cut), story 7. Parent design:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec` (cited below
as "parent"); parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 7.4 (lines 781-800).

#### 1. Step limit rule (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no
`uv run pytest -q -n 4`) and **never a whole folder** such as `tests/` or `tests/modules/`: a step has a 30-minute
limit, and the whole suite with the run's temp folder on disk does not fit in it. Run only the test files this card
names (section 6), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full
gate after review. The reviewer does not run the suite either.

The plan must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

#### 2. What it delivers

`ShowResources` answers the governor's live view of the machine: its mode, the state of the sample ring, the limit of
each class now, the slots running machine-wide, the ceilings, the costs, the pressure read now and the facts. Showing
**appends no sample and takes no slot** (parent 9.4, line 455-456: "the command writes no sample and takes no slot").

`unlit status` composing this view into its envelope is story 10, not this card.

#### 3. Inherited constraints

- The view's keys and their shapes: parent 9.4, lines 444-456 (the JSON example and the paragraph after it), minus
  `gate_nice` (section 7).
- `state` is `live`, `stale` (newest sample older than 120 s), `empty`, `damaged` or `fixed`; with the governor off
  the view is `{"mode": "off"}`: parent 9.4, lines 453-455.
- `pressure` is read from the machine when the command runs: parent 9.4, line 455.
- A counting reader probes the slot files without the gate lock; it may count one too many for an instant, never one
  too few: parent 9.1, lines 401-403; parent plan Review Focus 5.
- `fixed` mode: the limit is the ceiling, no samples are taken: parent 8.7, table, line 358.
- The limit of `adaptive` mode is replayed from the ring, not stored: parent 8.8, line 368; `STALE_SECONDS = 120.0`,
  `FLOOR = 1`: parent plan Global Constraints (constants line).
- Where the code goes: `resources/application/logic/resources_view.py` is a pure rule: parent 9.5, table row
  "pure rules", line 470.
- Every M08 card rule (card "Constraints"; parent plan Global Constraints lines 20-42): at most about 300 changed
  lines; no `#` comments in `unlit/` or `tests/`; docstrings state the contract only, and every touched docstring is
  updated to the new contract; tests run real code and fake only the edges; no new `Fake*` class; no edit of
  `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`; temp files only through `tmp_path`/`tempfile`
  or the sandbox of `tests/fakes/edges.py`; no test asserts on the wall clock; `SCHEMA_VERSION` stays 1; a test
  renamed or removed updates its rows in `docs/project/engine-test-map/` in this card.

#### 4. Observable behavior

##### 4.1 The pure view: `resources_view`

`resources_view(mode, reading, running, ceilings, costs, load, facts) -> dict[str, object]` in
`unlit/modules/resources/application/logic/resources_view.py`, with

- `mode`: `"adaptive"` or `"fixed"`;
- `reading`: a `Reading` (domain `limits.py`) in `adaptive` mode, `None` in `fixed` mode;
- `running`: a mapping `{"agent": int, "gate": int}`;
- `ceilings`: `Ceilings`; `costs`: `Costs`; `load`: `HostLoad`; `facts`: `HostFacts`.

It answers a dict of exactly these keys, in this order:

| key | value |
|---|---|
| `mode` | `mode` |
| `state` | `"fixed"` when `reading` is `None`, else `reading.state` |
| `sampled_at` | `None` when `reading` is `None` or `reading.newest` is `None`; else `reading.newest.at` as UTC ISO text to the whole second, `YYYY-MM-DDTHH:MM:SSZ` (parent 9.4 example `"2026-12-16T18:02:11Z"`), fractions of a second dropped |
| `limits` | `{"agent", "gate"}`: the ceilings when `reading` is `None`; the ceilings also when `reading.newest` is `None` and `load.readable` is false (the limit a claim uses then, `GovernorService.claim` "no load reading"); otherwise `reading.agent`, `reading.gate` |
| `running` | `{"agent": running["agent"], "gate": running["gate"]}` |
| `ceilings` | `{"agent": ceilings.agent, "gate": ceilings.gate}` |
| `costs` | `{"agent_mb": costs.agent_mb, "gate_mb": costs.gate_mb}` |
| `pressure` | the eight fields of `load`, by name, `None` kept |
| `facts` | the five fields of `facts`, by name |

The same arguments always give an equal dict. It reads no clock and does no I/O (the `pure` never-list of the
`logic/` layer; `datetime.fromtimestamp(..., UTC)` is not on it).

**The limits rule, and why.** The view must show the limit a claim would use at that moment. A claim on a ring with
no counting sample and an unreadable load uses the ceiling (the existing `"no load reading"` path of
`GovernorService._adaptive`); a view showing `FLOOR` there would say `1` while claims are granted up to the ceiling.
With a readable load and no counting sample the claim's own sample makes the limit `FLOOR`, which the view shows.

##### 4.2 `GovernorService.view()`

`GovernorService.view() -> dict[str, object]`, in order:

1. governor off: `{"mode": "off"}`, reading nothing (no machine file, no host file, no store, no ring, no slot);
2. `config = machine.config()`: its `MachineConfigError` propagates before anything else is read;
3. `facts = machine.facts()`, `tops = ceilings(config, facts)`, `costs = machine.costs()`,
   `load = machine.load()`;
4. `running` = `slots.running("agent", tops.agent)` and `slots.running("gate", tops.gate)`: counted without the gate
   lock, nothing created and nothing held afterwards;
5. `fixed` mode: no ring is read or created; `reading = None`;
6. `adaptive` mode: the ring is **read only**, through a new `SamplerService.read() -> RingRead`, and
   `reading = read_limits(ring, now=clock.now().timestamp(), ceilings=tops, facts=facts, costs=costs)`;
7. the answer is `resources_view(config.mode, reading, running, tops, costs, load, facts)`.

`view()` never appends a sample, never claims or keeps a slot, never takes a gate lock, and does not change the
service's record of reported limit changes (`_reported`, `_told`): a claim after a view reports the same changes as
it would have without the view.

`SamplerService.read() -> RingRead`: the ring as it reads now, `read_ring(ring.read())`, with no sample appended
whether one is due or not. It makes the ring through the same factory and keeps it as `refresh` does (so a machine
with no ring file may be left with the empty, zero-filled ring file `FlockSampleRing` creates; that file holds no
sample and reads as an `empty` ring). Raises only `SlotLocksUnavailable` with the error's text when the ring cannot be
created or read.

`SlotLocksUnavailable` from the ring read or the slot count propagates out of `view()`.

##### 4.3 `ResourcesController.show`

- `ResourcesShown(governor.view())`.
- `MachineConfigError` -> `ResourcesRefused("MachineConfigError", error.at(config_path))`, unchanged.
- `SlotLocksUnavailable` -> `ResourcesRefused("SlotLocksUnavailable", error.text)`. A view cannot report a running
  count it could not take, and the parent's states (9.4) have no value for it; a refusal says why instead of showing
  numbers that are not true. (A claim in the same situation is decided in-process, parent 8.7 last row; a view has no
  in-process count worth showing.)

##### 4.4 `MachineService.view()` goes

Once the controller shows the governor's view, `MachineService.view()` has no caller: it is removed (dead code under
`xarch check --strict`). `config`, `facts`, `load`, `costs`, `config_path` stay as they are.

##### 4.5 Error paths, summarized

| Condition | Answer |
|---|---|
| governor off (even with a broken machine file, a refusing store) | `ResourcesShown({"mode": "off"})` |
| machine file broken / not TOML | `ResourcesRefused("MachineConfigError", "<file>: <key>: <rule>")`, as today |
| ring path cannot be opened (e.g. a folder), `adaptive` | `ResourcesRefused("SlotLocksUnavailable", <OS error text>)` |
| ring damaged | `state "damaged"`, limits `FLOOR` (or ceilings when no sample counts and the load is unreadable) |
| unreadable host file | unknown fact / `None` pressure value, no refusal, as today |
| refusing run store | default costs, as today |
| no run database | default costs and none made, as today (`write_step_costs` in `run_events.py` keeps seeding through `show`) |

#### 5. Existing behavior that changes visibly

Every governed `ResourcesShown` answered by today's tests gains the keys `state`, `sampled_at`, `limits`, `running`.
On a fresh sandbox (no ring, no slots, the existing rows' host files have no readable load): `adaptive` gives
`state "empty"`, `sampled_at None`, `limits` = the ceilings (section 4.1, the unreadable-load rule), `running`
`{"agent": 0, "gate": 0}`; `fixed` gives `state "fixed"`, `sampled_at None`, `limits` = the ceilings. The expected
dicts of `test_show_resources` (governed rows) and of `test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal`
are updated to the full view; no row is removed or renamed, and the dict comparison stays whole (no test loosened).
Tests that read single keys (`costs`, `facts`, `pressure`, `mode`) are unchanged.

#### 6. Tests

Run only these files in implement and review:
`tests/modules/resources/application/logic/test_resources_view.py`,
`tests/modules/resources/application/test_show_resources.py`, and, as a regression check of the service that
changes, `tests/modules/resources/application/test_claim_slot_adaptive.py`.

##### 6.1 Unit tier: `tests/modules/resources/application/logic/test_resources_view.py` (new)

Unit tier because `resources_view` is a pure function of `logic/` called with domain values, no port in sight (the
tier litmus of `architecture/unlit/unlit.yaml`). Values from the domain and `sample_rows.py` (`calm`, `CALM_LOAD`);
times are fixed numbers, never the wall clock. One parametrized table, rows by id:

- `a live reading shows its limits and the newest sample's time` — `Reading(agent=3, gate=2, state="live", newest=calm(7, <at>))`
  -> `state "live"`, `limits {3, 2}`, `sampled_at` the ISO text of `<at>` (an `at` with a fraction, to pin the
  whole-second rule).
- `a stale reading says so` — `state "stale"`, its limits.
- `an empty ring with a readable load shows the floor` — `newest None`, `state "empty"`, `CALM_LOAD` -> limits
  `{1, 1}`, `sampled_at None`.
- `an empty ring with no load reading shows the ceilings` — same with an all-`None` `HostLoad` -> limits = ceilings.
- `a damaged ring shows its state` — `state "damaged"`, `newest None`, readable load -> limits `{1, 1}`.
- `fixed mode shows the ceilings as the limits` — `mode "fixed"`, `reading None` -> `state "fixed"`,
  `sampled_at None`, limits = ceilings.

Each row asserts the whole dict (all nine keys, `running`, `ceilings`, `costs`, `pressure`, `facts` included).

##### 6.2 Integration tier: `tests/modules/resources/application/test_show_resources.py` (extended)

Integration tier because the use case runs through the wired controller over the real services and adapters, with
the host files, machine file, ring and slot files in the sandbox and only the clock faked (`fake_edges`,
`wired_app(fakes, governed=True)`). The state is built by real claims through the same controller, as
`test_claim_slot_adaptive.py` does (its `CALM` host files and `adaptive()`-style machine file; restate the few lines
needed or import them, no new `Fake*` class). `RING = DATA/"unlit"/"governor"/"samples.ring"`,
`SLOTS = .../"slots"`.

New parametrized rows (a table whose seed gets the fakes and the controller, ids as named by the card):

- `two gates held of a limit of two` — `adaptive`, `gates_max = 2`, calm host; gate claims spaced by
  `SAMPLE_SECONDS` until the replayed gate limit is 2 and two gate slots are held -> `state "live"`,
  `limits["gate"] == 2`, `running == {"agent": 0, "gate": 2}`, `sampled_at` the ISO text of the newest sample. The
  whole view is compared.
- `a stale ring says so` — samples written by claims, then the clock advanced past `STALE_SECONDS` (and within
  `MAX_AGE_SECONDS`) after the newest -> `state "stale"`, `sampled_at` that newest sample's time; no sample added by
  the show.
- `fixed mode shows the ceilings as the limits` — `fixed(agents, gates)` machine file, one slot held by a claim ->
  `state "fixed"`, `sampled_at None`, `limits` = ceilings, `running` counts the held slot, and no ring file exists
  afterwards.

New tests:

- `test_showing_writes_no_sample_and_holds_no_slot` — adaptive, samples and two held slots made by claims; the clock
  advanced by `SAMPLE_SECONDS` so a sample would be due; the ring's bytes and the sorted list of slot files are read;
  `show` twice; the ring's bytes and the slot file list are equal to before, both shows are equal, and their
  `running` is the two held slots (a show holding a slot would make the second count three). Fails today with
  `KeyError: 'running'`/`'limits'`.
- `test_a_ring_that_cannot_be_opened_refuses_the_show` — `RING` made a folder, adaptive ->
  `ResourcesRefused("SlotLocksUnavailable", ...)`, its message non-empty (Review Focus 1 of the parent plan, for the
  view).
- `test_a_show_does_not_eat_the_changes_a_claim_reports` — samples in the ring with limit changes, a new controller;
  `show`, then a claim: the claim's `changes` are those a claim without the show reports (the view leaves `_reported`
  as it was).

Updated, not renamed: every governed row of `test_show_resources` and
`test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal` (section 5). A shared constant for the fresh-sandbox
keys is fine; the comparison stays the whole dict.

**Fails with** (card): `KeyError: 'limits'` for the new rows, before implementation.

##### 6.3 Engine test map

No row of `docs/project/engine-test-map/` names a test of `test_show_resources.py` (checked by the exploration);
none is renamed or removed, so the map is unchanged. The implementer re-checks with
`grep -rn test_show_resources docs/project/engine-test-map/`.

#### 7. Out of scope

- `unlit status` and its `resources` key in the envelope, live leases only: story 10.
- The view's key `gate_nice`: task 9.2a.
- Any change to claims, releases, sampling cadence, the control law or the slot adapter (tasks 6.x, 7.1-7.3).
- Not creating an empty ring file on a first view (section 4.2): would need an adapter change; the file holds no
  sample.
- The steps' side (story 8), the command line, events.

#### 8. Files

- Create: `unlit/modules/resources/application/logic/resources_view.py` (checked: `uv run xarch where` places it in
  `application/logic/`, tested at the unit tier by `tests/modules/resources/application/logic/test_resources_view.py`).
- Modify: `unlit/modules/resources/application/services/governor_service.py` (`view`),
  `unlit/modules/resources/application/services/sampler_service.py` (`read`),
  `unlit/modules/resources/application/services/machine_service.py` (remove `view`),
  `unlit/modules/resources/application/controller.py` (`show`).
- Test: `tests/modules/resources/application/logic/test_resources_view.py` (new),
  `tests/modules/resources/application/test_show_resources.py`.
- No port, adapter, bootstrap, contract or schema change.

Size: about 60 lines of source, 80 of new unit tests, 100 of new and updated integration tests: under 300.

**Commit** (one, by the implementer, with the `Co-Authored-By` trailer):
`feat(resources): the governor's live numbers as one view`

#### 9. Review focus

1. **A show while a claim is in flight** (parent plan Review Focus 5): `running` may be one too many, never one too
   few, and the show writes no sample and holds no slot — `test_showing_writes_no_sample_and_holds_no_slot`.
2. **A show between claims** must not swallow limit changes the next claim reports —
   `test_a_show_does_not_eat_the_changes_a_claim_reports`.
3. **No ring and no load reading**: limits are the ceilings a claim would use, not `FLOOR` — unit row
   `an empty ring with no load reading shows the ceilings` and the updated fresh-sandbox rows.
4. **A ring that cannot be opened** (NFS-like): a refusal naming `SlotLocksUnavailable`, no traceback —
   `test_a_ring_that_cannot_be_opened_refuses_the_show`.
5. **A clock set back** below the newest sample: `read_limits` already ignores samples more than 60 s in the future;
   the view shows that reading's state. No new test (the law's own tests cover it); the reviewer checks the view
   passes the clock's now unchanged.

---

## Global Constraints

- STEP LIMIT: never run the whole suite (`uv run pytest -q -n 4`) or a whole folder; run only
  `tests/modules/resources/application/logic/test_resources_view.py`,
  `tests/modules/resources/application/test_show_resources.py`,
  `tests/modules/resources/application/test_claim_slot_adaptive.py`, plus `uv run ruff check` and
  `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests (this plan: about 60 source, 65 unit test, about 200 added and
  changed integration test lines, most of them the rewritten table rows).
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted).
- Docstrings state the contract only; every touched docstring is updated to the new contract.
- Tests run real code and fake only the edges (the clock here); no new `Fake*` class.
- No edit of `architecture/unlit/unlit.yaml`, the guards or `tests/architecture/`.
- Temp files only through `tmp_path`/`tempfile` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock: every time comes from `FakeClock` (`NOW = 2026-01-01T00:00:00Z`) or a fixed number.
- `SCHEMA_VERSION` stays 1. No port, adapter, bootstrap, contract or schema change.
- `STALE_SECONDS = 120.0`, `FLOOR = 1`, `SAMPLE_SECONDS = 15.0` are used as they are, never redefined.
- `sampled_at` format: UTC, whole second, `YYYY-MM-DDTHH:MM:SSZ` (e.g. `"2026-12-16T18:02:11Z"`).
- No row or test is removed or renamed; dict comparisons stay whole.
- One commit, by the implementer, message `feat(resources): the governor's live numbers as one view`, with the
  `Co-Authored-By` trailer.

## Review Focus

1. **A show while a claim is in flight**: `running` may be one too many, never one too few, and the show writes no
   sample and holds no slot — pinned by `test_showing_writes_no_sample_and_holds_no_slot` (Task 1, Step 5).
2. **A show between claims swallowing limit changes**: a claim after a show must report the same changes as without
   it (`view()` never touches `_reported`/`_told`) — pinned by `test_a_show_does_not_eat_the_changes_a_claim_reports`
   (Task 1, Step 5).
3. **No ring and no load reading**: limits must be the ceilings a claim would use, not `FLOOR` — pinned by the unit
   row `an empty ring with no load reading shows the ceilings` (Task 1, Step 1) and the updated fresh-sandbox rows
   (Task 1, Step 3).
4. **A ring path that cannot be opened**: a `ResourcesRefused("SlotLocksUnavailable", ...)`, no traceback — pinned
   by `test_a_ring_that_cannot_be_opened_refuses_the_show` (Task 1, Step 5).
5. **The newest sample's time with a fraction of a second**: the text drops the fraction rather than rounding up — pinned
   by the unit row `a live reading shows its limits and the newest sample's time` (`AT = ...131.75` -> `00:02:11Z`).

A clock set back is covered by `read_limits`' own tests; the reviewer checks `view()` passes
`self._clock.now().timestamp()` unchanged.

## File structure

| File | Responsibility | Change |
|---|---|---|
| `unlit/modules/resources/application/logic/resources_view.py` | pure rule: domain values -> the nine-key view | create |
| `unlit/modules/resources/application/services/sampler_service.py` | the ring: `read()` reads it, appending nothing | modify |
| `unlit/modules/resources/application/services/governor_service.py` | `view()` gathers the values and calls the rule | modify |
| `unlit/modules/resources/application/services/machine_service.py` | `view()` removed (no caller) | modify |
| `unlit/modules/resources/application/controller.py` | `show` calls the governor; refuses `SlotLocksUnavailable` | modify |
| `tests/modules/resources/application/logic/test_resources_view.py` | unit table of the rule | create |
| `tests/modules/resources/application/test_show_resources.py` | integration rows: updated and new | modify |

### Facts the task relies on (all checked against the code)

- `wired_app(fakes, governed=True)` (`tests/fakes/edges.py`) builds the app with data under `DATA / "unlit"`, so the
  ring is `DATA / "unlit" / "governor" / "samples.ring"` and the slots folder `DATA / "unlit" / "governor" / "slots"`
  (`unlit/bootstrap/app.py:345`). The `conftest.py` of the folder gives every test a fresh, empty sandbox.
- `fakes.clock.advance(seconds)` moves the fake clock; it starts at `NOW = datetime(2026, 1, 1, tzinfo=UTC)`
  (Unix `1767225600.0`).
- `SlotFiles.running(kind, span)` counts slots without the gate lock, creates nothing, holds nothing; raises
  `SlotLocksUnavailable`.
- `SamplerService.__init__` keeps a ring factory `self._make_ring` and the made ring in `self._ring`; `refresh` makes
  it lazily and turns any `OSError` into `SlotLocksUnavailable(str(error))`.
- `read_limits(ring, *, now, ceilings, facts, costs) -> Reading` gives `FLOOR` limits and `newest=None` when no
  sample counts (state `empty` or `damaged`).
- The calm host of four CPUs and 16 GiB (same text as `CALM` in `test_claim_slot_adaptive.py`) reads as facts
  `{cores 4, ram_mb 16384, swap_mb 4096}` and a readable load with `load1 0.5`, every PSI `0.0`,
  `mem_available_mb 8192`, `swap_used_mb 0`.
- With `gates_max = 2`, gate claims at `t = 0, 15, 30, 45` s on the calm host make samples 1-4; the fourth claim sees
  the gate limit raised to 2 (four calm samples, the class full) and holds the second gate slot. The agent limit stays
  1 (no agent ever ran). This was run while writing this plan: the expected values below are the values the code gives.
- `xarch check --strict` rule `scenario-coverage`: the `then` column of a use-case table must name a `Result` variant
  (`ResourcesShown` or `ResourcesRefused`). Extra expectations go in a separate column (`ring` below), never inside
  `then`.
- No row of `docs/project/engine-test-map/` names a test of `test_show_resources.py`
  (`grep -rn test_show_resources docs/project/engine-test-map/` prints nothing).

---

### Task 1: The governor's live numbers as one view

**Files:**
- Create: `unlit/modules/resources/application/logic/resources_view.py`
- Create: `tests/modules/resources/application/logic/test_resources_view.py`
- Modify: `unlit/modules/resources/application/services/sampler_service.py` (constructor docstring; new `read` before `_append`)
- Modify: `unlit/modules/resources/application/services/governor_service.py` (import; new `view` before `release`)
- Modify: `unlit/modules/resources/application/services/machine_service.py` (remove `view` and the imports only it used)
- Modify: `unlit/modules/resources/application/controller.py` (`show`)
- Test: `tests/modules/resources/application/test_show_resources.py`

**Interfaces:**
- Consumes: `Reading`, `Ceilings`, `Costs` (`unlit/modules/resources/domain/limits.py`); `HostFacts`, `HostLoad`
  (`domain/host.py`); `RingRead` (`domain/sample.py`); `read_limits` (`application/logic/control_law.py`);
  `ceilings(config, facts) -> Ceilings` (`application/logic/ceilings.py`); `read_ring(bytes) -> RingRead`
  (`application/logic/ring_codec.py`); `SlotFiles.running(kind, span) -> int`; `SlotLocksUnavailable(text)` with
  `.text`.
- Produces:
  - `resources_view(mode: Literal["adaptive", "fixed"], reading: Reading | None, running: Mapping[str, int], ceilings: Ceilings, costs: Costs, load: HostLoad, facts: HostFacts) -> dict[str, object]`
  - `SAMPLED_AT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"` in `resources_view.py`
  - `SamplerService.read() -> RingRead`
  - `GovernorService.view() -> dict[str, object]`
  - `MachineService.view` no longer exists.

- [ ] **Step 1: Write the failing unit test**

Check where it goes first: `uv run xarch where tests/modules/resources/application/logic/test_resources_view.py`
(unit tier). Create `tests/modules/resources/application/logic/test_resources_view.py`:

```python
"""Rule: the governor's view of the machine, from its mode, reading, slots running, ceilings, costs, load and facts."""
import pytest

from tests.modules.resources.application.logic.sample_rows import CALM_LOAD, calm
from unlit.modules.resources.application.logic.resources_view import resources_view
from unlit.modules.resources.domain.host import HostFacts, HostLoad
from unlit.modules.resources.domain.limits import Ceilings, Costs, Reading

AT = 1767225731.75
"""2026-01-01T00:02:11.75Z in Unix seconds."""

CEILINGS = Ceilings(agent=4, gate=2)
COSTS = Costs(agent_mb=1024, gate_mb=2048)
FACTS = HostFacts(cores=8, ram_mb=16384, swap_mb=0)
NO_LOAD = HostLoad(None, None, None, None, None, None, None, None)
RUNNING = {"agent": 1, "gate": 2}

CALM_PRESSURE = {
    "load1": 0.1, "cpu_some10": 1.0, "mem_some10": 0.0, "mem_some60": 0.0, "mem_full10": 0.0, "io_some10": 1.0,
    "mem_available_mb": 64000, "swap_used_mb": 0,
}
NO_PRESSURE = dict.fromkeys(CALM_PRESSURE)


def view(mode: str, state: str, sampled_at: str | None, limits: dict[str, int], pressure: dict[str, object]) -> dict[str, object]:
    """The whole view of `RUNNING`, `CEILINGS`, `COSTS` and `FACTS` with the given mode, state, time, limits and
    pressure."""
    return {
        "mode": mode,
        "state": state,
        "sampled_at": sampled_at,
        "limits": limits,
        "running": {"agent": 1, "gate": 2},
        "ceilings": {"agent": 4, "gate": 2},
        "costs": {"agent_mb": 1024, "gate_mb": 2048},
        "pressure": pressure,
        "facts": {"cores": 8, "ram_mb": 16384, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False},
    }


@pytest.mark.parametrize("given, then", [
    pytest.param({"mode": "adaptive", "reading": Reading(3, 2, "live", (), calm(7, AT)), "load": CALM_LOAD},
                 view("adaptive", "live", "2026-01-01T00:02:11Z", {"agent": 3, "gate": 2}, CALM_PRESSURE),
                 id="a live reading shows its limits and the newest sample's time"),
    pytest.param({"mode": "adaptive", "reading": Reading(2, 1, "stale", (), calm(7, AT)), "load": CALM_LOAD},
                 view("adaptive", "stale", "2026-01-01T00:02:11Z", {"agent": 2, "gate": 1}, CALM_PRESSURE),
                 id="a stale reading says so"),
    pytest.param({"mode": "adaptive", "reading": Reading(1, 1, "empty", (), None), "load": CALM_LOAD},
                 view("adaptive", "empty", None, {"agent": 1, "gate": 1}, CALM_PRESSURE),
                 id="an empty ring with a readable load shows the floor"),
    pytest.param({"mode": "adaptive", "reading": Reading(1, 1, "empty", (), None), "load": NO_LOAD},
                 view("adaptive", "empty", None, {"agent": 4, "gate": 2}, NO_PRESSURE),
                 id="an empty ring with no load reading shows the ceilings"),
    pytest.param({"mode": "adaptive", "reading": Reading(1, 1, "damaged", (), None), "load": CALM_LOAD},
                 view("adaptive", "damaged", None, {"agent": 1, "gate": 1}, CALM_PRESSURE),
                 id="a damaged ring shows its state"),
    pytest.param({"mode": "fixed", "reading": None, "load": CALM_LOAD},
                 view("fixed", "fixed", None, {"agent": 4, "gate": 2}, CALM_PRESSURE),
                 id="fixed mode shows the ceilings as the limits"),
])
def test_resources_view(given, then):
    shown = resources_view(given["mode"], given["reading"], RUNNING, CEILINGS, COSTS, given["load"], FACTS)

    assert shown == then
    assert list(shown) == list(then)
```

The second assertion pins the key order of the spec's table.

- [ ] **Step 2: Run the unit test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_resources_view.py`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.resources.application.logic.resources_view'`

- [ ] **Step 3: Update the existing integration rows to the full view**

In `tests/modules/resources/application/test_show_resources.py`:

(a) Replace the import block at the top (the five lines from `from tests.modules.resources.application.host_files`
to `from unlit.modules.resources.contract import ...`) with:

```python
from tests.fakes.edges import DATA, FakeEdges, fake_edges, wired_app
from tests.modules.resources.application.host_files import BROKEN, CONFIG, HOST, fixed, write_config, write_host
from tests.modules.resources.application.run_events import RUNS_DB, newer_runs_db, write_step_costs
from tests.modules.resources.application.wired import controller, governed_controller_in
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.application.logic.control_law import STALE_SECONDS
from unlit.modules.resources.application.logic.ring_codec import read_ring
from unlit.modules.resources.application.services.sampler_service import SAMPLE_SECONDS
from unlit.modules.resources.contract import ClaimSlot, ResourcesRefused, ResourcesShown, ShowResources
```

(b) Replace the line `DEFAULT_COSTS = {"agent_mb": 1024, "gate_mb": 2048}` with:

```python
UNKNOWN_MACHINE = {"cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}

DEFAULT_COSTS = {"agent_mb": 1024, "gate_mb": 2048}


def fresh(mode: str, facts: dict[str, object], ceilings: dict[str, int], costs: dict[str, int] = DEFAULT_COSTS) -> dict[str, object]:
    """The whole view of a sandbox with no sample, no slot held and no readable load: `empty` in `adaptive` mode and
    `fixed` in `fixed` mode, the limits at the ceilings."""
    state = "empty" if mode == "adaptive" else "fixed"
    return {"mode": mode, "state": state, "sampled_at": None, "limits": ceilings, "running": {"agent": 0, "gate": 0},
            "ceilings": ceilings, "costs": costs, "pressure": UNREAD_LOAD, "facts": facts}
```

(c) Replace the whole `@pytest.mark.parametrize("given, when, then", [ ... ])` decorator of `test_show_resources`
(everything from that line to the line before `def test_show_resources(given, when, then):`) with the table below.
Same twelve rows, same ids, same order; only the governed `ResourcesShown` rows change, to the whole fresh view:

```python
@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": False, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "off"}),
                 id="the governor off shows only the mode"),
    pytest.param({"governed": True, "files": MACHINE}, ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4})),
                 id="a machine of sixteen cores and 64 GiB"),
    pytest.param({"governed": True, "files": {}}, ShowResources(),
                 ResourcesShown(fresh("adaptive", UNKNOWN_MACHINE, {"agent": 2, "gate": 1})),
                 id="no proc at all gives the unknown machine"),
    pytest.param({"governed": True, "files": SPINNING_AND_TMPFS}, ShowResources(), ResourcesShown(fresh("adaptive", {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": True, "temp_on_tmpfs": True}, {"agent": 8, "gate": 2})),
                 id="a spinning disk and the temp folder on tmpfs"),
    pytest.param({"governed": True, "files": MACHINE,
                  "config": 'version = 1\n[resources]\nmode = "fixed"\nagents_max = 3\ngates_max = 12\n'},
                 ShowResources(), ResourcesShown(fresh("fixed", SIXTEEN_CORES, {"agent": 3, "gate": 12})),
                 id="fixed with numbers in the machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesRefused("MachineConfigError",
                                  f'{CONFIG}: resources.gates_max: must be an integer from 1 to 64 or "auto"'),
                 id="a broken machine file refuses naming the file and the key"),
    pytest.param({"governed": False, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesShown({"mode": "off"}),
                 id="the governor off reads no machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": "version = 1\n"}, ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4})),
                 id="a machine file of only the version is the defaults"),
    pytest.param({"governed": True, "files": MACHINE, "seed": lambda resources: write_step_costs(resources, COSTS_OF_TWO_PROJECTS)},
                 ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4}, {"agent_mb": 500, "gate_mb": 5000})),
                 id="the costs come from the recorded steps of every project"),
    pytest.param({"governed": True, "files": MACHINE,
                  "seed": lambda resources: write_step_costs(
                      resources, [(1, "r1", step("gate", 600))] * 5 + [(1, "r1", step("agent", 9000))])},
                 ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4}, {"agent_mb": 1024, "gate_mb": 600})),
                 id="a class with too few steps keeps its default"),
    pytest.param({"governed": True, "files": MACHINE, "seed": lambda resources: newer_runs_db()}, ShowResources(),
                 ResourcesShown(fresh("adaptive", SIXTEEN_CORES, {"agent": 8, "gate": 4})),
                 id="a refusing store gives the default costs"),
    pytest.param({"governed": False, "files": MACHINE, "seed": lambda resources: newer_runs_db()}, ShowResources(),
                 ResourcesShown({"mode": "off"}),
                 id="the governor off asks no store"),
])
```

(d) In `test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal`, replace the final assertion (the three
lines `assert shown == ResourcesShown({"mode": "adaptive", "facts": { ... "costs": DEFAULT_COSTS})`) with:

```python
    assert shown == ResourcesShown(fresh("adaptive", UNKNOWN_MACHINE, {"agent": 2, "gate": 1}))
```

The other tests of the file (`test_no_run_database_gives_the_default_costs_and_makes_none`,
`test_the_costs_are_read_at_each_show`, `test_the_facts_are_read_once`,
`test_the_temp_folder_checked_is_the_one_of_the_settings`, `test_the_pressure_is_read_at_each_call`,
`test_a_machine_file_that_is_not_toml_refuses`, `test_a_fixed_machine_file_is_seen_at_the_next_show`,
`test_a_machine_file_changed_after_a_good_show_is_not_read_again`) stay as they are.

- [ ] **Step 4: Run the updated rows to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/test_show_resources.py`
Expected: FAIL — the eight governed `ResourcesShown` rows of `test_show_resources` and
`test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal` fail (the view today lacks `state`, `sampled_at`,
`limits`, `running`); the rest pass.

- [ ] **Step 5: Add the new integration rows and tests**

Append to the end of `tests/modules/resources/application/test_show_resources.py`:

```python
RING = DATA / "unlit" / "governor" / "samples.ring"
SLOTS = DATA / "unlit" / "governor" / "slots"
GATE = ClaimSlot("gate")
_PSI = "some avg10=0.00 avg60=0.00 avg300=0.00 total=0\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"
CALM = {
    "sys/devices/system/cpu/online": "0-3\n",
    "proc/meminfo": "MemTotal: 16777216 kB\nMemAvailable: 8388608 kB\nSwapTotal: 4194304 kB\nSwapFree: 4194304 kB\n",
    "proc/loadavg": "0.50 0.40 0.30 1/200 300\n",
    "proc/pressure/cpu": _PSI,
    "proc/pressure/memory": _PSI,
    "proc/pressure/io": _PSI,
}
CALM_FACTS = {"cores": 4, "ram_mb": 16384, "swap_mb": 4096, "rotational": False, "temp_on_tmpfs": False}
CALM_PRESSURE = {
    "load1": 0.5, "cpu_some10": 0.0, "mem_some10": 0.0, "mem_some60": 0.0, "mem_full10": 0.0, "io_some10": 0.0,
    "mem_available_mb": 8192, "swap_used_mb": 0,
}
TWO_GATES = 'version = 1\n[resources]\nmode = "adaptive"\nagents_max = 4\ngates_max = 2\n'


def governed(config: str = TWO_GATES) -> tuple[FakeEdges, ResourcesController]:
    """New edge fakes and the governed controller over them, on the calm host of four CPUs and 16 GiB and `config`."""
    write_host(HOST, CALM)
    write_config(config)
    fakes = fake_edges()
    return fakes, wired_app(fakes, governed=True).resources


def two_gates_held(fakes: FakeEdges, resources: ResourcesController) -> None:
    """Gate claims 15 s apart until the replayed gate limit is 2 and two gate slots are held: samples 1 to 4."""
    resources.claim(GATE)
    for _ in range(3):
        fakes.clock.advance(SAMPLE_SECONDS)
        resources.claim(GATE)


def one_agent_held(fakes: FakeEdges, resources: ResourcesController) -> None:
    """One agent slot held by a claim."""
    resources.claim(ClaimSlot("agent"))


def gone_stale(fakes: FakeEdges, resources: ResourcesController) -> None:
    """One agent held, its claim's sample the only one, then the clock a second past `STALE_SECONDS` after it."""
    one_agent_held(fakes, resources)
    fakes.clock.advance(STALE_SECONDS + 1)


def seqs() -> list[int]:
    """The `seq` of every sample of the ring, none when it is missing."""
    return [sample.seq for sample in read_ring(RING.read_bytes()).samples] if RING.exists() else []


def calm_view(state: str, sampled_at: str | None, limits: dict[str, int], running: dict[str, int],
              ceilings: dict[str, int], mode: str = "adaptive") -> dict[str, object]:
    """The whole view on the calm host, its costs the defaults."""
    return {"mode": mode, "state": state, "sampled_at": sampled_at, "limits": limits, "running": running,
            "ceilings": ceilings, "costs": DEFAULT_COSTS, "pressure": CALM_PRESSURE, "facts": CALM_FACTS}


@pytest.mark.parametrize("given, when, then, ring", [
    pytest.param({"config": TWO_GATES, "seed": two_gates_held}, ShowResources(),
                 ResourcesShown(calm_view("live", "2026-01-01T00:00:45Z", {"agent": 1, "gate": 2}, {"agent": 0, "gate": 2},
                                          {"agent": 4, "gate": 2})), ([1, 2, 3, 4], True),
                 id="two gates held of a limit of two"),
    pytest.param({"config": TWO_GATES, "seed": gone_stale}, ShowResources(),
                 ResourcesShown(calm_view("stale", "2026-01-01T00:00:00Z", {"agent": 1, "gate": 1}, {"agent": 1, "gate": 0},
                                          {"agent": 4, "gate": 2})), ([1], True),
                 id="a stale ring says so"),
    pytest.param({"config": fixed(3, 2), "seed": one_agent_held}, ShowResources(),
                 ResourcesShown(calm_view("fixed", None, {"agent": 3, "gate": 2}, {"agent": 1, "gate": 0},
                                          {"agent": 3, "gate": 2}, mode="fixed")), ([], False),
                 id="fixed mode shows the ceilings as the limits"),
])
def test_show_the_governors_live_numbers(given, when, then, ring):
    fakes, resources = governed(given["config"])
    given["seed"](fakes, resources)

    assert resources.show(when) == then
    assert (seqs(), RING.exists()) == ring


def test_showing_writes_no_sample_and_holds_no_slot():
    fakes, resources = governed()
    two_gates_held(fakes, resources)
    fakes.clock.advance(SAMPLE_SECONDS)
    ring, slots = RING.read_bytes(), sorted(path.name for path in SLOTS.iterdir())

    first, second = resources.show(ShowResources()), resources.show(ShowResources())

    assert (RING.read_bytes(), sorted(path.name for path in SLOTS.iterdir())) == (ring, slots)
    assert first == second
    assert first.view["running"] == {"agent": 0, "gate": 2}


def test_a_ring_that_cannot_be_opened_refuses_the_show():
    RING.mkdir(parents=True)
    _, resources = governed()

    shown = resources.show(ShowResources())

    assert isinstance(shown, ResourcesRefused)
    assert shown.kind == "SlotLocksUnavailable"
    assert shown.message != ""


def test_a_show_does_not_eat_the_changes_a_claim_reports():
    fakes, resources = governed()
    two_gates_held(fakes, resources)
    shown_first = wired_app(fakes, governed=True).resources

    shown_first.show(ShowResources())
    after_show = shown_first.claim(GATE)
    without_show = wired_app(fakes, governed=True).resources.claim(GATE)

    assert [(change.kind, change.old, change.new, change.reason) for change in after_show.changes] == [
        ("agent", None, 1, "start"), ("gate", None, 1, "start"), ("gate", 1, 2, "calm")]
    assert after_show.changes == without_show.changes
```

Notes for the engineer:
- `CALM` restates the calm host of `test_claim_slot_adaptive.py`; tests never import from another `test_` module.
- `test_a_show_does_not_eat_the_changes_a_claim_reports` passes before the implementation too (today's view never
  touches the governor); it is the guard that fails if `view()` ever records reported changes (for example by
  calling `_news` or `_once`).
- `ring` is a separate column because `then` must name a `Result` variant (`xarch` rule `scenario-coverage`).

- [ ] **Step 6: Run the new tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/test_show_resources.py`
Expected: 14 failed, 13 passed. The new failures: the three rows of `test_show_the_governors_live_numbers`,
`test_showing_writes_no_sample_and_holds_no_slot` (`KeyError: 'running'`) and
`test_a_ring_that_cannot_be_opened_refuses_the_show` (today's view reads no ring and answers `ResourcesShown`).

- [ ] **Step 7: Write the pure rule**

Create `unlit/modules/resources/application/logic/resources_view.py`:

```python
from collections.abc import Mapping
from dataclasses import asdict
from datetime import UTC, datetime
from typing import Literal

from unlit.modules.resources.domain.host import HostFacts, HostLoad
from unlit.modules.resources.domain.limits import Ceilings, Costs, Reading

SAMPLED_AT_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
"""The UTC text of the newest sample's time in the view, to the whole second."""


def resources_view(
    mode: Literal["adaptive", "fixed"],
    reading: Reading | None,
    running: Mapping[str, int],
    ceilings: Ceilings,
    costs: Costs,
    load: HostLoad,
    facts: HostFacts,
) -> dict[str, object]:
    """The governor's view, its keys in this order: `mode`; `state` (`"fixed"` when `reading` is `None`, else
    `reading.state`); `sampled_at` (`None` when there is no `reading` or no `reading.newest`, else that sample's `at`
    in UTC as `SAMPLED_AT_FORMAT`, the fraction of a second dropped); `limits` (`{"agent", "gate"}`: the ceilings when
    `reading` is `None`, or when `reading.newest` is `None` and `load` is not readable, else the limits of `reading`);
    `running` (the `"agent"` and `"gate"` counts of `running`); `ceilings`, `costs`, `pressure` (the fields of `load`,
    `None` kept) and `facts`, each by its field names. The same arguments always give an equal dict."""
    newest = reading.newest if reading is not None else None
    return {
        "mode": mode,
        "state": "fixed" if reading is None else reading.state,
        "sampled_at": None if newest is None else datetime.fromtimestamp(newest.at, UTC).strftime(SAMPLED_AT_FORMAT),
        "limits": _limits(reading, ceilings, load),
        "running": {"agent": running["agent"], "gate": running["gate"]},
        "ceilings": asdict(ceilings),
        "costs": asdict(costs),
        "pressure": asdict(load),
        "facts": asdict(facts),
    }


def _limits(reading: Reading | None, ceilings: Ceilings, load: HostLoad) -> dict[str, int]:
    if reading is None or (reading.newest is None and not load.readable):
        return asdict(ceilings)
    return {"agent": reading.agent, "gate": reading.gate}
```

`datetime.fromtimestamp` is allowed in `logic/` (`uv run xarch where` lists only `datetime.datetime.now`, `utcnow`,
`today` and `date.today` as never used); `strftime` with `SAMPLED_AT_FORMAT` drops the fraction of a second.

- [ ] **Step 8: Run the unit test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_resources_view.py`
Expected: 6 passed

- [ ] **Step 9: Add `SamplerService.read`**

In `unlit/modules/resources/application/services/sampler_service.py`:

(a) Replace the constructor's docstring line

```python
        """Calls `ring` at the first `refresh` that gets that far, never before, and keeps the ring it answers."""
```

with

```python
        """Calls `ring` at the first `refresh` or `read` that gets that far, never before, and keeps the ring it answers."""
```

(b) Insert this method between `refresh` and `_append`:

```python
    def read(self) -> RingRead:
        """The ring as it reads now, with no sample appended whether one is due or not. Raises only
        `SlotLocksUnavailable`, with the error's text, when the ring cannot be created or read."""
        try:
            self._ring = self._ring or self._make_ring()
            return read_ring(self._ring.read())
        except OSError as error:
            raise SlotLocksUnavailable(str(error)) from error
```

- [ ] **Step 10: Add `GovernorService.view`**

In `unlit/modules/resources/application/services/governor_service.py`:

(a) After the line `from unlit.modules.resources.application.logic.control_law import read_limits, reserve` add:

```python
from unlit.modules.resources.application.logic.resources_view import resources_view
```

(b) Insert this method between `claim` and `release`:

```python
    def view(self) -> dict[str, object]:
        """`{"mode": "off"}` when the governor is off, reading nothing. Otherwise raises the `MachineConfigError` of
        `machine.config()` before anything else is read, and answers `resources_view` of the config's mode, the
        reading, the slots running of each class (counted without the gate lock over its ceiling, so possibly one too
        many while a claim runs, never one too few), the ceilings of that config on `machine.facts()`,
        `machine.costs()`, `machine.load()` and those facts. The reading is `None` in `fixed` mode, where no ring is
        read or made, and `read_limits` of `SamplerService.read()` at the clock's now in `adaptive` mode. Appends no
        sample, keeps no slot, takes no gate lock and leaves the changes a later claim reports as they were. Raises
        `SlotLocksUnavailable` when the slots cannot be counted or the ring cannot be made or read."""
        if not self._governed:
            return {"mode": "off"}
        config = self._machine.config()
        facts = self._machine.facts()
        tops = ceilings(config, facts)
        costs = self._machine.costs()
        load = self._machine.load()
        running = {"agent": self._slots.running("agent", tops.agent), "gate": self._slots.running("gate", tops.gate)}
        reading = None
        if config.mode == "adaptive":
            now = self._clock.now().timestamp()
            reading = read_limits(self._sampler.read(), now=now, ceilings=tops, facts=facts, costs=costs)
        return resources_view(config.mode, reading, running, tops, costs, load, facts)
```

`view()` must not call `_news`, `_once`, `_sampler.refresh` or `_slots.claim`.

- [ ] **Step 11: Point the controller at the governor's view**

In `unlit/modules/resources/application/controller.py`:

(a) Replace `from unlit.modules.resources.domain.errors import MachineConfigError` with:

```python
from unlit.modules.resources.domain.errors import MachineConfigError, SlotLocksUnavailable
```

(b) Replace the body of `show` with:

```python
    def show(self, cmd: ShowResources) -> ShowResourcesResult:
        try:
            return ResourcesShown(self._governor.view())
        except MachineConfigError as error:
            return ResourcesRefused("MachineConfigError", error.at(self._service.config_path))
        except SlotLocksUnavailable as error:
            return ResourcesRefused("SlotLocksUnavailable", error.text)
```

- [ ] **Step 12: Remove `MachineService.view`**

In `unlit/modules/resources/application/services/machine_service.py`:

(a) Delete the whole `def view(self) -> dict[str, object]:` method (its docstring and body, to the end of the file),
so the file ends with the `costs` method.

(b) Delete the two imports only `view` used: the line `from dataclasses import asdict` (and the blank line after
it) and the line `from unlit.modules.resources.application.logic.ceilings import ceilings`.

Check nothing else calls it: `grep -rn "\.view()" unlit tests` prints only
`unlit/modules/resources/application/controller.py` (the governor's `view()`).

- [ ] **Step 13: Run the named tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_resources_view.py tests/modules/resources/application/test_show_resources.py tests/modules/resources/application/test_claim_slot_adaptive.py`
Expected: 50 passed

- [ ] **Step 14: Run ruff, xarch and the test-map check**

Run: `uv run ruff check`
Expected: `All checks passed!` (lines are at most 140 characters; wrap any that is not)

Run: `timeout 600 uv run xarch check --strict`
Expected: `OK: no violations`

Run: `grep -rn test_show_resources docs/project/engine-test-map/`
Expected: no output (no map row to update)

- [ ] **Step 15: Commit**

```bash
git add unlit/modules/resources/application/logic/resources_view.py \
  unlit/modules/resources/application/services/sampler_service.py \
  unlit/modules/resources/application/services/governor_service.py \
  unlit/modules/resources/application/services/machine_service.py \
  unlit/modules/resources/application/controller.py \
  tests/modules/resources/application/logic/test_resources_view.py \
  tests/modules/resources/application/test_show_resources.py
git commit -m "$(cat <<'EOF'
feat(resources): the governor's live numbers as one view

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

If the card branch needs the `Plan-Hash` trailer for hand commits, add the line the run gives (`Plan-Hash: <hash>`)
before the `Co-Authored-By` line.

---

## Self-review (against the spec)

- §1 step limit: first line of the plan; every run step names only the three test files, ruff and xarch.
- §2 / §4.2: `GovernorService.view()` (Step 10) appends no sample (`SamplerService.read`, Step 9), takes no slot
  (`SlotFiles.running`), reads nothing with the governor off; pinned by `test_showing_writes_no_sample_and_holds_no_slot`
  and the off rows.
- §4.1 the pure view, its keys, their order, the limits rule, the whole-second time: Step 7, unit table Step 1 (six
  rows by the spec's ids, whole dict and key order asserted).
- §4.2 order: config first (the `MachineConfigError` rows), facts/ceilings/costs/load, `running` without the lock,
  `fixed` reads no ring (row `fixed mode shows the ceilings as the limits` asserts `RING.exists()` is false),
  `adaptive` reads the ring through `read()`; `_reported`/`_told` untouched (`test_a_show_does_not_eat_the_changes_a_claim_reports`).
- §4.2 `SamplerService.read`: Step 9, raises only `SlotLocksUnavailable`; constructor docstring updated.
- §4.3 controller and the `SlotLocksUnavailable` refusal: Step 11, `test_a_ring_that_cannot_be_opened_refuses_the_show`.
- §4.4 `MachineService.view` removed: Step 12.
- §4.5 error table: off with broken file / refusing store (existing off rows); broken / non-TOML file (existing
  tests); ring a folder (new test); damaged (unit row); unreadable host file (updated test); refusing store and no
  run database (existing rows/tests, still green).
- §5 visible change: Step 3, every governed row and the unreadable-host test compare the whole fresh view.
- §6.1 / §6.2 tests: every id the spec names is present; §6.3 map check in Step 14.
- §7 out of scope: no `gate_nice`, no status envelope, no claim/release/adapter change.
- §8 files and the single commit message: Step 15.
- Placeholders: none; every code step carries its code. Names: `resources_view`, `SAMPLED_AT_FORMAT`,
  `SamplerService.read`, `GovernorService.view` are the same in every step.
- The whole task was run while writing the plan: 50 passed on the three files, `ruff check` and
  `xarch check --strict` clean; before the source steps, 14 of `test_show_resources.py` fail and the unit file does
  not import.
<!-- task-pipeline: validated -->
