STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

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

---

# B4 planning: the apply creates the cards and the edges Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `PlanningController.apply(ApplyProposal)` performs the preview's steps on the real board, creating the cards and the `blocked_by` edges a proposal lacks, once, and stopping at the first refusal with the plan keys it created.

**Architecture:** The port `PlanBoard` gains `add` and `block`; its adapter `BoardPlanBoard` maps them onto the board controller's `add` and `block`, with one private helper that turns every board refusal into `PlanBoardRefused`. `ApplyService.apply` reads the file and the board once (a helper shared with `preview`), then performs `apply_plan`'s steps in order, mapping proposal keys to board ids; a refused step raises `ApplyStopped`. The controller turns errors into `Refused`, `Invalid`, `Malformed`, `Unreadable`.

**Tech Stack:** Python 3.13, frozen dataclasses, pytest (integration tier over `wired_app()` and the real board in the sandbox), ruff, `xarch`.

**Spec:** `docs/superpowers/specs/b4-planning-the-apply-c0b5f9c5.md` (prepended above).

## Global Constraints

- STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
- The only test commands allowed: `uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py`, `uv run pytest -q tests/modules/planning/application/test_apply_proposal.py`, `uv run pytest -q tests/modules/planning/application/test_preview_apply.py`, plus `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests. If the count clearly passes 300, or a step nears 30 minutes, **stop and escalate** naming the split point (Task 1 first, Task 2 second). Do not split on your own.
- No Pydantic in `unlit/modules/planning/`; frozen dataclasses. No `#` comments in `unlit/` or `tests/`. Docstrings state the contract only.
- Temporary files only in the sandbox of `tests/fakes/edges.py`; no test asserts on the wall clock.
- No change to `runs`, `runstore`, `workflow`, `board`, `bootstrap`, the profile, `tests/architecture/`, `tests/recordings/`, `tests/fakes/`, `tests/modules/planning/application/wired.py`, `tests/modules/planning/application/test_preview_apply.py`.
- No new file under `unlit/`; the only new file is `tests/modules/planning/application/test_apply_proposal.py`.
- Never loosen a guard, a gate or an existing test.
- `no-twins` reports `Applied`/`ApplyPlan`, or `pass-through` would remove `PlanningController.apply`: **stop and escalate**; do not rename or reshape.
- Final commit line: `planning: an apply creates the cards a proposal lacks, once`.

## Review Focus

1. **A kept card whose title or text changed in the file** — a reasonable person expects the apply to leave it exactly as it is on the board (V11, "never updates"). Pinned in Task 2: `test_a_card_removed_from_the_file_is_unplanned_and_stays` also retitles story `a` in the rewritten file and asserts the whole `unlit tree` output is unchanged.
2. **An apply run from a folder below the project root** (`REPO / "sub"`) — expected to find the project above and apply as from the root, as `preview` does. Pinned in Task 2: table row `below-the-project`.
3. **A second apply of the same file whose edges are already on the board** — expected to add no edge twice (`blocked == ()`). Pinned in Task 2: table row `applied-twice`.
4. **A step refused half-way** — expected: the cards created before it stay, the message names the board's reason with real ids, the next apply after the cause is fixed creates only the rest. Pinned in Task 2: `test_an_apply_after_a_refusal_half_way_creates_only_the_rest`.
5. **Blockers sent in file order, with the parent** — expected: the board receives the parent's id and every blocker's id in the file's order. Pinned in Task 1: `test_add_sends_the_parent_and_the_blockers` (`("b1", "b2")` in order).

## Two deviations from the spec text (read before Task 2)

- **`_seen` sorts the cards by plan key instead of keeping pre-order.** The board orders children `ORDER BY created_at` only (`unlit/modules/board/adapters/db_card_repo.py:81`), and the fake clock of `wired_app()` does not move, so every card has the same `created_at` and the order of siblings is not promised by SQLite. Each entry carries its parent key, so sorting loses nothing the spec asks to pin.
- **The unplanned test removes `a2`, not `b1`.** A file without `b1` leaves story `b` with no subtask, and `check` rejects it (`STRUCTURE`, `cards[2]`, "the story has no subtask"); the planner confirmed this with `judge_proposal`. Without `a2`, story `a` still has `a1` and the file is accepted, so the test proves the same V11 rule with `unplanned == ("x/a2",)`.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/planning/domain/errors.py` | modify | add `ApplyStopped` |
| `unlit/modules/planning/application/ports/plan_board.py` | modify | port gains `add`, `block` |
| `unlit/modules/planning/adapters/board_plan_board.py` | modify | adapter gains `add`, `block`; one `_refused` helper for all refusals |
| `tests/modules/planning/adapters/test_board_plan_board.py` | modify | unit tests of the adapter's new methods |
| `unlit/modules/planning/contract/commands.py` | modify | `ApplyProposal` |
| `unlit/modules/planning/contract/results.py` | modify | `Applied`, `ApplyProposalResult` |
| `unlit/modules/planning/contract/__init__.py` | modify | export the three |
| `unlit/modules/planning/application/services/apply_service.py` | modify | `_planned` helper, `apply` |
| `unlit/modules/planning/application/controller.py` | modify | `apply` use case |
| `tests/modules/planning/application/test_apply_proposal.py` | create | integration tests of the use case |

---

### Task 1: The board adapter adds cards and edges

**Files:**
- Modify: `unlit/modules/planning/domain/errors.py` (append after line 34)
- Modify: `unlit/modules/planning/application/ports/plan_board.py` (whole file)
- Modify: `unlit/modules/planning/adapters/board_plan_board.py` (whole file)
- Test: `tests/modules/planning/adapters/test_board_plan_board.py`

**Interfaces:**
- Consumes: board contract `AddCard(cwd, title, description, parent_id, blocked_by)`, `BlockCard(cwd, card_id, blocker_id)`, `Added(detail)`, `Blocked(detail)`, `Outside(start)`, `Missing(card_id)`, `Foreign(card_id, owner)`, `Unknown(blocker_id)`, `Unfit(kind)`, `Looped(card_id, blocker_id)`, `AddCardResult`, `BlockCardResult`, `CardDetail(card, children, owner, status, blockers)`, `Owner(id, name)` — all from `unlit.modules.board.contract`.
- Produces:
  - `PlanBoard.add(self, repo_dir: Path, title: str, text: str, parent_id: str | None, blocked_by: tuple[str, ...]) -> str`
  - `PlanBoard.block(self, repo_dir: Path, card_id: str, blocker_id: str) -> None`
  - `BoardPlanBoard.add(...)`, `BoardPlanBoard.block(...)` with the same signatures, raising `PlanBoardRefused(message)`.
  - `ApplyStopped(message: str, created: tuple[str, ...])` in `unlit.modules.planning.domain.errors`, attributes `.message`, `.created`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/planning/adapters/test_board_plan_board.py`, replace the import block (lines 1-19) with:

```python
from pathlib import Path

import pytest

from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
    BlockCard,
    BlockCardResult,
    Blocked,
    Blocker,
    Card,
    CardDetail,
    CardTree,
    Foreign,
    Grown,
    Looped,
    Missing,
    Outside,
    Owner,
    ShowTree,
    ShowTreeResult,
    Unfit,
    Unknown,
)
from unlit.modules.planning.adapters.board_plan_board import BoardPlanBoard
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import PlanBoardRefused
```

Replace the `_StubBoard` class (lines 24-33) with:

```python
class _StubBoard:
    """Answers every `tree`, `add` and `block` with `answer`; keeps each command asked, in order."""

    def __init__(self, answer: ShowTreeResult | AddCardResult | BlockCardResult) -> None:
        self.answer = answer
        self.asked: list[ShowTree | AddCard | BlockCard] = []

    def tree(self, cmd: ShowTree) -> ShowTreeResult:
        self.asked.append(cmd)
        return self.answer

    def add(self, cmd: AddCard) -> AddCardResult:
        self.asked.append(cmd)
        return self.answer

    def block(self, cmd: BlockCard) -> BlockCardResult:
        self.asked.append(cmd)
        return self.answer
```

After the `_blocker` helper (after line 44), add:

```python
def _detail(card_id: str) -> CardDetail:
    return CardDetail(card=_tree(card_id).card, children=(), owner=Owner("p", "repo"), status="todo", blockers=())
```

At the end of the file, add:

```python
def test_add_answers_the_new_card_s_id():
    assert BoardPlanBoard(_StubBoard(Added(_detail("n1")))).add(REPO, "T", "text", None, ()) == "n1"


def test_add_sends_the_parent_and_the_blockers():
    board = _StubBoard(Added(_detail("n1")))

    BoardPlanBoard(board).add(REPO, "T", "text", "p1", ("b1", "b2"))

    assert board.asked == [AddCard(REPO, "T", "text", "p1", ("b1", "b2"))]


def test_block_adds_an_edge():
    board = _StubBoard(Blocked(_detail("c1")))

    assert BoardPlanBoard(board).block(REPO, "c1", "b1") is None
    assert board.asked == [BlockCard(REPO, "c1", "b1")]


@pytest.mark.parametrize("answer, message", [
    pytest.param(Outside("/w/repo"), "no registered project at or above /w/repo; run `unlit init` there", id="outside"),
    pytest.param(Missing("p1"), "no card with id p1", id="missing"),
    pytest.param(Foreign("p1", Owner("p", "other")), "card p1 belongs to project other", id="foreign"),
    pytest.param(Unknown("b1"), "no card or issue with id b1", id="unknown"),
    pytest.param(Unfit("document"), "a document can't block a card; only cards and issues can", id="unfit"),
])
def test_a_refused_add_is_raised_with_the_board_s_reason(answer, message):
    with pytest.raises(PlanBoardRefused) as refused:
        BoardPlanBoard(_StubBoard(answer)).add(REPO, "T", "text", "p1", ("b1",))

    assert refused.value.message == message


def test_a_loop_is_refused_naming_both_cards():
    with pytest.raises(PlanBoardRefused) as refused:
        BoardPlanBoard(_StubBoard(Looped("c1", "b1"))).block(REPO, "c1", "b1")

    assert refused.value.message == "c1 blocked by b1 would close a loop"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py`
Expected: the 4 existing tests (5 cases) PASS; the new ones FAIL with `AttributeError: 'BoardPlanBoard' object has no attribute 'add'` (and `... 'block'`).

- [ ] **Step 3: Add `ApplyStopped` to the domain errors**

Append to `unlit/modules/planning/domain/errors.py`:

```python


class ApplyStopped(Exception):
    """An apply stopped by a board refusal; `message` is the board's reason and is never empty; `created` holds the plan
    keys of the cards the apply created before the refusal, in the order created, possibly empty."""

    def __init__(self, message: str, created: tuple[str, ...]) -> None:
        super().__init__(message, created)
        self.message = message
        self.created = created
```

- [ ] **Step 4: Give the port `add` and `block`**

Replace `unlit/modules/planning/application/ports/plan_board.py` with:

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

    def add(self, repo_dir: Path, title: str, text: str, parent_id: str | None, blocked_by: tuple[str, ...]) -> str:
        """Creates one card on the board of the project at or above `repo_dir`, below `parent_id` (`None`: a root card),
        blocked by each id of `blocked_by`, with `text` as its description; answers the new card's id. Raises
        `PlanBoardRefused` with the board's reason when the board refuses; then no card was created."""
        ...

    def block(self, repo_dir: Path, card_id: str, blocker_id: str) -> None:
        """Marks the card `card_id` of the board of the project at or above `repo_dir` blocked by `blocker_id`. Raises
        `PlanBoardRefused` with the board's reason when the board refuses; then no edge was added."""
        ...
```

- [ ] **Step 5: Implement the adapter's `add` and `block`**

Replace `unlit/modules/planning/adapters/board_plan_board.py` with:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.board.contract import (
    AddCard,
    AddCardResult,
    Added,
    BlockCard,
    BlockCardResult,
    Blocked,
    CardTree,
    Foreign,
    Grown,
    Looped,
    Missing,
    Outside,
    ShowTree,
    ShowTreeResult,
    Unfit,
    Unknown,
)
from unlit.modules.planning.application.ports.plan_board import PlanBoard
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import PlanBoardRefused


class _Board(Protocol):
    def tree(self, cmd: ShowTree) -> ShowTreeResult: ...

    def add(self, cmd: AddCard) -> AddCardResult: ...

    def block(self, cmd: BlockCard) -> BlockCardResult: ...


class BoardPlanBoard(PlanBoard):
    """The board module's board, read through its controller's `tree` and written through its `add` and `block`; every
    blocker's id is kept, whatever its kind, and a refusal's message is the board command's own words."""

    def __init__(self, board: _Board) -> None:
        self._board = board

    def cards(self, repo_dir: Path) -> tuple[BoardCard, ...]:
        match self._board.tree(ShowTree(repo_dir, None)):
            case Grown(trees):
                return tuple(card for tree in trees for card in _flattened(tree))
            case Outside() | Missing() | Foreign() as refused:
                raise _refused(refused)

    def add(self, repo_dir: Path, title: str, text: str, parent_id: str | None, blocked_by: tuple[str, ...]) -> str:
        match self._board.add(AddCard(repo_dir, title, text, parent_id, blocked_by)):
            case Added(detail):
                return detail.card.id
            case Outside() | Missing() | Foreign() | Unknown() | Unfit() as refused:
                raise _refused(refused)

    def block(self, repo_dir: Path, card_id: str, blocker_id: str) -> None:
        match self._board.block(BlockCard(repo_dir, card_id, blocker_id)):
            case Blocked():
                pass
            case Outside() | Missing() | Foreign() | Unknown() | Unfit() | Looped() as refused:
                raise _refused(refused)


def _flattened(tree: CardTree) -> tuple[BoardCard, ...]:
    card = BoardCard(card_id=tree.card.id, description=tree.card.description,
                     blocked_by=tuple(blocker.id for blocker in tree.blockers))
    return (card, *(each for child in tree.children for each in _flattened(child)))


def _refused(answer: Outside | Missing | Foreign | Unknown | Unfit | Looped) -> PlanBoardRefused:
    match answer:
        case Outside(start):
            return PlanBoardRefused(f"no registered project at or above {start}; run `unlit init` there")
        case Missing(card_id):
            return PlanBoardRefused(f"no card with id {card_id}")
        case Foreign(card_id, owner):
            return PlanBoardRefused(f"card {card_id} belongs to project {owner.name}")
        case Unknown(blocker_id):
            return PlanBoardRefused(f"no card or issue with id {blocker_id}")
        case Unfit(kind):
            return PlanBoardRefused(f"a {kind} can't block a card; only cards and issues can")
        case Looped(card_id, blocker_id):
            return PlanBoardRefused(f"{card_id} blocked by {blocker_id} would close a loop")
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py`
Expected: all PASS (5 existing cases, 3 new tests, 5 parametrized cases, 1 loop test).

Run: `uv run pytest -q tests/modules/planning/application/test_preview_apply.py`
Expected: all PASS (the `cards` refusal path through `_refused` still gives the same message).

- [ ] **Step 7: Lint and architecture**

Run: `uv run ruff check` — Expected: `All checks passed!`
Run: `uv run xarch check --strict` — Expected: no finding. If `dead-code` lists `PlanBoard.add`/`PlanBoard.block` or `ApplyStopped` as unreached from production code, that is expected only until Task 2 wires them; in that case note it and go on to Task 2 without committing, and commit Tasks 1 and 2 together at the end of Task 2 with Task 2's commit line. If it lists any arm of `_refused`, add a case for that answer to the parametrization of `test_a_refused_add_is_raised_with_the_board_s_reason` (do not remove the arm).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/planning/domain/errors.py unlit/modules/planning/application/ports/plan_board.py \
  unlit/modules/planning/adapters/board_plan_board.py tests/modules/planning/adapters/test_board_plan_board.py
git commit -m "planning: the board adapter adds cards and edges"
```

---

### Task 2: The apply use case

**Files:**
- Modify: `unlit/modules/planning/contract/commands.py` (append after line 13)
- Modify: `unlit/modules/planning/contract/results.py` (append after line 56)
- Modify: `unlit/modules/planning/contract/__init__.py` (whole file)
- Modify: `unlit/modules/planning/application/services/apply_service.py` (whole file)
- Modify: `unlit/modules/planning/application/controller.py` (whole file)
- Create: `tests/modules/planning/application/test_apply_proposal.py`

**Interfaces:**
- Consumes (Task 1): `PlanBoard.add(repo_dir, title, text, parent_id, blocked_by) -> str`, `PlanBoard.block(repo_dir, card_id, blocker_id) -> None`, `ApplyStopped(message, created)`, `PlanBoardRefused(message)`.
- Consumes (existing): `CheckService.accepted(path) -> tuple[Proposal, PlanMetrics]`; `keyed(cards) -> dict[str, BoardCard]`, `plan_key(slug, key) -> str`, `plan_key_of(description) -> str | None` (`application/logic/plan_key.py`); `apply_plan(proposal, existing) -> ApplyPlan` with `steps: tuple[PlannedCard | PlannedEdge, ...]`, `kept`, `unplanned`; `PlannedCard(key, title, text, parent, blocked_by)`, `PlannedEdge(key, by)`; `Proposal.cards`, `Proposal.slug`, `Proposal.level(card) -> str`; `BoardCard.card_id`; test helpers `board(*commands)`, `controller(files)`, `tree()` from `tests/modules/planning/application/wired.py`; builders `milestone`, `story`, `subtask`, `proposal`, `text` from `tests/modules/planning/builders.py`; `REPO`, `SANDBOX` from `tests/fakes/edges.py`.
- Produces:
  - `ApplyProposal(repo_dir: Path, path: Path)` (frozen) in `unlit.modules.planning.contract`.
  - `Applied(milestone_id: str, created: tuple[str, ...], blocked: tuple[tuple[str, str], ...], kept: tuple[str, ...], unplanned: tuple[str, ...])` (frozen) in `unlit.modules.planning.contract`.
  - `ApplyProposalResult = Applied | Invalid | Malformed | Unreadable | Refused`.
  - `ApplyService.apply(self, repo_dir: Path, path: Path) -> Applied`.
  - `PlanningController.apply(self, cmd: ApplyProposal) -> ApplyProposalResult`.

- [ ] **Step 1: Confirm the tier of the new test file**

Run: `uv run xarch where tests/modules/planning/application/test_apply_proposal.py`
Expected: `kind: test, integration tier`; may import the module's `application/controller.py`, `application/services/`, `application/logic/`, `domain/`, `application/ports/`, `contract/`, `kernel/`, `bootstrap/`; fakes from `tests/fakes/`; test code from `tests/modules/planning/` only.

- [ ] **Step 2: Add the contract types (so the test can import them)**

Append to `unlit/modules/planning/contract/commands.py`:

```python


@dataclass(frozen=True)
class ApplyProposal:
    repo_dir: Path
    path: Path
```

Append to `unlit/modules/planning/contract/results.py`:

```python


@dataclass(frozen=True)
class Applied:
    """The board now holds every card of the proposal once: `milestone_id` is the milestone's board id; `created` the
    plan keys of the cards created, in the order created; `blocked` the `(card, blocker)` plan-key pairs of the edges
    added to kept cards, in the order added; `kept` and `unplanned` as in `ApplyPlan`."""

    milestone_id: str
    created: tuple[str, ...]
    blocked: tuple[tuple[str, str], ...]
    kept: tuple[str, ...]
    unplanned: tuple[str, ...]


ApplyProposalResult = Applied | Invalid | Malformed | Unreadable | Refused
```

Replace `unlit/modules/planning/contract/__init__.py` with:

```python
from unlit.modules.planning.contract.commands import ApplyProposal, CheckProposal, PreviewApply
from unlit.modules.planning.contract.results import (
    Applied,
    ApplyProposalResult,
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
    "ApplyProposal",
    "Checked",
    "Previewed",
    "Applied",
    "Invalid",
    "Malformed",
    "Unreadable",
    "Refused",
    "CheckProposalResult",
    "PreviewApplyResult",
    "ApplyProposalResult",
    "Finding",
    "ProposalProblem",
    "PlanMetrics",
    "ApplyPlan",
    "PlannedCard",
    "PlannedEdge",
]
```

- [ ] **Step 3: Write the failing integration tests**

Create `tests/modules/planning/application/test_apply_proposal.py`:

```python
"""Use case: apply a proposal file to the board."""
import dataclasses

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.planning.application.wired import board, controller, tree
from tests.modules.planning.builders import milestone, proposal, story, subtask, text
from unlit.modules.planning.application.logic.plan_key import plan_key_of
from unlit.modules.planning.contract import (
    Applied,
    ApplyProposal,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    ProposalProblem,
    Refused,
    Unreadable,
)
from unlit.modules.planning.domain.limits import MAX_LINES

P = REPO / "proposal.json"
OUT = SANDBOX / "elsewhere"
V = ("V1",)


class _Text:
    """Equal to any non-empty `str`."""

    def __eq__(self, other: object) -> bool:
        return isinstance(other, str) and bool(other)

    __hash__ = None

    def __repr__(self) -> str:
        return "<a non-empty text>"


def _nodes(trees, parent=None):
    return [each for node in trees for each in ((node, parent), *_nodes(node["children"], node["id"]))]


def _ids(trees) -> dict[str, str]:
    return {plan_key_of(node["description"]): node["id"] for node, _ in _nodes(trees)}


def _cards(trees):
    keys = {node["id"]: plan_key_of(node["description"]) for node, _ in _nodes(trees)}
    return tuple(sorted((keys[node["id"]], keys.get(parent), tuple(sorted(keys[by] for by in node["blocked_by"])),
                         node["description"].endswith(f"\n\nPlan-Key: {keys[node['id']]}")) for node, parent in _nodes(trees)))


def _seen(result, trees):
    keys = {node["id"]: plan_key_of(node["description"]) for node, _ in _nodes(trees)}
    match result:
        case Applied(milestone_id):
            return dataclasses.replace(result, milestone_id=keys[milestone_id]), _cards(trees)
    return result, _cards(trees)


_PLAN = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), subtask("a1", "a", spec_refs=V),
                 subtask("a2", "a", blocked_by=("a1",), spec_refs=V), subtask("b1", "b", spec_refs=V), requirements=V)
_SIX = ("x/m", "x/a", "x/b", "x/a1", "x/a2", "x/b1")
_TREE = (("x/a", "x/m", (), True), ("x/a1", "x/a", (), True), ("x/a2", "x/a", ("x/a1",), True),
         ("x/b", "x/m", ("x/a",), True), ("x/b1", "x/b", (), True), ("x/m", None, (), True))
_TOO_BIG = proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=V, est_lines=MAX_LINES + 100), requirements=V)


@pytest.mark.parametrize("given, when, then, after", [
    pytest.param(({P: text(_PLAN)}, ()), ApplyProposal(REPO, P),
                 Applied("x/m", created=_SIX, blocked=(), kept=(), unplanned=()), _TREE, id="applied"),
    pytest.param(({P: text(_PLAN)}, (ApplyProposal(REPO, P),)), ApplyProposal(REPO, P),
                 Applied("x/m", created=(), blocked=(), kept=_SIX, unplanned=()), _TREE, id="applied-twice"),
    pytest.param(({P: text(_PLAN)}, ()), ApplyProposal(REPO / "sub", P),
                 Applied("x/m", created=_SIX, blocked=(), kept=(), unplanned=()), _TREE, id="below-the-project"),
    pytest.param(({P: text(_TOO_BIG)}, ()), ApplyProposal(REPO, P),
                 Invalid((Finding("SIZE", "cards[2].est_lines", f"est_lines is {MAX_LINES + 100}; at most {MAX_LINES}"),),
                          PlanMetrics(critical_path=("s1",), lanes=("s",))), (),
                 id="invalid"),
    pytest.param(({P: "{,"}, ()), ApplyProposal(REPO, P), Malformed((ProposalProblem("$", _Text()),)), (), id="malformed"),
    pytest.param(({}, ()), ApplyProposal(REPO, P), Unreadable(_Text()), (), id="unreadable"),
    pytest.param(({OUT / "proposal.json": text(_PLAN)}, ()), ApplyProposal(OUT, OUT / "proposal.json"),
                 Refused(f"no registered project at or above {OUT}; run `unlit init` there", ()), (), id="no-project"),
])
def test_apply(given, when, then, after):
    files, before = given
    board()
    planning = controller(files)
    tuple(map(planning.apply, before))

    assert _seen(planning.apply(when), tree()) == (then, after)


def test_an_apply_after_a_refusal_half_way_creates_only_the_rest():
    first = proposal(milestone(), story("a"), story("b"), subtask("a1", "a", spec_refs=V), subtask("b1", "b", spec_refs=V),
                     requirements=V)
    second = proposal(milestone(), story("a"), story("c"), story("b", blocked_by=("a",)), subtask("a1", "a", spec_refs=V),
                      subtask("c1", "c", spec_refs=V), subtask("b1", "b", spec_refs=V), requirements=V)
    board()
    planning = controller({P: text(first)})
    applied = planning.apply(ApplyProposal(REPO, P))
    ids = _ids(tree())
    board(("block", ids["x/a"], "--by", ids["x/b"]))
    P.write_bytes(text(second).encode("utf-8"))

    refused = planning.apply(ApplyProposal(REPO, P))
    halfway = _ids(tree())
    board(("unblock", ids["x/a"], "--by", ids["x/b"]))
    rest = planning.apply(ApplyProposal(REPO, P))

    assert applied == Applied(ids["x/m"], created=("x/m", "x/a", "x/b", "x/a1", "x/b1"), blocked=(), kept=(), unplanned=())
    assert refused == Refused(f"{ids['x/b']} blocked by {ids['x/a']} would close a loop", ("x/c",))
    assert sorted(halfway) == ["x/a", "x/a1", "x/b", "x/b1", "x/c", "x/m"]
    assert rest == Applied(ids["x/m"], created=("x/c1",), blocked=(("x/b", "x/a"),),
                           kept=("x/m", "x/a", "x/c", "x/b", "x/a1", "x/b1"), unplanned=())
    assert _cards(tree()) == (("x/a", "x/m", (), True), ("x/a1", "x/a", (), True), ("x/b", "x/m", ("x/a",), True),
                              ("x/b1", "x/b", (), True), ("x/c", "x/m", (), True), ("x/c1", "x/c", (), True),
                              ("x/m", None, (), True))


def test_a_card_removed_from_the_file_is_unplanned_and_stays():
    renamed = proposal(milestone(), dataclasses.replace(story("a"), title="Story a, renamed"), story("b", blocked_by=("a",)),
                       subtask("a1", "a", spec_refs=V), subtask("b1", "b", spec_refs=V), requirements=V)
    board()
    planning = controller({P: text(_PLAN)})
    planning.apply(ApplyProposal(REPO, P))
    before = tree()
    P.write_bytes(text(renamed).encode("utf-8"))

    result = planning.apply(ApplyProposal(REPO, P))

    assert result == Applied(_ids(before)["x/m"], created=(), blocked=(), kept=("x/m", "x/a", "x/b", "x/a1", "x/b1"),
                             unplanned=("x/a2",))
    assert tree() == before
```

Notes for the engineer:
- `_seen` and `_cards` sort by plan key on purpose (see "Two deviations" above); do not switch to pre-order.
- Every apply of one test runs on **one** `planning` object: a second `controller(...)` would restart the fake ids at `UUID(int=1)` and collide. `board(...)` between applies only runs `block`/`unblock`, which create no card.
- `P.write_bytes(...)` writes under `SANDBOX` (where `REPO` lives); it is the same write `controller()` performs.
- The `then` column holds the bare result variant only (the `scenario-coverage` guard reads it: a `(result, tree)` tuple there makes it report every row); the expected tree is the fourth column `after`, compared in the body. Verified: this shape passes `xarch check --strict`.
- The table body has no `if`, `match`, `try`, `for` or `while`; `_seen` may use `match`.

- [ ] **Step 4: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/planning/application/test_apply_proposal.py`
Expected: every test FAILS with `AttributeError: 'PlanningController' object has no attribute 'apply'`.

- [ ] **Step 5: Implement `ApplyService.apply`**

Replace `unlit/modules/planning/application/services/apply_service.py` with:

```python
from pathlib import Path

from unlit.modules.planning.application.logic.apply_plan import apply_plan
from unlit.modules.planning.application.logic.plan_key import keyed, plan_key
from unlit.modules.planning.application.ports.plan_board import PlanBoard
from unlit.modules.planning.application.services.check_service import CheckService
from unlit.modules.planning.contract import Applied
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import ApplyStopped, PlanBoardRefused
from unlit.modules.planning.domain.proposal import Proposal
from unlit.modules.planning.domain.published import ApplyPlan, PlannedCard, PlannedEdge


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
        _, _, plan = self._planned(repo_dir, path)
        return plan

    def apply(self, repo_dir: Path, path: Path) -> Applied:
        """Performs, in order, the steps `preview` names on the board of the project at or above `repo_dir`, so the board
        holds every card of the proposal in the file at `path` once; it never updates and never deletes a card. The
        file is checked before the board is read, so it raises as `CheckService.accepted` does without reading or
        writing the board, and raises `PlanBoardRefused` when the board does not answer before any card is created. A
        refused step stops the apply at once: no later step runs, the cards created stay, and it raises `ApplyStopped`
        with the board's reason and their plan keys."""
        proposal, existing, plan = self._planned(repo_dir, path)
        slug = proposal.slug
        ids = {card.key: existing[plan_key(slug, card.key)].card_id for card in proposal.cards
               if plan_key(slug, card.key) in existing}
        created: list[str] = []
        blocked: list[tuple[str, str]] = []
        try:
            for step in plan.steps:
                match step:
                    case PlannedCard(key, title, text, parent, blocked_by):
                        parent_id = None if parent is None else ids[parent]
                        ids[key] = self._board.add(repo_dir, title, text, parent_id, tuple(ids[by] for by in blocked_by))
                        created.append(plan_key(slug, key))
                    case PlannedEdge(key, by):
                        self._board.block(repo_dir, ids[key], ids[by])
                        blocked.append((plan_key(slug, key), plan_key(slug, by)))
        except PlanBoardRefused as e:
            raise ApplyStopped(e.message, tuple(created)) from e
        milestone = next(card.key for card in proposal.cards if proposal.level(card) == "milestone")
        return Applied(milestone_id=ids[milestone], created=tuple(created), blocked=tuple(blocked), kept=plan.kept,
                       unplanned=plan.unplanned)

    def _planned(self, repo_dir: Path, path: Path) -> tuple[Proposal, dict[str, BoardCard], ApplyPlan]:
        proposal, _ = self._checks.accepted(path)
        existing = keyed(self._board.cards(repo_dir))
        return proposal, existing, apply_plan(proposal, existing)
```

- [ ] **Step 6: Implement `PlanningController.apply`**

Replace `unlit/modules/planning/application/controller.py` with:

```python
from unlit.modules.planning.application.services.apply_service import ApplyService
from unlit.modules.planning.application.services.check_service import CheckService
from unlit.modules.planning.contract import (
    ApplyProposal,
    ApplyProposalResult,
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
from unlit.modules.planning.domain.errors import (
    ApplyStopped,
    PlanBoardRefused,
    ProposalMalformed,
    ProposalRejected,
    ProposalUnreadable,
)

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

    def apply(self, cmd: ApplyProposal) -> ApplyProposalResult:
        try:
            applied = self._applies.apply(cmd.repo_dir, cmd.path)
        except _NOT_ACCEPTED as e:
            return _not_accepted(e)
        except ApplyStopped as e:
            return Refused(e.message, e.created)
        except PlanBoardRefused as e:
            return Refused(e.message)
        return applied


def _not_accepted(error: ProposalUnreadable | ProposalMalformed | ProposalRejected) -> Unreadable | Malformed | Invalid:
    match error:
        case ProposalUnreadable():
            return Unreadable(error.reason)
        case ProposalMalformed():
            return Malformed(error.problems)
        case ProposalRejected():
            return Invalid(error.verdict.findings, error.verdict.metrics)
```

- [ ] **Step 7: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/planning/application/test_apply_proposal.py`
Expected: all PASS (7 table cases, 2 standalone tests).

If `test_an_apply_after_a_refusal_half_way_creates_only_the_rest` fails only on the order of `kept`, print the actual value once: the order must be `apply_plan`'s visit order (milestone, stories `a`, `c`, `b` — `in_order` by index, `b` after `a` — then subtasks `a1`, `b1`); the planner traced it as `("x/m", "x/a", "x/c", "x/b", "x/a1", "x/b1")`. Fix the test only if the actual order is that visit order and the trace above was wrong; never change `apply_plan`.

Run: `uv run pytest -q tests/modules/planning/application/test_preview_apply.py`
Expected: all PASS (unchanged behavior of `preview` through `_planned`).

Run: `uv run pytest -q tests/modules/planning/adapters/test_board_plan_board.py`
Expected: all PASS.

- [ ] **Step 8: Lint and architecture**

Run: `uv run ruff check` — Expected: `All checks passed!`
Run: `uv run xarch check --strict` — Expected: no finding.
- `no-twins` on `Applied`/`ApplyPlan`: stop and escalate.
- `pass-through` on `PlanningController.apply`: follow its `fix:` line; if that would remove the method, stop and escalate.
- `dead-code` listing an arm or method: add the test that reaches it in the owning test file; never remove the code or loosen the guard.

- [ ] **Step 9: Count the lines**

Run: `git diff --stat HEAD` (plus `git diff --stat HEAD~1` if Task 1 was committed separately)
Expected: about 300 changed lines in total across both tasks. If it clearly passes 300, stop and escalate naming the split point (Task 1 / Task 2).

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/planning/contract/commands.py unlit/modules/planning/contract/results.py \
  unlit/modules/planning/contract/__init__.py unlit/modules/planning/application/services/apply_service.py \
  unlit/modules/planning/application/controller.py tests/modules/planning/application/test_apply_proposal.py
git commit -m "planning: an apply creates the cards a proposal lacks, once"
```

(If Task 1 was not committed because of the Step 7 note there, add its four files to this commit too.)

---

## Self-review (done by the planner)

1. **Spec coverage.** 3.1 `ApplyStopped` → Task 1 Step 3. 3.2 port → Task 1 Step 4. 3.3 adapter and the message table, the shared helper, total matches → Task 1 Step 5; tests 5.1 → Task 1 Step 1 (all five named tests). 3.4 service (shared helper, id map seeded from kept cards, steps in order, stop on refusal, milestone by `level`) → Task 2 Step 5. 3.5 contract and controller → Task 2 Steps 2 and 6. Section 4 error table → table rows `invalid`, `malformed`, `unreadable`, `no-project` (with `created == ()`), the half-way test (board refuses step n), `applied`. 5.2 table rows `applied`, `applied-twice`, `invalid`, `malformed`, `unreadable`, `no-project` → Task 2 Step 3, plus `below-the-project`; both standalone tests → Task 2 Step 3. Section 6 guards → Task 2 Step 8. Section 7 constraints → Global Constraints and Task 2 Step 9. Out-of-scope items are untouched.
2. **Placeholders.** None: every code step carries the full code.
3. **Type consistency.** `add(repo_dir, title, text, parent_id, blocked_by) -> str` and `block(repo_dir, card_id, blocker_id) -> None` match across port, adapter, unit tests and service. `ApplyStopped(message, created)` matches Task 1 Step 3 and the controller. `Applied` field names match the contract, the service and the tests. `PlannedCard(key, title, text, parent, blocked_by)` and `PlannedEdge(key, by)` match `domain/published.py` field order for positional `match`.
4. **Review Focus.** Five lines, each pinned by a named test in its owning task. The two spec-text deviations (sorted `_seen`; `a2` instead of `b1`) are stated with their cause.
<!-- task-pipeline: validated -->
