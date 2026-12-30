# 1.3 resources: who is ahead in the line — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A claim can count the live tickets of its class ahead of it: a new method `ahead(kind, ticket)` on the port `SlotLine` and on its adapter `FlockSlotLine`; a dead ticket met by the count is not counted and its file is removed. Nothing calls `ahead` yet.

**Architecture:** `FlockSlotLine.ahead` lists `<folder>/<kind>/` under the instance's `threading.Lock`, keeps the names that fully match `_TICKET_NAME` and whose number is below `ticket` (all for `None`), counts the ones this instance holds without a probe, and probes every other one through a fresh `os.open(path, os.O_RDONLY | os.O_CLOEXEC)` descriptor with `FlockFiles.try_lock`: not obtained is alive (counted), obtained is dead (not counted, `os.unlink` with every `OSError` ignored). The probe's descriptor is always closed through the module's `_close`. Listing, open and probe failures become `SlotLineUnavailable(str(error))`.

**Tech Stack:** Python 3.13, pytest (+ xdist), ruff (line length 140), xarch.

**Spec:** `docs/superpowers/specs/1-3-resources-who-is-f8487948.md` (copied in full below, under `## The spec`, before the tasks).

## Global Constraints

- Files: exactly the three of the card: `unlit/modules/resources/application/ports/slot_line.py` (modify), `unlit/modules/resources/adapters/flock_slot_line.py` (modify), `tests/modules/resources/adapters/test_flock_slot_line.py` (modify: append tests, edit none of the existing ones).
- At most about 300 changed lines (specs and plans not counted); this plan comes to about 200 (checked by applying it once: 26 passed, ruff and `xarch check --strict` clean).
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only (no history, no implementation story, no comparison with `am`).
- Step commands only: `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py`, `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite or a whole folder in a step; the verify step runs the gate.
- Tests: `tmp_path` only; the real `FlockFiles`; no fakes, nothing added to `tests/fakes/`; no sleeps, no wall clock; no `TMPDIR` changes; no `chmod`.
- Must not change: `take`, `drop`, `_next`, `_close`, `_TICKET_NAME` in `flock_slot_line.py`; `FlockFiles` (`unlit/infra/file_lock.py`); `SlotLineUnavailable` (`unlit/modules/resources/domain/errors.py`); `flock_slot_files.py`; `unlit/bootstrap/`; `pyproject.toml`; `uv.lock`; any existing test.
- Nothing stored changes: no `runs.db` change, no new event kind, command, option or exit code.
- Not in this card: the at-fork hook, real child processes (card 1.4); `LineService`, the places, wiring in `unlit/bootstrap/` (card 1.5).
- If `xarch check --strict` (for example `no-duplicates`) asks for a change to `_next` or any other file outside the three, stop and report it instead of making it.
- Stop if `test_a_dead_ticket_that_cannot_be_removed_is_not_counted` cannot be built on this kernel (`os.unlink` removes the folder `1.lock`, or the folder cannot be opened or locked): report it, do not use `chmod`.

## Review Focus

1. **The probe raises an `OSError` other than "held"**: `ahead` raises `SlotLineUnavailable(str(error))` and the probe's descriptor is closed, so many asks leak nothing. Task 1 pins it with `test_a_probe_that_fails_raises_and_leaves_no_descriptor_open` (counts `/proc/self/fd` before and after).
2. **A file vanishes between the listing and the open** (another process removed it under the folder rule, or a person by hand): skipped, not counted, no error. The `except FileNotFoundError: return False` branch of `_alive` covers it; no test can reach it without patching `os`, which this card does not do, so the reviewer checks the branch by reading.
3. **Names that are not tickets** (`0.lock`, `07.lock`, `gate.lock`, `x.lock`, `5.lock.tmp`) in the folder: never opened, never removed, never counted. Task 1 pins it with `test_names_that_are_not_tickets_are_never_counted_or_removed`.
4. **`ahead` for a ticket this instance holds while it holds lower ones**: its own tickets are counted with no probe, so they are never mistaken for dead and never removed. Task 1 pins it with `test_a_ticket_of_this_instance_ahead_is_counted` (both files still held after the counts).
5. **Calls in a row over a dead file that cannot be removed**: found dead and not counted every time, nothing raised, nothing accumulates. Task 1 pins it with `test_a_dead_ticket_that_cannot_be_removed_is_not_counted` (two counts in a row).

---

## The spec

The spec `docs/superpowers/specs/1-3-resources-who-is-f8487948.md`, copied in full; its headings are one level lower here.

## 1.3 resources: who is ahead in the line — design spec

Card `f8487948` (plan card 3 of the slot line, Plan-Key `slot-line/ahead`), blocked by card 1.2 (`0358604a`, merged
on this branch as `06855ae8` and `9ab0b45d`).

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
(read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Line numbers below
are lines of that file. Parent plan: `docs/superpowers/plans/2026-12-29-slot-line.md`, section `## Card 3:` on the
same branch. Where this spec, the card, the plan and the design differ, the card is right.

### 1. Goal

A claim can count the live tickets of its class ahead of it. A ticket is alive while a descriptor holds its `flock`;
a dead ticket met by the count is not counted and its file is removed. This card adds `ahead` to the port `SlotLine`
and to its adapter `FlockSlotLine`. Nothing calls `ahead` yet: no running behaviour of `unlit` changes.

### 2. Inherited constraints

| Source | Constraint |
|---|---|
| design L5, L31 | A dead waiter costs nothing: its place is not counted from the next ask on. |
| design L9, L35 | Both classes, `agent` and `gate`, each with its own line: `ahead` of one class never looks at the other's folder. |
| design 4.1, L124-129 | On disk: `<folder>/<class>/<n>.lock`; `<folder>` is the adapter's parameter (the real path is wired in 1.5). |
| design 4.1, L131-136 | A ticket is alive while a descriptor holds its lock, dead otherwise. Numbers are used again once the folder is empty; only the order among live tickets matters. |
| design 4.1, L138-140 | The one rule of the folder: a ticket is created, probed and removed only while the class's gate lock is held. |
| design 4.3, L196 | Signature `ahead(self, kind: SlotKind, ticket: int \| None) -> int` on `SlotLine`. |
| design 4.3, L203-208 | Contract of `ahead`: count of live tickets below `ticket` (all for `None`); own tickets alive with no probe; others opened read-only and probed without waiting; obtained means dead and not counted whether or not `unlink` succeeds; tickets at or above `ticket` not opened; 0 for a missing folder, creates nothing; `SlotLineUnavailable` when the folder cannot be listed or a ticket cannot be opened or probed. |
| design 4.3, L210-211 | The file of a dropped ticket stays until a later `ahead` removes it; `take` and `ahead` are called only under the class's gate lock. |
| design L11, L37 | Nothing stored changes: no `runs.db` change, no new event kind, command, option or exit code. |
| `CLAUDE.md`, card rules | No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no existing test edited; nothing added to `tests/fakes/`; no sleeps, no wall clock; `tmp_path` only; no `TMPDIR` changes. |

Deliberately **not** inherited in this card: the at-fork hook (design L214-215, L12; card 1.4), real child
processes (card 1.4), the places and `LineService` (design 4.4; card 1.5), wiring in `unlit/bootstrap/` (card 1.5).

### 3. Observable behavior

#### 3.1 The port `SlotLine` (`unlit/modules/resources/application/ports/slot_line.py`)

```python
class SlotLine(Protocol):
    def take(self, kind: SlotKind) -> int: ...
    def ahead(self, kind: SlotKind, ticket: int | None) -> int: ...
    def drop(self, kind: SlotKind, ticket: int) -> bool: ...
```

- `ahead` is placed between `take` and `drop`, as in design L195-197. Its docstring states the contract of design
  L203-208 (the count, what is alive, that a dead ticket is not counted and its file is removed when it can be, that
  tickets at or above `ticket` are not looked at, 0 and nothing created for a missing folder, `SlotLineUnavailable`
  when the folder cannot be listed or a ticket cannot be opened or probed).
- The class docstring now says that `take` **and `ahead`** are called only under the class's gate lock, and `drop` at
  any time.
- `take` and `drop` and their docstrings do not change.

#### 3.2 `FlockSlotLine.ahead` (`unlit/modules/resources/adapters/flock_slot_line.py`)

Given `ticket` (an `int`, or `None` meaning "a newcomer: everyone is ahead"):

1. List `<folder>/<kind>/`.
   - Missing (`FileNotFoundError`): answer 0. No folder or file is created.
   - Any other `OSError` (for example `NotADirectoryError` when `<folder>/<kind>` is a file): raise
     `SlotLineUnavailable(str(error))`, the `OSError` as its `__cause__`.
2. Consider only names that fully match the existing `_TICKET_NAME` (`[1-9][0-9]*\.lock`); every other name is
   ignored, never opened or removed. A name's number is `int` of the part before `.lock`.
3. Skip every name whose number is `>= ticket` (no name is skipped for `None`). A skipped name is never opened, so
   it is never removed, dead or alive.
4. For each remaining number `n`:
   - **Held by this instance** (`(kind, n)` in the instance's tickets): alive, counted, no descriptor opened.
   - **Otherwise**: `os.open(path, os.O_RDONLY | os.O_CLOEXEC)`. `FlockFiles.open` is not used: it opens read-write
     and would create a missing file.
     - `FileNotFoundError`: the file is gone; skip it, not counted.
     - Any other `OSError` of the open: raise `SlotLineUnavailable(str(error))`.
     - Probe with `self._flocks.try_lock(fd)`:
       - `False` (another descriptor holds it): alive, counted. The file is not touched.
       - `True` (obtained): dead, not counted. `os.unlink(path)` with every `OSError` ignored (a missing file, a
         folder named `<n>.lock`, a permission error). It is not counted whether or not the file was removed.
       - `OSError`: raise `SlotLineUnavailable(str(error))`.
     - The probe's descriptor is closed in every case (counted, dead, raised), through the module's `_close`. Closing
       it drops the probe's lock, so a dead file that could not be removed is found dead again by the next count.
5. Answer the number of tickets counted.

The instance's set of held tickets is read under the instance's `threading.Lock` (`self._lock`); the simplest form,
and the one this spec fixes, holds `self._lock` for the whole call, as `take` does. No call blocks: every probe is
non-waiting.

The class docstring of `FlockSlotLine` changes "no file is ever removed" into the true contract: a ticket file is
removed only by `ahead`, and only once its lock was obtained (dead), below the asker's number. Every other name is
still never removed. `take`, `drop`, `_next` and `_close` do not change.

#### 3.3 Consequences a caller can rely on

- The count of a live ticket never includes itself (its own number is not below itself).
- `ahead(kind, None)` counts every live ticket of the class, the caller's own included.
- After a count, no dead ticket below `ticket` keeps a file that can be removed; so once every ticket of the folder is
  dead and counted over, the next `take` starts again at 1 (design L135-136), unless this instance still holds one.
- A live ticket's file is never removed and its lock is never taken from its holder.

### 4. Tests

All tests are in the adapter tier, `tests/modules/resources/adapters/test_flock_slot_line.py`, appended after the
existing ones: `ahead` is an adapter over the real file system and the real `flock`, and the only edge (`FlockFiles`)
is the real one. Two `FlockSlotLine(tmp_path / "line", FlockFiles())` on one folder stand for two processes: `flock`
locks belong to open file descriptions, so two descriptors of one process exclude each other as two processes would.
The existing helpers `_line`, `_is_held` and `_open_descriptors` are reused; no fake is added to `tests/fakes/`.
No test sleeps or reads a clock.

| Test | Given / When / Then |
|---|---|
| `test_nobody_is_ahead_in_a_missing_folder_and_none_is_made` | No folder. `ahead("agent", None)` and `ahead("agent", 5)` are 0, and `tmp_path / "line"` does not exist. |
| `test_a_newcomer_has_every_live_ticket_ahead` | Instance A takes 1, 2, 3. A second instance B: `ahead("agent", None) == 3`. |
| `test_a_ticket_counts_only_the_lower_numbers` | A takes 1, 2, 3. B: `ahead("agent", 1) == 0`, `ahead("agent", 2) == 1`, `ahead("agent", 3) == 2`, `ahead("agent", 9) == 3`. |
| `test_a_ticket_of_this_instance_ahead_is_counted` | One instance takes 1 and 2. Its own `ahead("agent", 2) == 1` and `ahead("agent", None) == 2`; both files are still held. |
| `test_a_dropped_ticket_is_removed_by_the_next_count` | A takes 1 and 2, drops 1. B: `ahead("agent", None) == 1`; `1.lock` no longer exists, `2.lock` exists and is held. |
| `test_a_dead_ticket_at_or_above_the_asker_is_left_alone` | A takes 1, 2, 3, drops 2 and 3. B: `ahead("agent", 2) == 1`; `2.lock` and `3.lock` still exist. |
| `test_a_live_ticket_is_never_removed` | A takes 1. B: `ahead("agent", None) == 1`, then `1.lock` exists and `_is_held` is true; A's `ahead("agent", None)` is still 1. |
| `test_a_number_is_used_again_once_its_file_is_gone` | A takes 1 and 2, drops both. B: `ahead("agent", None) == 0`, then `B.take("agent") == 1`. |
| `test_the_two_classes_are_counted_apart` | A takes agent 1, 2 and gate 1, drops agent 1. B: `ahead("gate", None) == 1` and `agent/1.lock` still exists; then `ahead("agent", None) == 1`. |
| `test_a_folder_that_cannot_be_listed_raises_slot_line_unavailable` | `tmp_path / "line"` a folder, `line / "agent"` an empty file. `ahead("agent", None)` raises `SlotLineUnavailable` whose `text == str(__cause__)`, `__cause__` an `OSError`, `text` naming `line/agent`; nothing else is created in `line`. |
| `test_a_dead_ticket_that_cannot_be_removed_is_not_counted` | A folder `line/agent/1.lock` (a directory); A takes a ticket, which is 2. B: `ahead("agent", None) == 1`, twice in a row, nothing raised; the folder `1.lock` still exists and `2.lock` is held. |
| `test_a_probe_that_fails_raises_and_leaves_no_descriptor_open` | Review Focus 1. A takes 1. B built with a `FlockFiles` subclass whose `try_lock` raises `OSError("probe")`. `B.ahead("agent", None)` raises `SlotLineUnavailable` with `text == "probe"`; the count of open descriptors equals the count before the call; `1.lock` exists and is held by A. |

Why the adapter tier: every behaviour above is the adapter's contact with the kernel (`listdir`, `open`, `flock`,
`unlink`); a fake would test nothing. `ahead` is no use case: no Given / When / Then table of `pytest.param` is
required, and the existing file's plain-function style is kept.

Kernel note (checked on 7.3.8): `os.open` of a directory `O_RDONLY` succeeds, `flock` on it is obtained, and
`os.unlink` of it raises `IsADirectoryError`, so the last card test can be built without `chmod`.

### 5. Out of scope

- The at-fork hook and tests with real child processes (card 1.4).
- `LineService`, the places, the grant with the line, and wiring in `unlit/bootstrap/` (card 1.5 and later).
- Any change to `take`, `drop`, `_next`, `_close`, `FlockFiles`, `SlotLineUnavailable`, `flock_slot_files.py`, or
  anything the card lists as not changed by any card.
- No change to stored data, events, commands, options, exit codes, `pyproject.toml` or `uv.lock`.

### 6. For the planner

Files (all exist; `xarch where` is not needed):
- Modify `unlit/modules/resources/application/ports/slot_line.py` (add `ahead`, update the class docstring).
- Modify `unlit/modules/resources/adapters/flock_slot_line.py` (add `ahead`, update the class docstring).
- Modify `tests/modules/resources/adapters/test_flock_slot_line.py` (append the 12 tests of §4).

One task is enough: about 140 changed lines, one port method, one adapter method and its tests, which a reviewer
accepts or rejects together. Steps run only `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py`,
`uv run ruff check` and `uv run xarch check --strict`; the verify step runs the gate.

Review Focus (failure modes the card's list does not pin; the first is pinned by the added test of §4):
1. The probe raises an `OSError` other than "held": `SlotLineUnavailable(str(error))`, and the probe's descriptor is
   closed (no leak across many asks).
2. A file vanishes between the listing and the open (another process removed it under the rule, or by hand): skipped,
   not counted, no error.
3. A name that is not a ticket (`gate.lock`, `07.lock`, `5.lock.tmp`) in the folder: never opened, never removed.
4. `ahead` for a ticket this instance holds while it also holds lower ones: no probe of its own files, so its own live
   tickets are never mistaken for dead (a probe through a new descriptor would fail anyway, but none is made).
5. Calls in a row: a dead file that cannot be removed is found dead and not counted every time; nothing accumulates.

---

## File Structure

- `unlit/modules/resources/application/ports/slot_line.py` — the port `SlotLine`: gains `ahead` between `take` and `drop`; the class docstring says `take` and `ahead` are called only under the gate lock.
- `unlit/modules/resources/adapters/flock_slot_line.py` — the adapter `FlockSlotLine`: gains `ahead` (public) and `_alive` (private probe of one ticket file); the class docstring states when a file is removed.
- `tests/modules/resources/adapters/test_flock_slot_line.py` — the adapter tier: 13 tests appended after the existing ones (the 12 of the spec's §4 and one for Review Focus 3), plus one local `FlockFiles` subclass `_ProbeFails`.

One task: one port method, one adapter method and its tests, which a reviewer accepts or rejects together.

---

### Task 1: `SlotLine.ahead` and `FlockSlotLine.ahead`

**Files:**
- Modify: `unlit/modules/resources/application/ports/slot_line.py` (class docstring lines 7-9; add `ahead` between `take`, lines 12-16, and `drop`, lines 18-21)
- Modify: `unlit/modules/resources/adapters/flock_slot_line.py` (class docstring lines 17-20; add `ahead` after `take`, which ends at line 50; add `_alive` after `_next`, which ends at line 66)
- Test: `tests/modules/resources/adapters/test_flock_slot_line.py` (append after `test_threads_taking_tickets_at_once_get_distinct_numbers`, the last test of the file)

**Interfaces:**
- Consumes (existing, unchanged):
  - `FlockFiles.try_lock(self, fd: int) -> bool` (`unlit/infra/file_lock.py`): `True` when taken, `False` when another descriptor holds it, any other `OSError` raised.
  - `FlockFiles.close(self, fd: int) -> None`, reached only through the module function `_close(flocks: FlockFiles, fd: int) -> None` in `flock_slot_line.py`, which suppresses `OSError`.
  - `SlotLineUnavailable(text: str)` (`unlit/modules/resources/domain/errors.py`): `.text`, and `str(error) == text`.
  - `_TICKET_NAME = re.compile(r"[1-9][0-9]*\.lock")` and `self._tickets: dict[tuple[SlotKind, int], int]`, `self._lock: threading.Lock`, `self._folder: Path`, `self._flocks: FlockFiles` in `FlockSlotLine`.
  - Test helpers already in the test file: `_line(tmp_path: Path) -> FlockSlotLine`, `_is_held(path: Path) -> bool`, `_open_descriptors() -> int`.
- Produces (for cards 1.4 and 1.5):
  - `SlotLine.ahead(self, kind: SlotKind, ticket: int | None) -> int`
  - `FlockSlotLine.ahead(self, kind: SlotKind, ticket: int | None) -> int`

- [ ] **Step 1: Write the failing tests**

Append exactly this to the end of `tests/modules/resources/adapters/test_flock_slot_line.py` (the file's imports `os`, `Path`, `pytest`, `FlockFiles`, `FlockSlotLine`, `SlotLineUnavailable` are already there; add no import):

```python


def test_nobody_is_ahead_in_a_missing_folder_and_none_is_made(tmp_path):
    line = _line(tmp_path)

    assert (line.ahead("agent", None), line.ahead("agent", 5)) == (0, 0)
    assert not (tmp_path / "line").exists()


def test_a_newcomer_has_every_live_ticket_ahead(tmp_path):
    first = _line(tmp_path)
    for _ in range(3):
        first.take("agent")

    assert _line(tmp_path).ahead("agent", None) == 3


def test_a_ticket_counts_only_the_lower_numbers(tmp_path):
    first = _line(tmp_path)
    for _ in range(3):
        first.take("agent")
    other = _line(tmp_path)

    assert [other.ahead("agent", n) for n in (1, 2, 3, 9)] == [0, 1, 2, 3]


def test_a_ticket_of_this_instance_ahead_is_counted(tmp_path):
    line = _line(tmp_path)
    line.take("agent")
    line.take("agent")
    agent = tmp_path / "line" / "agent"

    assert (line.ahead("agent", 2), line.ahead("agent", None)) == (1, 2)
    assert (_is_held(agent / "1.lock"), _is_held(agent / "2.lock")) == (True, True)


def test_a_dropped_ticket_is_removed_by_the_next_count(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    first.take("agent")
    first.drop("agent", 1)
    agent = tmp_path / "line" / "agent"

    assert _line(tmp_path).ahead("agent", None) == 1
    assert ((agent / "1.lock").exists(), (agent / "2.lock").exists(), _is_held(agent / "2.lock")) == (False, True, True)


def test_a_dead_ticket_at_or_above_the_asker_is_left_alone(tmp_path):
    first = _line(tmp_path)
    for _ in range(3):
        first.take("agent")
    first.drop("agent", 2)
    first.drop("agent", 3)
    agent = tmp_path / "line" / "agent"

    assert _line(tmp_path).ahead("agent", 2) == 1
    assert ((agent / "2.lock").exists(), (agent / "3.lock").exists()) == (True, True)


def test_a_live_ticket_is_never_removed(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    path = tmp_path / "line" / "agent" / "1.lock"

    assert _line(tmp_path).ahead("agent", None) == 1
    assert (path.exists(), _is_held(path)) == (True, True)
    assert first.ahead("agent", None) == 1


def test_a_number_is_used_again_once_its_file_is_gone(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    first.take("agent")
    first.drop("agent", 1)
    first.drop("agent", 2)
    other = _line(tmp_path)

    assert other.ahead("agent", None) == 0
    assert other.take("agent") == 1


def test_the_two_classes_are_counted_apart(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    first.take("agent")
    first.take("gate")
    first.drop("agent", 1)
    other = _line(tmp_path)

    assert other.ahead("gate", None) == 1
    assert (tmp_path / "line" / "agent" / "1.lock").exists()
    assert other.ahead("agent", None) == 1


def test_names_that_are_not_tickets_are_never_counted_or_removed(tmp_path):
    agent = tmp_path / "line" / "agent"
    agent.mkdir(parents=True)
    names = ["0.lock", "07.lock", "5.lock.tmp", "gate.lock", "x.lock"]
    for name in names:
        (agent / name).touch()

    assert _line(tmp_path).ahead("agent", None) == 0
    assert sorted(os.listdir(agent)) == names


def test_a_folder_that_cannot_be_listed_raises_slot_line_unavailable(tmp_path):
    (tmp_path / "line").mkdir()
    (tmp_path / "line" / "agent").write_text("")

    with pytest.raises(SlotLineUnavailable) as raised:
        _line(tmp_path).ahead("agent", None)

    assert isinstance(raised.value.__cause__, OSError)
    assert raised.value.text == str(raised.value.__cause__)
    assert str(tmp_path / "line" / "agent") in raised.value.text
    assert os.listdir(tmp_path / "line") == ["agent"]


def test_a_dead_ticket_that_cannot_be_removed_is_not_counted(tmp_path):
    agent = tmp_path / "line" / "agent"
    (agent / "1.lock").mkdir(parents=True)
    first = _line(tmp_path)
    assert first.take("agent") == 2
    other = _line(tmp_path)

    assert (other.ahead("agent", None), other.ahead("agent", None)) == (1, 1)
    assert ((agent / "1.lock").is_dir(), _is_held(agent / "2.lock")) == (True, True)


class _ProbeFails(FlockFiles):
    """Opens and closes as `FlockFiles` does; every probe of a lock fails with `OSError("probe")`."""

    def try_lock(self, fd: int) -> bool:
        raise OSError("probe")


def test_a_probe_that_fails_raises_and_leaves_no_descriptor_open(tmp_path):
    first = _line(tmp_path)
    first.take("agent")
    other = FlockSlotLine(tmp_path / "line", _ProbeFails())
    before = _open_descriptors()

    with pytest.raises(SlotLineUnavailable) as raised:
        other.ahead("agent", None)

    assert (raised.value.text, _open_descriptors()) == ("probe", before)
    path = tmp_path / "line" / "agent" / "1.lock"
    assert (path.exists(), _is_held(path)) == (True, True)
```

Notes for the engineer:
- Two `FlockSlotLine` instances on one folder stand for two processes: a `flock` lock belongs to an open file description, so two descriptors in one process exclude each other as two processes would.
- In `test_a_dead_ticket_that_cannot_be_removed_is_not_counted`, the folder `1.lock` counts by its name for `take`, so the first ticket taken is 2; `os.open` of a directory `O_RDONLY` succeeds, `flock` on it is obtained, and `os.unlink` raises `IsADirectoryError`, which `ahead` ignores.
- `_is_held` opens its own descriptor and closes it; a `True` answer means another descriptor holds the lock.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py`
Expected: the 13 existing tests pass; the 13 new ones FAIL with `AttributeError: 'FlockSlotLine' object has no attribute 'ahead'`.

- [ ] **Step 3: Add `ahead` to the port**

Replace the whole content of `unlit/modules/resources/application/ports/slot_line.py` with:

```python
from typing import Protocol

from unlit.modules.resources.domain.limits import SlotKind


class SlotLine(Protocol):
    """The waiting steps of each class in the order they came, one numbered ticket per waiting step, alive while its
    holder keeps it and lives; each class has its own line and its own numbering. The one rule of the folder: a ticket
    is created, probed and removed only while the class's gate lock is held; so `take` and `ahead` are called only
    under that lock, and `drop` at any time."""

    def take(self, kind: SlotKind) -> int:
        """Make the class's folder when missing, create and lock the ticket whose number is one above the highest
        ticket file of the class's folder and the highest ticket of the class this instance holds, and answer that
        number. Raises `SlotLineUnavailable` for any `OSError`, with nothing held."""
        ...

    def ahead(self, kind: SlotKind, ticket: int | None) -> int:
        """How many tickets of the class with a number below `ticket` (every ticket for `None`) are alive. A ticket this
        instance holds is alive without a probe; any other is probed without waiting, and one whose lock the probe
        obtains is dead: not counted, and its file removed when it can be. Tickets at or above `ticket` are not looked
        at. 0, creating nothing, for a missing folder. Raises `SlotLineUnavailable` when the folder cannot be listed or
        a ticket cannot be opened or probed."""
        ...

    def drop(self, kind: SlotKind, ticket: int) -> bool:
        """Close the ticket's descriptor and forget it: `True`; `False`, changing nothing, for a ticket this instance
        does not hold. Never raises. The ticket's file stays."""
        ...
```

Only the class docstring (`take` → `take` and `ahead`) and the new `ahead` change; `take` and `drop` are byte for byte as before.

- [ ] **Step 4: Add `ahead` and `_alive` to the adapter**

In `unlit/modules/resources/adapters/flock_slot_line.py`:

(a) Replace the class docstring of `FlockSlotLine` (the four lines starting `"""The line of each class as ticket files`) with:

```python
    """The line of each class as ticket files `<folder>/<kind>/<n>.lock`, `n` a positive decimal number without leading
    zeros, each held with an exclusive `flock` through a descriptor closed on `exec`; the kernel drops a ticket's lock
    when its holder dies. Every other name in a class folder is not a ticket and is never removed; a ticket file is
    removed only by `ahead`, below the asker's number, once its lock was obtained (dead). Its methods may be called
    from several threads at once."""
```

(b) Insert this method between `take` (it ends with `return ticket`) and `drop`:

```python
    def ahead(self, kind: SlotKind, ticket: int | None) -> int:
        """Count the ticket names of `<folder>/<kind>/` whose number is below `ticket` (every one for `None`) and that
        are alive: one of `kind` this instance holds, with no probe, or one whose file, opened read-only and closed on
        `exec`, is locked by another descriptor. A ticket whose lock the probe obtains is dead: not counted, and its
        file unlinked, ignoring an `OSError`; a file gone before its open is not counted. Names at or above `ticket`
        and names that are not tickets are never opened. 0, creating nothing, for a missing folder. Raises
        `SlotLineUnavailable` with `str(error)` for an `OSError` of the listing, of an open or of a probe; every
        probe's descriptor is closed."""
        folder = self._folder / kind
        with self._lock:
            try:
                names = os.listdir(folder)
            except FileNotFoundError:
                return 0
            except OSError as error:
                raise SlotLineUnavailable(str(error)) from error
            numbers = (int(name[: -len(".lock")]) for name in names if _TICKET_NAME.fullmatch(name))
            below = (n for n in numbers if ticket is None or n < ticket)
            return sum(1 for n in below if (kind, n) in self._tickets or self._alive(folder / f"{n}.lock"))
```

(c) Insert this method after `_next` (it ends with `return 1 + max(itertools.chain(held, named), default=0)`) and before the module function `_close`:

```python
    def _alive(self, path: Path) -> bool:
        try:
            fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
        except FileNotFoundError:
            return False
        except OSError as error:
            raise SlotLineUnavailable(str(error)) from error
        try:
            taken = self._flocks.try_lock(fd)
            if taken:
                with contextlib.suppress(OSError):
                    os.unlink(path)
        except OSError as error:
            raise SlotLineUnavailable(str(error)) from error
        finally:
            _close(self._flocks, fd)
        return not taken
```

Why it is shaped this way (for the engineer, not for the code):
- `FlockFiles.open` is not used: it opens read-write and creates a missing file.
- The unlink happens while the probe still holds the lock, then `finally` closes the descriptor in every case (alive, dead, raised); closing drops the probe's lock, so a dead file that could not be removed is found dead again by the next count.
- `os.unlink` failures are suppressed inside the `try`, so the `except OSError` only ever sees an error of `try_lock`.
- `self._lock` is held for the whole count, as in `take`; every probe is non-waiting, so nothing blocks.
- No import is added: `contextlib`, `os`, `Path` are already imported.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py`
Expected: PASS, 26 passed.

If `test_a_dead_ticket_that_cannot_be_removed_is_not_counted` fails because `os.unlink` removed the folder or the folder could not be opened or locked, stop and report it (Global Constraints); do not use `chmod`.

- [ ] **Step 6: Run ruff and xarch**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation. If a rule reports one, follow its `fix:` line when the fix stays inside the three files of this card and does not touch `take`, `drop`, `_next` or `_close`; otherwise stop and report it.

- [ ] **Step 7: Check the diff stays inside the card**

Run: `git diff --stat`
Expected: exactly three files changed, `unlit/modules/resources/application/ports/slot_line.py`, `unlit/modules/resources/adapters/flock_slot_line.py`, `tests/modules/resources/adapters/test_flock_slot_line.py`, about 200 lines in all; `git diff tests/modules/resources/adapters/test_flock_slot_line.py` shows only added lines.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/resources/application/ports/slot_line.py unlit/modules/resources/adapters/flock_slot_line.py tests/modules/resources/adapters/test_flock_slot_line.py
git commit -m "feat(resources): a claim counts the live tickets of its class ahead of it, SlotLine.ahead"
```

---

## Self-review against the spec

- §1 goal (`ahead` on the port and the adapter, nothing calls it): Task 1 Steps 3-4; no caller is added anywhere.
- §2 constraints: classes apart (`test_the_two_classes_are_counted_apart`); on-disk layout and `<folder>` parameter (every test builds `FlockSlotLine(tmp_path / "line", ...)`); alive/dead and number reuse (`test_a_dropped_ticket_is_removed_by_the_next_count`, `test_a_number_is_used_again_once_its_file_is_gone`); the folder rule in the port docstring (Step 3); nothing stored changes and the card rules (Global Constraints).
- §3.1 the port: Step 3 (between `take` and `drop`, the contract of design L203-208, class docstring says `take` and `ahead`, `take` and `drop` unchanged).
- §3.2 the adapter, item by item: 1 listing — missing 0 (`test_nobody_is_ahead_in_a_missing_folder_and_none_is_made`), other `OSError` (`test_a_folder_that_cannot_be_listed_raises_slot_line_unavailable`); 2 full match only (`test_names_that_are_not_tickets_are_never_counted_or_removed`); 3 `>= ticket` skipped and never removed (`test_a_ticket_counts_only_the_lower_numbers`, `test_a_dead_ticket_at_or_above_the_asker_is_left_alone`); 4 own ticket without a probe (`test_a_ticket_of_this_instance_ahead_is_counted`), `O_RDONLY | O_CLOEXEC` open (Step 4c), `FileNotFoundError` skipped (Review Focus 2, by reading), other open `OSError` raised (Step 4c), `False` alive and untouched (`test_a_live_ticket_is_never_removed`), `True` dead with unlink errors ignored (`test_a_dead_ticket_that_cannot_be_removed_is_not_counted`), probe `OSError` (`test_a_probe_that_fails_raises_and_leaves_no_descriptor_open`), descriptor closed in every case through `_close` (Step 4c `finally`, and the descriptor count in the probe test); 5 the count. `self._lock` held for the whole call (Step 4b). Class docstring (Step 4a).
- §3.3 consequences: a ticket never counts itself (`ahead("agent", 1) == 0` with ticket 1 alive); `None` counts the caller's own (`test_a_ticket_of_this_instance_ahead_is_counted`); reuse at 1 (`test_a_number_is_used_again_once_its_file_is_gone`); a live ticket is never removed (`test_a_live_ticket_is_never_removed`).
- §4: all 12 tests under the spec's names, plus `test_names_that_are_not_tickets_are_never_counted_or_removed` for Review Focus 3; plain-function style; no fake in `tests/fakes/` (`_ProbeFails` is local to the test file, as `_LockedFirst` already is).
- §5 out of scope: Global Constraints "Must not change" and Step 7.
- Placeholders: none; every code step carries its code. Names: `ahead`, `_alive`, `_ProbeFails`, `_line`, `_is_held`, `_open_descriptors` are used consistently.
- Departure from the spec, stated: the spec's §6 says "append the 12 tests"; the plan appends 13, the extra one pinning Review Focus 3 (names that are not tickets), as the methodology asks for each Review Focus line. Review Focus 2 has no test: the window between the listing and the open cannot be reached without patching `os`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 9b7043fd -->
