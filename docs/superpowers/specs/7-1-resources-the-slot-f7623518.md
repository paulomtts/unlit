# 7.1 resources: the slot files — design

Card `f7623518`, story `62644a02` (M08 re-cut). Parent design:
`git show docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (cited below as
"design"); parent plan: `git show docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`
(cited as "plan"), Task 7.1 at plan lines 678-710, Global Constraints at plan lines 20-42, Review Focus at plan lines
44-55.

## 0. Step limit (read first)

**In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`.** A step has a 30-minute limit, and the whole suite
with the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only
the test file this spec names (section 7), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own
verify step runs the full gate after review. The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. What this card delivers

The machine-wide count of running steps, made from files. Design section 9.1 (lines 387-410):

> A slot is a file `<data dir>/governor/slots/<class>/<n>.lock`, `n` from 1, held with an exclusive `flock` for as
> long as the step runs, through a descriptor opened close-on-exec (`FlockFiles.open`), so the agent or the suite does
> not inherit it. The number running is the number of files held. The kernel frees a slot when its process dies.

This card builds the port `SlotFiles` and its adapter `FlockSlotFiles`, which claim, release and count those files.
It does **not** decide whether a claim is granted: the caller passes that decision in as `decide` (section 6).

Inherited from design section 3 "Locks" (lines 73-77): `FlockFiles` (`unlit/infra/file_lock.py`) opens a file
close-on-exec and takes an exclusive `flock` without waiting; a `flock` belongs to the open file description, so a
forked child that keeps the descriptor keeps the lock alive (the class of bug PR 70 fixed for SQLite).

## 2. Files

| Action | Path | Role (checked with `uv run xarch where`) |
|---|---|---|
| Create | `unlit/modules/resources/application/ports/slot_files.py` | port `SlotFiles` (a `Protocol`, like `ports/step_costs.py`) |
| Create | `unlit/modules/resources/adapters/flock_slot_files.py` | adapter `FlockSlotFiles` |
| Modify | `unlit/modules/resources/domain/errors.py` | add `SlotLocksUnavailable` |
| Create | `tests/modules/resources/adapters/test_flock_slot_files.py` | unit tests (section 7) |
| Create | `tests/modules/resources/adapters/slot_children.py` | bodies a forked child runs, like `ring_children.py` |

The design table of section 9.5 (lines 462-478) places the port and adapter at these paths. The implementer runs
`uv run xarch where <path>` for each new file before creating it (plan Global Constraints, lines 25-26).

**Dead-code guard.** A port must be named by another file of the app in the same card (plan line 26). The adapter
names it: `class FlockSlotFiles(SlotFiles)`, or with an annotated import of `SlotFiles`. If
`uv run xarch check --strict` still flags the port, wire `FlockSlotFiles` where the resources controller is built
(`unlit/bootstrap/app.py` `_resources()`, `ResourcesPorts` in `unlit/bootstrap/ports.py`), using the folder
`<data dir>/governor/slots`, and nothing more. `GovernorService` is card 7.2.

## 3. The files on disk

- `FlockSlotFiles(folder, flocks)` keeps one folder per class: `<folder>/agent/` and `<folder>/gate/` (`SlotKind` is
  `Literal["agent", "gate"]`, `unlit/modules/resources/domain/limits.py:5`). The caller passes
  `<data dir>/governor/slots` as `folder`.
- A class folder holds `gate.lock` and the slot files `<n>.lock`. A **slot file** is a file whose name is a positive
  decimal number without leading zeros followed by `.lock` (`1.lock`, `12.lock`). Every other name (`gate.lock`,
  `0.lock`, `07.lock`, `x.lock`, `notes.txt`) is not a slot file: it is never counted and never claimed.
- The **highest file** of a class is the largest `n` of its slot files, 0 when there is none.
- The **probe range** for a `span` is `1 .. max(span, highest file)`.
- A slot file is **held** when an exclusive `flock` taken without waiting on a new descriptor of it fails with "held"
  (`FlockFiles.try_lock` answers `False`). Because a `flock` belongs to the open file description, a file held by
  another instance in this same process counts as held too. A missing slot file is free.
- Files are never deleted. Every descriptor opened is close-on-exec (`FlockFiles.open`).

## 4. Behavior

### 4.1 `claim(kind, span, decide) -> tuple[int | None, int | None]`

1. Create `<folder>/<kind>/` when it is missing (parents too).
2. Open `<folder>/<kind>/gate.lock` and take its lock without waiting. If another descriptor holds it, close it and
   answer `(None, None)`: nothing is counted, `decide` is not called, no slot file is opened. (Design 9.1, lines 393-394:
   "not taken means 'try at the next poll'".)
3. Holding the gate lock, probe every number of the probe range. `running` is the number of slot files held.
   Keep the descriptor of the **lowest** free number. A free number whose file is missing is created when it is the
   lowest; otherwise it is left missing. Every other descriptor obtained is closed straight away.
4. Call `decide(running)` once.
   - `True`: keep the lowest free descriptor as a new hold and answer `(hold, running)`. `hold` is a positive int,
     new for this instance, never reused by it. If no number in the probe range was free, the claim takes the file
     `max(span, highest file) + 1`, so a grant always holds a file.
   - `False`: close the kept descriptor and answer `(None, running)`. No slot file stays held after a refusal.
5. Close the gate lock's descriptor whatever happens, `decide` raising included. What `decide` raises propagates,
   and no slot file stays held.

### 4.2 `release(hold) -> bool`

Closes the descriptor of `hold` and forgets it: `True`. A hold this instance does not know (never given, already
released, or forgotten after a fork) answers `False` and changes nothing.

The release **closes** the descriptor; it never calls `flock(LOCK_UN)`. Closing frees the lock only when no other
reference to the same open file description is left. That is the right rule: if a descriptor ever leaked to another
process, the slot would stay counted, which the tests in section 7 then catch, instead of being freed under a living
holder. The same applies to every other descriptor this adapter closes: gate lock, probes, refusals.

### 4.3 `running(kind, span) -> int`

The number of held slot files in the probe range, counted **without the gate lock**. It opens only slot files that
already exist, closes each probe descriptor straight away, and holds nothing afterwards. It creates no folder and no
file: a missing class folder answers 0. A probe that runs while a claim is in progress can make that claim count one
too many for an instant; the count it answers is never lower than the number of files held for its whole duration
(design 9.1, lines 402-404; plan Review Focus 5).

### 4.4 `held(kind) -> int`

The number of holds of class `kind` this instance has given and not released or forgotten. It touches no file.

### 4.5 Errors

Any `OSError` other than "held" from creating the class folder, opening a lock file or taking a lock raises
`SlotLocksUnavailable(text)`, where `text` is `str(error)`. Before it raises, every descriptor the call opened is
closed and no new hold is recorded. This is the error card 7.3 turns into `locks unavailable: <error>` (design 8.7,
lines 353-360). `running` raises it the same way.

`SlotLocksUnavailable(Exception)` lives in `unlit/modules/resources/domain/errors.py`. Its constructor takes
`text: str`, keeps it as `self.text`, and `str(error)` is `text`.

### 4.6 Threads

`claim`, `release`, `running` and `held` may be called from several threads of one process at once (a lane runs on a
worker thread, design section 3, line 64). The hold table is guarded by a `threading.Lock`. Two threads that claim the
same class at once: each opens its own descriptor of `gate.lock`, so the second sees the lock held and gets
`(None, None)`, exactly as a second process would.

### 4.7 A fork

Design 9.1, lines 407-411: the adapter registers `os.register_at_fork(after_in_child=...)` **once per process**,
however many instances are built (a module-level flag and a `weakref.WeakSet` of instances, as
`unlit/infra/sql/client.py` and `unlit/modules/runstore/adapters/db_run_store.py` do). In the child, the hook closes
every descriptor that every live instance holds, ignoring an `OSError` from `os.close`, never calling
`flock(LOCK_UN)`, and forgets all holds. So a child:

- does not keep its parent's slot alive (it holds no reference to the open file description);
- does not free its parent's slot (it never unlocks);
- reports `held(kind) == 0` and answers `False` to `release` of a hold its parent got.

### 4.8 A started program

Every descriptor is close-on-exec, so a program started by `subprocess` (even with `close_fds=False`) inherits no slot:
when this process releases, the slot is free although the program still runs.

## 5. The port

`SlotFiles` (`Protocol`) carries the four methods of section 4 with these exact signatures and contract docstrings:

```python
class SlotFiles(Protocol):
    def claim(self, kind: SlotKind, span: int, decide: Callable[[int], bool]) -> tuple[int | None, int | None]: ...
    def release(self, hold: int) -> bool: ...
    def running(self, kind: SlotKind, span: int) -> int: ...
    def held(self, kind: SlotKind) -> int: ...
```

`FlockSlotFiles.__init__(self, folder: Path, flocks: FlockFiles) -> None` takes no lock, opens nothing and creates no
folder; it registers the fork hook if this process has not yet done so and adds the instance to the set.

Docstrings follow `flock_sample_ring.py`: a class docstring plus one per method, each stating what a caller can rely
on, including the answers on refusal and what raises. No `#` comments.

## 6. Out of scope

- **The decision** of a claim (`running < limit`, the admission check, the project's ceiling): cards 7.2 and 7.3. Here
  `decide` is any callable.
- `GovernorService`, `ClaimSlot`, `ReleaseSlot` and the bootstrap wiring of the governor: card 7.2 onwards. The only
  bootstrap change allowed is the dead-code fallback of section 2.
- The in-process count when locks are unavailable and the `governor_limit` event: card 7.3.
- `unlit status` reading the slots: card 7.4.
- Waiting and polling for a slot (`SLOT_POLL`): story 8.
- No change to `FlockFiles`, `architecture/unlit/unlit.yaml`, the guards, `tests/architecture/` or
  `docs/project/engine-test-map/` (no existing test is renamed or removed).

## 7. Tests

All in `tests/modules/resources/adapters/test_flock_slot_files.py`, **unit tier**: the subject is one adapter over
real files in `tmp_path` and real `flock`s. Other processes are the only edge, and they are real processes made by
`fork_session` (`unlit/infra/process_fork.py:15`) or `subprocess.Popen`, not fakes. No `Fake*` class. Child bodies
live in `slot_children.py`. They signal through pipes as `test_flock_sample_ring.py` does (lines 93-118): a `ready`
pipe the child writes one byte to once it holds what it should, and a `hold` pipe it blocks on. Every pipe end is
closed and every child is killed and reaped in a `finally`. No test asserts on the wall clock; if a test must wait for
a state, it uses `wait_until` (`tests/modules/runstore/wait.py`). Each test builds its own `FlockSlotFiles` with a new
`FlockFiles()` on `tmp_path / "slots"`.

The first run, before the adapter exists, fails with `ModuleNotFoundError: No module named
'unlit.modules.resources.adapters.flock_slot_files'`.

| # | Test | What it proves |
|---|---|---|
| 1 | `test_a_claim_takes_the_lowest_free_file` | On an empty folder, `claim("agent", 4, yes)` answers `(h1, 0)` and holds `agent/1.lock`. A second claim through another instance answers `(h2, 1)` and holds `2.lock` (a probe from a third descriptor finds 1 and 2 held). After `release(h1)`, the next claim takes `1.lock` again. Only `1.lock` and `2.lock` exist after the first two claims: free numbers above the lowest are not created. |
| 2 | `test_the_count_is_the_files_others_hold` | With `1.lock` and `3.lock` held by raw `FlockFiles` descriptors, a claim calls `decide` with 2 and takes `2.lock`. A file above the span that is held (`9.lock`, span 4) is counted; `gate.lock`, `0.lock`, `07.lock` and `notes.txt` held the same way are not. `decide` is called exactly once per claim. |
| 3 | `test_a_refused_claim_keeps_no_file` | `decide = lambda running: False` answers `(None, 0)`; afterwards `held("agent") == 0`, and a raw descriptor can lock every slot file in the folder and `gate.lock`. A `decide` that raises propagates and also leaves every file free. |
| 4 | `test_a_release_frees_the_file_for_the_next_claim` | `release(hold)` is `True` and a new claim through another instance takes the same file. A second `release(hold)` is `False`, as is `release(999)`. |
| 5 | `test_a_second_process_holds_a_slot_this_one_counts` | A child forked by `fork_session` claims a slot and signals ready. This process's claim with `decide = lambda running: running < 1` answers `(None, 1)`, and `running("agent", 4) == 1`. |
| 6 | `test_a_dead_holder_frees_its_slot` | A child holds a slot. It is killed with `SIGKILL` and reaped with `os.waitpid`. The next claim with `decide = running < 1` is granted with `running == 0`. |
| 7 | `test_a_forked_child_neither_keeps_nor_frees_its_parents_slot` | This process claims, then forks a child with `fork_session`. The child reports through a pipe that its `held("agent") == 0` and its `release(<parent's hold>)` is `False`. While the child lives, `running("agent", 4) == 1` (the parent's slot counts once and is not freed by the child). After the parent's `release`, a claim with `decide = running < 1` is granted while the child still lives. Since release only closes (section 4.2), this last step fails if the child kept the descriptor. |
| 8 | `test_a_started_program_does_not_inherit_a_slot` | Holding a slot, this process starts `subprocess.Popen([sys.executable, "-c", "import sys; sys.stdin.read()"], stdin=subprocess.PIPE, close_fds=False)` (as `test_flock_sample_ring.py` line 146 does). It releases. While the program still runs, the next claim with `decide = running < 1` is granted. The program is ended in `finally`. |
| 9 | `test_a_gate_lock_held_elsewhere_means_try_again` | With `agent/gate.lock` held by a raw `FlockFiles` descriptor of this process, `claim` answers `(None, None)`, does not call `decide` (a `decide` that records its calls is never called), and creates no slot file. Once that descriptor is closed, the claim is granted. |
| 10 | `test_a_counting_reader_takes_no_slot` | On a missing folder, `running("agent", 4) == 0` and creates nothing (`tmp_path / "slots"` does not exist afterwards). With one slot held by another process (a forked child), `running` answers 1, not 0. After `running`, the reader instance's `held("agent") == 0`, and a claim with `decide = running < 2` through another instance is granted with `running == 1`, taking `2.lock`. |
| 11 | `test_the_two_classes_do_not_share_files` | A slot held in `agent` is not counted by `running("gate", 4)` or a `gate` claim. The gate claim takes `gate/1.lock`, and `held` counts each class apart. A gate lock held on `agent/gate.lock` does not stop a `gate` claim. |
| 12 | `test_a_folder_that_cannot_hold_locks_raises_slot_locks_unavailable` | `folder` is a regular file, so the class folder cannot be made. `claim` raises `SlotLocksUnavailable` whose `text` is the `OSError` text, `decide` is not called, and `held("agent") == 0`. `running` raises it too. (Review Focus 2 below.) |

## 8. Review focus

Inputs the design implies that are most likely to bite. Each is pinned by the named test.

1. **A reader writes nothing.** `unlit status` and the sampler count slots (design 9.1, line 402; plan Review Focus
   5). A reader that created files or folders would change the data folder from a read-only command. Pinned by test
   10.
2. **A folder where locks cannot be taken** (a file in the way, a file system without `flock`). This must raise
   `SlotLocksUnavailable`, leak no descriptor and record no hold, so that card 7.3 can fall back (design 8.7). Pinned
   by test 12.
3. **Stray names in a class folder** (`gate.lock`, `0.lock`, `07.lock`, notes). These must not count or be claimed;
   a held file above the span must count. Pinned by test 2.
4. **A release given twice, or a hold from another instance or a parent process.** It must answer `False` and change
   nothing. Pinned by tests 4 and 7.
5. **A `decide` that raises.** It must leave no slot and no gate lock held. Pinned by test 3.

## 9. Gates for this card

- `uv run pytest -q tests/modules/resources/adapters/test_flock_slot_files.py`
- `uv run pytest -q tests/modules/resources/domain/test_errors.py` (only if that file is touched)
- `uv run ruff check`
- `uv run xarch check --strict`

Size: about 300 changed lines of code and tests at most (plan line 22). Commit message:
`feat(resources): slot files, counted by flock and freed by the kernel`.
