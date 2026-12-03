# 03.4.3.3 workflow: the board adapter over the board module

Card `3f7d3404`, story S3 (the board) of phase 03 milestone 4. Blocked by `5c5fda84` (03.4.3.2, the harness lock use
case), which is merged into this branch, as is `6cd37fc7` (03.4.3.1, `BoardPort`, the fake and the rollup).

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**): sections 3 to
  7 (l. 50-136) bind this card; section 4 (l. 80-94) is its subject: "The adapter over the `board` module's controller
  lands in a later card, with the tests that `am` ran against the real `brd` binary (`test_board`'s `brd` tier, about
  70) reshaped into tests of the adapter against the real board module" (l. 86-88); `argv` and `exit_code` are dropped
  (l. 92-94).
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**), sections 5 to 7 (l. 95-205):
  "The board is reached in-process ... adapters over the board's controller that implement the six operations and the
  write lock" (l. 155-158); `am`'s `brd`-tier tests "are reshaped into tests of those adapters against the board
  module" (l. 159-160); the engine speaks as `unlit` (l. 112-117).
- `docs/project/board-contract.md`: the six operations (section 3), the one error (section 4), the write lock
  (section 5), the fake (section 6).
- `docs/superpowers/specs/03-4-3-1-workflow-6cd37fc7.md` (the port and the fake) and
  `docs/superpowers/specs/03-4-3-2-harness-5c5fda84.md` (the lock use case, its section 4: the lock is taken by the use
  case and `LockHeld.lock` is a handle to a lock already held).
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md`,
  `docs/project/engine-deviations.md` (for the section style).

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`): `src/agent_manager/board.py`
(396 lines) and `tests/test_board.py` (70 test functions); `tests/steps/test_rollup.py:640-735` for the lock tests this
card closes. Read it, never edit it, never import it.

## 1. What this card delivers

1. **The adapter** `BoardModuleBoard` (`unlit/modules/workflow/adapters/board_module_board.py`), implementing
   `BoardPort` over the `board` module's controller (`show`, `tree`, `update`, `add_comment`, `list_comments`) and, for
   `write_lock`, the `harness` module's `hold_project_lock` use case. It names no other module except their
   `contract/` packages, and declares private `Protocol`s for the little it calls, as
   `unlit/modules/board/adapters/projects_current_project.py` does for `projects`.
2. **One new error** `BoardLockError` in `unlit/modules/workflow/domain/errors.py`: how a failure to take the board's
   write lock reaches a caller of the port (section 4.3), never a `BoardError`. The port's `write_lock` docstring says
   so.
3. **The fake follows the real board** where they differ today (section 4.6): `set_status` refuses a status outside
   the board's vocabulary, and `blocked_by` is ascending by id.
4. **Wiring**: `build_app` builds one `BoardModuleBoard` over the app's `BoardController`, `HarnessController` and
   `LocalFiles`, and `App` carries it as `workflow_board`.
5. **Tests**: a unit test of the adapter's translation over stubs; an acceptance test of the wired adapter against the
   real board module and the real lock, whose contract table repeats the fake's contract table case for case under the
   same ids (section 6.3); new cases in the fake's contract table.
6. **Docs**: the new map `docs/project/engine-test-map/test_board.md` (every one of the 70 `am` tests); the findings
   and `left` rows of `test_rollup.md`, `steps_seam_rollup.md`, `test_fake_board.md` and `test_locks.md` that name this
   card; the README's milestone 3 Finding 6 mirror of `test_locks.md` Finding 4; two sections of
   `docs/project/engine-deviations.md`; `docs/project/board-contract.md` brought in line with the real board.

## 2. Out of scope

- **The workflow controller use case "write a card's status and roll it up"** and its `contract/` command and result.
  Milestone design §8 (l. 154-155) puts it with S3, and card 03.4.3.1 (§2, l. 39-41 of its spec) deferred it to "S3's
  last card", which this is; but the card's own description does not name it, its shape is what S7 checks against
  `runs`' needs (milestone design §8, l. 152), and no tier can drive it over the real board until a command exists:
  an acceptance test may import only `bootstrap/` and so cannot build a `workflow` contract command. It is left, and
  `test_board.md` records it as a finding closed by the maintainer's call (section 7.1).
  `unlit/modules/workflow/application/controller.py` and `unlit/modules/workflow/contract/` stay untouched.
- **A `workflow` lock port.** Milestone design §3 (l. 64-65) mentions "a lock port over the `harness` module, for the
  board's write lock"; `BoardPort.write_lock` already is that port for the board, and a second Protocol would have no
  application user (the dead-code guard refuses it). The git lock of S1 brings its own if it needs one.
- **The `harness` module.** `HoldProjectLock` is used as it is; `LockTimeoutError` stays in `harness/domain/`
  (section 4.3 explains why the adapter does not need it).
- **The `board` module.** Its controller, contract, wording and statuses are used as they are.
- `cli/` commands, `runs` code, `census` (milestone 5), the outbox flush (milestone 5), `runs`' own board port.
- Milestone 4's section of `docs/project/engine-test-map/README.md` (story S7). The README is edited only in milestone
  3's Finding 6, which mirrors `test_locks.md` Finding 4.
- `tests/scenario/` (frozen) and the steps seam: `steps.json` has no board step beyond `rollup`, whose map
  (`steps_seam_rollup.md`) exists; this card brings no step and replays no case. It only closes that map's Finding 1.

## 3. Inherited constraints

- Placement follows the profile; every path below was checked with `uv run xarch where` (milestone design §3,
  l. 52-53). `workflow/adapters/` may import its own `adapters/`, `application/ports/`, `domain/`, `kernel/`, `infra/`
  and any module's `contract/`; it may not call `Path.cwd`, `Path.resolve`, `os.environ` (its `uses.never`).
- Another module is reached only through its `contract/` by an adapter over its controller (milestone design §3,
  l. 76-79; §5, l. 98-101; phase design §6, l. 132-137 and l. 155-158).
- `BoardError` has no `argv` and no `exit_code` (milestone design §4, l. 92-94; deviation already recorded).
- "Every failure of an operation is a `BoardError`"; "a failure to take [the write lock] is ... never a `BoardError`"
  (`unlit/modules/workflow/application/ports/board.py`); board contract §4-5.
- The engine speaks as `unlit` (phase design §5, l. 112-117): where `am` wrote `brd` in a message, write `unlit`.
- No `#` comments; contract-only docstrings (`CLAUDE.md`).
- Tests in the tier their folder gives them (`docs/project/testing.md` §1); no test reaches a private name; nothing
  skipped; no wall clock (`tests/architecture/test_no_wall_clock.py`): a thread is joined, or an event waited on, with a
  hang guard only, never compared with a duration.
- Every non-`left` map row names a test that exists; every Findings entry ends with its closing (milestone design §7,
  l. 126-131).
- Never loosen the profile, a guard, a gate or an existing test. If a rule blocks the work, stop and say so.

## 4. Observable behaviour

### 4.1 Construction and the directory of a call

```python
class BoardModuleBoard:
    def __init__(self, board: _Board, harness: _Harness, paths: _Paths, lock_timeout: float | None = None) -> None: ...
```

- `_Board` declares `show(ShowCard) -> ShowCardResult`, `tree(ShowTree) -> ShowTreeResult`,
  `update(UpdateCard) -> UpdateCardResult`, `add_comment(AddComment) -> AddCommentResult`,
  `list_comments(ListComments) -> ListCommentsResult` (all from `unlit.modules.board.contract`).
- `_Harness` declares `hold_project_lock(HoldProjectLock) -> HoldProjectLockResult` (`unlit.modules.harness.contract`).
- `_Paths` declares `real_path(path: Path) -> Path` (the shape of `unlit/infra/files.py`'s `LocalFiles.real_path`).
- `lock_timeout` is the wait handed to every `HoldProjectLock`; `None` is the harness's default wait.

The directory of every call is `paths.real_path(repo_dir)` when `repo_dir` is given, and `paths.real_path(Path("."))`
(the working directory at the time of the call) when it is `None`. That resolved path is the `cwd` of every board
command and the `repo_dir` of every `HoldProjectLock`. The adapter resolves through `_Paths` because its part may not
call `Path.resolve` or `Path.cwd`.

### 4.2 The six operations

Every board answer is translated by a `match` over its result union; every variant is handled, and every failure
becomes `BoardError(message, error_type=...)` with the wording of the `unlit` command line for the same result
(`unlit/cli/commands/board.py`, `unlit/cli/commands/comments.py`), so the port, the fake and `unlit` say the same
thing. The adapter cannot import `cli/`, so it holds those strings itself.

| Operation | Board command | Success |
|---|---|---|
| `show(card_id)` | `ShowCard(dir, card_id)` | `Shown(detail)` → `Card` (below) |
| `tree(card_id)` | `ShowTree(dir, card_id)` | `Grown((tree,))` → `CardNode` of `tree` |
| `roots()` | `ShowTree(dir, None)` | `Grown(trees)` → `[CardNode, ...]` in the board's order; `()` gives `[]` |
| `set_status(card_id, status)` | `UpdateCard(dir, card_id, None, None, status, None, False)`, sent while holding the write lock (4.3) | `Updated(detail)` → `Card` |
| `comment_add(card_id, body, author="unlit")` | `AddComment(dir, card_id, body, author)` | `Commented(comment)` → `comment.id` |
| `comment_list(card_id)` | `ListComments(dir, card_id)` | `Thread(comments, _)` → `[BoardComment(id, body, author), ...]` in the board's order |

Record translation:

- `Card(id=c.id, title=c.title, status=detail.status, parent_id=c.parent_id, description=c.description,
  blocked_by=[b.id for b in detail.blockers], created_at=c.created_at)` where `c = detail.card`. `status` is the derived
  status (`blocked` included), never the stored one. `blocked_by` keeps the board's order (ascending by id) and every
  blocker kind (card, issue, document, not found).
- `CardNode` likewise from a `CardTree` (`tree.card`, `tree.status`, `tree.blockers`), with `children` translated
  recursively in the board's order (oldest first). No `parent_id`.
- `BoardComment.body` is `Comment.body` exactly as stored, never the `rendered` text.

Failures (each a `BoardError`; `{x}` is the variant's field):

| Operation | Variant | `message` | `error_type` |
|---|---|---|---|
| all | `Outside(start)` | ``no registered project at or above {start}; run `unlit init` there`` | `ProjectNotFoundError` |
| `show` | `Missing(card_id)` | `no card, issue, or document with id {card_id}` | `CardNotFoundError` |
| `show` | `Viewed(_)`, `Displayed(_)` (an issue's or a document's id) | `no card with id {the card_id asked}` | `CardNotFoundError` |
| `show` | `Escaped(path, root)` | `{path} is outside the project root {root}` | `PathOutsideProjectError` |
| `tree`, `roots`, `set_status` | `Missing(card_id)` | `no card with id {card_id}` | `CardNotFoundError` |
| `tree`, `roots`, `set_status` | `Foreign(card_id, owner)` | `no card with id {card_id} in this project; it belongs to project {owner.name} ({owner.id})` | `CardNotFoundError` |
| `tree` | `Grown(trees)` with `len(trees) != 1` | `unlit tree {card_id} returned {len(trees)} where exactly one root was expected` | `None` |
| `set_status` | `Derived()` | `status cannot be set to 'blocked' directly; it is derived` | `InvalidStatusError` |
| `set_status` | `Invalid(status)` | `invalid card status {status!r}; use one of todo, in_progress, done, merged, canceled, archived` | `InvalidStatusError` |
| `set_status` | `Cyclic(card_id, parent_id)` | `setting {card_id}'s parent to {parent_id} would create a cycle` | `CycleError` |
| `comment_add`, `comment_list` | `Nowhere(entity_id)` | `no entity with id {entity_id}` | `EntityNotFoundError` |
| `comment_add`, `comment_list` | `Alien(entity_id, kind, owner)` | `no {kind} with id {entity_id} in this project; it belongs to project {owner.name} ({owner.id})` | `CardNotFoundError`, `IssueNotFoundError` or `DocumentNotFoundError` by `kind` |
| `comment_add` | `Anonymous()` | `no comment author; pass --author or set $UNLIT_AUTHOR` | `NoAuthorError` |
| `comment_add` | `Mute(kind)` | `{kind}s can't be commented on` | `NotCommentableError` |
| `comment_add` | `Blank()` | `comment body is empty` | `EmptyCommentError` |

Facts the tests pin (the planner checks each against the real controller, and a difference is a finding of
`test_board.md`, never a silent change of the fake):

- The card is checked before the status and the body: an unknown card set to `blocked` is `CardNotFoundError`; an empty
  body on an unknown card is `EntityNotFoundError` (`card_service.update`, `comment_service.add`).
- A whitespace-only body is `Blank` (`comment_service.add`: `not body.strip()`).
- `set_status` with the status a card already has is a success each time.
- Reads (`show`, `tree`, `roots`) and the comment operations take no lock.

### 4.3 The write lock

`write_lock(repo_dir)` returns a context manager. Entering it (on the entering thread) asks
`harness.hold_project_lock(HoldProjectLock(dir, "board", lock_timeout))`:

| Answer | On entry | On exit |
|---|---|---|
| `LockHeld(lock)` | enters `lock`; binds `None` | leaves `lock` once (one level of the hold released), on a normal exit and on an exception; the body's exception propagates unchanged |
| `LockTimedOut(path, timeout)` | raises `BoardLockError("timed out after {timeout}s waiting for the lock {path}", kind="LockTimeoutError")`; nothing held | |
| `LockRefused(kind, message)` | raises `BoardLockError(message, kind=kind)` (for example `LockOrderError` when the thread holds a different project lock); nothing held | |

- Reentrancy, exclusion across threads and processes, and one lock per resolved repository are the harness lock's
  (`ProcessLock`, `test_locks.md`); the adapter adds no layer of its own. A nested `write_lock` on the same thread asks
  `hold_project_lock` again and gets one more level, so a rollup's `set_status` inside its walk does not wait on itself.
- `set_status` enters `self.write_lock(repo_dir)` around `UpdateCard`: the command is sent only once the lock is held,
  and a `BoardLockError` on entry means no command is sent.
- `BoardLockError` is not a `BoardError`. Its message for a timeout is the text of `am`'s and the harness's
  `LockTimeoutError`, and its `kind` names `am`'s class, so a caller that printed that text prints the same text.

```python
class BoardLockError(RuntimeError):
    """The board's write lock was not taken, and nothing is held: `kind` names the lock's failure
    (`LockTimeoutError` when the wait ran out, or the class name of the error that refused it), `message` says why;
    `str(error)` is exactly `message`."""

    def __init__(self, message: str, *, kind: str) -> None: ...
```

The port's `write_lock` docstring changes its last sentence to: "A failure to take it is raised as a `BoardLockError`
on entry, holding nothing, never as a `BoardError`."

Why not the harness's `LockTimeoutError`: it lives in `harness/domain/`, which `workflow` may not import, and the
harness contract answers a timeout as the result `LockTimedOut` (card 03.4.3.2, its section 4). Raising a `workflow`
error keeps the board contract's rule (a lock failure is not a `BoardError`) without a change to another module's
contract. Recorded as a deviation (section 7.3).

### 4.4 Wiring

- `App` gains `workflow_board: BoardModuleBoard`.
- `build_app` builds `BoardModuleBoard(board, harness, files)` with the `BoardController`, the `HarnessController` and
  the `LocalFiles` it already builds; `lock_timeout` is left at `None` (the harness's ten minutes).
- Nothing else changes; no `cli/` command reaches it. It is the board the workflow controller of a later card takes.

### 4.5 What the board does that the fake did not (decided here)

| Case | Real board | Fake before | Decision |
|---|---|---|---|
| `set_status` to a value outside `todo`, `in_progress`, `done`, `merged`, `canceled`, `archived` (exact, case-sensitive), other than `blocked` | `Invalid` → `InvalidStatusError`, the message of 4.2 | stored | the fake refuses it as the board does, after the unknown-card and `blocked` checks, recording no write |
| `blocked_by` with two or more blockers | ascending by id | insertion order | the fake answers ascending by id (`show` and `tree`) |
| `show` of an issue or a document id | `Viewed` / `Displayed` | no such entity in the fake | the adapter refuses (4.2); the fake has only cards, so it already answers `CardNotFoundError`, with `show`'s message: the adapter's message `no card with id {id}` differs from the fake's `no card, issue, or document with id {id}`, and that is pinned only on the adapter side (the fake cannot hold an issue) |
| a blocker id the board does not hold | cannot be seeded: `unlit block` refuses an unknown blocker | ignored | fake-only case, kept |
| a comment body with `[[card-id]]` | stored unchanged; the board also indexes the link as a ref | stored unchanged | only the body is in the contract; the ref is the board's own record, invisible through the port |

The existing fake case `set_status stores any status but blocked` (`merged`) stays and is renamed
`set_status stores a status of the board's vocabulary`; the map row naming it (`test_fake_board.md`, `## Added`) is
renamed with it. Nothing is loosened: every existing assertion still holds.

## 5. Where each piece lives (checked with `xarch where`)

| Path | Part / tier | Holds |
|---|---|---|
| `unlit/modules/workflow/adapters/board_module_board.py` | adapters | `BoardModuleBoard`, private `_Board`, `_Harness`, `_Paths` |
| `unlit/modules/workflow/domain/errors.py` | domain | `BoardLockError` |
| `unlit/modules/workflow/application/ports/board.py` | ports | the `write_lock` docstring only |
| `unlit/bootstrap/app.py` | bootstrap | `App.workflow_board`, its construction |
| `tests/fakes/fake_board_port.py` | fake | the status vocabulary, `blocked_by` ascending |
| `tests/modules/workflow/adapters/test_board_module_board.py` | unit | 6.1 |
| `tests/modules/workflow/domain/test_errors.py` | unit | 6.2 |
| `tests/modules/workflow/application/ports/test_board.py` | integration | 6.4 |
| `tests/acceptance/test_workflow_board.py` | acceptance | 6.3 |

The planner re-runs `uv run xarch where` on each path before creating it.

## 6. Tests

Every test names its tier and why. None waits on the wall clock; none reaches a private name; none is skipped.

### 6.1 `tests/modules/workflow/adapters/test_board_module_board.py`, unit tier

Why unit: it proves an adapter's translation by handing it stubs of what it wraps (`xarch where` names the tier; the
pattern is `tests/modules/board/adapters/test_projects_current_project.py`). It imports only the adapter, `workflow`'s
domain, and the `board` and `harness` contracts, whose result values it builds as the stubs' answers. No fakes.

Stubs, defined in the test file: a board stub answering each of its five methods with a result given per test and
recording every command; a harness stub answering `hold_project_lock` with a given result and recording each command,
whose `LockHeld` handle records `entered` and `exited` (and the exception type it exited with); a paths stub whose
`real_path` maps `Path(".")` and given paths to fixed resolved paths and records its calls. The board stub also
records, for each command, whether the harness stub's handle was entered and not yet exited at that moment.

Cases:

1. **Success translation**, a table (`given` board answer, `when` the port call, `then` the record): `show` of
   `Shown` → the full `Card` (derived status `blocked`, two blockers → their ids in the board's order, `created_at`
   carried, `description=None` kept, `parent_id=None` for a root); `tree` of `Grown((tree,))` with two levels of
   children → the nested `CardNode`s in order, no `parent_id`; `roots` of `Grown(())` → `[]`; `roots` of
   `Grown((a, b))` → two nodes in order; `set_status` of `Updated` → the `Card`; `comment_add` of `Commented` → the
   comment's id; `comment_list` of `Thread` with two comments and different `rendered` text → the stored bodies and
   authors in order.
2. **Failure translation**, a table with one row per (operation, variant) of the failure table of 4.2, each asserting
   the `BoardError`'s `(type, message, error_type)`; `tree` of `Grown(())` and of `Grown((a, b))` (the `am` test
   `test_tree_requires_exactly_one_root`); `show` of `Viewed` and of `Displayed`.
3. **The directory**: with `repo_dir=Path("rel/x")`, every operation's command carries `real_path(Path("rel/x"))`;
   with `repo_dir=None`, it carries `real_path(Path("."))`; `real_path` is asked at each call (two calls, two asks).
4. **The author**: `comment_add` without `author` sends `AddComment(..., author="unlit")`; with `author="reviewer"`
   sends `"reviewer"`. The body reaches the command byte for byte (the hostile body of 6.3's case).
5. **The write lock**: `write_lock(repo_dir)` asks `HoldProjectLock(<resolved>, "board", <lock_timeout>)` on entry and
   not before (building the context manager asks nothing); `lock_timeout=0` is passed as `0`; the handle is entered
   once and exited once; a `ValueError` in the body propagates and the handle is exited once; `LockTimedOut(path, 2.5)`
   raises `BoardLockError` with `kind == "LockTimeoutError"` and the timeout text, and it is not a `BoardError`;
   `LockRefused("LockOrderError", "m")` raises `BoardLockError("m", kind="LockOrderError")`; two nested `write_lock`s
   ask the harness twice and exit both handles.
6. **`set_status` under the lock**: the board stub records that `UpdateCard` was sent while the handle was held; the
   handle is exited after the answer, also when the answer is a failure (`Missing`); when the harness answers
   `LockTimedOut`, `BoardLockError` is raised and no `UpdateCard` is sent.
7. **No lock for the rest**: `show`, `tree`, `roots`, `comment_add` and `comment_list` ask the harness nothing.

### 6.2 `tests/modules/workflow/domain/test_errors.py`, unit tier

One new test: `BoardLockError("m", kind="LockTimeoutError")` has `str == "m"`, `.message == "m"`,
`.kind == "LockTimeoutError"`, and is not an instance of `BoardError`.

### 6.3 `tests/acceptance/test_workflow_board.py`, acceptance tier

Why acceptance: it is the only tier that may build the app with `bootstrap/`, and so the only one where the adapter
runs over the real board module and the real lock (unit tests may not touch another module's controller; integration
tests take fakes for ports; `tests/soak/` is outside `uv run pytest -q`). **Call:** the tier's litmus asks for one
command run with its arguments; no command reaches `workflow` before milestone 5, so this test drives the wired
`app.workflow_board` directly, as `tests/acceptance/test_store.py` drives `build_app(settings).store`. It imports only
`unlit.bootstrap` (and the standard library and `pytest`); it seeds the board through the `unlit` command line
(`init`, `add`, `update --status`, `block --by`, `comment add --author`) with `CliRunner` over the same `App`, in a
project folder made under `tmp_path` with `monkeypatch.chdir`; card ids are the ids the board answers, kept by name in
the test. A `BoardError` is caught as `RuntimeError` and checked by `type(error).__name__ == "BoardError"`, `.message`
and `.error_type` (the class is not importable here); likewise `BoardLockError`.

**The contract table, real side.** Three table tests named after the fake's, `test_the_real_board`,
`test_the_real_board_refuses`, `test_the_real_board_records_writes`, plus standalone tests, each case carrying **the
same `id` as the fake's case it repeats** (`tests/modules/workflow/application/ports/test_board.py`). A case's `given`
is seeding by name, its `when` a port call by name, its `then` the expected answer with names standing for the board's
ids. Where the fake asserts `fake.writes`, the real side asserts what `show` and `comment_list` read back afterwards.
The cases that run on both boards:

- `test_the_fake` / `test_the_real_board`: `show returns the seeded card` (all fields; `created_at` is what `unlit add`
  answered), `show keeps the blocked_by ids`, `tree nests children in creation order`, `a tree node carries no parent
  id`, `roots lists every top-level card with its children`, `roots of an empty board is empty`, `a card behind an
  unfinished blocker reads blocked`, `a card under a blocked parent reads blocked`, `a card behind a finished blocker
  reads todo`, `a stored status other than todo is kept behind an unfinished blocker`, `the tree shows the derived
  status`, `a parent blocked by its own child reads blocked`, `a child under a parent blocked by it reads blocked`,
  `comment_list of a card with no comments is empty`, and the new `blocked_by lists the ids ascending`.
- `test_the_fake_refuses` / `test_the_real_board_refuses`: all eleven of today's cases, and the new `set_status to a
  status outside the board's vocabulary` (`"shipped"`). The real side also asserts nothing changed (the card's status,
  its comments).
- `test_the_fake_records_writes` / `test_the_real_board_records_writes`: all five (with the renamed vocabulary case).
- Standalone, same names with `fake` replaced by `real board` where the name holds it: `test_a_refused_write_changes_nothing`,
  `test_comment_add_returns_a_new_id_and_lists_after_seeded_comments` (the seeded comment by `unlit comment add
  --author reviewer`), `test_writes_are_kept_in_call_order_across_kinds` (read back), `test_a_comment_body_reaches_the_board_byte_for_byte`
  (the fake's body, and `am`'s long hostile body of `test_a_long_hostile_body_round_trips_exactly_through_stdin`; no file
  the body names is created), `test_the_default_comment_author_is_unlit`.
- Fake-only, listed in `test_board.md` with the reason: `children are ordered by created_at, not insertion` (the board
  stamps from the clock; the test cannot set `created_at`), `a blocker not on the board is ignored` (the board refuses an
  unknown blocker), the seeding and lock-recording tests (`test_seeding_*`,
  `test_the_write_lock_*`, `test_a_lock_error_*`, `test_calls_say_*`, `test_call_dirs_*`: they test the fake's own
  instruments).
- Real-only (the fake has no project and no issue): `show outside a project`, `tree outside a project`, `roots outside a
  project`, `set_status outside a project` (a folder under `tmp_path` no project owns → `ProjectNotFoundError`);
  `show of an issue is refused` (an issue opened through the `unlit issue` command group; the planner checks the subcommand);
  `the working directory is the board when repo_dir is none` (`monkeypatch.chdir` into the project; `show` without
  `repo_dir`); `a later show sees a write made through the command line` (no cache); `nothing but status is written`
  (`am` `:619`: the tree read through `roots` before and after two `set_status` calls is identical but for the card's
  status; `updated_at` is not in the record).

If a real-side case answers differently from the fake (a message, an order, a derived status), the planner stops and
reports it: the fix is to the fake or the adapter, decided in the plan, never by dropping the case.

**The lock, real side.** A child process stands in for a second engine on the same project: it runs
`sys.executable -c <script>` with the same data folder, builds its own app with `build_app(Settings.from_env(...))`
inside the script (the script is text, not an import of the test), and either holds `app.workflow_board.write_lock(dir)`
(prints `held`, waits for a line on stdin, prints `released`) or probes once with
`app.harness.hold_project_lock(HoldProjectLock(dir, "board", 0))` and prints the result's class name (leaving the
handle at once when held). Order comes from the child's output; threads are joined, and events waited on, with a hang
guard constant only; every child is reaped in a `finally`.

1. `the write lock is the project's cross-process board lock`: inside `with app.workflow_board.write_lock(home)` the
   probe prints `LockTimedOut`; after the block it prints `LockHeld`.
2. `every spelling of the repository is one lock` (`am` rollup `:718`), a table: held through `home / "x" / ".."`,
   through a symlink to `home`, and through `None` with the working directory `home`; each probed at `home` → busy.
3. `the write lock is reentrant and set_status inside it does not wait on itself` (`am` `:479`, rollup `:669`): on a
   worker thread, two nested `write_lock(home)` with a `set_status` inside; the worker finishes (joined with the hang
   guard), the probe is busy while it holds (the worker waits on an event the test sets after probing), and free after.
4. `the lock is free after a board error inside it` (rollup `:710`): `with write_lock(home): show("nope")` raises
   `BoardError`; the probe then prints `LockHeld`.
5. `set_status waits for another process holding the lock and reads do not` (`am` `:491`, `:519`, rollup `:644`): the
   holder child prints `held`; a worker thread starts `set_status(card, "in_progress")`; on another thread `show`,
   `tree` and `roots` complete (joined with the hang guard) and `show` answers `todo`; the holder is released; the
   worker finishes and `show` answers `in_progress`. The determinism of "the update is sent only under the lock" is
   6.1 case 6; this test proves the lock is the cross-process one.

`am`'s `test_a_lone_set_status_refuses_while_another_process_holds_the_board_lock` (`:540`) needs a zero wait, which
the wired adapter does not take (`lock_timeout=None`): it is reshaped as 6.1 cases 5 and 6 (a timeout raises
`BoardLockError` and sends nothing) plus case 1 here (the wired lock is the one another process holds).

### 6.4 `tests/modules/workflow/application/ports/test_board.py`, integration tier (existing)

New cases in the existing tables, over the fake:
- `test_the_fake`: `blocked_by lists the ids ascending` (seed `Y` blocked by `B` then `A` → `["A", "B"]`).
- `test_the_fake_refuses`: `set_status to a status outside the board's vocabulary` (`"shipped"` → the `Invalid`
  message, `InvalidStatusError`, no write); and `MERGED` (a case variant is outside the vocabulary).
- Rename `set_status stores any status but blocked` to `set_status stores a status of the board's vocabulary`.

The rollup service tests (`tests/modules/workflow/application/services/test_rollup.py`) seed statuses such as
`MERGED` and `Canceled` through `add_card`, which keeps storing any seeded status; only `set_status` is tightened. The
planner runs them to confirm.

### 6.5 Not tested, and why

- Bootstrap wiring alone: `bootstrap/` has no tier; 6.3 exercises it.
- The harness lock's own behaviour (back-off, flock, file naming): `test_locks.md`.
- `am`'s argv, process and envelope tests: an in-process board has no argv, no process and no envelope (section 7.1).

## 7. Documentation

### 7.1 `docs/project/engine-test-map/test_board.md` (new)

`Source:` line: `am` at `74cc2a0`, `tests/test_board.py` (70 test functions). Card `3f7d3404`. A paragraph: `am`'s
`board.py` ran the `brd` binary; `BoardModuleBoard` calls the board module in-process, so every test of argv building,
the process, stdin and the JSON envelope is `left` ("an in-process board has no argv" or "... no envelope"). Then
`## Findings`, `## Where each name went` (`board.py`'s `show`/`tree`/`roots`/`set_status`/`comment_add`/`comment_list`/
`write_lock` → `BoardModuleBoard`; `BoardError` → `workflow/domain/errors.py`; `BoardComment`, `Card`, `CardNode` →
`workflow/domain/board.py`; `WRITE_LOCK` → the harness lock's in-process layer; `run_brd`, the `*_argv` builders,
`_decode`, `_validated` → none), `## Tests` (one row per `am` test), `## Added`, and a section `## One contract, two
boards` listing each contract case id with its fake test and its real-board test (or the reason it runs on one side
only).

Verdicts for the 70 (`A` = `tests/acceptance/test_workflow_board.py`, `U` = `tests/modules/workflow/adapters/test_board_module_board.py`):

- `left`, no argv: `:23`, `:27`, `:31`, `:51`, `:57`, `:115`, `:1108`, `:1112`, `:1125`, `:1134`, `:1143`, `:1202`.
- `left`, no process or stdin: `:71`, `:82`, `:96`, `:1157`.
- `left`, no envelope or payload to decode: `:135`, `:163`, `:178`, `:188`, `:194`, `:207`, `:221`, `:856`, `:946`,
  `:1075`, `:1095`.
- `reshaped`, `:105` (runs in the given repo_dir) → `U` case 3; `:148` (the board's own message) → `U` case 2;
  `:229` (extra fields tolerated) → `tests/modules/workflow/domain/test_board.py::test_an_unknown_key_is_ignored`;
  `:380` (exactly one root) → `U` case 2.
- `reshaped` to `A`'s contract tables and standalone tests: `:277`, `:292`, `:299`, `:309`, `:323`, `:334`, `:350`,
  `:359`, `:412`, `:423`, `:439`, `:454`, `:469`, `:620` (no-storage listing part noted as not carried: the board's
  files are the board module's), `:672`, `:710`, `:725`, `:731`, `:762`, `:842`, `:890`, `:903`, `:914`, `:932`,
  `:983`, `:989`, `:1009`, `:1024`, `:1034`, `:1051`, `:1065`.
- `reshaped`, the lock: `:479` → `A` lock 3 and `U` case 5; `:491`, `:519` → `A` lock 5 and `U` cases 6-7; `:540` →
  `U` cases 5-6 and `A` lock 1.
- `left`: `:572` (it runs `brd update` from eight threads, bypassing `board.py`: the board module's own concurrency is
  phase 02's); `:783` (`census` is `runs`', milestone 5; its `roots` part is `:731` and `:762`'s rows); `:1166`
  (`BoardComment` is a pydantic record, not a dataclass; its fields are proved by
  `tests/modules/workflow/domain/test_board.py::test_a_comment_keeps_only_its_id_body_and_author`; verdict `reshaped`
  if the planner judges that the same proof).
- `reshaped`: `:1272` (the fake pinned against the real board) → the `## One contract, two boards` section: each
  case of the fake's table repeated in `A` under the same id.

The planner counts the 70 against `grep -c '^def test_'` and gives each its line number.

Findings (each ending with its closing):
1. The fake and the real board share one contract by **case**, not by **code**: the same case ids run in
   `tests/modules/workflow/application/ports/test_board.py` (integration, over the fake) and
   `tests/acceptance/test_workflow_board.py` (acceptance, over the wired adapter), and the meta-test proves every row
   of `## One contract, two boards` names tests that exist. One table run on both boards is impossible under the
   profile: an acceptance test may import test code only from `tests/acceptance/` and no fake, an integration test no
   bootstrap. A case added to one side and not the other is caught only in review. The maintainer's call.
2. The workflow controller use case "write a card's status and roll it up" (milestone design §8) is not in this card;
   until it lands, the rollup runs over the real board in no test: the rollup's lock use is proved over the fake
   (`test_rollup.md`) and the adapter's lock over the real board (`A`). The maintainer's call (S7 or milestone 5).
3. `show` of an issue's or a document's id is refused by the adapter, where `am` answered it as a card; see
   [engine-deviations.md](../engine-deviations.md). None, by design.
4. A comment body holding `[[card-id]]` also makes a link ref on the real board; the port's records do not show refs,
   and no engine code reads them. None, by design.
5. The wired adapter waits the harness's default ten minutes for the lock; no setting changes it, so a zero wait is
   proved only on the adapter with a stub (`U`). Milestone 5 (the run commands choose the wait).

### 7.2 Other maps

- `test_rollup.md`: Finding 1 rewritten to say what closes it (the adapter's lock is the harness's cross-process lock,
  `A` lock 1-5), ending ``Closed by card `3f7d3404`.``; rows `:644` → `reshaped`, `A`'s lock 5 with
  `S::test_every_board_call_of_a_rollup_is_made_under_the_write_lock`; `:669` → `reshaped`, `A` lock 3; `:710` →
  `reshaped`, `A` lock 4; `:718` → `reshaped`, `A` lock 2 and `U` case 3. Each note says the rollup runs over the fake
  and the lock is proved on the adapter (Finding 2 of `test_board.md`).
- `steps_seam_rollup.md`: Finding 1 closed the same way.
- `test_fake_board.md`: Finding 1 rewritten: the fake is held to the real board case by case (`test_board.md`,
  `## One contract, two boards`), closed by card `3f7d3404`; a new entry for the two fake changes (status vocabulary,
  `blocked_by` order), ending ``Closed by card `3f7d3404`.``; the renamed row, and two `## Added` rows for the new cases.
- `test_locks.md` Finding 4 and its README mirror (milestone 3 Finding 6, second statement): the `workflow` board adapter
  is now a caller and the bootstrap wiring of `HoldProjectLock` is exercised by `A`; the git lock and the outbox flush
  remain. Still `Milestones 4 and 5.`

### 7.3 `docs/project/engine-deviations.md`

Two sections, in the file's style (`am`, `unlit`, differs from, commit, milestone 5):

1. **"The board's write lock fails as `BoardLockError`"**: `am`'s `board.write_lock` raised `LockTimeoutError` (and
   `LockOrderError`) at `with`; `unlit`'s adapter raises `BoardLockError(message, kind)` with the same text and `kind`
   naming `am`'s class. Differs from: no recording; pins: `U`'s write-lock cases and
   `tests/modules/workflow/domain/test_errors.py`'s new test. Milestone 5: a caller catching the lock failure catches
   `BoardLockError`; the printed text is unchanged.
2. **"`show` of an issue or a document is refused"**: `am`'s `brd show <issue-id>` answered the issue, which `board.py`
   validated as a `Card` (an issue has an id, a title and a status); `unlit` answers `BoardError("no card with id
   <id>", error_type="CardNotFoundError")`. Pins: `U`'s `Viewed`/`Displayed` rows and `A`'s `show of an issue is
   refused`. Milestone 5: a run on an issue id fails at the card read.

### 7.4 `docs/project/board-contract.md`

Bring it in line with what is now true, without changing its structure: section 3 (`comment_add`'s default author is
`"unlit"`; `set_status` accepts only the six stored statuses, the board's rule, and the fake refuses the rest as the
board does; whether the board refuses `blocked` and a whitespace-only body is no longer open: it does); section 4 (add
`ProjectNotFoundError` for a directory no project owns and `InvalidStatusError` for an unknown status; `argv` and
`exit_code` are dropped, see the deviations file); section 5 (a lock failure is a `BoardLockError`, not a
`BoardError`); section 6 (the fake refuses a status outside the vocabulary; `blocked_by` ascending by id).

## 8. Plan hand-off

Four tasks, each green on the three gates at its end:

1. **The adapter and its unit test.** `BoardLockError` (and its test, 6.2), the port docstring, `board_module_board.py`,
   `test_board_module_board.py` (6.1). Test-first: the translation tables, then the lock cases. The adapter is unwired
   here; the dead-code guard is satisfied by the unit test reaching it (`xarch check --strict` confirms).
2. **The fake follows the board.** `tests/fakes/fake_board_port.py` (vocabulary, ascending `blocked_by`), the new and
   renamed cases of 6.4, the rollup tests re-run.
3. **The wiring and the acceptance test.** `App.workflow_board` in `unlit/bootstrap/app.py`; 
   `tests/acceptance/test_workflow_board.py` (6.3), the contract table first, then the lock cases.
4. **Docs.** Section 7, naming the commits of tasks 1 to 3.

Review focus for the planner (inputs the tests must not miss):

1. A `with` body that raises: the lock handle is exited once and the exception is not swallowed (unit and acceptance).
2. `set_status` sends nothing when the lock is not had, and releases the lock when the board refuses.
3. `repo_dir=None` means the working directory at the time of the call, not at construction.
4. Every variant of the five result unions is translated; none escapes as anything but `BoardError` (the lock aside).
5. A real-side case that disagrees with the fake is a stop, not a dropped case.
6. The hostile comment body: no shell runs, the body is byte for byte, the file it names is never created.

## 9. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`: all green at the end of every task.
