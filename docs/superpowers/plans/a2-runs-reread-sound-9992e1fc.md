# A2 runs: `reread` on sound boards, started milestones kept: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `BoardPreflightService.reread`, which runs the board preflight's reads again for a board run that is
going and answers a `BoardReread` whose `plan` keeps each started milestone's prefix and base.

**Architecture:** One new frozen dataclass `BoardReread` in `unlit/modules/runs/domain/preflight.py`, one new method
`reread` on `BoardPreflightService` in `unlit/modules/runs/application/services/board_preflight_service.py`, and three
small private helpers there (`_assert_runnable`, `_levels_payload`, `_unblocked`) that `read` and `reread` share. A
started ("kept") milestone is handed to the logic functions as a copy without `blocked_by`, so it is never judged for
blockers and asks no prefix for one; its prefix and base are copied from the old plan. `_adopted` takes
`(milestones, prefixes)` so it can run over the fresh milestones only.

**Tech Stack:** Python 3.13, pydantic (`CardNode.model_copy`), pytest over the real program wired by `wired(...)`
(application-service tier), `uv run pytest`, `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/a2-runs-reread-sound-9992e1fc.md`, prepended below verbatim.

---

## The spec (verbatim)

(Headings demoted two levels; text otherwise unchanged.)

### A2: runs: `reread` on sound boards, started milestones kept

Card: `9992e1fc` (plan task A2, Milestone 1, Story A "the board loop").
Parent design: `docs/superpowers/specs/2026-12-26-live-board-design.md` on the local branch `docs/live-board-spec`
(read with `git show docs/live-board-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-26-live-board.md`,
same branch, task A2 at lines 67-80. Below, "design §N lN" is a section and line of the parent design and "plan lN"
a line of the parent plan.

#### 1. Goal

`BoardPreflightService.reread` runs the board preflight's reads again for a board run that is already going. It
gives the new board plan. A milestone the board run has started keeps the prefix and base it started with. This card
covers a **sound** board only: every refusal still raises, so `set_aside` is always empty here.

Inherited:
- A re-read runs the preflight's reads again, through `BoardPreflightService.reread` (design §2 l21-22).
- The board plan is the open milestones, their `blocked_by`, base, prefix and adoption (design §2 l19-20).
- A new milestone joins only when it passes every check the launch preflight makes (design §3 l39).
- A canceled, archived or closed milestone that is not started drops out with its edges (design §3 l40).
- New `blocked_by` edges on a not-started milestone are used (design §3 l41).
- A not-started dependent of a `merged` blocker takes the base branch (design §3 l42).
- Any change to a started milestone is not taken: it keeps its prefix and base, whatever its title is now
  (design §3 l43).
- Adoption is judged at every re-read over the milestones not started. Started milestones are left out of the claim
  check (design §3 l53-54).
- The signature, `BoardReread` and its fields, "reads the roots once", "a refusal still raises" (plan l69-75).
- `preflight` and `read` do not change (plan l85, card text).

#### 2. Interface

##### 2.1 `BoardReread` (in `unlit/modules/runs/domain/preflight.py`)

A frozen dataclass, equal by value, next to `BoardPreflight`:

- `plan: BoardPreflight`: the new board plan.
- `set_aside: dict[str, str]`: milestone id to `"<error type name>: <message>"` for each milestone left out of this
  round. **In this card it is always `{}`.** A3 fills it. The docstring states what the field means; it does not say
  "empty in this card" as history. It says what a caller can rely on: each key is an open, not-started milestone that
  is not in `plan.milestones`.

##### 2.2 `BoardPreflightService.reread`

```python
def reread(
    self,
    pre: BoardPreflight,
    *,
    branch_prefix_of: Callable[[CardNode], str],
    started: Collection[str],
) -> BoardReread
```

`Collection` comes from `collections.abc`. The constructor of `BoardPreflightService` does not change, so
`unlit/bootstrap/app.py` and `tests/modules/runs/application/wired.py` do not change.

The class docstring's contract sentence gains `reread`: it also writes nothing through any port.

#### 3. Behavior

Terms:
- **kept**: an id of `started` that is a key of `pre.prefixes`. Only a kept id is treated as started. An id of
  `started` that is not on the board, or not in `pre.prefixes`, has no effect: such a milestone, if open, is judged as
  any not-started milestone.
- **fresh**: an open milestone that is not kept.

##### 3.1 What it reads

1. `root`, `base_branch` and `max_concurrent` come from `pre`. They are not validated again.
2. The board is read **once**: `RunsBoard.roots(repo_dir=pre.root)`. A `BoardError` from it propagates.
3. `levels = board_levels(roots)` and `milestones` is `levels` flattened, as `read` does. So the open milestones are
   the board's current ones: a milestone added since is in; one canceled, archived or closed since is out, started or
   not. A `DependencyCycleError` propagates. `plan.levels` and `plan.milestones` hold the board's current `CardNode`
   objects, the kept ones included.
4. Each unlanded, not open direct blocker's integrate branch is looked up once with
   `WorkflowSteps.ref_exists(pre.root, "refs/heads/<branch>")`, as in `read`.
5. The claims are read through `RunRecords` only for the fresh milestones (3.4). The clock is read only on a
   `ClaimedError` path.
6. Nothing is written through any port. No git command other than the branch lookups runs.

##### 3.2 Prefixes

- The prefix cards are the `prefix_cards` of the milestones, where a kept milestone is given **without its
  `blocked_by`** (a copy, `card.model_copy(update={"blocked_by": []})`). So a blocker root is listed only when a fresh
  milestone blocks on it.
- A card whose id is kept, or is in `started` and in `pre.prefixes` (a started blocker root that has since closed),
  takes its prefix from `pre.prefixes`. `branch_prefix_of` is **not asked** for it.
- Every other prefix card is asked `branch_prefix_of` once, in `prefix_cards` order, all before any is checked.
- `board_prefixes` then checks the pairs. A missing, blank or shared prefix is its `ValueError`. A fresh milestone
  whose new prefix equals a kept milestone's prefix raises (A3 turns this into a set-aside).
- `plan.prefixes` is in `prefix_cards` order.

##### 3.3 Bases

- `bases_lookups` and `milestone_bases` get the board's roots with each kept milestone replaced by its copy without
  `blocked_by`. So a kept milestone is never judged for blockers: it raises no `MilestoneBlockersError` and needs no
  prefix for a blocker it gained. It is still there as a candidate for a fresh dependent that stacks on it
  (`<kept prefix>-integrate`).
- After that, `bases[id] = pre.bases[id]` for every kept id that is in `pre.bases`. The key order stays the order
  `milestone_bases` gives.
- A fresh dependent whose blocker is now `merged` stacks on `base_branch` (`milestone_bases` ignores a landed blocker;
  design §3 l42). Its blocker's prefix is then not needed.

##### 3.4 Checks, then adoption

- For each **fresh** milestone, in level order, the checks of `read` run in `read`'s order: `assert_card_shape` for
  each, then `assert_no_open_outside_blockers(roots, card, flatten_milestone(card).stories, waits_for=_waited_for(card,
  milestones))` for each. A kept milestone is never checked. The refusals are `read`'s, with the same texts:
  `CardShapeError`, `CensusOrderError`, `StoryBlockedError`.
- Then the adoption check of `preflight` runs over the fresh milestones only, in level order, with the new
  `prefixes`. A kept milestone's keys are not asked. The result is the same as `preflight` would give for a board whose
  open milestones were only the fresh ones: a fresh milestone whose own milestone run holds its keys, and no other run
  holds any of them, is adopted; any other holder is `ClaimedError` with the clock read once. With no fresh milestone,
  the claims are not asked.
- `plan.adopted` maps, in level order, each kept milestone that is in `pre.adopted` to its run id from `pre.adopted`
  (a reread never loses a wait it had), and each newly adopted fresh milestone to its holder's run id.

##### 3.5 Answer

`BoardReread(plan=BoardPreflight(root=pre.root, base_branch=pre.base_branch, max_concurrent=pre.max_concurrent,
levels=levels, milestones=milestones, prefixes=prefixes, bases=bases, levels_payload=[{"level": i, "milestones":
[ids]} per level], adopted=adopted), set_aside={})`.

`levels_payload` is built exactly as `read` builds it.

##### 3.6 Error paths (this card)

Every refusal raises, leaves nothing written, and starts no git but branch lookups. In order:
`BoardError`; `DependencyCycleError`; whatever `branch_prefix_of` raises; `ValueError` of `board_prefixes`;
`ValueError` of `bases_lookups` (a fresh milestone's needed blocker without a prefix); `WorkflowStepError` of a lookup;
`MilestoneBlockersError` (fresh milestones only); `CardShapeError` or `CensusOrderError`; `StoryBlockedError`;
`ClaimedError`. These are the same steps as `read` then `preflight`, minus the input validation. No new test pins
these paths here: A3 turns the per-milestone ones into set-asides and pins them there.

#### 4. Constraints on the code

- `preflight` and `read` keep their behavior, refusal order and texts. A shared private helper is allowed. The
  existing tests of the file must stay green **unchanged** (they pin the refusal order, for example
  `test_the_prefix_function_is_asked_only_for_the_open_milestones_and_their_direct_blocker_roots`).
- `_adopted` may be changed to take `(milestones, prefixes)` instead of `pre`; `preflight` then calls it with
  `(pre.milestones, pre.prefixes)`. The adoption tests of the file stay green unchanged.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (repo `CLAUDE.md`, plan l28).
- No new file. About 220 lines of code and tests (plan l71); at most 300 (plan l23).
- No change to the constructor, to `unlit/bootstrap/`, or to `wired.py`.
- **Carry rule:** no existing test pins a contract this card changes, so no existing test is edited.

#### 5. Tests

All seven go in `tests/modules/runs/application/services/test_board_preflight_service.py`. Tier: **application
service** (the `tests/modules/runs/application/` tier). Why: `reread` is a method of an application service that reads
the board, the run store and git through its ports. This tier runs that real code wired by `bootstrap/` through
`wired(...)`, with only the edges faked (plan l29-30). The file already holds `preflight` and `read`'s tests and the
helpers they share. Each test follows the file's style: one plain pytest function per case.

Add one helper next to `preflight` and `read`:

```python
def reread(w: Wired, pre: BoardPreflight, started: Collection[str] = (), **overrides: object) -> BoardReread:
    kwargs = {"branch_prefix_of": a_board_prefix, **overrides}
    return w.board_preflights().reread(pre, started=started, **kwargs)
```

Board changes use `added(w, seeds)` and `marked(w, title, status)` from `tests/modules/runs/application/wired.py`
(import them next to the others); `a_milestone(n, ...)` gives the seeds.

| Test | Given | When | Then |
| --- | --- | --- | --- |
| `test_a_reread_holds_a_milestone_added_since` | `two_independent()`, `pre = preflight(w)`, then `added(w, a_milestone(3, ["Milestone 1"]))` | `reread(w, pre)` | `ids(plan.milestones) == [m1, m2, m3]`; `plan.levels_payload == [{"level": 0, "milestones": [m1, m2]}, {"level": 1, "milestones": [m3]}]`; `plan.bases[m3] == integrate(w, 1)`; `plan.prefixes[m3] == a_board_prefix` of it; `set_aside == {}` |
| `test_a_reread_drops_a_milestone_canceled_since` | `two_independent()`, `pre = preflight(w)`, `marked(w, "Milestone 2", "canceled")` | `reread(w, pre)` | `m2` is not in `ids(plan.milestones)`, not in `plan.prefixes`, not in `plan.bases`, not in any `levels_payload` entry; `m1` is still there; `set_aside == {}` |
| `test_a_reread_moves_a_dependent_to_the_base_branch_once_its_blocker_is_merged` | `a_chain()`, `pre = preflight(w)` with `pre.bases[m2] == integrate(w, 1)`; `marked(w, "Milestone 1", "merged")` | `reread(w, pre)` | `plan.bases == {m2: "main"}`; `ids(plan.milestones) == [m2]` |
| `test_a_started_milestone_keeps_its_prefix_and_base_after_a_title_edit` | `a_chain()`, `pre = preflight(w)`. The title edit is played by a second prefix function: it gives `"edited"` for `m2` and `a_board_prefix` for any other card, and records each card it is asked about | `reread(w, pre, started={m2}, branch_prefix_of=edited)` | `plan.prefixes[m2] == pre.prefixes[m2]`; `plan.bases[m2] == pre.bases[m2] == integrate(w, 1)`; the recorded cards are `[m1]` (never `m2`) |
| `test_a_reread_leaves_a_started_milestone_out_of_the_claim_check` | `two_independent()`, `pre = preflight(w)`, then `held(w, card_claim(m1))` (a foreign live claim on `m1`'s keys) | `reread(w, pre, started={m1})`; and, on the same board, `reread(w, pre)` | the first answers with `ids(plan.milestones) == [m1, m2]`, `plan.adopted == {}`, `set_aside == {}`; the second raises `ClaimedError` naming `OTHER_RUN` |
| `test_a_reread_adopts_a_milestone_whose_own_run_went_live` | `two_independent()`, `pre = preflight(w)` with `pre.adopted == {}`; then `a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1))` (the file's existing helpers) | `reread(w, pre)` | `plan.adopted == {m1: ADOPTED_RUN}`; `set_aside == {}` |
| `test_a_reread_writes_nothing` | `a_board(a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]))` with `branched(w, 1)`, `pre = preflight(w)`, `added(w, a_milestone(3))`; `before, reads = trail(w), w.fakes.clock.reads` | `reread(w, pre)` under `trace_git` (nothing started, so `m2`'s unlanded blocker `m1` is looked up) | `trail(w) == before`; `w.fakes.clock.reads == reads`; `strays() == []`; `traced() == [lookup(integrate(w, 1))]`, so the branch is looked up once; `m3` is in `plan.milestones`, so the roots read is the board as it is now |

The exact `ClaimedError` assertion follows the file's existing claim tests (the holder's `run_id` is `OTHER_RUN`).
Each test reads `m<n>` as `milestone(w, n)`, except a milestone a test adds: `added(w, seeds)` does not update
`w.ids`, so `milestone(w, 3)` raises `KeyError` for it. The test keeps the dict `added` returns
(`new = added(w, a_milestone(3, ...))`) and reads `m3` as `new["Milestone 3"]`; its prefix, in the first test, is
`a_board_prefix` of the card in `plan.milestones` with that id. `test_a_reread_writes_nothing` takes pytest's
`monkeypatch` fixture and calls `trace_git(monkeypatch)` before `reread`.

Run in the implement and review steps only:
`uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`, `uv run ruff check`,
`uv run xarch check --strict`. The verify step runs the full gates: `uv run pytest -q -n 4`, `uv run ruff check`,
`uv run xarch check --strict`.

#### 6. Out of scope

- Setting an unsound milestone aside, and filling `set_aside` (task A3, plan l82-98). That includes the error paths of
  3.6 as set-asides, a fresh prefix that clashes with a kept one, and a foreign claim on a fresh milestone.
- The loop that calls `reread` at each pick, joins, drops and ends (A5, A6, A7), the payload `changes` and the card
  comments (design §3 l63-66).
- The plan diff (A1, already on this branch); `reread` does not import it.
- Moving the milestone waits (A4) and the wiring of the live engine (A8): no change to `bootstrap/`, `wired.py` or
  `BoardRunService`.
- Any change to `preflight` or `read`, or to the logic modules (`board_levels`, `board_prefixes`, `milestone_bases`,
  `board_claims`).
- Changes inside a started milestone (Phase 2, design §8).
- `docs/project/engine-deviations.md`: the adoption deviation is updated by a later task (design §6 l110), not here.

#### 7. Notes for the planner

- One task is enough: the domain type, the method and the seven tests change together and are one reviewable unit
  of about 220 lines.
- Review focus to carry into the plan: (1) a kept milestone that gained a new blocker since must not be asked a
  prefix for it nor raise `MilestoneBlockersError`; (2) a fresh dependent of a kept, still open blocker must stack on
  the kept blocker's `<pre prefix>-integrate`, even after the kept blocker's title changed; (3) a `started` id absent
  from `pre.prefixes` is judged as a fresh milestone; (4) a kept milestone in `pre.adopted` stays in `plan.adopted`;
  (5) `read` and `preflight` keep their exact refusal order. Points (1) and (2) are worth a test each in the same
  task if the line budget allows; (2) can be folded into the title-edit test by adding a fresh `Milestone 3` blocked
  by `Milestone 2` and asserting `plan.bases[m3] == f"{pre.prefixes[m2]}-integrate"`.

---

## Where this plan differs from the spec (say so in the commit body and the report)

The planner ran every step of this plan in the worktree (all 81 tests of the file green, `ruff` and `xarch check
--strict` clean, 289 changed lines) and reverted it. Three points differ from the spec's section 5, each forced by the
code or asked by the spec's section 7:

1. **`test_a_reread_writes_nothing` asserts `w.fakes.clock.reads == reads + STORE_READS`, not `== reads`.** Nothing is
   started in that test, so `m2` and `m3` are fresh and the claim check runs over them (spec 3.4). The real store
   reads the clock once to judge leases on every claim check (`STORE_READS = 1`, the file's constant; the existing
   `test_a_preflight_writes_nothing_and_starts_nothing` asserts the same `reads + STORE_READS`). Spec 3.1 point 5
   ("the clock is read only on a `ClaimedError` path") means the service's own `Clock`; the store's lease judging is
   not the service reading it. The `trail` and the git trace are asserted in a separate, second `assert`, after the
   git trace is read, because `trail(w)` itself runs `git for-each-ref`, which `strays()` would otherwise see.
2. **Four tests beyond the seven**, for the spec's review focus (section 7) points (1), (2), (3), (4):
   `test_a_started_milestone_is_not_judged_for_the_blockers_it_gained`,
   `test_a_fresh_dependent_stacks_on_a_started_milestone_under_its_first_prefix`,
   `test_a_started_id_without_a_first_prefix_is_judged_as_a_fresh_milestone`,
   `test_a_reread_keeps_the_adopted_run_of_a_started_milestone`. Point (2) is its own test rather than folded into the
   title-edit test, so the title-edit test keeps the spec's exact `asked == [m1]`.
3. **One shared test helper beyond `reread`:** `edited(asked, card_id)`, the "second prefix function" of the
   title-edit row, used by four tests.

Point 5 of the review focus (`read` and `preflight` keep their refusal order) is pinned by the 70 existing tests of the
file, which stay unchanged.

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- `preflight` and `read` keep their behavior, refusal order and texts; the existing tests of the file stay green
  **unchanged**.
- No new file. At most 300 changed lines of code and tests (this plan: 289).
- No change to the constructor of `BoardPreflightService`, to `unlit/bootstrap/`, or to
  `tests/modules/runs/application/wired.py`.
- No change to the logic modules (`board_levels`, `board_prefixes`, `milestone_bases`, `board_claims`).
- `reread` does not import the plan diff (`board_plan_diff`).
- Tests write temporary files only through `tempfile` or `tmp_path` (the wired sandbox already does).
- Never loosen a guard, a gate or an existing test.
- Gates for the card: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. In the implement and
  review steps run only `uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`,
  `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. A started milestone that gained new blockers since (two open ones, and a done blocker root with its branch) must
   not raise `MilestoneBlockersError`, must not ask `branch_prefix_of` for the new blocker root and must not look its
   branch up: pinned by `test_a_started_milestone_is_not_judged_for_the_blockers_it_gained`.
2. A fresh milestone blocked by a started, still open milestone whose title changed stacks on
   `<the started milestone's first prefix>-integrate`, not on a branch from the edited title: pinned by
   `test_a_fresh_dependent_stacks_on_a_started_milestone_under_its_first_prefix`.
3. An id in `started` that is not a key of `pre.prefixes` (a milestone added since that the caller wrongly calls
   started) is judged as fresh: asked its prefix, checked, claim-checked: pinned by
   `test_a_started_id_without_a_first_prefix_is_judged_as_a_fresh_milestone`.
4. A started milestone the old plan adopted keeps its run id in `plan.adopted` even though its claims are not asked;
   the same milestone, not started, is judged afresh: pinned by
   `test_a_reread_keeps_the_adopted_run_of_a_started_milestone`.
5. `read` and `preflight` keep their exact refusal order after the shared helper is extracted: pinned by the existing
   tests, among them `test_the_prefix_function_is_asked_only_for_the_open_milestones_and_their_direct_blocker_roots`
   and `test_read_refuses_what_preflight_refuses_before_the_claim_check`, which must pass unchanged.

---

### Task 1: `BoardReread` and `BoardPreflightService.reread`

**Files:**
- Modify: `unlit/modules/runs/domain/preflight.py` (append `BoardReread` after `BoardPreflight`, end of file)
- Modify: `unlit/modules/runs/application/services/board_preflight_service.py` (imports at lines 1-19, class
  docstring at lines 23-26, `preflight`'s body and `_adopted` at lines 77-97, `read`'s tail at lines 132-148, new
  module-level helpers before `_waited_for`)
- Test: `tests/modules/runs/application/services/test_board_preflight_service.py` (imports at lines 1-37, helpers
  after `read` at line 142, eleven tests appended at the end of the file)

**Interfaces:**
- Consumes (all exist already):
  - `board_levels(roots: list[CardNode]) -> list[list[CardNode]]`
  - `prefix_cards(milestones: Sequence[CardNode], roots: Sequence[CardNode] = ()) -> list[CardNode]`
  - `board_prefixes(derived: Sequence[tuple[str, object]]) -> dict[str, str]`
  - `bases_lookups(milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> list[str]`
  - `milestone_bases(milestones, prefixes, local_branches: Collection[str], base_branch: str) -> dict[str, str]`
  - `assert_card_shape(card)`, `assert_no_open_outside_blockers(roots, card, stories, *, waits_for)`
  - `RunsBoard.roots(*, repo_dir: Path) -> list[CardNode]`, `WorkflowSteps.ref_exists(root, ref) -> bool`
  - Tests: `added(w, seeds) -> dict[str, str]`, `marked(w, title, status) -> None`,
    `blocked_into_a_cycle(w, title, blocker) -> None` from `tests/modules/runs/application/wired.py`; the file's own
    `a_board`, `a_milestone`, `two_independent`, `a_chain`, `preflight`, `milestone`, `integrate`, `branched`, `held`,
    `a_live_run`, `own_keys`, `trail`, `trace_git`, `traced`, `strays`, `lookup`, `ids`, `OTHER_RUN`, `ADOPTED_RUN`,
    `STORE_READS`.
- Produces:
  - `BoardReread(plan: BoardPreflight, set_aside: dict[str, str])`, frozen, equal by value, in
    `unlit.modules.runs.domain.preflight`.
  - `BoardPreflightService.reread(self, pre: BoardPreflight, *, branch_prefix_of: Callable[[CardNode], str],
    started: Collection[str]) -> BoardReread`.
  - `BoardPreflightService._adopted(self, milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> dict[str, str]`
    (private; signature changed from `(self, pre)`).

- [ ] **Step 1: Add the test imports**

In `tests/modules/runs/application/services/test_board_preflight_service.py`:

Replace

```python
from collections.abc import Callable, Sequence
```

with

```python
from collections.abc import Callable, Collection, Sequence
```

Replace

```python
    Wired,
    blocked_into_a_cycle,
    events,
    git,
    wired,
)
```

with

```python
    Wired,
    added,
    blocked_into_a_cycle,
    events,
    git,
    marked,
    wired,
)
```

Replace

```python
from unlit.modules.runs.domain.preflight import BoardPreflight
```

with

```python
from unlit.modules.runs.domain.preflight import BoardPreflight, BoardReread
```

- [ ] **Step 2: Add the two test helpers**

In the same file, directly after the existing `read` helper (`def read(w: Wired, **overrides: object) ->
BoardPreflight: ...`) and before `def trail(w: Wired)`, insert:

```python
def reread(w: Wired, pre: BoardPreflight, started: Collection[str] = (), **overrides: object) -> BoardReread:
    kwargs = {"branch_prefix_of": a_board_prefix, **overrides}
    return w.board_preflights().reread(pre, started=started, **kwargs)


def edited(asked: list[str], card_id: str) -> Callable[[CardNode], str]:
    """`a_board_prefix`, except `"edited"` for the card `card_id`, recording in `asked` each card id it is asked about."""

    def prefix_of(card: CardNode) -> str:
        asked.append(card.id)
        return "edited" if card.id == card_id else a_board_prefix(card)

    return prefix_of
```

Keep two blank lines before and after each top-level function.

- [ ] **Step 3: Append the eleven failing tests**

Append to the end of the same file (after
`test_a_milestone_run_holding_a_key_of_another_open_milestone_refuses_the_board`; `ADOPTED_RUN`, `a_live_run` and
`own_keys` are defined above it, so the tests must go at the end):

```python


def test_a_reread_holds_a_milestone_added_since():
    w = two_independent()
    pre = preflight(w)
    new = added(w, a_milestone(3, ["Milestone 1"]))
    m1, m2, m3 = milestone(w, 1), milestone(w, 2), new["Milestone 3"]

    again = reread(w, pre)

    card = next(card for card in again.plan.milestones if card.id == m3)
    assert (
        ids(again.plan.milestones), again.plan.levels_payload, again.plan.bases[m3], again.plan.prefixes[m3],
        again.set_aside,
    ) == (
        [m1, m2, m3], [{"level": 0, "milestones": [m1, m2]}, {"level": 1, "milestones": [m3]}], integrate(w, 1),
        a_board_prefix(card), {},
    )


def test_a_reread_drops_a_milestone_canceled_since():
    w = two_independent()
    pre = preflight(w)
    marked(w, "Milestone 2", "canceled")
    m1, m2 = milestone(w, 1), milestone(w, 2)

    again = reread(w, pre)

    listed = [card_id for entry in again.plan.levels_payload for card_id in entry["milestones"]]
    assert (ids(again.plan.milestones), list(again.plan.prefixes), list(again.plan.bases), listed, again.set_aside) == (
        [m1], [m1], [m1], [m1], {},
    )
    assert m2 in pre.prefixes


def test_a_reread_moves_a_dependent_to_the_base_branch_once_its_blocker_is_merged():
    w = a_chain()
    pre = preflight(w)
    marked(w, "Milestone 1", "merged")
    m2 = milestone(w, 2)

    again = reread(w, pre)

    assert (pre.bases[m2], again.plan.bases, ids(again.plan.milestones)) == (integrate(w, 1), {m2: "main"}, [m2])


def test_a_started_milestone_keeps_its_prefix_and_base_after_a_title_edit():
    w = a_chain()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    asked: list[str] = []

    again = reread(w, pre, started={m2}, branch_prefix_of=edited(asked, m2))

    assert (again.plan.prefixes[m2], again.plan.bases[m2], asked) == (pre.prefixes[m2], integrate(w, 1), [m1])
    assert pre.bases[m2] == integrate(w, 1)


def test_a_fresh_dependent_stacks_on_a_started_milestone_under_its_first_prefix():
    w = a_chain()
    pre = preflight(w)
    m2 = milestone(w, 2)
    m3 = added(w, a_milestone(3, ["Milestone 2"]))["Milestone 3"]
    asked: list[str] = []

    again = reread(w, pre, started={m2}, branch_prefix_of=edited(asked, m2))

    assert (again.plan.bases[m3], again.plan.bases[m2], m2 in asked) == (
        f"{pre.prefixes[m2]}-integrate", pre.bases[m2], False,
    )


def test_a_started_milestone_is_not_judged_for_the_blockers_it_gained(monkeypatch):
    w = a_board(a_milestone(1), a_milestone(2), a_milestone(3), a_milestone(4, status="done"))
    branched(w, 4)
    pre = preflight(w)
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    for blocker in ("Milestone 1", "Milestone 2", "Milestone 4"):
        blocked_into_a_cycle(w, "Milestone 3", blocker)
    asked: list[str] = []
    trace_git(monkeypatch)

    again = reread(w, pre, started={m3}, branch_prefix_of=edited(asked, m3))

    assert (asked, list(again.plan.prefixes), again.plan.bases[m3], again.plan.levels_payload, traced()) == (
        [m1, m2], [m1, m2, m3], "main", [{"level": 0, "milestones": [m1, m2]}, {"level": 1, "milestones": [m3]}], [],
    )
    with pytest.raises(MilestoneBlockersError):
        reread(w, pre)


def test_a_started_id_without_a_first_prefix_is_judged_as_a_fresh_milestone():
    w = two_independent()
    pre = preflight(w)
    m3 = added(w, a_milestone(3))["Milestone 3"]
    asked: list[str] = []

    again = reread(w, pre, started={m3}, branch_prefix_of=edited(asked, m3))

    assert (again.plan.prefixes[m3], m3 in asked) == ("edited", True)


def test_a_reread_leaves_a_started_milestone_out_of_the_claim_check():
    w = two_independent()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    held(w, card_claim(m1))

    again = reread(w, pre, started={m1})

    assert (ids(again.plan.milestones), again.plan.adopted, again.set_aside) == ([m1, m2], {}, {})
    with pytest.raises(ClaimedError) as caught:
        reread(w, pre)
    assert (caught.value.key, caught.value.run_id) == (card_claim(m1), OTHER_RUN)


def test_a_reread_adopts_a_milestone_whose_own_run_went_live():
    w = two_independent()
    pre = preflight(w)
    a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1))

    again = reread(w, pre)

    assert (pre.adopted, again.plan.adopted, again.set_aside) == ({}, {milestone(w, 1): ADOPTED_RUN}, {})


def test_a_reread_keeps_the_adopted_run_of_a_started_milestone():
    w = two_independent()
    m1 = milestone(w, 1)
    pre = replace(preflight(w), adopted={m1: ADOPTED_RUN})

    kept, judged = reread(w, pre, started={m1}), reread(w, pre)

    assert (kept.plan.adopted, judged.plan.adopted) == ({m1: ADOPTED_RUN}, {})


def test_a_reread_writes_nothing(monkeypatch):
    w = a_board(a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]))
    branched(w, 1)
    pre = preflight(w)
    m3 = added(w, a_milestone(3))["Milestone 3"]
    before, reads = trail(w), w.fakes.clock.reads
    trace_git(monkeypatch)

    again = reread(w, pre)

    assert (strays(), traced(), m3 in ids(again.plan.milestones)) == ([], [lookup(integrate(w, 1))], True)
    assert (w.fakes.clock.reads, trail(w)) == (reads + STORE_READS, before)
```

Notes for the engineer (do not put them in the file):
- `added(w, seeds)` does not update `w.ids`, so a milestone a test adds is read from the dict `added` returns, never
  with `milestone(w, 3)` (which raises `KeyError`).
- `blocked_into_a_cycle` re-imports the whole board; it works after `preflight` has run.
- In `test_a_reread_keeps_the_adopted_run_of_a_started_milestone` no run holds `m1`'s keys: the old plan's adoption is
  set with `dataclasses.replace` (already imported), so a non-empty `kept.plan.adopted` can only come from `pre`.
- In `test_a_reread_writes_nothing` the git trace is read before `trail(w)`, because `trail` runs `git for-each-ref`.

- [ ] **Step 4: Run the new tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`
Expected: collection error for the whole file, `ImportError: cannot import name 'BoardReread' from
'unlit.modules.runs.domain.preflight'`.

- [ ] **Step 5: Add `BoardReread`**

Append to the end of `unlit/modules/runs/domain/preflight.py` (after the `adopted` field of `BoardPreflight`), with
two blank lines before it:

```python
@dataclass(frozen=True)
class BoardReread:
    """What a re-read of a running board decided.

    `plan` is the new board plan, as `BoardPreflight` holds one; a milestone the board run has started keeps in it the
    prefix and base it started with. `set_aside` maps each open milestone the board run has not started and that is
    not in `plan.milestones` to `"<error type name>: <message>"`, the refusal that left it out of this round. Equal by
    value.
    """

    plan: BoardPreflight
    set_aside: dict[str, str]
```

- [ ] **Step 6: Run the tests to verify they now fail on the missing method**

Run: `uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`
Expected: the 70 existing tests pass; the 11 new ones FAIL with
`AttributeError: 'BoardPreflightService' object has no attribute 'reread'`.

- [ ] **Step 7: Update the service imports and class docstring**

In `unlit/modules/runs/application/services/board_preflight_service.py`:

Replace

```python
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
```

with

```python
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import replace
from pathlib import Path
from typing import Any
```

Replace

```python
from unlit.modules.runs.domain.preflight import BoardPreflight
```

with

```python
from unlit.modules.runs.domain.preflight import BoardPreflight, BoardReread
```

Replace the last line of the class docstring

```python
    stage without the claim check, for a preview."""
```

with

```python
    stage without the claim check, for a preview. `reread` runs the reads again for a board run that is going; it too
    writes nothing through any port."""
```

- [ ] **Step 8: Extract the shared helpers in `read`**

In `read`, replace

```python
        for card in milestones:
            assert_card_shape(card)
        for card in milestones:
            assert_no_open_outside_blockers(
                all_roots, card, flatten_milestone(card).stories, waits_for=_waited_for(card, milestones),
            )
        return BoardPreflight(
```

with

```python
        _assert_runnable(all_roots, milestones, milestones)
        return BoardPreflight(
```

and replace

```python
            levels_payload=[
                {"level": index, "milestones": [card.id for card in level]} for index, level in enumerate(levels)
            ],
        )
```

with

```python
            levels_payload=_levels_payload(levels),
        )


def _assert_runnable(roots: list[CardNode], judged: list[CardNode], milestones: list[CardNode]) -> None:
    for card in judged:
        assert_card_shape(card)
    for card in judged:
        assert_no_open_outside_blockers(
            roots, card, flatten_milestone(card).stories, waits_for=_waited_for(card, milestones),
        )


def _levels_payload(levels: list[list[CardNode]]) -> list[dict[str, Any]]:
    return [{"level": index, "milestones": [card.id for card in level]} for index, level in enumerate(levels)]


def _unblocked(cards: list[CardNode], kept: Collection[str]) -> list[CardNode]:
    return [card.model_copy(update={"blocked_by": []}) if card.id in kept else card for card in cards]
```

(`_waited_for` stays where it is, after these helpers.) `_assert_runnable` runs every shape check before any
outside-blocker check, exactly as `read` did, so `read`'s refusal order does not change.

- [ ] **Step 9: Change `_adopted` and add `reread`**

Replace

```python
        adopted = self._adopted(pre)
        return replace(pre, adopted=adopted) if adopted else pre

    def _adopted(self, pre: BoardPreflight) -> dict[str, str]:
        adopted: dict[str, str] = {}
        rest = list(pre.milestones)
        while rest:
            holder = self._records.live_claim(board_claims(rest, pre.prefixes), excluding=None)
            if holder is None:
                return adopted
            own = {card.id: milestone_claims(card.id, flatten_milestone(card).stories, pre.prefixes[card.id]) for card in rest}
```

with

```python
        adopted = self._adopted(pre.milestones, pre.prefixes)
        return replace(pre, adopted=adopted) if adopted else pre

    def reread(
        self,
        pre: BoardPreflight,
        *,
        branch_prefix_of: Callable[[CardNode], str],
        started: Collection[str],
    ) -> BoardReread:
        """The board plan of the board run `pre` describes, read again from the board as it is now.

        A kept milestone is an id of `started` that is a key of `pre.prefixes`; every other open milestone is fresh,
        an id of `started` not in `pre.prefixes` having no effect. `root`, `base_branch` and `max_concurrent` are
        `pre`'s, not checked again. The board is read once and its open milestones are the plan's, in level order, as
        `read` gives them: one added since is in, one canceled, archived or closed since is out, kept or not.

        A kept milestone keeps its prefix from `pre.prefixes`, `branch_prefix_of` never being asked for it nor for a
        started blocker root in `pre.prefixes`; it keeps its base from `pre.bases`; it is never judged for its
        blockers, its shape, its stories' outside blockers or its claims, and a blocker it gained since is neither
        asked a prefix nor looked up. It stays a blocker a fresh dependent stacks on, as `<its prefix>-integrate`.
        `branch_prefix_of` is asked once for each other card of `prefix_cards`, in order, every one before any is
        checked. Each fresh milestone is judged as `preflight` judges an open one, with its refusals in its order and
        texts, and a fresh dependent of a `merged` blocker stacks on `base_branch`. The adoption check runs over the
        fresh milestones only, in level order, the claims never asked when none is fresh; `plan.adopted` holds, in
        level order, each kept milestone of `pre.adopted` with its run and each fresh milestone adopted now.

        Every refusal raises, as `preflight` raises it, so `set_aside` is empty. Nothing is written through any port,
        the clock is read only as the claim check reads it, and no git runs but one lookup of each unlanded, not open
        blocker's integrate branch a fresh milestone needs.
        """
        kept = {card_id for card_id in started if card_id in pre.prefixes}
        roots = self._board.roots(repo_dir=pre.root)
        levels = board_levels(roots)
        milestones = [card for level in levels for card in level]
        fresh = [card for card in milestones if card.id not in kept]
        prefixes = board_prefixes([
            (card.id, pre.prefixes[card.id] if card.id in kept else branch_prefix_of(card))
            for card in prefix_cards(_unblocked(milestones, kept), roots)
        ])
        judged = _unblocked(roots, kept)
        lookups = bases_lookups(judged, prefixes)
        local = {branch for branch in lookups if self._steps.ref_exists(pre.root, f"refs/heads/{branch}")}
        bases = milestone_bases(judged, prefixes, local, pre.base_branch)
        bases.update({card_id: pre.bases[card_id] for card_id in bases if card_id in kept and card_id in pre.bases})
        _assert_runnable(roots, fresh, milestones)
        held = {
            **{card_id: run_id for card_id, run_id in pre.adopted.items() if card_id in kept},
            **self._adopted(fresh, prefixes),
        }
        plan = BoardPreflight(
            root=pre.root,
            base_branch=pre.base_branch,
            max_concurrent=pre.max_concurrent,
            levels=levels,
            milestones=milestones,
            prefixes=prefixes,
            bases=bases,
            levels_payload=_levels_payload(levels),
            adopted={card.id: held[card.id] for card in milestones if card.id in held},
        )
        return BoardReread(plan=plan, set_aside={})

    def _adopted(self, milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> dict[str, str]:
        adopted: dict[str, str] = {}
        rest = list(milestones)
        while rest:
            holder = self._records.live_claim(board_claims(rest, prefixes), excluding=None)
            if holder is None:
                return adopted
            own = {card.id: milestone_claims(card.id, flatten_milestone(card).stories, prefixes[card.id]) for card in rest}
```

The rest of `_adopted` (from `index = next(...)` to the final `return adopted`) is unchanged. Why each line holds:
- The list given to `board_prefixes` is built in full before `board_prefixes` checks it, so `branch_prefix_of` is
  asked for every non-kept prefix card before any prefix is checked.
- `prefix_cards(_unblocked(milestones, kept), roots)` lists a blocker root only when a fresh milestone blocks on it;
  the second argument stays the real `roots`, since it only supplies the candidate blocker roots.
- `bases_lookups` and `milestone_bases` get `judged` (the roots with each kept milestone unblocked): a kept milestone
  then has no blockers, so it gets `base_branch` and raises nothing, and the `bases.update(...)` line overwrites that
  with its old base; updating existing keys keeps `milestone_bases`' key order. A kept id that is closed now is not in
  `bases`, so it does not come back.
- `_assert_runnable` judges only `fresh`, but against the real `roots` and all open `milestones` for `_waited_for`.
- `self._adopted([], ...)` returns `{}` without asking the claims, so a board of only kept milestones asks none.

- [ ] **Step 10: Run the file's tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`
Expected: `81 passed`.

- [ ] **Step 11: Run lint and the architecture check**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict; echo "exit $?"`
Expected: `exit 0`.

Run: `git diff --numstat`
Expected: about `167 2` for the test file, `89 17` for the service, `14 0` for `preflight.py` (289 lines; must stay
at or under 300).

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/runs/domain/preflight.py \
        unlit/modules/runs/application/services/board_preflight_service.py \
        tests/modules/runs/application/services/test_board_preflight_service.py
git commit -m "feat(runs): reread runs the board preflight again, started milestones kept

BoardPreflightService.reread reads the board once more for a running board
run and answers a BoardReread. A started milestone keeps its prefix and base,
is never judged for blockers, shape or claims, and keeps its adoption; every
other open milestone is judged as the preflight judges it. A refusal still
raises, so set_aside is empty.

Beyond the spec's table: the writes-nothing test counts the store's one
clock read of the claim check (STORE_READS), and four tests pin the spec's
review focus points 1 to 4."
```

(The workflow adds the `Plan-Hash` trailer and attribution lines itself when it commits; if you commit by hand, keep
whatever trailer the workflow asks for.)

---

## Self-review against the spec

- **2.1 `BoardReread`:** Step 5; frozen dataclass, fields `plan` and `set_aside`, docstring states the contract (each
  key an open, not-started milestone not in `plan.milestones`), no "empty in this card" history.
- **2.2 signature, `Collection` from `collections.abc`, constructor unchanged, class docstring gains `reread`:**
  Steps 7 and 9.
- **3.1 reads:** `root`/`base_branch`/`max_concurrent` from `pre`, not validated (Step 9); board read once
  (`test_a_reread_writes_nothing` shows the added `m3` is read); levels as `read` gives them (added test, canceled
  test); lookups once (`traced() == [lookup(...)]`); claims only for fresh (claim-check test); nothing written
  (writes-nothing test).
- **3.2 prefixes:** kept milestone unblocked for `prefix_cards`; kept and started blocker roots take `pre.prefixes`;
  others asked once in order, all before checking (title-edit test, gained-blockers test, started-without-prefix
  test); `board_prefixes` refusals unchanged.
- **3.3 bases:** `judged` roots, override from `pre.bases`, merged blocker → base branch (merged test), fresh dependent
  on kept → `<kept prefix>-integrate` (fresh-dependent test).
- **3.4 checks then adoption:** `_assert_runnable(roots, fresh, milestones)` in `read`'s order; `_adopted(fresh,
  prefixes)`; kept adoption carried (keeps-adopted test); new adoption (adopts test); kept left out of claims
  (claim-check test).
- **3.5 answer:** `BoardPreflight(...)` built with `_levels_payload(levels)`, the same function `read` now uses.
- **3.6 error paths:** all raise via the same logic calls in the same order; no new test, as the spec says.
- **4 constraints:** `read`/`preflight` unchanged in behavior (70 existing tests unchanged and green in the
  planner's run); `_adopted` takes `(milestones, prefixes)`; no `#` comments; no new file; 289 lines; no change to
  the constructor, `bootstrap/` or `wired.py`; no existing test edited.
- **5 tests:** the seven of the table, with the two forced differences listed under "Where this plan differs", plus
  four for the review focus.
- **6 out of scope:** nothing of A3-A8, no logic module, no deviations doc.
- **Placeholder scan:** no TBD/TODO; every code step shows its code.
- **Type consistency:** `reread(pre, *, branch_prefix_of, started)` and `BoardReread(plan, set_aside)` are the same in
  the tests, the service and the domain; `_adopted(milestones, prefixes)` matches both its callers.
<!-- task-pipeline: validated -->
