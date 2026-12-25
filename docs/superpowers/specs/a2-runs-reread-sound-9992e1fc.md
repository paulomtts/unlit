# A2: runs: `reread` on sound boards, started milestones kept

Card: `9992e1fc` (plan task A2, Milestone 1, Story A "the board loop").
Parent design: `docs/superpowers/specs/2026-12-26-live-board-design.md` on the local branch `docs/live-board-spec`
(read with `git show docs/live-board-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-26-live-board.md`,
same branch, task A2 at lines 67-80. Below, "design §N lN" is a section and line of the parent design and "plan lN"
a line of the parent plan.

## 1. Goal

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

## 2. Interface

### 2.1 `BoardReread` (in `unlit/modules/runs/domain/preflight.py`)

A frozen dataclass, equal by value, next to `BoardPreflight`:

- `plan: BoardPreflight`: the new board plan.
- `set_aside: dict[str, str]`: milestone id to `"<error type name>: <message>"` for each milestone left out of this
  round. **In this card it is always `{}`.** A3 fills it. The docstring states what the field means; it does not say
  "empty in this card" as history. It says what a caller can rely on: each key is an open, not-started milestone that
  is not in `plan.milestones`.

### 2.2 `BoardPreflightService.reread`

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

## 3. Behavior

Terms:
- **kept**: an id of `started` that is a key of `pre.prefixes`. Only a kept id is treated as started. An id of
  `started` that is not on the board, or not in `pre.prefixes`, has no effect: such a milestone, if open, is judged as
  any not-started milestone.
- **fresh**: an open milestone that is not kept.

### 3.1 What it reads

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

### 3.2 Prefixes

- The prefix cards are the `prefix_cards` of the milestones, where a kept milestone is given **without its
  `blocked_by`** (a copy, `card.model_copy(update={"blocked_by": []})`). So a blocker root is listed only when a fresh
  milestone blocks on it.
- A card whose id is kept, or is in `started` and in `pre.prefixes` (a started blocker root that has since closed),
  takes its prefix from `pre.prefixes`. `branch_prefix_of` is **not asked** for it.
- Every other prefix card is asked `branch_prefix_of` once, in `prefix_cards` order, all before any is checked.
- `board_prefixes` then checks the pairs. A missing, blank or shared prefix is its `ValueError`. A fresh milestone
  whose new prefix equals a kept milestone's prefix raises (A3 turns this into a set-aside).
- `plan.prefixes` is in `prefix_cards` order.

### 3.3 Bases

- `bases_lookups` and `milestone_bases` get the board's roots with each kept milestone replaced by its copy without
  `blocked_by`. So a kept milestone is never judged for blockers: it raises no `MilestoneBlockersError` and needs no
  prefix for a blocker it gained. It is still there as a candidate for a fresh dependent that stacks on it
  (`<kept prefix>-integrate`).
- After that, `bases[id] = pre.bases[id]` for every kept id that is in `pre.bases`. The key order stays the order
  `milestone_bases` gives.
- A fresh dependent whose blocker is now `merged` stacks on `base_branch` (`milestone_bases` ignores a landed blocker;
  design §3 l42). Its blocker's prefix is then not needed.

### 3.4 Checks, then adoption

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

### 3.5 Answer

`BoardReread(plan=BoardPreflight(root=pre.root, base_branch=pre.base_branch, max_concurrent=pre.max_concurrent,
levels=levels, milestones=milestones, prefixes=prefixes, bases=bases, levels_payload=[{"level": i, "milestones":
[ids]} per level], adopted=adopted), set_aside={})`.

`levels_payload` is built exactly as `read` builds it.

### 3.6 Error paths (this card)

Every refusal raises, leaves nothing written, and starts no git but branch lookups. In order:
`BoardError`; `DependencyCycleError`; whatever `branch_prefix_of` raises; `ValueError` of `board_prefixes`;
`ValueError` of `bases_lookups` (a fresh milestone's needed blocker without a prefix); `WorkflowStepError` of a lookup;
`MilestoneBlockersError` (fresh milestones only); `CardShapeError` or `CensusOrderError`; `StoryBlockedError`;
`ClaimedError`. These are the same steps as `read` then `preflight`, minus the input validation. No new test pins
these paths here: A3 turns the per-milestone ones into set-asides and pins them there.

## 4. Constraints on the code

- `preflight` and `read` keep their behavior, refusal order and texts. A shared private helper is allowed. The
  existing tests of the file must stay green **unchanged** (they pin the refusal order, for example
  `test_the_prefix_function_is_asked_only_for_the_open_milestones_and_their_direct_blocker_roots`).
- `_adopted` may be changed to take `(milestones, prefixes)` instead of `pre`; `preflight` then calls it with
  `(pre.milestones, pre.prefixes)`. The adoption tests of the file stay green unchanged.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (repo `CLAUDE.md`, plan l28).
- No new file. About 220 lines of code and tests (plan l71); at most 300 (plan l23).
- No change to the constructor, to `unlit/bootstrap/`, or to `wired.py`.
- **Carry rule:** no existing test pins a contract this card changes, so no existing test is edited.

## 5. Tests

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

## 6. Out of scope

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

## 7. Notes for the planner

- One task is enough: the domain type, the method and the seven tests change together and are one reviewable unit
  of about 220 lines.
- Review focus to carry into the plan: (1) a kept milestone that gained a new blocker since must not be asked a
  prefix for it nor raise `MilestoneBlockersError`; (2) a fresh dependent of a kept, still open blocker must stack on
  the kept blocker's `<pre prefix>-integrate`, even after the kept blocker's title changed; (3) a `started` id absent
  from `pre.prefixes` is judged as a fresh milestone; (4) a kept milestone in `pre.adopted` stays in `plan.adopted`;
  (5) `read` and `preflight` keep their exact refusal order. Points (1) and (2) are worth a test each in the same
  task if the line budget allows; (2) can be folded into the title-edit test by adding a fresh `Milestone 3` blocked
  by `Milestone 2` and asserting `plan.bases[m3] == f"{pre.prefixes[m2]}-integrate"`.
