STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

> The spec this plan implements, `docs/superpowers/specs/6-1-resources-the-0a169128.md`, is prepended verbatim below; the plan starts at "Implementation Plan".

# 6.1 resources: the machine file and the ceilings — design

Card `0a169128`, story `586536e9` (M08 re-cut). Parent design:
`git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (cited below as
"design"); parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan"), Task 6.1 at plan lines 549-581.

## 0. Step limit (read first)

**In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`.** A step has a 30-minute limit, and the whole suite
with the run's temp folder on disk does not fit in it. Run only the test files this spec names (section 6), plus
`uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What this card delivers

The machine file `config.toml` (design 8.2, lines 203-212) is read and checked, and the two ceilings (`agent`,
`gate`) are derived from it and from the machine's facts (design 8.2, lines 233-237). `unlit`'s resources view
(`ResourcesController.show`) shows the mode and the ceilings, and refuses with the file, the key and the rule when
the machine file breaks a rule.

Nothing takes a slot yet; no step of a run reads the ceilings yet. That is later cards (section 8).

## 2. The machine file

**Where.** `config.toml` in `Settings.config_dir` (already `$XDG_CONFIG_HOME/unlit`, else `$HOME/.config/unlit`, else
`None`; `unlit/bootstrap/settings.py:19,48-53`). Design 8.2 line 203.

**No file means the defaults** (design 8.2 line 203). A `None` config folder also means the defaults.

**The shape** (design 8.2 lines 205-212):

```toml
version = 1

[resources]
mode = "adaptive"     # or "fixed"
agents_max = "auto"   # an integer from 1 to 64, or "auto"
gates_max = "auto"    # an integer from 1 to 64, or "auto"
gate_nice = 10        # an integer from 0 to 19
```

Every key of `[resources]` is optional; the table itself is optional. `version` is required whenever a file exists.

### 2.1 The rules, and the problem each break gives

A problem is a pair `(key, message)`. `key` is the dotted path of the key in the file. The rules, with the exact
message text:

| Rule | Key | Message |
|---|---|---|
| `version` is present and is the integer 1 (not `true`, not `1.0`, not `"1"`) | `version` | `must be exactly 1` |
| `resources`, when present, is a table | `resources` | `must be a table` |
| No top-level key other than `version` and `resources` | the key, e.g. `runs` | `is not a known key` |
| No key in `[resources]` other than the four | `resources.<key>` | `is not a known key` |
| `mode` is `"adaptive"` or `"fixed"` | `resources.mode` | `must be "adaptive" or "fixed"` |
| `agents_max` is an integer from 1 to 64, or the string `"auto"` | `resources.agents_max` | `must be an integer from 1 to 64 or "auto"` |
| `gates_max` is an integer from 1 to 64, or the string `"auto"` | `resources.gates_max` | `must be an integer from 1 to 64 or "auto"` |
| `gate_nice` is an integer from 0 to 19 | `resources.gate_nice` | `must be an integer from 0 to 19` |

- A boolean is never an integer here: `gates_max = true` and `version = true` break their rule (Python's `bool` is an
  `int`; the check must exclude it).
- The rule is checked as written for every key: a float (`gates_max = 2.0`), a string other than `"auto"`
  (`gates_max = "two"`, `gates_max = "AUTO"`), 0, 65 and a negative number all break it.

### 2.2 Every problem at once, in a fixed order

`read_machine_config` collects every problem of the document before it raises, and raises once with all of them, in
this order (so a test can pin the tuple):

1. a missing `version` first, as `("version", "must be exactly 1")`;
2. then the top-level keys in the document's order (`tomllib` keeps it), and for the `resources` table its keys in
   the document's order.

A `resources` that is not a table gives its one problem and nothing inside it is checked.

### 2.3 How a broken file answers

Design 8.2 lines 239-241: "the first claim answers the file and the key". The resources view refuses with
`ResourcesRefused("MachineConfigError", "<path>: <key>: <message>")`, where `<path>` is the file's path as
`str(config_dir / "config.toml")` and `<key>: <message>` is the **first** problem of the tuple (section 2.2). Example
from the card and plan line 575:

```
ResourcesRefused("MachineConfigError", '<SANDBOX>/config/config.toml: resources.gates_max: must be an integer from 1 to 64 or "auto"')
```

A file that cannot be read as TOML (bad syntax, bytes that are not UTF-8, an `OSError` such as no read permission)
raises `MachineConfigError` from the adapter with one problem whose key is empty; it renders without the key part:
`"<path>: is not TOML: <the decoder's text>"` for syntax and UTF-8, `"<path>: cannot be read: <the error's text>"` for
an `OSError`. A folder named `config.toml` is an `OSError` and refuses the same way.

With the governor off (`Settings.resources` is `False`) the view stays `{"mode": "off"}` and reads nothing: a broken
machine file does not refuse then.

Out of scope here (design 13, question 6, line 556): checking the machine file when `unlit run` or `unlit resume`
starts. Nothing in the run engine reads the file in this card.

## 3. The ceilings

Design 8.2 lines 233-237, design 13 question 10 (line 560: the caps of `auto`, 8 and 4, are constants, not settings);
plan Global Constraints ("`auto` caps 8 agents and 4 gates; `gate_nice` default 10").

With `ram_gib = facts.ram_mb // 1024`:

- `auto` agents = `min(cores // 2, ram_gib // 2)`, then at least 1, then at most 8.
- `auto` gates = `min(cores // 4, ram_gib // G)`, `G = 6` when `facts.temp_on_tmpfs` else 4, then at least 1, then
  at most 4; then at most 2 when `facts.rotational`.
- An explicit number in the machine file replaces `auto` for its class as it is (1 to 64): it is not capped by 8, 4
  or the rotational 2. So `gates_max = 12` gives a gate ceiling of 12 on any machine.
- The mode does not change the ceilings. (In `fixed` the limit is always the ceiling — design 8.7 — which is the law's
  card, not this one.)

The unknown machine (no `/proc`, no `/sys`) has the facts 4 cores and 8 GiB (design 8.2 table, already in
`read_facts`), so its ceilings are agent 2, gate 1.

## 4. The view

`ResourcesController.show(ShowResources())` answers, with the governor on:

```python
ResourcesShown({
    "mode": "adaptive" | "fixed",          # from the machine file, "adaptive" by default
    "facts": {...},                        # as today
    "pressure": {...},                     # as today
    "ceilings": {"agent": int, "gate": int},
})
```

and, with the governor off, `ResourcesShown({"mode": "off"})` as today. A broken machine file answers the refusal of
section 2.3 instead of `ResourcesShown`. `gate_nice` is read and checked but not shown (the card names only `mode`
and `ceilings`).

The machine file is read at the first `show` that succeeds and kept for the life of the service, like the facts
(design 8.2 line 223, "read once per process"). A refusal is not kept: the next `show` reads the file again.

## 5. Units, names and types

Interfaces fixed by the card and plan lines 562-575. Paths under `unlit/modules/resources/`; each new path was checked
with `uv run xarch where` (section 7).

| File | Holds |
|---|---|
| `domain/limits.py` | `SlotKind = Literal["agent", "gate"]`; `@dataclass(frozen=True) MachineConfig(mode: Literal["adaptive", "fixed"] = "adaptive", agents_max: int \| None = None, gates_max: int \| None = None, gate_nice: int = 10)` (`None` is `auto`); `@dataclass(frozen=True) Ceilings(agent: int, gate: int)` with `of(kind: SlotKind) -> int` (the field of that name). |
| `domain/errors.py` | `MachineConfigError(Exception)` with `problems: tuple[tuple[str, str], ...]` (never empty) and `at(path: str) -> str` giving the refusal text of section 2.3 for the first problem (`"<path>: <key>: <message>"`, or `"<path>: <message>"` when the key is empty). |
| `application/logic/machine_config.py` | `read_machine_config(document: Mapping[str, object] \| None) -> MachineConfig`: `None` is `MachineConfig()`; otherwise the rules of 2.1 in the order of 2.2, raising `MachineConfigError(problems)`; `"auto"` maps to `None`. |
| `application/logic/ceilings.py` | `auto_ceilings(facts: HostFacts) -> Ceilings`; `ceilings(config: MachineConfig, facts: HostFacts) -> Ceilings` (section 3). The caps 8, 4 and 2 and the divisors 6 and 4 are module constants. |
| `application/ports/machine_file.py` | `class MachineFile(Protocol)`: `path: str` (the file's path, `""` when there is no folder); `document() -> Mapping[str, object] \| None`, raising `MachineConfigError` for a file that is not TOML or cannot be read. |
| `adapters/toml_machine_file.py` | `TomlMachineFile(files: LocalFiles, folder: Path \| None)`: reads `folder / "config.toml"` through `LocalFiles.read_text` with `tomllib.loads`; `None` folder or no file gives `None`. Modeled on `unlit/modules/profile/adapters/toml_profile_file.py`. |

Changes:

- `application/services/machine_service.py`: `MachineService(reader: HostReader, machine_file: MachineFile, governed: bool, temp_dir: str)`; new
  `config() -> MachineConfig` (section 4's read-once rule; raises `MachineConfigError` from the port or from
  `read_machine_config`); `view()` per section 4. Docstrings updated to the new contract.
- `application/controller.py`: `show` catches `MachineConfigError` and answers
  `ResourcesRefused("MachineConfigError", error.at(machine_file.path))`. The controller gets the path from the
  service (a `MachineService.config_path` property returning the port's `path`), so the controller does not hold the
  port.
- `unlit/bootstrap/ports.py`: `ResourcesPorts` gains `machine_file: MachineFile`.
- `unlit/bootstrap/app.py` `_resources` (lines 324-327): builds `TomlMachineFile(files, settings.config_dir)` into the
  ports and passes it to `MachineService`.

The `TomlMachineFile` constructor takes `files: LocalFiles` in addition to the card's `folder`, as the profile adapter
does; the card's `TomlMachineFile(folder)` signature is read as "the folder is its other argument". The port's `path`
attribute is an addition to the card's interface: it is the only way the refusal can name the file without the
controller knowing the settings.

## 6. Tests that prove it

All files are tables of `pytest.param(..., id="...")` in the given / when / then shape the module already uses. No
new `Fake*` class; temporary files only through `tmp_path` or the sandbox of `tests/fakes/edges.py`.

### 6.1 `tests/modules/resources/application/logic/test_machine_config.py` — unit tier

Why unit: `read_machine_config` is a pure function over a mapping (xarch names this file for it, unit tier).

Table `test_read_machine_config(document, expected)` — the card's six ids, plus edge rows:

| id | document | expected |
|---|---|---|
| `no file is the defaults` | `None` | `MachineConfig()` |
| `fixed with numbers` | `{"version": 1, "resources": {"mode": "fixed", "agents_max": 3, "gates_max": 2, "gate_nice": 15}}` | `MachineConfig("fixed", 3, 2, 15)` |
| `auto is none` | `{"version": 1, "resources": {"agents_max": "auto", "gates_max": "auto"}}` | `MachineConfig()` |
| `only the version is the defaults` | `{"version": 1}` | `MachineConfig()` |
| `the bounds are accepted` | `agents_max = 1`, `gates_max = 64`, `gate_nice = 0`; and a second row `gate_nice = 19` | the values |

Table `test_read_machine_config_refuses(document, problems)` — `pytest.raises(MachineConfigError)` and
`caught.value.problems == problems`:

| id | document | problems |
|---|---|---|
| `a typo in gates_max` | `{"version": 1, "resources": {"gates_max": "two"}}` | `(("resources.gates_max", 'must be an integer from 1 to 64 or "auto"'),)` |
| `an unknown key` | `{"version": 1, "resources": {"gate_max": 2}}` | `(("resources.gate_max", "is not a known key"),)` |
| `an unknown table` | `{"version": 1, "runs": {}}` | `(("runs", "is not a known key"),)` |
| `version 2` | `{"version": 2}` | `(("version", "must be exactly 1"),)` |
| `no version` | `{"resources": {}}` | `(("version", "must be exactly 1"),)` |
| `a boolean is not a number` | `{"version": True, "resources": {"agents_max": True}}` | version and agents_max problems, in that order |
| `out of range` | `agents_max = 0`, `gates_max = 65`, `gate_nice = 20` | three problems in document order |
| `a float is not an integer` | `gates_max = 2.0` | the gates_max problem |
| `resources not a table` | `{"version": 1, "resources": 3}` | `(("resources", "must be a table"),)` |
| `several problems come together` | `{"runs": 1, "resources": {"mode": "slow", "extra": "x", "gate_nice": -1}}` | `(("version", "must be exactly 1"), ("runs", "is not a known key"), ("resources.mode", 'must be "adaptive" or "fixed"'), ("resources.extra", "is not a known key"), ("resources.gate_nice", "must be an integer from 0 to 19"))` |

Plus `test_the_refusal_names_the_file_and_the_first_key`: `MachineConfigError` of two problems, `.at("/c/config.toml")`
is `"/c/config.toml: resources.mode: must be \"adaptive\" or \"fixed\""`; and one with an empty key renders
`"/c/config.toml: is not TOML: ..."`. (This reaches `domain/errors.py`; xarch names
`tests/modules/resources/domain/test_errors.py` for it, see section 7.)

Fails first with: `ModuleNotFoundError: No module named 'unlit.modules.resources.application.logic.machine_config'`.

### 6.2 `tests/modules/resources/application/logic/test_ceilings.py` — unit tier

Why unit: `auto_ceilings` and `ceilings` are pure functions of `MachineConfig` and `HostFacts`.

Table `test_ceilings(config, facts, expected)`, the card's rows with `ram_mb = GiB * 1024`, `swap_mb = 0`:

| id | config | facts | expected `Ceilings` |
|---|---|---|---|
| `sixteen cores and 64 GiB` | `MachineConfig()` | 16, 64 | `(8, 4)` |
| `eight cores and 16 GiB` | default | 8, 16 | `(4, 2)` |
| `four cores and 8 GiB` | default | 4, 8 | `(2, 1)` |
| `two cores and 2 GiB` | default | 2, 2 | `(1, 1)` |
| `sixty-four cores and 256 GiB are capped` | default | 64, 256 | `(8, 4)` |
| `a tmpfs temp folder costs memory` | default | 16, 16, `temp_on_tmpfs=True` | gate 2 (agent 8) |
| `a spinning disk holds gates at two` | default | 16, 64, `rotational=True` | gate 2 (agent 8) |
| `an explicit 12 wins over auto` | `MachineConfig(gates_max=12)` | 16, 64 | gate 12 (agent 8) |
| `an explicit number is not capped by the disk` | `MachineConfig(agents_max=20, gates_max=5)` | 16, 64, rotational | `(20, 5)` |
| `fixed mode keeps the same ceilings` | `MachineConfig(mode="fixed")` | 16, 64 | `(8, 4)` |

Plus `test_of_names_the_class`: `Ceilings(3, 1).of("agent") == 3` and `.of("gate") == 1` (reaches `domain/limits.py`).
And `test_auto_ceilings_is_ceilings_of_the_defaults` over two of the machines above.

Fails first with: `ModuleNotFoundError: ...ceilings`.

### 6.3 `tests/modules/resources/adapters/test_toml_machine_file.py` — adapter (unit tier per xarch), real files

Why this tier: the adapter is the only code that touches the file system and `tomllib`; it runs against real files
under `tmp_path` with a real `LocalFiles()`, as `tests/modules/profile/adapters/test_toml_profile_file.py` does.

- `the file is read as a document`: `config.toml` with `version = 1\n[resources]\ngates_max = 2\n` gives
  `{"version": 1, "resources": {"gates_max": 2}}`; `path` is `str(tmp_path / "config.toml")`.
- `no file is none`: empty folder gives `None`.
- `no folder is none`: `TomlMachineFile(LocalFiles(), None).document() is None` and its `path == ""`.
- Table `refuses`: `b"version = "` (id `broken TOML`), `b"\xff\xfe\x00"` (id `bytes that are not UTF-8`), a folder
  named `config.toml` (id `a folder in its place`): each raises `MachineConfigError` with one problem whose key is
  `""`; the first two messages start with `is not TOML: `, the folder's with `cannot be read: `.

Fails first with: `ModuleNotFoundError: ...toml_machine_file`.

### 6.4 `tests/modules/resources/application/test_show_resources.py` — integration tier (modified)

Why integration: the use case through the real wired program (`wired.py`, `build_app`), the machine file a real file
under `SANDBOX / "config"`, the host files under `SANDBOX / "host"`.

Existing rows and tests gain `"ceilings"`; the expected views otherwise stay as they are:

- `the governor off shows only the mode`: unchanged `{"mode": "off"}`.
- `a machine of sixteen cores and 64 GiB`: `"ceilings": {"agent": 8, "gate": 4}`.
- `no proc at all gives the unknown machine`: `{"agent": 2, "gate": 1}`.
- `a spinning disk and the temp folder on tmpfs`: 16 cores, 64 GiB, tmpfs and rotational: `{"agent": 8, "gate": 2}`.
- `test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal`: `{"agent": 2, "gate": 1}`.

New rows (a `"config"` entry in `given`, the text written to `SANDBOX / "config" / "config.toml"` before `show`; the
wiring does not make `SANDBOX / "config"`, so the test makes it with `mkdir(parents=True, exist_ok=True)` first):

- `fixed with numbers in the machine file`: `version = 1\n[resources]\nmode = "fixed"\nagents_max = 3\ngates_max = 12\n`
  on MACHINE gives `"mode": "fixed"`, `"ceilings": {"agent": 3, "gate": 12}`.
- `a broken machine file refuses naming the file and the key`: `version = 1\n[resources]\ngates_max = "two"\n` gives
  `ResourcesRefused("MachineConfigError", f'{SANDBOX / "config" / "config.toml"}: resources.gates_max: must be an integer from 1 to 64 or "auto"')`.
- `a machine file that is not TOML refuses`: `version = ` gives a `ResourcesRefused` whose kind is
  `"MachineConfigError"` and whose message starts with `f"{SANDBOX / 'config' / 'config.toml'}: is not TOML: "`.
- `the governor off reads no machine file`: governed `False`, the broken file above: `ResourcesShown({"mode": "off"})`.

New test `test_a_fixed_machine_file_is_seen_at_the_next_show`: write the broken file, `show` refuses; rewrite it
valid, the same controller's next `show` answers `ResourcesShown` (a refusal is not kept, section 4).

## 7. Constraints inherited

- Card size: at most about 300 changed lines of code and tests (CLAUDE.md; plan Global Constraints line 22).
- Gates, but see section 0 for what a step may run: `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict` (plan line 23).
- `uv run xarch where <path>` before creating a file (plan line 25). Output for the new files: `domain/limits.py` and
  `domain/errors.py` may import only the module's `domain/` and `kernel/`; `application/logic/*.py` only
  `application/logic/` and `domain/`; the port only `application/ports/` and `domain/`; the adapter its `adapters/`,
  `application/ports/`, `domain/` and `infra/`. xarch names `tests/modules/resources/domain/test_limits.py`,
  `tests/modules/resources/domain/test_errors.py` and `tests/modules/resources/application/ports/test_machine_file.py`
  as the tests of three new files; the existing `domain/host.py` and `ports/host_reader.py` have no such test files
  and `xarch check --strict` passes, so the tests above, which import these files, are expected to be enough. If
  `xarch check --strict` flags one, move the relevant rows (`test_of_names_the_class`, the `.at` test) into the file it
  names rather than add new behaviour.
- The new port is named by `MachineService` and `bootstrap/ports.py` in this card (dead-code guard; plan line 26).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; every touched docstring is updated
  (plan line 27).
- Tests run real code and fake only the edges; no new `Fake*`; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` untouched (plan lines 28-30).
- Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1 (plan line 31).
- Temporary files only through `tempfile`, `tmp_path` or the sandbox (plan line 32).
- No test asserts on the wall clock (plan line 35).
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes. If the implementer renames one
  of the four parametrized ids of `test_show_resources`, they update every map row naming it.
- Constants (plan line 36-41, design 13 question 10): `auto` caps 8 agents and 4 gates; `gate_nice` default 10.

## 8. Out of scope

- The profile's `[resources]` keys (`unlit.toml`, design 8.2 lines 214-221): card 8.7.
- Checking the machine file when `unlit run` / `unlit resume` start (design 13 question 6): not this milestone.
- The law (`read_limits`, AIMD, start, raise, cut): cards 6.2 and 6.3. What a step of a class costs: card 6.4.
- Slots, claims, the `fixed` limit equal to the ceiling, `gate_nice` applied to verification commands, the step
  failing on a broken machine file at its first claim: story 7 (cards 7.1-7.4; plan Review Focus 2 places
  `a broken machine file refuses the claim` in 7.2).
- `unlit status` showing resources (design 13 question 15): story 9.
- Any CLI command or output change.

## 9. Error paths, summarised

| Condition | Answer |
|---|---|
| Governor off, any file | `ResourcesShown({"mode": "off"})`, nothing read |
| No config folder / no `config.toml` | defaults: `adaptive`, auto ceilings |
| File breaks one or more rules | `ResourcesRefused("MachineConfigError", "<path>: <first key>: <message>")` |
| File not TOML / not UTF-8 | `ResourcesRefused("MachineConfigError", "<path>: is not TOML: <text>")` |
| File unreadable (`OSError`, a folder) | `ResourcesRefused("MachineConfigError", "<path>: cannot be read: <text>")` |
| Host files missing or unreadable | unknown facts (as today), ceilings from them, never a refusal |

---

# 6.1 resources: the machine file and the ceilings Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Read and check the machine file `config.toml`, derive the `agent` and `gate` ceilings from it and the
machine's facts, and show the mode and the ceilings in the resources view (or refuse naming the file and the key).

**Architecture:** Two pure rules in `application/logic/` (`read_machine_config`, `ceilings`) over two new domain
values (`MachineConfig`, `Ceilings`) and one domain error (`MachineConfigError`). A new port `MachineFile` with a TOML
adapter `TomlMachineFile` gives the parsed document. `MachineService` reads the file once (a refusal is not kept) and
adds `mode` and `ceilings` to its view; `ResourcesController.show` turns a `MachineConfigError` into
`ResourcesRefused`. `bootstrap` wires the adapter.

**Tech Stack:** Python 3.13, `tomllib`, `pytest` (tables of `pytest.param`), `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/6-1-resources-the-0a169128.md` (prepended above, verbatim).

## Global Constraints

- STEP LIMIT (spec section 0): never run `uv run pytest -q -n 4`, never a whole folder such as `tests/` or
  `tests/modules/`. Run only the test files named in each task, plus `uv run ruff check` and
  `uv run xarch check --strict`.
- A card changes at most about 300 lines of code and tests (CLAUDE.md). Keep every function as short as the code
  below; add nothing the plan does not show.
- `uv run xarch where <path>` before creating a file (already run by the planner; the output is in spec section 7).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; every touched
  docstring is updated.
- Tests run real code and fake only the edges; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited. Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION`
  stays 1.
- Temporary files only through `tmp_path` or the sandbox of `tests/fakes/edges.py`. Never write to `/tmp` by name.
- No test asserts on the wall clock.
- No test is renamed or removed (the four ids of `test_show_resources` keep their names), so no row of
  `docs/project/engine-test-map/` changes.
- Constants: `auto` caps 8 agents and 4 gates; `gate_nice` default 10; a spinning disk caps `auto` gates at 2; the GiB
  per `auto` gate is 6 with the temp folder on tmpfs, else 4.
- The exact problem messages (spec 2.1): `must be exactly 1`, `must be a table`, `is not a known key`,
  `must be "adaptive" or "fixed"`, `must be an integer from 1 to 64 or "auto"`, `must be an integer from 0 to 19`.
- Never run `git stash`; never `pkill`/`killall`; stop a stuck test with `timeout`.

## Review Focus

1. **The machine file is edited after a good `show`.** A person who fixes or changes `config.toml` while a process
   lives expects the process to keep what it read (read once, spec section 4). Pinned by
   `test_a_machine_file_changed_after_a_good_show_is_not_read_again` in Task 4.
2. **`config.toml` exists but has no read permission.** Expected: refuse with `"<path>: cannot be read: <text>"`, not a
   traceback. Pinned by `test_a_file_without_read_permission_cannot_be_read` in Task 3.
3. **The config folder itself does not exist** (`~/.config/unlit` never made). Expected: the defaults, no error.
   Pinned by `test_a_missing_folder_is_none` in Task 3.
4. **An empty `config.toml`.** It parses to `{}`; expected: refuse with `version: must be exactly 1`, not the defaults.
   Pinned by the row `an empty file has no version` in Task 1.
5. **A value of the wrong type or case**: `mode = 1`, `gates_max = "AUTO"`, `gate_nice = -1`. Expected: each breaks its
   rule. Pinned by the rows `a number is not a mode` and `auto is lower case only` in Task 1 (and `-1` in
   `several problems come together`).

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/resources/domain/limits.py` (create) | 1 | `SlotKind`, `MachineConfig`, `Ceilings` |
| `unlit/modules/resources/domain/errors.py` (create) | 1 | `MachineConfigError` and its refusal text |
| `unlit/modules/resources/application/logic/machine_config.py` (create) | 1 | the rules of the machine file |
| `unlit/modules/resources/application/logic/ceilings.py` (create) | 2 | `auto_ceilings`, `ceilings` |
| `unlit/modules/resources/adapters/toml_machine_file.py` (create) | 3 | reads `config.toml` as a TOML document |
| `unlit/modules/resources/application/ports/machine_file.py` (create) | 4 | `MachineFile` protocol |
| `unlit/modules/resources/application/services/machine_service.py` (modify) | 4 | `config()`, `config_path`, view gains mode and ceilings |
| `unlit/modules/resources/application/controller.py` (modify) | 4 | refuse on `MachineConfigError` |
| `unlit/bootstrap/ports.py` (modify) | 4 | `ResourcesPorts.machine_file` |
| `unlit/bootstrap/app.py` (modify) | 4 | wire `TomlMachineFile` |
| `tests/modules/resources/domain/__init__.py` (create, empty) | 1 | test package |
| `tests/modules/resources/domain/test_limits.py` (create) | 1 | `Ceilings.of` |
| `tests/modules/resources/domain/test_errors.py` (create) | 1 | `MachineConfigError.at` |
| `tests/modules/resources/application/logic/test_machine_config.py` (create) | 1 | the rules |
| `tests/modules/resources/application/logic/test_ceilings.py` (create) | 2 | the ceilings |
| `tests/modules/resources/adapters/test_toml_machine_file.py` (create) | 3 | the adapter on real files |
| `tests/modules/resources/application/test_show_resources.py` (modify) | 4 | the use case through the wired app |

Note on test placement: the `Ceilings.of` test and the `.at` test live in `tests/modules/resources/domain/test_limits.py`
and `tests/modules/resources/domain/test_errors.py`, the files `xarch where` names for `domain/limits.py` and
`domain/errors.py` (spec section 7 allows this move). Same tests, same assertions as spec 6.1 and 6.2.

Note on xarch between tasks: the `dead-code` guard here (`untested: true`) fails only a file that no test of its tier
reaches. Each task's new files are reached by that task's own tests, so `uv run xarch check --strict` is expected to be
green after every task.

---

### Task 1: The machine config values, the error, and the rules of the file

**Files:**
- Create: `unlit/modules/resources/domain/limits.py`
- Create: `unlit/modules/resources/domain/errors.py`
- Create: `unlit/modules/resources/application/logic/machine_config.py`
- Create: `tests/modules/resources/domain/__init__.py` (empty file)
- Test: `tests/modules/resources/domain/test_limits.py`
- Test: `tests/modules/resources/domain/test_errors.py`
- Test: `tests/modules/resources/application/logic/test_machine_config.py`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces:
  - `unlit.modules.resources.domain.limits`: `SlotKind = Literal["agent", "gate"]`;
    `@dataclass(frozen=True) class MachineConfig(mode: Literal["adaptive", "fixed"] = "adaptive", agents_max: int | None = None, gates_max: int | None = None, gate_nice: int = 10)`;
    `@dataclass(frozen=True) class Ceilings(agent: int, gate: int)` with `of(self, kind: SlotKind) -> int`.
  - `unlit.modules.resources.domain.errors`: `class MachineConfigError(Exception)` with
    `__init__(self, problems: tuple[tuple[str, str], ...])`, attribute `problems`, and `at(self, path: str) -> str`.
  - `unlit.modules.resources.application.logic.machine_config`:
    `read_machine_config(document: Mapping[str, object] | None) -> MachineConfig`.

- [ ] **Step 1: Write the failing tests**

Create the empty file `tests/modules/resources/domain/__init__.py`.

Create `tests/modules/resources/domain/test_limits.py`:

```python
from unlit.modules.resources.domain.limits import Ceilings


def test_of_names_the_class():
    limits = Ceilings(agent=3, gate=1)

    assert (limits.of("agent"), limits.of("gate")) == (3, 1)
```

Create `tests/modules/resources/domain/test_errors.py`:

```python
import pytest

from unlit.modules.resources.domain.errors import MachineConfigError


@pytest.mark.parametrize("problems, text", [
    pytest.param((("resources.mode", 'must be "adaptive" or "fixed"'), ("resources.extra", "is not a known key")),
                 '/c/config.toml: resources.mode: must be "adaptive" or "fixed"',
                 id="the refusal names the file and the first key"),
    pytest.param((("", "is not TOML: Invalid value (at end of document)"),),
                 "/c/config.toml: is not TOML: Invalid value (at end of document)",
                 id="an empty key names only the file"),
])
def test_the_refusal_names_the_file_and_the_first_key(problems, text):
    assert MachineConfigError(problems).at("/c/config.toml") == text


def test_an_error_without_a_problem_is_refused():
    with pytest.raises(ValueError):
        MachineConfigError(())
```

Create `tests/modules/resources/application/logic/test_machine_config.py`:

```python
import pytest

from unlit.modules.resources.application.logic.machine_config import read_machine_config
from unlit.modules.resources.domain.errors import MachineConfigError
from unlit.modules.resources.domain.limits import MachineConfig

MAX = 'must be an integer from 1 to 64 or "auto"'
NICE = "must be an integer from 0 to 19"
MODE = 'must be "adaptive" or "fixed"'
VERSION = ("version", "must be exactly 1")


@pytest.mark.parametrize("document, expected", [
    pytest.param(None, MachineConfig(), id="no file is the defaults"),
    pytest.param({"version": 1, "resources": {"mode": "fixed", "agents_max": 3, "gates_max": 2, "gate_nice": 15}},
                 MachineConfig("fixed", 3, 2, 15), id="fixed with numbers"),
    pytest.param({"version": 1, "resources": {"agents_max": "auto", "gates_max": "auto"}}, MachineConfig(),
                 id="auto is none"),
    pytest.param({"version": 1}, MachineConfig(), id="only the version is the defaults"),
    pytest.param({"version": 1, "resources": {"agents_max": 1, "gates_max": 64, "gate_nice": 0}},
                 MachineConfig(agents_max=1, gates_max=64, gate_nice=0), id="the bounds are accepted"),
    pytest.param({"version": 1, "resources": {"gate_nice": 19}}, MachineConfig(gate_nice=19),
                 id="the top nice is accepted"),
])
def test_read_machine_config(document, expected):
    assert read_machine_config(document) == expected


@pytest.mark.parametrize("document, problems", [
    pytest.param({"version": 1, "resources": {"gates_max": "two"}}, (("resources.gates_max", MAX),),
                 id="a typo in gates_max"),
    pytest.param({"version": 1, "resources": {"gate_max": 2}}, (("resources.gate_max", "is not a known key"),),
                 id="an unknown key"),
    pytest.param({"version": 1, "runs": {}}, (("runs", "is not a known key"),), id="an unknown table"),
    pytest.param({"version": 2}, (VERSION,), id="version 2"),
    pytest.param({"resources": {}}, (VERSION,), id="no version"),
    pytest.param({}, (VERSION,), id="an empty file has no version"),
    pytest.param({"version": True, "resources": {"agents_max": True}}, (VERSION, ("resources.agents_max", MAX)),
                 id="a boolean is not a number"),
    pytest.param({"version": 1, "resources": {"agents_max": 0, "gates_max": 65, "gate_nice": 20}},
                 (("resources.agents_max", MAX), ("resources.gates_max", MAX), ("resources.gate_nice", NICE)),
                 id="out of range"),
    pytest.param({"version": 1, "resources": {"gates_max": 2.0}}, (("resources.gates_max", MAX),),
                 id="a float is not an integer"),
    pytest.param({"version": 1, "resources": {"gates_max": "AUTO"}}, (("resources.gates_max", MAX),),
                 id="auto is lower case only"),
    pytest.param({"version": 1, "resources": {"mode": 1}}, (("resources.mode", MODE),), id="a number is not a mode"),
    pytest.param({"version": 1, "resources": 3}, (("resources", "must be a table"),), id="resources not a table"),
    pytest.param({"runs": 1, "resources": {"mode": "slow", "extra": "x", "gate_nice": -1}},
                 (VERSION, ("runs", "is not a known key"), ("resources.mode", MODE),
                  ("resources.extra", "is not a known key"), ("resources.gate_nice", NICE)),
                 id="several problems come together"),
])
def test_read_machine_config_refuses(document, problems):
    with pytest.raises(MachineConfigError) as caught:
        read_machine_config(document)

    assert caught.value.problems == problems
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/resources/domain/test_limits.py tests/modules/resources/domain/test_errors.py tests/modules/resources/application/logic/test_machine_config.py`
Expected: three collection errors, the last
`ModuleNotFoundError: No module named 'unlit.modules.resources.application.logic.machine_config'` (the first two name
`unlit.modules.resources.domain.limits` and `unlit.modules.resources.domain.errors`).

- [ ] **Step 3: Write the domain values**

Create `unlit/modules/resources/domain/limits.py`:

```python
from dataclasses import dataclass
from typing import Literal

SlotKind = Literal["agent", "gate"]
"""The two classes of work the governor counts: an agent step and a gate (verification) step."""


@dataclass(frozen=True)
class MachineConfig:
    """The `[resources]` settings of the machine file: the governor's mode, the most agents and gates at once (`None`
    is `auto`, derived from the machine) and the nice level of a gate."""

    mode: Literal["adaptive", "fixed"] = "adaptive"
    agents_max: int | None = None
    gates_max: int | None = None
    gate_nice: int = 10


@dataclass(frozen=True)
class Ceilings:
    """The most steps of each class that may run at once on this machine."""

    agent: int
    gate: int

    def of(self, kind: SlotKind) -> int:
        """The ceiling of the class `kind`: `agent` for `"agent"`, `gate` for `"gate"`."""
        return self.agent if kind == "agent" else self.gate
```

- [ ] **Step 4: Write the error**

Create `unlit/modules/resources/domain/errors.py`:

```python
class MachineConfigError(Exception):
    """The machine file cannot be used: `problems` holds each problem as `(key, message)`, never empty, in the order
    found; `key` is the dotted path of the key in the file, `""` for a problem of the whole file."""

    def __init__(self, problems: tuple[tuple[str, str], ...]) -> None:
        """Raises `ValueError` when `problems` is empty."""
        if not problems:
            raise ValueError("a machine config error needs at least one problem")
        super().__init__(problems)
        self.problems = problems

    def at(self, path: str) -> str:
        """The refusal text for the file at `path` from the first problem: `"<path>: <key>: <message>"`, or
        `"<path>: <message>"` when its key is empty."""
        key, message = self.problems[0]
        return f"{path}: {key}: {message}" if key else f"{path}: {message}"
```

- [ ] **Step 5: Write the rules of the file**

Create `unlit/modules/resources/application/logic/machine_config.py`:

```python
from collections.abc import Mapping

from unlit.modules.resources.domain.errors import MachineConfigError
from unlit.modules.resources.domain.limits import MachineConfig

MODES = ("adaptive", "fixed")
"""The values `resources.mode` may take."""

AUTO = "auto"
"""The value of `agents_max` and `gates_max` that leaves the ceiling to the machine."""

_MAX = 'must be an integer from 1 to 64 or "auto"'
_RULES = {
    "mode": 'must be "adaptive" or "fixed"',
    "agents_max": _MAX,
    "gates_max": _MAX,
    "gate_nice": "must be an integer from 0 to 19",
}
_VERSION = ("version", "must be exactly 1")


def read_machine_config(document: Mapping[str, object] | None) -> MachineConfig:
    """The settings of the machine file's TOML `document`; `None` (no file) is `MachineConfig()`, and every key of
    `[resources]` left out keeps its default, `"auto"` read as `None`. Raises `MachineConfigError` with every problem
    at once: a missing `version` first, then the top-level keys in the document's order, the keys of `resources` in
    theirs. `version` must be the integer 1; `resources` must be a table, and nothing in it is checked when it is not;
    any other top-level key, and any key of `resources` other than `mode`, `agents_max`, `gates_max` and `gate_nice`,
    is not known; `mode` is `"adaptive"` or `"fixed"`; `agents_max` and `gates_max` are an integer from 1 to 64 or
    `"auto"`; `gate_nice` an integer from 0 to 19. A boolean or a float is never an integer here."""
    if document is None:
        return MachineConfig()
    problems: list[tuple[str, str]] = [] if "version" in document else [_VERSION]
    accepted: dict[str, object] = {}
    for key, value in document.items():
        if key == "version":
            problems.extend([] if _integer_in(value, 1, 1) else [_VERSION])
        elif key != "resources":
            problems.append((key, "is not a known key"))
        elif not isinstance(value, Mapping):
            problems.append(("resources", "must be a table"))
        else:
            problems.extend(_resources(value, accepted))
    if problems:
        raise MachineConfigError(tuple(problems))
    return MachineConfig(**accepted)


def _resources(table: Mapping[str, object], accepted: dict[str, object]) -> list[tuple[str, str]]:
    problems: list[tuple[str, str]] = []
    for key, value in table.items():
        if key not in _RULES:
            problems.append((f"resources.{key}", "is not a known key"))
        elif not _valid(key, value):
            problems.append((f"resources.{key}", _RULES[key]))
        else:
            accepted[key] = None if value == AUTO else value
    return problems


def _valid(key: str, value: object) -> bool:
    if key == "mode":
        return value in MODES
    if key == "gate_nice":
        return _integer_in(value, 0, 19)
    return value == AUTO or _integer_in(value, 1, 64)


def _integer_in(value: object, low: int, high: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/resources/domain/test_limits.py tests/modules/resources/domain/test_errors.py tests/modules/resources/application/logic/test_machine_config.py`
Expected: 23 passed (test_limits 1, test_errors 3, test_machine_config 19).

- [ ] **Step 7: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If `xarch check --strict` names a problem in a file of this task, fix it in that file (never
by editing `architecture/` or a guard).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/resources/domain/limits.py unlit/modules/resources/domain/errors.py \
  unlit/modules/resources/application/logic/machine_config.py tests/modules/resources/domain/__init__.py \
  tests/modules/resources/domain/test_limits.py tests/modules/resources/domain/test_errors.py \
  tests/modules/resources/application/logic/test_machine_config.py
git commit -m "feat(resources): the machine file's rules, every problem at once"
```

---

### Task 2: The ceilings

**Files:**
- Create: `unlit/modules/resources/application/logic/ceilings.py`
- Test: `tests/modules/resources/application/logic/test_ceilings.py`

**Interfaces:**
- Consumes: `MachineConfig`, `Ceilings` from `unlit.modules.resources.domain.limits` (Task 1); `HostFacts(cores: int,
  ram_mb: int, swap_mb: int, rotational: bool = False, temp_on_tmpfs: bool = False)` from
  `unlit.modules.resources.domain.host` (exists).
- Produces: `unlit.modules.resources.application.logic.ceilings`: `auto_ceilings(facts: HostFacts) -> Ceilings`;
  `ceilings(config: MachineConfig, facts: HostFacts) -> Ceilings`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/resources/application/logic/test_ceilings.py`:

```python
import pytest

from unlit.modules.resources.application.logic.ceilings import auto_ceilings, ceilings
from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, MachineConfig


def machine(cores: int, gib: int, *, rotational: bool = False, temp_on_tmpfs: bool = False) -> HostFacts:
    """The facts of a machine of `cores` CPUs and `gib` GiB of memory, without swap."""
    return HostFacts(cores=cores, ram_mb=gib * 1024, swap_mb=0, rotational=rotational, temp_on_tmpfs=temp_on_tmpfs)


@pytest.mark.parametrize("config, facts, expected", [
    pytest.param(MachineConfig(), machine(16, 64), Ceilings(8, 4), id="sixteen cores and 64 GiB"),
    pytest.param(MachineConfig(), machine(8, 16), Ceilings(4, 2), id="eight cores and 16 GiB"),
    pytest.param(MachineConfig(), machine(4, 8), Ceilings(2, 1), id="four cores and 8 GiB"),
    pytest.param(MachineConfig(), machine(2, 2), Ceilings(1, 1), id="two cores and 2 GiB"),
    pytest.param(MachineConfig(), machine(64, 256), Ceilings(8, 4), id="sixty-four cores and 256 GiB are capped"),
    pytest.param(MachineConfig(), machine(16, 16, temp_on_tmpfs=True), Ceilings(8, 2),
                 id="a tmpfs temp folder costs memory"),
    pytest.param(MachineConfig(), machine(16, 64, rotational=True), Ceilings(8, 2),
                 id="a spinning disk holds gates at two"),
    pytest.param(MachineConfig(gates_max=12), machine(16, 64), Ceilings(8, 12), id="an explicit 12 wins over auto"),
    pytest.param(MachineConfig(agents_max=20, gates_max=5), machine(16, 64, rotational=True), Ceilings(20, 5),
                 id="an explicit number is not capped by the disk"),
    pytest.param(MachineConfig(mode="fixed"), machine(16, 64), Ceilings(8, 4), id="fixed mode keeps the same ceilings"),
])
def test_ceilings(config, facts, expected):
    assert ceilings(config, facts) == expected


@pytest.mark.parametrize("facts", [
    pytest.param(machine(8, 16), id="eight cores and 16 GiB"),
    pytest.param(machine(16, 16, temp_on_tmpfs=True), id="a tmpfs temp folder"),
])
def test_auto_ceilings_is_ceilings_of_the_defaults(facts):
    assert auto_ceilings(facts) == ceilings(MachineConfig(), facts)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_ceilings.py`
Expected: collection error
`ModuleNotFoundError: No module named 'unlit.modules.resources.application.logic.ceilings'`.

- [ ] **Step 3: Write the ceilings**

Create `unlit/modules/resources/application/logic/ceilings.py`:

```python
from unlit.modules.resources.domain.host import HostFacts
from unlit.modules.resources.domain.limits import Ceilings, MachineConfig

AGENT_CAP = 8
"""The most agents `auto` allows on any machine."""

GATE_CAP = 4
"""The most gates `auto` allows on any machine."""

ROTATIONAL_GATE_CAP = 2
"""The most gates `auto` allows when a disk spins."""

CORES_PER_AGENT = 2
"""The CPUs `auto` sets aside for each agent."""

CORES_PER_GATE = 4
"""The CPUs `auto` sets aside for each gate."""

GIB_PER_AGENT = 2
"""The GiB of memory `auto` sets aside for each agent."""

GIB_PER_GATE = 4
"""The GiB of memory `auto` sets aside for each gate."""

GIB_PER_GATE_ON_TMPFS = 6
"""The GiB of memory `auto` sets aside for each gate when the temp folder is in memory."""


def auto_ceilings(facts: HostFacts) -> Ceilings:
    """The ceilings of the machine `facts` with `ram_gib = ram_mb // 1024`: agents
    `min(cores // 2, ram_gib // 2)`, at least 1 and at most `AGENT_CAP`; gates `min(cores // 4, ram_gib // G)`, `G`
    being 6 when the temp folder is on tmpfs and 4 otherwise, at least 1 and at most `GATE_CAP`, then at most
    `ROTATIONAL_GATE_CAP` when a disk spins."""
    ram_gib = facts.ram_mb // 1024
    agent = min(max(min(facts.cores // CORES_PER_AGENT, ram_gib // GIB_PER_AGENT), 1), AGENT_CAP)
    per_gate = GIB_PER_GATE_ON_TMPFS if facts.temp_on_tmpfs else GIB_PER_GATE
    gate = min(max(min(facts.cores // CORES_PER_GATE, ram_gib // per_gate), 1), GATE_CAP)
    if facts.rotational:
        gate = min(gate, ROTATIONAL_GATE_CAP)
    return Ceilings(agent=agent, gate=gate)


def ceilings(config: MachineConfig, facts: HostFacts) -> Ceilings:
    """The ceilings of the machine `facts` under `config`: an explicit `agents_max` or `gates_max` is that class's
    ceiling as it is, with no cap; `None` (`auto`) is that class of `auto_ceilings(facts)`. The mode changes nothing."""
    auto = auto_ceilings(facts)
    return Ceilings(
        agent=auto.agent if config.agents_max is None else config.agents_max,
        gate=auto.gate if config.gates_max is None else config.gates_max,
    )
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/logic/test_ceilings.py`
Expected: 12 passed.

- [ ] **Step 5: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/resources/application/logic/ceilings.py tests/modules/resources/application/logic/test_ceilings.py
git commit -m "feat(resources): the agent and gate ceilings from the machine and its file"
```

---

### Task 3: The TOML machine file adapter

**Files:**
- Create: `unlit/modules/resources/adapters/toml_machine_file.py`
- Test: `tests/modules/resources/adapters/test_toml_machine_file.py`

**Interfaces:**
- Consumes: `MachineConfigError` from `unlit.modules.resources.domain.errors` (Task 1); `LocalFiles` from
  `unlit.infra.files` (exists: `read_text(path: Path) -> str | None`, `None` for a missing file, raises any other
  `OSError` and `UnicodeDecodeError`).
- Produces: `unlit.modules.resources.adapters.toml_machine_file.TomlMachineFile(files: LocalFiles, folder: Path | None)`
  with attribute `path: str` (`str(folder / "config.toml")`, `""` when `folder` is `None`) and
  `document(self) -> Mapping[str, object] | None`. Task 4 declares the matching `MachineFile` protocol.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/resources/adapters/test_toml_machine_file.py`:

```python
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.resources.adapters.toml_machine_file import TomlMachineFile
from unlit.modules.resources.domain.errors import MachineConfigError


def test_the_file_is_read_as_a_document(tmp_path: Path):
    (tmp_path / "config.toml").write_text("version = 1\n[resources]\ngates_max = 2\n", encoding="utf-8")
    machine_file = TomlMachineFile(LocalFiles(), tmp_path)

    assert machine_file.document() == {"version": 1, "resources": {"gates_max": 2}}
    assert machine_file.path == str(tmp_path / "config.toml")


def test_no_file_is_none(tmp_path: Path):
    assert TomlMachineFile(LocalFiles(), tmp_path).document() is None


def test_a_missing_folder_is_none(tmp_path: Path):
    assert TomlMachineFile(LocalFiles(), tmp_path / "unlit").document() is None


def test_no_folder_is_none():
    machine_file = TomlMachineFile(LocalFiles(), None)

    assert (machine_file.document(), machine_file.path) == (None, "")


def broken_toml(path: Path) -> None:
    path.write_bytes(b"version = ")


def not_utf8(path: Path) -> None:
    path.write_bytes(b"\xff\xfe\x00")


def a_folder(path: Path) -> None:
    path.mkdir()


@pytest.mark.parametrize("make, start", [
    pytest.param(broken_toml, "is not TOML: ", id="broken TOML"),
    pytest.param(not_utf8, "is not TOML: ", id="bytes that are not UTF-8"),
    pytest.param(a_folder, "cannot be read: ", id="a folder in its place"),
])
def test_refuses(tmp_path: Path, make, start):
    make(tmp_path / "config.toml")

    with pytest.raises(MachineConfigError) as caught:
        TomlMachineFile(LocalFiles(), tmp_path).document()

    [(key, message)] = caught.value.problems
    assert key == ""
    assert message.startswith(start)


def test_a_file_without_read_permission_cannot_be_read(tmp_path: Path):
    path = tmp_path / "config.toml"
    path.write_text("version = 1\n", encoding="utf-8")
    path.chmod(0o000)
    try:
        with pytest.raises(MachineConfigError) as caught:
            TomlMachineFile(LocalFiles(), tmp_path).document()
    finally:
        path.chmod(0o600)

    [(key, message)] = caught.value.problems
    assert key == ""
    assert message.startswith("cannot be read: ")
    assert "Permission" in message
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/resources/adapters/test_toml_machine_file.py`
Expected: collection error
`ModuleNotFoundError: No module named 'unlit.modules.resources.adapters.toml_machine_file'`.

- [ ] **Step 3: Write the adapter**

Create `unlit/modules/resources/adapters/toml_machine_file.py`:

```python
import tomllib
from collections.abc import Mapping
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.resources.domain.errors import MachineConfigError

FILE_NAME = "config.toml"
"""The name of the machine file in the config folder."""


class TomlMachineFile:
    """The machine file `folder / "config.toml"`; `path` is that path as text, `""` when `folder` is `None`."""

    def __init__(self, files: LocalFiles, folder: Path | None) -> None:
        self._files = files
        self._file = None if folder is None else folder / FILE_NAME
        self.path = "" if self._file is None else str(self._file)

    def document(self) -> Mapping[str, object] | None:
        """The file read as UTF-8 TOML; `None` when there is no folder or no file. Raises `MachineConfigError` with one
        problem whose key is `""`: `"is not TOML: <text>"` for bad syntax or bytes that are not UTF-8,
        `"cannot be read: <text>"` for any `OSError`, a folder in the file's place included."""
        if self._file is None:
            return None
        try:
            text = self._files.read_text(self._file)
            return None if text is None else tomllib.loads(text)
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
            raise MachineConfigError((("", f"is not TOML: {error}"),)) from error
        except OSError as error:
            raise MachineConfigError((("", f"cannot be read: {error}"),)) from error
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/resources/adapters/test_toml_machine_file.py`
Expected: 8 passed.

- [ ] **Step 5: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/resources/adapters/toml_machine_file.py tests/modules/resources/adapters/test_toml_machine_file.py
git commit -m "feat(resources): read the machine file config.toml as TOML"
```

---

### Task 4: The port, the service, the controller, the wiring, and the view

**Files:**
- Create: `unlit/modules/resources/application/ports/machine_file.py`
- Modify: `unlit/modules/resources/application/services/machine_service.py` (whole file shown below)
- Modify: `unlit/modules/resources/application/controller.py` (whole file shown below)
- Modify: `unlit/bootstrap/ports.py:23` (import) and `:78-82` (`ResourcesPorts`)
- Modify: `unlit/bootstrap/app.py:99-101` (import) and `:324-327` (`_resources`)
- Test: `tests/modules/resources/application/test_show_resources.py`

**Interfaces:**
- Consumes: `MachineConfig`, `read_machine_config` (Task 1), `MachineConfigError` with `at(path) -> str` (Task 1),
  `ceilings(config, facts) -> Ceilings` (Task 2), `TomlMachineFile(files, folder)` with `path` and `document()`
  (Task 3).
- Produces:
  - `unlit.modules.resources.application.ports.machine_file.MachineFile` (Protocol): `path: str`;
    `document(self) -> Mapping[str, object] | None`.
  - `MachineService(reader: HostReader, machine_file: MachineFile, governed: bool, temp_dir: str)` with
    `config_path: str` (property), `config() -> MachineConfig`, and `view()` gaining `"mode"` from the file and
    `"ceilings": {"agent": int, "gate": int}`.
  - `ResourcesPorts(reader: HostReader, machine_file: MachineFile)`.

- [ ] **Step 1: Write the failing tests**

Replace the whole of `tests/modules/resources/application/test_show_resources.py` with the text below. What changes
from the file as it is: the import of `SANDBOX`; the constants `CONFIG`, `BROKEN` and the helper `write_config`; the
four existing rows gain `"ceilings"` (their ids unchanged); four new rows; `test_show_resources` writes the config;
`test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal` gains `"ceilings"`; three new tests at the end. All
other tests are unchanged.

```python
"""Use case: show what the resource governor knows of the machine."""
from pathlib import Path

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.resources.application.host_files import HOST, write_host
from tests.modules.resources.application.wired import controller, governed_controller_in
from unlit.modules.resources.contract import ResourcesRefused, ResourcesShown, ShowResources

MACHINE = {
    "sys/devices/system/cpu/online": "0-15\n",
    "proc/meminfo": "MemTotal:       67108864 kB\nSwapTotal:       8388608 kB\n",
}

UNREAD_LOAD = dict.fromkeys(
    ("load1", "cpu_some10", "mem_some10", "mem_some60", "mem_full10", "io_some10", "mem_available_mb", "swap_used_mb")
)

SPINNING_AND_TMPFS = MACHINE | {
    "sys/block/sda/queue/rotational": "1\n",
    "sys/block/loop0/queue/rotational": "0\n",
    "proc/mounts": "/dev/sda2 / ext4 rw,relatime 0 0\ntmpfs /tmp tmpfs rw,nosuid,nodev 0 0\n",
}

LOADED = MACHINE | {
    "proc/meminfo": "MemTotal:       67108864 kB\nMemAvailable:    2263040 kB\nSwapTotal:       8388608 kB\nSwapFree:        7864320 kB\n",
    "proc/loadavg": "0.52 0.58 0.59 1/1234 5678\n",
    "proc/pressure/cpu": "some avg10=31.00 avg60=20.00 avg300=10.00 total=1\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n",
    "proc/pressure/memory": "some avg10=14.20 avg60=6.00 avg300=2.00 total=1\nfull avg10=1.10 avg60=0.50 avg300=0.10 total=1\n",
    "proc/pressure/io": "some avg10=3.00 avg60=2.00 avg300=1.00 total=1\nfull avg10=1.00 avg60=0.50 avg300=0.20 total=1\n",
}

BUSIER = {
    "proc/meminfo": "MemTotal:       1048576 kB\nMemAvailable:     524288 kB\nSwapTotal:       8388608 kB\nSwapFree:        8388608 kB\n",
    "proc/loadavg": "3.25 1.00 0.50 2/1300 6000\n",
    "proc/pressure/memory": "some avg10=40.00 avg60=25.00 avg300=9.00 total=2\nfull avg10=12.50 avg60=4.00 avg300=1.00 total=2\n",
}

CONFIG: Path = SANDBOX / "config" / "config.toml"
"""The machine file of `wired_app()`."""

BROKEN = 'version = 1\n[resources]\ngates_max = "two"\n'

SIXTEEN_CORES = {"cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": False, "temp_on_tmpfs": False}


def write_config(text: str | None) -> None:
    """Write `text` as the machine file, making its folder; `None` writes nothing."""
    if text is not None:
        CONFIG.parent.mkdir(parents=True, exist_ok=True)
        CONFIG.write_text(text, encoding="utf-8")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": False, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "off"}),
                 id="the governor off shows only the mode"),
    pytest.param({"governed": True, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 8, "gate": 4}}),
                 id="a machine of sixteen cores and 64 GiB"),
    pytest.param({"governed": True, "files": {}}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 2, "gate": 1}}),
                 id="no proc at all gives the unknown machine"),
    pytest.param({"governed": True, "files": SPINNING_AND_TMPFS}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": True, "temp_on_tmpfs": True}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 8, "gate": 2}}),
                 id="a spinning disk and the temp folder on tmpfs"),
    pytest.param({"governed": True, "files": MACHINE,
                  "config": 'version = 1\n[resources]\nmode = "fixed"\nagents_max = 3\ngates_max = 12\n'},
                 ShowResources(), ResourcesShown({"mode": "fixed", "facts": SIXTEEN_CORES, "pressure": UNREAD_LOAD,
                                                  "ceilings": {"agent": 3, "gate": 12}}),
                 id="fixed with numbers in the machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesRefused("MachineConfigError",
                                  f'{CONFIG}: resources.gates_max: must be an integer from 1 to 64 or "auto"'),
                 id="a broken machine file refuses naming the file and the key"),
    pytest.param({"governed": False, "files": MACHINE, "config": BROKEN}, ShowResources(),
                 ResourcesShown({"mode": "off"}),
                 id="the governor off reads no machine file"),
    pytest.param({"governed": True, "files": MACHINE, "config": "version = 1\n"}, ShowResources(),
                 ResourcesShown({"mode": "adaptive", "facts": SIXTEEN_CORES, "pressure": UNREAD_LOAD,
                                 "ceilings": {"agent": 8, "gate": 4}}),
                 id="a machine file of only the version is the defaults"),
])
def test_show_resources(given, when, then):
    write_host(HOST, given["files"])
    write_config(given.get("config"))

    assert controller(governed=given["governed"]).show(when) == then


def test_the_facts_are_read_once():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    first = resources.show(ShowResources())

    write_host(HOST, {"proc/meminfo": "MemTotal:       1048576 kB\n"})

    assert resources.show(ShowResources()) == first


def test_the_temp_folder_checked_is_the_one_of_the_settings():
    write_host(HOST, MACHINE | {"proc/mounts": "/dev/sda2 / ext4 rw 0 0\ntmpfs /run/user/1000 tmpfs rw 0 0\n"})

    shown = governed_controller_in(Path("/run/user/1000/scratch")).show(ShowResources())

    assert shown.view["facts"]["temp_on_tmpfs"] is True


def test_the_pressure_is_read_at_each_call():
    write_host(HOST, LOADED)
    resources = controller(governed=True)
    first = resources.show(ShowResources()).view

    write_host(HOST, BUSIER)
    second = resources.show(ShowResources()).view

    assert first["pressure"] == {
        "load1": 0.52, "cpu_some10": 31.0, "mem_some10": 14.2, "mem_some60": 6.0, "mem_full10": 1.1, "io_some10": 3.0,
        "mem_available_mb": 2210, "swap_used_mb": 512}
    assert second["pressure"] == {
        "load1": 3.25, "cpu_some10": 31.0, "mem_some10": 40.0, "mem_some60": 25.0, "mem_full10": 12.5, "io_some10": 3.0,
        "mem_available_mb": 512, "swap_used_mb": 0}
    assert second["facts"] == first["facts"]


def test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal():
    (HOST / "proc" / "meminfo").mkdir(parents=True)
    (HOST / "sys" / "devices" / "system" / "cpu" / "online").mkdir(parents=True)

    shown = controller(governed=True).show(ShowResources())

    assert not isinstance(shown, ResourcesRefused)
    assert shown == ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD,
        "ceilings": {"agent": 2, "gate": 1}})


def test_a_machine_file_that_is_not_toml_refuses():
    write_host(HOST, MACHINE)
    write_config("version = ")

    shown = controller(governed=True).show(ShowResources())

    assert isinstance(shown, ResourcesRefused)
    assert shown.kind == "MachineConfigError"
    assert shown.message.startswith(f"{CONFIG}: is not TOML: ")


def test_a_fixed_machine_file_is_seen_at_the_next_show():
    write_host(HOST, MACHINE)
    write_config(BROKEN)
    resources = controller(governed=True)
    refused = resources.show(ShowResources())

    write_config('version = 1\n[resources]\nmode = "fixed"\n')

    assert isinstance(refused, ResourcesRefused)
    assert resources.show(ShowResources()).view["mode"] == "fixed"


def test_a_machine_file_changed_after_a_good_show_is_not_read_again():
    write_host(HOST, MACHINE)
    write_config('version = 1\n[resources]\nmode = "fixed"\n')
    resources = controller(governed=True)
    first = resources.show(ShowResources())

    write_config(BROKEN)

    assert resources.show(ShowResources()) == first
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/test_show_resources.py`
Expected: FAIL. The rows with `"ceilings"` fail on equality (the view has no `"ceilings"` key); the broken-file row
gets a `ResourcesShown` instead of `ResourcesRefused`; `test_a_machine_file_that_is_not_toml_refuses` and
`test_a_fixed_machine_file_is_seen_at_the_next_show` fail their `isinstance` assert. Still passing (they hold before
and after): `the governor off shows only the mode`, `the governor off reads no machine file`,
`test_the_facts_are_read_once`, `test_the_temp_folder_checked_is_the_one_of_the_settings`,
`test_the_pressure_is_read_at_each_call` and `test_a_machine_file_changed_after_a_good_show_is_not_read_again`.

- [ ] **Step 3: Write the port**

Create `unlit/modules/resources/application/ports/machine_file.py`:

```python
from collections.abc import Mapping
from typing import Protocol


class MachineFile(Protocol):
    """The machine file; `path` is its path as text, `""` when there is no config folder."""

    path: str

    def document(self) -> Mapping[str, object] | None:
        """The file read as a TOML document; `None` when there is no config folder or no file. Raises
        `MachineConfigError` with one problem whose key is `""` when the file is not TOML or cannot be read."""
        ...
```

- [ ] **Step 4: Write the service**

Replace the whole of `unlit/modules/resources/application/services/machine_service.py` with:

```python
from dataclasses import asdict

from unlit.modules.resources.application.logic.ceilings import ceilings
from unlit.modules.resources.application.logic.host_text import is_rotational, on_tmpfs, read_facts, read_load
from unlit.modules.resources.application.logic.machine_config import read_machine_config
from unlit.modules.resources.application.ports.host_reader import HostReader
from unlit.modules.resources.application.ports.machine_file import MachineFile
from unlit.modules.resources.domain.host import HostFacts, HostLoad
from unlit.modules.resources.domain.limits import MachineConfig

CPU_LIST = "/sys/devices/system/cpu/online"
MEMINFO = "/proc/meminfo"
BLOCK = "/sys/block"
MOUNTS = "/proc/mounts"
LOADAVG = "/proc/loadavg"
PRESSURE = "/proc/pressure"


class MachineService:
    def __init__(self, reader: HostReader, machine_file: MachineFile, governed: bool, temp_dir: str) -> None:
        self._reader = reader
        self._machine_file = machine_file
        self._governed = governed
        self._temp_dir = temp_dir
        self._facts: HostFacts | None = None
        self._config: MachineConfig | None = None

    @property
    def config_path(self) -> str:
        """The path of the machine file as text, `""` when there is no config folder."""
        return self._machine_file.path

    def config(self) -> MachineConfig:
        """The settings of the machine file, `MachineConfig()` when there is none; read at the first call that
        succeeds, the same value on every later call. Raises `MachineConfigError` when the file cannot be read, is not
        TOML or breaks a rule; nothing is kept then, and the next call reads the file again."""
        if self._config is None:
            self._config = read_machine_config(self._machine_file.document())
        return self._config

    def facts(self) -> HostFacts:
        """The machine's facts: its CPUs and memory, whether a disk of `/sys/block` spins and whether `temp_dir` is on
        tmpfs by `/proc/mounts`; read from the host on the first call only, the same value on every later call. A file
        that cannot be read is an unknown fact, never an error."""
        if self._facts is None:
            read = self._reader.read
            flags = {name: read(f"{BLOCK}/{name}/queue/rotational") for name in self._reader.names(BLOCK)}
            self._facts = read_facts(
                read(CPU_LIST),
                read(MEMINFO),
                rotational=is_rotational(flags),
                temp_on_tmpfs=on_tmpfs(read(MOUNTS), self._temp_dir),
            )
        return self._facts

    def load(self) -> HostLoad:
        """The machine's load, read from `/proc/loadavg`, `/proc/pressure/{cpu,memory,io}` and `/proc/meminfo` at
        every call; a file that cannot be read gives `None` values, never an error."""
        read = self._reader.read
        return read_load(read(LOADAVG), read(f"{PRESSURE}/cpu"), read(f"{PRESSURE}/memory"), read(f"{PRESSURE}/io"), read(MEMINFO))

    def view(self) -> dict[str, object]:
        """`{"mode": "off"}` when the governor is off, reading nothing; otherwise
        `{"mode": ..., "facts": {...}, "pressure": {...}, "ceilings": {"agent": ..., "gate": ...}}` with the mode of
        `config()`, the fields of `facts()` and of `load()`, and the ceilings of that config on those facts. Raises
        the `MachineConfigError` of `config()`."""
        if not self._governed:
            return {"mode": "off"}
        config = self.config()
        facts = self.facts()
        return {
            "mode": config.mode,
            "facts": asdict(facts),
            "pressure": asdict(self.load()),
            "ceilings": asdict(ceilings(config, facts)),
        }
```

- [ ] **Step 5: Write the controller**

Replace the whole of `unlit/modules/resources/application/controller.py` with:

```python
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.contract import ResourcesRefused, ResourcesShown, ShowResources, ShowResourcesResult
from unlit.modules.resources.domain.errors import MachineConfigError


class ResourcesController:
    def __init__(self, service: MachineService) -> None:
        self._service = service

    def show(self, cmd: ShowResources) -> ShowResourcesResult:
        try:
            return ResourcesShown(self._service.view())
        except MachineConfigError as error:
            return ResourcesRefused("MachineConfigError", error.at(self._service.config_path))
```

- [ ] **Step 6: Wire the ports**

In `unlit/bootstrap/ports.py`, after line 23
(`from unlit.modules.resources.application.ports.host_reader import HostReader`) add:

```python
from unlit.modules.resources.application.ports.machine_file import MachineFile
```

and replace the class at lines 78-82:

```python
@dataclass(frozen=True)
class ResourcesPorts:
    """The adapter the resources module's service runs on: the very object it holds."""

    reader: HostReader
```

with:

```python
@dataclass(frozen=True)
class ResourcesPorts:
    """The adapters the resources module's service runs on: the very objects it holds."""

    reader: HostReader
    machine_file: MachineFile
```

In `unlit/bootstrap/app.py`, after line 99
(`from unlit.modules.resources.adapters.folder_host_reader import FolderHostReader`) add:

```python
from unlit.modules.resources.adapters.toml_machine_file import TomlMachineFile
```

and replace `_resources` at lines 324-327:

```python
def _resources(*, settings: Settings, files: LocalFiles) -> tuple[ResourcesPorts, ResourcesController]:
    ports = ResourcesPorts(reader=FolderHostReader(files, settings.host_root))

    return ports, ResourcesController(MachineService(ports.reader, settings.resources, str(settings.temp_dir)))
```

with:

```python
def _resources(*, settings: Settings, files: LocalFiles) -> tuple[ResourcesPorts, ResourcesController]:
    ports = ResourcesPorts(
        reader=FolderHostReader(files, settings.host_root),
        machine_file=TomlMachineFile(files, settings.config_dir),
    )

    return ports, ResourcesController(
        MachineService(ports.reader, ports.machine_file, settings.resources, str(settings.temp_dir))
    )
```

(Keep imports sorted the way `ruff check` wants; run `uv run ruff check --fix` on the two bootstrap files if it
reports `I001`.)

- [ ] **Step 7: Run the tests of this card to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/resources/application/test_show_resources.py tests/modules/resources/adapters/test_toml_machine_file.py tests/modules/resources/application/logic/test_machine_config.py tests/modules/resources/application/logic/test_ceilings.py tests/modules/resources/domain/test_limits.py tests/modules/resources/domain/test_errors.py`
Expected: all pass (test_show_resources: 8 rows + 7 tests = 15).

Also run the one acceptance test file that builds the app's settings, to check the wiring still builds:
`timeout 300 uv run pytest -q tests/acceptance/test_settings.py`
Expected: pass.

- [ ] **Step 8: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. A `dead-code` or import finding on a file of this card is fixed in that file, never by
editing `architecture/` or a guard.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/resources/application/ports/machine_file.py \
  unlit/modules/resources/application/services/machine_service.py unlit/modules/resources/application/controller.py \
  unlit/bootstrap/ports.py unlit/bootstrap/app.py tests/modules/resources/application/test_show_resources.py
git commit -m "feat(resources): the view shows the mode and the ceilings, and refuses a broken machine file"
```

---

## Self-review against the spec

- Spec 2 (where, no file, shape): Task 3 (`folder / "config.toml"`, `None` folder, missing file) and Task 1 (`None`
  document, optional table and keys). ✓
- Spec 2.1 (every rule, exact messages, bool and float excluded, `"AUTO"`, 0, 65, negative): Task 1 rows. ✓
- Spec 2.2 (all problems, fixed order, non-table `resources` checks nothing inside): Task 1 `several problems come
  together`, `resources not a table`. ✓
- Spec 2.3 (refusal text, empty key, not TOML, not UTF-8, `OSError`, folder, governor off reads nothing): Task 1
  `test_errors.py`, Task 3 `test_refuses` and the permission test, Task 4 rows and
  `test_a_machine_file_that_is_not_toml_refuses`. ✓
- Spec 3 (formulae, caps, tmpfs 6, rotational 2, explicit uncapped, mode no effect, unknown machine 2/1): Task 2 and
  Task 4 row `no proc at all`. ✓
- Spec 4 (view shape, `gate_nice` not shown, read once, refusal not kept): Task 4 service and the two read tests. ✓
- Spec 5 (names, types, files, `config_path`, ports, wiring): Tasks 1-4 Interfaces. ✓
- Spec 6 test files: all four present; the `.of` and `.at` tests moved to the xarch-named domain test files (spec 7
  allows it). ✓
- Spec 7 (no renamed test, no `Fake*`, no comments, constants): Global Constraints. ✓
<!-- task-pipeline: validated -->
