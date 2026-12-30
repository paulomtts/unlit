# 1.10 tests: real processes in line — spec

Card `0e4d7b1d` (plan card 12). Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch
`docs/slot-line-spec` (cited below as "design", by section and line). Plan: `docs/superpowers/plans/2026-12-29-slot-line.md`
on the same branch, "Card 12" (lines 457-486) and "Rules for every card" (lines 17-40). Requirements carried: L1, L4,
L5, L7 (design §2, lines 27, 30, 31, 33). Where this card differs from the plan or the design, the card is right.

## 1. Goal

Prove, with real operating-system processes and the real controller built by `build_app` over the real edges, three
things the in-process tests of `test_claim_slot_line.py` cannot prove: the order of the line across processes, that a
killed waiter costs nothing, and that a stopped (frozen) waiter is passed after its patience and keeps its place for
when it wakes. Tests only; no file of `unlit/` changes. This is the last proof before a run uses the line.

Two new files, nothing else:

- `tests/modules/resources/application/line_asker.py`: a program (the child).
- `tests/modules/resources/application/test_claim_slot_processes.py`: the three tests (the parent).

`uv run xarch where` places both in the integration tier of module `resources` (the explore step ran it).

## 2. Inherited constraints

- L1, order (design §2, line 27): while a step waits in line, no step refused after it starts before it, unless L4
  applies.
- L4, bounded in asks (line 30): a place is refused `line` at most `min(2 x places ahead, 12)` asks in a row without
  the line moving; the count starts again from 0 when the number ahead falls (`LINE_PATIENCE = 2`,
  `LINE_PATIENCE_MAX = 12`, `unlit/modules/resources/application/logic/slot_grant.py:1-5`; the reset is
  `LineService.standing`).
- L5, a dead waiter costs nothing (line 31); design §5 scenario 9 (line 386) and §6 row "A dead waiter" (line 413):
  the kernel frees the ticket's lock; the next ask that counts it does not count it.
- L7, one place per wait, given up on a grant (line 33); design §4.5 (lines 259-301): the place is given up after the
  slot is held.
- Scenario 3 (line 380): one slot frees, the later refused ask first and read `line`, the first is granted.
- Scenario 10 (line 387) and §6 row "A frozen waiter" (line 414): B is refused `line` twice, then granted; A keeps its
  place for when it wakes.
- Contract (design §4.6, lines 303-336): `ClaimSlot(kind, ceiling, place)`, `NEW_PLACE = 0`,
  `SlotWithheld.place` is the place to name at the next ask, `LeaveLine(place)` answers `LineLeft()`;
  `ReleaseSlot(hold)` answers `SlotReleased()` (exports of `unlit.modules.resources.contract`).
- `fixed` mode reads no clock and no sample: `GovernorService.claim` goes straight to `_take` with `short=False`
  (`unlit/modules/resources/application/services/governor_service.py:83-84`).
- Repository rules (`CLAUDE.md`, card rules): no `#` comments in `tests/` (tool directives aside); docstrings state the
  contract only; nothing added to `tests/fakes/`, no fake or stand-in for the line; no existing test or helper edited;
  no sleep, no wall clock; temporary files only under `tmp_path`; `TMPDIR` never set; nothing written in `/tmp` or
  `/dev/shm` by name; no at sign before a name in test text; no file of `unlit/`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml` or `uv.lock` touched.

## 3. The child: `line_asker.py`

Invocation: `python -m tests.modules.resources.application.line_asker <data_dir> <config_dir> <host_root>`, run with
the repository root as working directory (`tests/` has no `__init__.py`; the module path resolves only from there).

Must:

1. Build the app once at start: `build_app(Settings(data_dir=Path(argv[1]), author=None, resources=True,
   config_dir=Path(argv[2]), host_root=Path(argv[3]), temp_dir=Path(argv[1])))`, `edges` left out so the real edges
   are used (`unlit/bootstrap/app.py:272`, `unlit/bootstrap/settings.py`). Every folder is given; no default of
   `Settings` that points outside the test's `tmp_path` is used (`host_root` defaults to `/`, `temp_dir` to `/tmp`).
   It talks only to `app.resources` (`ResourcesController`).
2. Keep two values: the place to name (starts at `NEW_PLACE`) and the hold of the last grant.
3. Read standard input one line at a time; strip each line; end the program, exit status 0, at end of input.
4. Answer each command with exactly one line on standard output, written with `sys.stdout.write(...)` and then
   `sys.stdout.flush()` (`ruff` rule T20 refuses `print`; no `noqa` is added):
   - `claim`: `resources.claim(ClaimSlot("gate", None, place))`.
     - `SlotGranted`: answer `granted`; remember its `hold`; the place to name becomes `NEW_PLACE` again.
     - `SlotWithheld`: answer its `reason` as given (for example `limit`, `line`, `busy`); the place to name becomes
       its `place`.
     - Any other answer (`SlotRefused`): answer a line that is neither `granted` nor a reason above (for example
       `refused <reason>`), so the parent's assertion fails and names it.
   - `release`: `resources.release(ReleaseSlot(hold))`; answer `done`.
   - `leave`: `resources.leave(LeaveLine(place))`; answer `done`.
   - Any other line: answer `unknown <line>`, so a mistyped command in the parent fails instead of hanging.
5. Import nothing of `tests.fakes`, directly or through another helper: not `host_files.py`, not `wired.py`, not
   `conftest.py` of this folder. A killed child must leave no sandbox behind. Its imports are the standard library,
   `unlit.bootstrap.app`, `unlit.bootstrap.settings` and `unlit.modules.resources.contract`.
6. Module docstring: the contract above (arguments, commands, answers, end of input), nothing else.

## 4. The parent: `test_claim_slot_processes.py`

Shared set-up (module-level helpers with contract docstrings, or one fixture):

- Folders, all under `tmp_path`: `data/`, `config/`, `host/` (`host/` stays empty; in `fixed` mode the host facts are
  read but nothing depends on them, and `FolderHostReader` answers `None`/`()` for missing files).
- The machine file `config/config.toml` holds the text of `fixed(2, 1)` of `host_files.py`:
  `version = 1`, `[resources]`, `mode = "fixed"`, `agents_max = 2`, `gates_max = 1` (one gate slot machine-wide).
  The parent may import `fixed` from `host_files.py` (only the child must avoid `tests.fakes`) or write the text
  inline.
- `start()`: `subprocess.Popen([sys.executable, "-m", "tests.modules.resources.application.line_asker", data,
  config, host], stdin=PIPE, stdout=PIPE, stderr=PIPE, text=True, cwd=<repository root>)`; the repository root is
  `Path(__file__).parents[4]`. The environment is inherited unchanged.
- `ask(child, command) -> str`: write `command + "\n"`, flush, read one line from the child's output and answer it
  stripped. When the read gives end of file (the child died or closed its output), the child is killed and reaped and
  the test fails with `pytest.fail` carrying the child's error output. No read waits on a deadline; a test never
  hangs on a dead child.
- Every child a test starts is killed (`SIGKILL`) and reaped (`wait()`) in a `finally`, also when an assertion fails,
  and its pipes are closed; a stopped child too, since `SIGKILL` ends a stopped process. A child already reaped by the
  test is not reaped twice in a way that raises.
- Each test runs its asks one after another; the order of the writes is the order of the asks. No sleep, no clock.

Notation below: `X`, `A`, `B`, `C` are children; `A: claim -> limit` means `ask(A, "claim") == "limit"`.

### 4.1 `test_three_processes_get_the_slot_in_the_order_they_were_refused` (L1, L4, L7; scenario 3)

| Step | Ask | Answer |
|---|---|---|
| Given | `X: claim` | `granted` |
| | `A: claim`, then `B: claim`, then `C: claim` | `limit` each |
| When | `X: release` | `done` |
| Then | `C: claim` | `line` |
| | `B: claim` | `line` |
| | `A: claim` | `granted` |
| When | `A: release` | `done` |
| Then | `C: claim` | `line` |
| | `B: claim` | `granted` |
| When | `B: release` | `done` |
| Then | `C: claim` | `granted` |

After each release the last refused asks first and reads `line`; the slot goes A, B, C. C's second `line` is due to
the reset of L4: after A left, one place is ahead of C, fewer than the two at its last count, so its count starts from
0 again.

### 4.2 `test_a_killed_first_in_line_is_passed_at_the_next_ask` (L5; scenario 9)

| Step | Ask | Answer |
|---|---|---|
| Given | `X: claim` | `granted` |
| | `A: claim`, then `B: claim` | `limit` each |
| When | `A` is sent `SIGKILL` and reaped (`wait()` returns `-SIGKILL`) | |
| | `X: release` | `done` |
| Then | `B: claim` | `granted` |

B is granted at its very next ask: A's ticket is not counted, so nobody stands ahead of B.

### 4.3 `test_a_stopped_first_in_line_is_passed_after_two_asks_and_is_first_again_when_it_wakes` (L4, L1; scenario 10)

| Step | Ask | Answer |
|---|---|---|
| Given | `X: claim` | `granted` |
| | `A: claim`, then `B: claim` | `limit` each |
| When | `A` is sent `SIGSTOP` while it waits for its next command; `os.waitpid(A.pid, os.WUNTRACED)` reports it stopped (`os.WIFSTOPPED`) | |
| | `X: release` | `done` |
| Then | `B: claim` three times | `line`, `line`, `granted` |
| When | `A` is sent `SIGCONT` | |
| | `B: release` | `done` |
| Then | `B: claim` (a new wait, `NEW_PLACE`) | `line` |
| | `A: claim` | `granted` |

A stopped process still holds its ticket's lock, so it stays live and ahead: B yields `2 x 1` asks, then is granted
(L4). A keeps its place while stopped; when it wakes it is ahead of B's new place and is granted at once.

## 5. Tests and their tier

| Test | Tier | Why this tier |
|---|---|---|
| 4.1 | integration, module `resources` | Real controller wired by `bootstrap`, real flock edges, several real processes on one machine; only processes prove order across separate lock holders. |
| 4.2 | integration, module `resources` | A kernel-freed lock on `SIGKILL` cannot be made in one process. |
| 4.3 | integration, module `resources` | A frozen holder that keeps its lock needs a real `SIGSTOP`ped process. |

The three tests are three functions, as the card names them; each is one fixed sequence of asks, so the Given / When /
Then rows are the steps above rather than `pytest.param` rows (the sequences share no shape a table would hold). The
existing autouse fixture `_empty_sandbox` of this folder's `conftest.py` runs for the parent and is harmless; no
test uses the sandbox's paths.

## 6. Out of scope

- `agent` slots, `adaptive` mode, the memory check, the in-process fallback (card 1.9 covers adaptive mode).
- The step's wait, `SlotWaitService` naming a place (card 2.2, plan card 11); `ResourcesStepSlots` (card 2.1, plan
  card 10); the README (card 3.1, plan card 13).
- `leave` is offered by the child for completeness but no test here needs it; scenarios 7, 8, 22 are proved in-process
  by `test_leave_line.py`.
- Any change of `unlit/`, of `tests/fakes/`, of existing tests or helpers, of `tests/recordings/`.

## 7. Stop conditions (stop and report, change nothing to get past them)

- `uv run xarch check --strict` or `uv run xarch where` refuses the child's imports or `subprocess`/`signal` in this
  folder: report what they say; do not move the tests to another tier.
- Building the app over the real edges reads or writes anything outside the three folders given (check the wiring of
  `build_app`, `_resources` and `real_edges`; any path from `HOME`, `/tmp` or the real `unlit` data folder is a stop).
- A test shows a defect of the line: report it with the failing test; change no code of `unlit/`.
- An existing test fails: report it; do not adapt it.
- The change passes 350 lines by `git diff -M --numstat` (specs and plans not counted). Split: the child and test 4.1;
  then 4.2 and 4.3.

## 8. Size and verification

About 195 lines (120 x 1.6), limit 300. In a step run only:
`uv run pytest -q tests/modules/resources/application/test_claim_slot_processes.py`, `uv run ruff check`,
`uv run xarch check --strict`. The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`,
`uv run xarch check --strict`.

## 9. Review focus (inputs no listed test pins)

1. A child that dies at start (an import error, a wrong working directory): `ask` must fail the test with the child's
   error output, never hang. Pin: the parent's EOF path is the only way a dead child is read; a reviewer checks it
   kills, reaps and reads standard error after the read gives `""`.
2. An assertion that fails while a child is stopped: the `finally` must still end it (`SIGKILL` works on a stopped
   process) and reap it, leaving no zombie or frozen process on the machine.
3. A child whose standard error fills its pipe while the parent waits on standard output: the child writes nothing to
   standard error in normal use; only on a crash, after which its output closes and the parent reads standard error.
4. `os.waitpid(pid, os.WUNTRACED)` reports the stop but does not reap: the later `wait()` in the `finally` must still
   reap the child; nothing calls `waitpid` without `WUNTRACED` before it.
5. Several tests run in parallel under `pytest-xdist`: each test's folders are its own `tmp_path`, so no two tests
   share a governor folder or a line.
