# 1.3 resources: who is ahead in the line — design spec

Card `f8487948` (plan card 3 of the slot line, Plan-Key `slot-line/ahead`), blocked by card 1.2 (`0358604a`, merged
on this branch as `06855ae8` and `9ab0b45d`).

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
(read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Line numbers below
are lines of that file. Parent plan: `docs/superpowers/plans/2026-12-29-slot-line.md`, section `## Card 3:` on the
same branch. Where this spec, the card, the plan and the design differ, the card is right.

## 1. Goal

A claim can count the live tickets of its class ahead of it. A ticket is alive while a descriptor holds its `flock`;
a dead ticket met by the count is not counted and its file is removed. This card adds `ahead` to the port `SlotLine`
and to its adapter `FlockSlotLine`. Nothing calls `ahead` yet: no running behaviour of `unlit` changes.

## 2. Inherited constraints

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

## 3. Observable behavior

### 3.1 The port `SlotLine` (`unlit/modules/resources/application/ports/slot_line.py`)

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

### 3.2 `FlockSlotLine.ahead` (`unlit/modules/resources/adapters/flock_slot_line.py`)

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

### 3.3 Consequences a caller can rely on

- The count of a live ticket never includes itself (its own number is not below itself).
- `ahead(kind, None)` counts every live ticket of the class, the caller's own included.
- After a count, no dead ticket below `ticket` keeps a file that can be removed; so once every ticket of the folder is
  dead and counted over, the next `take` starts again at 1 (design L135-136), unless this instance still holds one.
- A live ticket's file is never removed and its lock is never taken from its holder.

## 4. Tests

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

## 5. Out of scope

- The at-fork hook and tests with real child processes (card 1.4).
- `LineService`, the places, the grant with the line, and wiring in `unlit/bootstrap/` (card 1.5 and later).
- Any change to `take`, `drop`, `_next`, `_close`, `FlockFiles`, `SlotLineUnavailable`, `flock_slot_files.py`, or
  anything the card lists as not changed by any card.
- No change to stored data, events, commands, options, exit codes, `pyproject.toml` or `uv.lock`.

## 6. For the planner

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
