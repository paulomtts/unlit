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
