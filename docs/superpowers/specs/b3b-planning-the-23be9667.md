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
