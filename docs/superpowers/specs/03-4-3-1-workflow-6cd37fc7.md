# 03.4.3.1 workflow: `BoardPort`, the board records, the in-memory fake and the rollup step

Card `6cd37fc7`, story S3 (the board) of phase 03 milestone 4.

Parent designs, read first:

- `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (the **milestone design**), sections 3 to
  7 (l. 50-136) bind this card; section 4 (l. 80-94) is its subject; section 8 (l. 148, l. 154-155) places it.
- `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (the **phase design**), sections 5 to 7
  (l. 95-205).
- `docs/project/board-contract.md` (the **board contract**), all of it: it is the source of the port and of the fake.
- `CLAUDE.md`, `AGENTS.md`, `docs/project/testing.md`, `docs/project/engine-test-map/README.md`.

The `am` source is the pinned checkout `/home/mtts/Code/agent-manager-pin` (commit `74cc2a0`): read it, never edit it,
never import it.

## 1. What this card delivers

1. The board records `Card`, `CardNode`, `BoardComment` and the error `BoardError` of the `workflow` module.
2. `BoardPort`: the six operations and the write lock of the board contract, as a Protocol.
3. `FakeBoardPort` in `tests/fakes/`: an in-memory board that implements the board contract's section 6, with its own
   contract tests (the reshaped `am` `tests/test_fake_board.py`).
4. The rollup rule (`stored_status`, `rollup_status`, the human-terminal predicate, the depth cap) as pure logic, and
   the rollup step (`set_status`: write a card's status and roll it up its ancestors) as a service over `BoardPort`,
   with the reshaped `am` `tests/steps/test_rollup.py`.
5. The replay of the 37 `rollup` cases of `tests/scenario/recordings/seams/steps.json`.
6. Three test-map files (`test_rollup.md`, `test_fake_board.md`, `steps_seam_rollup.md`) and one deviation section.

Why the port lands here: its first user is the rollup step (milestone design §4, l. 84-85; §3, l. 74-75: a port lands
in the card whose code first uses it).

## 2. Out of scope (belongs to sibling or later cards)

- **The harness project lock** (milestone design §5, l. 108-109): a contract command of `harness` that holds a
  `ProcessLock`, and the `workflow` lock port over it. Card 03.4.3.2. This card adds no lock port; the board's write
  lock is reached only through `BoardPort.write_lock`.
- **The board adapter** over the `board` module's controller, the real lock keyed by the resolved `repo_dir`, and
  `am`'s `tests/test_board.py` (70 tests) with its map `test_board.md`. Card 03.4.3.3.
- **The controller use case** "write a card's status and roll it up" and its `contract/` command and result: they land
  with S3's last card (milestone design §8, l. 154-155). `unlit/modules/workflow/application/controller.py` and
  `unlit/modules/workflow/contract/__init__.py` stay untouched; no bootstrap wiring, nothing in `cli/`.
- **`runs`' own board port** (milestone 5; milestone design §4, l. 90-91). The fake is written so that it can serve it
  later, nothing more.
- Milestone 4's section of `docs/project/engine-test-map/README.md` (story S7). Do not edit the README.
- `comments.py`, the outbox flush (milestone 5).

## 3. Inherited constraints

- Placement follows the profile: run `uv run xarch where <path>` before creating any file (milestone design §3,
  l. 52-53). The placements below were checked with it.
- Other modules are reached only through their `contract/` (milestone design §3, l. 64-65; phase design §6,
  l. 135-136). `workflow` may not import `runs` or `harness` code, so the status sets `runs` keeps in
  `unlit/modules/runs/application/logic/card_status.py` are not imported: the rollup rule holds its own.
- `pygents` is not used in this card (only `workflow/adapters/` may import it; this card adds no adapter).
- `BoardError` drops `argv` and `exit_code` (milestone design §4, l. 92-94; §9 item 4, l. 163; board contract §4,
  l. 91).
- The engine speaks as `unlit` (phase design §5, l. 112-116): the comment author default is `"unlit"`, not `"am"`.
- Code is brought over as it is; a move may reshape layout, never behaviour, except an obvious defect, which is fixed
  and recorded in `docs/project/engine-deviations.md` (milestone design §6, l. 123-124; `CLAUDE.md`).
- Tests come over reshaped (phase design §7, l. 177-181; milestone design §7, l. 126-131): each in the tier its folder
  gives it, no private names, nothing skipped or `xfail`, no wall clock.
- The seam replay lives in this module's tests, never under `tests/scenario/`; one map file per step (milestone design
  §7, l. 133-136).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no history, no `am`, no `brd`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 4. Files

| File | Part (from `xarch where`) | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/board.py` (new) | domain, pydantic allowed | `Card`, `CardNode`, `BoardComment` |
| `unlit/modules/workflow/domain/errors.py` (modify) | domain | add `BoardError` |
| `unlit/modules/workflow/application/ports/board.py` (new) | ports | `BoardPort` Protocol |
| `unlit/modules/workflow/application/logic/rollup.py` (new) | logic | the pure rollup rule |
| `unlit/modules/workflow/application/services/rollup.py` (new) | services (`__init__.py` already exists) | `RollupService` |
| `tests/fakes/fake_board_port.py` (new) | fake | `FakeBoardPort` |
| `tests/modules/workflow/domain/test_board.py` (new) | unit | the records |
| `tests/modules/workflow/domain/test_errors.py` (modify) | unit | `BoardError` |
| `tests/modules/workflow/application/ports/test_board.py` (new) | integration | the fake's contract |
| `tests/modules/workflow/application/logic/test_rollup.py` (new) | unit | the pure rule |
| `tests/modules/workflow/application/logic/test_rollup_replay.py` (new) | unit | the 13 pure seam cases |
| `tests/modules/workflow/application/services/__init__.py` (new, empty) | | test package |
| `tests/modules/workflow/application/services/test_rollup.py` (new) | integration | the service over the fake |
| `tests/modules/workflow/application/services/test_rollup_replay.py` (new) | integration | the 24 board seam cases and the gate test |
| `tests/modules/workflow/steps_recording.py` (new) | support | reads `steps.json` |
| `docs/project/engine-test-map/test_rollup.md` (new) | | map |
| `docs/project/engine-test-map/test_fake_board.md` (new) | | map |
| `docs/project/engine-test-map/steps_seam_rollup.md` (new) | | seam map |
| `docs/project/engine-deviations.md` (modify) | | one section |

No `card_status.py` in `workflow`: the status sets the rollup needs live in `logic/rollup.py` (one file per rule; a
second file would need its own unit test file to satisfy the dead-code guard, for nothing).

`steps_recording.py` is shared with the other step cards of this milestone (S1, S2), which may run in parallel. If the
file already exists when this card is implemented, reuse it and add only what is missing; do not fork a second loader.

## 5. Behaviour

### 5.1 The records (`domain/board.py`)

Pydantic models with `ConfigDict(extra="ignore")` (board contract §2, l. 13: unknown fields are ignored). Field for
field as the board contract §2 and `am` `models.py:270-310`:

- `Card`: `id: str` (min length 1), `title: str`, `status: str` (min length 1), `parent_id: str | None = None`,
  `description: str | None = None`, `blocked_by: list[str]` (default empty), `created_at: str | None = None`.
- `CardNode`: the same fields minus `parent_id`, plus `children: list[CardNode]` (default empty). A `parent_id` given
  to it is ignored, never kept.
- `BoardComment`: `id: str`, `body: str`, `author: str`, nothing else (a `created_at` or `entity_id` given is
  dropped).

Observable: an empty `id` or `status` raises `pydantic.ValidationError`; an unknown key is dropped; defaults are as
listed; a nested node validates its children.

### 5.2 `BoardError` (`domain/errors.py`)

`BoardError(message: str, *, error_type: str | None = None)`, a `RuntimeError`. Attributes `message` and
`error_type`. `str(error)` is exactly `message`. No `argv`, no `exit_code` (the deviation of §7).

A lock timeout is not a `BoardError` (board contract §4, l. 93): nothing in this card converts one.

### 5.3 `BoardPort` (`application/ports/board.py`)

A Protocol, the board contract's six operations and write lock. Every operation takes a keyword-only
`repo_dir: Path | None = None`, the directory whose board is meant (board contract §3, l. 48); the `board` module's
commands take a `cwd`, so the later adapter needs it per call. Every method has a return annotation.

| Method | Returns | Raises |
|---|---|---|
| `show(card_id: str, *, repo_dir=None)` | `Card` | `BoardError` |
| `tree(card_id: str, *, repo_dir=None)` | `CardNode`: the card with its descendants | `BoardError` |
| `roots(*, repo_dir=None)` | `list[CardNode]`, one per top-level card; `[]` for an empty board | `BoardError` |
| `set_status(card_id: str, status: str, *, repo_dir=None)` | `Card` as it is after the write | `BoardError` |
| `comment_add(card_id: str, body: str, *, author: str = "unlit", repo_dir=None)` | the new comment's id, `str` | `BoardError` |
| `comment_list(card_id: str, *, repo_dir=None)` | `list[BoardComment]`, oldest first | `BoardError` |
| `write_lock(repo_dir: Path \| None)` | `contextlib.AbstractContextManager[None]`: reentrant, held with `with` | whatever the lock raises when it cannot be taken; never turned into a `BoardError` |

Docstrings state the contract facts of board contract §3 and §5: `set_status` is safe to repeat; `comment_add` is not
(a second call adds a second comment); `show` does not cache; reads take no lock.

### 5.4 `FakeBoardPort` (`tests/fakes/fake_board_port.py`)

The class must be named `FakeBoardPort` (the `stand-ins` guard), define every port method, and be named by a test. It
implements board contract §6 (l. 105-119) at the interface level. One fake is one board: `repo_dir` selects nothing.

Seeding (not recorded as writes; refusals raise `AssertionError` with the quoted text in the message, and change
nothing):

- `add_card(title, *, parent_id=None, card_id=None, status="todo", description=None, blocked_by=(), created_at=None)
  -> str`: returns the id (a fresh `uuid4` string unless `card_id` is given). Refuses an unknown parent (`unknown
  parent`), a stored `blocked` (`'blocked' is derived`), a duplicate id (`duplicate card id`).
- `block(card_id, by)`: appends `by` to the card's `blocked_by` after seeding (to build a parent blocked by its own
  child).
- `add_comment(card_id, body, *, author="unlit", comment_id=None, created_at=None) -> str`: refuses an unknown card
  (`unknown card`) and a blank body (`no empty body`).

Clock: an in-memory clock that starts at `2026-01-01T00:00:00+00:00` and steps one microsecond per stamp, kept past
every seeded `created_at`, so later cards and comments sort last. Never the wall clock.

The six operations:

- `show` answers the card with its **resolved** status. Unknown id (the empty string included): `BoardError("no card,
  issue, or document with id <id>", error_type="CardNotFoundError")`.
- `tree` answers the card's node with its children nested, children oldest `created_at` first (a stable sort keeps
  insertion order on ties), every status resolved. Unknown id: `BoardError("no card with id <id>",
  error_type="CardNotFoundError")`.
- `roots` answers every card without a parent as a node, same order; `[]` for an empty board.
- `set_status`: unknown id → `BoardError("no card with id <id>", error_type="CardNotFoundError")`; then `blocked` →
  `BoardError("status cannot be set to 'blocked' directly; it is derived", error_type="InvalidStatusError")`. Otherwise
  stores the value (any string), appends `("set_status", card_id, status)` to `writes`, and answers the card as `show`
  would. The same value twice is two successes and two `writes` entries.
- `comment_add`: unknown id → `BoardError("no entity with id <id>", error_type="EntityNotFoundError")`; then a body that
  is empty or only whitespace → `BoardError("comment body is empty", error_type="EmptyCommentError")`. Otherwise stores
  the body byte for byte, appends `("comment_add", card_id, body, author)` to `writes`, returns the new id. Not
  deduplicated.
- `comment_list`: unknown id → the `EntityNotFoundError` above; otherwise that card's comments, oldest first, every
  author, `[]` when none.

A refused write is not in `writes` and changes nothing.

Resolved status (board contract §2, l. 14-15, §6 l. 117; `am` `tests/conftest.py:738-754`): a card whose stored status
is not `todo` keeps it. A stored `todo` reads `blocked` when a blocker on the board resolves to anything but `done`, or
when its parent resolves to `blocked`; a blocker id not on the board is ignored; a cycle is cut as `todo` (so a parent
blocked by its own child reads `blocked`, and so does the child).

The write lock: `write_lock(repo_dir)` returns a context manager over one `threading.RLock` held by the fake, so it is
reentrant on a thread and exclusive across threads. The fake exposes, for tests:

- `writes: list[tuple[str, ...]]`, as above;
- `lock_entries: int`: how many times the lock went from free to held;
- `lock_dirs: list[Path | None]`: the `repo_dir` of every `write_lock` call, in order;
- `lock_held: bool`: whether the lock is held now (depth above zero);
- `calls: list[tuple[str, bool]]`: every operation called, in order, as `(name, held)` where `held` says whether the
  calling thread held the write lock at that moment (`name` is one of the six operation names);
- `lock_error: BaseException | None` (default `None`): when set, entering the lock raises it and holds nothing.

### 5.5 The rollup rule (`application/logic/rollup.py`)

Functions and constants only (the `holds` guard), carried from `am` `steps/rollup.py:46-92`:

- `MAX_ANCESTRY_DEPTH = 16`.
- `FINISHED_STATUSES = frozenset({"done", "merged"})`, `OUT_OF_PLAY_STATUSES = frozenset({"canceled", "archived"})`,
  `HUMAN_TERMINAL_STATUSES` = their union minus `done`.
- `is_human_terminal(status: str | None) -> bool`: the lower-cased status is `merged`, `canceled` or `archived`;
  `None` is `False`.
- `stored_status(status: str) -> str`: exactly `blocked` reads `todo`; any other value is returned as given.
- `rollup_status(children_statuses: Iterable[str]) -> str | None`: drop out-of-play children (case-insensitive), map
  the rest through `stored_status`; `None` when nothing is left; `todo` when every one equals `todo`; `done` when every
  one is finished (case-insensitive, `merged` counts); otherwise `in_progress`. Never returns `merged`, `canceled`,
  `archived`. Accepts any iterable, a generator included.

### 5.6 The rollup step (`application/services/rollup.py`)

`RollupService(board: BoardPort)` with one method,
`set_status(self, card: str, status: str, repo_dir: Path | None = None) -> dict[str, object]`. The first parameter stays
named `card`: the engine binds arguments by name from the run context, whose key is `card` (`am` `steps/rollup.py:28-32`).
`repo_dir` is passed as given to every port call and to `write_lock`; the service resolves nothing.

The whole call runs inside one `with board.write_lock(repo_dir):`:

1. `board.show(card)`. If its status is human-terminal, it is not written and stands as the written card; otherwise
   `board.set_status(card, status)` and its answer is the written card.
2. Walk: `current` = the written card's id. Repeat: `parent_id = board.show(current).parent_id`; stop when it is empty;
   count one level, and when the count passes `MAX_ANCESTRY_DEPTH` raise `BoardError("exceeded maximum ancestry
   depth")` (`error_type` `None`); `node = board.tree(parent_id)`; `target = rollup_status(child.status for child in
   node.children)`; when `target` is not `None`, the node is not human-terminal and `stored_status(node.status) !=
   target`, `board.set_status(parent_id, target)` and append `{"card": answer.id, "status": answer.status}` to
   `rolled_up`; `current = parent_id`. The walk always continues to the root, past an unchanged parent.
3. Return `{"card": written.id, "status": written.status, "rolled_up": rolled_up}`: the statuses the board answered
   with (a card set to `todo` that resolves `blocked` reports `blocked`), `rolled_up` nearest ancestor first, `[]` when
   nothing above changed.

Errors: a `BoardError` from any call, the depth guard included, propagates; writes made before it stay. The lock is
released on every path. An error from entering the lock propagates before any board call. Nothing is cached: every
parent is read fresh.

## 6. Tests

Shapes follow `docs/project/testing.md` and the existing precedent of this module: a given/when/then
`pytest.mark.parametrize` table where cases share a shape (`tests/modules/workflow/application/ports/test_role_files.py`),
and a service tested directly over a fake while no controller use case exists
(`tests/modules/harness/application/services/test_probe_replay.py`). No test reaches a private name, no test waits on
the wall clock, nothing is skipped.

### 6.1 `tests/modules/workflow/domain/test_board.py`, unit (records are domain values; nothing outside is touched)

- a card validates with only `id`, `title`, `status` and takes the listed defaults;
- an unknown key is ignored, on a card, a node and a comment;
- an empty `id`, an empty `status` raise `ValidationError` (table);
- a node ignores a `parent_id` and nests validated children;
- a comment keeps only `id`, `body`, `author`.

### 6.2 `tests/modules/workflow/domain/test_errors.py`, unit (add to the existing file)

- `BoardError("m", error_type="T")`: `message`, `error_type`, `str` is `"m"`, is a `RuntimeError`, has no `argv` and no
  `exit_code` attribute; `error_type` defaults to `None`.

### 6.3 `tests/modules/workflow/application/ports/test_board.py`, integration (a port's fake is tested in the ports folder; it may import `tests/fakes/`)

The reshaped `am` `tests/test_fake_board.py`. Each test types the fake as the port (`board: BoardPort =
FakeBoardPort()`). Tables:

- `test_the_fake` (given seeded cards, when an operation, then the answer): show returns the seeded card; tree nests
  children in creation order; children are ordered by `created_at`, not insertion; roots lists every top-level card;
  roots of an empty board is `[]`; derived `blocked` (unfinished blocker, blocked parent, blocker not on the board
  ignored, a stored non-`todo` kept); a parent blocked by its own child reads `blocked` and so does the child;
  comment_list of a card with no comments is `[]`.
- `test_the_fake_refuses` (then the `BoardError`'s `message` and `error_type`, and `writes` unchanged): unknown card on
  show, tree, set_status, comment_add, comment_list; `set_status` to `blocked`; empty and whitespace-only comment body.
- `test_the_fake_records_writes`: set_status is recorded and seen by a later show; set_status answers the card after
  the write; set_status twice succeeds and records both; comment_add is recorded, returns a `str` id and lists oldest
  first after seeded comments; writes across kinds are kept in call order; a body (with `[[link]]`, newlines, tabs)
  reaches the fake byte for byte; the default author is `unlit`.
- `test_seeding_refuses` (then `AssertionError` matching the quoted text, nothing stored): unknown parent, stored
  `blocked`, duplicate id, comment on an unknown card, blank comment body.
- `test_the_write_lock`: entered twice on one thread it is held with `lock_entries == 1`; free again after both exits;
  free after an exception inside the `with`; `lock_dirs` records each `repo_dir` given; `lock_error` raises on entry and
  leaves the lock free.

### 6.4 `tests/modules/workflow/application/logic/test_rollup.py`, unit (pure functions, no port)

The 10 pure `am` tests as tables of `(statuses, expected)`: `stored_status` (blocked, todo, in_progress, done);
`rollup_status` none without children; all todo; blocked counts as todo; all done; in progress by progress; a
generator; merged counts as done (including `MERGED`, `Done`); out-of-play children ignored (`canceled`, `archived`,
`CANCELED`); nothing written when every child is out of play. Plus `is_human_terminal` for `merged`, `canceled`,
`archived`, `MERGED`, and not for `done`, `todo`, `None`.

### 6.5 `tests/modules/workflow/application/services/test_rollup.py`, integration (a service over a port, driven over the fake)

`RollupService(FakeBoardPort())`, the board seeded per row. Assert the returned mapping and the resolved statuses the
fake shows afterwards.

- `test_set_status_rolls_up` table: really changes the card (three levels, both ancestors `in_progress`); a second
  identical call returns the same mapping and rolls nothing up; a later different status overwrites; the first subtask
  going `in_progress` starts story and milestone; the last subtask going `done` marks story and milestone `done`; a
  stale grandparent is repaired past a correct parent; no parent rolls nothing up; a blocked sibling counts as `todo`;
  a parent reported `blocked` is not rewritten (returned status `blocked`, nothing rolled up); a terminal card
  (`merged`, `canceled`, `archived`, `MERGED`) is not written but its ancestors are rolled; a terminal parent
  (`merged`, `canceled`, `archived`) is never written; canceled and archived siblings skipped and merged counts as
  done; a chain of exactly 16 ancestors is walked whole.
- `test_set_status_refuses` table: nonexistent card and empty card id raise the fake's `BoardError` (message and
  `error_type`), nothing written; 17 ancestors raise `BoardError("exceeded maximum ancestry depth")` with `error_type`
  `None`, after writing the card and 16 ancestors (the 17th untouched).
- Lock rows: every `show`, `tree`, `set_status` the call makes is under the lock (`calls` all `held`) and the order is
  `show, set_status, show, tree, set_status, show, tree, set_status, show` for a three-level chain; `lock_entries == 1`
  for a call that writes three cards; the lock is free after a `BoardError` from the board and from the depth guard;
  a call inside `with board.write_lock(...)` on the same thread completes with the same mapping (reentrant);
  `lock_dirs == [repo_dir]` for the `repo_dir` given; a `lock_error` propagates unchanged and `calls == []`.
- `test_concurrent_rollups_reach_done`: one milestone, two stories, four subtasks each; eight threads released by a
  `threading.Barrier` call `set_status(..., "done")`; threads joined without a timeout; no error, every result `done`,
  both stories and the milestone `done`. One iteration (it is not a soak test here: the fake makes it cheap).

### 6.6 The seam replay

`tests/modules/workflow/steps_recording.py` (support, modelled on `tests/modules/harness/launcher_recording.py`):
`RECORDING` (the path of `tests/scenario/recordings/seams/steps.json`), a frozen `Case` dataclass (`id`, `call`,
`given`, `returned`, `raised`, `observed`), `CASES` (every case, in order), `cases(*calls)` (a `pytest.param` per case
whose `call` is one of `calls`, id = case id). The recording is read, never written.

`tests/modules/workflow/application/logic/test_rollup_replay.py` (unit: pure functions): the 13 cases whose `do` holds
only `stored_status` or `rollup_status` calls. Each call is made with its `args`; `{"$iter": [...]}` is handed over as
`iter([...])`; each result equals the recorded `returned` entry, in order.

`tests/modules/workflow/application/services/test_rollup_replay.py` (integration: the service over the fake): the 24
cases with a `board` action. The `do` list is interpreted in order:

- `{"board": "<case>/b"}`: a new `FakeBoardPort`; `repo_dir` is `tmp_path / <case id> / "b"` (only passed through);
- `{"card": {name, title, parent?, blocked_by?}}`: `add_card(title, parent_id=..., blocked_by=[...])` with the earlier
  names mapped to their ids; the name is bound to the returned id;
- `{"brd": ["update", "<card:X>", "--status", s]}`: `board.set_status(id_of_X, s)` (setup);
- `{"call": "set_status", "args": {card, status, repo_dir}}`: `service.set_status(...)`, `<card:X>` tokens replaced by
  ids; the outcome (a mapping or a `BoardError`) is kept and the list goes on after an error;
- `{"holding": {"lock": "board", "same_thread": true, "do": [...]}}`: the inner list runs inside `with
  board.write_lock(repo_dir)` on the same thread; `observed.finished == [true]` holds when it completes.

Then: every outcome equals its `returned` entry, with `<card:X>` tokens expanded. A recorded `raised` entry compares
`type` (`BoardError`), `attributes.message` and `attributes.error_type`; `str(error)` equals `attributes.message`, not
the recorded `message` (the deviation of §7); `argv` and `exit_code` are not compared. `observed.board` compares each
named card's status as `board.show` answers it (resolved: `blocked` is derived). `observed.locks_free` is recorded as a
mapping (`{"board <case>/b": true}`); each entry holds when `board.lock_held` is `False` after the list.

`test_every_recorded_case_is_replayed`: the recording holds 37 cases with `call == "rollup"`, 37 unique ids, 13 pure
and 24 with a board; it fails the gate when these numbers change.

### 6.7 What tier each test is in, and why

| File | Tier | Why |
|---|---|---|
| `domain/test_board.py`, `domain/test_errors.py` | unit | domain values and an error, built and asked |
| `application/logic/test_rollup.py`, `test_rollup_replay.py` | unit | pure functions from `logic/`, no port |
| `application/ports/test_board.py` | integration | the port's fake, in the ports folder; may import `tests/fakes/` |
| `application/services/test_rollup.py`, `test_rollup_replay.py` | integration | a service over a port, driven over its fake |

## 7. The deviation

A new section of `docs/project/engine-deviations.md`, in the file's style (heading; **`am`**; **`unlit`**; **Differs
from**; **Commit**; **Milestone 5**), headed "`BoardError` carries no `argv` and no `exit_code`":

- `am`: `BoardError(message, *, argv, exit_code=None, error_type=None)`, `str` is `"<message> (argv=[...],
  exit_code=...)"`; the rollup's depth guard sets `argv` to `brd show <current>`.
- `unlit`: `BoardError(message, *, error_type=None)`, `str` is the bare message; the depth guard carries no argv.
- Differs from: the cases `rollup.a_nonexistent_card_raises_board_error`, `rollup.an_empty_card_id_raises_board_error`,
  `rollup.a_failed_rollup_releases_the_board_lock`, `rollup.the_walk_is_capped_at_sixteen_ancestors` of the steps seam
  recording; the `unlit` pins `tests/modules/workflow/domain/test_errors.py` and the replay.
- Commit: the commit that lands it.
- Milestone 5: a recorded `BoardError` message ends without ` (argv=..., exit_code=...)`.

No other deviation is decided. The comment author `unlit` is the phase design's rule (§5, l. 112-116), not a defect, and
is not listed. The fake's seeding link check (`am` `_refuse_links`) is not carried: the records hold no refs, so a
seeded link cannot be misread; it is a map row, not a deviation.

## 8. The test maps

Columns and verdicts as `docs/project/engine-test-map/README.md`. Rows `test_name:line`; `unlit` references as full
`tests/...py::name` or an alias defined on the page. Every non-`left` row must name a test that exists
(`tests/architecture/test_map_rows_name_real_tests.py`); every Findings entry ends with its closing
(`tests/architecture/test_findings_name_their_closing.py`).

### 8.1 `test_rollup.md` (`am` `tests/steps/test_rollup.py`, 35 functions)

- `reshaped` into `services/test_rollup.py`: lines 83, 107, 118, 129, 135, 142, 159, 189, 207, 216, 241, 265, 306,
  368, 390, 405, 436, 696 (lock error propagates before any board call, over the fake's `lock_error`), 846, 855, 864.
- `reshaped` into `logic/test_rollup.py`: lines 738, 745, 749, 753, 758, 762, 770, 777, 785, 794.
- `left`, `card 03.4.3.3` (the real cross-process flock under the board adapter): 644 (waits for another process
  holding the lock), 669 (every board call under one flock), 710 (a failed rollup releases the flock), 718 (one lock
  per resolved repository, defaulting to the working directory).
- Findings: the cross-process exclusion of the board lock is proved by no test of this card. Closed by card 03.4.3.3.

### 8.2 `test_fake_board.md` (`am` `tests/test_fake_board.py`, 33 functions)

- `left` (the fake sat under `brd`'s argv and answered `CompletedProcess` envelopes; the interface-level fake has no
  argv): 17, 21, 55 (`brd`'s card-detail payload keys; the record is `Card`), 186, 387.
- `left`: 196 (a seeded link; the records carry no refs, nothing to misread).
- `reshaped` into `ports/test_board.py`: 35, 83, 98 (the node's missing `parent_id` is proved in `domain/test_board.py`
  as well), 111, 123, 127, 141, 156, 165, 191, 202, 213 (no `updated_at` in the contract's record: note it), 229, 240,
  258, 268, 283, 295, 304, 324, 336, 349, 361, 392, 399, 415 (its link parameter left, as 196), 422.
- `added`: the write-lock tests and the default author.

### 8.3 `steps_seam_rollup.md` (modelled on `launcher_seam.md`)

Source line naming card `6cd37fc7`, the recording and its format; the replay rules of §6.6 in prose; abbreviations
`L` (`tests/modules/workflow/application/logic/test_rollup_replay.py`) and `S`
(`tests/modules/workflow/application/services/test_rollup_replay.py`); one row per case, all 37 `replayed`, in the
recording's order. The five lock cases note that they replay against the fake's in-process lock; the four `BoardError`
cases note the deviation. Findings: the recorded lock was a real `flock`; the replay proves the walk holds the board's
lock once and releases it, not cross-process exclusion. Closed by card 03.4.3.3.

## 9. Review focus (what the plan must pin that the rows above might miss)

1. A card set to `todo` whose blocker is unfinished: the service returns the board's answer (`blocked`), not the
   requested literal.
2. A status in another case (`MERGED`, `Canceled`) on a card or a parent: human-terminal by lower case; `rollup_status`
   counts `Done` as finished but not `TODO` as unstarted (carried as `am` has it; a row pins `["TODO"]` →
   `in_progress`).
3. A `BoardError` raised mid-walk: the writes before it stay, the lock is free, nothing is retried.
4. The empty card id: the fake answers `CardNotFoundError` with the message ending in `id ` (one trailing space).
5. A parent whose children are all out of play: it is not written, and the walk still goes on to the root.

## 10. Done when

- All files of §4 exist where §4 says; `uv run xarch where` agrees with each.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- The three map files account for 35, 33 and 37 rows; the deviation section exists.
- Nothing under `tests/scenario/`, `controller.py`, `contract/`, the README of the map, or `/home/mtts/Code/agent-manager-pin`
  changed.
