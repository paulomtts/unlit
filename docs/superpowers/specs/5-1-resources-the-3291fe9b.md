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
