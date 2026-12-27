# 4.5 runs: the board adapter over workflow, its card reads — design spec

Card `74bceea0-bdb9-4b49-b93b-20797a81d313`, plan key `bootstrap-untangle/runs-board-reads`. Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch `docs/bootstrap-untangle-spec`
(not in this worktree; read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `` `runs-board` `` (plan lines
268–276) and "Rules that bind every task" (plan lines 66–79). The parent plan puts all six methods in one task; the
card splits it, and **where the card and the plan differ, the card is right**: this card has the three reads only.

## Goal

`runs` gets `WorkflowRunsBoard`, an adapter over `workflow`'s controller that fills the three card reads of `runs`'
port `RunsBoard` (`unlit/modules/runs/application/ports/runs_board.py`): `roots`, `tree` and `show`. Each read sends one
`workflow` command (`ReadBoardRoots`, `ReadCardTree`, `ReadCard`, added by 4.1) and turns the `Result` into the port's
answer, or into `runs`' `BoardError`. This is the first half of the `runs` side of parent D2 (lines 179–205) and §5.2
(lines 303–314), requirement `R-BOARD` (parent line 47), and its unit test is the part of `R-TESTS` (parent line 49)
this card owns. It builds on 4.1–4.4 (HEAD `ff48f96e`).

## Inherited constraints

- `runs` reaches the board through `workflow`'s controller, with one adapter, `WorkflowRunsBoard`; the translation of
  the board's answers into `runs`' refusals exists once (parent D2, lines 184–191).
- The adapter sends the command, validates what comes back into `runs`' own `Card` and `CardNode`, raises `runs`'
  `BoardError(message, error_type=...)` for `BoardRefused` and `BoardError(message)` for `StepRefused` (parent §5.2,
  lines 303–306). What a caller of `RunsBoard` sees does not change: the same cards, messages and error types (parent
  lines 306–308).
- **A call with no repository** (parent §5.2, lines 310–314; D2 consequence, line 204): the port types `repo_dir` as
  `Path | None`, `None` meaning the working directory. `adapters/` may not read the working directory (`xarch where`:
  `never uses` `Path.cwd`, `os.getcwd`, `.resolve()`, `.absolute()` …), and `workflow` requires an absolute path. So for
  `None` the adapter sends `Path("")`, `workflow` answers `StepRefused`, and the call raises `BoardError`.
- The adapter imports `workflow`'s `contract/` only (card; `xarch where` for `adapters/` in `runs`: may import its own
  module's `adapters/`, `application/ports/`, `domain/`, `kernel/`, `infra/`, any module's `contract/`).
- The unit test has the shape of parent D5 (lines 241–254; plan line 72–74): a private stub class in the test file
  stands for the provider's controller, answers a given `Result` and keeps each command it was sent; a case for every
  variant of every `Result` the adapter matches, asserting the answer or the raised error with its fields, and the
  command sent. It imports neither `bootstrap/` nor another module's controller. Models:
  `tests/modules/planning/adapters/test_board_plan_board.py`, `tests/modules/runs/adapters/test_workflow_controller_steps.py`.
- Project rules (`CLAUDE.md`, `AGENTS.md`, plan lines 66–79): no `#` comments in `unlit/` or `tests/`; docstrings
  state the contract only; tests run real code, only edges faked; nothing added to `tests/fakes/`;
  `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched;
  no existing file edited; the new test written first; `uv run xarch where <path>` before creating a file (done: both
  paths are placed as below); the gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`
  green with this card alone; at most 300 changed lines (`git diff -M --numstat`), and a change that would pass it
  stops and says so.

## Facts of today's code the design rests on

- `workflow`'s contract (`unlit/modules/workflow/contract/__init__.py`) exports the commands `ReadCard(repo, card_id)`,
  `ReadCardTree(repo, card_id)`, `ReadBoardRoots(repo)` (`contract/commands.py:146-168`), the results
  `CardRead(card)`, `CardTreeRead(node)`, `BoardRootsRead(nodes: tuple[CardNode, ...])`,
  `BoardRefused(message, error_type: str | None)` (`contract/results.py:266`), `StepRefused(message)`
  (`contract/results.py:43`), the unions `ReadCardResult`, `ReadCardTreeResult`, `ReadBoardRootsResult`
  (`contract/results.py:302-310`), and `workflow`'s `Card` and `CardNode` models (re-exported from
  `workflow/domain/published.py`; defined in `workflow/domain/board.py`). Each union is exactly
  `<Read> | BoardRefused | StepRefused`.
- The controller methods `read_card`, `read_card_tree`, `read_board_roots` (`workflow/application/controller.py:386-430`)
  answer `StepRefused("<use_case> needs an absolute path for repo, got <repr>")` when `repo` is not absolute, without
  asking the board (`required_repo`, `workflow/application/logic/repository_git.py:5-12`). `Path("")` is not absolute
  (`str(Path(""))` is `"."`), so its message ends `got PosixPath('.')`.
- `runs`' `Card` and `CardNode` (`runs/domain/published.py:37-71`) have the same fields as `workflow`'s and ignore
  unknown keys, so `model_validate(each.model_dump())` carries every field, children nested at their depth.
- `runs`' `BoardError(message, *, error_type=None)` (`runs/domain/errors.py:48-59`): `.message`, `.error_type`,
  `str(error) == message`.
- The class that serves the program today, `unlit/bootstrap/board_module_runs_board.py`, validates the same way
  (`_node`, `Card.model_validate(...model_dump())`) and raises `BoardError(error.message, error_type=error.error_type)`
  for the board's error. For a located root (every caller today, below) the new adapter's answers equal it: the same
  cards and nodes, the same message and `error_type` on a board refusal.
- The stop condition does not hold (explore step, re-read for this spec): all 22 direct calls of
  `board.(roots|tree|show|comment_add|comment_list|write_lock)(` in `unlit/modules/runs/` and the one handed to
  `asyncio.to_thread` in `application/services/live_board_service.py:152` pass a located root or a `Path`-typed
  `repo_dir`. No caller passes `None`.
- The sibling adapter `unlit/modules/runs/adapters/workflow_controller_steps.py` is the pattern: a private `Protocol`
  (`_Workflow`) naming only the controller methods it calls, taken in `__init__`, each `Result` translated with
  `match`/`case`.

## Observable behaviour

### `WorkflowRunsBoard` (`unlit/modules/runs/adapters/workflow_runs_board.py`, new)

- Built as `WorkflowRunsBoard(workflow)`, where `workflow` is anything with the controller methods
  `read_board_roots(ReadBoardRoots) -> ReadBoardRootsResult`, `read_card_tree(ReadCardTree) -> ReadCardTreeResult` and
  `read_card(ReadCard) -> ReadCardResult` (a private `Protocol` in the file declares exactly those three). Nothing in the
  program builds it yet.
- `roots(*, repo_dir=None) -> list[CardNode]`: sends exactly one `ReadBoardRoots(repo)`; on `BoardRootsRead(nodes)`
  answers a new list of `runs`' `CardNode`, one per node, in the order given, each with its whole subtree validated
  (children at their depth, every field kept); `BoardRootsRead(())` answers `[]`.
- `tree(card_id, *, repo_dir=None) -> CardNode`: sends exactly one `ReadCardTree(repo, card_id)`, `card_id` as given;
  on `CardTreeRead(node)` answers `runs`' `CardNode` with the whole subtree.
- `show(card_id, *, repo_dir=None) -> Card`: sends exactly one `ReadCard(repo, card_id)`; on `CardRead(card)` answers
  `runs`' `Card` with every field (`parent_id`, `description`, `blocked_by`, `created_at` included).
- `repo` in every command is `repo_dir` as given when it is a `Path`, and `Path("")` when it is `None`. The adapter
  never reads the working directory and never resolves or makes absolute a path it is given.
- Refusals, the same for all three reads, written **once** in the file (one private helper; the guard `no-duplicates`
  is active):
  - `BoardRefused(message, error_type)` raises `runs`' `BoardError` with `.message == message` and
    `.error_type == error_type` (a `None` kept `None`).
  - `StepRefused(message)` raises `runs`' `BoardError` with `.message == message` and `.error_type is None`.
  - `str(error)` is exactly the message in both cases. No other exception type is raised for a refusal.
- A call with no repository (`repo_dir=None`) sends `Path("")`; `workflow` answers `StepRefused`, so the call raises
  `BoardError` with `workflow`'s message (e.g. `read_card needs an absolute path for repo, got PosixPath('.')`).
- The class docstring states the contract: `RunsBoard`'s reads over `workflow`'s controller, answered in `runs`' own
  `Card` and `CardNode`; every refusal a `BoardError` with the board's or the workflow's message, unchanged, and the
  board's `error_type`; a call with no repository is refused. No history, no comparison with the old class.
- It does **not** have `comment_add`, `comment_list` or `write_lock` in this card. It does not yet satisfy `RunsBoard`
  structurally; nothing assigns it to a `RunsBoard`, and `xarch check --strict` accepts that (card: tried).

### What does not change

- `unlit/bootstrap/board_module_runs_board.py` keeps serving the program; `bootstrap/app.py` is not touched; no
  existing test is edited. Every caller of `RunsBoard` sees exactly what it sees today.

## Tests

One new file, written first: `tests/modules/runs/adapters/test_workflow_runs_board.py`, **unit tier**. Why unit: it
proves an adapter's translation by handing the adapter a stub of what it wraps and checking what comes back, with no
port, no I/O, no clock (`xarch where`: "tier proves … an adapter's translation"; parent D5). It may import only
`runs`' `adapters/`, `application/ports/`, `domain/`, `kernel/` and any module's `contract/` (so `workflow`'s `Card`
and `CardNode` come from `unlit.modules.workflow.contract`, aliased so they do not clash with `runs`' own).

- A module docstring states the contract under test (as in `test_workflow_controller_steps.py`).
- A private stub class `_StubWorkflow(answer)` with `read_board_roots`, `read_card_tree`, `read_card`: each appends the
  command to `self.sent` and returns `answer`. Paths are fixed literals such as `Path("/w/repo")`; nothing touches the
  disk.

| # | Test | Asserts |
|---|---|---|
| 1 | `roots` answered | Stub answers `BoardRootsRead` of two root nodes, the first with a child that has a child (fields `description`, `blocked_by`, `created_at` set). The answer `==` the list of `runs.CardNode` built with the same fields and nesting, in order; every element `isinstance` `runs`' `CardNode` (children too); `sent == [ReadBoardRoots(REPO)]`. |
| 2 | `roots` of an empty board | `BoardRootsRead(())` answers `[]` (a `list`). |
| 3 | `roots` board-refused | `BoardRefused("no project registered for /w/repo", "ProjectNotFound")` raises `BoardError` with that `.message`, that `.error_type`, `str(error)` equal to the message; command sent. |
| 4 | `roots` step-refused | `StepRefused("read_board_roots needs …")` raises `BoardError`, `.message` that text, `.error_type is None`; command sent. |
| 5 | `tree` answered | `CardTreeRead(node with one child)` answers the equal `runs.CardNode`, nested; `sent == [ReadCardTree(REPO, "m1")]`. |
| 6 | `tree` board-refused, no kind | `BoardRefused("card not found: zz", None)` raises `BoardError`, `.error_type is None`; command sent. |
| 7 | `tree` step-refused | as 4, for `ReadCardTree`. |
| 8 | `show` answered | `CardRead(card with parent_id, description, blocked_by, created_at)` answers the equal `runs.Card`, `isinstance` `runs`' `Card`; `sent == [ReadCard(REPO, "c1")]`. |
| 9 | `show` board-refused | `BoardRefused(msg, "CardNotFound")` raises `BoardError` with both fields; command sent. |
| 10 | `show` step-refused | as 4, for `ReadCard`. |
| 11 | a call with no repository | Parametrized over the three reads (called with `repo_dir` omitted): the stub answers `StepRefused("<use_case> needs an absolute path for repo, got PosixPath('.')")`; the call raises `BoardError` with that message and `.error_type is None`, and the one command sent has `repo == Path("")`. |

Each case sends exactly one command; the assertion on `sent` is a list equality, so a second command fails it.
No integration or acceptance test is added: `workflow`'s integration tables for these three results exist since 4.1,
and the adapter is not wired until `board-switch`.

## Out of scope

- `comment_add`, `comment_list` and `write_lock` of `WorkflowRunsBoard`, and `BoardLockRefused` →
  `BoardLockError(message, kind=...)`: the next card (plan `runs-board`, the rest).
- Wiring the adapter into `bootstrap/app.py`, deleting `unlit/bootstrap/board_module_runs_board.py`, moving the
  statuses adapter: card `board-switch` (plan lines 278–290).
- Any change to `workflow` (its use cases and integration tables are done by 4.1–4.4) or to `runs`' port, domain or
  services.

## Stop conditions

- A call of `RunsBoard` in `unlit/modules/runs/` can pass no repository (re-read the 22 direct calls with
  `grep -rnE "board\.(roots|tree|show|comment_add|comment_list|write_lock)\(" unlit/modules/runs` and the `to_thread`
  call in `application/services/live_board_service.py`). Not met on 2026-12-27.
- The change would pass 300 changed lines (`git diff -M --numstat`); estimate about 190 (about 75 + 115).
- A gate cannot be made green without touching a file this card may not touch.

## For the planner

- Two tasks at most, or one: the test file first (red: import fails), then the adapter (green). Files:
  create `unlit/modules/runs/adapters/workflow_runs_board.py`, create
  `tests/modules/runs/adapters/test_workflow_runs_board.py`. Nothing else.
- Follow the writing-plans format of the brief; the plan's Review Focus should carry at least: a `None` `repo_dir` on
  every read (row 11), a `BoardRefused` with `error_type=None` (row 6), an empty roots tuple (row 2), deep nesting kept
  (row 1), and every `Card` field kept (row 8).
- Commit with the `Plan-Hash` trailer the workflow supplies; this spec is committed by the workflow's `docs_commit`.
