# 1.1 runs: a subtask plan carries its recorded branch

Card `e6869e69-4730-4a71-bd0f-32d86ee7eb13`, plan task A1, `Plan-Key: live-board-2/plan-branch`, requirement
`R-BRANCH`. About 130 changed lines, code and tests together.

## Inherited constraints

- Parent spec `docs/superpowers/specs/2026-12-27-live-board-2-design.md` (branch `docs/live-board-2-spec`):
  - D5 rule 2, line 274: "The branch of a subtask whose row is `done` is the row's branch (`R-BRANCH`)." This card
    makes the plan able to carry that branch; it does not decide which rows give one.
  - Requirement table, line 97: `R-BRANCH`, "the branch of a built card is the branch its row records, whatever the
    card's title is now".
  - 6.1, line 444: "`SubtaskPlan` gains `branch: str | None = None`, the recorded branch of a built subtask".
  - 6.1, lines 448-449: "`subtask_branch` answers `subtask.branch` when it is set, else the derived branch. Every base,
    tip, claim key and integrate order goes through this one function, so they all follow."
  - 6.1, lines 450-451: "`flatten_milestone(root, branches=None)`: a subtask whose id is a key of `branches` carries
    that branch. Without it it answers what it answers today."
- Plan `docs/superpowers/plans/2026-12-27-live-board-2.md`, "Global constraints" (lines 32-55): gates green after the
  task; at most about 300 changed lines and ten files; no existing assertion edited, an existing test that fails stops
  the task; no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; tests run real code; temporary
  files only through `tmp_path` or `tempfile`; no edit to `unlit/modules/runs/domain/models.py`,
  `unlit/modules/runstore/domain/`, `live_board_service.py`, `board_preflight_service.py`,
  `board_milestone_service.py`, `board_run_service.py`; no new event kind.
- Repository `CLAUDE.md`: gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; never
  loosen a guard, a gate, the profile or an existing test; never edit `tests/recordings/`.
- Where the card differs from the plan or the parent spec, the card wins.

## Observable behavior

### B1. `SubtaskPlan.branch` (`unlit/modules/runs/domain/census.py`)

- `SubtaskPlan` has a fourth and last field `branch: str | None = None`.
- `SubtaskPlan(id, title, status)` (by position or keyword) gives `branch is None`. Every existing construction passes
  at most three values (exploration: `flatten_milestone.py:36`, `tests/modules/runs/builders.py:57`, the tests and
  `milestone_program.py:174`), so none changes meaning.
- The record stays frozen; `branch` is part of equality, so two plans that differ only in `branch` are not equal.
- Docstring states: `branch` is the branch a run recorded for a built subtask; `None` means the branch follows from the
  title and id.

### B2. `subtask_branch(prefix, subtask)` (`unlit/modules/runs/application/logic/stack_geometry.py`)

- When `subtask.branch is not None`, it answers `subtask.branch` exactly, whatever `prefix`, `title` and `id` are. The
  id is not validated on this path, so a set branch on a subtask whose id is not a card id answers the branch and
  raises nothing.
- When `subtask.branch is None`, it answers `task_branch(prefix, subtask)` as today, and keeps raising `ValueError`
  ("not a card id") for an id that is not a card id.
- Because `story_tip` and `stack_bases` already read every subtask branch through `subtask_branch`, a recorded branch
  is the base of the next subtask in its story, and the tip of its story when it is the story's last subtask (so also
  the root of a story blocked by exactly that one story). The same holds for the claim keys, the dry-run plan, story
  blockers, the census service and the plan record (exploration: `claim_keys.py:40`, `dry_run_plan.py:27`,
  `story_blockers.py:109`, `story_census_service.py:81`, `plan_record_service.py:43`). None of those files changes.
- `base_branch_name` (a story's merged base) does not change: it names a story, not a subtask.
- Docstring changes from "exactly `task_branch`, derived, never looked up" to the new contract: the recorded branch
  when set, else `task_branch`.

### B3. `flatten_milestone(root, branches=None)` (`unlit/modules/runs/application/logic/flatten_milestone.py`)

- Signature: `flatten_milestone(root: CardNode, branches: Mapping[str, str] | None = None) -> Census`.
- A live subtask whose id is a key of `branches` carries `branches[id]` as its `branch`; every other subtask carries
  `None`.
- A key of `branches` that is not the id of a live subtask under `root` is ignored: an id not on the board, the id of
  an out-of-play subtask (it is dropped as today), the id of a story or of the root. No error is raised.
- `branches` is `None` or empty: the census is equal to what `flatten_milestone(root)` answers today, field for field.
- `branches` is only read, never changed.
- Ordering, status mapping, dropped cards, `blocked_by` copies and `CensusOrderError` behave as today.
- Docstring adds the `branches` contract (a subtask whose id is a key carries that value; other keys are ignored).

## Error paths

- No new error. B2's `ValueError` for a bad id stays on the derived path only.
- `flatten_milestone` raises `CensusOrderError` on a cycle as today, with or without `branches`.

## Tests

All tests are unit tier: the three files are pure logic or a domain record with no edge, and each test file mirrors
its source folder under `tests/modules/runs/`. They follow the shape the file has (plain `def test_...` functions,
builders from `tests/modules/runs/builders.py`). No existing test or assertion is edited.

`tests/modules/runs/domain/test_census.py` (unit: a frozen domain record):

- `test_a_subtask_plan_with_no_branch_given_has_none`: `SubtaskPlan(id="t", title="T", status="todo").branch is None`.

`tests/modules/runs/application/logic/test_stack_geometry.py` (unit: pure branch geometry):

- `test_a_set_branch_wins_over_the_title`: a subtask with a card id, title `a1` and `branch="m3/task-old-aaaa0001"`
  answers `"m3/task-old-aaaa0001"`, not `task_branch(...)`.
- `test_no_branch_derives_from_the_title`: the same subtask with no branch answers `"m3/task-a1-aaaa0001"`, equal to
  `task_branch(PREFIX, sub)`.
- `test_a_base_and_a_tip_follow_a_recorded_branch`: story `a` with subtasks `a1` (card id `aaaa0001`, recorded
  `branch="m3/task-renamed-aaaa0001"`) and `a2` (card id `aaaa0002`, recorded `branch="m3/task-old-aaaa0002"`), and
  story `b` blocked by `a` with one subtask `b1` (no branch): `stack_bases(a, ...)` maps `a2` to
  `"m3/task-renamed-aaaa0001"`; `story_tip(a, ...)` answers `"m3/task-old-aaaa0002"`; `stack_bases(b, ...)` maps `b1`
  to `"m3/task-old-aaaa0002"`.

`tests/modules/runs/application/logic/test_flatten_milestone.py` (unit: pure tree flattening):

- `test_branches_given`: `flatten_milestone(a_milestone_tree(), {an_id(5): "m3/task-old-0005"})` gives subtask
  `an_id(5)` that branch and subtasks `an_id(4)` and `an_id(6)` `None`.
- `test_a_branch_for_an_id_not_on_the_board_is_ignored`: a `branches` holding only an id not in the tree gives a
  census equal to `flatten_milestone(a_milestone_tree())`.
- `test_nothing_given_is_as_before`: `flatten_milestone(tree)`, `flatten_milestone(tree, None)` and
  `flatten_milestone(tree, {})` are equal, and every subtask has `branch is None`.

The test builder `a_subtask_plan` in `tests/modules/runs/builders.py` may gain an optional keyword `branch: str | None
= None`, or the tests build `SubtaskPlan` directly; either keeps every existing call unchanged. Nothing is added to
`tests/fakes/`.

## Review focus (inputs the tests above do not all pin)

1. A key of `branches` that is the id of an out-of-play (canceled or archived) subtask: ignored, the card stays
   dropped.
2. A key of `branches` that is a story id: ignored, stories carry no branch.
3. A recorded branch on a subtask whose id is not a card id: `subtask_branch` answers the branch, no `ValueError`.
4. A recorded branch on the last subtask of a blocker story: the blocked story's `story_root` is `RootPlan("tip",
   <recorded branch>, (blocker,))`.
5. Two `SubtaskPlan`s that differ only in `branch` are not equal (a plan comparison must see a changed branch).

## Out of scope

- Who fills `branches`: the recorded work of a run and its use when it plans (card 1.6, and `recorded_work`,
  `built_tree`, `stack_links` of spec 6.1, later cards of this milestone).
- `card_preflight_service.py:95`, which calls `task_branch` on a card, not on a `SubtaskPlan`: unchanged.
- Any other reader of a branch, any service, CLI, event kind, run status, command or exit code.

## Stop conditions

- An existing test needs another expected value.
- A caller builds `SubtaskPlan` by position with more than three values (exploration found none).
- The change passes 300 changed lines (`git diff -M --numstat`).
