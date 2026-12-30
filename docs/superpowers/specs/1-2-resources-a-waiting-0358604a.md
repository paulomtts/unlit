# 1.2 resources: a waiting step's ticket — design spec

Card `0358604a` (plan card 2 of the slot line, Plan-Key `slot-line/ticket`), blocked by card 1.1 (`3f722608`).

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
(read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Line numbers below
are lines of that file. Parent plan: `docs/superpowers/plans/2026-12-29-slot-line.md`, section `## Card 2:`
(plan lines 112-150) on the same branch. Where this spec, the card, the plan and the design differ, the card is right.

## 1. Goal

A waiting step can take a ticket of its class and drop it. A ticket is an empty file `<folder>/<kind>/<n>.lock`, `n`
a positive decimal number without leading zeros, held with an exclusive `flock`; it is alive while a descriptor holds
its lock. This card adds the error type, the port `SlotLine` (only `take` and `drop`) and its adapter
`FlockSlotLine`. Nothing calls the adapter yet: no running behaviour of `unlit` changes.

## 2. Inherited constraints

| Source | Constraint |
|---|---|
| design D11, L108-111 | The line is a second adapter; `FlockSlotFiles` and its port do not change by one line. A line error has its own type and can never be read as `SlotLocksUnavailable`. |
| design 4.1, L124-129 | On disk: `<data dir>/governor/line/<class>/<n>.lock`. This card takes `<folder>` as a parameter; the real path is wired in 1.5. |
| design 4.1, L131-136 | A ticket is an empty `<n>.lock`, `n` without leading zeros, held with an exclusive `flock` through `FlockFiles.open` (not inherited on `exec`). Its number is one above the highest of the folder's files and this instance's held tickets of the class. |
| design 4.1, L138-140 | The one rule of the folder: a ticket is created, probed and removed only while the class's gate lock is held. Closing one's own ticket needs no lock. |
| design 4.3, L191-202 | Port `SlotLine(Protocol)` in `application/ports/slot_line.py`; contract of `take`, raising `SlotLineUnavailable(text)` for any `OSError`, with nothing held. |
| design 4.3, L209-211 | Contract of `drop` (never raises; `False` for a ticket not held); `take` only under the gate lock, `drop` at any time. The file stays after `drop`. |
| design 4.3, L213-214 | `FlockSlotLine(folder: Path, flocks: FlockFiles)`: building it takes no lock, opens nothing, makes no folder. |
| design 4.3, L217 | `SlotLineUnavailable(text)` in `domain/errors.py`, shaped as `SlotLocksUnavailable`. |
| design L6, L32 | No clock: the order comes from a counter; nothing reads a time. |
| design L9, L35 | Both classes, `agent` and `gate`, each with its own line (its own folder and numbering). |
| design L11, L37 | Nothing stored changes: no `runs.db` change, no new event kind, command, option or exit code. |
| `CLAUDE.md`, card rules | No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no existing test edited; nothing added to `tests/fakes/`; no sleeps, no wall clock; `tmp_path` only; no `TMPDIR` changes. |

Deliberately **not** inherited in this card: `ahead` (design L203-208, card 1.3), the at-fork hook (design L214-215
and L12, card 1.4), the places and `LineService` (design 4.4, card 1.5), wiring in `unlit/bootstrap/` (card 1.5).
The design's sentence "the file stays until a later `ahead` removes it" (L210) reads, in this card, "the file stays".

## 3. Observable behavior

### 3.1 `SlotLineUnavailable` (`unlit/modules/resources/domain/errors.py`)

- `SlotLineUnavailable(text: str)` is a direct subclass of `Exception`, defined beside `SlotLocksUnavailable`.
- `error.text == text` and `str(error) == text`.
- It is **not** a subclass of `SlotLocksUnavailable`, and `SlotLocksUnavailable` is not a subclass of it: an
  `except SlotLocksUnavailable` never catches a line error.
- Its docstring states the contract: the line's tickets cannot be taken; `text` is the text of the failure, and
  `str(error)` is `text`.
- Nothing else in the file changes.

### 3.2 The port `SlotLine` (`unlit/modules/resources/application/ports/slot_line.py`, new)

```python
class SlotLine(Protocol):
    def take(self, kind: SlotKind) -> int: ...
    def drop(self, kind: SlotKind, ticket: int) -> bool: ...
```

- `SlotKind` is imported from `unlit.modules.resources.domain.limits`. The port imports nothing outside its module's
  `application/ports/` and `domain/` (and `typing`).
- The class docstring carries the one rule of the folder: a ticket is created, probed and removed only while the
  class's gate lock is held; so `take` is called only under that lock, and `drop` at any time.
- `take` docstring: makes the class's folder when missing, creates and locks the ticket whose number is one above the
  highest ticket file of the class's folder and the highest ticket of the class this instance holds, and answers that
  number. Raises `SlotLineUnavailable` for any `OSError`, with nothing held.
- `drop` docstring: closes the ticket's descriptor and forgets it, answering `True`; answers `False`, changing
  nothing, for a ticket this instance does not hold. Never raises. The ticket's file stays.
- No `ahead` method (card 1.3).

### 3.3 The adapter `FlockSlotLine` (`unlit/modules/resources/adapters/flock_slot_line.py`, new)

`class FlockSlotLine(SlotLine)` — it names the port explicitly, as `FlockSlotFiles(SlotFiles)` does, so the strict
check does not list the port as named by nothing.

**Building** `FlockSlotLine(folder, flocks)` stores both, creates a `threading.Lock` and an empty map
`(kind, n) -> descriptor`. It performs no file-system call: after it, `folder` does not exist when it did not before.

**`take(kind)`**, in order:

1. `(folder / kind).mkdir(parents=True, exist_ok=True)`.
2. List the class's folder. The **highest file** is the largest `n` over the names that fully match
   `[1-9][0-9]*\.lock`; any other name (`0.lock`, `07.lock`, `x.lock`, `gate.lock`, `5.lock.tmp`, a directory named
   otherwise) is ignored. The **highest held** is the largest `n` of the keys `(kind, n)` this instance holds. Both
   default to 0.
3. `n = 1 + max(highest file, highest held)`.
4. `fd = flocks.open(folder / kind / f"{n}.lock")`, then `flocks.try_lock(fd)`.
5. Lock obtained: record `(kind, n) -> fd` under the `threading.Lock` and answer `n`.

Error paths:

- `try_lock` answers `False` (someone else holds a file of that name, which the gate-lock rule forbids): the
  descriptor is closed and `SlotLineUnavailable` is raised with a text naming the ticket's path. Nothing is recorded.
- Any `OSError` at steps 1, 2 or 4 (a file where a folder should be, no permission, a full disk, too many open
  files): `SlotLineUnavailable(str(error))` is raised from the `OSError`; any descriptor opened by this call is
  closed first; nothing is recorded. A failure of that close does not mask the original error.
- A ticket number is never reused while this instance holds it: even when the class's folder was emptied by someone
  else (`shutil.rmtree`), the next number is above every held ticket of the class.
- The two classes number apart: tickets of `agent` and `gate` live in separate folders and the held maximum is per
  class, so the first `gate` ticket after three `agent` tickets is 1.
- The file created is empty (size 0).

The highest-held computation and the record are both done under the `threading.Lock`, so two threads of one
process calling `take` for the same class never answer the same number. Across processes the gate-lock rule
(design L138-140) is what keeps numbers apart; the adapter does not take the gate lock itself.

**`drop(kind, ticket)`**:

- Pops `(kind, ticket)` under the `threading.Lock`. Not held (never taken, already dropped, a ticket of the other
  class): answers `False`; no descriptor is closed, no file touched.
- Held: closes the descriptor with `flocks.close`, ignoring an `OSError`; answers `True`. It never calls
  `flocks.unlock` and never removes the file: the file stays, now dead (its lock is gone with its descriptor).
- Never raises for any `kind` and `int`.

**Not done here**: no at-fork hook, no `weakref` registry, no `ahead`, no unlink of dead files.

### 3.4 Files not touched

`unlit/modules/resources/adapters/flock_slot_files.py`, `application/ports/slot_files.py`, everything under
`unlit/bootstrap/`, `tests/fakes/`, `tests/recordings/`, `architecture/`, `tests/architecture/`, `ruff.toml`,
`pyproject.toml`, `uv.lock`. No existing test is edited.

The name pattern `[1-9][0-9]*\.lock` and the "highest" helper exist in `flock_slot_files.py:14,145-152`. The new
adapter has its own copy (it may differ in shape: it folds in the held tickets, and it lets `FileNotFoundError`
from listing reach the `OSError` path since the folder was just made). If `no-duplicates` reports a part shared
with `flock_slot_files.py` that can only be fixed by editing that file, the implementer stops and reports it
(card rule).

## 4. Tests

All tests run real code (`FlockSlotLine` over the real `FlockFiles`), in `tmp_path`; no fakes, no stand-in for the
line, no sleeps, no clock, no child processes. The adapter tests are **unit tier, adapters**
(`tests/modules/resources/adapters/`, the place `xarch where` gives for the adapter) because they drive one adapter
against the real file system of `tmp_path` with nothing else wired, as `test_flock_slot_files.py` does. The error
test is **unit tier, domain** (`tests/modules/resources/domain/test_errors.py`) because the error is a domain
type with no I/O.

Helpers in `test_flock_slot_line.py` (local, not in `tests/fakes/`): `_line(tmp_path)` builds
`FlockSlotLine(tmp_path / "line", FlockFiles())`; `_is_held(path)` opens the path read-only with `O_CLOEXEC` from a
second descriptor, tries a non-blocking `flock` through `FlockFiles().try_lock`, closes the probe, and answers
`True` when the lock was not obtained (a separate open file description conflicts with the ticket's `flock` in the
same process).

### 4.1 `tests/modules/resources/domain/test_errors.py` (add one test, edit none)

| Test | Proves |
|---|---|
| `test_a_line_error_carries_its_text` | `SlotLineUnavailable("no room")` has `.text == "no room"` and `str(...) == "no room"`; it is an `Exception` and not an instance of `SlotLocksUnavailable` (D11, L110-111). |

### 4.2 `tests/modules/resources/adapters/test_flock_slot_line.py` (new)

| Test | Given / When / Then |
|---|---|
| `test_building_the_line_makes_no_folder` | Given a path under `tmp_path` that does not exist; when the line is built; then the path still does not exist (L213-214). |
| `test_the_first_ticket_is_one_and_each_later_one_is_higher` | Given a new line; when `take("agent")` three times; then the answers are 1, 2, 3 (L133-134). |
| `test_a_ticket_is_a_held_file_in_the_folder_of_its_class` | Given a taken `agent` ticket `n`; then `<folder>/agent/<n>.lock` exists, is empty, and `_is_held` is `True` (L131-132). |
| `test_the_two_classes_number_their_tickets_apart` | Given two `agent` tickets; when `take("gate")`; then it is 1 and lies in `<folder>/gate/`, and the next `agent` ticket is 3 (L9). |
| `test_a_dropped_ticket_is_no_longer_held_and_its_file_stays` | Given a taken ticket; when dropped; then `drop` answers `True`, the file exists and `_is_held` is `False` (L209-210). |
| `test_a_ticket_dropped_twice_or_never_taken_changes_nothing` | Given ticket 1 taken and dropped; then a second `drop("agent", 1)` is `False`, `drop("agent", 9)` is `False`, `drop("gate", 1)` is `False`, and a still-held ticket 2 stays held (L209-210). |
| `test_a_new_ticket_is_above_a_dead_file` | Given an unlocked `<folder>/agent/5.lock` made by the test; when `take("agent")`; then 6 (L133-135). |
| `test_a_new_ticket_is_above_this_instance_s_own_when_the_folder_was_emptied` | Given two `agent` tickets taken; when `shutil.rmtree(<folder>/agent)` and `take("agent")`; then 3 (L133-134: the held tickets count). |
| `test_other_names_in_the_folder_are_not_tickets` | Given `0.lock`, `07.lock`, `x.lock`, `gate.lock` in `<folder>/agent/`; when `take("agent")`; then 1 (L131). |
| `test_a_folder_that_cannot_be_made_raises_slot_line_unavailable` | Given a regular file at `<folder>`; when `take("agent")`; then `SlotLineUnavailable` is raised (its `text` is the `OSError`'s text, non-empty), and afterwards `drop("agent", 1)` is `False` (nothing held) (L200-202). |

These are adapter tests, not use-case tests, so the Given / When / Then table rule for use cases does not apply; each
is a plain test function, as in `test_flock_slot_files.py`.

## 5. For the planner

### Global Constraints

- Files: exactly the five of the card; at most about 300 changed lines by `git diff -M --numstat` (specs and plans
  not counted); stop and say where it would split past 350.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings contract only; no at sign before a name in
  any comment, commit message or test text.
- Step commands only: `uv run pytest -q tests/modules/resources/domain/test_errors.py
  tests/modules/resources/adapters/test_flock_slot_line.py`, `uv run ruff check`, `uv run xarch check --strict`.
  Never the whole suite or a whole folder in a step.
- Run `uv run xarch where <path>` before creating each new file; follow the `fix:` line of `xarch check --strict`;
  stop when a fix asks for a change outside the card, and stop and report if the port is listed as named by nothing.
- Tests: `tmp_path` only; real `FlockFiles`; no fakes, nothing in `tests/fakes/`; no sleeps, no wall clock; never the
  real `unlit` data folder.
- Must not change: `flock_slot_files.py`, `ports/slot_files.py`, `unlit/bootstrap/`, `pyproject.toml`, `uv.lock`,
  `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/recordings/`, any existing test.

### Review Focus

1. **Descriptor leak on a failed `take`.** When `flocks.open` succeeds but `try_lock` answers `False` or raises, the
   descriptor must be closed and nothing recorded. Pin it: a test (in the adapter file, may be added beside the
   ten) that holds `<folder>/agent/1.lock` from a second descriptor before the first `take`, expects
   `SlotLineUnavailable`, and then `drop("agent", 1)` is `False`.
2. **A name that matches the prefix but not the whole pattern** (`5.lock.tmp`, `12.lockx`) must not count; the match
   is a full match. Pinned by `test_other_names_in_the_folder_are_not_tickets` if `12.lockx` is added to its names.
3. **A directory named like a ticket** in the folder (`9.lock/`) counts as a file of the folder for the numbering
   (the next ticket is 10), not as an error; the design counts names. No extra test required; reviewer checks the
   listing uses names, not `is_file`.
4. **`drop` with the other class's number** must not close a descriptor of the same number in the other class: pinned
   in `test_a_ticket_dropped_twice_or_never_taken_changes_nothing` (`drop("gate", 1)` is `False`).
5. **Error text.** `SlotLineUnavailable.text` for an `OSError` is `str(error)` exactly, so card 1.5 can show it in the
   waiting text (D12); pinned by the last test asserting the text is non-empty and contains the folder's path.

## 6. Out of scope

- `ahead`, the probing and removal of dead tickets (card 1.3).
- The at-fork hook, the `weakref` registry, real child processes (card 1.4).
- The places, `LineService`, wiring the adapter with `<data dir>/governor/line` in `unlit/bootstrap/` (card 1.5).
- Any use of the line in `GovernorService`, `ClaimSlot` or the waiting text (later cards).
- Any change to stored data, events, commands, options or exit codes.
