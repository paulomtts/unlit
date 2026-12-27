## Spec

# 1.8 runs: the git lookup of a finished card another run built

Card `1ad5e7b9`, parent milestone `580241cd`, plan key `live-board-2/link-lookup`. Plan task A5. Parent design spec:
`docs/superpowers/specs/2026-12-27-live-board-2-design.md` on branch `docs/live-board-2-spec` (cited below as
"parent", by section and line); the plan is `docs/superpowers/plans/2026-12-27-live-board-2.md` on the same branch
(cited as "plan").

## 1. Goal

`StoryCensusService.unlinked` says which finished cards, built by no row of this run, are no real link of their
story's stack, and what to do about each. It only reads git. The preflight that turns its answer into a refusal is card
1.9 (plan task A6), not this card.

## 2. Inherited constraints

- `R-LINK` (parent §2, line 100): every finished card this run did not build is looked up; its branch must hold the
  branch of the nearest card before it whose branch exists; a missing branch is refused only when it is `needed`; the
  text names the card, the branch and what to do.
- D12 (parent lines 393-431): a branch exists when `origin/<branch>` or the local branch does, and it is read from
  `origin/<branch>` when that resolves, "as the next card's worktree is cut from it" (lines 396-397). The branch before
  is the nearest card before it whose branch exists, local or on `origin`; with none, the card passes (lines 401-403).
  Every such card is looked up, not only the last one (lines 406-408).
- Parent §6.2, lines 483-486: the signature `unlinked(root, links, *, branch_prefix) -> list[str]`, one text per failing
  `StackLink`; existence through `ref_exists` of `refs/remotes/origin/<branch>` and `refs/heads/<branch>`; ancestry
  through `merge-base --is-ancestor` via `WorkflowSteps.run_git`.
- Plan task A5 (plan line 221): the two message texts, the order of the answer, the propagation of a `WorkflowStepError`
  of `ref_exists`, and the six test names.
- Plan "Global constraints" (plan lines 32-57) and `CLAUDE.md`: gates `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict` all green with this card alone; at most about 300 changed lines; no `#` comments in
  `unlit/` or `tests/`; docstrings state the contract only; tests run real code wired as `bootstrap/` wires it, only an
  edge faked (here `git` is real, in the sandbox repository); nothing added to `tests/fakes/`; no wall-clock wait; no
  existing assertion edited; temporary files only through `tmp_path` or `tempfile`; no edit of
  `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`; no new event kind, run status, command or
  exit code.
- Where the card differs from the plan or the parent spec, the card is right. The card says "about 220 lines"; the plan
  says 160.

## 3. What exists (not changed by this card)

- `WorkflowSteps.ref_exists(repo, ref) -> bool` (`unlit/modules/runs/application/ports/workflow_steps.py:30`): raises
  `WorkflowStepError` for any git failure but exit 1. `WorkflowSteps.run_git(repo, argv) -> str | None` (line 22):
  `None` when git exits non-zero. These two are enough; no new port method.
- `StackLink(card: SubtaskPlan, before: tuple[SubtaskPlan, ...], needed: bool)` in
  `unlit/modules/runs/domain/census.py:62`; `before` is nearest first, `()` for a story's first subtask.
- `subtask_branch(prefix, subtask)` in `unlit/modules/runs/application/logic/stack_geometry.py:10`, already imported by
  the service.
- `StoryCensusService` in `unlit/modules/runs/application/services/story_census_service.py`, built with one
  `WorkflowSteps`.

## 4. Behaviour

`StoryCensusService.unlinked(self, root: Path, links: Sequence[StackLink], *, branch_prefix: str) -> list[str]`.

Words used below, for a subtask `s`:

- **its branch** is `subtask_branch(branch_prefix, s)`;
- **its origin ref** is `refs/remotes/origin/<its branch>`, **its local ref** is `refs/heads/<its branch>`;
- **its branch exists** when `ref_exists(root, <origin ref>)` or `ref_exists(root, <local ref>)` is true.

1. With no links the answer is `[]`, and no git command runs at all.
2. Each link is judged on its own, in the order of `links`. The answer holds one text per failing link, in that order;
   a passing link adds nothing. The answer is `[]` when every link passes.
3. **Missing.** When the branch of `link.card` does not exist:
   - `link.needed` true: the text is exactly
     `card <id> is done, this run did not build it, and its branch <branch> does not exist; cancel the card to leave it out of the stack`,
     where `<id>` is `link.card.id` (the full id, as the census holds it) and `<branch>` its branch;
   - `link.needed` false: nothing.
4. **Existing.** When the branch of `link.card` exists, the card's ref is its origin ref when that exists, else its
   local ref. (A card that exists on both is read on `origin` only, whatever its local branch holds.)
   - The card before is the first subtask of `link.before` whose branch exists (local or on `origin`). Subtasks of
     `before` whose branch does not exist are passed over.
   - No card before (empty `before`, or no branch among them): the link passes.
   - Otherwise the link passes when at least one existing ref of the card before (its local ref, its origin ref) is an
     ancestor of the card's ref: `run_git(root, ("merge-base", "--is-ancestor", <ref before>, <card's ref>))` answers
     not `None`. A ref that holds itself passes (git answers 0).
   - Otherwise (every such call answered `None`, whether git said "not an ancestor" or could not answer) the text is
     exactly
     `branch <branch> of done card <id>, which this run did not build, does not hold <branch before>, the branch of the card before it; merge <branch before> into <branch>, or cancel card <id>`,
     where `<branch>` is the card's branch name and `<branch before>` the branch name (not the ref) of the card
     before.
5. Refs are passed to git as full refs (`refs/heads/...`, `refs/remotes/origin/...`), so a tag or a file of the same name
   can never be read instead.
6. **Errors.** A `WorkflowStepError` of `ref_exists` (for example `root` is no git repository) propagates out of
   `unlinked`; no partial answer is returned. `ValueError` from `ref_exists`, `run_git` or `subtask_branch` (a relative
   `root`, a card id that is not a card id) propagates as well.
7. **No side effects.** Nothing is written, to git, the board or the store; nothing is fetched; refs are judged as they
   are when `unlinked` runs.
8. The class docstring of `StoryCensusService` is extended: through `WorkflowSteps` the service also looks up, for
   `unlinked`, whether a card's branch exists as `refs/remotes/origin/<branch>` or `refs/heads/<branch>` and whether it
   holds the branch of the nearest card before it whose branch exists; it still writes nothing and fetches nothing.
   `unlinked` gets a docstring stating sections 4.1-4.7 as its contract.

The number and order of `ref_exists` calls is not part of the contract, beyond rule 1 (none with no links) and rule 6
(a failing one propagates). An implementation may stop looking at a card's local ref once its origin ref exists.

## 5. Tests

All in `tests/modules/runs/application/services/test_story_census_service.py`, the service's own test file. Tier:
application service test, over the real `git` adapter in the sandbox repository, because the behaviour under test is
what real git answers about refs and ancestry; faking git would test nothing. The service is built as the existing tests
build it, `StoryCensusService(w.app.ports.runs.steps)` from `wired()`. No board is needed: `SubtaskPlan`s are made from
ids of `SPREAD_UUIDS` (`str(uuid)`, so `subtask_branch` gives each its own `m3/task-<slug>-<short id>`), the branches
are made with `a_repository(branches=..., cut_from=...)` (a name `origin/<x>` makes `refs/remotes/origin/<x>`), and
`wired()` is called after it (it reuses `REPO`). The texts are asserted whole, built from the ids and branch names.

Named by the card:

1. `test_unlinked_names_a_missing_branch_only_when_it_is_needed`: two links whose card has no branch anywhere, one
   `needed`, one not; the answer is exactly one text, the missing-branch text of the needed card.
2. `test_unlinked_names_a_branch_that_does_not_hold_the_one_before_and_says_what_to_merge`: card 1's branch on `main`,
   card 2's branch cut from `main` (not from card 1's); the link of card 2 with `before=(card 1,)` answers exactly the
   does-not-hold text naming card 1's branch. In the same test, a link whose card is cut from its card before passes,
   and the answer keeps the order of `links` (the failing link given after a passing one is the only text).
3. `test_a_card_before_whose_branch_was_deleted_is_passed_over_for_the_one_before_it`: cards 1, 2, 3; card 2 has no
   branch; card 3 cut from card 1 passes with `before=(card 2, card 1)`; a card 3' cut from `main` with the same
   `before` is refused, and the text names card 1's branch.
4. `test_a_branch_only_origin_holds_is_a_link`: card 2's branch exists only as `origin/<branch>`, cut from card 1's
   local branch; it passes. Also the card before only on `origin`: card 1 only as `origin/<branch 1>`, card 2 cut from
   it, passes.
5. `test_with_no_branch_before_it_a_card_is_a_link`: a card on `main` with `before=()` passes; a card whose `before`
   holds only cards with no branch passes.
6. `test_nothing_to_check_asks_no_git`: `unlinked(PLAIN, [], branch_prefix=PREFIX) == []`, with `PLAIN` a folder that is
   no git repository (any `ref_exists` there would raise, as `test_a_ref_lookup_failure_propagates` shows).

Added by this spec, for behaviour the card states but no named test proves (Review Focus below):

7. `test_a_card_on_origin_is_read_there_and_not_on_its_local_branch`: card 2's local branch is cut from card 1, but its
   `origin/<branch 2>` is cut from `main`; the link is refused with the does-not-hold text (rule 4: read on `origin`).
8. `test_a_ref_lookup_failure_of_unlinked_propagates`: one link, `root=PLAIN`; `WorkflowStepError` whose text holds
   `not a git repository`.

Shared helpers stay small and local to the test file (for example a `subtask(n)` that makes the `n`th `SubtaskPlan`
with status `done`, and a `link(card, *before, needed=True)`). No helper goes to `tests/fakes/`. The existing `PLAIN`
is made by `a_board`; tests 6 and 8 make it themselves (`PLAIN.mkdir()`) or reach it through an existing helper.

## 6. Out of scope

- The preflight that calls `unlinked` and raises `CardShapeError("stack: ...")` (card 1.9, plan task A6, parent §6.2
  line 477). This card adds no refusal and changes no caller.
- Which links are looked up and whether a link is `needed`: `links_to_check` (card 1.5, `logic/stack_links.py`), not
  changed.
- Any fetch, any write, any new method on `WorkflowSteps` or its adapter. If the lookup turns out to need one, stop and
  say so (card's stop condition).
- Replans, the plan watch, and every other part of milestone 2.

## 7. For the planner

File map:

- Modify `unlit/modules/runs/application/services/story_census_service.py`: import `StackLink` from
  `unlit.modules.runs.domain.census`; add `unlinked`; extend the class docstring. Private helpers on the class are
  allowed; keep the public surface to `unlinked`. Avoid four equal statements shared with `without_landed`
  (`no-duplicates`); a private helper for the `merge-base --is-ancestor` call is fine if both use it, but
  `without_landed`'s behaviour and assertions stay as they are.
- Modify `tests/modules/runs/application/services/test_story_census_service.py`: the eight tests of section 5 and their
  helpers.

One task is enough (about 220 lines, one service, one test file): write the failing tests, run them alone
(`uv run pytest -q tests/modules/runs/application/services/test_story_census_service.py`), implement, run them again,
then `uv run ruff check` and `uv run xarch check --strict`. Check `git diff -M --numstat` stays under 300 lines. The
whole suite is run by the verify step.

## 8. Review Focus

1. A card on both `origin` and local whose two branches disagree: it is read on `origin` only (test 7).
2. `git merge-base` that cannot answer (a ref that vanished between lookups): read as "does not hold", so the card is
   refused, never passed (rule 4).
3. A card before that exists only on `origin`, or both locally and on `origin` with the card holding just one of them:
   either holding is enough (test 4, rule 4).
4. `root` not a git repository with at least one link: `WorkflowStepError` propagates, no partial list (test 8).
5. Several failing links: one text each, in the order given, none merged or deduplicated (test 2).

---

# 1.8 runs: the git lookup of a finished card another run built — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `StoryCensusService.unlinked(root, links, *, branch_prefix) -> list[str]`, which reads git only and answers one text per finished card (built by no row of this run) whose branch is missing while `needed`, or does not hold the branch of the nearest card before it whose branch exists.

**Architecture:** One public method and three private helpers on the existing `StoryCensusService`, using only `WorkflowSteps.ref_exists` and `WorkflowSteps.run_git`. Each `StackLink` is judged on its own: find the card's existing refs (origin first), find the nearest card before with an existing branch, then ask `merge-base --is-ancestor` with full refs. The `merge-base` call becomes a private `_holds` helper, which `without_landed` also uses (no `no-duplicates` finding, same behaviour).

**Tech Stack:** Python 3.13, pytest over the real `git` adapter in the sandbox repository (`tests/modules/runs/application/wired.py`), ruff, xarch.

**Spec:** `docs/superpowers/specs/1-8-runs-the-git-lookup-1ad5e7b9.md` (copied in full above, section "Spec").

## Global Constraints

- Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines (card says about 220); check with `git diff -M --numstat`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay).
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Tests run real code wired as `bootstrap/` wires it; `git` is real, in the sandbox repository; nothing added to `tests/fakes/`.
- No wall-clock wait; no existing assertion edited; temporary files only through `tmp_path` or `tempfile` (the sandbox helpers already do this).
- Do not edit `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`.
- No new event kind, run status, command or exit code; no new method on `WorkflowSteps` or its adapter; no fetch, no write. If the lookup turns out to need one, stop and say so.
- Line length 140 (`ruff.toml`).
- Never run the whole suite or whole folders while implementing; run the one test file. The verify step runs the gate.

## Review Focus

1. A card on both `origin` and local whose two branches disagree: it is read on `origin` only — pinned by `test_a_card_on_origin_is_read_there_and_not_on_its_local_branch` (Task 1).
2. `git merge-base` that cannot answer (a ref that vanished between lookups): read as "does not hold", so the card is refused. With real git this cannot be staged between two lookups without a fake; the implementation's `_holds` treats every `None` from `run_git` as "does not hold", and the test of a card before with no branch (`test_with_no_branch_before_it_a_card_is_a_link`) plus the refusal tests show a `None` answer refuses. No extra test: faking git is out of the card's test shape.
3. A card before that exists only on `origin`, or on both with the card holding just one of them: either holding is enough — pinned by `test_a_branch_only_origin_holds_is_a_link` (Task 1, three cases in one call).
4. `root` not a git repository with at least one link: `WorkflowStepError` propagates, no partial list — pinned by `test_a_ref_lookup_failure_of_unlinked_propagates` (Task 1).
5. Several failing links: one text each, in the order given, none merged or deduplicated — pinned by `test_unlinked_names_a_branch_that_does_not_hold_the_one_before_and_says_what_to_merge` (Task 1, two failing links given out of id order).

---

### Task 1: `StoryCensusService.unlinked`

**Files:**
- Modify: `unlit/modules/runs/application/services/story_census_service.py` (imports at line 20; class docstring lines 26-28; `without_landed` lines 76-81; new method after `without_landed`, new private helpers after `_selected` at the end)
- Test: `tests/modules/runs/application/services/test_story_census_service.py` (imports at lines 6-24; helpers after `shape_refusal`; tests appended at the end)

**Interfaces:**
- Consumes (exist already, unchanged):
  - `WorkflowSteps.ref_exists(repo: Path, ref: str) -> bool` — raises `WorkflowStepError` for any git failure but exit 1.
  - `WorkflowSteps.run_git(repo: Path, argv: tuple[str, ...]) -> str | None` — `None` when git exits non-zero.
  - `StackLink(card: SubtaskPlan, before: tuple[SubtaskPlan, ...], needed: bool)` in `unlit/modules/runs/domain/census.py`.
  - `subtask_branch(prefix: str, subtask: SubtaskPlan) -> str` in `unlit/modules/runs/application/logic/stack_geometry.py`.
  - Test helpers in `tests/modules/runs/application/wired.py`: `a_repository(branches=..., cut_from=...)` (a key `origin/<x>` makes `refs/remotes/origin/<x>`; branches are made in dict order, so a `cut_from` target must come earlier), `wired()`, `SPREAD_UUIDS`; `REPO`, `SANDBOX` from `tests/fakes/edges.py`; `PLAIN = SANDBOX / "plain"` already defined in the test file.
- Produces: `StoryCensusService.unlinked(self, root: Path, links: Sequence[StackLink], *, branch_prefix: str) -> list[str]` — card 1.9 (the preflight) calls it.

- [ ] **Step 1: Add the imports and helpers to the test file**

In `tests/modules/runs/application/services/test_story_census_service.py`, change the census import line

```python
from unlit.modules.runs.domain.census import Census, SubtaskPlan
```

to

```python
from unlit.modules.runs.domain.census import Census, StackLink, SubtaskPlan
```

Then add these helpers directly after the function `shape_refusal` (before the first `test_` function):

```python
def subtask(n: int) -> SubtaskPlan:
    """The `n`th finished subtask: its id the `n`th of `SPREAD_UUIDS`, so its branch has its own short id."""
    return SubtaskPlan(str(SPREAD_UUIDS[n]), f"Card {n}", "done")


def branch(n: int) -> str:
    """The branch of `subtask(n)`."""
    return subtask_branch(PREFIX, subtask(n))


def link(card: int, *before: int, needed: bool = True) -> StackLink:
    """The link of `subtask(card)`, with the subtasks numbered in `before`, nearest first, before it."""
    return StackLink(subtask(card), tuple(subtask(each) for each in before), needed)


def unlinked(*links: StackLink, root: Path = REPO) -> list[str]:
    """`StoryCensusService.unlinked` of `links` in `root`, the service wired over real `git`; `REPO` is made first when
    no test made it."""
    return StoryCensusService(wired().app.ports.runs.steps).unlinked(root, links, branch_prefix=PREFIX)


def missing(n: int) -> str:
    return (
        f"card {subtask(n).id} is done, this run did not build it, and its branch {branch(n)} does not exist; "
        "cancel the card to leave it out of the stack"
    )


def not_holding(n: int, before: int) -> str:
    return (
        f"branch {branch(n)} of done card {subtask(n).id}, which this run did not build, does not hold {branch(before)}, "
        f"the branch of the card before it; merge {branch(before)} into {branch(n)}, or cancel card {subtask(n).id}"
    )
```

- [ ] **Step 2: Write the eight failing tests**

Append to the end of the same test file:

```python
def test_unlinked_names_a_missing_branch_only_when_it_is_needed():
    a_repository()

    assert unlinked(link(1, needed=False), link(2)) == [missing(2)]


def test_unlinked_names_a_branch_that_does_not_hold_the_one_before_and_says_what_to_merge():
    a_repository(
        branches={branch(1): ["one"], branch(2): ["two"], branch(3): ["three"], branch(4): ["four"]},
        cut_from={branch(3): branch(1)},
    )

    assert unlinked(link(3, 1), link(4, 1), link(2, 1)) == [not_holding(4, 1), not_holding(2, 1)]


def test_a_card_before_whose_branch_was_deleted_is_passed_over_for_the_one_before_it():
    a_repository(branches={branch(1): ["one"], branch(3): ["three"], branch(4): ["four"]}, cut_from={branch(3): branch(1)})

    assert unlinked(link(3, 2, 1), link(4, 2, 1)) == [not_holding(4, 1)]


def test_a_branch_only_origin_holds_is_a_link():
    a_repository(
        branches={
            branch(1): ["one"],
            f"origin/{branch(2)}": ["two"],
            f"origin/{branch(3)}": ["three"],
            branch(4): ["four"],
            branch(5): ["five local"],
            f"origin/{branch(5)}": ["five on origin"],
            branch(6): ["six"],
            branch(7): ["seven"],
        },
        cut_from={
            f"origin/{branch(2)}": branch(1),
            branch(4): f"origin/{branch(3)}",
            branch(6): f"origin/{branch(5)}",
            branch(7): branch(5),
        },
    )

    assert unlinked(link(2, 1), link(4, 3, 1), link(6, 5), link(7, 5)) == []


def test_with_no_branch_before_it_a_card_is_a_link():
    a_repository(branches={branch(1): ["one"]})

    assert unlinked(link(1), link(1, 2, 3)) == []


def test_nothing_to_check_asks_no_git():
    PLAIN.mkdir()

    assert unlinked(root=PLAIN) == []


def test_a_card_on_origin_is_read_there_and_not_on_its_local_branch():
    a_repository(
        branches={branch(1): ["one"], branch(2): ["two local"], f"origin/{branch(2)}": ["two on origin"]},
        cut_from={branch(2): branch(1)},
    )

    assert unlinked(link(2, 1)) == [not_holding(2, 1)]


def test_a_ref_lookup_failure_of_unlinked_propagates():
    PLAIN.mkdir()

    with pytest.raises(WorkflowStepError) as raised:
        unlinked(link(1), root=PLAIN)

    assert "not a git repository" in str(raised.value)
```

Notes for the engineer:
- `test_a_branch_only_origin_holds_is_a_link` holds three cases. Link `(2, 1)`: card 2 exists only on `origin`, cut from card 1's local branch (an implementation that looks only at `refs/heads/` would call it missing and refuse it). Link `(4, 3, 1)`: card 3 exists only on `origin` and is cut from `main`; card 4 is cut from it, so it does not hold card 1 (an implementation that missed card 3 on `origin` would fall through to card 1 and refuse). Links `(6, 5)` and `(7, 5)`: card 5 is on both, the local and the `origin` branch cut separately from `main`; card 6 holds only the `origin` one, card 7 only the local one, and either holding is enough.
- `test_with_no_branch_before_it_a_card_is_a_link`: card 1 is cut from `main`; cards 2 and 3 have no branch anywhere, so `link(1, 2, 3)` has no card before and passes.
- `test_nothing_to_check_asks_no_git` and `test_a_ref_lookup_failure_of_unlinked_propagates` call `wired()` through `unlinked`, which makes `REPO`; `root` is `PLAIN`, a folder that is no git repository, so any `ref_exists` there raises.
- `link(1)` in `test_a_ref_lookup_failure_of_unlinked_propagates` is `needed`; `ref_exists` is reached before anything else and raises.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_story_census_service.py -k "unlinked or origin_holds or passed_over or no_branch_before or nothing_to_check or read_there"`
Expected: the eight new tests FAIL with `AttributeError: 'StoryCensusService' object has no attribute 'unlinked'`; nothing else is selected.

- [ ] **Step 4: Implement `unlinked` in the service**

In `unlit/modules/runs/application/services/story_census_service.py`:

4a. Change the import

```python
from unlit.modules.runs.domain.census import Census, StoryPlan
```

to

```python
from unlit.modules.runs.domain.census import Census, StackLink, StoryPlan
```

4b. Replace the class docstring

```python
    """Cuts a milestone's census to one story and the done blockers it stacks on; through `WorkflowSteps` it asks only
    whether a done blocker's tip is a local branch and whether the ref a story is cut from already holds it, and it
    writes nothing."""
```

with

```python
    """Cuts a milestone's census to one story and the done blockers it stacks on, and looks up the finished cards a run
    did not build.

    Through `WorkflowSteps` it asks only whether a done blocker's tip is a local branch and whether the ref a story is
    cut from already holds it, and, for `unlinked`, whether a card's branch exists as `refs/remotes/origin/<branch>` or
    `refs/heads/<branch>` and whether it holds the branch of the nearest card before it whose branch exists. It writes
    nothing and fetches nothing.
    """
```

4c. In `without_landed`, replace

```python
        kept = [
            blocker for blocker in blockers
            if self._steps.run_git(
                root, ("merge-base", "--is-ancestor", f"refs/heads/{subtask_branch(branch_prefix, blocker.subtasks[-1])}", cut),
            ) is None
        ]
```

with

```python
        kept = [
            blocker for blocker in blockers
            if not self._holds(root, f"refs/heads/{subtask_branch(branch_prefix, blocker.subtasks[-1])}", cut)
        ]
```

(`_holds` answers `run_git(...) is not None`, so the kept list is exactly what it was.)

4d. Add the public method directly after `without_landed` (before `story_keys`):

```python
    def unlinked(self, root: Path, links: Sequence[StackLink], *, branch_prefix: str) -> list[str]:
        """One text per link of `links` whose card is no real link of its story's stack, in the order of `links`.

        A subtask's branch is `subtask_branch(branch_prefix, subtask)`; it exists when `refs/remotes/origin/<branch>` or
        `refs/heads/<branch>` resolves in the repository at `root`. With no links the answer is `[]` and no git runs.
        Each link is judged on its own; a passing link adds nothing. A card whose branch does not exist fails only when
        the link is `needed`, with the text `card <id> is done, this run did not build it, and its branch <branch> does
        not exist; cancel the card to leave it out of the stack`. A card whose branch exists is read on its origin ref
        when that exists, else on its local ref. The card before is the first of `link.before` whose branch exists;
        with none, the link passes. Otherwise it passes when the local or the origin ref of the card before, whichever
        exist, is an ancestor of the card's ref (`merge-base --is-ancestor`, a ref holding itself); a check git cannot
        answer counts as not holding, and the text is `branch <branch> of done card <id>, which this run did not build,
        does not hold <branch before>, the branch of the card before it; merge <branch before> into <branch>, or cancel
        card <id>`. Refs are passed to git as full refs. A `WorkflowStepError` of a ref lookup propagates and no partial
        answer is returned; a `ValueError` of a relative `root` or a card id that is not a card id propagates as well.
        Nothing is written and nothing is fetched: refs are judged as they are when this runs.
        """
        return [text for link in links if (text := self._unlinked(root, link, branch_prefix)) is not None]
```

4e. Add the private helpers at the end of the class, after `_selected`:

```python
    def _unlinked(self, root: Path, link: StackLink, branch_prefix: str) -> str | None:
        branch = subtask_branch(branch_prefix, link.card)
        refs = self._refs(root, branch)
        if not refs:
            if not link.needed:
                return None
            return (
                f"card {link.card.id} is done, this run did not build it, and its branch {branch} does not exist; "
                "cancel the card to leave it out of the stack"
            )
        found = next(
            (
                (name, before_refs)
                for name in (subtask_branch(branch_prefix, each) for each in link.before)
                if (before_refs := self._refs(root, name))
            ),
            None,
        )
        if found is None:
            return None
        before, before_refs = found
        if any(self._holds(root, ref, refs[0]) for ref in before_refs):
            return None
        return (
            f"branch {branch} of done card {link.card.id}, which this run did not build, does not hold {before}, "
            f"the branch of the card before it; merge {before} into {branch}, or cancel card {link.card.id}"
        )

    def _refs(self, root: Path, branch: str) -> tuple[str, ...]:
        return tuple(
            ref for ref in (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}") if self._steps.ref_exists(root, ref)
        )

    def _holds(self, root: Path, ancestor: str, ref: str) -> bool:
        return self._steps.run_git(root, ("merge-base", "--is-ancestor", ancestor, ref)) is not None
```

Why it is shaped this way:
- `_refs` answers the existing refs of a branch, origin first, so `refs[0]` is the card's ref (origin when it exists, rule 4) and an empty tuple means "does not exist".
- The `next(...)` walks `link.before` nearest first and stops at the first card whose branch exists, so later cards before are never looked up.
- `ref_exists` raising `WorkflowStepError` happens inside the list comprehension of `unlinked`, so nothing partial is returned.

- [ ] **Step 5: Run the test file to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_story_census_service.py`
Expected: every test of the file PASSES, the eight new ones and all the existing ones (the `without_landed` tests such as `test_a_merged_blocker_is_judged_against_origins_base_when_origin_has_it` prove `_holds` kept its behaviour).

- [ ] **Step 6: Lint, architecture and size**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no finding (in particular no `no-comments` and no `no-duplicates`).

Run: `git diff -M --numstat`
Expected: two files, the sum of added and deleted lines at or under 300 (about 200).

If `xarch check --strict` reports a docstring or naming guard on a private helper, fix the code it names; never loosen the guard.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/story_census_service.py tests/modules/runs/application/services/test_story_census_service.py
git commit -m "feat(runs): StoryCensusService.unlinked looks up finished cards another run built"
```

The commit message must end with the `Plan-Hash` trailer of this plan when the harness asks for it on card branches.

---

## Self-review

1. **Spec coverage.**
   - 4.1 no links, no git: `test_nothing_to_check_asks_no_git`; the list comprehension over an empty `links` calls nothing.
   - 4.2 one text per failing link, in order: `test_unlinked_names_a_branch_that_does_not_hold_the_one_before_and_says_what_to_merge` (two failing links after a passing one, given in the order 4, 2).
   - 4.3 missing, only when `needed`: `test_unlinked_names_a_missing_branch_only_when_it_is_needed`.
   - 4.4 existing: origin read first (`test_a_card_on_origin_is_read_there_and_not_on_its_local_branch`), card before passed over (`test_a_card_before_whose_branch_was_deleted_is_passed_over_for_the_one_before_it`), no card before (`test_with_no_branch_before_it_a_card_is_a_link`), either ref of the card before (`test_a_branch_only_origin_holds_is_a_link`), the exact text (tests 2, 3, 7).
   - 4.5 full refs: `_refs` and `_holds` pass `refs/remotes/origin/...` and `refs/heads/...` only.
   - 4.6 errors: `test_a_ref_lookup_failure_of_unlinked_propagates`; `ValueError` propagates because nothing catches it.
   - 4.7 no side effects: only `ref_exists` and `merge-base --is-ancestor` run.
   - 4.8 class docstring extended and `unlinked` docstring: Step 4b and 4d.
   - Section 5's six named tests and two added tests: Step 2, names verbatim.
   - Section 7 file map and `no-duplicates`: `_holds` shared by `without_landed` and `unlinked` (Step 4c).
2. **Placeholder scan.** No TBD, no "similar to", every code step shows the code.
3. **Type consistency.** `unlinked(root: Path, links: Sequence[StackLink], *, branch_prefix: str) -> list[str]` in the service; the test helper passes a `tuple[StackLink, ...]` (a `Sequence`). `_refs -> tuple[str, ...]`, `_holds -> bool`, `_unlinked -> str | None` used consistently.
4. **Review Focus.** Lines 1, 3, 4, 5 have tests in Task 1; line 2 needs a fake git to stage and is covered by the shape of `_holds` (every `None` refuses), stated in the section.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 7b32bb68 -->
