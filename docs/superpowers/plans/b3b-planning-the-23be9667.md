STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# B3b planning: the preview of an apply: design spec

Card `23be9667` (M10, plan Task 9, part b), green on its own after part a (card `ae447096`, committed at `16dd6463`).
Parent design spec: `docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` (below "the
design"). Parent plan: `docs/unlit-plan-v2-spec:docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` (below "the plan"),
Task 9, part b, lines 496-546.

## 0. Step limit (read first)

In every step of this card (plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`) and never
a whole folder such as `tests/`, `tests/modules/` or `tests/modules/planning/`. A step has a 30-minute limit, and the
whole suite with the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for
this. Run only:

- `uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py`
- `uv run pytest -q tests/modules/planning/application/test_preview_apply.py`
- `uv run pytest -q tests/modules/planning/application/test_check_proposal.py` (sanity: the controller and `wired.py`
  change under it)
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. This rule wins over any methodology text or "Global
Constraints" line (the plan, line 21) that says to run the gates after every task. A reviewer does not run the suite
either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. Goal

The read side of the apply, through the real controller: implement **V13** ("lists what an apply would create and
block, and writes nothing"; the design, section 3, line 60) and the reading half of **V11** (the design, line 55-57;
section 9, "Reading", lines 233-234). The pieces:

1. the port `PlanBoard`, read side only (the design, section 4, table, line 92);
2. its adapter `BoardPlanBoard` over the board controller's `tree`;
3. `ApplyService.preview`, which checks the proposal, reads the board once, keys its cards and plans the steps;
4. the use case `PlanningController.preview(PreviewApply) -> PreviewApplyResult`, wired in `bootstrap/`.

The preview writes nothing: no card, no edge, no file (the design, section 8, line 79-80, `--dry-run`).

## 2. What already exists (consumed, not changed)

- `CheckService.accepted(path) -> tuple[Proposal, PlanMetrics]` (`application/services/check_service.py`): raises
  `ProposalUnreadable(reason)`, `ProposalMalformed(problems)`, `ProposalRejected(verdict)`.
- `PlanningController(checks).check(cmd)` maps those three errors to `Unreadable(e.reason)`, `Malformed(e.problems)`,
  `Invalid(e.verdict.findings, e.verdict.metrics)`. `preview` maps them the same way.
- Part a: `keyed(cards) -> dict[str, BoardCard]` (`application/logic/plan_key.py`), `card_text(proposal, card)`
  (`application/logic/card_text.py`), `apply_plan(proposal, existing) -> ApplyPlan` (`application/logic/apply_plan.py`),
  `BoardCard(card_id, description, blocked_by)` (`domain/board_card.py`), `PlannedCard`, `PlannedEdge`, `ApplyPlan`
  (`domain/published.py`).
- Board contract (`unlit.modules.board.contract`): `ShowTree(cwd: Path, card_id: str | None)`; `ShowTreeResult = Grown |
  Outside | Missing | Foreign`; `Grown(trees: tuple[CardTree, ...])`; `CardTree(card: Card, status, blockers:
  tuple[Blocker, ...], children: tuple[CardTree, ...])`, children oldest first; `Card.id`, `Card.description: str |
  None`; `Blocker.id`; `Outside(start: str)`, `Missing(card_id)`, `Foreign(card_id, owner: Owner)`, `Owner.name`.
  `BoardController.tree(cmd: ShowTree) -> ShowTreeResult`.
- Bootstrap: `_board(...)` is built before `_planning(...)` in `build_app` (`unlit/bootstrap/app.py:274-275`).

## 3. Behavior

### 3.1 `PlanBoardRefused` (`domain/errors.py`)

`PlanBoardRefused(message: str)`, an `Exception` with `.message`, in the style of the three errors already there: the
board would not answer; `message` is the board's reason and is never empty.

### 3.2 The port `PlanBoard` (`application/ports/plan_board.py`)

`PlanBoard(Protocol).cards(repo_dir: Path) -> tuple[BoardCard, ...]`: every card of the board of the project at or above
`repo_dir`, each card before the cards below it (its children, theirs, and so on), whatever its status. Raises
`PlanBoardRefused` with the board's reason when the board does not answer. Reads only. Task 10 adds the write side
(`add`, `block`); this card does not.

### 3.3 The adapter `BoardPlanBoard` (`adapters/board_plan_board.py`)

`class BoardPlanBoard(PlanBoard)`, built as `BoardPlanBoard(board: _Board)`, where `_Board` is a private `Protocol` with
the one method `tree(self, cmd: ShowTree) -> ShowTreeResult`. The adapter imports `unlit.modules.board.contract` only.

`cards(repo_dir)` asks `board.tree(ShowTree(repo_dir, None))` once, and:

- `Grown(trees)`: the trees flattened depth first, pre-order: a tree's card, then each child tree in the order given,
  then the next root tree. Each card becomes `BoardCard(card_id=card.id, description=card.description,
  blocked_by=<the ids of its blockers, in the order given>)`. Every blocker's id is taken, whatever its `kind` (card,
  issue, document, or not found): `apply_plan` only asks whether a proposal blocker's board id is among them.
- `Outside(start)`: raises `PlanBoardRefused(f"no registered project at or above {start}; run `unlit init` there")`
  (the board CLI's own words, `unlit/cli/commands/board.py:256`).
- `Missing(card_id)`: raises `PlanBoardRefused(f"no card with id {card_id}")`.
- `Foreign(card_id, owner)`: raises `PlanBoardRefused(f"card {card_id} belongs to project {owner.name}")`.

With `card_id=None` the board does not answer `Missing` or `Foreign` in practice; the adapter maps them so that the
match is total.

### 3.4 `ApplyService` (`application/services/apply_service.py`)

`ApplyService(checks: CheckService, board: PlanBoard)`. `preview(repo_dir: Path, path: Path) -> ApplyPlan`:

1. `proposal, _ = checks.accepted(path)`: the file is checked first, so a file that is not accepted is reported as such
   even when `repo_dir` is in no project, and the board is not read for it;
2. `board.cards(repo_dir)`;
3. `keyed(...)` of those cards;
4. `apply_plan(proposal, <the keyed cards>)`, returned.

It writes nothing and lets every error of `checks` and of `board` through unchanged.

### 3.5 Contract and controller

- `contract/commands.py`: `PreviewApply(repo_dir: Path, path: Path)`, frozen.
- `contract/results.py`: `Previewed(plan: ApplyPlan)` (the steps an apply would take, `kept` and `unplanned`);
  `Refused(message: str, created: tuple[str, ...] = ())` (the board would not answer; `created` lists the plan keys of
  cards created before the refusal; a preview creates none, so it is always `()` here, and Task 10 fills it);
  `PreviewApplyResult = Previewed | Invalid | Malformed | Unreadable | Refused`. Docstrings state the contract only.
- `contract/__init__.py` adds `PreviewApply`, `Previewed`, `Refused`, `PreviewApplyResult`, `ApplyPlan`,
  `PlannedCard`, `PlannedEdge` to its imports and `__all__`.
- `PlanningController(checks: CheckService, applies: ApplyService)`. `preview(cmd) -> PreviewApplyResult`: `Previewed`
  of `applies.preview(cmd.repo_dir, cmd.path)`; `ProposalUnreadable` → `Unreadable(e.reason)`, `ProposalMalformed` →
  `Malformed(e.problems)`, `ProposalRejected` → `Invalid(e.verdict.findings, e.verdict.metrics)`, `PlanBoardRefused` →
  `Refused(e.message)`. `check` is unchanged in behavior.

### 3.6 Wiring (`unlit/bootstrap/`)

- `ports.py`: `PlanningPorts` gains `board: PlanBoard`.
- `app.py`: `_planning(*, files: LocalFiles, board: BoardController)`; `PlanningPorts(files=LocalProposalFiles(files),
  board=BoardPlanBoard(board))`; `applies = ApplyService(checks, ports.board)`; returns `PlanningController(checks,
  applies)`. `build_app` passes the board controller it already built.
- `app.py` already imports planning's `CheckService` as `PlanningCheckService` (line 96, because the `workflow` module has
  a `CheckService` too); the new `ApplyService` has no clash and is imported by its own name.

## 4. Error paths, in order of precedence

| Situation | Result |
|---|---|
| file cannot be read | `Unreadable(reason)`; board not read |
| text is not a proposal | `Malformed(problems)`; board not read |
| proposal breaks a rule | `Invalid(findings, metrics)`; board not read |
| `repo_dir` in no registered project | `Refused("no registered project at or above <start>; run `unlit init` there")` |
| otherwise | `Previewed(plan)`; board unchanged |

## 5. Tests

### 5.1 Rig: `tests/modules/planning/application/wired.py`

The fake id source of each `wired_app()` counts from `UUID(int=1)` on its own, so two apps that both write would hand
out the same ids. Hence:

- `board(*commands: Sequence[str]) -> None`: makes `REPO` (parents, `exist_ok`), builds **one** `wired_app()`, and,
  with `contextlib.chdir(REPO)`, runs `init` and then each command in order through `CliRunner().invoke(app.cli,
  list(command), obj=app)`; a command that exits non-zero raises `AssertionError` naming the command and its output
  (as `_invoked` in `tests/modules/runs/application/wired.py:522` does).
- `tree() -> list`: `unlit tree` run the same way on a new `wired_app()` (it only reads), with the working directory
  `REPO`; returns `json.loads(stdout)["data"]`.
- `controller(files)` is unchanged; its app only reads the board, so a separate app is safe.

### 5.2 Unit tier: `tests/modules/planning/adapters/test_board_plan_board.py`

Why unit: the dead-code guard reaches `adapters/` from the unit tier (the design, section 10, line 245-246). A stub
`_StubBoard` with one `tree(cmd)` method answers a given board contract value and keeps each command asked, as
`StubProfile` does in `tests/modules/runs/adapters/test_profile_run_settings.py`. Board contract values are built
directly (`Card`, `CardTree`, `Blocker`, `Owner`, `Grown`, `Outside`, `Missing`, `Foreign`); `REPO = Path("/w/repo")`.

- `test_every_card_is_listed_a_card_before_those_below_it`: two roots, the first with a child that has a child; the
  result is the cards in pre-order (root 1, child, grandchild, root 2) with their ids and descriptions (one of them
  `None`), and the stub was asked exactly `[ShowTree(REPO, None)]`.
- `test_a_card_s_blockers_are_listed_by_id`: a card with three blockers of kinds `card`, `issue` and `None`; its
  `blocked_by` is their three ids in the order given.
- `test_a_folder_outside_every_project_is_refused`: `Outside("/w/repo")` raises `PlanBoardRefused` whose `message` is
  `"no registered project at or above /w/repo; run `unlit init` there"`.
- `test_a_missing_or_foreign_card_is_refused_naming_it`: parametrized over `Missing("c1")` and `Foreign("c1",
  Owner("p", "other"))`; each raises `PlanBoardRefused` whose `message` contains `"c1"`.

### 5.3 Integration tier: `tests/modules/planning/application/test_preview_apply.py`

Why integration: `ports/`, `services/`, `controller.py` and `contract/` are reached through the controller of the
wired app, with the real board in the sandbox (the design, section 10, lines 246-250; `stand-ins`: no fake, no mock of
`PlanBoard` or `ProposalFiles`). `scenario-coverage` asks one `given, when, then` table with a row per variant of
`PreviewApplyResult`.

Module data: `P = REPO / "proposal.json"`; `OUT = SANDBOX / "elsewhere"` (a sibling of `REPO`, under no project);
`_CHAINED = proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=("V1",)), subtask("s2", "s",
blocked_by=("s1",), spec_refs=("V1",)), requirements=("V1",))`; `_ONE = proposal(milestone(), story("s"),
subtask("s1", "s", spec_refs=("V1",)), requirements=("V1",))`. `_ADDED` = the board commands that create the three
cards of `_ONE`, each `("add", "--title", card.title, "--description", card_text(_ONE, card))`, flat (no `--parent`:
`apply_plan` keys kept cards by trailer only; parents need board ids this rig does not return).

`given` is `(files, commands)`; the body is `board(*commands)` then `assert controller(files).preview(when) == then`.
No `if`, `match`, `try`, `for` or `while` in the body.

| id | given | when | then |
|---|---|---|---|
| `empty-board` | `{P: text(_CHAINED)}`, no command | `PreviewApply(REPO, P)` | `Previewed(ApplyPlan(steps=(PlannedCard("m", "Milestone m", card_text(_CHAINED, m), None, ()), PlannedCard("s", "Story s", …, "m", ()), PlannedCard("s1", "Subtask s1", …, "s", ()), PlannedCard("s2", "Subtask s2", …, "s", ("s1",))), kept=(), unplanned=()))`, the steps written out, not computed by `apply_plan` |
| `all-applied` | `{P: text(_ONE)}`, `_ADDED` | `PreviewApply(REPO, P)` | `Previewed(ApplyPlan(steps=(), kept=("x/m", "x/s", "x/s1"), unplanned=()))` |
| `invalid` | a proposal with a SIZE finding (`est_lines=MAX_LINES + 100`), no command | `PreviewApply(REPO, P)` | `Invalid((Finding("SIZE", …),), metrics)` as in `test_check_proposal.py` |
| `malformed` | `{P: "{,"}`, no command | `PreviewApply(REPO, P)` | `Malformed((ProposalProblem("$", <non-empty text>),))` |
| `unreadable` | `{}`, no command | `PreviewApply(REPO, P)` | `Unreadable(<non-empty text>)` |
| `no-project` | `{OUT / "proposal.json": text(_ONE)}`, no command | `PreviewApply(OUT, OUT / "proposal.json")` | `Refused("no registered project at or above <OUT>; run `unlit init` there")` |

For `no-project`, `<OUT>` is the folder as the board reports it in `Outside.start`; the plan states whether that is
`str(OUT)` or `str(OUT.resolve())` after reading the board's lookup, and pins the exact string. A matcher like
`_Text` of `test_check_proposal.py` may be reused (copied into this file) for the non-empty texts.

Standalone, same file:

- `test_a_preview_leaves_the_board_as_it_was`: `board(*_ADDED[:1])` (the milestone only), `before = tree()`, preview
  `_ONE` (steps exist), `assert tree() == before`; and the result is `Previewed` with two `PlannedCard` steps (`s`,
  `s1`) and `kept == ("x/m",)`.

## 6. Guards (the design, section 10, lines 242-257; the plan, lines 521-537)

- `dead-code` (port): `PlanBoard` is named by `apply_service.py` and `board_plan_board.py`.
- `must-import`: the adapter imports `unlit.modules.board.contract`.
- `scenario-coverage`: `PreviewApplyResult` by `test_preview_apply.py`.
- `dead-code` (untested): port, service and contract types through the table; adapter through its unit test.
- `pass-through`: `ApplyService.preview` makes four calls. If the guard lists `PlanningController.preview`, follow its
  `fix:` line; if that would remove the controller method, **stop and escalate**.
- `stand-ins`: no fake and no mock of `PlanBoard`; no new `Fake*` class.
- If `dead-code` flags `Refused.created` (reached only by construction here), follow its `fix:` line; if it asks to
  drop the field (Task 10's contract), stop and escalate.
- Before creating each new file run `uv run xarch where <path>`.

## 7. Constraints (every card of M10; the plan, Global Constraints, lines 19-40)

- At most about 300 changed lines of code and tests (expected about 240). If the count clearly passes 300, stop and
  escalate; the split point is the adapter with its unit test first, the service, contract, controller and table
  second.
- No Pydantic in `unlit/modules/planning/`; frozen dataclasses. No `#` comments in `unlit/` or `tests/`. Docstrings
  state the contract only.
- Temporary files only in the sandbox of `tests/fakes/edges.py`; no test asserts on the wall clock.
- No change to `runs`, `runstore`, `workflow`, `board`, the profile, `tests/architecture/`, `tests/recordings/`.
- Commit line: `planning: the preview of an apply reads the board and writes nothing`.

## 8. Out of scope

- The write side: `PlanBoard.add` and `.block`, `ApplyService.apply`, `ApplyProposal`, `ApplyProposalResult`, filling
  `Refused.created` (Task 10).
- The command `unlit plan apply [--dry-run]` and its JSON envelope `would_create` / `would_block` (Task 11).
- The shape check after an apply (`runs.check`, V12) and the STRUCTURE/`unlit check` acceptance test (V14, Task 12).
- Any change to part a's pure functions.

---

# B3b planning: the preview of an apply Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The read side of the apply through the real controller: `PlanningController.preview(PreviewApply) -> PreviewApplyResult` checks a proposal file, reads the board once through the new port `PlanBoard`, and returns the steps an apply would take, writing nothing.

**Architecture:** A new domain error `PlanBoardRefused`, a read-only port `PlanBoard` (`application/ports/plan_board.py`) and its adapter `BoardPlanBoard` (`adapters/board_plan_board.py`) over the board controller's `tree`; a new service `ApplyService.preview` that chains `CheckService.accepted`, `PlanBoard.cards`, `keyed` and `apply_plan` (part a); new contract types `PreviewApply`, `Previewed`, `Refused`, `PreviewApplyResult`; the controller gains `preview`; `bootstrap/` wires the adapter over the board controller it already builds.

**Tech Stack:** Python 3.13 (frozen `dataclasses`, `typing.Protocol`, structural `match`), pytest (unit tier with a stub client; integration tier through `wired_app()` and `typer.testing.CliRunner`), ruff (line length 140), xarch.

**Spec:** `docs/superpowers/specs/b3b-planning-the-23be9667.md` (copied in full above this plan, as the brief asks).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, and never a whole folder (`tests/`, `tests/modules/`, `tests/modules/planning/`). Run only `uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py`, `uv run pytest -q tests/modules/planning/application/test_preview_apply.py`, `uv run pytest -q tests/modules/planning/application/test_check_proposal.py`, `uv run ruff check`, `uv run xarch check --strict`. A reviewer does not run the suite either. Wrap each run in `timeout 600` so a stuck run cannot eat the step.
- No Pydantic in `unlit/modules/planning/`; frozen dataclasses. No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- Temporary files only in the sandbox of `tests/fakes/edges.py` (`SANDBOX`, `REPO`); no test asserts on the wall clock.
- No change to `runs`, `runstore`, `workflow`, `board`, the profile, `tests/architecture/`, `tests/recordings/`. Part a's pure functions (`plan_key.py`, `card_text.py`, `apply_plan.py`) and `tests/modules/planning/builders.py` are consumed, not changed.
- No fake and no mock of `PlanBoard` or `ProposalFiles`; no new `Fake*` class (`stand-ins`). The adapter's unit test uses a stub of the board controller (`_StubBoard`), which is the adapter's client, not a stand-in for a port.
- Guards: `pass-through` does not list `PlanningController.preview` (it has four handlers). If it ever does and its `fix:` would remove the controller method: **stop and escalate**. If `dead-code` flags `Refused.created` and its `fix:` asks to drop the field: **stop and escalate** (Task 10's contract). Neither fired when this plan was written: the code below was run once, then removed, with ruff and `xarch check --strict` clean after each task.
- Size: the code below, measured with ruff and xarch clean, is about 400 changed lines (code about 150, tests about 250; Task 1 about 140, Task 2 about 260). That is above the spec's estimate of 240 and its 300 line: the spec's six table rows and four unit tests take about 250 lines on their own, and the five Review Focus rows add about 20. This is the planned size, not a reason for the implementer to stop; stop and escalate only if the diff grows clearly past about 440 lines. If the run splits the card, the split point is between Task 1 (adapter with its unit test) and Task 2 (service, contract, controller, wiring, table), as the spec's section 7 says; each task is green on its own.
- Commit line of the card: `planning: the preview of an apply reads the board and writes nothing` (Task 2). Task 1 commits with its own line, given in its step. The `Plan-Hash` trailer is added by the run's tooling; do not invent one.
- `<OUT>` in the `no-project` row is `str(OUT)`, the folder exactly as passed: the adapter passes `repo_dir` unchanged in `ShowTree(repo_dir, None)`, and the board's `CardService._project` builds `Outside.start` from `required_project(str(cwd), ...)` with no `resolve()` (`unlit/modules/board/application/services/card_service.py:161-162`, `unlit/modules/board/application/logic/required_project.py`).

## Review Focus

1. A preview run from a folder below the project root (`REPO / "sub"`, which need not exist): the board of the project above is read, as "at or above" promises. Pinned in Task 2, table row `below-the-project`.
2. Cards on the board that no apply made (no `Plan-Key` trailer, added by hand): ignored, every proposal card still planned. Pinned in Task 2, table row `hand-made-card`.
3. A kept card on the board that lacks a blocker the proposal gives it (cards added flat, no edge): the preview plans the edge, and the edge is the only step. Pinned in Task 2, table row `edge-missing`.
4. A card of the same slug on the board that the proposal no longer has: listed in `unplanned`, no step for it. Pinned in Task 2, table row `unplanned`.
5. A file that is not accepted, previewed from a folder in no project: the file's problem is reported (`Malformed`), not the board's refusal, because the file is checked first. Pinned in Task 2, table row `not-accepted-outside-every-project`.

---

## File Structure

- **Modify** `unlit/modules/planning/domain/errors.py` (append after `ProposalRejected`, line 26): `PlanBoardRefused`.
- **Create** `unlit/modules/planning/application/ports/plan_board.py`: the port `PlanBoard`, read side only.
- **Create** `unlit/modules/planning/adapters/board_plan_board.py`: `BoardPlanBoard` over the board controller's `tree`, with its private `_Board` protocol and a private `_flattened` helper.
- **Create** `tests/modules/planning/adapters/test_board_plan_board.py`: the adapter's unit test.
- **Create** `unlit/modules/planning/application/services/apply_service.py`: `ApplyService.preview`.
- **Modify** `unlit/modules/planning/contract/commands.py`: `PreviewApply`.
- **Modify** `unlit/modules/planning/contract/results.py`: `Previewed`, `Refused`, `PreviewApplyResult`.
- **Modify** `unlit/modules/planning/contract/__init__.py`: export the new types and `ApplyPlan`, `PlannedCard`, `PlannedEdge`.
- **Modify** `unlit/modules/planning/application/controller.py`: `PlanningController(checks, applies)`, `preview`, and one private `_not_accepted` that maps the three proposal errors for both `check` and `preview` (so the three `except` arms are not written twice; `check` behaves as before).
- **Modify** `unlit/bootstrap/ports.py`: `PlanningPorts.board: PlanBoard`.
- **Modify** `unlit/bootstrap/app.py`: `_planning(*, files, board)`, wiring `BoardPlanBoard` and `ApplyService`.
- **Modify** `tests/modules/planning/application/wired.py`: `board(*commands)` and `tree()`.
- **Create** `tests/modules/planning/application/test_preview_apply.py`: the scenario table and the standalone "writes nothing" test.

`uv run xarch where` was run for every new file when this plan was written: the port, adapter and service are in the parts named above; the adapter's test is unit tier (may import `unlit.modules.board.contract` and the planning adapter, domain and ports; no fakes); `test_preview_apply.py` is integration tier mirroring `application/controller.py` (may import `bootstrap/`, `tests/fakes/`). `xarch where` also proposes `tests/modules/planning/application/ports/test_plan_board.py` and `.../services/test_apply_service.py`; the spec (section 5.3) reaches both through the controller table instead, and `xarch check --strict` is clean that way. Run `uv run xarch where <path>` yourself before creating each new file anyway, as the spec's section 6 asks.

---

### Task 1: `PlanBoardRefused`, the port `PlanBoard` and the adapter `BoardPlanBoard`

**Files:**
- Modify: `unlit/modules/planning/domain/errors.py` (append at the end, after line 26)
- Create: `unlit/modules/planning/application/ports/plan_board.py`
- Create: `unlit/modules/planning/adapters/board_plan_board.py`
- Test: `tests/modules/planning/adapters/test_board_plan_board.py`

**Interfaces:**
- Consumes (already in the repo): `BoardCard(card_id: str, description: str | None, blocked_by: tuple[str, ...])` from `unlit.modules.planning.domain.board_card`; from `unlit.modules.board.contract`: `ShowTree(cwd: Path, card_id: str | None)`, `ShowTreeResult = Grown | Outside | Missing | Foreign`, `Grown(trees: tuple[CardTree, ...])`, `CardTree(card: Card, status: str, blockers: tuple[Blocker, ...], children: tuple[CardTree, ...])`, `Card(id, title, description, status, parent_id, created_at, updated_at)`, `Blocker(id, kind, project, title, status, released)`, `Outside(start: str)`, `Missing(card_id: str)`, `Foreign(card_id: str, owner: Owner)`, `Owner(id: str, name: str)`.
- Produces:
  - `PlanBoardRefused(message: str)` in `unlit.modules.planning.domain.errors`, an `Exception` with `.message`.
  - `PlanBoard(Protocol)` in `unlit.modules.planning.application.ports.plan_board` with `cards(self, repo_dir: Path) -> tuple[BoardCard, ...]`.
  - `BoardPlanBoard(board)` in `unlit.modules.planning.adapters.board_plan_board`, implementing `PlanBoard`; `board` is anything with `tree(self, cmd: ShowTree) -> ShowTreeResult` (in the app: the `BoardController`).

- [ ] **Step 1: Check where the new files go**

Run:
```bash
uv run xarch where unlit/modules/planning/application/ports/plan_board.py
uv run xarch where unlit/modules/planning/adapters/board_plan_board.py
uv run xarch where tests/modules/planning/adapters/test_board_plan_board.py
```
Expected: `application/ports/ in module 'planning'`, `adapters/ in module 'planning'`, `test, unit tier` (`may import: ... any module's contract/`, `fakes: may not import them`).

- [ ] **Step 2: Write the failing test**

Create `tests/modules/planning/adapters/test_board_plan_board.py`:

```python
from pathlib import Path

import pytest

from unlit.modules.board.contract import (
    Blocker,
    Card,
    CardTree,
    Foreign,
    Grown,
    Missing,
    Outside,
    Owner,
    ShowTree,
    ShowTreeResult,
)
from unlit.modules.planning.adapters.board_plan_board import BoardPlanBoard
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import PlanBoardRefused

REPO = Path("/w/repo")


class _StubBoard:
    """Answers every `tree` with `answer`; keeps each command asked, in order."""

    def __init__(self, answer: ShowTreeResult) -> None:
        self.answer = answer
        self.asked: list[ShowTree] = []

    def tree(self, cmd: ShowTree) -> ShowTreeResult:
        self.asked.append(cmd)
        return self.answer


def _tree(card_id: str, description: str | None = None, *, status: str = "todo", blockers: tuple[Blocker, ...] = (),
          children: tuple[CardTree, ...] = ()) -> CardTree:
    card = Card(id=card_id, title=f"Card {card_id}", description=description, status=status, parent_id=None,
                created_at="2026-01-01T00:00:00+00:00", updated_at="2026-01-01T00:00:00+00:00")
    return CardTree(card=card, status=status, blockers=blockers, children=children)


def _blocker(blocker_id: str, kind: str | None) -> Blocker:
    return Blocker(id=blocker_id, kind=kind, project=None, title=None, status=None, released=False)


def test_every_card_is_listed_a_card_before_those_below_it():
    board = _StubBoard(Grown((
        _tree("r1", "root one", children=(_tree("c1", "child", children=(_tree("g1", "grandchild", status="done"),)),)),
        _tree("r2", None, status="archived"),
    )))

    cards = BoardPlanBoard(board).cards(REPO)

    assert cards == (
        BoardCard("r1", "root one", ()),
        BoardCard("c1", "child", ()),
        BoardCard("g1", "grandchild", ()),
        BoardCard("r2", None, ()),
    )
    assert board.asked == [ShowTree(REPO, None)]


def test_a_card_s_blockers_are_listed_by_id():
    blockers = (_blocker("b1", "card"), _blocker("i1", "issue"), _blocker("gone", None))
    board = _StubBoard(Grown((_tree("c1", "blocked", blockers=blockers),)))

    assert BoardPlanBoard(board).cards(REPO) == (BoardCard("c1", "blocked", ("b1", "i1", "gone")),)


def test_a_folder_outside_every_project_is_refused():
    with pytest.raises(PlanBoardRefused) as refused:
        BoardPlanBoard(_StubBoard(Outside("/w/repo"))).cards(REPO)

    assert refused.value.message == "no registered project at or above /w/repo; run `unlit init` there"


@pytest.mark.parametrize("answer", [Missing("c1"), Foreign("c1", Owner("p", "other"))])
def test_a_missing_or_foreign_card_is_refused_naming_it(answer):
    with pytest.raises(PlanBoardRefused) as refused:
        BoardPlanBoard(_StubBoard(answer)).cards(REPO)

    assert "c1" in refused.value.message
```

Notes for the engineer: the statuses `done` and `archived` are there to show the adapter keeps a card whatever its status. The stub records commands only to check the adapter asks the board once, for the whole board (`card_id=None`); that is the adapter's translation, not a port call.

- [ ] **Step 3: Run the test to verify it fails**

Run: `timeout 600 uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.planning.adapters.board_plan_board'`.

- [ ] **Step 4: Add the error**

Append to `unlit/modules/planning/domain/errors.py` (after the class `ProposalRejected`, keeping two blank lines between classes):

```python


class PlanBoardRefused(Exception):
    """The board would not answer; `message` is the board's reason and is never empty."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
```

- [ ] **Step 5: Add the port**

Create `unlit/modules/planning/application/ports/plan_board.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.planning.domain.board_card import BoardCard


class PlanBoard(Protocol):
    def cards(self, repo_dir: Path) -> tuple[BoardCard, ...]:
        """Every card of the board of the project at or above `repo_dir`, whatever its status, each card before the
        cards below it (its children, theirs, and so on). Raises `PlanBoardRefused` with the board's reason when the
        board does not answer. Reads only."""
        ...
```

- [ ] **Step 6: Add the adapter**

Create `unlit/modules/planning/adapters/board_plan_board.py`:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.board.contract import CardTree, Foreign, Grown, Missing, Outside, ShowTree, ShowTreeResult
from unlit.modules.planning.application.ports.plan_board import PlanBoard
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import PlanBoardRefused


class _Board(Protocol):
    def tree(self, cmd: ShowTree) -> ShowTreeResult: ...


class BoardPlanBoard(PlanBoard):
    """The board module's board, read through its controller's `tree`; every blocker's id is kept, whatever its kind,
    and a refusal's message is the board command's own words."""

    def __init__(self, board: _Board) -> None:
        self._board = board

    def cards(self, repo_dir: Path) -> tuple[BoardCard, ...]:
        match self._board.tree(ShowTree(repo_dir, None)):
            case Grown(trees):
                return tuple(card for tree in trees for card in _flattened(tree))
            case Outside(start):
                raise PlanBoardRefused(f"no registered project at or above {start}; run `unlit init` there")
            case Missing(card_id):
                raise PlanBoardRefused(f"no card with id {card_id}")
            case Foreign(card_id, owner):
                raise PlanBoardRefused(f"card {card_id} belongs to project {owner.name}")


def _flattened(tree: CardTree) -> tuple[BoardCard, ...]:
    card = BoardCard(card_id=tree.card.id, description=tree.card.description,
                     blocked_by=tuple(blocker.id for blocker in tree.blockers))
    return (card, *(each for child in tree.children for each in _flattened(child)))
```

`_flattened` is pre-order: the tree's own card, then each child tree in the order given. Recursion depth is the board's nesting depth (milestone, story, subtask), so it is shallow.

- [ ] **Step 7: Run the test to verify it passes**

Run: `timeout 600 uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py`
Expected: `5 passed`.

- [ ] **Step 8: Lint and architecture check**

Run:
```bash
timeout 600 uv run ruff check
timeout 600 uv run xarch check --strict
```
Expected: `All checks passed!` and `OK: no violations` (the port is named by the adapter, the adapter is reached by its unit test; this was the result when the plan was written). If ruff reports only import order (`I001`), run `uv run ruff check --fix` and re-run.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/planning/domain/errors.py unlit/modules/planning/application/ports/plan_board.py \
        unlit/modules/planning/adapters/board_plan_board.py tests/modules/planning/adapters/test_board_plan_board.py
git commit -m "planning: the board as an apply reads it"
```

---

### Task 2: `ApplyService.preview`, the contract, `PlanningController.preview` and the wiring

**Files:**
- Create: `unlit/modules/planning/application/services/apply_service.py`
- Modify: `unlit/modules/planning/contract/commands.py` (append after `CheckProposal`, line 7)
- Modify: `unlit/modules/planning/contract/results.py:3` (import) and append after line 36
- Modify: `unlit/modules/planning/contract/__init__.py` (whole file)
- Modify: `unlit/modules/planning/application/controller.py` (whole file)
- Modify: `unlit/bootstrap/ports.py:19` (import) and `:76-79` (`PlanningPorts`)
- Modify: `unlit/bootstrap/app.py:94-96` (imports), `:275` (call), `:473-478` (`_planning`)
- Modify: `tests/modules/planning/application/wired.py` (whole file)
- Test: `tests/modules/planning/application/test_preview_apply.py`

**Interfaces:**
- Consumes:
  - From Task 1: `PlanBoard.cards(repo_dir: Path) -> tuple[BoardCard, ...]`; `BoardPlanBoard(board)`; `PlanBoardRefused(message)` with `.message`.
  - Already in the repo: `CheckService.accepted(path: Path) -> tuple[Proposal, PlanMetrics]` (raises `ProposalUnreadable(reason)`, `ProposalMalformed(problems)`, `ProposalRejected(verdict)`); `keyed(cards: Sequence[BoardCard]) -> dict[str, BoardCard]` (`application/logic/plan_key.py`); `apply_plan(proposal: Proposal, existing: Mapping[str, BoardCard]) -> ApplyPlan` (`application/logic/apply_plan.py`); `card_text(proposal, card) -> str` (`application/logic/card_text.py`); `ApplyPlan(steps, kept, unplanned)`, `PlannedCard(key, title, text, parent, blocked_by)`, `PlannedEdge(key, by)` (`domain/published.py`); `wired_app()`, `REPO`, `SANDBOX` (`tests/fakes/edges.py`); builders `milestone`, `story`, `subtask`, `proposal`, `text` (`tests/modules/planning/builders.py`).
- Produces:
  - `ApplyService(checks: CheckService, board: PlanBoard)` with `preview(repo_dir: Path, path: Path) -> ApplyPlan`.
  - In `unlit.modules.planning.contract`: `PreviewApply(repo_dir: Path, path: Path)`; `Previewed(plan: ApplyPlan)`; `Refused(message: str, created: tuple[str, ...] = ())`; `PreviewApplyResult = Previewed | Invalid | Malformed | Unreadable | Refused`; re-exports `ApplyPlan`, `PlannedCard`, `PlannedEdge`.
  - `PlanningController(checks: CheckService, applies: ApplyService)` with `check(cmd: CheckProposal) -> CheckProposalResult` (unchanged behavior) and `preview(cmd: PreviewApply) -> PreviewApplyResult`.
  - `PlanningPorts(files: ProposalFiles, board: PlanBoard)`.
  - Test rig: `board(*commands: Sequence[str]) -> None`, `tree() -> list` in `tests/modules/planning/application/wired.py`.

- [ ] **Step 1: Check where the new files go**

Run:
```bash
uv run xarch where unlit/modules/planning/application/services/apply_service.py
uv run xarch where tests/modules/planning/application/test_preview_apply.py
```
Expected: `application/services/ in module 'planning'` and `test, integration tier`, `mirrors: application/controller.py`.

- [ ] **Step 2: Add the rig helpers `board` and `tree`**

Replace the whole of `tests/modules/planning/application/wired.py` with:

```python
"""The planning use cases over the real program, with the test's proposal files on disk in the sandbox."""
import contextlib
import json
import os
from collections.abc import Mapping, Sequence
from pathlib import Path

from typer.testing import CliRunner

from tests.fakes.edges import REPO, SANDBOX, wired_app
from unlit.bootstrap.app import App
from unlit.modules.planning.application.controller import PlanningController


def controller(files: Mapping[Path, str] | None = None) -> PlanningController:
    """The planning controller of `wired_app()`, after `REPO` is made and each text of `files` is written as its UTF-8
    bytes with its parent folders. A path not under `SANDBOX` raises `ValueError` before that path is written."""
    REPO.mkdir(parents=True, exist_ok=True)
    for path, text in (files or {}).items():
        _write(path, text)
    return wired_app().planning


def board(*commands: Sequence[str]) -> None:
    """`REPO` made and registered with `unlit init`, then each of `commands` run there in order, all on one
    `wired_app()`; a command that exits non-zero raises `AssertionError` naming it and its output."""
    REPO.mkdir(parents=True, exist_ok=True)
    app = wired_app()
    with contextlib.chdir(REPO):
        for command in (("init",), *commands):
            _invoked(app, command)


def tree() -> list:
    """The `data` of `unlit tree` run in `REPO` on a new `wired_app()`."""
    with contextlib.chdir(REPO):
        return json.loads(_invoked(wired_app(), ("tree",)))["data"]


def _invoked(app: App, command: Sequence[str]) -> str:
    result = CliRunner().invoke(app.cli, list(command), obj=app)
    if result.exit_code != 0:
        raise AssertionError(f"unlit {' '.join(command)} exited {result.exit_code}: {result.output}")
    return result.stdout


def _write(path: Path, text: str) -> None:
    if not path.is_absolute() or not Path(os.path.normpath(path)).is_relative_to(SANDBOX):
        raise ValueError(f"controller() writes only under the sandbox, not {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
```

Why one app for all commands of `board`: each `wired_app()` has its own fake id source counting from `UUID(int=1)`, so two apps that both write would hand out the same ids. `tree()` and `controller()` only read, so a separate app is safe.

- [ ] **Step 3: Write the failing test**

Create `tests/modules/planning/application/test_preview_apply.py`:

```python
"""Use case: preview the apply of a proposal file to the board."""
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.planning.application.wired import board, controller, tree
from tests.modules.planning.builders import milestone, proposal, story, subtask, text
from unlit.modules.planning.application.logic.card_text import card_text
from unlit.modules.planning.contract import (
    ApplyPlan,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    PlannedCard,
    PlannedEdge,
    Previewed,
    PreviewApply,
    ProposalProblem,
    Refused,
    Unreadable,
)
from unlit.modules.planning.domain.limits import MAX_LINES

P = REPO / "proposal.json"
OUT = SANDBOX / "elsewhere"


class _Text:
    """Equal to any non-empty `str`."""

    def __eq__(self, other: object) -> bool:
        return isinstance(other, str) and bool(other)

    __hash__ = None

    def __repr__(self) -> str:
        return "<a non-empty text>"


def _added(plan):
    return tuple(("add", "--title", card.title, "--description", card_text(plan, card)) for card in plan.cards)


_CHAINED = proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=("V1",)),
                    subtask("s2", "s", blocked_by=("s1",), spec_refs=("V1",)), requirements=("V1",))
_ONE = proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=("V1",)), requirements=("V1",))
_TOO_BIG = proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=("V1",), est_lines=MAX_LINES + 100),
                    requirements=("V1",))
_ADDED = _added(_ONE)
_M, _S, _S1, _S2 = _CHAINED.cards
_ONE_STEPS = (PlannedCard("m", "Milestone m", card_text(_ONE, _ONE.cards[0]), None, ()),
              PlannedCard("s", "Story s", card_text(_ONE, _ONE.cards[1]), "m", ()),
              PlannedCard("s1", "Subtask s1", card_text(_ONE, _ONE.cards[2]), "s", ()))
_KEPT = ("x/m", "x/s", "x/s1")


@pytest.mark.parametrize("given, when, then", [
    pytest.param(({P: text(_CHAINED)}, ()), PreviewApply(REPO, P),
                 Previewed(ApplyPlan(steps=(PlannedCard("m", "Milestone m", card_text(_CHAINED, _M), None, ()),
                                            PlannedCard("s", "Story s", card_text(_CHAINED, _S), "m", ()),
                                            PlannedCard("s1", "Subtask s1", card_text(_CHAINED, _S1), "s", ()),
                                            PlannedCard("s2", "Subtask s2", card_text(_CHAINED, _S2), "s", ("s1",))),
                                     kept=(), unplanned=())),
                 id="empty-board"),
    pytest.param(({P: text(_ONE)}, _ADDED), PreviewApply(REPO, P), Previewed(ApplyPlan((), _KEPT, ())), id="all-applied"),
    pytest.param(({P: text(_ONE)}, _ADDED), PreviewApply(REPO / "sub", P), Previewed(ApplyPlan((), _KEPT, ())),
                 id="below-the-project"),
    pytest.param(({P: text(_ONE)}, (("add", "--title", "by hand"),)), PreviewApply(REPO, P),
                 Previewed(ApplyPlan(_ONE_STEPS, (), ())), id="hand-made-card"),
    pytest.param(({P: text(_CHAINED)}, _added(_CHAINED)), PreviewApply(REPO, P),
                 Previewed(ApplyPlan((PlannedEdge("s2", "s1"),), (*_KEPT, "x/s2"), ())), id="edge-missing"),
    pytest.param(({P: text(_ONE)}, _added(_CHAINED)), PreviewApply(REPO, P), Previewed(ApplyPlan((), _KEPT, ("x/s2",))),
                 id="unplanned"),
    pytest.param(({P: text(_TOO_BIG)}, ()), PreviewApply(REPO, P),
                 Invalid((Finding("SIZE", "cards[2].est_lines", f"est_lines is {MAX_LINES + 100}; at most {MAX_LINES}"),),
                         PlanMetrics(critical_path=("s1",), lanes=("s",))),
                 id="invalid"),
    pytest.param(({P: "{,"}, ()), PreviewApply(REPO, P), Malformed((ProposalProblem("$", _Text()),)), id="malformed"),
    pytest.param(({}, ()), PreviewApply(REPO, P), Unreadable(_Text()), id="unreadable"),
    pytest.param(({OUT / "proposal.json": text(_ONE)}, ()), PreviewApply(OUT, OUT / "proposal.json"),
                 Refused(f"no registered project at or above {OUT}; run `unlit init` there"), id="no-project"),
    pytest.param(({OUT / "proposal.json": "{,"}, ()), PreviewApply(OUT, OUT / "proposal.json"),
                 Malformed((ProposalProblem("$", _Text()),)), id="not-accepted-outside-every-project"),
])
def test_preview(given, when, then):
    files, commands = given
    board(*commands)

    assert controller(files).preview(when) == then


def test_a_preview_leaves_the_board_as_it_was():
    board(*_ADDED[:1])
    before = tree()

    result = controller({P: text(_ONE)}).preview(PreviewApply(REPO, P))

    assert tree() == before
    assert result == Previewed(ApplyPlan(steps=_ONE_STEPS[1:], kept=("x/m",), unplanned=()))
```

Notes for the engineer:
- `board(*commands)` always registers `REPO` (`unlit init`), even with no command; `OUT` is a sibling of `REPO` under `SANDBOX`, so it stays in no project. Every test starts in an empty sandbox (`tests/modules/planning/application/conftest.py`).
- Cards are added flat (no `--parent`, no `--blocked-by`): `apply_plan` keys kept cards by their `Plan-Key` trailer only, and this rig does not return board ids. That is why `edge-missing` plans exactly one `PlannedEdge("s2", "s1")`: the board's `s2` has no blocker.
- The `empty-board` steps are written out by hand, not computed by `apply_plan`; `card_text` is used only for each step's `text`.
- The `invalid` row's finding is the one `test_check_proposal.py` pins for the same proposal (`cards[2]` is the subtask).
- `Refused(...)` compares equal with `created=()` by default; a preview creates nothing.

- [ ] **Step 4: Run the test to verify it fails**

Run: `timeout 600 uv run pytest -q tests/modules/planning/application/test_preview_apply.py`
Expected: FAIL at collection with `ImportError: cannot import name 'ApplyPlan' from 'unlit.modules.planning.contract'`.

- [ ] **Step 5: Add the service**

Create `unlit/modules/planning/application/services/apply_service.py`:

```python
from pathlib import Path

from unlit.modules.planning.application.logic.apply_plan import apply_plan
from unlit.modules.planning.application.logic.plan_key import keyed
from unlit.modules.planning.application.ports.plan_board import PlanBoard
from unlit.modules.planning.application.services.check_service import CheckService
from unlit.modules.planning.domain.published import ApplyPlan


class ApplyService:
    """Brings the board of a project up to an accepted proposal, through `PlanBoard`."""

    def __init__(self, checks: CheckService, board: PlanBoard) -> None:
        self._checks = checks
        self._board = board

    def preview(self, repo_dir: Path, path: Path) -> ApplyPlan:
        """The steps an apply of the proposal in the file at `path` would take on the board of the project at or above
        `repo_dir`; it writes nothing. The file is checked before the board is read, so it raises as
        `CheckService.accepted` does without reading the board, and raises `PlanBoardRefused` when the board does not
        answer."""
        proposal, _ = self._checks.accepted(path)
        return apply_plan(proposal, keyed(self._board.cards(repo_dir)))
```

- [ ] **Step 6: Add the command**

Append to `unlit/modules/planning/contract/commands.py`:

```python


@dataclass(frozen=True)
class PreviewApply:
    repo_dir: Path
    path: Path
```

- [ ] **Step 7: Add the results**

In `unlit/modules/planning/contract/results.py`, change line 3 to:

```python
from unlit.modules.planning.domain.published import ApplyPlan, Finding, PlanMetrics, ProposalProblem
```

and append at the end of the file (after `CheckProposalResult = ...`):

```python


@dataclass(frozen=True)
class Previewed:
    """The proposal breaks no rule; `plan` holds the steps an apply would take, and what it would keep and leave
    unplanned."""

    plan: ApplyPlan


@dataclass(frozen=True)
class Refused:
    """The board would not answer: `message` is its reason; `created` holds the plan keys of the cards created before
    the refusal, in the order created."""

    message: str
    created: tuple[str, ...] = ()


PreviewApplyResult = Previewed | Invalid | Malformed | Unreadable | Refused
```

- [ ] **Step 8: Export the new types**

Replace the whole of `unlit/modules/planning/contract/__init__.py` with:

```python
from unlit.modules.planning.contract.commands import CheckProposal, PreviewApply
from unlit.modules.planning.contract.results import (
    Checked,
    CheckProposalResult,
    Invalid,
    Malformed,
    PreviewApplyResult,
    Previewed,
    Refused,
    Unreadable,
)
from unlit.modules.planning.domain.published import (
    ApplyPlan,
    Finding,
    PlanMetrics,
    PlannedCard,
    PlannedEdge,
    ProposalProblem,
)

__all__ = [
    "CheckProposal",
    "PreviewApply",
    "Checked",
    "Previewed",
    "Invalid",
    "Malformed",
    "Unreadable",
    "Refused",
    "CheckProposalResult",
    "PreviewApplyResult",
    "Finding",
    "ProposalProblem",
    "PlanMetrics",
    "ApplyPlan",
    "PlannedCard",
    "PlannedEdge",
]
```

- [ ] **Step 9: Add `preview` to the controller**

Replace the whole of `unlit/modules/planning/application/controller.py` with:

```python
from unlit.modules.planning.application.services.apply_service import ApplyService
from unlit.modules.planning.application.services.check_service import CheckService
from unlit.modules.planning.contract import (
    Checked,
    CheckProposal,
    CheckProposalResult,
    Invalid,
    Malformed,
    PreviewApply,
    PreviewApplyResult,
    Previewed,
    Refused,
    Unreadable,
)
from unlit.modules.planning.domain.errors import PlanBoardRefused, ProposalMalformed, ProposalRejected, ProposalUnreadable

_NOT_ACCEPTED = (ProposalUnreadable, ProposalMalformed, ProposalRejected)


class PlanningController:
    def __init__(self, checks: CheckService, applies: ApplyService) -> None:
        self._checks = checks
        self._applies = applies

    def check(self, cmd: CheckProposal) -> CheckProposalResult:
        try:
            metrics = self._checks.check(cmd.path)
        except _NOT_ACCEPTED as e:
            return _not_accepted(e)
        return Checked(metrics)

    def preview(self, cmd: PreviewApply) -> PreviewApplyResult:
        try:
            plan = self._applies.preview(cmd.repo_dir, cmd.path)
        except _NOT_ACCEPTED as e:
            return _not_accepted(e)
        except PlanBoardRefused as e:
            return Refused(e.message)
        return Previewed(plan)


def _not_accepted(error: ProposalUnreadable | ProposalMalformed | ProposalRejected) -> Unreadable | Malformed | Invalid:
    match error:
        case ProposalUnreadable():
            return Unreadable(error.reason)
        case ProposalMalformed():
            return Malformed(error.problems)
        case ProposalRejected():
            return Invalid(error.verdict.findings, error.verdict.metrics)
```

The import order (`PreviewApply`, `PreviewApplyResult`, `Previewed`) is the order `ruff check` (isort rule `I`) wants; if ruff reports `I001`, run `uv run ruff check --fix`.

- [ ] **Step 10: Wire it in `bootstrap/`**

In `unlit/bootstrap/ports.py`, add after line 18 (the `run_folders` import), keeping the imports sorted:

```python
from unlit.modules.planning.application.ports.plan_board import PlanBoard
```

and replace `PlanningPorts` (lines 75-79) with:

```python
@dataclass(frozen=True)
class PlanningPorts:
    """The adapters the planning module's services run on, one object each: the very objects they hold."""

    files: ProposalFiles
    board: PlanBoard
```

In `unlit/bootstrap/app.py`:

1. Replace lines 94-96 (the three planning imports) with:

```python
from unlit.modules.planning.adapters.board_plan_board import BoardPlanBoard
from unlit.modules.planning.adapters.local_proposal_files import LocalProposalFiles
from unlit.modules.planning.application.controller import PlanningController
from unlit.modules.planning.application.services.apply_service import ApplyService
from unlit.modules.planning.application.services.check_service import CheckService as PlanningCheckService
```

2. In `build_app`, line 275, change `planning_ports, planning = _planning(files=files)` to:

```python
    planning_ports, planning = _planning(files=files, board=board)
```

(`board` is the `BoardController` built by `_board(...)` on line 274.)

3. Replace `_planning` (lines 473-478) with:

```python
def _planning(*, files: LocalFiles, board: BoardController) -> tuple[PlanningPorts, PlanningController]:
    ports = PlanningPorts(files=LocalProposalFiles(files), board=BoardPlanBoard(board))

    checks = PlanningCheckService(ports.files)
    applies = ApplyService(checks, ports.board)

    return ports, PlanningController(checks, applies)
```

`BoardController` is already imported in `app.py` (line 72).

- [ ] **Step 11: Run the tests to verify they pass**

Run:
```bash
timeout 600 uv run pytest -q tests/modules/planning/application/test_preview_apply.py
timeout 600 uv run pytest -q tests/modules/planning/application/test_check_proposal.py
timeout 600 uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py
```
Expected: `12 passed`, `11 passed`, `5 passed` (28 in all when run together; this was the result when the plan was written).

- [ ] **Step 12: Lint and architecture check**

Run:
```bash
timeout 600 uv run ruff check
timeout 600 uv run xarch check --strict
```
Expected: `All checks passed!` and `OK: no violations`. If `xarch` lists `PlanningController.preview` under `pass-through` with a `fix:` that would remove the method, or flags `Refused.created` with a `fix:` that drops the field: stop and escalate (see Global Constraints). Any other finding: follow its `fix:` line.

- [ ] **Step 13: Check the size**

Stage this task's files (the `git add` line of Step 14), then run:
```bash
git diff --cached --shortstat
git diff --cached --shortstat HEAD~1
```
The first is this task (Task 1 is the commit `HEAD`); the second is the whole card (both tasks).
Expected: about 260 changed lines for this task and about 400 for the card. Stop and escalate only if the card is clearly past about 440 lines.

- [ ] **Step 14: Commit**

```bash
git add unlit/modules/planning/application/services/apply_service.py unlit/modules/planning/contract/commands.py \
        unlit/modules/planning/contract/results.py unlit/modules/planning/contract/__init__.py \
        unlit/modules/planning/application/controller.py unlit/bootstrap/ports.py unlit/bootstrap/app.py \
        tests/modules/planning/application/wired.py tests/modules/planning/application/test_preview_apply.py
git commit -m "planning: the preview of an apply reads the board and writes nothing"
```

---

## Self-review (done by the planner)

- **Spec coverage:** 3.1 → Task 1 Step 4; 3.2 → Task 1 Step 5; 3.3 (pre-order, blockers of every kind, three refusals with the board's words) → Task 1 Steps 2 and 6; 3.4 (check first, one board read, `keyed`, `apply_plan`) → Task 2 Step 5, pinned by the rows `malformed` / `invalid` / `not-accepted-outside-every-project` (board not reached) and `no-project`; 3.5 → Task 2 Steps 6-9; 3.6 → Task 2 Step 10; section 4 table → the rows `unreadable`, `malformed`, `invalid`, `no-project`, `empty-board`; 5.1 → Task 2 Step 2; 5.2 → Task 1 Step 2 (all four tests, names as in the spec); 5.3 → Task 2 Step 3 (all six spec rows with the spec's ids, plus five Review Focus rows, and the standalone test); section 6 guards → Global Constraints and Task 2 Step 12; section 7 → Global Constraints (size flagged as above the estimate).
- **Placeholders:** none; every code step has the full code.
- **Types:** `PlanBoard.cards(repo_dir) -> tuple[BoardCard, ...]`, `PlanBoardRefused.message`, `ApplyService(checks, board).preview(repo_dir, path) -> ApplyPlan`, `PlanningController(checks, applies)`, `Refused(message, created=())` are used with the same names in both tasks and in `bootstrap/`.
- **Verified:** the code of both tasks was written once in this worktree, run (28 passed), checked with ruff and `xarch check --strict` (clean after Task 1 alone and after Task 2), measured (384 insertions, 18 deletions), and removed again before this plan was saved.
<!-- task-pipeline: validated -->
