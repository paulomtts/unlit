STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 5.2 resources: the live load, the storage and the temp folder — design spec

Card `a96f10f1-70f4-46ee-a556-feeb391ce5bf`, story 5 of M08 ("Governor: the machine and its history"), Task 5.2 of
the M08 plan. Blocked by card 5.1 (`3291fe9b`), which is merged on this branch.

Parent design: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on branch
`docs/m08-recut-spec` (read it with `git show docs/m08-recut-spec:<path>`), called **D** below.
Parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same branch, called **P** below
(Task 5.2 at P:459-487, Global Constraints at P:20-36).
Sibling spec: `docs/superpowers/specs/5-1-resources-the-3291fe9b.md` (the module skeleton, `HostFacts`, `HostReader`).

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

The commands a step may run are exactly:

```
uv run pytest -q tests/modules/resources/application/logic/test_host_text.py
uv run pytest -q tests/modules/resources/application/test_show_resources.py
uv run pytest -q tests/modules/resources/adapters/test_folder_host_reader.py
uv run ruff check
uv run xarch check --strict
```

## 1. What this card delivers

The resources module, which today reads cores, RAM and swap (card 5.1), learns to read:

1. **the live load** of the machine — `load1`, the PSI averages of CPU, memory and IO, `MemAvailable` and the swap in
   use — fresh at every call, with each value `None` when its file or line is missing or does not parse (D:252-266);
2. **whether the storage spins** (D:234);
3. **whether the temp folder is on tmpfs** (D:235).

Items 2 and 3 are facts: read once per process, like the cores (D:227 "read once per process"). Item 1 is a sample:
read at every call (D:458 "`pressure` is read from the machine when the command runs").

All host files are read through the existing port `HostReader` (`read(path) -> str | None`,
`names(folder) -> tuple[str, ...]`), so in tests they are files the test writes under `Settings.host_root`
(P:28-30). No new port, adapter, module or file is created.

## 2. Observable behavior

### 2.1 `HostLoad` (domain, `unlit/modules/resources/domain/host.py`)

A frozen dataclass, beside `HostFacts`, with exactly these fields in this order (P:465-467, D:452-453):

| Field | Type | Meaning |
|---|---|---|
| `load1` | `float \| None` | first field of `/proc/loadavg` |
| `cpu_some10` | `float \| None` | `some avg10` of `/proc/pressure/cpu` |
| `mem_some10` | `float \| None` | `some avg10` of `/proc/pressure/memory` |
| `mem_some60` | `float \| None` | `some avg60` of `/proc/pressure/memory` |
| `mem_full10` | `float \| None` | `full avg10` of `/proc/pressure/memory` |
| `io_some10` | `float \| None` | `some avg10` of `/proc/pressure/io` |
| `mem_available_mb` | `int \| None` | `MemAvailable` of `/proc/meminfo`, kB `// 1024` |
| `swap_used_mb` | `int \| None` | `(SwapTotal - SwapFree)` of `/proc/meminfo`, kB `// 1024`, never below 0 |

- `readable: bool` is a property: `True` exactly when at least one field is not `None` (P:467). It is what the law
  (a later card) uses for the `no load reading` case (D:266-268). It is not a field, so `dataclasses.asdict` gives the
  eight fields only.
- `swap_used_mb` is `None` unless **both** `SwapTotal` and `SwapFree` are present. A `SwapFree` larger than
  `SwapTotal` gives `0`, never a negative number.
- `mem_available_mb` is `None` when `MemAvailable` is absent (old kernels have no such line).

### 2.2 Parsing functions (`unlit/modules/resources/application/logic/host_text.py`)

All are pure functions of text; none raises on any input, including `None`, empty text, garbage or non-ASCII digits.
A "number" below is ASCII digits with an optional single `.` and more ASCII digits (`0`, `0.52`, `12.00`). Signs,
exponents, `nan`, `inf`, a leading or trailing `.` and non-ASCII digits (`"²"`, `"١"`) are not numbers:
Python's `float()` accepts several of these, so the guard is explicit, as `read_memory` already does with
`isdecimal` (commit `7730bed6`).

**`pressure(text: str | None, line: str, window: str) -> float | None`** (P:469).
`text` is a PSI file such as:

```
some avg10=0.12 avg60=0.40 avg300=1.05 total=123456
full avg10=0.00 avg60=0.01 avg300=0.02 total=789
```

It returns the value of `window=` on the first line whose first word is `line`, as a float. It is `None` when
`text` is `None` or empty, no line starts with the word `line`, that line has no `window=` token, or the value is not
a number. A token is matched by its whole key (`avg10` does not match `avg100=`).

**`read_load(loadavg, cpu, memory, io, meminfo: str | None) -> HostLoad`** (P:468).
The texts of `/proc/loadavg`, `/proc/pressure/cpu`, `/proc/pressure/memory`, `/proc/pressure/io` and `/proc/meminfo`,
each possibly `None`:

- `load1`: the first whitespace-separated word of `loadavg` when it is a number, else `None`
  (`"0.52 0.58 0.59 1/1234 5678\n"` gives `0.52`);
- `cpu_some10 = pressure(cpu, "some", "avg10")`, `mem_some10 = pressure(memory, "some", "avg10")`,
  `mem_some60 = pressure(memory, "some", "avg60")`, `mem_full10 = pressure(memory, "full", "avg10")`,
  `io_some10 = pressure(io, "some", "avg10")`;
- `mem_available_mb` and `swap_used_mb` from `read_memory(meminfo)` as in 2.1.

With no pressure files (a kernel or container without `/proc/pressure`), the five pressure fields are `None` and
`load1`, `mem_available_mb` and `swap_used_mb` are still read: that is the fallback of D:266.

**`is_rotational(flags: Mapping[str, str | None]) -> bool`** (P:470-471, D:234).
`flags` maps a disk name (an entry of `/sys/block`) to the text of its `queue/rotational` file, `None` when unreadable.
It returns `True` exactly when some disk whose name does not start with `loop`, `ram`, `zram` or `sr` has a text
that, stripped of white space, is `"1"`. An empty mapping, `None` texts and any other text (`"0"`, `"2"`, garbage) are
not rotational.

**`on_tmpfs(mounts: str | None, folder: str) -> bool`** (P:471-472, D:235).
`mounts` is the text of `/proc/mounts` (`<device> <mount point> <fstype> <options> <dump> <pass>` per line). It
returns `True` exactly when the mount point that holds `folder` with the longest path has file system type `tmpfs`.

- "Holds" is by path components: `/tmp` holds `/tmp` and `/tmp/x`, not `/tmpfoo`; `/` holds every absolute path.
- The octal escapes the kernel writes in a mount point (`\040` space, `\011` tab, `\012` newline, `\134` backslash)
  are decoded before comparing.
- When the same mount point appears on several lines, the **last** one wins (the later mount hides the earlier).
- A line with fewer than three words is skipped. `None`, empty text, or no mount point holding `folder` (for example
  a relative `folder`) is `False` (D:235 "unknown means not tmpfs").
- A trailing `/` on `folder` does not change the answer.

**`read_facts`** keeps its two positional parameters and gains two keyword-only ones,
`rotational: bool = False, temp_on_tmpfs: bool = False`, copied into the `HostFacts` it returns. Its existing tests
stay unchanged.

### 2.3 `MachineService` (`unlit/modules/resources/application/services/machine_service.py`)

The constructor becomes `MachineService(reader: HostReader, governed: bool, temp_dir: str)`. `temp_dir` is the folder
whose file system is checked; the composition root passes `str(settings.temp_dir)`, which is already `$TMPDIR` else
`/tmp` (`unlit/bootstrap/settings.py:21,44`, matching D:235). This one-line change to `unlit/bootstrap/app.py:325` is
outside the card's file list but required: without it the service cannot know the temp folder. No default value for
`temp_dir`: a silent `/tmp` default would ignore `$TMPDIR`.

- **`facts() -> HostFacts`**: read on the first call only; every later call returns the same value, even when the
  files change (the existing test `test_the_facts_are_read_once` keeps holding). It reads
  `/sys/devices/system/cpu/online`, `/proc/meminfo`, the names of `/sys/block`, the file
  `/sys/block/<name>/queue/rotational` of each name, and `/proc/mounts`, and returns
  `read_facts(online, meminfo, rotational=is_rotational(...), temp_on_tmpfs=on_tmpfs(mounts, temp_dir))`.
- **`load() -> HostLoad`**: reads `/proc/loadavg`, `/proc/pressure/cpu`, `/proc/pressure/memory`,
  `/proc/pressure/io` and `/proc/meminfo` at **every** call and returns `read_load(...)`. Nothing is cached.
- **`view()`**: with the governor off, `{"mode": "off"}` and nothing is read (unchanged). Otherwise
  `{"mode": "adaptive", "facts": asdict(self.facts()), "pressure": asdict(self.load())}` (D:452-454). `pressure`
  carries the eight fields of `HostLoad`, `None` ones included, and not `readable`.
- An unreadable or missing file is never a refusal: it is an unknown fact or a `None` value (as in card 5.1).

The docstrings of `HostFacts` (already right), `read_facts`, `MachineService.view`, and the new `HostLoad`, `facts`,
`load`, `pressure`, `read_load`, `is_rotational` and `on_tmpfs` state the contract above and nothing else.

## 3. Tests

Every test runs real code; the only "edge" is the host folder, written by the test (P:28-30). No new `Fake*`, no new
test file. Rows use `pytest.param(..., id=...)` as the existing tables do.

### 3.1 Unit tier — `tests/modules/resources/application/logic/test_host_text.py`

Unit, because each function is a pure function of text: a table gives every input class cheaply, without the app.

`test_read_load` (table `loadavg, cpu, memory, io, meminfo -> HostLoad`):

| id | input | expected |
|---|---|---|
| `a full machine` | loadavg `"0.52 0.58 0.59 1/1234 5678\n"`; cpu `some avg10=31.00 …`; memory `some avg10=14.20 avg60=6.00 …` + `full avg10=1.10 …`; io `some avg10=3.00 …`; meminfo with `MemAvailable: 2263040 kB`, `SwapTotal: 8388608 kB`, `SwapFree: 7864320 kB` | `HostLoad(0.52, 31.0, 14.2, 6.0, 1.1, 3.0, 2210, 512)`, `readable` |
| `no pressure files falls back to loadavg and meminfo` | loadavg and meminfo as above, cpu/memory/io `None` | pressure fields `None`, `load1 0.52`, `2210`, `512`, `readable` |
| `nothing readable` | all `None` | all `None`, `readable` is `False` |
| `swap free above total is no swap used` | meminfo `SwapTotal: 1024 kB`, `SwapFree: 2048 kB` | `swap_used_mb == 0` |
| `no swap free line is unknown swap use` | meminfo with `SwapTotal` only | `swap_used_mb is None` |

The test asserts both the `HostLoad` value and `readable`.

`test_pressure` (table `text, line, window -> value`):

| id | expected |
|---|---|
| `some avg10` | `0.12` from the two-line sample of 2.2 |
| `full avg10` | `0.0` |
| `some avg60` | `0.4` |
| `a line with no avg10 is None` (`some avg60=0.40 avg300=1.05 total=1`) | `None` |
| `a missing line is None` (`full` asked of a text with only `some`) | `None` |
| `garbage is None` (`"some avg10=abc"`) | `None` |
| `a digit that is not decimal is None` (`"some avg10=²"`) | `None` |
| `nan is None` (`"some avg10=nan"`) | `None` |
| `none is None` (`text=None`) | `None` |

`test_read_load` also gets the row `garbage in loadavg is None` (loadavg `"x y z"`, the rest `None`: `load1 is None`).

`test_is_rotational` (table `flags -> bool`):

| id | flags | expected |
|---|---|---|
| `one spinning disk among SSDs` | `{"nvme0n1": "0\n", "sda": "1\n", "sdb": "0\n"}` | `True` |
| `only loop devices` | `{"loop0": "1\n", "loop1": "1\n"}` | `False` |
| `ram zram and sr are left out` | `{"ram0": "1", "zram0": "1", "sr0": "1", "nvme0n1": "0"}` | `False` |
| `an unreadable flag is not spinning` | `{"sda": None}` | `False` |
| `no disks` | `{}` | `False` |

`test_on_tmpfs` (table `mounts, folder -> bool`):

| id | mounts / folder | expected |
|---|---|---|
| `/tmp on tmpfs` | `/dev/nvme0n1p2 / ext4 …` + `tmpfs /tmp tmpfs …`; `/tmp` | `True` |
| `a longer mount wins` | `tmpfs /tmp tmpfs …` + `/dev/sdb1 /tmp/disk ext4 …`; `/tmp/disk/run` | `False` |
| `a sibling with the same prefix is not held` | `/ ext4` + `tmpfs /tmp tmpfs`; `/tmpfoo` | `False` |
| `the root holds a folder with no mount of its own` | `/ ext4` + `tmpfs /tmp tmpfs`; `/home/u/tmp` | `False` |
| `the last mount of a point wins` | `/dev/sda1 /tmp ext4` then `tmpfs /tmp tmpfs`; `/tmp` | `True` |
| `an escaped space in a mount point` | `tmpfs /mnt/my\040tmp tmpfs …`; `/mnt/my tmp/x` | `True` |
| `a trailing slash is the same folder` | `tmpfs /tmp tmpfs`; `/tmp/` | `True` |
| `no mounts file is not tmpfs` | `None`; `/tmp` | `False` |

`test_read_facts` gets one row `the storage and temp flags are carried`
(`read_facts("0-15", MEMINFO, rotational=True, temp_on_tmpfs=True) == HostFacts(16, 65536, 8192, True, True)`).
Its three existing rows stay as they are.

### 3.2 Use-case tier — `tests/modules/resources/application/test_show_resources.py`

Use case, because only the wired app proves that the service reads the right paths through the real
`FolderHostReader`, caches facts but not the load, and passes the temp folder from the composition root.
`wired_app()` builds `Settings` with `host_root=SANDBOX/"host"` and the default `temp_dir` `/tmp`
(`tests/fakes/edges.py:132-137`); the tests rely on that `/tmp` and do not edit `tests/fakes/edges.py`.

- The three existing adaptive-view tests (`a machine of sixteen cores and 64 GiB`,
  `no proc at all gives the unknown machine`, `test_an_unreadable_host_file_is_an_unknown_fact_and_no_refusal`)
  compare the whole view: their expected dicts gain `"pressure"` with the eight fields `None` (their `MACHINE` has no
  `loadavg`, no pressure files, no `MemAvailable`, no `SwapFree`). This states the new contract; no assertion is
  dropped, no test is renamed.
- New row of `test_show_resources`, id `a spinning disk and the temp folder on tmpfs`: files
  `sys/block/sda/queue/rotational: "1\n"`, `sys/block/loop0/queue/rotational: "0\n"`, `proc/mounts` with `/` on
  ext4 and `/tmp` on tmpfs, plus `MACHINE`; expects `facts` with `rotational: True, temp_on_tmpfs: True`.
- New test `test_the_pressure_is_read_at_each_call` (the row named by the card, P:481-482): write `MACHINE` plus
  `proc/loadavg`, `proc/pressure/cpu|memory|io` and a `MemAvailable` line; `show` once; rewrite `proc/loadavg` and
  `proc/pressure/memory` with other values and `proc/meminfo` with another `MemTotal`; `show` again. The second
  view's `pressure` has the new values; its `facts` equal the first view's (facts are read once).

No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes. No test reads the wall clock.

### 3.3 Expected first failure

After writing the unit tests and before any implementation:
`ImportError: cannot import name 'read_load'` (P:484).

## 4. Constraints inherited

- At most about 300 changed lines of code and tests; green on its own (P:22, `CLAUDE.md` "Cutting cards").
- Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` green before the commit — the
  suite run by the run's verify step, not by implement or review (section 0, P:23-24).
- Before creating or moving a file: `uv run xarch where <path>` (P:25). This card creates no file.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; each touched docstring updated
  (P:27).
- No new `Fake*`; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` not edited (P:28-30).
- `tests/scenario/` untouched; no workflow digest change; `SCHEMA_VERSION` stays 1 (P:31).
- Temporary files only via `tmp_path`, `tempfile` or the sandbox of `tests/fakes/edges.py` (P:32).
- Commit message: `feat(resources): the live load, with a fallback when there is no pressure file` (P:486).

## 5. Out of scope

- The ring file `samples.ring`, its record and its lock (D:270-275): Task 5.3 and after.
- The law that turns a sample into a limit, the thresholds of D:304-315, and the `no load reading` reason: later
  cards of story 6. This card only provides `HostLoad.readable` for it.
- `auto` ceilings from `rotational` / `temp_on_tmpfs` (D:237-239) and the machine file and profile settings
  (D:201-250): later cards.
- `unlit status` showing the `resources` envelope (D:444-460): story 7. This card changes only the `ShowResources`
  view.
- Slots, the `agents_running` / `gates_running` counts (D:263): story 7.
- Resolving symlinks of the temp folder or reading `/proc/self/mountinfo`: the spec says `/proc/mounts` (D:235).
- Any change to `Settings` or `tests/fakes/edges.py`.

## 6. Review focus (inputs the tests above pin)

1. A container with no `/proc/pressure`: `load1` and `MemAvailable` still read (row
   `no pressure files falls back to loadavg and meminfo`).
2. A temp folder under a bind mount below a tmpfs (`/tmp/disk`): the longest mount point decides
   (`a longer mount wins`), and `/tmpfoo` is not under `/tmp`.
3. A PSI or loadavg value Python's `float()` would accept but is not a plain number (`nan`, `²`): `None`, not a
   number.
4. A machine whose only "spinning" devices are loop, ram, zram or optical: not rotational.
5. Facts cached, load not: the second `show` sees new pressure but the old facts.

---

# 5.2 resources: the live load, the storage and the temp folder — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**STEP LIMIT (repeated from line 1):** never run the whole suite or whole folders in implement or review; run only
the named tests, ruff and xarch; the verify step runs the gate. Where this plan or a methodology says "run the
tests", it means only these commands:

```
uv run pytest -q tests/modules/resources/application/logic/test_host_text.py
uv run pytest -q tests/modules/resources/application/test_show_resources.py
uv run pytest -q tests/modules/resources/adapters/test_folder_host_reader.py
uv run ruff check
uv run xarch check --strict
```

**Goal:** The resources module reads the live load of the machine (`load1`, PSI averages, `MemAvailable`, swap in
use) at every call, and learns once per process whether the storage spins and whether the temp folder is on tmpfs.

**Architecture:** Pure text parsers in `application/logic/host_text.py` (`pressure`, `read_load`, `is_rotational`,
`on_tmpfs`, and `read_facts` with two keyword-only flags) build the domain values `HostFacts` and the new `HostLoad`
in `domain/host.py`. `MachineService` reads every host file through the existing `HostReader` port: facts cached on
the first call, the load read fresh at every call; `view()` adds a `"pressure"` key. The composition root passes the
temp folder to the service.

**Tech Stack:** Python 3, stdlib only (`dataclasses`, `re`, `pathlib.PurePosixPath`, `collections.abc.Mapping`),
pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/5-2-resources-the-live-a96f10f1.md` (prepended above, from "# 5.2 resources: the
live load, the storage and the temp folder — design spec" to the `---` line).

## Global Constraints

- At most about 300 changed lines of code and tests; green on its own.
- Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` green before the commit — the
  suite is run by the run's verify step, not by implement or review.
- Before creating or moving a file: `uv run xarch where <path>`. This card creates no file.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only; each touched
  docstring updated.
- No new `Fake*`; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` not edited; no new test file.
- `tests/scenario/` untouched; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only via `tmp_path`, `tempfile` or the sandbox of `tests/fakes/edges.py`; never write `/tmp` by
  name (`/tmp` in this card is only the default value of `Settings.temp_dir` and a path inside the fake
  `proc/mounts` text).
- Do not edit `Settings` or `tests/fakes/edges.py`. No test renamed or removed. No test reads the wall clock.
- Rows use `pytest.param(..., id=...)`. Ruff line length is 140.
- Commit message: `feat(resources): the live load, with a fallback when there is no pressure file`.

## Review Focus

The spec's section 6 lists five inputs its tables pin. These five more are implied by the spec's rules but not by
its tables; each gets a row in Task 1 (Step 1 or Step 6):

1. A PSI token whose key only starts with the window (`avg100=` when `avg10` is asked): must not match — row
   `a longer key is not the window` in `test_pressure`.
2. A PSI value with a sign, an exponent or a bare leading dot (`-1.00`, `1e3`, `.5`), all accepted by `float()`:
   must be `None` — rows `a sign is None`, `an exponent is None`, `a leading dot is None` in `test_pressure`.
3. A relative temp folder, or a `/proc/mounts` line with fewer than three words: not tmpfs, never a crash — rows
   `a relative folder is not tmpfs` and `a short line is skipped` in `test_on_tmpfs`.
4. A mount point with an escaped backslash (`\134`): decoded like the space — row
   `an escaped backslash in a mount point` in `test_on_tmpfs`.
5. An old kernel's `/proc/meminfo` with no `MemAvailable` line but swap lines: `mem_available_mb` is `None` while
   `swap_used_mb` is still read — row `no mem available line is unknown available memory` in `test_read_load`.

---

### Task 1: the live load, the storage flag and the temp folder flag

**Files:**
- Modify: `unlit/modules/resources/domain/host.py` (append `HostLoad` after `HostFacts`, line 13)
- Modify: `unlit/modules/resources/application/logic/host_text.py` (whole file, 53 lines today)
- Modify: `unlit/modules/resources/application/services/machine_service.py` (whole file, 24 lines today)
- Modify: `unlit/bootstrap/app.py:325` (one line, `_resources`)
- Test: `tests/modules/resources/application/logic/test_host_text.py` (whole file, 45 lines today)
- Test: `tests/modules/resources/application/test_show_resources.py` (whole file, 48 lines today)

**Interfaces:**
- Consumes (existing, unchanged):
  - `HostReader.read(path: str) -> str | None` and `HostReader.names(folder: str) -> tuple[str, ...]`
    (`unlit/modules/resources/application/ports/host_reader.py`), implemented by `FolderHostReader`, which reads
    `host_root / path.lstrip("/")`.
  - `read_memory(meminfo: str | None) -> dict[str, int]` and `read_cores` in `host_text.py`.
  - `HostFacts(cores: int, ram_mb: int, swap_mb: int, rotational: bool = False, temp_on_tmpfs: bool = False)`.
  - `Settings.temp_dir: Path` (default `Path("/tmp")`), `Settings.resources: bool`, `Settings.host_root: Path`.
  - Test helpers: `HOST: Path` and `write_host(root: Path, files: Mapping[str, str]) -> None` from
    `tests/modules/resources/application/host_files.py`; `controller(*, governed: bool = False) -> ResourcesController`
    from `tests/modules/resources/application/wired.py`; the autouse `fresh_sandbox()` fixture in that folder's
    `conftest.py`. `ResourcesShown.view: dict[str, object]`.
- Produces (later cards rely on these exact names):
  - `HostLoad(load1: float | None, cpu_some10: float | None, mem_some10: float | None, mem_some60: float | None,
    mem_full10: float | None, io_some10: float | None, mem_available_mb: int | None, swap_used_mb: int | None)`,
    frozen, with property `readable -> bool`.
  - `pressure(text: str | None, line: str, window: str) -> float | None`
  - `read_load(loadavg: str | None, cpu: str | None, memory: str | None, io: str | None, meminfo: str | None) -> HostLoad`
  - `is_rotational(flags: Mapping[str, str | None]) -> bool`
  - `on_tmpfs(mounts: str | None, folder: str) -> bool`
  - `read_facts(online: str | None, meminfo: str | None, *, rotational: bool = False, temp_on_tmpfs: bool = False) -> HostFacts`
  - `MachineService(reader: HostReader, governed: bool, temp_dir: str)` with `facts() -> HostFacts`,
    `load() -> HostLoad`, `view() -> dict[str, object]`.

- [ ] **Step 1: Write the failing unit tests**

Replace the whole of `tests/modules/resources/application/logic/test_host_text.py` with the text below. The three
existing tables (`test_read_cores`, `test_read_memory`, `test_read_facts`) keep every row they had; `test_read_facts`
gains one row and now passes the two flags as keywords through a `flags` column; four new tables follow.

```python
import pytest

from unlit.modules.resources.application.logic.host_text import (
    is_rotational,
    on_tmpfs,
    pressure,
    read_cores,
    read_facts,
    read_load,
    read_memory,
)
from unlit.modules.resources.domain.host import HostFacts, HostLoad

MEMINFO = "MemTotal:       67108864 kB\nMemFree:        1024 kB\nSwapTotal:       8388608 kB\n"

LOADAVG = "0.52 0.58 0.59 1/1234 5678\n"
CPU = "some avg10=31.00 avg60=20.00 avg300=10.00 total=1\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"
MEMORY = "some avg10=14.20 avg60=6.00 avg300=2.00 total=1\nfull avg10=1.10 avg60=0.50 avg300=0.10 total=1\n"
IO = "some avg10=3.00 avg60=2.00 avg300=1.00 total=1\nfull avg10=1.00 avg60=0.50 avg300=0.20 total=1\n"
LIVE_MEMINFO = (
    "MemTotal:       67108864 kB\nMemAvailable:    2263040 kB\nSwapTotal:       8388608 kB\nSwapFree:        7864320 kB\n"
)
PSI = "some avg10=0.12 avg60=0.40 avg300=1.05 total=123456\nfull avg10=0.00 avg60=0.01 avg300=0.02 total=789\n"
ROOT_AND_TMP = "/dev/nvme0n1p2 / ext4 rw,relatime 0 0\ntmpfs /tmp tmpfs rw,nosuid,nodev 0 0\n"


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
    pytest.param("²", 4, id="a digit that is not decimal is the unknown machine"),
])
def test_read_cores(online, cores):
    assert read_cores(online) == cores


@pytest.mark.parametrize("meminfo, memory", [
    pytest.param(MEMINFO, {"MemTotal": 67108864, "MemFree": 1024, "SwapTotal": 8388608}, id="the keys in kB"),
    pytest.param("HugePages_Total:       0\n", {"HugePages_Total": 0}, id="a line with no unit is kept"),
    pytest.param("MemTotal: 1024 kB\nnot a line\nCached: many kB\nBuffers: 1 2 3\n", {"MemTotal": 1024},
                 id="a malformed line is skipped"),
    pytest.param("MemTotal: 1024 kB\nSquare: ² kB\n", {"MemTotal": 1024}, id="a digit that is not decimal is skipped"),
    pytest.param(None, {}, id="none is empty"),
    pytest.param("", {}, id="empty is empty"),
])
def test_read_memory(meminfo, memory):
    assert read_memory(meminfo) == memory


@pytest.mark.parametrize("online, meminfo, flags, facts", [
    pytest.param("0-15", MEMINFO, {}, HostFacts(16, 65536, 8192), id="sixteen cores and 64 GiB"),
    pytest.param(None, None, {}, HostFacts(4, 8192, 0), id="no files is the unknown machine"),
    pytest.param("0-7", "MemTotal: 16777216 kB\n", {}, HostFacts(8, 16384, 0), id="no swap line is no swap"),
    pytest.param("0-15", MEMINFO, {"rotational": True, "temp_on_tmpfs": True}, HostFacts(16, 65536, 8192, True, True),
                 id="the storage and temp flags are carried"),
])
def test_read_facts(online, meminfo, flags, facts):
    assert read_facts(online, meminfo, **flags) == facts


@pytest.mark.parametrize("loadavg, cpu, memory, io, meminfo, load, readable", [
    pytest.param(LOADAVG, CPU, MEMORY, IO, LIVE_MEMINFO, HostLoad(0.52, 31.0, 14.2, 6.0, 1.1, 3.0, 2210, 512), True,
                 id="a full machine"),
    pytest.param(LOADAVG, None, None, None, LIVE_MEMINFO, HostLoad(0.52, None, None, None, None, None, 2210, 512), True,
                 id="no pressure files falls back to loadavg and meminfo"),
    pytest.param(None, None, None, None, None, HostLoad(None, None, None, None, None, None, None, None), False,
                 id="nothing readable"),
    pytest.param(None, None, None, None, "SwapTotal: 1024 kB\nSwapFree: 2048 kB\n",
                 HostLoad(None, None, None, None, None, None, None, 0), True, id="swap free above total is no swap used"),
    pytest.param(None, None, None, None, "MemAvailable: 2263040 kB\nSwapTotal: 8388608 kB\n",
                 HostLoad(None, None, None, None, None, None, 2210, None), True, id="no swap free line is unknown swap use"),
    pytest.param(None, None, None, None, "SwapTotal: 8388608 kB\nSwapFree: 7864320 kB\n",
                 HostLoad(None, None, None, None, None, None, None, 512), True,
                 id="no mem available line is unknown available memory"),
    pytest.param("x y z", None, None, None, None, HostLoad(None, None, None, None, None, None, None, None), False,
                 id="garbage in loadavg is None"),
])
def test_read_load(loadavg, cpu, memory, io, meminfo, load, readable):
    result = read_load(loadavg, cpu, memory, io, meminfo)

    assert result == load
    assert result.readable is readable


@pytest.mark.parametrize("text, line, window, value", [
    pytest.param(PSI, "some", "avg10", 0.12, id="some avg10"),
    pytest.param(PSI, "full", "avg10", 0.0, id="full avg10"),
    pytest.param(PSI, "some", "avg60", 0.4, id="some avg60"),
    pytest.param("some avg60=0.40 avg300=1.05 total=1\n", "some", "avg10", None, id="a line with no avg10 is None"),
    pytest.param("some avg10=0.12 avg60=0.40 avg300=1.05 total=1\n", "full", "avg10", None, id="a missing line is None"),
    pytest.param("some avg10=abc", "some", "avg10", None, id="garbage is None"),
    pytest.param("some avg10=²", "some", "avg10", None, id="a digit that is not decimal is None"),
    pytest.param("some avg10=nan", "some", "avg10", None, id="nan is None"),
    pytest.param(None, "some", "avg10", None, id="none is None"),
    pytest.param("some avg100=1.00 avg60=0.40\n", "some", "avg10", None, id="a longer key is not the window"),
    pytest.param("some avg10=-1.00\n", "some", "avg10", None, id="a sign is None"),
    pytest.param("some avg10=1e3\n", "some", "avg10", None, id="an exponent is None"),
    pytest.param("some avg10=.5\n", "some", "avg10", None, id="a leading dot is None"),
])
def test_pressure(text, line, window, value):
    assert pressure(text, line, window) == value


@pytest.mark.parametrize("flags, rotational", [
    pytest.param({"nvme0n1": "0\n", "sda": "1\n", "sdb": "0\n"}, True, id="one spinning disk among SSDs"),
    pytest.param({"loop0": "1\n", "loop1": "1\n"}, False, id="only loop devices"),
    pytest.param({"ram0": "1", "zram0": "1", "sr0": "1", "nvme0n1": "0"}, False, id="ram zram and sr are left out"),
    pytest.param({"sda": None}, False, id="an unreadable flag is not spinning"),
    pytest.param({}, False, id="no disks"),
])
def test_is_rotational(flags, rotational):
    assert is_rotational(flags) is rotational


@pytest.mark.parametrize("mounts, folder, tmpfs", [
    pytest.param(ROOT_AND_TMP, "/tmp", True, id="/tmp on tmpfs"),
    pytest.param("tmpfs /tmp tmpfs rw 0 0\n/dev/sdb1 /tmp/disk ext4 rw 0 0\n", "/tmp/disk/run", False, id="a longer mount wins"),
    pytest.param(ROOT_AND_TMP, "/tmpfoo", False, id="a sibling with the same prefix is not held"),
    pytest.param(ROOT_AND_TMP, "/home/u/tmp", False, id="the root holds a folder with no mount of its own"),
    pytest.param("/dev/sda1 /tmp ext4 rw 0 0\ntmpfs /tmp tmpfs rw 0 0\n", "/tmp", True, id="the last mount of a point wins"),
    pytest.param("tmpfs /mnt/my\\040tmp tmpfs rw 0 0\n", "/mnt/my tmp/x", True, id="an escaped space in a mount point"),
    pytest.param("tmpfs /mnt/a\\134b tmpfs rw 0 0\n", "/mnt/a\\b", True, id="an escaped backslash in a mount point"),
    pytest.param("tmpfs /tmp tmpfs rw 0 0\n", "/tmp/", True, id="a trailing slash is the same folder"),
    pytest.param(None, "/tmp", False, id="no mounts file is not tmpfs"),
    pytest.param("tmpfs / tmpfs rw 0 0\n", "tmp", False, id="a relative folder is not tmpfs"),
    pytest.param("tmpfs /tmp\n/dev/sda1 / ext4 rw 0 0\n", "/tmp", False, id="a short line is skipped"),
])
def test_on_tmpfs(mounts, folder, tmpfs):
    assert on_tmpfs(mounts, folder) is tmpfs
```

Notes for the engineer:
- `"\\040"` in a Python string is the four characters `\040`, exactly what the kernel writes in `/proc/mounts` for a
  space. Do not write `"\040"` (that is already a space and the test would prove nothing).
- `HostLoad(0.52, 31.0, 14.2, 6.0, 1.1, 3.0, 2210, 512)`: `2263040 // 1024 == 2210`;
  `(8388608 - 7864320) // 1024 == 512`. Float equality holds because `float("14.20") == 14.2` exactly as Python
  parses both literals the same way.
- In `a short line is skipped`, `tmpfs /tmp` has two words and is dropped, so `/tmp` is held only by `/` on ext4.

- [ ] **Step 2: Run the unit tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_host_text.py`
Expected: collection error, `ImportError: cannot import name 'is_rotational'` (or `read_load` / `HostLoad` — the
first missing name of the import line; the spec's §3.3 names `read_load`, any of the new names is the same failure:
the new functions do not exist yet).

- [ ] **Step 3: Add `HostLoad` to the domain**

Append to `unlit/modules/resources/domain/host.py` (after `HostFacts`), and change its first line to
`from dataclasses import astuple, dataclass`. The whole file becomes:

```python
from dataclasses import astuple, dataclass


@dataclass(frozen=True)
class HostFacts:
    """What the machine is: its CPUs, its memory and its swap in MiB, whether its storage spins and whether the temp
    folder is in memory."""

    cores: int
    ram_mb: int
    swap_mb: int
    rotational: bool = False
    temp_on_tmpfs: bool = False


@dataclass(frozen=True)
class HostLoad:
    """How loaded the machine is at one moment, each value `None` when it cannot be read: the one-minute load
    average, the PSI `some avg10` of CPU, memory and IO, the memory `some avg60` and `full avg10`, the available
    memory in MiB and the swap in use in MiB (never below 0)."""

    load1: float | None
    cpu_some10: float | None
    mem_some10: float | None
    mem_some60: float | None
    mem_full10: float | None
    io_some10: float | None
    mem_available_mb: int | None
    swap_used_mb: int | None

    @property
    def readable(self) -> bool:
        """`True` exactly when at least one value is not `None`."""
        return any(value is not None for value in astuple(self))
```

- [ ] **Step 4: Add the parsers to `host_text.py`**

Replace the whole of `unlit/modules/resources/application/logic/host_text.py` with:

```python
import re
from collections.abc import Mapping
from pathlib import PurePosixPath

from unlit.modules.resources.domain.host import HostFacts, HostLoad

UNKNOWN_CORES = 4
"""The CPUs of a machine whose CPU list cannot be read."""

UNKNOWN_RAM_MB = 8192
"""The memory in MiB of a machine whose `MemTotal` cannot be read."""

NOT_STORAGE = ("loop", "ram", "zram", "sr")
"""The prefixes of the `/sys/block` names that are not storage: loop, RAM, compressed RAM and optical devices."""

_ESCAPE = re.compile(r"\\([0-7]{3})")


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
        if colon and key and 1 <= len(words) <= 2 and words[0].isdecimal() and words[1:] in ([], ["kB"]):
            values[key] = int(words[0])
    return values


def read_facts(online: str | None, meminfo: str | None, *, rotational: bool = False, temp_on_tmpfs: bool = False) -> HostFacts:
    """The facts of the machine from its CPU list and its `/proc/meminfo` text: `read_cores(online)` CPUs, `MemTotal`
    in MiB (`UNKNOWN_RAM_MB` without it), `SwapTotal` in MiB (0 without it), and `rotational` and `temp_on_tmpfs` as
    given."""
    memory = read_memory(meminfo)
    ram = memory.get("MemTotal")
    return HostFacts(
        cores=read_cores(online),
        ram_mb=UNKNOWN_RAM_MB if ram is None else ram // 1024,
        swap_mb=memory.get("SwapTotal", 0) // 1024,
        rotational=rotational,
        temp_on_tmpfs=temp_on_tmpfs,
    )


def pressure(text: str | None, line: str, window: str) -> float | None:
    """The value of the token `<window>=<number>` on the first line of the PSI text `text` whose first word is
    `line`, such as `pressure(text, "some", "avg10")`; `None` when `text` is `None` or empty, no line starts with
    `line`, that line has no token whose key is exactly `window`, or the value is not ASCII digits with an optional
    single `.` followed by ASCII digits."""
    for row in (text or "").splitlines():
        words = row.split()
        if words and words[0] == line:
            for word in words[1:]:
                key, equals, value = word.partition("=")
                if equals and key == window:
                    return _number(value)
            return None
    return None


def read_load(loadavg: str | None, cpu: str | None, memory: str | None, io: str | None, meminfo: str | None) -> HostLoad:
    """The load of the machine from the texts of `/proc/loadavg`, `/proc/pressure/cpu`, `/proc/pressure/memory`,
    `/proc/pressure/io` and `/proc/meminfo`, each possibly `None`: `load1` is the first word of `loadavg` when it is a
    number; the PSI values are `pressure(...)` of their file; `mem_available_mb` is `MemAvailable // 1024`;
    `swap_used_mb` is `(SwapTotal - SwapFree) // 1024`, never below 0, and needs both lines. Any value that cannot be
    read is `None`; the others are read all the same."""
    words = (loadavg or "").split()
    values = read_memory(meminfo)
    available = values.get("MemAvailable")
    total, free = values.get("SwapTotal"), values.get("SwapFree")
    return HostLoad(
        load1=_number(words[0]) if words else None,
        cpu_some10=pressure(cpu, "some", "avg10"),
        mem_some10=pressure(memory, "some", "avg10"),
        mem_some60=pressure(memory, "some", "avg60"),
        mem_full10=pressure(memory, "full", "avg10"),
        io_some10=pressure(io, "some", "avg10"),
        mem_available_mb=None if available is None else available // 1024,
        swap_used_mb=None if total is None or free is None else max(total - free, 0) // 1024,
    )


def is_rotational(flags: Mapping[str, str | None]) -> bool:
    """`True` exactly when some disk of `flags` (`/sys/block` name to the text of its `queue/rotational`, `None` when
    unreadable) whose name starts with none of `NOT_STORAGE` has the text `"1"`, white space around it ignored."""
    return any(not name.startswith(NOT_STORAGE) and (text or "").strip() == "1" for name, text in flags.items())


def on_tmpfs(mounts: str | None, folder: str) -> bool:
    """`True` exactly when the deepest mount point of the `/proc/mounts` text `mounts` that holds the absolute path
    `folder` (by whole path components, a trailing `/` ignored) has the file system type `tmpfs`. Octal escapes in a
    mount point (`\\040` for a space) are decoded; of several lines with one mount point the last counts; a line of
    fewer than three words is skipped. `False` when `mounts` is `None` or empty, `folder` is relative, or no mount
    point holds it."""
    types: dict[PurePosixPath, str] = {}
    for line in (mounts or "").splitlines():
        words = line.split()
        if len(words) >= 3:
            types[PurePosixPath(_unescape(words[1]))] = words[2]
    path = PurePosixPath(folder)
    if not path.is_absolute():
        return False
    holder = next((point for point in (path, *path.parents) if point in types), None)
    return holder is not None and types[holder] == "tmpfs"


def _number(word: str) -> float | None:
    whole, dot, fraction = word.partition(".")
    if whole.isascii() and whole.isdecimal() and (not dot or (fraction.isascii() and fraction.isdecimal())):
        return float(word)
    return None


def _unescape(word: str) -> str:
    return _ESCAPE.sub(lambda match: chr(int(match.group(1), 8)), word)


def _span(part: str) -> int:
    first, dash, last = part.partition("-")
    if not first.isdecimal() or (dash and not last.isdecimal()):
        raise ValueError(part)
    count = int(last) - int(first) + 1 if dash else 1
    if count < 1:
        raise ValueError(part)
    return count
```

Why each guard (do not simplify them away):
- `_number` refuses what `float()` would accept but is not a plain number: `nan`, `inf`, `-1.00`, `1e3`, `.5`, `5.`,
  `²`, `١`. `str.isdecimal()` alone is `True` for `"١"` (Arabic-Indic one), so `isascii()` is checked too; `"".isdecimal()`
  is `False`, which refuses a leading or trailing `.`.
- `(path, *path.parents)` runs from `folder` up to `/`, deepest first, so the first mount point found is the longest.
  `PurePosixPath("/tmp/") == PurePosixPath("/tmp")`, which is why a trailing slash does not matter, and `/tmpfoo`'s
  parents are only `/`, which is why `/tmp` does not hold it.
- A dict keeps the last value assigned to a key, which is "the last mount of a point wins".

- [ ] **Step 5: Run the unit tests to verify they pass**

Run: `uv run pytest -q tests/modules/resources/application/logic/test_host_text.py`
Expected: all pass (11 + 6 + 4 + 7 + 13 + 5 + 11 = 57 passed).

- [ ] **Step 6: Write the failing use-case tests**

Replace the whole of `tests/modules/resources/application/test_show_resources.py` with the text below. The three
adaptive-view expectations gain `"pressure": UNREAD_LOAD` (the eight load fields, all `None`: `MACHINE` has no
`loadavg`, no pressure files, no `MemAvailable` and no `SwapFree`). No test is renamed or removed; one row and one
test are added.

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


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"governed": False, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "off"}),
                 id="the governor off shows only the mode"),
    pytest.param({"governed": True, "files": MACHINE}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD}),
                 id="a machine of sixteen cores and 64 GiB"),
    pytest.param({"governed": True, "files": {}}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD}),
                 id="no proc at all gives the unknown machine"),
    pytest.param({"governed": True, "files": SPINNING_AND_TMPFS}, ShowResources(), ResourcesShown({"mode": "adaptive", "facts": {
        "cores": 16, "ram_mb": 65536, "swap_mb": 8192, "rotational": True, "temp_on_tmpfs": True}, "pressure": UNREAD_LOAD}),
                 id="a spinning disk and the temp folder on tmpfs"),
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
        "cores": 4, "ram_mb": 8192, "swap_mb": 0, "rotational": False, "temp_on_tmpfs": False}, "pressure": UNREAD_LOAD})
```

Notes for the engineer:
- `wired_app()` builds `Settings` with the default `temp_dir` `Path("/tmp")`; `proc/mounts` is a file under the
  sandbox's host root, so `"/tmp"` here is only text the parser compares against. Nothing writes to the real `/tmp`.
  Do not edit `tests/fakes/edges.py`.
- `BUSIER`'s `MemTotal` differs from `LOADED`'s, so `second["facts"] == first["facts"]` fails if the facts were read
  again (`ram_mb` would be 1024). Its `SwapFree == SwapTotal`, so `swap_used_mb` is `0`. `proc/pressure/cpu` and
  `proc/pressure/io` are left as `LOADED` wrote them, so their values stay `31.0` and `3.0`.
- If a line passes 140 characters after your editor's formatting, break it inside the brackets; `uv run ruff check`
  is the judge.

- [ ] **Step 7: Run the use-case tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/application/test_show_resources.py`
Expected: FAIL — the four adaptive expectations and `test_the_pressure_is_read_at_each_call` fail because the view
has no `"pressure"` key (`KeyError: 'pressure'` in the new test, a dict mismatch in the others) and the spinning row
shows `rotational: False`. `the governor off shows only the mode` and `test_the_facts_are_read_once` pass.

- [ ] **Step 8: Teach `MachineService` the facts and the load**

Replace the whole of `unlit/modules/resources/application/services/machine_service.py` with:

```python
from dataclasses import asdict

from unlit.modules.resources.application.logic.host_text import is_rotational, on_tmpfs, read_facts, read_load
from unlit.modules.resources.application.ports.host_reader import HostReader
from unlit.modules.resources.domain.host import HostFacts, HostLoad

CPU_LIST = "/sys/devices/system/cpu/online"
MEMINFO = "/proc/meminfo"
BLOCK = "/sys/block"
MOUNTS = "/proc/mounts"
LOADAVG = "/proc/loadavg"
PRESSURE = "/proc/pressure"


class MachineService:
    def __init__(self, reader: HostReader, governed: bool, temp_dir: str) -> None:
        self._reader = reader
        self._governed = governed
        self._temp_dir = temp_dir
        self._facts: HostFacts | None = None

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
        `{"mode": "adaptive", "facts": {...}, "pressure": {...}}` with the fields of `facts()` and of `load()`."""
        if not self._governed:
            return {"mode": "off"}
        return {"mode": "adaptive", "facts": asdict(self.facts()), "pressure": asdict(self.load())}
```

- [ ] **Step 9: Pass the temp folder from the composition root**

In `unlit/bootstrap/app.py`, line 325, inside `_resources`, change

```python
    return ports, ResourcesController(MachineService(ports.reader, settings.resources))
```

to

```python
    return ports, ResourcesController(MachineService(ports.reader, settings.resources, str(settings.temp_dir)))
```

This is the only `MachineService(...)` call in the code base (`grep -rn "MachineService(" unlit tests` shows it).

- [ ] **Step 10: Run the named tests, ruff and xarch**

Run, one after the other:

```
uv run pytest -q tests/modules/resources/application/logic/test_host_text.py
uv run pytest -q tests/modules/resources/application/test_show_resources.py
uv run pytest -q tests/modules/resources/adapters/test_folder_host_reader.py
uv run ruff check
uv run xarch check --strict
```

Expected: 57 passed; 7 passed; the adapter tests pass unchanged; ruff `All checks passed!`; xarch clean. If xarch
reports `no-comments`, a `#` comment slipped in: remove it. If it reports anything about a docstring or a file
placement, fix the code, never the guard or `architecture/unlit/unlit.yaml`. Do **not** run `uv run pytest -q -n 4`
or any folder: the verify step runs the gate.

Check the size: `git diff --stat` should show about 290 insertions and 27 deletions over the six files.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/resources/domain/host.py \
        unlit/modules/resources/application/logic/host_text.py \
        unlit/modules/resources/application/services/machine_service.py \
        unlit/bootstrap/app.py \
        tests/modules/resources/application/logic/test_host_text.py \
        tests/modules/resources/application/test_show_resources.py
git commit -m "feat(resources): the live load, with a fallback when there is no pressure file"
```

If the hooks of this run require a `Plan-Hash` trailer on hand commits, add the trailer the run's brief names.
<!-- task-pipeline: validated -->
