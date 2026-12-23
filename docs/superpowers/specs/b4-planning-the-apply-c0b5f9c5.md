# B4 planning: the apply creates the cards and the edges: design spec

Card `c0b5f9c5` (M10, plan Task 10), green on its own after B3b (card `23be9667`, committed at `212f1f64`).
Parent design spec: `docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` (below "the
design"). Parent plan: `docs/unlit-plan-v2-spec:docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` (below "the plan"),
Task 10, lines 548-596.

## 0. Step limit (read first)

In every step of this card (plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`) and never
a whole folder such as `tests/`, `tests/modules/` or `tests/modules/planning/`. A step has a 30-minute limit, and the
whole suite with the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for
this. Run only:

- `uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py`
- `uv run pytest -q tests/modules/planning/application/test_apply_proposal.py`
- `uv run pytest -q tests/modules/planning/application/test_preview_apply.py` (sanity: the service and the controller
  change under it)
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. This rule wins over any methodology text or the plan's
"Global Constraints" (the plan, line 21) or closing "Gates" step (line 101) that says to run the whole suite after
every task. A reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. Goal

The write side of the apply, through the real controller: implement **V10** (the design, line 53-54: "creates the
milestone, the stories and the subtasks with their `blocked_by` edges, through the board contract") and the writing
half of **V11** (line 55-57: "A second apply, or one after a refusal half-way, creates only what is missing and no card
twice. A card whose key the file no longer has is reported as `unplanned`. The apply never updates and never deletes a
card."), following the design, section 9, "Performing", "Never" and "Not covered" (lines 235-240), and section 8, "a
refusal of the board half-way" (lines 216-217).

The pieces:

1. the port `PlanBoard` gains `add` and `block`;
2. its adapter `BoardPlanBoard` gains them over the board controller's `add` and `block`;
3. `ApplyService.apply`, which performs the preview's steps in order;
4. the use case `PlanningController.apply(ApplyProposal) -> ApplyProposalResult`.

No new port, no new adapter, no new file under `unlit/`; `unlit/bootstrap/` does not change (the plan, line 576): the
board controller `_planning(...)` already receives has `add` and `block`.

## 2. What already exists (consumed, not changed)

- `CheckService.accepted(path) -> tuple[Proposal, PlanMetrics]`, raising `ProposalUnreadable`, `ProposalMalformed`,
  `ProposalRejected`.
- `keyed(cards) -> dict[str, BoardCard]` and `plan_key(slug, key) -> str` (`application/logic/plan_key.py`).
- `apply_plan(proposal, existing) -> ApplyPlan` (`application/logic/apply_plan.py`): `steps` is a tuple of
  `PlannedCard(key, title, text, parent, blocked_by)` and `PlannedEdge(key, by)`; **every key, parent and blocker in a
  step is a proposal key** (`c`, not `x/c`). `kept` and `unplanned` are plan keys (`x/m`). The steps are ordered so
  that a card is created before any later step names it: milestone, stories blockers first, then each story's subtasks
  blockers first; a kept card's missing edges come at the kept card's place in that order.
- `ApplyService.preview` and `PlanningController.preview` (B3b) with `_NOT_ACCEPTED` and `_not_accepted`.
- `PlanBoardRefused(message)` (`domain/errors.py`); `Refused(message, created=())`, `Invalid`, `Malformed`,
  `Unreadable` (`contract/results.py`); `Refused.created` already documents "the plan keys of the cards created before
  the refusal, in the order created".
- Board contract (`unlit.modules.board.contract`): `AddCard(cwd, title, description: str | None, parent_id: str | None,
  blocked_by: tuple[str, ...])` → `AddCardResult = Added | Outside | Missing | Foreign | Unknown | Unfit`;
  `BlockCard(cwd, card_id, blocker_id)` → `BlockCardResult = Blocked | Outside | Missing | Foreign | Unknown | Unfit |
  Looped`. `Added(detail: CardDetail)`, the new id is `detail.card.id`; `Unknown(blocker_id)`, `Unfit(kind)`,
  `Looped(card_id, blocker_id)`. `BoardController.add` (`unlit/modules/board/application/controller.py:197`) and
  `.block` (`:269`).

## 3. Behavior

### 3.1 `ApplyStopped` (`domain/errors.py`)

`ApplyStopped(message: str, created: tuple[str, ...])`, an `Exception` with `.message` and `.created`, in the style of
`PlanBoardRefused` and **not** a subclass of it: an apply stopped by a board refusal; `message` is the board's reason
and is never empty; `created` holds the plan keys of the cards it created before the refusal, in the order created,
possibly empty.

### 3.2 The port `PlanBoard` (`application/ports/plan_board.py`)

Two methods join `cards`, docstrings stating the contract only:

- `add(repo_dir: Path, title: str, text: str, parent_id: str | None, blocked_by: tuple[str, ...]) -> str`: creates one
  card on the board of the project at or above `repo_dir`, below `parent_id` (none: a root card), blocked by each id in
  `blocked_by`, with `text` as its description; answers the new card's id. Raises `PlanBoardRefused` with the board's
  reason when the board refuses; then no card was created.
- `block(repo_dir: Path, card_id: str, blocker_id: str) -> None`: marks `card_id` blocked by `blocker_id`. Raises
  `PlanBoardRefused` with the board's reason when the board refuses; then no edge was added.

### 3.3 The adapter `BoardPlanBoard` (`adapters/board_plan_board.py`)

The private `_Board` protocol gains `add(self, cmd: AddCard) -> AddCardResult` and `block(self, cmd: BlockCard) ->
BlockCardResult`.

- `add` asks `board.add(AddCard(repo_dir, title, text, parent_id, blocked_by))` once; `Added(detail)` answers
  `detail.card.id`.
- `block` asks `board.block(BlockCard(repo_dir, card_id, blocker_id))` once; `Blocked(_)` answers `None`.
- Every other answer raises `PlanBoardRefused` with these messages (the first five are the board CLI's own words,
  `unlit/cli/commands/board.py:256`, `:323-328`, as `cards` already uses for the first three; the loop is the plan's
  wording, line 568):

| Board answer | `PlanBoardRefused.message` |
|---|---|
| `Outside(start)` | `no registered project at or above {start}; run `unlit init` there` |
| `Missing(card_id)` | `no card with id {card_id}` |
| `Foreign(card_id, owner)` | `card {card_id} belongs to project {owner.name}` |
| `Unknown(blocker_id)` | `no card or issue with id {blocker_id}` |
| `Unfit(kind)` | `a {kind} can't block a card; only cards and issues can` |
| `Looped(card_id, blocker_id)` | `{card_id} blocked by {blocker_id} would close a loop` |

The three messages `cards`, `add` and `block` share are written once (a private helper of the adapter's file); the
match of each method stays total over its result union.

### 3.4 `ApplyService.apply` (`application/services/apply_service.py`)

`apply(repo_dir: Path, path: Path) -> Applied`:

1. reads and checks the file once and the board once, exactly as `preview` does (one private helper shared by both,
   answering the proposal, the keyed board cards and the plan; `preview`'s behavior is unchanged), so a file that is
   not accepted raises as `CheckService.accepted` does, the board is not read for it and nothing is written;
   `PlanBoardRefused` from `cards` goes through unchanged (nothing was created);
2. keeps a map from proposal key to board id, seeded with every kept card: `keyed[plan_key(slug, key)].card_id`;
3. performs each step in order:
   - `PlannedCard`: `board.add(repo_dir, title, text, <board id of parent or None>, <board ids of blocked_by, in
     order>)`; the answer is put in the map and `plan_key(slug, key)` is appended to `created`;
   - `PlannedEdge`: `board.block(repo_dir, <board id of key>, <board id of by>)`; `(plan_key(slug, key),
     plan_key(slug, by))` is appended to `blocked`;
4. a `PlanBoardRefused` from a step stops the apply at once: no later step runs, what was created stays, and it raises
   `ApplyStopped(e.message, <created so far>)`;
5. otherwise answers `Applied(milestone_id=<board id of the proposal's milestone, created or kept>, created, blocked,
   kept=plan.kept, unplanned=plan.unplanned)`.

The milestone is the proposal card whose `proposal.level(card) == "milestone"`. The apply never updates and never
deletes a card (V11): a kept card's title and text stay as they are, and an `unplanned` card stays on the board.
`blocked` holds only the edges performed as `PlannedEdge` steps; the blockers of a created card travel inside its
`add` and are not listed again.

### 3.5 Contract and controller

- `contract/commands.py`: `ApplyProposal(repo_dir: Path, path: Path)`, frozen.
- `contract/results.py`: `Applied(milestone_id: str, created: tuple[str, ...], blocked: tuple[tuple[str, str], ...],
  kept: tuple[str, ...], unplanned: tuple[str, ...])`, frozen, docstring: the board now holds every card of the
  proposal once; `milestone_id` is the milestone's board id; `created` the plan keys of the cards created, in order;
  `blocked` the `(card, blocker)` plan-key pairs of edges added to kept cards, in order; `kept` and `unplanned` as in
  `ApplyPlan`. `ApplyProposalResult = Applied | Invalid | Malformed | Unreadable | Refused`. `Refused` is reused.
- `contract/__init__.py` adds `ApplyProposal`, `Applied`, `ApplyProposalResult` to its imports and `__all__`.
- `PlanningController.apply(cmd: ApplyProposal) -> ApplyProposalResult`: `applies.apply(cmd.repo_dir, cmd.path)`;
  the three not-accepted errors → `_not_accepted(e)`; `ApplyStopped` → `Refused(e.message, e.created)`;
  `PlanBoardRefused` → `Refused(e.message)`.

## 4. Error paths, in order of precedence

| Situation | Result | Board afterwards |
|---|---|---|
| file cannot be read | `Unreadable(reason)` | not read, unchanged |
| text is not a proposal | `Malformed(problems)` | not read, unchanged |
| proposal breaks a rule | `Invalid(findings, metrics)` | not read, unchanged |
| `repo_dir` in no registered project | `Refused("no registered project at or above <start>; run `unlit init` there")`, `created == ()` | unchanged |
| the board refuses step *n* | `Refused(<board's message>, <plan keys created by steps 1..n-1>)` | steps 1..n-1 stay |
| otherwise | `Applied(...)` | every proposal card exists once |

**Not covered** (the design, line 239-240): two applies of one file at the same moment can create a card twice; one
apply at a time is the documented use. No lock is added.

## 5. Tests

### 5.1 Unit tier: `tests/modules/planning/adapters/test_board_plan_board.py` (add)

Why unit: `dead-code` reaches `adapters/` from the unit tier (the design, line 246-248). The in-file `_StubBoard` grows
two methods, `add(cmd)` and `block(cmd)`, each answering a given board contract value and keeping each command asked
(the existing `tree` tests keep passing unchanged). `Added` and `Blocked` need a `CardDetail`
(`unlit/modules/board/domain/published.py:76`, exported by the board contract); a small builder in the test file makes
one around a `Card` with a given id.

- `test_add_answers_the_new_card_s_id`: `Added(<detail of card "n1">)` → `add(...) == "n1"`.
- `test_add_sends_the_parent_and_the_blockers`: the stub was asked exactly `[AddCard(REPO, "T", "text", "p1", ("b1",
  "b2"))]`.
- `test_block_adds_an_edge`: `Blocked(...)` → `block(REPO, "c1", "b1") is None` and the stub was asked exactly
  `[BlockCard(REPO, "c1", "b1")]`.
- `test_a_refused_add_is_raised_with_the_board_s_reason`: parametrized (ids) over `Outside`, `Missing`, `Foreign`,
  `Unknown`, `Unfit`; each raises `PlanBoardRefused` whose `message` is the exact text of the table in 3.3.
- `test_a_loop_is_refused_naming_both_cards`: `block` answered `Looped("c1", "b1")` raises `PlanBoardRefused("c1
  blocked by b1 would close a loop")`.

The `block` side's `Outside`/`Missing`/`Foreign`/`Unknown`/`Unfit` arms share the helper the parametrized `add` test
reaches; if `dead-code --strict` still lists an arm, the plan adds it to the parametrization of a `block` test rather
than dropping the arm.

### 5.2 Integration tier: `tests/modules/planning/application/test_apply_proposal.py` (new)

`uv run xarch where tests/modules/planning/application/test_apply_proposal.py`: integration tier; may import
`tests/fakes`, the module's controller, services, logic, domain, ports, contract, `kernel`, `bootstrap`, and test code
of `tests/modules/planning/` only. Why integration: `ports/`, `services/`, `controller.py` and `contract/` are reached
through the controller of the wired app over the real board in the sandbox (the design, line 248-253; `stand-ins`: no
fake, no mock of `PlanBoard` or `ProposalFiles`). `scenario-coverage` asks one `given, when, then` table with a row per
variant of `ApplyProposalResult` (the design, line 249-251).

**The rig, two facts the plan must respect:**

- Each `wired_app()` counts its fake ids from `UUID(int=1)` on its own (B3b spec, 5.1). Every apply of one test runs
  on **one** controller object (`controller(files)` called once per test); a second `controller(...)` that writes
  would hand out ids already used. Board commands run by `board(...)` between applies (`block`, `unblock`) create no
  card.
- `board(...)` (in `tests/modules/planning/application/wired.py`) runs `unlit init` first each time, on a new
  `wired_app()`. A second call on an already registered `REPO` succeeds: `DbProjectRepo.register` is `INSERT ... ON
  CONFLICT(root_path) DO UPDATE SET name`. No change to `wired.py` is needed; the plan does not add a helper.

**Reading the tree back.** A test-file helper `_seen(result, trees)` turns the `unlit tree` data into plan keys, so no
board id is pinned: each card is named by the `Plan-Key` trailer that ends its description, and the answer is `(result
with every board id replaced by its plan key, ((key, parent key or None, blocker keys sorted, description ends with
"\n\nPlan-Key: <key>"), ...))` in pre-order. It may use `match` and comprehensions; the table body may not. Read the
shape of `unlit tree --json` data before writing it.

**Data:** `P = REPO / "proposal.json"`; `OUT = SANDBOX / "elsewhere"` (under no project); `_PLAN` = milestone `m`,
stories `a` and `b` (`b` blocked by `a`), subtasks `a1`, `a2` (blocked by `a1`) under `a` and `b1` under `b`, every
subtask covering `V1`, `requirements=("V1",)`, accepted by `check`.

**The body:** `board()`; `planning = controller(files)`; `tuple(map(planning.apply, before))`; `assert _seen(planning.
apply(when), tree()) == then`. `given` is `(files, before)`. No `if`, `match`, `try`, `for` or `while` in it.

| id | given | when | then |
|---|---|---|---|
| `applied` | `{P: text(_PLAN)}`, no apply before | `ApplyProposal(REPO, P)` | `Applied("x/m", created=("x/m", "x/a", "x/b", "x/a1", "x/a2", "x/b1"), blocked=(), kept=(), unplanned=())` and the tree: `m` root; `a`, `b` under `m`, `b` blocked by `a`; `a1`, `a2` under `a`, `a2` blocked by `a1`; `b1` under `b`; every description ending in its trailer |
| `applied-twice` | `{P: text(_PLAN)}`, one apply before | same | `Applied("x/m", created=(), blocked=(), kept=<the six keys>, unplanned=())` and the same tree as `applied` (no card twice) |
| `invalid` | a proposal with a SIZE finding, no apply before | same | `Invalid((Finding("SIZE", …),), metrics)` and an empty tree |
| `malformed` | `{P: "{,"}` | same | `Malformed((ProposalProblem("$", <non-empty text>),))` and an empty tree |
| `unreadable` | `{}` | same | `Unreadable(<non-empty text>)` and an empty tree |
| `no-project` | `{OUT / "proposal.json": text(_PLAN)}` | `ApplyProposal(OUT, OUT / "proposal.json")` | `Refused("no registered project at or above <OUT>; run `unlit init` there", ())` and an empty tree, the string pinned as `test_preview_apply.py` pins it |

The non-empty-text matcher of `test_preview_apply.py` (`_Text`) may be copied into this file.

**Standalone, same file:**

- `test_an_apply_after_a_refusal_half_way_creates_only_the_rest` (the plan, lines 586-590; Review Focus 2, line
  46-48). File 1: milestone `m`, stories `a`, `b`, a subtask each (`a1`, `b1`). Applied → `Applied`. By hand, `unlit
  block <id of a> --by <id of b>` (ids read from `tree()` by trailer). File 2, rewritten at `P`: as file 1 plus story
  `c`, written before `b`, with subtask `c1`, and `b` blocked by `a`. The steps are then `c` (created), the edge `b`
  by `a` (the board's loop), then `c1`. The apply answers `Refused("<id of b> blocked by <id of a> would close a
  loop", ("x/c",))`; `c1` does not exist. By hand, `unlit unblock <id of a> --by <id of b>`. The next apply answers
  `Applied(<id of m>, created=("x/c1",), blocked=(("x/b", "x/a"),), kept=("x/m", "x/a", "x/c", "x/b", "x/a1", "x/b1"),
  unplanned=())` (order of `kept` as `apply_plan` visits; the plan confirms it), and the tree holds each of the seven
  keys once, `b` blocked by `a` and not `a` by `b`.
- `test_a_card_removed_from_the_file_is_unplanned_and_stays`: `_PLAN` applied; the file rewritten without `b1`; the
  apply answers `Applied` with `created == ()`, `unplanned == ("x/b1",)`, and `b1` is still in the tree with its title
  and description unchanged (V11: "never updates and never deletes").

`test_preview_apply.py` is not changed and must stay green (the shared helper of 3.4).

## 6. Guards (the design, section 10, lines 242-257; the plan, lines 575-580)

- No new port, no new adapter: `bootstrap/app.py` does not change.
- `scenario-coverage`: `ApplyProposalResult` by `test_apply_proposal.py`, one row id per variant (`Applied` twice).
- `stand-ins`: `PlanBoard` stays a port with no fake and no mock; no new `Fake*` class.
- `dead-code --strict`: the adapter's new arms through 5.1; the port, service, controller and contract through 5.2.
- `no-twins`: `Applied` and `ApplyPlan` share `kept` and `unplanned` only. If the guard reports them, **stop and
  escalate**; do not rename or reshape either type.
- `pass-through`: if it lists `PlanningController.apply`, follow its `fix:` line; if that would remove the method,
  stop and escalate.
- No new file under `unlit/`; the only new file is `tests/modules/planning/application/test_apply_proposal.py` (run
  `uv run xarch where` on it first; answer in 5.2).

## 7. Constraints (every card of M10; the plan, Global Constraints, lines 19-40)

- At most about 300 changed lines of code and tests (the plan estimates about 290). If the count clearly passes 300,
  or a step nears 30 minutes, **stop and escalate** naming the split point: the port's `add` and `block` with the
  adapter and its unit tests (about 95 lines) first, the use case second. Do not split on your own.
- No Pydantic in `unlit/modules/planning/`; frozen dataclasses. No `#` comments in `unlit/` or `tests/`. Docstrings
  state the contract only.
- Temporary files only in the sandbox of `tests/fakes/edges.py`; no test asserts on the wall clock.
- No change to `runs`, `runstore`, `workflow`, `board`, `bootstrap`, the profile, `tests/architecture/`,
  `tests/recordings/`, `tests/fakes/`.
- Never loosen a guard, a gate or an existing test.
- Commit line: `planning: an apply creates the cards a proposal lacks, once`.

## 8. Out of scope

- The command `unlit plan apply [--dry-run]`, its JSON envelope and exit codes (Task 11).
- The shape check after an apply (`runs.check`, V12, Task 11) and the round trip with `unlit check` (V14, Task 12).
- A board lock around the apply (the design, line 239-240).
- Updating or deleting cards, or removing edges the proposal does not have.
- Any change to the pure functions of part a (`apply_plan`, `card_text`, `plan_key`).
