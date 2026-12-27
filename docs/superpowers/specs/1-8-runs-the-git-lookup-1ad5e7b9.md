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
