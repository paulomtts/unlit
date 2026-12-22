STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 5.1 resources: the module reads the machine's facts — design spec

Card `3291fe9b-4f6c-47bb-b052-106739eaaae0`, story 5 of M08 ("Governor: the machine and its history"), Task 5.1 of
the M08 plan.

Parent design: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch
`docs/m08-recut-spec` (read it with `git show docs/m08-recut-spec:<path>`), called **D** below.
Parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, called **P** below
(Task 5.1 at P:420-457, Global Constraints at P:26-50).

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no
`uv run pytest -q -n 4`) and never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit
and the whole suite, with the run's temp folder on disk, does not fit in it. Run only the test files this spec names,
plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.

The plan written from this spec **must open with this exact first line**:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

The test files a step may run are exactly:

```
uv run pytest -q tests/modules/resources/application/logic/test_host_text.py
uv run pytest -q tests/modules/resources/adapters/test_folder_host_reader.py
uv run pytest -q tests/modules/resources/application/test_show_resources.py
uv run pytest -q tests/acceptance/test_settings.py
uv run pytest -q tests/modules/resources/domain/test_host.py      # only if section 6.5 makes it exist
uv run ruff check
uv run xarch check --strict
```

## 1. What this card delivers

A new module, `unlit/modules/resources/`, with its full skeleton, that reads three facts of the machine — cores,
memory and swap — from files under a root folder, and answers them through one use case, `ShowResources`. The
settings the governor needs (`resources`, `config_dir`, `host_root`, `temp_dir`) are read from the environment, and
the app is wired with the new controller as `App.resources`.

Nothing in the program calls `ShowResources` yet: no command line, no step, no status. It is reachable only through
`App.resources` (tests) and becomes visible to users in later stories (D 9.4, story 10).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| The facts, where they are read from, and what "unknown" means: cores from `/sys/devices/system/cpu/online`, unknown 4; RAM from `MemTotal` of `/proc/meminfo`, unknown 8 GiB; swap from `SwapTotal`, unknown none | D 8.2, table at D:229-235 |
| The facts are read once per process | D:227 |
| `UNLIT_RESOURCES=off` switches the governor off for that process; it is what the tests' wiring uses by default | D:224-225 |
| The machine file lives in `$XDG_CONFIG_HOME/unlit/`, else `~/.config/unlit/` (this card only computes the folder; reading the file is a later card) | D:203 |
| `/proc` and `/sys` are a folder under a root (`/` in production); a test writes the files into its sandbox; the parser and the reader run as in production | D 8.8, D:376-379 |
| No `FakeHostReader`: no new edge, no new `Fake*`, no change to `fakes.only` or the fakes guard | D 13 question 1, D:551 |
| With the governor off the view is `{"mode": "off"}` | D 9.4, D:458 |
| The module's parts and paths: `domain/host.py` (`HostFacts`), `application/logic/host_text.py`, `application/ports/host_reader.py`, `application/services/machine_service.py`, `adapters/folder_host_reader.py`, use case `ShowResources` in `contract/`, settings in `bootstrap/settings.py` | D 9.5, D:462-478 |
| Every path checked with `uv run xarch where <path>` before it is created | D:478, P Global Constraints |
| A new module needs its full skeleton (`closed-tree`); a new port is named by another file of the app in the same card (`dead-code`) | P Global Constraints |
| No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only, and each touched docstring is updated to the new contract | P Global Constraints; `CLAUDE.md` |
| Tests run real code and fake only the edges; no `Fake*` added; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited | P Global Constraints |
| Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1 | P Global Constraints |
| Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; never `/tmp` or `/dev/shm` by name (`temp_dir = Path("/tmp")` is a setting value only; no test writes there) | P Global Constraints; card |
| No test asserts on the wall clock | P Global Constraints |
| At most about 300 changed lines of code and tests; past that, the second half of the tests goes to a follow-up card rather than exceed 500 | card; `CLAUDE.md` |
| Commit message: `feat(resources): a module that reads the machine's cores, memory and swap` | P:457; card |

## 3. Observable behavior

### 3.1 Settings (`unlit/bootstrap/settings.py`)

`Settings` gains four fields, all with defaults so every existing `Settings(...)` call stays valid:

| Field | Default | `Settings.from_env(env)` |
|---|---|---|
| `resources: bool` | `True` | `False` exactly when `env["UNLIT_RESOURCES"] == "off"`; any other value (`""`, `"on"`, `"OFF"`, `"0"`) or no variable gives `True` |
| `config_dir: Path \| None` | `None` | `Path(XDG_CONFIG_HOME) / "unlit"` when `XDG_CONFIG_HOME` is non-empty, used as given (relative and `~` not expanded, like `XDG_DATA_HOME`); else `Path(HOME) / ".config" / "unlit"` when `HOME` is non-empty; else `None` |
| `host_root: Path` | `Path("/")` | always `Path("/")`: no variable sets it |
| `temp_dir: Path` | `Path("/tmp")` | `Path(TMPDIR)` when `TMPDIR` is non-empty, used as given; else `Path("/tmp")` |

Error paths and invariants:

- `from_env` raises for nothing new. It still raises `KeyError("HOME")` only in the existing case (no non-empty
  `XDG_DATA_HOME` and no `HOME`); a missing `HOME` with `XDG_DATA_HOME` set gives `config_dir=None`, not an error.
- `from_env` still touches no file and changes nothing in `env`.
- The `from_env` docstring states the four new fields' contract as in the table above.

### 3.2 The host reader (port `HostReader`, adapter `FolderHostReader`)

- `HostReader` (a `Protocol` in `application/ports/host_reader.py`):
  - `read(path: str) -> str | None`: the text of the file at the absolute `path` (for example `"/proc/meminfo"`);
    `None` when it cannot be read for any reason (missing, a folder, no permission, not UTF-8).
  - `names(folder: str) -> tuple[str, ...]`: the names of the entries of the absolute `folder`, sorted; `()` when it
    cannot be listed (missing, a file, no permission).
- `FolderHostReader(root: Path)` implements it under `root`: the absolute path `"/a/b"` is the file `root / "a/b"`.
  It never raises for an unreadable path, constructing it reads nothing, and it never reads outside what the joined
  path names (it does not call `resolve`, `absolute` or `expanduser`; xarch forbids them in adapters).

### 3.3 The text rules (`application/logic/host_text.py`, pure)

- `read_cores(online: str | None) -> int`: the number of CPUs in a kernel CPU list.
  - `"0-3,8-11"` → 8; `"0-3,8-11\n"` → 8 (surrounding white space ignored); `"0"` → 1; `"0,2,4"` → 3;
    `"0-15"` → 16.
  - Unreadable → 4: `None`, `""`, white space only, anything that does not parse (`"abc"`, `"0-"`, `"3-1"`, `"-1"`),
    or a list that counts 0.
- `read_memory(meminfo: str | None) -> dict[str, int]`: each line `"<Key>: <number> [kB]"` of `/proc/meminfo` as
  `{key: number}` (the number is in kB as the file gives it; a line with no unit, like `HugePages_Total: 0`, is kept
  with its number). A line that does not have that shape is skipped. `None` or `""` → `{}`.
- The facts from the two texts (a pure function in the same file, name left to the plan, suggested
  `read_facts(online: str | None, meminfo: str | None) -> HostFacts`):
  - `cores = read_cores(online)`;
  - `ram_mb = MemTotal // 1024` when `MemTotal` is present, else `8192`;
  - `swap_mb = SwapTotal // 1024` when `SwapTotal` is present, else `0`;
  - `rotational = False`, `temp_on_tmpfs = False` (filled by card 5.2).

### 3.4 The value (`domain/host.py`)

`HostFacts(cores: int, ram_mb: int, swap_mb: int, rotational: bool = False, temp_on_tmpfs: bool = False)`, an
immutable value (frozen dataclass, as `projects` uses) with equality by value. No I/O, no clock.

### 3.5 The use case `ShowResources`

Contract (`contract/commands.py`, `contract/results.py`, re-exported with `__all__` by `contract/__init__.py`, as in
`unlit/modules/projects/contract/`):

- `ShowResources()` — a frozen dataclass with no fields.
- `ResourcesShown(view: dict[str, object])`, `ResourcesRefused(kind: str, message: str)`;
  `ShowResourcesResult = ResourcesShown | ResourcesRefused`. `contract/results.py` uses no `typing.Any`.

`ResourcesController.show(command: ShowResources) -> ShowResourcesResult` (method name left to the plan, following
the `ProjectsController` pattern) answers:

| Settings | Answer | Files read |
|---|---|---|
| `resources=False` | `ResourcesShown({"mode": "off"})`, exactly that dict | none: neither `read` nor `names` is called |
| `resources=True` | `ResourcesShown({"mode": "adaptive", "facts": {"cores": int, "ram_mb": int, "swap_mb": int, "rotational": bool, "temp_on_tmpfs": bool}})` | `/sys/devices/system/cpu/online` and `/proc/meminfo` under `host_root`, on the first call only |

- `"mode"` is `"adaptive"` when the governor is on: the machine file that may say `"fixed"` is read by a later card.
- **Read once:** the facts are read at the first `ShowResources` of an app and kept for that app's life (D:227);
  a second call answers the same facts even when the files changed in between. Building the app reads nothing.
- `ResourcesRefused` is defined for later cards (a broken machine file); no path of this card returns it, because no
  file read can fail: an unreadable file is an unknown fact.

### 3.6 Wiring

- `unlit/bootstrap/ports.py`: `ResourcesPorts(reader: HostReader)`, a field `resources: ResourcesPorts` on `Ports`.
  This names the port from a second file of the app (`dead-code`).
- `unlit/bootstrap/app.py`: `App.resources: ResourcesController`; `build_app` builds
  `FolderHostReader(settings.host_root)`, a `MachineService` over it and the settings' `resources` flag, and the
  controller, through a `_resources(settings)` builder like `_projects`. Imports one per line, sorted (ruff isort).
- `tests/fakes/edges.py`: `wired_app(fakes=None, *, author="alice", governed: bool = False)` builds
  `Settings(data_dir=DATA / "unlit", author=author, resources=governed, config_dir=SANDBOX / "config",
  host_root=SANDBOX / "host")`. So every existing test runs with the governor off (D:224-225) and with its config
  and host folders in the sandbox; nothing makes those folders. Its docstring states the new keyword. No new `Fake*`.

## 4. Tests

| # | File | Test (id) | Tier, and why |
|---|---|---|---|
| 1 | `tests/modules/resources/application/logic/test_host_text.py` | table of `read_cores`: `a range and a range` (`"0-3,8-11"` → 8), `a trailing newline` (`"0-3,8-11\n"` → 8), `one cpu` (`"0"` → 1), `single cpus` (`"0,2,4"` → 3), `sixteen` (`"0-15"` → 16), `none is the unknown machine` (`None` → 4), `empty is the unknown machine` (`""` → 4), `garbage is the unknown machine` (`"abc"` → 4), `an open range is the unknown machine` (`"0-"` → 4), `a reversed range is the unknown machine` (`"3-1"` → 4) | unit: a pure function, xarch's tier for `application/logic/` |
| 2 | same | table of `read_memory`: `the keys in kB` (`MemTotal`, `MemFree`, `SwapTotal` lines → their numbers), `a line with no unit is kept` (`HugePages_Total:       0` → 0), `a malformed line is skipped`, `none is empty` (`None` → `{}`), `empty is empty` (`""` → `{}`) | unit: same |
| 3 | same | table of the facts rule: `sixteen cores and 64 GiB` (`"0-15"`, `MemTotal: 67108864 kB`, `SwapTotal: 8388608 kB` → `HostFacts(16, 65536, 8192)`), `no files is the unknown machine` (`None, None` → `HostFacts(4, 8192, 0)`), `no swap line is no swap` | unit: same; it pins the "unknown" column of D 8.2 at the rule |
| 4 | `tests/modules/resources/adapters/test_folder_host_reader.py` | `test_a_file_under_the_root_is_read` (`tmp_path/proc/meminfo` written; `read("/proc/meminfo")` returns its text) | unit: xarch's tier for `adapters/`; real files under `tmp_path`, no fake |
| 5 | same | `test_a_missing_file_is_none` (and a folder path read is `None`) | unit: same; the error path of `read` |
| 6 | same | `test_a_folder_lists_its_names` (files written out of order → sorted tuple; a missing folder → `()`) | unit: same; `names` and its error path |
| 7 | `tests/modules/resources/application/test_show_resources.py` | table: `the governor off shows only the mode` (`governed=False`, host files present → `ResourcesShown({"mode": "off"})`), `a machine of sixteen cores and 64 GiB` (`governed=True`, `sys/devices/system/cpu/online = "0-15"`, `proc/meminfo` with `MemTotal: 67108864 kB`, `SwapTotal: 8388608 kB` → facts `cores 16, ram_mb 65536, swap_mb 8192, rotational False, temp_on_tmpfs False`), `no proc at all gives the unknown machine` (`governed=True`, nothing written → `cores 4, ram_mb 8192, swap_mb 0`) | integration: the use case through the wired app (`wired_app(governed=...)`), xarch's tier for the controller; the host files are written by `write_host` into `SANDBOX / "host"` |
| 8 | same | `test_the_facts_are_read_once` (governed; `show` once, rewrite `proc/meminfo` with another `MemTotal`, `show` again → the first facts) | integration: pins D:227 "read once per process" |
| 9 | `tests/acceptance/test_settings.py` | table of `resources`: `no variable is on`, `off is off`, `OFF is on`, `an empty value is on`, `on is on` | acceptance: the existing home of the `Settings.from_env` tests |
| 10 | same | table of `config_dir`: `under XDG_CONFIG_HOME`, `without XDG_CONFIG_HOME under HOME/.config`, `an empty XDG_CONFIG_HOME counts as unset`, `neither is None` (with `XDG_DATA_HOME` set, so `from_env` does not fail on `HOME`) | acceptance: same |
| 11 | same | table of `temp_dir`: `TMPDIR when set` (a path under `tmp_path`, a value only), `without TMPDIR it is /tmp`, `an empty TMPDIR counts as unset`; and `host_root` is `Path("/")` for any env | acceptance: same |

Helpers beside test 7, in `tests/modules/resources/application/`:

- `wired.py`: `wired(*, governed: bool = False) -> App` / `controller(...) -> ResourcesController` over
  `wired_app(governed=governed)`, as `tests/modules/projects/application/wired.py` does.
- `host_files.py`: `write_host(root: Path, files: Mapping[str, str]) -> None` writes each relative path of `files`
  (for example `"proc/meminfo"`) under `root` with its text, making the folders it needs.
- `conftest.py`: an autouse fixture calling `fresh_sandbox()`, as `tests/modules/projects/application/conftest.py`.
- `__init__.py` in `tests/modules/resources/` and every subfolder that holds tests, as `tests/modules/projects/` has.

Fails first with: `ModuleNotFoundError: No module named 'unlit.modules.resources'` (P:455).

## 5. Review focus: inputs the tables above do not all reach

1. **A `/proc/meminfo` with `MemTotal` but no `SwapTotal`** (a container): swap is 0, RAM is read. Test 3 row
   `no swap line is no swap`.
2. **A CPU list with a trailing newline**, as the kernel writes it: must count, not fall back to 4. Test 1 row
   `a trailing newline`.
3. **`UNLIT_RESOURCES` with another case or empty**: only exactly `off` switches off (D:224 names `off`). Test 9.
4. **A host where `HOME` is unset but `XDG_DATA_HOME` is set** (a service account): `from_env` must not newly fail.
   Test 10 row `neither is None`.
5. **The governor off reads nothing**: a test sandbox with no host folder must not be touched. Test 7 row
   `the governor off shows only the mode`, with files present and the facts absent from the view.

## 6. Notes for the planner

1. Copy the skeleton from `unlit/modules/projects/`: `__init__.py` in the module and in `domain/`, `application/`,
   `application/logic/`, `application/ports/`, `application/services/`, `adapters/`, `contract/`.
2. Run `uv run xarch where <path>` for every new file (module files and test files) before creating it.
3. `MachineService` lives in `application/services/machine_service.py`, takes the `HostReader` and the `resources`
   flag, and keeps the facts after the first read; it reads no `os.environ`.
4. `ResourcesController` turns the service's view into `ResourcesShown`; it decides no rule.
5. After creating the skeleton, run `uv run xarch check --strict` and satisfy exactly what it reports. If it reports
   `domain/host.py` as untested, add `tests/modules/resources/domain/test_host.py` with one unit test
   (`test_the_facts_default_to_no_spinning_disk_and_no_tmpfs`: `HostFacts(4, 8192, 0)` has `rotational` and
   `temp_on_tmpfs` `False` and equals another `HostFacts(4, 8192, 0)`). Do not add tests xarch does not ask for.
6. One task is enough for this card: the parts are one vertical slice, each part reached only through the next, and
   no part is reviewable alone. If the plan's line count passes about 300, move tests 10 and 11 (or 8) to a
   follow-up card rather than exceed 500.

## 7. Out of scope

- The live load (`HostLoad`, `/proc/loadavg`, `/proc/pressure/*`, `MemAvailable`), rotational storage and the temp
  folder on tmpfs, and the view's `"pressure"` key: card 5.2 (P:459-487). This card leaves `rotational` and
  `temp_on_tmpfs` `False`.
- The ring's record and the ring file: cards 5.3 and 5.4 (P:489 onward).
- The machine file `config.toml` and its `mode`, ceilings, `auto`: story 6/7. This card only computes
  `config_dir`; it reads no file there and makes no folder.
- `ClaimSlot`, `ReleaseSlot`, slot files, events, and `unlit status`'s `resources` key: stories 7 and 10.
- Any command line for `ShowResources`.
- A `FakeHostReader` or any new `Fake*` (D 13 question 1).
- Any edit under `tests/scenario/`, `tests/architecture/`, `architecture/unlit/unlit.yaml`, the guards, a workflow
  digest, `SCHEMA_VERSION`, or `docs/project/engine-deviations.md` (the deviation is written by story 12, D 15).
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.

---

# 5.1 resources: the module reads the machine's facts — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A new module `unlit/modules/resources/` that reads the machine's cores, memory and swap from files under a
root folder once per app and answers them through the use case `ShowResources`, wired as `App.resources`, with the
settings `resources`, `config_dir`, `host_root` and `temp_dir` read from the environment.

**Architecture:** One vertical slice. Pure text rules (`application/logic/host_text.py`) turn the kernel CPU list and
`/proc/meminfo` text into a `HostFacts` value (`domain/host.py`). A port `HostReader` reads absolute host paths; its
adapter `FolderHostReader` joins them under a root folder (`/` in production, `SANDBOX / "host"` in tests) through
`unlit.infra.files.LocalFiles`. `MachineService` reads the facts on the first call and keeps them; `ResourcesController`
wraps its view in `ResourcesShown`. `bootstrap/` wires it; `wired_app` keeps the governor off unless `governed=True`.

**Tech Stack:** Python 3, dataclasses, pytest (table tests), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/5-1-resources-the-3291fe9b.md` (prepended above, after the step limit line).

## Global Constraints

- STEP LIMIT (first line above): run only these, never the whole suite or a whole folder:
  `uv run pytest -q tests/modules/resources/application/logic/test_host_text.py`,
  `uv run pytest -q tests/modules/resources/adapters/test_folder_host_reader.py`,
  `uv run pytest -q tests/modules/resources/application/test_show_resources.py`,
  `uv run pytest -q tests/acceptance/test_settings.py`, `uv run ruff check`, `uv run xarch check --strict`.
- Every new path checked with `uv run xarch where <path>` before it is created.
- A new module needs its full skeleton (`closed-tree`); the new port `HostReader` is named by `unlit/bootstrap/ports.py`
  in this same card (`dead-code`).
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- Tests run real code and fake only the edges; no new `Fake*`, no `FakeHostReader`; `architecture/unlit/unlit.yaml`, the
  guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; never `/tmp` or
  `/dev/shm` by name (`temp_dir = Path("/tmp")` is a setting value only; no test writes there).
- No test asserts on the wall clock.
- At most about 300 changed lines; never past 500. This plan changes about 415 lines (blank lines, docstrings and
  eight empty `__init__.py` files included); the settings tests stay because they are the only tests of code this card
  adds, and no other card exists to carry them.
- Commit message: `feat(resources): a module that reads the machine's cores, memory and swap`.
- The commit stages only the files the task lists.

## Deviations from the spec, found while checking this plan against `xarch check --strict`

The plan's code was written and run once against the named tests, `ruff check` and `xarch check --strict` (all green)
before the plan was written; three things the spec left open or said differently were settled that way:

1. **`FolderHostReader(files: LocalFiles, root: Path)`**, not `FolderHostReader(root)`: the profile requires every
   adapter file to import from `infra/` (`parts.adapters.imports.must`). It reads through `LocalFiles.read_text` and
   `LocalFiles.folder_entries`, the same way `LocalDocumentBackups(files, folder)` takes `files` first. `_resources`
   in `bootstrap/app.py` therefore takes `files` as `_projects` does.
2. **The use case table has the parameters `given, when, then`** (`scenario-coverage`), with `given` a dict of
   `governed` and `files`.
3. **`ResourcesRefused` is named by a standalone test** (`scenario-coverage` asks for a row or a test naming every
   variant): `test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal` pins the spec's sentence "no path of this
   card returns it, because no file read can fail: an unreadable file is an unknown fact", with both host files made
   unreadable (folders in their place). It also reaches the error path of the adapter through the wired app.

`xarch check --strict` did **not** report `domain/host.py` as untested, so `tests/modules/resources/domain/test_host.py`
is not created (spec 6.5).

## Review Focus

1. **A `/proc/meminfo` with `MemTotal` but no `SwapTotal`** (a container): swap is 0, RAM is read — `test_read_facts`
   row `no swap line is no swap`.
2. **A CPU list with a trailing newline**, as the kernel writes it: counts, no fall back to 4 — `test_read_cores` row
   `a trailing newline`; also the use case's `MACHINE` writes `"0-15\n"`.
3. **`UNLIT_RESOURCES` in another case or empty**: only exactly `off` switches off — `test_the_resource_governor_switch`.
4. **`HOME` unset with `XDG_DATA_HOME` set** (a service account): `from_env` does not newly fail, `config_dir` is `None`
   — `test_the_config_folder` row `neither is None`.
5. **A host file that exists but cannot be read** (a folder in its place, as on a stripped container): an unknown fact,
   never an exception and never `ResourcesRefused` —
   `test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal`, and `test_a_missing_file_is_none` at the adapter.

---

### Task 1: the resources module, its settings and its wiring

**Files:**
- Create: `unlit/modules/resources/__init__.py`, `unlit/modules/resources/domain/__init__.py`, `unlit/modules/resources/application/__init__.py`,
  `unlit/modules/resources/application/logic/__init__.py`, `unlit/modules/resources/application/ports/__init__.py`, `unlit/modules/resources/application/services/__init__.py`,
  `unlit/modules/resources/adapters/__init__.py` (all empty)
- Create: `unlit/modules/resources/domain/host.py`, `unlit/modules/resources/application/logic/host_text.py`, `unlit/modules/resources/application/ports/host_reader.py`,
  `unlit/modules/resources/application/services/machine_service.py`, `unlit/modules/resources/application/controller.py`, `unlit/modules/resources/adapters/folder_host_reader.py`,
  `unlit/modules/resources/contract/__init__.py`, `unlit/modules/resources/contract/commands.py`, `unlit/modules/resources/contract/results.py`
- Modify: `unlit/bootstrap/settings.py` (class `Settings` lines 11-35, new `_config_dir` before `forget_verify_json`)
- Modify: `unlit/bootstrap/ports.py` (imports ~line 22, new `ResourcesPorts` after `ProjectsPorts` ~line 74, `Ports`
  last field ~line 168)
- Modify: `unlit/bootstrap/app.py` (ports import ~line 13-22, module imports after line 97, `App` ~line 227,
  `build_app` ~lines 255-284, new `_resources` after `_projects` ~line 312)
- Modify: `tests/fakes/edges.py` (`wired_app`, last function)
- Create: `tests/modules/resources/__init__.py`, `tests/modules/resources/application/__init__.py`, `tests/modules/resources/application/logic/__init__.py`,
  `tests/modules/resources/adapters/__init__.py` (all empty)
- Create: `tests/modules/resources/application/conftest.py`, `tests/modules/resources/application/host_files.py`, `tests/modules/resources/application/wired.py`
- Test: `tests/modules/resources/application/logic/test_host_text.py`, `tests/modules/resources/adapters/test_folder_host_reader.py`,
  `tests/modules/resources/application/test_show_resources.py`, `tests/acceptance/test_settings.py` (append)

**Interfaces:**
- Consumes: `unlit.infra.files.LocalFiles` (`read_text(path: Path) -> str | None`, raises `OSError` other than
  `FileNotFoundError` and `UnicodeDecodeError`; `folder_entries(path: Path) -> list[Path]`, raises `OSError`);
  `tests.fakes.edges.fresh_sandbox()`, `SANDBOX`, `DATA`, `wired_app`.
- Produces (later cards 5.2 onward rely on these exact names):
  - `unlit.modules.resources.domain.host.HostFacts(cores: int, ram_mb: int, swap_mb: int, rotational: bool = False, temp_on_tmpfs: bool = False)`, frozen dataclass.
  - `unlit.modules.resources.application.logic.host_text`: `read_cores(online: str | None) -> int`,
    `read_memory(meminfo: str | None) -> dict[str, int]`, `read_facts(online: str | None, meminfo: str | None) -> HostFacts`,
    constants `UNKNOWN_CORES = 4`, `UNKNOWN_RAM_MB = 8192`.
  - `unlit.modules.resources.application.ports.host_reader.HostReader` (`read(path: str) -> str | None`,
    `names(folder: str) -> tuple[str, ...]`).
  - `unlit.modules.resources.adapters.folder_host_reader.FolderHostReader(files: LocalFiles, root: Path)`.
  - `unlit.modules.resources.application.services.machine_service.MachineService(reader: HostReader, governed: bool)`
    with `view() -> dict[str, object]`; module constants `CPU_LIST = "/sys/devices/system/cpu/online"`,
    `MEMINFO = "/proc/meminfo"`.
  - `unlit.modules.resources.application.controller.ResourcesController(service: MachineService)` with
    `show(cmd: ShowResources) -> ShowResourcesResult`.
  - `unlit.modules.resources.contract`: `ShowResources`, `ResourcesShown(view: dict[str, object])`,
    `ResourcesRefused(kind: str, message: str)`, `ShowResourcesResult = ResourcesShown | ResourcesRefused`.
  - `Settings.resources: bool = True`, `Settings.config_dir: Path | None = None`, `Settings.host_root: Path = Path("/")`,
    `Settings.temp_dir: Path = Path("/tmp")`.
  - `unlit.bootstrap.ports.ResourcesPorts(reader: HostReader)`, `Ports.resources: ResourcesPorts`; `App.resources: ResourcesController`.
  - `tests.fakes.edges.wired_app(fakes=None, *, author="alice", governed: bool = False)`.
  - `tests.modules.resources.application.host_files.HOST` (`SANDBOX / "host"`) and
    `write_host(root: Path, files: Mapping[str, str]) -> None`; `tests.modules.resources.application.wired.wired(*, governed=False) -> App`,
    `controller(*, governed=False) -> ResourcesController`.

- [ ] **Step 1: Check every new path with xarch**

Run each and read its `may import`, `never uses` and `tested by` lines:

```bash
for p in unlit/modules/resources/domain/host.py unlit/modules/resources/application/logic/host_text.py unlit/modules/resources/application/ports/host_reader.py \
  unlit/modules/resources/application/services/machine_service.py unlit/modules/resources/application/controller.py unlit/modules/resources/adapters/folder_host_reader.py \
  unlit/modules/resources/contract/commands.py unlit/modules/resources/contract/results.py \
  tests/modules/resources/application/logic/test_host_text.py tests/modules/resources/adapters/test_folder_host_reader.py \
  tests/modules/resources/application/test_show_resources.py tests/modules/resources/application/wired.py tests/modules/resources/application/host_files.py; do
  uv run xarch where "$p"; done
```

Expected: each prints a `part:` in module `resources` (adapters may import `infra/`; contract may not use `typing.Any`;
logic, domain and ports may not use `open`, `os.environ` or `Path.resolve`).

- [ ] **Step 2: Write the test package files and helpers**

Create the empty files `tests/modules/resources/__init__.py`, `tests/modules/resources/application/__init__.py`, `tests/modules/resources/application/logic/__init__.py`,
`tests/modules/resources/adapters/__init__.py`:

```bash
mkdir -p tests/modules/resources/application/logic tests/modules/resources/adapters
: > tests/modules/resources/__init__.py; : > tests/modules/resources/application/__init__.py; : > tests/modules/resources/application/logic/__init__.py; : > tests/modules/resources/adapters/__init__.py
```

`tests/modules/resources/application/conftest.py`:

```python
"""Every test of `resources`' integration tier starts in an empty sandbox."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox() -> None:
    fresh_sandbox()
```

`tests/modules/resources/application/host_files.py`:

```python
"""The host files a test's machine has, written under the wired app's host root."""
from collections.abc import Mapping
from pathlib import Path

from tests.fakes.edges import SANDBOX

HOST: Path = SANDBOX / "host"
"""The host root of `wired_app()`: `/proc/meminfo` is read from `HOST / "proc/meminfo"`."""


def write_host(root: Path, files: Mapping[str, str]) -> None:
    """Write each relative path of `files` under `root` with its text, making the folders it needs."""
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
```

`tests/modules/resources/application/wired.py`:

```python
"""The resources use case over the real program, its host files in the sandbox."""
from tests.fakes.edges import wired_app
from unlit.bootstrap.app import App
from unlit.modules.resources.application.controller import ResourcesController


def wired(*, governed: bool = False) -> App:
    """The app `wired_app(governed=governed)` builds over new edge fakes."""
    return wired_app(governed=governed)


def controller(*, governed: bool = False) -> ResourcesController:
    """The resources controller of `wired(governed=governed)`."""
    return wired(governed=governed).resources
```

- [ ] **Step 3: Write the failing unit tests of the text rules**

`tests/modules/resources/application/logic/test_host_text.py`:

```python
import pytest

from unlit.modules.resources.application.logic.host_text import read_cores, read_facts, read_memory
from unlit.modules.resources.domain.host import HostFacts

MEMINFO = "MemTotal:       67108864 kB\nMemFree:        1024 kB\nSwapTotal:       8388608 kB\n"


@pytest.mark.parametrize("online, cores", [
    pytest.param("0-3,8-11", 8, id="a range and a range"),
    pytest.param("0-3,8-11\n", 8, id="a trailing newline"),
    pytest.param("0", 1, id="one cpu"),
    pytest.param("0,2,4", 3, id="single cpus"),
    pytest.param("0-15", 16, id="sixteen"),
    pytest.param(None, 4, id="none is the unknown machine"),
    pytest.param("", 4, id="empty is the unknown machine"),
    pytest.param("abc", 4, id="garbage is the unknown machine"),
    pytest.param("0-", 4, id="an open range is the unknown machine"),
    pytest.param("3-1", 4, id="a reversed range is the unknown machine"),
])
def test_read_cores(online, cores):
    assert read_cores(online) == cores


@pytest.mark.parametrize("meminfo, memory", [
    pytest.param(MEMINFO, {"MemTotal": 67108864, "MemFree": 1024, "SwapTotal": 8388608}, id="the keys in kB"),
    pytest.param("HugePages_Total:       0\n", {"HugePages_Total": 0}, id="a line with no unit is kept"),
    pytest.param("MemTotal: 1024 kB\nnot a line\nCached: many kB\nBuffers: 1 2 3\n", {"MemTotal": 1024},
                 id="a malformed line is skipped"),
    pytest.param(None, {}, id="none is empty"),
    pytest.param("", {}, id="empty is empty"),
])
def test_read_memory(meminfo, memory):
    assert read_memory(meminfo) == memory


@pytest.mark.parametrize("online, meminfo, facts", [
    pytest.param("0-15", MEMINFO, HostFacts(16, 65536, 8192), id="sixteen cores and 64 GiB"),
    pytest.param(None, None, HostFacts(4, 8192, 0), id="no files is the unknown machine"),
    pytest.param("0-7", "MemTotal: 16777216 kB\n", HostFacts(8, 16384, 0), id="no swap line is no swap"),
])
def test_read_facts(online, meminfo, facts):
    assert read_facts(online, meminfo) == facts
```

- [ ] **Step 4: Write the failing unit tests of the adapter**

`tests/modules/resources/adapters/test_folder_host_reader.py`:

```python
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.resources.adapters.folder_host_reader import FolderHostReader


def test_a_file_under_the_root_is_read(tmp_path: Path):
    (tmp_path / "proc").mkdir()
    (tmp_path / "proc" / "meminfo").write_text("MemTotal: 1024 kB\n", encoding="utf-8")

    assert FolderHostReader(LocalFiles(), tmp_path).read("/proc/meminfo") == "MemTotal: 1024 kB\n"


def test_a_missing_file_is_none(tmp_path: Path):
    (tmp_path / "proc").mkdir()
    reader = FolderHostReader(LocalFiles(), tmp_path)

    assert (reader.read("/proc/meminfo"), reader.read("/proc")) == (None, None)


def test_a_folder_lists_its_names(tmp_path: Path):
    folder = tmp_path / "sys" / "block"
    folder.mkdir(parents=True)
    for name in ("sdb", "nvme0n1", "sda"):
        (folder / name).write_text("", encoding="utf-8")
    reader = FolderHostReader(LocalFiles(), tmp_path)

    assert (reader.names("/sys/block"), reader.names("/sys/none")) == (("nvme0n1", "sda", "sdb"), ())
```

- [ ] **Step 5: Write the failing use case tests**

`tests/modules/resources/application/test_show_resources.py`:

```python
"""Use case: show what the resource governor knows of the machine."""
import pytest

from tests.modules.resources.application.host_files import HOST, write_host
from tests.modules.resources.application.wired import controller
from unlit.modules.resources.contract import ResourcesRefused, ResourcesShown, ShowResources

MACHINE = {
    "sys/devices/system/cpu/online": "0-15\n",
    "proc/meminfo": "MemTotal:       67108864 kB\nSwapTotal:       8388608 kB\n",
}


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": False, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "off"}),
                 id="the governor off shows only the mode"),
    pytest.param({"governed": True, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": False, "temp_on_tmpfs": False}}),
                 id="a machine of sixteen cores and 64 GiB"),
    pytest.param({"governed": True, "files": {}}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}}),
                 id="no proc at all gives the unknown machine"),
])
def test_show_resources(given, when, then):
    write_host(HOST, given["files"])

    assert controller(governed=given["governed"]).show(when) == then


def test_the_facts_are_read_once():
    write_host(HOST, MACHINE)
    resources = controller(governed=True)
    first = resources.show(ShowResources())

    write_host(HOST, {"proc/meminfo": "MemTotal:       1048576 kB\n"})

    assert resources.show(ShowResources()) == first


def test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal():
    (HOST / "proc" / "meminfo").mkdir(parents=True)
    (HOST / "sys" / "devices" / "system" / "cpu" / "online").mkdir(parents=True)

    shown = controller(governed=True).show(ShowResources())

    assert not isinstance(shown, ResourcesRefused)
    assert shown == ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}})
```

- [ ] **Step 6: Append the failing settings tests**

Append to the end of `tests/acceptance/test_settings.py` (it already imports `Path`, `pytest`, `Settings` and defines
`_filled`):

```python


@pytest.mark.parametrize("env, resources", [
    pytest.param({}, True, id="no variable is on"),
    pytest.param({"UNLIT_RESOURCES": "off"}, False, id="off is off"),
    pytest.param({"UNLIT_RESOURCES": "OFF"}, True, id="OFF is on"),
    pytest.param({"UNLIT_RESOURCES": ""}, True, id="an empty value is on"),
    pytest.param({"UNLIT_RESOURCES": "on"}, True, id="on is on"),
])
def test_the_resource_governor_switch(env, resources):
    assert Settings.from_env({"XDG_DATA_HOME": "x", **env}).resources is resources


@pytest.mark.parametrize("env, config_dir", [
    pytest.param({"XDG_CONFIG_HOME": "{tmp}/cfg", "HOME": "{tmp}/home"}, "{tmp}/cfg/unlit", id="under XDG_CONFIG_HOME"),
    pytest.param({"HOME": "{tmp}/home"}, "{tmp}/home/.config/unlit", id="without XDG_CONFIG_HOME under HOME/.config"),
    pytest.param({"XDG_CONFIG_HOME": "", "HOME": "{tmp}/home"}, "{tmp}/home/.config/unlit",
                 id="an empty XDG_CONFIG_HOME counts as unset"),
    pytest.param({"XDG_DATA_HOME": "{tmp}/xdg"}, None, id="neither is None"),
])
def test_the_config_folder(tmp_path: Path, env, config_dir):
    filled = {key: _filled(value, tmp_path) for key, value in env.items()}
    expected = None if config_dir is None else Path(_filled(config_dir, tmp_path))

    assert Settings.from_env(filled).config_dir == expected


@pytest.mark.parametrize("env, temp_dir", [
    pytest.param({"TMPDIR": "{tmp}/t"}, "{tmp}/t", id="TMPDIR when set"),
    pytest.param({}, "/tmp", id="without TMPDIR it is /tmp"),
    pytest.param({"TMPDIR": ""}, "/tmp", id="an empty TMPDIR counts as unset"),
])
def test_the_temp_folder_and_the_host_root(tmp_path: Path, env, temp_dir):
    filled = {"XDG_DATA_HOME": "x", **{key: _filled(value, tmp_path) for key, value in env.items()}}
    settings = Settings.from_env(filled)

    assert (settings.temp_dir, settings.host_root) == (Path(_filled(temp_dir, tmp_path)), Path("/"))
```

- [ ] **Step 7: Run the new tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_host_text.py tests/modules/resources/adapters/test_folder_host_reader.py tests/modules/resources/application/test_show_resources.py`
Expected: collection errors, `ModuleNotFoundError: No module named 'unlit.modules.resources'`.

Run: `uv run pytest -q tests/acceptance/test_settings.py`
Expected: the new tests FAIL with `AttributeError: 'Settings' object has no attribute 'resources'` (and `config_dir`,
`temp_dir`); the old ones pass.

- [ ] **Step 8: Create the module skeleton and the domain value**

```bash
mkdir -p unlit/modules/resources/domain unlit/modules/resources/application/logic unlit/modules/resources/application/ports unlit/modules/resources/application/services unlit/modules/resources/adapters unlit/modules/resources/contract
for d in "" domain application application/logic application/ports application/services adapters; do : > unlit/modules/resources/$d/__init__.py; done
```

`unlit/modules/resources/domain/host.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class HostFacts:
    """What the machine is: its CPUs, its memory and its swap in MiB, whether its storage spins and whether the temp
    folder is in memory."""

    cores: int
    ram_mb: int
    swap_mb: int
    rotational: bool = False
    temp_on_tmpfs: bool = False
```

- [ ] **Step 9: Write the text rules**

`unlit/modules/resources/application/logic/host_text.py`:

```python
from unlit.modules.resources.domain.host import HostFacts

UNKNOWN_CORES = 4
"""The CPUs of a machine whose CPU list cannot be read."""

UNKNOWN_RAM_MB = 8192
"""The memory in MiB of a machine whose `MemTotal` cannot be read."""


def read_cores(online: str | None) -> int:
    """The number of CPUs in the kernel CPU list `online` (`"0-3,8-11"` is 8), white space around it ignored;
    `UNKNOWN_CORES` when it is `None`, empty, does not parse, or counts none."""
    text = (online or "").strip()
    try:
        count = sum(_span(part) for part in text.split(","))
    except ValueError:
        return UNKNOWN_CORES
    return count if count > 0 else UNKNOWN_CORES


def read_memory(meminfo: str | None) -> dict[str, int]:
    """Each line `<Key>: <number> [kB]` of `/proc/meminfo` text as `{key: number}`, the number as the file gives it;
    a line of another shape is skipped, and `None` or an empty text is `{}`."""
    values: dict[str, int] = {}
    for line in (meminfo or "").splitlines():
        key, colon, rest = line.partition(":")
        words = rest.split()
        if colon and key and 1 <= len(words) <= 2 and words[0].isdigit() and words[1:] in ([], ["kB"]):
            values[key] = int(words[0])
    return values


def read_facts(online: str | None, meminfo: str | None) -> HostFacts:
    """The facts of the machine from its CPU list and its `/proc/meminfo` text: `read_cores(online)` CPUs, `MemTotal`
    in MiB (`UNKNOWN_RAM_MB` without it), `SwapTotal` in MiB (0 without it), no spinning storage and no temp folder in
    memory."""
    memory = read_memory(meminfo)
    ram = memory.get("MemTotal")
    return HostFacts(
        cores=read_cores(online),
        ram_mb=UNKNOWN_RAM_MB if ram is None else ram // 1024,
        swap_mb=memory.get("SwapTotal", 0) // 1024,
    )


def _span(part: str) -> int:
    first, dash, last = part.partition("-")
    if not first.isdigit() or (dash and not last.isdigit()):
        raise ValueError(part)
    count = int(last) - int(first) + 1 if dash else 1
    if count < 1:
        raise ValueError(part)
    return count
```

Run: `uv run pytest -q tests/modules/resources/application/logic/test_host_text.py`
Expected: 18 passed.

- [ ] **Step 10: Write the port and the adapter**

`unlit/modules/resources/application/ports/host_reader.py`:

```python
from typing import Protocol


class HostReader(Protocol):
    def read(self, path: str) -> str | None:
        """The text of the file at the absolute `path`, such as `"/proc/meminfo"`; `None` when it cannot be read for
        any reason."""
        ...

    def names(self, folder: str) -> tuple[str, ...]:
        """The names of the entries of the absolute `folder`, sorted; `()` when it cannot be listed."""
        ...
```

`unlit/modules/resources/adapters/folder_host_reader.py`:

```python
from pathlib import Path

from unlit.infra.files import LocalFiles


class FolderHostReader:
    def __init__(self, files: LocalFiles, root: Path) -> None:
        self._files = files
        self._root = root

    def read(self, path: str) -> str | None:
        """The text of `root / path`, read as UTF-8; `None` when it is missing, a folder, not readable or not UTF-8."""
        try:
            return self._files.read_text(self._at(path))
        except (OSError, UnicodeDecodeError):
            return None

    def names(self, folder: str) -> tuple[str, ...]:
        """The sorted names of the entries of `root / folder`; `()` when it is missing, a file or not readable."""
        try:
            return tuple(sorted(entry.name for entry in self._files.folder_entries(self._at(folder))))
        except OSError:
            return ()

    def _at(self, path: str) -> Path:
        return self._root / path.lstrip("/")
```

`path.lstrip("/")` is what makes `"/proc/meminfo"` land under `root`: `Path("/r") / "/proc"` would be `/proc`. Do not
use `resolve`, `absolute` or `expanduser` (forbidden in adapters).

Run: `uv run pytest -q tests/modules/resources/adapters/test_folder_host_reader.py`
Expected: 3 passed.

- [ ] **Step 11: Write the contract, the service and the controller**

`unlit/modules/resources/contract/commands.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class ShowResources:
    pass
```

`unlit/modules/resources/contract/results.py`:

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
```

`unlit/modules/resources/contract/__init__.py`:

```python
from unlit.modules.resources.contract.commands import ShowResources
from unlit.modules.resources.contract.results import ResourcesRefused, ResourcesShown, ShowResourcesResult

__all__ = [
    "ShowResources",
    "ResourcesShown",
    "ResourcesRefused",
    "ShowResourcesResult",
]
```

`unlit/modules/resources/application/services/machine_service.py` (the off check comes before any read, so the governor off reads
nothing; `self._facts` keeps the first read for the app's life):

```python
from dataclasses import asdict

from unlit.modules.resources.application.logic.host_text import read_facts
from unlit.modules.resources.application.ports.host_reader import HostReader
from unlit.modules.resources.domain.host import HostFacts

CPU_LIST = "/sys/devices/system/cpu/online"
MEMINFO = "/proc/meminfo"


class MachineService:
    def __init__(self, reader: HostReader, governed: bool) -> None:
        self._reader = reader
        self._governed = governed
        self._facts: HostFacts | None = None

    def view(self) -> dict[str, object]:
        """`{"mode": "off"}` when the governor is off, reading nothing; otherwise `{"mode": "adaptive", "facts": {...}}`
        with the machine's facts, read from the host on the first call only and the same on every later call."""
        if not self._governed:
            return {"mode": "off"}
        if self._facts is None:
            self._facts = read_facts(self._reader.read(CPU_LIST), self._reader.read(MEMINFO))
        return {"mode": "adaptive", "facts": asdict(self._facts)}
```

`unlit/modules/resources/application/controller.py`:

```python
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.contract import ResourcesShown, ShowResources, ShowResourcesResult


class ResourcesController:
    def __init__(self, service: MachineService) -> None:
        self._service = service

    def show(self, cmd: ShowResources) -> ShowResourcesResult:
        return ResourcesShown(self._service.view())
```

- [ ] **Step 12: Add the settings**

In `unlit/bootstrap/settings.py`, apply exactly this (the class fields, the `from_env` docstring tail, the three new
keyword arguments, and the private `_config_dir` before `forget_verify_json`):

```diff
@@ class Settings:
     data_dir: Path
     author: str | None
     verify_json: str | None = None
+    resources: bool = True
+    config_dir: Path | None = None
+    host_root: Path = Path("/")
+    temp_dir: Path = Path("/tmp")
@@ def from_env
         order; `None` when there is none. `verify_json` is `UNLIT_VERIFY_JSON` as given, an empty string kept; `None`
-        when it is unset.
+        when it is unset. `resources` is `False` exactly when `UNLIT_RESOURCES` is `off`, and `True` for any other value
+        or none. `config_dir` is `XDG_CONFIG_HOME/unlit` when `XDG_CONFIG_HOME` is non-empty, used as given; otherwise
+        `HOME/.config/unlit` when `HOME` is non-empty; otherwise `None`. `host_root` is always `/`. `temp_dir` is
+        `TMPDIR` when it is non-empty, used as given; otherwise `/tmp`.
         """
@@
             verify_json=env.get(VERIFY_VARIABLE),
+            resources=env.get("UNLIT_RESOURCES") != "off",
+            config_dir=_config_dir(env),
+            temp_dir=Path(env.get("TMPDIR") or "/tmp"),
         )
 
 
+def _config_dir(env: Mapping[str, str]) -> Path | None:
+    if env.get("XDG_CONFIG_HOME"):
+        return Path(env["XDG_CONFIG_HOME"]) / "unlit"
+    if env.get("HOME"):
+        return Path(env["HOME"]) / ".config" / "unlit"
+    return None
+
+
 def forget_verify_json(env: MutableMapping[str, str]) -> None:
```

`host_root` is not passed: its default `Path("/")` is the contract. The existing `KeyError("HOME")` line
(`Path(env["HOME"])` when `XDG_DATA_HOME` is empty) stays as it is.

Run: `uv run pytest -q tests/acceptance/test_settings.py`
Expected: all pass (the old tests and the 12 new rows).

- [ ] **Step 13: Wire the port, the controller and the test app**

In `unlit/bootstrap/ports.py`:

```diff
 from unlit.modules.projects.application.ports.project_repo import ProjectRepo
+from unlit.modules.resources.application.ports.host_reader import HostReader
 from unlit.modules.runs.application.ports.graph_runner import GraphRunner
@@
     folder: DataFolder
 
 
+@dataclass(frozen=True)
+class ResourcesPorts:
+    """The adapter the resources module's service runs on: the very object it holds."""
+
+    reader: HostReader
+
+
 @dataclass(frozen=True)
 class BoardPorts:
@@ class Ports:
     runs: RunsPorts
+    resources: ResourcesPorts
```

In `unlit/bootstrap/app.py`:

```diff
     ProjectsPorts,
+    ResourcesPorts,
     RunsPorts,
@@
 from unlit.modules.projects.application.services.project_service import ProjectService
+from unlit.modules.resources.adapters.folder_host_reader import FolderHostReader
+from unlit.modules.resources.application.controller import ResourcesController
+from unlit.modules.resources.application.services.machine_service import MachineService
 from unlit.modules.runs.adapters.grafo_graph_runner import GrafoGraphRunner
@@ class App:
     runs: RunsController
+    resources: ResourcesController
     ports: Ports
@@ def build_app
         profile=profile,
     )
+    resources_ports, resources = _resources(settings=settings, files=files)
     cli = _cli()
@@
         runs=runs,
+        resources=resources,
         ports=Ports(
@@
             runs=runs_ports,
+            resources=resources_ports,
         ),
@@
     return ports, ProjectsController(project_service)
 
 
+def _resources(*, settings: Settings, files: LocalFiles) -> tuple[ResourcesPorts, ResourcesController]:
+    ports = ResourcesPorts(reader=FolderHostReader(files, settings.host_root))
+
+    return ports, ResourcesController(MachineService(ports.reader, settings.resources))
+
+
 def _board(
```

In `tests/fakes/edges.py`, replace `wired_app` with:

```python
def wired_app(fakes: FakeEdges | None = None, *, author: str | None = "alice", governed: bool = False) -> App:
    """The program as `build_app` wires it, over `fakes` (a new `fake_edges()` when none is given), with every file it
    writes, its SQLite included, under `DATA / "unlit"`, its config folder `SANDBOX / "config"` and its host root
    `SANDBOX / "host"`, neither made. The resource governor is off unless `governed` is `True`."""
    settings = Settings(
        data_dir=DATA / "unlit",
        author=author,
        resources=governed,
        config_dir=SANDBOX / "config",
        host_root=SANDBOX / "host",
    )
    return build_app(settings, (fakes or fake_edges()).edges())
```

Building the app reads nothing: `FolderHostReader` and `MachineService` read only in `view()`.

- [ ] **Step 14: Run the named tests to verify they pass**

```bash
uv run pytest -q tests/modules/resources/application/logic/test_host_text.py
uv run pytest -q tests/modules/resources/adapters/test_folder_host_reader.py
uv run pytest -q tests/modules/resources/application/test_show_resources.py
uv run pytest -q tests/acceptance/test_settings.py
```

Expected: 18, 3, 5 passed, and all of `test_settings.py` passed (65 in the four files together).

- [ ] **Step 15: Run ruff and xarch**

```bash
uv run ruff check
uv run xarch check --strict
```

Expected: `All checks passed!` and `OK: no violations`. If xarch reports `domain/host.py` as untested, add
`tests/modules/resources/domain/__init__.py` (empty) and `tests/modules/resources/domain/test_host.py`:

```python
from unlit.modules.resources.domain.host import HostFacts


def test_the_facts_default_to_no_spinning_disk_and_no_tmpfs():
    facts = HostFacts(4, 8192, 0)

    assert (facts.rotational, facts.temp_on_tmpfs, facts) == (False, False, HostFacts(4, 8192, 0))
```

and run `uv run pytest -q tests/modules/resources/domain/test_host.py`. Add nothing xarch does not ask for. (When this plan was checked,
xarch did not ask for it.)

- [ ] **Step 16: Commit**

```bash
git add unlit/modules/resources tests/modules/resources unlit/bootstrap/settings.py unlit/bootstrap/ports.py unlit/bootstrap/app.py tests/fakes/edges.py tests/acceptance/test_settings.py
git commit -m "feat(resources): a module that reads the machine's cores, memory and swap"
```

(Do not add `docs/` files to this commit.)
<!-- task-pipeline: validated -->
