# 4.1 workflow: read a card — design spec

Card `b62a665b-02a8-4443-988e-621a9883ea86`, plan key `bootstrap-untangle/read-card`. Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch `docs/bootstrap-untangle-spec`
(not in this worktree; read it with `git show docs/bootstrap-untangle-spec:<path>`). Where this spec and the parent
plan differ, the card is right.

## Goal

`workflow`'s controller answers a new use case, `ReadCard`: one card of the board of an absolute repository, as a
`Result` value. It is the first of the six board use cases of parent §5.2 (parent lines 279–314) that let `runs` reach
the board through `workflow` (parent D2, lines 179–205; requirement `R-BOARD`, line 47). Its integration table is the
part of `R-TESTS` (line 49) that this card owns.

## Inherited constraints

- `BoardService(board: BoardPort)` is new, in `unlit/modules/workflow/application/services/board_service.py`. Each
  method requires an absolute `repo` with `required_repo`, then asks the port, so it is not a plain forward and the
  guard `pass-through` does not report it (parent §5.2, lines 281–283).
- `ReadCard(repo, card_id)` answers `ReadCardResult = CardRead(card) | BoardRefused | StepRefused` (parent §5.2
  table, line 287).
- `BoardRefused(message, error_type)` carries both fields of `workflow`'s `BoardError`; it is a new variant, and
  `BoardFailed(message)` of `SetCardStatus` is not touched (parent §5.2, lines 294–295).
- The controller takes the service as the keyword `board=`; `bootstrap/app.py` builds `BoardService(ports.board)`;
  `tests/modules/workflow/application/wired.py`, which builds a controller of its own, hands it one too (parent §5.2,
  lines 300–301).
- Every new `Result` of `workflow` has its integration table (`R-TESTS`, parent line 49; D2 consequences, lines
  196–197: `guards.scenario-coverage`).
- Project rules (`CLAUDE.md`, and the parent plan's "Rules that bind every task"): no `#` comments in `unlit/` or
  `tests/`; docstrings state the contract only; tests run real code, only edges faked; nothing added to
  `tests/fakes/`; `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml` and
  `tests/recordings/` untouched; new tests written first; `uv run xarch where <path>` before creating a file; the three
  gates green with this card alone; at most 300 changed lines (`git diff -M --numstat`), and a change that would pass
  it stops and says so.

## Observable behaviour

### Contract (`unlit/modules/workflow/contract/`)

- `ReadCard(repo: Path, card_id: str)` — frozen dataclass in `commands.py`, beside `SetCardStatus`.
- `CardRead(card: Card)` — frozen dataclass in `results.py`; `Card` is `workflow`'s published `Card`
  (`unlit.modules.workflow.domain.published`).
- `BoardRefused(message: str, error_type: str | None)` — frozen dataclass in `results.py`.
- `ReadCardResult = CardRead | BoardRefused | StepRefused` in `results.py`, with a docstring like its neighbours'.
- All four names are imported in `contract/__init__.py` and listed in its `__all__`.

### `WorkflowController.read_card(cmd: ReadCard) -> ReadCardResult`

1. `repo` not an absolute path (relative, empty, whitespace, not a `str`/`Path`): `StepRefused` with the text of
   `required_repo(cmd.repo, "read_card")`'s `ValueError`, e.g.
   `StepRefused("read_card needs an absolute path for repo, got PosixPath('repo')")`. The board is not asked.
2. The board answers the card: `CardRead(card)`, the card exactly as `BoardPort.show(card_id, repo_dir=<repo>)` gives
   it — status as the board resolves it, `parent_id`, `blocked_by`, `created_at` as the board stamped it.
3. The board raises `workflow`'s `BoardError`: `BoardRefused(error.message, error.error_type)`. For an unknown card
   that is `BoardRefused("no card, issue, or document with id <id>", "CardNotFoundError")`.
4. Any other exception propagates unchanged.

The read takes no lock and writes nothing (the port's contract: reads take no lock, nothing cached).

### `BoardService.show(repo: object, card_id: str) -> Card`

Requires an absolute `repo` with `required_repo(repo, "read_card")` (raises its `ValueError` otherwise, before the port
is asked), then answers `self._board.show(card_id, repo_dir=Path(<the stripped text>))`. `BoardError` from the port
propagates. The controller validates `repo` itself before calling it (step 1), so the service's own check never fires
through the controller; it exists so the service is not a plain forward.

### Wiring

- `WorkflowController.__init__` gains the keyword-only parameter `board: BoardService`.
- `unlit/bootstrap/app.py`'s `_workflow()` passes `board=BoardService(ports.board)` (the same `ports.board` that
  `RollupService` already gets).
- `tests/modules/workflow/application/wired.py`'s `no_wait_controller` passes
  `board=BoardService(w.app.ports.workflow.board)`. These are the only two construction sites of `WorkflowController`.

### Must not change

Every existing use case of `WorkflowController` and every existing `Result` union of `workflow`, `BoardFailed` and
`SetCardStatusResult` included. No existing test is edited except `wired.py` as named above.

## Tests

One new file, `tests/modules/workflow/application/test_read_card.py`, written first. Tier: **integration** — it
mirrors `application/controller.py` (`xarch where`), runs the real controller over the real board in the sandbox via
`wired(cards=[...])`, and `guards.scenario-coverage` wants this file name for the new union. Shape: one
`@pytest.mark.parametrize("given, when, then", [pytest.param(..., id=...)])` table, modelled on
`tests/modules/workflow/application/test_set_card_status.py`; body `w = wired(cards=given)` then
`assert w.workflow.read_card(when) == then`. Cards use canonical UUID ids (`str(UUID(int=n))`), as `wired` requires.

| id | given | when | then |
|---|---|---|---|
| a card is read as the board shows it | a parent card and a child card | `ReadCard(REPO, <child id>)` | `CardRead(Card(id=<child>, title=..., status=..., parent_id=<parent>, created_at=NOW.isoformat()))` |
| an unknown card is refused with the board's message and type | the same cards | `ReadCard(REPO, <a UUID not on the board>)` | `BoardRefused("no card, issue, or document with id <that id>", "CardNotFoundError")` |
| a relative repo is refused before the board | the same cards | `ReadCard(Path("repo"), <child id>)` | `StepRefused("read_card needs an absolute path for repo, got PosixPath('repo')")` |

`NOW` and `REPO` come from `tests.fakes.edges` (re-exported by `wired.py`); the board stamps `created_at` with the
wired clock (see `test_wired.py:118`). If the shown card carries another field the literal does not predict, the
planner checks it against `w.app.workflow_board.show(...)` once and writes the literal to match; the assertion stays a
literal equality.

Why no unit test of `BoardService`: `xarch where` names `tests/modules/workflow/application/services/test_board_service.py`
as its integration test, but the card names only `test_read_card.py`; the service is reached through the controller
like `RollupService` and `RepositoryGitService`. If `uv run xarch check --strict` reports the service as a file no test
reaches, that is a stop condition to report, not a reason to add files beyond the card.

Existing coverage that guards "must not change": the whole suite (`uv run pytest -q -n 4`), in particular
`test_set_card_status.py` and every test using `no_wait_controller`.

## Error paths summary

| condition | answer |
|---|---|
| `repo` relative, empty, blank or not a path | `StepRefused(<required_repo message>)`, board not asked |
| card id unknown | `BoardRefused(<board message>, "CardNotFoundError")` |
| any other `BoardError` | `BoardRefused(error.message, error.error_type)` (`error_type` may be `None`) |
| any other exception | propagates |

## Out of scope

- `ReadCardTree`, `ReadBoardRoots`, `AddCardComment`, `ListCardComments`, `HoldBoardLock` and their result variants,
  and moving `CardNode`/`BoardComment` into `published.py` — the next cards of the story (parent §5.2).
- `WorkflowRunsBoard` and any file of `runs`; deleting `bootstrap/board_module_runs_board.py` (parent §5.2, §5.3).
- Any change to `BoardFailed`, `SetCardStatus` or `RollupService`.

## Hand-off notes for the planner

- Files (8): `contract/commands.py`, `contract/results.py`, `contract/__init__.py`,
  `application/services/board_service.py` (new), `application/controller.py`, `unlit/bootstrap/app.py`,
  `tests/modules/workflow/application/wired.py`, `tests/modules/workflow/application/test_read_card.py` (new).
  Estimate ~150 lines.
- One task is enough: the test table, the contract, the service, the controller method and the two wiring sites only
  make sense together and are green only together.
- `BoardError`, `StepRefused` and `required_repo` are already imported in `controller.py`; `read_card` follows
  `set_card_status` (`controller.py:345-360`).
- Review focus candidates: a blank or whitespace `repo` (`required_repo` refuses it); a `BoardError` with
  `error_type=None` (answer keeps `None`); a `repo` given as `str` rather than `Path` (accepted when absolute).
