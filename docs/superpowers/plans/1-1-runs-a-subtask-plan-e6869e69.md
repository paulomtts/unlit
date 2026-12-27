# 1.1 runs: a subtask plan carries its recorded branch: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a `SubtaskPlan` carry the branch a run recorded for it, make `subtask_branch` answer that branch when it is
set, and let `flatten_milestone` fill it from an optional id-to-branch mapping.

**Architecture:** Three small, pure changes in the `runs` module: a fourth defaulted field on the frozen domain record
`SubtaskPlan` (`unlit/modules/runs/domain/census.py`), one `if` in `subtask_branch`
(`unlit/modules/runs/application/logic/stack_geometry.py`), and an optional `branches` argument to `flatten_milestone`
(`unlit/modules/runs/application/logic/flatten_milestone.py`). Every other reader of a subtask branch (`story_tip`,
`stack_bases`, claim keys, dry run, story blockers, census and plan record services) already goes through
`subtask_branch`, so none of them changes. Nobody passes `branches` yet; that is a later card.

**Tech Stack:** Python 3.13, frozen `dataclasses`, `pytest` (plain `def test_...` functions and `pytest.mark.parametrize`
tables), `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/1-1-runs-a-subtask-plan-e6869e69.md`, prepended below in full.

---

## The spec (prepended verbatim)

> # 1.1 runs: a subtask plan carries its recorded branch
>
> Card `e6869e69-4730-4a71-bd0f-32d86ee7eb13`, plan task A1, `Plan-Key: live-board-2/plan-branch`, requirement
> `R-BRANCH`. About 130 changed lines, code and tests together.
>
> ## Inherited constraints
>
> - Parent spec `docs/superpowers/specs/2026-12-27-live-board-2-design.md` (branch `docs/live-board-2-spec`):
>   - D5 rule 2, line 274: "The branch of a subtask whose row is `done` is the row's branch (`R-BRANCH`)." This card
>     makes the plan able to carry that branch; it does not decide which rows give one.
>   - Requirement table, line 97: `R-BRANCH`, "the branch of a built card is the branch its row records, whatever the
>     card's title is now".
>   - 6.1, line 444: "`SubtaskPlan` gains `branch: str | None = None`, the recorded branch of a built subtask".
>   - 6.1, lines 448-449: "`subtask_branch` answers `subtask.branch` when it is set, else the derived branch. Every base,
>     tip, claim key and integrate order goes through this one function, so they all follow."
>   - 6.1, lines 450-451: "`flatten_milestone(root, branches=None)`: a subtask whose id is a key of `branches` carries
>     that branch. Without it it answers what it answers today."
> - Plan `docs/superpowers/plans/2026-12-27-live-board-2.md`, "Global constraints" (lines 32-55): gates green after the
>   task; at most about 300 changed lines and ten files; no existing assertion edited, an existing test that fails stops
>   the task; no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; tests run real code; temporary
>   files only through `tmp_path` or `tempfile`; no edit to `unlit/modules/runs/domain/models.py`,
>   `unlit/modules/runstore/domain/`, `live_board_service.py`, `board_preflight_service.py`,
>   `board_milestone_service.py`, `board_run_service.py`; no new event kind.
> - Repository `CLAUDE.md`: gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; never
>   loosen a guard, a gate, the profile or an existing test; never edit `tests/recordings/`.
> - Where the card differs from the plan or the parent spec, the card wins.
>
> ## Observable behavior
>
> ### B1. `SubtaskPlan.branch` (`unlit/modules/runs/domain/census.py`)
>
> - `SubtaskPlan` has a fourth and last field `branch: str | None = None`.
> - `SubtaskPlan(id, title, status)` (by position or keyword) gives `branch is None`. Every existing construction passes
>   at most three values (exploration: `flatten_milestone.py:36`, `tests/modules/runs/builders.py:57`, the tests and
>   `milestone_program.py:174`), so none changes meaning.
> - The record stays frozen; `branch` is part of equality, so two plans that differ only in `branch` are not equal.
> - Docstring states: `branch` is the branch a run recorded for a built subtask; `None` means the branch follows from the
>   title and id.
>
> ### B2. `subtask_branch(prefix, subtask)` (`unlit/modules/runs/application/logic/stack_geometry.py`)
>
> - When `subtask.branch is not None`, it answers `subtask.branch` exactly, whatever `prefix`, `title` and `id` are. The
>   id is not validated on this path, so a set branch on a subtask whose id is not a card id answers the branch and
>   raises nothing.
> - When `subtask.branch is None`, it answers `task_branch(prefix, subtask)` as today, and keeps raising `ValueError`
>   ("not a card id") for an id that is not a card id.
> - Because `story_tip` and `stack_bases` already read every subtask branch through `subtask_branch`, a recorded branch
>   is the base of the next subtask in its story, and the tip of its story when it is the story's last subtask (so also
>   the root of a story blocked by exactly that one story). The same holds for the claim keys, the dry-run plan, story
>   blockers, the census service and the plan record (exploration: `claim_keys.py:40`, `dry_run_plan.py:27`,
>   `story_blockers.py:109`, `story_census_service.py:81`, `plan_record_service.py:43`). None of those files changes.
> - `base_branch_name` (a story's merged base) does not change: it names a story, not a subtask.
> - Docstring changes from "exactly `task_branch`, derived, never looked up" to the new contract: the recorded branch
>   when set, else `task_branch`.
>
> ### B3. `flatten_milestone(root, branches=None)` (`unlit/modules/runs/application/logic/flatten_milestone.py`)
>
> - Signature: `flatten_milestone(root: CardNode, branches: Mapping[str, str] | None = None) -> Census`.
> - A live subtask whose id is a key of `branches` carries `branches[id]` as its `branch`; every other subtask carries
>   `None`.
> - A key of `branches` that is not the id of a live subtask under `root` is ignored: an id not on the board, the id of
>   an out-of-play subtask (it is dropped as today), the id of a story or of the root. No error is raised.
> - `branches` is `None` or empty: the census is equal to what `flatten_milestone(root)` answers today, field for field.
> - `branches` is only read, never changed.
> - Ordering, status mapping, dropped cards, `blocked_by` copies and `CensusOrderError` behave as today.
> - Docstring adds the `branches` contract (a subtask whose id is a key carries that value; other keys are ignored).
>
> ## Error paths
>
> - No new error. B2's `ValueError` for a bad id stays on the derived path only.
> - `flatten_milestone` raises `CensusOrderError` on a cycle as today, with or without `branches`.
>
> ## Tests
>
> All tests are unit tier: the three files are pure logic or a domain record with no edge, and each test file mirrors
> its source folder under `tests/modules/runs/`. They follow the shape the file has (plain `def test_...` functions,
> builders from `tests/modules/runs/builders.py`). No existing test or assertion is edited.
>
> `tests/modules/runs/domain/test_census.py` (unit: a frozen domain record):
>
> - `test_a_subtask_plan_with_no_branch_given_has_none`: `SubtaskPlan(id="t", title="T", status="todo").branch is None`.
>
> `tests/modules/runs/application/logic/test_stack_geometry.py` (unit: pure branch geometry):
>
> - `test_a_set_branch_wins_over_the_title`: a subtask with a card id, title `a1` and `branch="m3/task-old-aaaa0001"`
>   answers `"m3/task-old-aaaa0001"`, not `task_branch(...)`.
> - `test_no_branch_derives_from_the_title`: the same subtask with no branch answers `"m3/task-a1-aaaa0001"`, equal to
>   `task_branch(PREFIX, sub)`.
> - `test_a_base_and_a_tip_follow_a_recorded_branch`: story `a` with subtasks `a1` (card id `aaaa0001`, recorded
>   `branch="m3/task-renamed-aaaa0001"`) and `a2` (card id `aaaa0002`, recorded `branch="m3/task-old-aaaa0002"`), and
>   story `b` blocked by `a` with one subtask `b1` (no branch): `stack_bases(a, ...)` maps `a2` to
>   `"m3/task-renamed-aaaa0001"`; `story_tip(a, ...)` answers `"m3/task-old-aaaa0002"`; `stack_bases(b, ...)` maps `b1`
>   to `"m3/task-old-aaaa0002"`.
>
> `tests/modules/runs/application/logic/test_flatten_milestone.py` (unit: pure tree flattening):
>
> - `test_branches_given`: `flatten_milestone(a_milestone_tree(), {an_id(5): "m3/task-old-0005"})` gives subtask
>   `an_id(5)` that branch and subtasks `an_id(4)` and `an_id(6)` `None`.
> - `test_a_branch_for_an_id_not_on_the_board_is_ignored`: a `branches` holding only an id not in the tree gives a
>   census equal to `flatten_milestone(a_milestone_tree())`.
> - `test_nothing_given_is_as_before`: `flatten_milestone(tree)`, `flatten_milestone(tree, None)` and
>   `flatten_milestone(tree, {})` are equal, and every subtask has `branch is None`.
>
> The test builder `a_subtask_plan` in `tests/modules/runs/builders.py` may gain an optional keyword `branch: str | None
> = None`, or the tests build `SubtaskPlan` directly; either keeps every existing call unchanged. Nothing is added to
> `tests/fakes/`.
>
> ## Review focus (inputs the tests above do not all pin)
>
> 1. A key of `branches` that is the id of an out-of-play (canceled or archived) subtask: ignored, the card stays
>    dropped.
> 2. A key of `branches` that is a story id: ignored, stories carry no branch.
> 3. A recorded branch on a subtask whose id is not a card id: `subtask_branch` answers the branch, no `ValueError`.
> 4. A recorded branch on the last subtask of a blocker story: the blocked story's `story_root` is `RootPlan("tip",
>    <recorded branch>, (blocker,))`.
> 5. Two `SubtaskPlan`s that differ only in `branch` are not equal (a plan comparison must see a changed branch).
>
> ## Out of scope
>
> - Who fills `branches`: the recorded work of a run and its use when it plans (card 1.6, and `recorded_work`,
>   `built_tree`, `stack_links` of spec 6.1, later cards of this milestone).
> - `card_preflight_service.py:95`, which calls `task_branch` on a card, not on a `SubtaskPlan`: unchanged.
> - Any other reader of a branch, any service, CLI, event kind, run status, command or exit code.
>
> ## Stop conditions
>
> - An existing test needs another expected value.
> - A caller builds `SubtaskPlan` by position with more than three values (exploration found none).
> - The change passes 300 changed lines (`git diff -M --numstat`).

---

## Global Constraints

- Gates, all green after every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines (`git diff -M --numstat`, plans not counted) and ten files; this plan touches six.
- No existing test or assertion is edited. An existing test that fails stops the task: report it, do not change it.
- No `#` comments in `unlit/` or `tests/` (`# noqa`, `# type: ignore`, `# pragma:` excepted); the `xarch` guard
  `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on): no history, no implementation, no comparison with `am`.
- Tests run real code; nothing is added to `tests/fakes/`. Temporary files only through `tmp_path` or `tempfile` (these
  tests need none).
- Do not edit `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`. No new event kind.
- Never edit `tests/recordings/`. Never loosen a guard, a gate, the profile or an existing test.
- Only `SubtaskPlan` gains a field, and it goes last with the default `None`, so `SubtaskPlan(id, title, status)` by
  position (as in `tests/modules/runs/application/services/milestone_program.py:174`) keeps its meaning.
- Stop conditions: an existing test needs another expected value; a caller builds `SubtaskPlan` by position with more
  than three values; the change passes 300 changed lines.
- Process safety: never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.
- Do not run the whole suite or whole folders by hand; run the files named in each step. The verify step runs the gate.

## Review Focus

1. A key of `branches` that is the id of an out-of-play (canceled or archived) subtask: ignored, the card stays dropped
   (pinned in Task 3, `test_a_branch_key_that_names_no_live_subtask_is_ignored`, row "an out-of-play subtask").
2. A key of `branches` that is a story id or the root id: ignored, stories carry no branch (Task 3, same table, rows
   "a story" and "the root").
3. A recorded branch on a subtask whose id is not a card id: `subtask_branch` answers the branch and raises no
   `ValueError` (Task 2, `test_a_set_branch_is_answered_even_for_an_id_that_is_not_a_card_id`).
4. A recorded branch on the last subtask of a blocker story: the blocked story's `story_root` is
   `RootPlan("tip", <recorded branch>, (blocker,))` (Task 2, `test_a_base_and_a_tip_follow_a_recorded_branch`).
5. Two `SubtaskPlan`s that differ only in `branch` are not equal (Task 1,
   `test_subtask_plans_that_differ_only_in_branch_are_not_equal`).

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/domain/census.py` | Modify `SubtaskPlan` | the frozen record gains `branch: str \| None = None` |
| `tests/modules/runs/builders.py` | Modify `a_subtask_plan` | optional keyword `branch`, every existing call unchanged |
| `tests/modules/runs/domain/test_census.py` | Add 2 tests | default `None`, `branch` in equality |
| `unlit/modules/runs/application/logic/stack_geometry.py` | Modify `subtask_branch` | recorded branch wins, else `task_branch` |
| `tests/modules/runs/application/logic/test_stack_geometry.py` | Add 4 tests | set wins, unset derives, bad id with a set branch, base/tip/root follow |
| `unlit/modules/runs/application/logic/flatten_milestone.py` | Modify `flatten_milestone` | optional `branches` mapping fills `SubtaskPlan.branch` |
| `tests/modules/runs/application/logic/test_flatten_milestone.py` | Add 4 tests | given, unknown id ignored, non-subtask keys ignored, nothing given |

---

### Task 1: `SubtaskPlan.branch`

**Files:**
- Modify: `unlit/modules/runs/domain/census.py:14-20` (class `SubtaskPlan`)
- Modify: `tests/modules/runs/builders.py:56-57` (function `a_subtask_plan`)
- Test: `tests/modules/runs/domain/test_census.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `SubtaskPlan(id: str, title: str, status: str, branch: str | None = None)`, frozen, `branch` part of
  equality. Test builder `a_subtask_plan(id: str, status: str = "todo", title: str | None = None, branch: str | None = None) -> SubtaskPlan`.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runs/domain/test_census.py` (the imports at the top already bring in `SubtaskPlan`):

```python


def test_a_subtask_plan_with_no_branch_given_has_none():
    assert SubtaskPlan(id="t", title="T", status="todo").branch is None
    assert SubtaskPlan("t", "T", "todo").branch is None


def test_subtask_plans_that_differ_only_in_branch_are_not_equal():
    recorded = SubtaskPlan(id="t", title="T", status="done", branch="m3/task-old-aaaa0001")
    assert recorded != SubtaskPlan(id="t", title="T", status="done")
    assert recorded != SubtaskPlan(id="t", title="T", status="done", branch="m3/task-new-aaaa0001")
    assert recorded == SubtaskPlan(id="t", title="T", status="done", branch="m3/task-old-aaaa0001")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_census.py`
Expected: FAIL. The first test with `AttributeError: 'SubtaskPlan' object has no attribute 'branch'`, the second with
`TypeError: SubtaskPlan.__init__() got an unexpected keyword argument 'branch'`.

- [ ] **Step 3: Add the field**

In `unlit/modules/runs/domain/census.py`, replace the class `SubtaskPlan` with:

```python
@dataclass(frozen=True)
class SubtaskPlan:
    """One subtask of a story, as the census reports it.

    `branch` is the branch a run recorded for a built subtask; `None` means the branch follows from the title and id.
    """

    id: str
    title: str
    status: str
    branch: str | None = None
```

- [ ] **Step 4: Give the test builder the optional keyword**

In `tests/modules/runs/builders.py`, replace `a_subtask_plan` with:

```python
def a_subtask_plan(id: str, status: str = "todo", title: str | None = None, branch: str | None = None) -> SubtaskPlan:
    return SubtaskPlan(id=id, title=f"subtask {id}" if title is None else title, status=status, branch=branch)
```

Every existing call passes at most `id`, `status`, `title`, so none changes meaning.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_census.py tests/modules/runs/application/logic/test_stack_geometry.py tests/modules/runs/application/logic/test_flatten_milestone.py`
Expected: PASS, every test (the two new ones and every existing one in the three files).

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check unlit/modules/runs/domain/census.py tests/modules/runs/builders.py tests/modules/runs/domain/test_census.py && uv run xarch check --strict`
Expected: `All checks passed!` from ruff; `xarch` reports no violation and no `strict:` finding.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/domain/census.py tests/modules/runs/builders.py tests/modules/runs/domain/test_census.py
git commit -m "feat(runs): a subtask plan carries an optional recorded branch"
```

---

### Task 2: `subtask_branch` answers a recorded branch

**Files:**
- Modify: `unlit/modules/runs/application/logic/stack_geometry.py:10-12` (function `subtask_branch`)
- Test: `tests/modules/runs/application/logic/test_stack_geometry.py`

**Interfaces:**
- Consumes: `SubtaskPlan.branch: str | None` and `a_subtask_plan(..., branch=...)` from Task 1.
- Produces: `subtask_branch(prefix: str, subtask: SubtaskPlan) -> str`, same signature: `subtask.branch` when it is not
  `None`, else `task_branch(prefix, subtask)`. `story_tip`, `story_root`, `stack_bases` keep their signatures and follow.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runs/application/logic/test_stack_geometry.py` (the imports at the top already bring in
`a_card_uuid`, `a_story_plan`, `a_subtask_plan`, `stack_bases`, `story_root`, `story_tip`, `subtask_branch`,
`task_branch`, `SubtaskPlan`, `RootPlan`, and the constants `PREFIX = "m3"`, `BASE = "main"`, and the helper `by_id`):

```python


def test_a_set_branch_wins_over_the_title():
    sub = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1", branch="m3/task-old-aaaa0001")
    assert subtask_branch(PREFIX, sub) == "m3/task-old-aaaa0001"
    assert subtask_branch(PREFIX, sub) != task_branch(PREFIX, sub)


def test_no_branch_derives_from_the_title():
    sub = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    assert subtask_branch(PREFIX, sub) == task_branch(PREFIX, sub) == "m3/task-a1-aaaa0001"


def test_a_set_branch_is_answered_even_for_an_id_that_is_not_a_card_id():
    sub = SubtaskPlan(id="nope", title="bad", status="done", branch="m3/task-kept")
    assert subtask_branch(PREFIX, sub) == "m3/task-kept"


def test_a_base_and_a_tip_follow_a_recorded_branch():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1", branch="m3/task-renamed-aaaa0001")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), "done", "a2", branch="m3/task-old-aaaa0002")
    a = a_story_plan("a", subtasks=[a1, a2])
    b1 = a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")
    b = a_story_plan("b", ["a"], subtasks=[b1])
    stories = by_id(a, b)
    assert stack_bases(a, stories, PREFIX, BASE) == {a1.id: "main", a2.id: "m3/task-renamed-aaaa0001"}
    assert story_tip(a, stories, PREFIX, BASE) == "m3/task-old-aaaa0002"
    assert story_root(b, stories, PREFIX, BASE) == RootPlan("tip", "m3/task-old-aaaa0002", ("a",))
    assert stack_bases(b, stories, PREFIX, BASE) == {b1.id: "m3/task-old-aaaa0002"}
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_stack_geometry.py`
Expected: FAIL in three tests. `test_a_set_branch_wins_over_the_title` with
`AssertionError: assert 'm3/task-a1-aaaa0001' == 'm3/task-old-aaaa0001'`;
`test_a_set_branch_is_answered_even_for_an_id_that_is_not_a_card_id` with `ValueError: ... not a card id`;
`test_a_base_and_a_tip_follow_a_recorded_branch` with an `AssertionError` on the first `stack_bases`.
`test_no_branch_derives_from_the_title` and every existing test PASS.

- [ ] **Step 3: Answer the recorded branch**

In `unlit/modules/runs/application/logic/stack_geometry.py`, replace `subtask_branch` with:

```python
def subtask_branch(prefix: str, subtask: SubtaskPlan) -> str:
    """The branch a subtask's work lives on: `subtask.branch` when it is set, else `task_branch(prefix, subtask)`.

    A set branch is answered as it is, whatever the prefix, title and id. Only the derived path reads the id, and it
    raises `task_branch`'s `ValueError` for an id that is not a card id.
    """
    if subtask.branch is not None:
        return subtask.branch
    return task_branch(prefix, subtask)
```

Do not change `base_branch_name`, `story_tip`, `story_root` or `stack_bases`.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_stack_geometry.py`
Expected: PASS, every test, the existing `test_subtask_branch_is_task_branch_so_names_have_one_source` and
`test_subtask_branch_passes_task_branchs_bad_id_error_through` included.

- [ ] **Step 5: Run the files that build `SubtaskPlan` by position through `subtask_branch`**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/test_run.py tests/modules/runs/application/test_missed_marks.py tests/modules/runs/application/services/test_dry_run_service.py`
Expected: PASS (they pass three values, so `branch` is `None` and the derived branch is unchanged).

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check unlit/modules/runs/application/logic/stack_geometry.py tests/modules/runs/application/logic/test_stack_geometry.py && uv run xarch check --strict`
Expected: `All checks passed!` from ruff; `xarch` reports no violation and no `strict:` finding.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/stack_geometry.py tests/modules/runs/application/logic/test_stack_geometry.py
git commit -m "feat(runs): a subtask's recorded branch wins over the derived one"
```

---

### Task 3: `flatten_milestone(root, branches=None)`

**Files:**
- Modify: `unlit/modules/runs/application/logic/flatten_milestone.py:1-43`
- Test: `tests/modules/runs/application/logic/test_flatten_milestone.py`

**Interfaces:**
- Consumes: `SubtaskPlan(id, title, status, branch=None)` from Task 1.
- Produces: `flatten_milestone(root: CardNode, branches: Mapping[str, str] | None = None) -> Census`. A live subtask
  whose id is a key of `branches` carries `branches[id]` as `branch`; every other subtask carries `None`; other keys
  are ignored; `branches` is never changed.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runs/application/logic/test_flatten_milestone.py` (the imports at the top already bring in
`pytest`, `a_card_node`, `a_milestone_tree`, `an_id`, `flatten_milestone`):

```python


def test_branches_given():
    branches = {an_id(5): "m3/task-old-0005"}
    census = flatten_milestone(a_milestone_tree(), branches)
    by_subtask = {subtask.id: subtask.branch for story in census.stories for subtask in story.subtasks}
    assert by_subtask == {an_id(4): None, an_id(5): "m3/task-old-0005", an_id(6): None}
    assert branches == {an_id(5): "m3/task-old-0005"}


def test_a_branch_for_an_id_not_on_the_board_is_ignored():
    absent = "ffffffff-0000-4000-8000-000000000000"
    assert flatten_milestone(a_milestone_tree(), {absent: "m3/task-gone-ffffffff"}) == flatten_milestone(a_milestone_tree())


@pytest.mark.parametrize("key", [
    pytest.param(an_id(1), id="the root"),
    pytest.param(an_id(2), id="a story"),
    pytest.param(an_id(7), id="an out-of-play subtask"),
])
def test_a_branch_key_that_names_no_live_subtask_is_ignored(key):
    tree = a_card_node(
        1,
        "M",
        children=[
            a_card_node(2, "S", children=[a_card_node(4, "live sub"), a_card_node(7, "dead sub", status="canceled")]),
        ],
    )
    census = flatten_milestone(tree, {key: "m3/task-x"})
    assert census == flatten_milestone(tree)
    assert [subtask.id for subtask in census.stories[0].subtasks] == [an_id(4)]
    assert census.stories[0].subtasks[0].branch is None


def test_nothing_given_is_as_before():
    tree = a_milestone_tree()
    census = flatten_milestone(tree)
    assert census == flatten_milestone(tree, None) == flatten_milestone(tree, {})
    assert all(subtask.branch is None for story in census.stories for subtask in story.subtasks)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_flatten_milestone.py`
Expected: FAIL in the new tests with `TypeError: flatten_milestone() takes 1 positional argument but 2 were given`.
Every existing test PASS.

- [ ] **Step 3: Add the `branches` argument**

Replace the whole of `unlit/modules/runs/application/logic/flatten_milestone.py` with:

```python
from collections.abc import Mapping

from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.order_siblings import order_siblings
from unlit.modules.runs.domain.census import Census, StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.published import CardNode


def flatten_milestone(root: CardNode, branches: Mapping[str, str] | None = None) -> Census:
    """`root`'s live stories and each story's live subtasks, each list ordered by `order_siblings`.

    Out-of-play cards (`canceled`, `archived`, in any case) are dropped at any depth, together with every story
    `blocked_by` edge pointing at one of them; a story's other `blocked_by` ids are copied into a new list, ids outside
    the milestone included. A status of exactly `blocked` reads `todo`; every other status passes through unchanged. A
    root with no live story gives no stories. A cycle among the stories or among one story's subtasks raises
    `CensusOrderError`.

    A live subtask whose id is a key of `branches` carries that value as its `branch`; every other subtask carries
    `None`. Any other key (not on the board, out of play, a story, the root) is ignored. `branches` is only read.
    """
    recorded: Mapping[str, str] = {} if branches is None else branches
    out_of_play_ids: set[str] = set()

    def collect(card: CardNode) -> None:
        if is_out_of_play(card.status):
            out_of_play_ids.add(card.id)
        for child in card.children:
            collect(child)

    collect(root)

    def live(cards: list[CardNode]) -> list[CardNode]:
        return [card for card in cards if not is_out_of_play(card.status)]

    stories = [
        StoryPlan(
            id=story.id,
            title=story.title,
            status=_stored_status(story.status),
            blocked_by=[dep for dep in story.blocked_by if dep not in out_of_play_ids],
            subtasks=[
                SubtaskPlan(
                    id=subtask.id,
                    title=subtask.title,
                    status=_stored_status(subtask.status),
                    branch=recorded.get(subtask.id),
                )
                for subtask in order_siblings(live(story.children))
            ],
        )
        for story in order_siblings(live(root.children))
    ]
    return Census(milestone_title=root.title, stories=stories)


def _stored_status(status: str) -> str:
    return "todo" if status == "blocked" else status
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_flatten_milestone.py`
Expected: PASS, every test, the existing `test_flatten_builds_exactly_the_frozen_census_shape` included (its
`SubtaskPlan`s default to `branch=None`, which is what `flatten_milestone(tree)` gives).

- [ ] **Step 5: Run the three changed test files together**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_census.py tests/modules/runs/application/logic/test_stack_geometry.py tests/modules/runs/application/logic/test_flatten_milestone.py`
Expected: PASS.

- [ ] **Step 6: Lint, architecture check, size**

Run: `uv run ruff check && uv run xarch check --strict && git diff -M --numstat HEAD~2 -- unlit tests`
Expected: `All checks passed!` from ruff; `xarch` reports no violation and no `strict:` finding; `HEAD~2` is the commit
before Task 1, so the numstat shows Tasks 1 and 2 committed plus Task 3 in the working tree; the added plus deleted
lines over `unlit/` and `tests/` total well under 300 (about 130) across six files. Over 300 is a stop condition.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/flatten_milestone.py tests/modules/runs/application/logic/test_flatten_milestone.py
git commit -m "feat(runs): flatten_milestone takes the recorded branches of built subtasks"
```

---

## Self-review against the spec

**Spec coverage:**

- B1 (`SubtaskPlan.branch`, fourth and last, default `None`, frozen, part of equality, docstring): Task 1, Steps 1 and 3;
  the positional three-value construction is asserted in `test_a_subtask_plan_with_no_branch_given_has_none` and run in
  Task 2, Step 5.
- B2 (`subtask_branch` answers a set branch whatever prefix, title, id; no id check on that path; derived path and its
  `ValueError` unchanged; bases and tips follow; `base_branch_name` unchanged; docstring): Task 2, Steps 1 and 3. The
  existing `test_subtask_branch_passes_task_branchs_bad_id_error_through` keeps the derived-path error pinned.
- B3 (`flatten_milestone(root, branches=None)`; key gives the branch; other keys ignored; `None` or empty equals today;
  `branches` only read; ordering, status, drops, copies, `CensusOrderError` as today; docstring): Task 3, Steps 1 and 3.
  The existing tests of `test_flatten_milestone.py` run unchanged and pin ordering, statuses, drops, copies and cycles.
- Error paths (no new error): no task adds one; `CensusOrderError` tests stay as they are.
- Tests named by the spec: `test_a_subtask_plan_with_no_branch_given_has_none`, `test_a_set_branch_wins_over_the_title`,
  `test_no_branch_derives_from_the_title`, `test_a_base_and_a_tip_follow_a_recorded_branch`, `test_branches_given`,
  `test_a_branch_for_an_id_not_on_the_board_is_ignored`, `test_nothing_given_is_as_before`: all present.
- Builder: `a_subtask_plan` gains `branch: str | None = None` (Task 1, Step 4); nothing added to `tests/fakes/`.
- Out of scope respected: no service, CLI, event kind, `card_preflight_service.py` or forbidden file is touched.

**Placeholder scan:** no "TBD", "TODO", "similar to"; every code step carries its code.

**Type consistency:** `SubtaskPlan.branch: str | None` (Task 1) is read by `subtask_branch` (Task 2) and filled by
`flatten_milestone` via `recorded.get(subtask.id)` of type `str | None` (Task 3). `a_subtask_plan(..., branch=...)`
keyword matches its use in Task 2.

**Review Focus:** each of the five lines has a test in its owning task (Task 1: 5; Task 2: 3, 4; Task 3: 1, 2).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text a2c98447 -->
