# 1.2 resources: a waiting step's ticket — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A waiting step can take a ticket of its class (`agent` or `gate`) and drop it: a new error `SlotLineUnavailable`, a new port `SlotLine` (`take`, `drop`) and its adapter `FlockSlotLine`, with nothing calling the adapter yet.

**Architecture:** A ticket is an empty file `<folder>/<kind>/<n>.lock` held with an exclusive `flock` through `FlockFiles`. `FlockSlotLine` keeps a map `(kind, n) -> descriptor` under a `threading.Lock`; `take` numbers the new ticket one above the highest ticket file of the class's folder and the highest ticket of the class it holds; `drop` closes the descriptor and leaves the file. The error lives beside `SlotLocksUnavailable` in `domain/errors.py` and is unrelated to it by type.

**Tech Stack:** Python 3.13, pytest (+ xdist), ruff (line length 140), xarch.

**Spec:** `docs/superpowers/specs/1-2-resources-a-waiting-0358604a.md` (copied in full below, under `## The spec`, before the tasks).

## Global Constraints

- Files: exactly the five of the card: `unlit/modules/resources/domain/errors.py` (modify), `tests/modules/resources/domain/test_errors.py` (modify: add one test, edit none), `unlit/modules/resources/application/ports/slot_line.py` (new), `unlit/modules/resources/adapters/flock_slot_line.py` (new), `tests/modules/resources/adapters/test_flock_slot_line.py` (new).
- At most about 300 changed lines by `git diff -M --numstat` (specs and plans not counted); stop and say where it would split past 350. This plan comes to about 276 (checked by applying it once).
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only; no at sign before a name in any comment, commit message or test text.
- Step commands only: `uv run pytest -q tests/modules/resources/domain/test_errors.py tests/modules/resources/adapters/test_flock_slot_line.py`, `uv run ruff check`, `uv run xarch check --strict`. Never the whole suite or a whole folder in a step.
- Run `uv run xarch where <path>` before creating each new file; follow the `fix:` line of `xarch check --strict`; stop when a fix asks for a change outside the card, and stop and report if the port is listed as named by nothing.
- Tests: `tmp_path` only; real `FlockFiles`; no fakes, nothing in `tests/fakes/`; no sleeps, no wall clock; never the real `unlit` data folder.
- Must not change: `flock_slot_files.py`, `ports/slot_files.py`, `unlit/bootstrap/`, `pyproject.toml`, `uv.lock`, `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/recordings/`, any existing test.
- No clock: nothing reads a time; the order comes from a counter.
- Nothing stored changes: no `runs.db` change, no new event kind, command, option or exit code.
- Not in this card: `ahead`, the at-fork hook, a `weakref` registry, unlinking dead files, wiring in `unlit/bootstrap/`.
- If `no-duplicates` reports a part shared with `flock_slot_files.py` that can only be fixed by editing that file, stop and report it.

## Review Focus

1. **Descriptor leak on a failed `take`** (`try_lock` answers `False` because another descriptor holds the file): the descriptor must be closed and nothing recorded. Task 2 pins it with `test_a_ticket_held_elsewhere_raises_and_leaves_no_descriptor_open`, which counts this process's open descriptors in `/proc/self/fd` before and after and checks `drop("agent", 1)` is `False`.
2. **A name that matches the prefix but not the whole pattern** (`5.lock.tmp`, `12.lockx`) must not count. Task 2 adds both names to `test_other_names_in_the_folder_are_not_tickets`.
3. **A directory named like a ticket** (`9.lock/`) counts by its name: the next ticket is 10, no error. Task 2 pins it with `test_a_folder_named_like_a_ticket_counts_by_its_name`.
4. **`drop` with the other class's number** must not close the same number of the other class. Task 2 pins it in `test_a_ticket_dropped_twice_or_never_taken_changes_nothing` (`drop("gate", 1)` is `False` and `agent` ticket 2 stays held).
5. **Two threads of one process taking tickets of one class at once** must never answer the same number. Task 2 pins it with `test_threads_taking_tickets_at_once_get_distinct_numbers` (8 threads, 5 takes each, the answers are exactly 1..40). The error text (`str(error)` of the `OSError`, naming the folder) is pinned by `test_a_folder_that_cannot_be_made_raises_slot_line_unavailable`.

---

## The spec

The spec `docs/superpowers/specs/1-2-resources-a-waiting-0358604a.md`, copied in full; its headings are one level lower here.

## 1.2 resources: a waiting step's ticket — design spec

Card `0358604a` (plan card 2 of the slot line, Plan-Key `slot-line/ticket`), blocked by card 1.1 (`3f722608`).

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
(read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Line numbers below
are lines of that file. Parent plan: `docs/superpowers/plans/2026-12-29-slot-line.md`, section `## Card 2:`
(plan lines 112-150) on the same branch. Where this spec, the card, the plan and the design differ, the card is right.

### 1. Goal

A waiting step can take a ticket of its class and drop it. A ticket is an empty file `<folder>/<kind>/<n>.lock`, `n`
a positive decimal number without leading zeros, held with an exclusive `flock`; it is alive while a descriptor holds
its lock. This card adds the error type, the port `SlotLine` (only `take` and `drop`) and its adapter
`FlockSlotLine`. Nothing calls the adapter yet: no running behaviour of `unlit` changes.

### 2. Inherited constraints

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

### 3. Observable behavior

#### 3.1 `SlotLineUnavailable` (`unlit/modules/resources/domain/errors.py`)

- `SlotLineUnavailable(text: str)` is a direct subclass of `Exception`, defined beside `SlotLocksUnavailable`.
- `error.text == text` and `str(error) == text`.
- It is **not** a subclass of `SlotLocksUnavailable`, and `SlotLocksUnavailable` is not a subclass of it: an
  `except SlotLocksUnavailable` never catches a line error.
- Its docstring states the contract: the line's tickets cannot be taken; `text` is the text of the failure, and
  `str(error)` is `text`.
- Nothing else in the file changes.

#### 3.2 The port `SlotLine` (`unlit/modules/resources/application/ports/slot_line.py`, new)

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

#### 3.3 The adapter `FlockSlotLine` (`unlit/modules/resources/adapters/flock_slot_line.py`, new)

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

#### 3.4 Files not touched

`unlit/modules/resources/adapters/flock_slot_files.py`, `application/ports/slot_files.py`, everything under
`unlit/bootstrap/`, `tests/fakes/`, `tests/recordings/`, `architecture/`, `tests/architecture/`, `ruff.toml`,
`pyproject.toml`, `uv.lock`. No existing test is edited.

The name pattern `[1-9][0-9]*\.lock` and the "highest" helper exist in `flock_slot_files.py:14,145-152`. The new
adapter has its own copy (it may differ in shape: it folds in the held tickets, and it lets `FileNotFoundError`
from listing reach the `OSError` path since the folder was just made). If `no-duplicates` reports a part shared
with `flock_slot_files.py` that can only be fixed by editing that file, the implementer stops and reports it
(card rule).

### 4. Tests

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

#### 4.1 `tests/modules/resources/domain/test_errors.py` (add one test, edit none)

| Test | Proves |
|---|---|
| `test_a_line_error_carries_its_text` | `SlotLineUnavailable("no room")` has `.text == "no room"` and `str(...) == "no room"`; it is an `Exception` and not an instance of `SlotLocksUnavailable` (D11, L110-111). |

#### 4.2 `tests/modules/resources/adapters/test_flock_slot_line.py` (new)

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

### 5. For the planner

#### Global Constraints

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

#### Review Focus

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

### 6. Out of scope

- `ahead`, the probing and removal of dead tickets (card 1.3).
- The at-fork hook, the `weakref` registry, real child processes (card 1.4).
- The places, `LineService`, wiring the adapter with `<data dir>/governor/line` in `unlit/bootstrap/` (card 1.5).
- Any use of the line in `GovernorService`, `ClaimSlot` or the waiting text (later cards).
- Any change to stored data, events, commands, options or exit codes.

---

## File Structure

| File | Action | Responsibility |
|---|---|---|
| `unlit/modules/resources/domain/errors.py` | Modify (append after `SlotLocksUnavailable`, the end of the file, line 25) | `SlotLineUnavailable(text)`: the line's tickets cannot be taken. |
| `tests/modules/resources/domain/test_errors.py` | Modify (append one test; edit no line above it) | The error carries its text and is not a `SlotLocksUnavailable`. |
| `unlit/modules/resources/application/ports/slot_line.py` | Create | The port `SlotLine(Protocol)`: `take`, `drop`, and the one rule of the folder. |
| `unlit/modules/resources/adapters/flock_slot_line.py` | Create | `FlockSlotLine(SlotLine)`: tickets as `flock`ed files, numbered per class. |
| `tests/modules/resources/adapters/test_flock_slot_line.py` | Create | Unit tests of the adapter against the real file system of `tmp_path`. |

---

### Task 1: `SlotLineUnavailable`, the line's own error

**Files:**
- Modify: `unlit/modules/resources/domain/errors.py` (append after line 25, the end of `SlotLocksUnavailable`)
- Test: `tests/modules/resources/domain/test_errors.py` (change line 3, the import, and append one test at the end)

**Interfaces:**
- Consumes: nothing.
- Produces: `class SlotLineUnavailable(Exception)` with `__init__(self, text: str) -> None`, attribute `text: str`, and `str(error) == text`. Task 2 raises it.

Note on "edit no existing test": widening the import line of `test_errors.py` is not an edit of a test; no test function changes.

- [ ] **Step 1: Write the failing test**

In `tests/modules/resources/domain/test_errors.py`, replace line 3:

```python
from unlit.modules.resources.domain.errors import MachineConfigError
```

with:

```python
from unlit.modules.resources.domain.errors import MachineConfigError, SlotLineUnavailable, SlotLocksUnavailable
```

and append at the end of the file (two blank lines before it):

```python
def test_a_line_error_carries_its_text():
    error = SlotLineUnavailable("no room")

    assert (error.text, str(error)) == ("no room", "no room")
    assert isinstance(error, Exception)
    assert not isinstance(error, SlotLocksUnavailable)
    assert not issubclass(SlotLocksUnavailable, SlotLineUnavailable)
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/resources/domain/test_errors.py`
Expected: FAIL at collection with `ImportError: cannot import name 'SlotLineUnavailable'`.

- [ ] **Step 3: Write the error**

Append to `unlit/modules/resources/domain/errors.py`, after the class `SlotLocksUnavailable` (two blank lines before it):

```python
class SlotLineUnavailable(Exception):
    """The line's tickets cannot be taken: `text` is the text of the failure, and `str(error)` is `text`."""

    def __init__(self, text: str) -> None:
        super().__init__(text)
        self.text = text
```

Nothing else in the file changes. If `xarch check --strict` (Step 5) reports `no-twins` or `no-duplicates` between the two error classes, follow its `fix:` line only if it stays inside `errors.py` and does not make one class a subclass of the other; otherwise stop and report.

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/resources/domain/test_errors.py`
Expected: PASS, 4 passed.

- [ ] **Step 5: Lint and architecture**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: ruff `All checks passed!`. xarch may list `SlotLineUnavailable` as dead code (`dead-code: {untested: true}` counts only use from `unlit/`) until Task 2 raises it; any finding other than that one is fixed now. If it is that one, note it and go on: Task 2 removes it.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/resources/domain/errors.py tests/modules/resources/domain/test_errors.py
git commit -m "feat(resources): a line error of its own, SlotLineUnavailable"
```

---

### Task 2: the port `SlotLine` and its adapter `FlockSlotLine`

**Files:**
- Create: `unlit/modules/resources/application/ports/slot_line.py`
- Create: `unlit/modules/resources/adapters/flock_slot_line.py`
- Test: `tests/modules/resources/adapters/test_flock_slot_line.py` (new; the folder and its `__init__.py` already exist)

**Interfaces:**
- Consumes: `SlotLineUnavailable(text: str)` from `unlit.modules.resources.domain.errors` (Task 1); `SlotKind = Literal["agent", "gate"]` from `unlit.modules.resources.domain.limits`; `FlockFiles` from `unlit.infra.file_lock` with `open(path: Path) -> int` (creates the file at 0644, not inherited on exec, raises `FileNotFoundError` for a missing folder, else `OSError`), `try_lock(fd: int) -> bool` (`False` when another descriptor holds it), `close(fd: int) -> None`.
- Produces: `class SlotLine(Protocol)` with `take(self, kind: SlotKind) -> int` and `drop(self, kind: SlotKind, ticket: int) -> bool`; `class FlockSlotLine(SlotLine)` with `__init__(self, folder: Path, flocks: FlockFiles) -> None`. Card 1.3 adds `ahead`, card 1.4 the at-fork hook, card 1.5 the wiring.

- [ ] **Step 1: Confirm where the files belong**

Run:
```bash
uv run xarch where unlit/modules/resources/application/ports/slot_line.py
uv run xarch where unlit/modules/resources/adapters/flock_slot_line.py
uv run xarch where tests/modules/resources/adapters/test_flock_slot_line.py
```
Expected: the port is `application/ports/` of module `resources` (may import its own `application/ports/` and `domain/`, `kernel/`; libraries none); the adapter is `adapters/` (may import `infra/`) and is `tested by: unit tier: tests/modules/resources/adapters/test_flock_slot_line.py`; the test is unit tier. If any answer differs, stop and report.

- [ ] **Step 2: Write the failing test file**

Create `tests/modules/resources/adapters/test_flock_slot_line.py` with exactly this content:

```python
import os
import shutil
import threading
from pathlib import Path

import pytest

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.adapters.flock_slot_line import FlockSlotLine
from unlit.modules.resources.domain.errors import SlotLineUnavailable


def _line(tmp_path: Path) -> FlockSlotLine:
    return FlockSlotLine(tmp_path / "line", FlockFiles())


def _is_held(path: Path) -> bool:
    probe = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
    taken = FlockFiles().try_lock(probe)
    os.close(probe)
    return not taken


def _open_descriptors() -> int:
    return len(os.listdir("/proc/self/fd"))


class _LockedFirst(FlockFiles):
    """Opens a file as `FlockFiles` does, after another descriptor of the same file took its lock, as a process
    breaking the gate-lock rule between the listing and the open would; `other` is that descriptor."""

    other: int | None = None

    def open(self, path: Path) -> int:
        self.other = super().open(path)
        assert super().try_lock(self.other)
        return super().open(path)


def test_building_the_line_makes_no_folder(tmp_path):
    _line(tmp_path)

    assert not (tmp_path / "line").exists()


def test_the_first_ticket_is_one_and_each_later_one_is_higher(tmp_path):
    line = _line(tmp_path)

    assert [line.take("agent") for _ in range(3)] == [1, 2, 3]


def test_a_ticket_is_a_held_file_in_the_folder_of_its_class(tmp_path):
    ticket = _line(tmp_path).take("agent")

    path = tmp_path / "line" / "agent" / f"{ticket}.lock"
    assert (path.exists(), path.stat().st_size, _is_held(path)) == (True, 0, True)


def test_the_two_classes_number_their_tickets_apart(tmp_path):
    line = _line(tmp_path)
    line.take("agent")
    line.take("agent")

    gate = line.take("gate")

    assert (gate, (tmp_path / "line" / "gate" / "1.lock").exists()) == (1, True)
    assert line.take("agent") == 3


def test_a_dropped_ticket_is_no_longer_held_and_its_file_stays(tmp_path):
    line = _line(tmp_path)
    ticket = line.take("agent")
    path = tmp_path / "line" / "agent" / f"{ticket}.lock"

    assert line.drop("agent", ticket) is True
    assert (path.exists(), _is_held(path)) == (True, False)


def test_a_ticket_dropped_twice_or_never_taken_changes_nothing(tmp_path):
    line = _line(tmp_path)
    line.take("agent")
    line.take("agent")
    line.drop("agent", 1)

    assert (line.drop("agent", 1), line.drop("agent", 9), line.drop("gate", 1)) == (False, False, False)
    assert _is_held(tmp_path / "line" / "agent" / "2.lock")


def test_a_new_ticket_is_above_a_dead_file(tmp_path):
    agent = tmp_path / "line" / "agent"
    agent.mkdir(parents=True)
    (agent / "5.lock").touch()

    assert _line(tmp_path).take("agent") == 6


def test_a_new_ticket_is_above_this_instance_s_own_when_the_folder_was_emptied(tmp_path):
    line = _line(tmp_path)
    line.take("agent")
    line.take("agent")
    shutil.rmtree(tmp_path / "line" / "agent")

    assert line.take("agent") == 3


def test_other_names_in_the_folder_are_not_tickets(tmp_path):
    agent = tmp_path / "line" / "agent"
    agent.mkdir(parents=True)
    for name in ("0.lock", "07.lock", "x.lock", "gate.lock", "5.lock.tmp", "12.lockx"):
        (agent / name).touch()

    assert _line(tmp_path).take("agent") == 1


def test_a_folder_named_like_a_ticket_counts_by_its_name(tmp_path):
    (tmp_path / "line" / "agent" / "9.lock").mkdir(parents=True)

    assert _line(tmp_path).take("agent") == 10


def test_a_folder_that_cannot_be_made_raises_slot_line_unavailable(tmp_path):
    (tmp_path / "line").write_text("")
    line = _line(tmp_path)

    with pytest.raises(SlotLineUnavailable) as raised:
        line.take("agent")

    assert str(tmp_path / "line") in raised.value.text
    assert isinstance(raised.value.__cause__, OSError)
    assert raised.value.text == str(raised.value.__cause__)
    assert line.drop("agent", 1) is False


def test_a_ticket_held_elsewhere_raises_and_leaves_no_descriptor_open(tmp_path):
    flocks = _LockedFirst()
    line = FlockSlotLine(tmp_path / "line", flocks)
    before = _open_descriptors()

    with pytest.raises(SlotLineUnavailable) as raised:
        line.take("agent")

    assert flocks.other is not None
    os.close(flocks.other)
    assert (_open_descriptors(), line.drop("agent", 1)) == (before, False)
    assert str(tmp_path / "line" / "agent" / "1.lock") in raised.value.text


def test_threads_taking_tickets_at_once_get_distinct_numbers(tmp_path):
    line = _line(tmp_path)
    taken: list[list[int]] = [[] for _ in range(8)]
    start = threading.Barrier(8)

    def take_five(mine: list[int]) -> None:
        start.wait()
        for _ in range(5):
            mine.append(line.take("agent"))

    threads = [threading.Thread(target=take_five, args=(mine,)) for mine in taken]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert sorted(n for mine in taken for n in mine) == list(range(1, 41))
```

About `_LockedFirst`: the numbering rule means a `take` in one process never meets a held file of the number it picks (the listing sees every name), so the "opened but not locked" branch is reached only when another process breaks the gate-lock rule between the listing and the open. The unit tier lets an adapter test give the adapter a stub of its `infra/` client; `_LockedFirst` is that stub, local to this file, and does only real file operations. It is not a fake of the line and goes nowhere near `tests/fakes/`. If `xarch check --strict` flags it, remove that one test (keep the other twelve) and report it: the reviewer then checks the branch by reading the code.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_line.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.resources.adapters.flock_slot_line'`.

- [ ] **Step 4: Write the port**

Create `unlit/modules/resources/application/ports/slot_line.py` with exactly this content:

```python
from typing import Protocol

from unlit.modules.resources.domain.limits import SlotKind


class SlotLine(Protocol):
    """The waiting steps of each class in the order they came, one numbered ticket per waiting step, alive while its
    holder keeps it and lives; each class has its own line and its own numbering. The one rule of the folder: a ticket
    is created, probed and removed only while the class's gate lock is held; so `take` is called only under that lock,
    and `drop` at any time."""

    def take(self, kind: SlotKind) -> int:
        """Make the class's folder when missing, create and lock the ticket whose number is one above the highest
        ticket file of the class's folder and the highest ticket of the class this instance holds, and answer that
        number. Raises `SlotLineUnavailable` for any `OSError`, with nothing held."""
        ...

    def drop(self, kind: SlotKind, ticket: int) -> bool:
        """Close the ticket's descriptor and forget it: `True`; `False`, changing nothing, for a ticket this instance
        does not hold. Never raises. The ticket's file stays."""
        ...
```

- [ ] **Step 5: Write the adapter**

Create `unlit/modules/resources/adapters/flock_slot_line.py` with exactly this content:

```python
import contextlib
import itertools
import os
import re
import threading
from pathlib import Path

from unlit.infra.file_lock import FlockFiles
from unlit.modules.resources.application.ports.slot_line import SlotLine
from unlit.modules.resources.domain.errors import SlotLineUnavailable
from unlit.modules.resources.domain.limits import SlotKind

_TICKET_NAME = re.compile(r"[1-9][0-9]*\.lock")


class FlockSlotLine(SlotLine):
    """The line of each class as ticket files `<folder>/<kind>/<n>.lock`, `n` a positive decimal number without leading
    zeros, each held with an exclusive `flock` through a descriptor closed on `exec`; the kernel drops a ticket's lock
    when its holder dies. Every other name in a class folder is not a ticket, and no file is ever removed. Its methods
    may be called from several threads at once."""

    def __init__(self, folder: Path, flocks: FlockFiles) -> None:
        """Takes no lock, opens nothing and creates no folder."""
        self._folder = folder
        self._flocks = flocks
        self._lock = threading.Lock()
        self._tickets: dict[tuple[SlotKind, int], int] = {}

    def take(self, kind: SlotKind) -> int:
        """Create `<folder>/<kind>/` when missing, create and lock `<n>.lock` with `n` one above the highest ticket name
        of that folder and the highest ticket of `kind` this instance holds, and answer `n`; two threads never answer
        the same `n`. Raises `SlotLineUnavailable`, with nothing recorded and every descriptor of the call closed:
        `str(error)` for any `OSError`, or a text naming the file when another descriptor holds it."""
        folder = self._folder / kind
        with self._lock:
            try:
                folder.mkdir(parents=True, exist_ok=True)
                path = folder / f"{self._next(kind, folder)}.lock"
                fd = self._flocks.open(path)
            except OSError as error:
                raise SlotLineUnavailable(str(error)) from error
            try:
                taken = self._flocks.try_lock(fd)
            except OSError as error:
                _close(self._flocks, fd)
                raise SlotLineUnavailable(str(error)) from error
            if not taken:
                _close(self._flocks, fd)
                raise SlotLineUnavailable(f"{path} is held by another descriptor")
            ticket = int(path.stem)
            self._tickets[(kind, ticket)] = fd
            return ticket

    def drop(self, kind: SlotKind, ticket: int) -> bool:
        """Close the descriptor of the ticket, never unlocking it and ignoring an `OSError`, and forget it: `True`.
        `False`, closing nothing, for a ticket of `kind` this instance does not hold. The file stays."""
        with self._lock:
            fd = self._tickets.pop((kind, ticket), None)
        if fd is None:
            return False
        _close(self._flocks, fd)
        return True

    def _next(self, kind: SlotKind, folder: Path) -> int:
        held = (n for held_kind, n in self._tickets if held_kind == kind)
        named = (int(name[: -len(".lock")]) for name in os.listdir(folder) if _TICKET_NAME.fullmatch(name))
        return 1 + max(itertools.chain(held, named), default=0)


def _close(flocks: FlockFiles, fd: int) -> None:
    with contextlib.suppress(OSError):
        flocks.close(fd)
```

Points a reviewer checks here:
- The listing counts names (`os.listdir` + `fullmatch`), never `is_file`, so `9.lock/` counts as 9.
- `os.listdir` runs right after `mkdir`; a `FileNotFoundError` there (the folder removed in between) is an `OSError` and becomes `SlotLineUnavailable`, as the spec asks.
- The `threading.Lock` is held across the whole `take`: the highest-held computation, the file's creation and the record happen under it, so two threads never pick the same number.
- `drop` never calls `flocks.unlock` and never removes the file.
- The adapter does not take the gate lock itself.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/resources/domain/test_errors.py tests/modules/resources/adapters/test_flock_slot_line.py`
Expected: PASS, 17 passed (4 + 13).

- [ ] **Step 7: Lint and architecture**

Run: `uv run ruff check` then `uv run xarch check --strict`
Expected: ruff `All checks passed!`; xarch no finding. Follow a `fix:` line only when it stays inside the five files. Stop and report when:
- `SlotLine` is listed as named by nothing (it is named by `class FlockSlotLine(SlotLine)`);
- `FlockSlotLine` is listed as dead code and the fix asks for wiring in `unlit/bootstrap/` (card 1.5);
- `no-duplicates` names a part shared with `flock_slot_files.py` that can only be fixed in that file;
- `stand-ins` asks for a `FakeSlotLine` in `tests/fakes/` (the card forbids it).

- [ ] **Step 8: Check the size**

Run: `git diff -M --numstat HEAD~1 -- unlit tests; git diff -M --numstat -- unlit tests; git status --short`
Expected: Task 1 and Task 2 together about 276 changed lines over the five files, nothing else changed (the untracked spec and plan aside). Past 350: stop and say the split is the port and adapter (one card) and the tests (another).

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/resources/application/ports/slot_line.py unlit/modules/resources/adapters/flock_slot_line.py tests/modules/resources/adapters/test_flock_slot_line.py
git commit -m "feat(resources): a waiting step takes and drops a ticket of its class, FlockSlotLine"
```

---

## Self-review against the spec

- 3.1 `SlotLineUnavailable`: Task 1 (text, `str`, not a `SlotLocksUnavailable` either way, docstring, nothing else in the file changed).
- 3.2 the port: Task 2 Step 4 (`take`, `drop`, the folder rule in the class docstring, imports only `typing` and `domain/limits`, no `ahead`).
- 3.3 the adapter: Task 2 Step 5. Building touches nothing (`test_building_the_line_makes_no_folder`); steps 1-5 of `take`; the full-match pattern (`test_other_names_in_the_folder_are_not_tickets`); `try_lock` `False` closes and records nothing (`test_a_ticket_held_elsewhere_raises_and_leaves_no_descriptor_open`); `OSError` at steps 1, 2, 4 (`test_a_folder_that_cannot_be_made_raises_slot_line_unavailable`; a close failure is suppressed by `_close`); no reuse after `rmtree` (`test_a_new_ticket_is_above_this_instance_s_own_when_the_folder_was_emptied`); classes apart (`test_the_two_classes_number_their_tickets_apart`); empty file (`test_a_ticket_is_a_held_file_in_the_folder_of_its_class`); threads (`test_threads_taking_tickets_at_once_get_distinct_numbers`); `drop` (`test_a_dropped_ticket_is_no_longer_held_and_its_file_stays`, `test_a_ticket_dropped_twice_or_never_taken_changes_nothing`).
- 3.4 files not touched: Global Constraints and Task 2 Step 8.
- 4.1 and the ten tests of 4.2: all present under the spec's names; three added for the Review Focus (`test_a_folder_named_like_a_ticket_counts_by_its_name`, `test_a_ticket_held_elsewhere_raises_and_leaves_no_descriptor_open`, `test_threads_taking_tickets_at_once_get_distinct_numbers`).
- Departure from the spec, stated: the spec's Review Focus 1 suggests holding `<folder>/agent/1.lock` from a second descriptor before the first `take`. By the numbering rule that `take` answers 2 and never meets the held file, so the test would not reach the branch. The plan reaches it with a local stub of the `infra/` client (`_LockedFirst`), which the unit tier allows for an adapter.
- Out of scope (`ahead`, at-fork hook, `weakref`, places, wiring): none of it appears in any task.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 881fe4d6 -->
