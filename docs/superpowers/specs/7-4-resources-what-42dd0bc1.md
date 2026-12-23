# 7.4 resources: what `ShowResources` shows — design

Card `42dd0bc1`, milestone M08 (re-cut), story 7. Parent design:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch `docs/m08-recut-spec` (cited below
as "parent"); parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 7.4 (lines 781-800).

## 1. Step limit rule (read first)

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

## 2. What it delivers

`ShowResources` answers the governor's live view of the machine: its mode, the state of the sample ring, the limit of
each class now, the slots running machine-wide, the ceilings, the costs, the pressure read now and the facts. Showing
**appends no sample and takes no slot** (parent 9.4, line 455-456: "the command writes no sample and takes no slot").

`unlit status` composing this view into its envelope is story 10, not this card.

## 3. Inherited constraints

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

## 4. Observable behavior

### 4.1 The pure view: `resources_view`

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

### 4.2 `GovernorService.view()`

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

### 4.3 `ResourcesController.show`

- `ResourcesShown(governor.view())`.
- `MachineConfigError` -> `ResourcesRefused("MachineConfigError", error.at(config_path))`, unchanged.
- `SlotLocksUnavailable` -> `ResourcesRefused("SlotLocksUnavailable", error.text)`. A view cannot report a running
  count it could not take, and the parent's states (9.4) have no value for it; a refusal says why instead of showing
  numbers that are not true. (A claim in the same situation is decided in-process, parent 8.7 last row; a view has no
  in-process count worth showing.)

### 4.4 `MachineService.view()` goes

Once the controller shows the governor's view, `MachineService.view()` has no caller: it is removed (dead code under
`xarch check --strict`). `config`, `facts`, `load`, `costs`, `config_path` stay as they are.

### 4.5 Error paths, summarized

| Condition | Answer |
|---|---|
| governor off (even with a broken machine file, a refusing store) | `ResourcesShown({"mode": "off"})` |
| machine file broken / not TOML | `ResourcesRefused("MachineConfigError", "<file>: <key>: <rule>")`, as today |
| ring path cannot be opened (e.g. a folder), `adaptive` | `ResourcesRefused("SlotLocksUnavailable", <OS error text>)` |
| ring damaged | `state "damaged"`, limits `FLOOR` (or ceilings when no sample counts and the load is unreadable) |
| unreadable host file | unknown fact / `None` pressure value, no refusal, as today |
| refusing run store | default costs, as today |
| no run database | default costs and none made, as today (`write_step_costs` in `run_events.py` keeps seeding through `show`) |

## 5. Existing behavior that changes visibly

Every governed `ResourcesShown` answered by today's tests gains the keys `state`, `sampled_at`, `limits`, `running`.
On a fresh sandbox (no ring, no slots, the existing rows' host files have no readable load): `adaptive` gives
`state "empty"`, `sampled_at None`, `limits` = the ceilings (section 4.1, the unreadable-load rule), `running`
`{"agent": 0, "gate": 0}`; `fixed` gives `state "fixed"`, `sampled_at None`, `limits` = the ceilings. The expected
dicts of `test_show_resources` (governed rows) and of `test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal`
are updated to the full view; no row is removed or renamed, and the dict comparison stays whole (no test loosened).
Tests that read single keys (`costs`, `facts`, `pressure`, `mode`) are unchanged.

## 6. Tests

Run only these files in implement and review:
`tests/modules/resources/application/logic/test_resources_view.py`,
`tests/modules/resources/application/test_show_resources.py`, and, as a regression check of the service that
changes, `tests/modules/resources/application/test_claim_slot_adaptive.py`.

### 6.1 Unit tier: `tests/modules/resources/application/logic/test_resources_view.py` (new)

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

### 6.2 Integration tier: `tests/modules/resources/application/test_show_resources.py` (extended)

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

### 6.3 Engine test map

No row of `docs/project/engine-test-map/` names a test of `test_show_resources.py` (checked by the exploration);
none is renamed or removed, so the map is unchanged. The implementer re-checks with
`grep -rn test_show_resources docs/project/engine-test-map/`.

## 7. Out of scope

- `unlit status` and its `resources` key in the envelope, live leases only: story 10.
- The view's key `gate_nice`: task 9.2a.
- Any change to claims, releases, sampling cadence, the control law or the slot adapter (tasks 6.x, 7.1-7.3).
- Not creating an empty ring file on a first view (section 4.2): would need an adapter change; the file holds no
  sample.
- The steps' side (story 8), the command line, events.

## 8. Files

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

## 9. Review focus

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
