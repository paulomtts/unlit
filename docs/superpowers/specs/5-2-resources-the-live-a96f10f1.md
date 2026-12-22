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
