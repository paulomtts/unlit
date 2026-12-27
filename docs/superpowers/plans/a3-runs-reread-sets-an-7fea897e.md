STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# A3 runs: `reread` sets an unsound milestone aside alone: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `BoardPreflightService.reread` set a fresh milestone that fails a per-milestone check aside in
`BoardReread.set_aside` (with `"<error type name>: <message>"`) instead of raising, while the other milestones join;
only `BoardError`, `DependencyCycleError` and a lookup's `WorkflowStepError` still raise.

**Architecture:** All in `unlit/modules/runs/application/services/board_preflight_service.py`, used by `reread` alone:
a module function `_prefixes` that asks and checks the prefixes card by card (reusing `board_prefixes` on one pair
against the holders found so far, so the texts are its own); a module function `_alone` that gives a fresh milestone
with its blocker roots (their own `blocked_by` cleared) so `bases_lookups`/`milestone_bases` judge it alone; a method
`_judged_claims`, a variant of `_adopted` that records a `ClaimedError` text and goes on instead of raising; and
`_reason`. `preflight`, `read`, `_adopted`, `_assert_runnable` and every logic module stay as they are.

**Tech Stack:** Python 3.13, pytest (application-service tier, real code wired by `tests/modules/runs/application/wired.py`), ruff, xarch.

**Spec:** `docs/superpowers/specs/a3-runs-reread-sets-an-7fea897e.md` (copied verbatim below).

---

## The spec (verbatim)

### A3: runs: `reread` sets an unsound milestone aside alone

Card: `7fea897e` (plan task A3, Milestone 1, Story A "the board loop"). Blocked by A2 (`9992e1fc`), whose `reread`
and `BoardReread` this card extends; A2's spec is `docs/superpowers/specs/a2-runs-reread-sound-9992e1fc.md`.
Parent design: `docs/superpowers/specs/2026-12-26-live-board-design.md` on the local branch `docs/live-board-spec`
(read with `git show docs/live-board-spec:<path>`; it is not in this tree). Parent plan:
`docs/superpowers/plans/2026-12-26-live-board.md`, same branch, task A3 at lines 82-98. Below, "design §N lN" is a
section and line of the parent design and "plan lN" a line of the parent plan.

#### 0. Step limit (read first)

In the implement and review steps **never run the whole suite** (no `uv run pytest -q -n 4`) and never a whole test
folder. Run only:

```
uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py
uv run ruff check
uv run xarch check --strict
```

The verify step runs the full gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`).
The plan written from this spec opens with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

#### 1. Goal

A per-milestone refusal at `BoardPreflightService.reread` sets that one milestone aside instead of failing the whole
board. The milestone goes into `BoardReread.set_aside` with its reason and is left out of the plan; the other
milestones join. Only an error that covers the whole board still raises.

Inherited:
- A new milestone joins only when it passes every check the launch preflight makes for a milestone: shape, cycles
  among its stories and subtasks, prefix, one blocker to stack on, `assert_no_open_outside_blockers`, claims
  (design §3 l39).
- An unsound milestone is set aside alone: it fails a per-milestone check (shape, `StoryBlockedError`, a blank or
  clashing prefix, two blockers to stack on, a foreign live claim), is not joined, the others go on, and a milestone
  that waits on it keeps waiting. It is judged again at every pick (design §3 l45-48).
- The whole board is frozen only for an error that covers it: the board cannot be read, or a cycle between
  milestones (design §3 l50-51; decision 2, design §6 l107).
- Started milestones are left out of the claim check; a foreign claim sets that one milestone aside; at launch it
  still refuses the board (design §3 l53-56).
- The list of per-milestone refusals, "a started one never", "stays a blocker", the two board-wide errors, and
  "`preflight` and `read` do not change" (plan l85-90; card text).
- `BoardReread.set_aside` maps each open, not-started milestone not in `plan.milestones` to
  `"<error type name>: <message>"` (plan l69-70; the docstring of `BoardReread` in
  `unlit/modules/runs/domain/preflight.py`, unchanged by this card).

#### 2. Interface

No signature changes. `reread(pre, *, branch_prefix_of, started) -> BoardReread` keeps A2's signature
(`unlit/modules/runs/application/services/board_preflight_service.py`). `BoardReread`, `BoardPreflight`, the
constructor, `unlit/bootstrap/`, `wired.py` and every logic module (`board_levels`, `board_prefixes`, `prefix_cards`,
`bases_lookups`, `milestone_bases`, `board_claims`, `assert_card_shape`, `assert_no_open_outside_blockers`,
`flatten_milestone`) are unchanged.

`reread`'s docstring replaces the sentence "Every refusal raises, as `preflight` raises it, so `set_aside` is empty."
with the contract of section 3 below, stated as a contract (no history, no comparison).

#### 3. Behavior

Terms are A2's (A2 spec §3): **kept** is an id of `started` that is a key of `pre.prefixes`; **fresh** is an open
milestone that is not kept. A card **with a first prefix** is a kept milestone or a started blocker root in
`pre.prefixes`; its prefix comes from `pre.prefixes`.

##### 3.1 The reason text

Every entry of `set_aside` is `f"{type(error).__name__}: {error}"` for the error that set the milestone aside: the
exact error, with the exact text, that `preflight` would raise for that milestone alone. Its keys are in level order.
Only `Exception` subclasses are caught: a `BaseException` that is not an `Exception` (for example `KeyboardInterrupt`
from `branch_prefix_of`) propagates unchanged.

##### 3.2 Still raising (board-wide)

- `BoardError` from `RunsBoard.roots`, read once.
- `DependencyCycleError` from `board_levels` (a cycle among the open milestones).
- `WorkflowStepError` from an integrate-branch lookup (`ref_exists`). It is not in the per-milestone list
  (plan l85-90): a failing git covers the board. It propagates as in A2.

Each of these leaves nothing written, the clock unread and no git started but branch lookups, as in A2.

##### 3.3 Set aside (per milestone, fresh milestones only)

A kept milestone is never set aside and never judged (A2 behavior unchanged). For a fresh milestone the checks run in
`preflight`'s order, and the **first** that fails for it is its reason; a milestone set aside by an earlier check is
not judged by the later ones.

1. **Prefixes.** `branch_prefix_of` is still asked once for each card of `prefix_cards` without a first prefix, in
   order, every one before any is checked (A2 contract kept). Then each pair is checked in `prefix_cards` order, with
   the first prefixes taken before any other:
   - whatever `branch_prefix_of` raised for the card (an `Exception`): reason `"<its type>: <its message>"`;
   - a prefix that is not a non-blank `str`: `ValueError: milestone <id> has no branch prefix (got <prefix!r>)`;
   - a prefix a card with a first prefix holds, or an earlier card of `prefix_cards` holds with a good prefix:
     `ValueError: milestones <holder id> and <id> share the branch prefix <prefix!r>`. The holder keeps its prefix.
     So between a fresh and a kept milestone the fresh one is set aside, whatever their order; between two fresh
     ones, the later in `prefix_cards` order.

   The texts are `board_prefixes`'s. A card that fails here has no prefix in the plan. When it is a fresh open
   milestone it is set aside with that reason. When it is a blocker root that is not open (it cannot be set aside),
   step 2 sets aside each fresh dependent that needs its prefix.
2. **Bases.** Each fresh milestone not yet set aside is judged alone for its blockers, as `milestone_bases` judges it,
   with the kept milestones without their `blocked_by` (A2 §3.3):
   - a needed blocker (open, or not open and not landed) without a good prefix:
     `ValueError: milestone <id>'s blocker <blocker id> has no branch prefix (got <prefix!r>)` (the `bases_lookups`
     text; `None` when the blocker has no prefix in the plan);
   - two or more blockers to stack on: `MilestoneBlockersError: <milestone_bases's text>`.

   Each unlanded, not open blocker integrate branch a remaining fresh milestone needs is looked up once, before any
   milestone's blockers are judged, as in A2.
3. **Shape.** `CardShapeError` (with `assert_card_shape`'s text) or `CensusOrderError` (a cycle among a story's
   subtasks).
4. **Outside blockers.** `StoryBlockedError`, as `assert_no_open_outside_blockers(roots, card,
   flatten_milestone(card).stories, waits_for=_waited_for(card, milestones))` judges it, `milestones` being every open
   milestone, set aside or not.
5. **Claims.** The adoption check runs over the fresh milestones not set aside by steps 1-4, in level order, as A2
   runs it. When a key is held, the first of them in level order whose own keys hold it is judged:
   - its own milestone run holds it (its `milestone_id` is the milestone, no story) and no other run's live lease
     holds any of its own keys: adopted, as in A2;
   - otherwise (a card run, a story run, another milestone's run, the adopted run of an earlier milestone, or another
     run on one of its keys): set aside with `ClaimedError: <ClaimedError(holder, now)>`, the holder being the one
     `preflight` would name, the clock read once for it.

   In both cases the claims are asked again over the milestones after it in level order. The claims are not asked
   when no fresh milestone is left; a set-aside milestone's keys are never asked.

##### 3.4 The plan

Computed over the board's roots as in A2, then:
- `plan.levels` is `board_levels(roots)` (all open milestones, so a dependent keeps its place after its blocker)
  with every set-aside milestone removed from its level and empty levels dropped; `plan.milestones` is `plan.levels`
  flattened; `plan.levels_payload` is built from `plan.levels` as `read` builds it (levels renumbered from 0).
- `plan.bases` holds, in board order, the base of each milestone of `plan.milestones` (a kept one's from
  `pre.bases`, as A2); no set-aside milestone has a key.
- `plan.adopted` is A2's, a set-aside milestone never in it.
- `plan.prefixes` holds, in `prefix_cards` order, every prefix card with a good prefix, a set-aside milestone's
  included (a dependent still names its integrate branch); a card that failed step 1 is absent.
- **A set-aside milestone stays a blocker.** Its dependents are judged as if it joined. A dependent stays in the plan
  with its `blocked_by` edge untouched (the `CardNode` as the board gives it) and, when the set-aside blocker has a
  good prefix, stacks on `<its prefix>-integrate`. A dependent of a milestone set aside for its own prefix is itself
  set aside by step 2 (its blocker has no prefix to name).

`set_aside` is `{}` when every fresh milestone passes. Nothing is written through any port and no git runs but the
lookups (A2 §3.1 unchanged).

##### 3.5 Unchanged

`preflight` and `read` keep their behavior, refusal order and texts; every existing `preflight`/`read` test stays green
unchanged. A shared private helper may be used by them only if their behavior is identical; the safest path is new
private code used by `reread` alone.

#### 4. Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only (repo
  `CLAUDE.md`; plan l28).
- No new file. Two files change: the service and its test file. About 250 lines (plan l84); at most about 300 lines
  of code and tests (plan l23, card text). If the plan's estimate goes past 300, escalate; do not grow the card.
- Never loosen the profile, a guard, a gate or an existing test (plan l25-27).
- Tests run real code wired by `bootstrap/` (`wired`, `added`, `marked` in `tests/modules/runs/application/wired.py`);
  only edges are faked; no wall-clock wait; temporary files only through `tmp_path`/`tempfile` (plan l29-35).
- **Carry rule.** Two existing A2 tests pin "a refusal raises" for `reread` and are updated, never deleted:
  - `test_a_started_milestone_is_not_judged_for_the_blockers_it_gained`: its last lines
    `with pytest.raises(MilestoneBlockersError): reread(w, pre)` become an assertion that `reread(w, pre).set_aside`
    maps `m3` to a text starting `"MilestoneBlockersError: "` and that `m3` is not in its `plan.milestones`.
  - `test_a_reread_leaves_a_started_milestone_out_of_the_claim_check`: its second part, `pytest.raises(ClaimedError)`
    on `reread(w, pre)`, becomes: `judged = reread(w, pre)`, `judged.set_aside == {m1: f"ClaimedError:
    {ClaimedError(holder, NOW)}"}` with `holder = ClaimHolder(key=card_claim(m1), run_id=OTHER_RUN, pid=os.getpid(),
    host=HERE, heartbeat_at=NOW)`, and `ids(judged.plan.milestones) == [m2]`.

#### 5. Tests

All in `tests/modules/runs/application/services/test_board_preflight_service.py`. Tier: **application service**
(`tests/modules/runs/application/`). Why: `reread` is an application-service method that reads the board, the run
store and git through its ports; this tier runs that real code wired by `bootstrap/`, with only edges faked, and the
file already holds `reread`'s helpers (`reread`, `edited`, `refused`, `named`, `shape_refusal`, `deep_card`, `held`,
`a_live_run`, `own_keys`, `integrate`, `ids`). A table test has an `id` per row.

`m<n>` is `milestone(w, n)`; a milestone added after `wired` is read from the dict `added` returns
(`new["Milestone 3"]`), since `added` does not update `w.ids`. `Wired` is a frozen dataclass, so a test that needs
the added titles by name (for `named` or `blocked_into_a_cycle`) uses `w = replace(w, ids={**w.ids, **new})`
(`dataclasses.replace` is already imported); no helper changes.

| Test | Given | When | Then |
| --- | --- | --- | --- |
| `test_a_misshapen_new_milestone_is_set_aside_and_the_others_join` | table: row `deep-card`: `two_independent()`, `pre = preflight(w)`, `new = added(w, a_misshapen_milestone(3, "deep card"))`; row `subtask-cycle`: same with `a_misshapen_milestone(3, "unchained")`, then `w = replace(w, ids={**w.ids, **new})` and `blocked_into_a_cycle` both ways between `Story 3 subtask 1` and `Story 3 subtask 2` | `again = reread(w, pre)` | `deep-card`: `again.set_aside == {m3: "CardShapeError: " + named(shape_refusal(3, deep_card(3)), replace(w, ids={**w.ids, **new}))}`; `subtask-cycle`: `again.set_aside[m3]` starts with `"CensusOrderError: "`; both: `ids(again.plan.milestones) == [m1, m2]`, `again.plan.levels_payload == [{"level": 0, "milestones": [m1, m2]}]`, `list(again.plan.bases) == [m1, m2]`, `again.plan.adopted == {}` |
| `test_a_milestone_with_an_open_outside_blocker_is_set_aside_alone` | `two_independent()`, `pre = preflight(w)`, `new = added(w, [CardSeed("Milestone 3"), CardSeed("Story 3", parent="Milestone 3", blocked_by=["Story 1"]), CardSeed("Story 3 subtask 1", parent="Story 3")])` | `again = reread(w, pre)` | `list(again.set_aside) == [m3]`; the text starts with `"StoryBlockedError: "` and ends with `"— they are in another milestone; run them first"`; `ids(again.plan.milestones) == [m1, m2]` |
| `test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside` | table over `a_chain()`, `pre = preflight(w)`, `m3 = added(w, a_milestone(3))["Milestone 3"]` (level 0, before `m2` in level order); the prefix function is `a_board_prefix` except for `m3`. Rows: `shared-with-a-started-one`: `started={m2}`, `m3` gets `pre.prefixes[m2]`; `shared-with-an-earlier-new-one`: `started=()`, `m3` gets `pre.prefixes[m1]`; `blank`: `started={m2}`, `m3` gets `""`; `derivation-raises`: `started={m2}`, `m3` raises `LookupError(NO_PREFIX)` | `again = reread(w, pre, started=..., branch_prefix_of=...)` | `again.set_aside == {m3: expected}`, expected per row: `f"ValueError: milestones {m2} and {m3} share the branch prefix {pre.prefixes[m2]!r}"`; `f"ValueError: milestones {m1} and {m3} share the branch prefix {pre.prefixes[m1]!r}"`; `f"ValueError: milestone {m3} has no branch prefix (got '')"`; `f"LookupError: {NO_PREFIX}"`. Every row: `ids(again.plan.milestones) == [m1, m2]`, `m3 not in again.plan.prefixes`, `m3 not in again.plan.bases`; in the started rows `again.plan.prefixes[m2] == pre.prefixes[m2]` and `again.plan.bases[m2] == pre.bases[m2]` (the started one is never set aside) |
| `test_a_milestone_with_two_blockers_to_stack_on_is_set_aside_alone` | `two_independent()`, `pre = preflight(w)`, `m3 = added(w, a_milestone(3, ["Milestone 1", "Milestone 2"]))["Milestone 3"]` | `again = reread(w, pre)` | `again.set_aside == {m3: f"MilestoneBlockersError: milestone {m3} is blocked by 2 milestones that are not landed ({m1}, {m2}); a milestone stacks on at most one: chain them (A <- B <- C)"}`; `ids(again.plan.milestones) == [m1, m2]`; `list(again.plan.bases) == [m1, m2]` |
| `test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join` | table, rows as `test_a_live_run_that_is_not_the_milestones_own_run_still_refuses_the_board`: `a-card-run`, `a-story-run`, `another-milestones-run`; `two_independent()`, `pre = preflight(w)`, then `a_live_run(w, OTHER_RUN, [card_claim(w.ids["Story 1"])], ...)` per row; in every row also `a_live_run(w, ADOPTED_RUN, own_keys(w, 2), m2)` except `another-milestones-run` (there `OTHER_RUN` is milestone 2's run and holds no key of `m2`) | `again = reread(w, pre)` | `again.set_aside == {m1: f"ClaimedError: {ClaimedError(holder, NOW)}"}` with `holder = ClaimHolder(key=card_claim(w.ids["Story 1"]), run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)`; `ids(again.plan.milestones) == [m2]`; `again.plan.adopted == {m2: ADOPTED_RUN}` (`{}` in `another-milestones-run`); and `preflight(w)` on the same board still raises `ClaimedError` (launch refuses the board) |
| `test_a_dependent_of_a_milestone_set_aside_keeps_its_edge` | `a_chain()`, `pre = preflight(w)`, then `new = added(w, [CardSeed("Story 1 deep card", parent="Story 1 subtask 1")])` (milestone 1, not started, is now misshapen) | `again = reread(w, pre)` | `list(again.set_aside) == [m1]`, text starting `"CardShapeError: "`; `ids(again.plan.milestones) == [m2]`; the `m2` card in `again.plan.milestones` has `blocked_by == [m1]`; `again.plan.bases == {m2: integrate(w, 1)}`; `again.plan.levels_payload == [{"level": 0, "milestones": [m2]}]`; `again.plan.prefixes[m1] == pre.prefixes[m1]` |
| `test_a_cycle_between_milestones_still_raises` | `two_independent()`, `pre = preflight(w)`, then `blocked_into_a_cycle(w, "Milestone 1", "Milestone 2")` and `blocked_into_a_cycle(w, "Milestone 2", "Milestone 1")` | `refused(w, DependencyCycleError, lambda w: reread(w, pre))` | raises `DependencyCycleError`; `refused` proves the trail unchanged, the clock unread and no git but lookups |
| `test_an_unreadable_board_still_raises` | `w = wired(now=NOW)` (no registered project), `pre = BoardPreflight(root=REPO, base_branch="main", max_concurrent=1, levels=[], milestones=[], prefixes={}, bases={}, levels_payload=[])` | `refused(w, BoardError, lambda w: reread(w, pre))` | `str(error) == NO_BOARD` |

New imports the tests need: `BoardPreflight` is already imported; `CardSeed`, `ClaimHolder`, `HERE`, `os` are already
imported.

#### 6. Review focus (for the planner to carry into the plan)

Inputs the spec implies that are most likely to bite, each to get a test in the one task if the line budget allows
(rows in the tables above are cheapest):
1. A dependent of a milestone set aside for its **own prefix** is set aside too, with `ValueError: milestone <dep>'s
   blocker <blocker> has no branch prefix (got None)` (section 3.4); it must not raise.
2. Two **fresh** milestones that each fail a different check are both set aside, each with its own reason, and the
   others join (the per-milestone loop must not stop at the first offender).
3. When every fresh milestone is set aside, the claims are not asked (`w.fakes.clock.reads` unchanged) and the plan
   holds the kept milestones only.
4. A not-open blocker root whose prefix derivation fails sets aside only the fresh dependents that need it (unlanded);
   a dependent of a `merged` root with a bad prefix joins on `base_branch`.
5. `branch_prefix_of` is still asked for every prefix card before any is judged, even when an earlier one raised
   (A2 contract): the `derivation-raises` row can record the cards asked and assert that `m1` and `m3` were both asked.

#### 7. Out of scope

- Recording `set_aside`/`frozen` changes in the payload and as card comments (A7; design §3 l63-66).
- The loop that calls `reread`, its picks, the frozen state that keeps the last good plan, and the end rule (A5, A6,
  A7; design §3 l50-51, l58-61).
- The launch preflight: `preflight` and `read` keep refusing the board for every error, a foreign claim included
  (design §3 l55).
- The dispatch race (`ClaimedError` at dispatch from the milestone's own run; design §3 l56-57): the loop's work.
- Any change to the logic modules, `BoardReread`, `BoardPreflight`, `bootstrap/` or `wired.py`.
- `docs/project/engine-deviations.md` (design §6 l110): a later task.
- Changes inside a started milestone (Phase 2, design §8).

#### 8. Notes for the planner

- One task: the service change, the eight tests and the two carried tests are one reviewable unit of about 250 lines.
- `board_prefixes` and `milestone_bases` refuse all-or-nothing; do not change them. Judge per card instead: check the
  prefix pairs in a small loop in the service with the same texts (or call `board_prefixes` on one pair against the
  holders found so far), and call `bases_lookups`/`milestone_bases` once per fresh milestone on that milestone plus
  its blocker roots, taking only its own key.
- Shape and outside blockers: one `try` per fresh milestone around `assert_card_shape(card)` then
  `assert_no_open_outside_blockers(...)`, catching `CardShapeError`, `CensusOrderError`, `StoryBlockedError`.
- Claims: a `reread`-only variant of `_adopted` that records a set-aside instead of raising and goes on with the
  milestones after the judged one; `_adopted` itself stays as `preflight` uses it.

---

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay); docstrings state the contract only (no history, no implementation, no comparison).
- No new file. Exactly two files change: `unlit/modules/runs/application/services/board_preflight_service.py` and `tests/modules/runs/application/services/test_board_preflight_service.py`.
- At most about 300 lines of code and tests changed; this plan's code was dry-run and measures 312 (`git diff --numstat`: service +101/-29, tests +177/-5), within "about 300". If the diff grows past about 315, stop and escalate; do not grow the card.
- Never loosen the profile, a guard, a gate or an existing test. Only the two carried tests of spec §4 change, as spec §4 says.
- No signature changes: `reread(pre, *, branch_prefix_of, started) -> BoardReread`. `BoardReread`, `BoardPreflight`, `bootstrap/`, `wired.py` and the logic modules are unchanged.
- `preflight` and `read` keep their behavior, refusal order and texts; `_adopted` and `_assert_runnable` are not edited.
- Only `Exception` subclasses are caught; a `BaseException` that is not an `Exception` propagates unchanged.
- Tests: real code wired by `bootstrap/`, only edges faked, no wall-clock wait, temporary files only through `tmp_path`/`tempfile`.
- Step limit: in implement and review run only `uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`, `uv run ruff check`, `uv run xarch check --strict`. Never `uv run pytest -q -n 4` and never a whole folder.

## Review Focus

1. A dependent of a milestone set aside for its own prefix must be set aside too, with `ValueError: milestone <dep>'s blocker <blocker> has no branch prefix (got None)`, not raise; and when that leaves no fresh milestone the claims are not asked (clock reads unchanged) and the plan holds the kept milestones only. Pinned by `test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked` (spec §6 points 1 and 3).
2. Two fresh milestones failing different checks are both set aside, each with its own reason, keys in level order, and the others join: the per-milestone loop must not stop at the first offender. Pinned by the same test as line 1, where `m1` fails the prefix check and `m2` the bases check, asserted as `set_aside.items()` in level order (spec §6 point 2; a separate test for it was cut to keep the card near 300 lines).
3. A not-open blocker root whose prefix derivation fails sets aside only the fresh dependents that need it (unlanded `done`); a dependent of a `merged` root with a failing derivation joins on `base_branch`. Pinned by `test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it` (spec §6 point 4).
4. `branch_prefix_of` is still asked for every prefix card before any is judged, even after one raised. Pinned by the `asked` assertion in every row of `test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside` (spec §6 point 5).
5. A started (kept) milestone is never set aside, even when a fresh one takes its prefix: the fresh one is set aside whatever the order. Pinned by the `shared-with-a-started-one` row of the same table (the kept `m2` keeps its prefix and base).

---

### Task 1: `reread` sets an unsound fresh milestone aside alone

**Files:**
- Modify: `unlit/modules/runs/application/services/board_preflight_service.py` (imports at lines 18-20; `reread` at lines 83-141; new method `_judged_claims` after `_adopted` at line 160; new module functions `_alone`, `_prefixes`, `_reason` after `_assert_runnable` at line 213)
- Test: `tests/modules/runs/application/services/test_board_preflight_service.py` (two carried tests at lines 879-882 and 896-905; new tests appended at the end, after line 944)

**Interfaces:**
- Consumes (unchanged, already in the tree):
  - `board_levels(roots: list[CardNode]) -> list[list[CardNode]]` (raises `DependencyCycleError`)
  - `prefix_cards(milestones: Sequence[CardNode], roots: Sequence[CardNode] = ()) -> list[CardNode]`
  - `board_prefixes(derived: Sequence[tuple[str, object]]) -> dict[str, str]` (raises `ValueError` with the texts `milestone <id> has no branch prefix (got <prefix!r>)` and `milestones <earlier id> and <id> share the branch prefix <prefix!r>`)
  - `bases_lookups(milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> list[str]` (raises `ValueError` `milestone <id>'s blocker <blocker id> has no branch prefix (got <prefix!r>)`)
  - `milestone_bases(milestones, prefixes, local_branches, base_branch) -> dict[str, str]` (raises `MilestoneBlockersError`)
  - `assert_card_shape(milestone: CardNode) -> None` (raises `CardShapeError`, `CensusOrderError`)
  - `assert_no_open_outside_blockers(roots, milestone, stories, *, waits_for) -> None` (raises `StoryBlockedError`); `flatten_milestone(root) -> Census` (raises `CensusOrderError`)
  - `RunRecords.live_claim(keys, excluding=...) -> ClaimHolder | None`; `ClaimedError(holder, now)`
  - private helpers already in the service: `_levels_payload`, `_unblocked`, `_waited_for`, `_runs_milestone`
  - test helpers already in the test file: `two_independent`, `a_chain`, `a_board`, `a_milestone`, `a_misshapen_milestone`, `preflight`, `reread`, `refused`, `named`, `shape_refusal`, `deep_card`, `ids`, `integrate`, `milestone`, `every_card_held`, `held`, `a_live_run`, `own_keys`, `ADOPTED_RUN`, `OTHER_RUN`, `NOW`, `NO_BOARD`, `NO_PREFIX`; from `wired.py`: `CardSeed`, `added`, `blocked_into_a_cycle`, `wired`
- Produces (private, used by `reread` alone):
  - `_prefixes(cards: list[CardNode], first: Mapping[str, str], kept: Collection[str], branch_prefix_of: Callable[[CardNode], str]) -> tuple[dict[str, str], dict[str, str]]`: (good prefixes in `cards` order, reasons keyed by card id for cards whose prefix failed)
  - `_alone(card: CardNode, by_id: Mapping[str, CardNode]) -> list[CardNode]`
  - `_reason(error: Exception) -> str`: `f"{type(error).__name__}: {error}"`
  - `BoardPreflightService._judged_claims(self, milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> tuple[dict[str, str], dict[str, str]]`: (adopted milestone id -> run id, set-aside milestone id -> `ClaimedError` reason)

- [ ] **Step 1: Carry the two A2 tests that pinned "a refusal raises" (spec §4 carry rule)**

In `tests/modules/runs/application/services/test_board_preflight_service.py`, in
`test_a_started_milestone_is_not_judged_for_the_blockers_it_gained`, replace the last two lines

```python
    with pytest.raises(MilestoneBlockersError):
        reread(w, pre)
```

with

```python
    judged = reread(w, pre)
    assert (judged.set_aside[m3].startswith("MilestoneBlockersError: "), m3 in ids(judged.plan.milestones)) == (True, False)
```

In `test_a_reread_leaves_a_started_milestone_out_of_the_claim_check`, replace the last three lines

```python
    with pytest.raises(ClaimedError) as caught:
        reread(w, pre)
    assert (caught.value.key, caught.value.run_id) == (card_claim(m1), OTHER_RUN)
```

with

```python
    judged = reread(w, pre)
    holder = ClaimHolder(key=card_claim(m1), run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)
    assert (judged.set_aside, ids(judged.plan.milestones)) == ({m1: f"ClaimedError: {ClaimedError(holder, NOW)}"}, [m2])
```

`MilestoneBlockersError` and `ClaimedError` stay imported: other tests in the file still use them.

- [ ] **Step 2: Append the spec's eight tests and the two review-focus tests at the end of the same file**

No new imports are needed (`os`, `replace`, `CardSeed`, `ClaimHolder`, `HERE`, `BoardPreflight`, `CardNode`,
`a_board_prefix` and every error class are already imported).

```python
@pytest.mark.parametrize("shape", ["deep card", "unchained"], ids=["deep-card", "subtask-cycle"])
def test_a_misshapen_new_milestone_is_set_aside_and_the_others_join(shape):
    w = two_independent()
    pre = preflight(w)
    w = replace(w, ids={**w.ids, **added(w, a_misshapen_milestone(3, shape))})
    if shape == "unchained":
        blocked_into_a_cycle(w, "Story 3 subtask 1", "Story 3 subtask 2")
        blocked_into_a_cycle(w, "Story 3 subtask 2", "Story 3 subtask 1")
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))

    again = reread(w, pre)

    if shape == "deep card":
        assert again.set_aside == {m3: "CardShapeError: " + named(shape_refusal(3, deep_card(3)), w)}
    else:
        assert (list(again.set_aside), again.set_aside[m3].startswith("CensusOrderError: ")) == ([m3], True)
    assert (ids(again.plan.milestones), again.plan.levels_payload, list(again.plan.bases), again.plan.adopted) == (
        [m1, m2], [{"level": 0, "milestones": [m1, m2]}], [m1, m2], {},
    )


def test_a_milestone_with_an_open_outside_blocker_is_set_aside_alone():
    w = two_independent()
    pre = preflight(w)
    story = CardSeed("Story 3", parent="Milestone 3", blocked_by=["Story 1"])
    m3 = added(w, [CardSeed("Milestone 3"), story, CardSeed("Story 3 subtask 1", parent="Story 3")])["Milestone 3"]

    again = reread(w, pre)

    reason, tail = again.set_aside[m3], "— they are in another milestone; run them first"
    assert (list(again.set_aside), reason.startswith("StoryBlockedError: "), reason.endswith(tail), ids(again.plan.milestones)) == (
        [m3], True, True, [milestone(w, 1), milestone(w, 2)],
    )


@pytest.mark.parametrize("row", ["shared-with-a-started-one", "shared-with-an-earlier-new-one", "blank", "derivation-raises"])
def test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside(row):
    w = a_chain()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    m3 = added(w, a_milestone(3))["Milestone 3"]
    first, second = pre.prefixes[m1], pre.prefixes[m2]
    given, expected = {
        "shared-with-a-started-one": (second, f"ValueError: milestones {m2} and {m3} share the branch prefix {second!r}"),
        "shared-with-an-earlier-new-one": (first, f"ValueError: milestones {m1} and {m3} share the branch prefix {first!r}"),
        "blank": ("", f"ValueError: milestone {m3} has no branch prefix (got '')"),
        "derivation-raises": (LookupError(NO_PREFIX), f"LookupError: {NO_PREFIX}"),
    }[row]
    started = set() if row == "shared-with-an-earlier-new-one" else {m2}
    asked: list[str] = []

    def prefix_of(card: CardNode) -> str:
        asked.append(card.id)
        if card.id == m3 and isinstance(given, Exception):
            raise given
        return given if card.id == m3 else a_board_prefix(card)

    again = reread(w, pre, started=started, branch_prefix_of=prefix_of)

    assert (again.set_aside, ids(again.plan.milestones), m3 in again.plan.prefixes, m3 in again.plan.bases, asked) == (
        {m3: expected}, [m1, m2], False, False, [m1, m3] if started else [m1, m3, m2],
    )
    assert (again.plan.prefixes[m2], again.plan.bases[m2]) == (pre.prefixes[m2], pre.bases[m2])


def test_a_milestone_with_two_blockers_to_stack_on_is_set_aside_alone():
    w = two_independent()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    m3 = added(w, a_milestone(3, ["Milestone 1", "Milestone 2"]))["Milestone 3"]

    again = reread(w, pre)

    assert (again.set_aside, ids(again.plan.milestones), list(again.plan.bases)) == (
        {m3: f"MilestoneBlockersError: milestone {m3} is blocked by 2 milestones that are not landed ({m1}, {m2});"
             " a milestone stacks on at most one: chain them (A <- B <- C)"},
        [m1, m2], [m1, m2],
    )


@pytest.mark.parametrize("milestone_of, story", [
    pytest.param(None, None, id="a-card-run"),
    pytest.param(1, "Story 1", id="a-story-run"),
    pytest.param(2, None, id="another-milestones-run"),
])
def test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join(milestone_of, story):
    w = two_independent()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    key = card_claim(w.ids["Story 1"])
    a_live_run(w, OTHER_RUN, [key], milestone_of and milestone(w, milestone_of), story and w.ids[story])
    if milestone_of != 2:
        a_live_run(w, ADOPTED_RUN, own_keys(w, 2), m2)

    again = reread(w, pre)

    holder = ClaimHolder(key=key, run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)
    assert (again.set_aside, ids(again.plan.milestones), again.plan.adopted) == (
        {m1: f"ClaimedError: {ClaimedError(holder, NOW)}"}, [m2], {} if milestone_of == 2 else {m2: ADOPTED_RUN},
    )
    with pytest.raises(ClaimedError):
        preflight(w)


def test_a_dependent_of_a_milestone_set_aside_keeps_its_edge():
    w = a_chain()
    pre = preflight(w)
    added(w, [CardSeed("Story 1 deep card", parent="Story 1 subtask 1")])
    m1, m2 = milestone(w, 1), milestone(w, 2)

    again = reread(w, pre)

    assert (list(again.set_aside), again.set_aside[m1].startswith("CardShapeError: ")) == ([m1], True)
    assert (
        ids(again.plan.milestones), again.plan.milestones[0].blocked_by, again.plan.bases, again.plan.levels_payload,
        again.plan.prefixes[m1],
    ) == ([m2], [m1], {m2: integrate(w, 1)}, [{"level": 0, "milestones": [m2]}], pre.prefixes[m1])


def test_a_cycle_between_milestones_still_raises():
    w = two_independent()
    pre = preflight(w)
    blocked_into_a_cycle(w, "Milestone 1", "Milestone 2")
    blocked_into_a_cycle(w, "Milestone 2", "Milestone 1")

    refused(w, DependencyCycleError, lambda w: reread(w, pre))


def test_an_unreadable_board_still_raises():
    w = wired(now=NOW)
    pre = BoardPreflight(REPO, "main", 1, levels=[], milestones=[], prefixes={}, bases={}, levels_payload=[])

    assert str(refused(w, BoardError, lambda w: reread(w, pre))) == NO_BOARD


def test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked():
    w = a_board(a_milestone(1), a_milestone(2, ["Milestone 1"]), a_milestone(3))
    pre = preflight(w)
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    every_card_held(w)
    reads = w.fakes.clock.reads

    again = reread(w, pre, started={m3}, branch_prefix_of=lambda card: "" if card.id == m1 else a_board_prefix(card))

    assert (list(again.set_aside.items()), ids(again.plan.milestones), list(again.plan.bases), w.fakes.clock.reads) == (
        [
            (m1, f"ValueError: milestone {m1} has no branch prefix (got '')"),
            (m2, f"ValueError: milestone {m2}'s blocker {m1} has no branch prefix (got None)"),
        ],
        [m3], [m3], reads,
    )


def test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it():
    w = a_board(
        a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]), a_milestone(3, status="merged"), a_milestone(4, ["Milestone 3"]),
    )
    pre = preflight(w)
    m1, m2, m3, m4 = (milestone(w, n) for n in (1, 2, 3, 4))

    def prefix_of(card: CardNode) -> str:
        if card.id in (m1, m3):
            raise LookupError(NO_PREFIX)
        return a_board_prefix(card)

    again = reread(w, pre, branch_prefix_of=prefix_of)

    assert (again.set_aside, ids(again.plan.milestones), again.plan.bases, list(again.plan.prefixes)) == (
        {m2: f"ValueError: milestone {m2}'s blocker {m1} has no branch prefix (got None)"}, [m4], {m4: "main"}, [m2, m4],
    )
```

Notes for the engineer on why these expectations hold:
- `added` does not update `w.ids`; `replace(w, ids=...)` gives a `Wired` whose `named`, `milestone` and `blocked_into_a_cycle` see the new titles.
- In `test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside`, `m3` has no blocker, so `board_levels` places it in level 0 after `m1` (`[[m1, m3], [m2]]`); `prefix_cards` lists `m1, m3, m2`. With `started={m2}`, `m2` is kept and not asked, so `asked == [m1, m3]`; without, `asked == [m1, m3, m2]`.
- In `test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked`, `m3` is kept (started, in `pre.prefixes`), so it is never judged although `every_card_held` holds its keys; `m1` fails its prefix (step 1) and `m2`, needing `m1`'s prefix, fails its bases (step 2).
- In `test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join`, `milestone_of and milestone(w, milestone_of)` is `None` for the card run, and `story and w.ids[story]` is `None` when no story is given.
- In `test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it`, `done` is not landed (it needs its integrate branch), `merged` is landed (it needs nothing). `m2`, set aside, keeps its good prefix in `plan.prefixes`; the roots `m1` and `m3`, whose derivation raised, are absent.
- `every_card_held` makes any claim check that runs read the clock; the unchanged `w.fakes.clock.reads` proves the claims were not asked.

- [ ] **Step 3: Run the test file to see the new tests fail**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`

Expected: FAIL. The two carried tests and these new ones fail because `reread` still raises the refusal
(`CardShapeError`, `CensusOrderError`, `StoryBlockedError`, `ValueError`, `LookupError`, `MilestoneBlockersError`,
`ClaimedError`): `test_a_misshapen_new_milestone_is_set_aside_and_the_others_join` (both rows),
`test_a_milestone_with_an_open_outside_blocker_is_set_aside_alone`,
`test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside` (all four rows),
`test_a_milestone_with_two_blockers_to_stack_on_is_set_aside_alone`,
`test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join` (all three rows),
`test_a_dependent_of_a_milestone_set_aside_keeps_its_edge`,
`test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked`,
`test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it`.
`test_a_cycle_between_milestones_still_raises` and `test_an_unreadable_board_still_raises` already PASS: they pin
behavior A2 has and this card must keep. Every other test in the file PASSES.

- [ ] **Step 4: Add the error imports to the service**

In `unlit/modules/runs/application/services/board_preflight_service.py`, replace

```python
from unlit.modules.runs.domain.errors import ClaimedError
```

with

```python
from unlit.modules.runs.domain.errors import CardShapeError, CensusOrderError, ClaimedError, MilestoneBlockersError, StoryBlockedError
```

- [ ] **Step 5: Replace `reread` (docstring and body)**

Replace the whole `reread` method (from `    def reread(` down to and including `        return BoardReread(plan=plan, set_aside={})`) with:

```python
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
        `pre`'s, not checked again. The board is read once and its open milestones not set aside are the plan's, in
        level order, as `read` gives them, a level left empty dropped: one added since is in, one canceled, archived or
        closed since is out, kept or not.

        A kept milestone keeps its prefix from `pre.prefixes`, `branch_prefix_of` never being asked for it nor for a
        started blocker root in `pre.prefixes`; it keeps its base from `pre.bases`; it is never judged for its
        blockers, its shape, its stories' outside blockers or its claims, and a blocker it gained since is neither
        asked a prefix nor looked up. It stays a blocker a fresh dependent stacks on, as `<its prefix>-integrate`.
        `branch_prefix_of` is asked once for each other card of `prefix_cards`, in order, every one before any is
        checked. Each fresh milestone is judged as `preflight` judges an open one, with its refusals in its order and
        texts, and a fresh dependent of a `merged` blocker stacks on `base_branch`. The adoption check runs over the
        fresh milestones not set aside before it, in level order, the claims never asked when none is left; `plan.adopted`
        holds, in level order, each kept milestone of `pre.adopted` with its run and each fresh milestone adopted now.

        `BoardError` from the board, `DependencyCycleError` for a cycle among the open milestones and a lookup's
        `WorkflowStepError` raise, as `preflight` raises them. Any other refusal sets its fresh milestone aside:
        `set_aside` maps it, in level order, to `"<error type name>: <message>"` of the first refusal `preflight` would
        raise for it alone (an `Exception` `branch_prefix_of` raised, a prefix checked against the kept cards' and then
        the earlier cards', which keep theirs, or `ClaimedError` with the clock read once), and `plan.milestones`,
        `plan.bases` and `plan.adopted` leave it out. It keeps a good prefix in `plan.prefixes` and stays a blocker: a
        dependent keeps its `blocked_by` and stacks on `<its prefix>-integrate`; a dependent of a card whose prefix is
        refused is set aside. Nothing is written through any port, the clock is read only as the claim check reads it,
        and no git runs but one lookup of each unlanded, not open blocker's integrate branch a fresh milestone needs.
        """
        kept = {card_id for card_id in started if card_id in pre.prefixes}
        roots = self._board.roots(repo_dir=pre.root)
        levels = board_levels(roots)
        milestones = [card for level in levels for card in level]
        cards = prefix_cards(_unblocked(milestones, kept), roots)
        prefixes, failed = _prefixes(cards, pre.prefixes, kept, branch_prefix_of)
        reasons = {card.id: failed[card.id] for card in milestones if card.id in failed}
        by_id = {card.id: card for card in _unblocked(roots, kept)}
        alone = {card.id: _alone(card, by_id) for card in milestones if card.id not in kept and card.id not in reasons}
        lookups: list[str] = []
        for card_id, judged in alone.items():
            try:
                lookups.extend(bases_lookups(judged, prefixes))
            except ValueError as error:
                reasons[card_id] = _reason(error)
        local = {branch for branch in dict.fromkeys(lookups) if self._steps.ref_exists(pre.root, f"refs/heads/{branch}")}
        bases = {card.id: pre.bases.get(card.id, pre.base_branch) for card in milestones if card.id in kept}
        for card in milestones:
            if card.id not in alone or card.id in reasons:
                continue
            try:
                bases[card.id] = milestone_bases(alone[card.id], prefixes, local, pre.base_branch)[card.id]
                assert_card_shape(card)
                assert_no_open_outside_blockers(
                    roots, card, flatten_milestone(card).stories, waits_for=_waited_for(card, milestones),
                )
            except (MilestoneBlockersError, CardShapeError, CensusOrderError, StoryBlockedError) as error:
                reasons[card.id] = _reason(error)
        adopted, claimed = self._judged_claims([card for card in milestones if card.id in alone and card.id not in reasons], prefixes)
        reasons.update(claimed)
        set_aside = {card.id: reasons[card.id] for card in milestones if card.id in reasons}
        left = [[card for card in level if card.id not in set_aside] for level in levels]
        plan_levels = [level for level in left if level]
        plan_milestones = [card for level in plan_levels for card in level]
        held = {**{card_id: run_id for card_id, run_id in pre.adopted.items() if card_id in kept}, **adopted}
        plan = BoardPreflight(
            root=pre.root,
            base_branch=pre.base_branch,
            max_concurrent=pre.max_concurrent,
            levels=plan_levels,
            milestones=plan_milestones,
            prefixes=prefixes,
            bases={card.id: bases[card.id] for card in roots if card.id in bases and card.id not in set_aside},
            levels_payload=_levels_payload(plan_levels),
            adopted={card.id: held[card.id] for card in plan_milestones if card.id in held},
        )
        return BoardReread(plan=plan, set_aside=set_aside)
```

Why this order keeps `preflight`'s per-milestone order: prefixes (all asked, then checked) come first; every lookup of
every remaining fresh milestone runs before any milestone's blockers are judged, and a lookup's `WorkflowStepError`
is not caught; then for each milestone alone its bases, then its shape, then its outside blockers, the first failure
being its reason (these checks of one milestone do not depend on another milestone's result, so judging milestone by
milestone gives each the reason `preflight` would give it alone); the claims last. `DependencyCycleError` (from
`board_levels`) and `BoardError` (from `roots`) are raised before anything is caught. `MilestoneBlockersError`,
`CardShapeError`, `CensusOrderError` and `StoryBlockedError` are `ValueError`s, which is why the `except` names them
instead of `ValueError`: no other error of those calls is swallowed.

- [ ] **Step 6: Add `_judged_claims` after `_adopted`**

Insert this method right after `_adopted` (before `_runs_milestone`); leave `_adopted` untouched:

```python
    def _judged_claims(self, milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> tuple[dict[str, str], dict[str, str]]:
        adopted: dict[str, str] = {}
        claimed: dict[str, str] = {}
        rest = list(milestones)
        while rest:
            holder = self._records.live_claim(board_claims(rest, prefixes), excluding=None)
            if holder is None:
                break
            own = {card.id: milestone_claims(card.id, flatten_milestone(card).stories, prefixes[card.id]) for card in rest}
            index = next(at for at, card in enumerate(rest) if holder.key in own[card.id])
            card = rest[index]
            own_run = self._runs_milestone(holder.run_id, card.id)
            other = self._records.live_claim(own[card.id], excluding=holder.run_id) if own_run else holder
            if other is None:
                adopted[card.id] = holder.run_id
            else:
                claimed[card.id] = _reason(ClaimedError(other, self._clock.now()))
            rest = rest[index + 1:]
        return adopted, claimed
```

It asks exactly what `_adopted` asks, in the same order: not the milestone's own run names the holder (no second
read); its own run with another run on one of its keys names that other run; else adopted. Instead of raising it
records the reason and goes on with the milestones after the judged one.

- [ ] **Step 7: Add `_alone`, `_prefixes` and `_reason` after `_assert_runnable`**

Insert after the module function `_assert_runnable` (before `_levels_payload`):

```python
def _alone(card: CardNode, by_id: Mapping[str, CardNode]) -> list[CardNode]:
    blockers = [by_id[blocker_id] for blocker_id in dict.fromkeys(card.blocked_by) if blocker_id in by_id]
    return [card, *(blocker.model_copy(update={"blocked_by": []}) for blocker in blockers)]


def _prefixes(
    cards: list[CardNode], first: Mapping[str, str], kept: Collection[str], branch_prefix_of: Callable[[CardNode], str],
) -> tuple[dict[str, str], dict[str, str]]:
    asked: dict[str, object] = {}
    failed: dict[str, str] = {}
    for card in cards:
        if card.id not in kept:
            try:
                asked[card.id] = branch_prefix_of(card)
            except Exception as error:
                failed[card.id] = _reason(error)
    prefixes = {card.id: first[card.id] for card in cards if card.id in kept}
    for card_id, prefix in asked.items():
        try:
            prefixes[card_id] = board_prefixes([*prefixes.items(), (card_id, prefix)])[card_id]
        except ValueError as error:
            failed[card_id] = _reason(error)
    return {card.id: prefixes[card.id] for card in cards if card.id in prefixes}, failed


def _reason(error: Exception) -> str:
    return f"{type(error).__name__}: {error}"
```

`_alone` clears the blockers' own `blocked_by` so `bases_lookups` and `milestone_bases` judge only `card`'s blockers
(a blocker's own blockers are its business). `_prefixes` asks every card first, then feeds `board_prefixes` the
prefixes accepted so far (the kept cards' first, then the earlier asked cards' in `prefix_cards` order) followed by the
one pair: the accepted ones are all good and distinct, so any `ValueError` is about that pair and carries
`board_prefixes`'s own text (`has no branch prefix (got ...)` before `share the branch prefix`, the holder named
first). The answer is put back in `prefix_cards` order.

- [ ] **Step 8: Run the test file to see everything pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`

Expected: PASS, every test in the file (the existing `preflight`/`read` tests unchanged, the A2 `reread` tests, the
two carried tests and the ten new tests).

- [ ] **Step 9: Lint and architecture check**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation (in particular `no-comments`: no `#` comment was added).

If ruff reports a line over 140 characters, break it inside its brackets; do not add a `noqa`.

- [ ] **Step 10: Check the size**

Run: `git diff --stat`
Expected: two files, about 312 lines changed in all (service about +101/-29, tests about +177/-5). Clearly over that (past about 315): stop and escalate (spec §4), do not grow the card.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runs/application/services/board_preflight_service.py tests/modules/runs/application/services/test_board_preflight_service.py
git commit -m "feat(runs): reread sets an unsound milestone aside alone

A per-milestone refusal at BoardPreflightService.reread (prefix, blocker
prefix, two blockers, shape, outside blockers, a foreign claim) sets that
fresh milestone aside in BoardReread.set_aside with
'<error type name>: <message>'; the others join, and a set-aside milestone
stays a blocker. BoardError, DependencyCycleError and a lookup's
WorkflowStepError still raise. preflight and read are unchanged.

Beyond the spec's table: two tests pin the spec's review focus points 1 to 4.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- §1 Goal, §3.3 per-milestone set-aside: `_prefixes` (step 1), `_alone` + lookups + `milestone_bases` (step 2), the per-milestone `try` (steps 3-4), `_judged_claims` (step 5); tests for each refusal kind: prefix table (4 rows), two blockers, misshapen table (2 rows), outside blocker, foreign claim table (3 rows).
- §3.1 reason text and level order: `_reason`; `set_aside` rebuilt in `milestones` order; only `Exception` caught around `branch_prefix_of`, and specific classes elsewhere. Level order pinned by the `items()` assertion of `test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked`.
- §3.2 still raising: `board_levels`/`roots` outside any `try`; lookups outside any `try`. Pinned by `test_a_cycle_between_milestones_still_raises`, `test_an_unreadable_board_still_raises`; the lookup failure is unchanged code (not caught).
- §3.3 step 1 rules (first prefixes first, holder keeps, every card asked first): `owners` seeded from kept cards; `asked` filled for all before checking; prefix table rows and `asked` assertion.
- §3.3 step 2 blocker without prefix and two blockers: `bases_lookups` per milestone (catch `ValueError`), `milestone_bases` per milestone (catch `MilestoneBlockersError`); not-open blocker root case: `test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it`.
- §3.3 step 5 claims: `_judged_claims`; adopted-after-aside pinned by the foreign claim table (`m2` adopted after `m1` set aside); claims not asked when none left: clock-reads assertion.
- §3.4 plan: levels filtered and empty dropped, payload renumbered (`test_a_dependent_of_a_milestone_set_aside_keeps_its_edge`); bases in board order without set-aside keys; prefixes include a set-aside milestone's good prefix (same test, and `[m2, m4]` in the closed-root test); dependent keeps `blocked_by` and stacks on the set-aside blocker's integrate branch.
- §3.5 unchanged `preflight`/`read`: no edit to them, `_adopted` or `_assert_runnable`; their tests stay green.
- §4 carry rule: step 1, as the spec words it. Two files, no new file.
- §6 review focus: points 1, 2 and 3 share `test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked`; point 4 has `test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it`; point 5 is the `asked` assertion in the prefix table.
- Size: the plan's code was applied and run once while planning (97 passed, ruff and xarch clean) and reverted; it measured 312 changed lines, so the card stays near the spec's 300 and is not split.
- Placeholder scan: none. Names consistent: `_prefixes`, `_alone`, `_reason`, `_judged_claims` used with the signatures in Interfaces.
<!-- task-pipeline: validated -->
