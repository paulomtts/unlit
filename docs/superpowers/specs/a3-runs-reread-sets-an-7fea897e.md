# A3: runs: `reread` sets an unsound milestone aside alone

Card: `7fea897e` (plan task A3, Milestone 1, Story A "the board loop"). Blocked by A2 (`9992e1fc`), whose `reread`
and `BoardReread` this card extends; A2's spec is `docs/superpowers/specs/a2-runs-reread-sound-9992e1fc.md`.
Parent design: `docs/superpowers/specs/2026-12-26-live-board-design.md` on the local branch `docs/live-board-spec`
(read with `git show docs/live-board-spec:<path>`; it is not in this tree). Parent plan:
`docs/superpowers/plans/2026-12-26-live-board.md`, same branch, task A3 at lines 82-98. Below, "design §N lN" is a
section and line of the parent design and "plan lN" a line of the parent plan.

## 0. Step limit (read first)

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

## 1. Goal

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

## 2. Interface

No signature changes. `reread(pre, *, branch_prefix_of, started) -> BoardReread` keeps A2's signature
(`unlit/modules/runs/application/services/board_preflight_service.py`). `BoardReread`, `BoardPreflight`, the
constructor, `unlit/bootstrap/`, `wired.py` and every logic module (`board_levels`, `board_prefixes`, `prefix_cards`,
`bases_lookups`, `milestone_bases`, `board_claims`, `assert_card_shape`, `assert_no_open_outside_blockers`,
`flatten_milestone`) are unchanged.

`reread`'s docstring replaces the sentence "Every refusal raises, as `preflight` raises it, so `set_aside` is empty."
with the contract of section 3 below, stated as a contract (no history, no comparison).

## 3. Behavior

Terms are A2's (A2 spec §3): **kept** is an id of `started` that is a key of `pre.prefixes`; **fresh** is an open
milestone that is not kept. A card **with a first prefix** is a kept milestone or a started blocker root in
`pre.prefixes`; its prefix comes from `pre.prefixes`.

### 3.1 The reason text

Every entry of `set_aside` is `f"{type(error).__name__}: {error}"` for the error that set the milestone aside: the
exact error, with the exact text, that `preflight` would raise for that milestone alone. Its keys are in level order.
Only `Exception` subclasses are caught: a `BaseException` that is not an `Exception` (for example `KeyboardInterrupt`
from `branch_prefix_of`) propagates unchanged.

### 3.2 Still raising (board-wide)

- `BoardError` from `RunsBoard.roots`, read once.
- `DependencyCycleError` from `board_levels` (a cycle among the open milestones).
- `WorkflowStepError` from an integrate-branch lookup (`ref_exists`). It is not in the per-milestone list
  (plan l85-90): a failing git covers the board. It propagates as in A2.

Each of these leaves nothing written, the clock unread and no git started but branch lookups, as in A2.

### 3.3 Set aside (per milestone, fresh milestones only)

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

### 3.4 The plan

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

### 3.5 Unchanged

`preflight` and `read` keep their behavior, refusal order and texts; every existing `preflight`/`read` test stays green
unchanged. A shared private helper may be used by them only if their behavior is identical; the safest path is new
private code used by `reread` alone.

## 4. Constraints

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

## 5. Tests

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

## 6. Review focus (for the planner to carry into the plan)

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

## 7. Out of scope

- Recording `set_aside`/`frozen` changes in the payload and as card comments (A7; design §3 l63-66).
- The loop that calls `reread`, its picks, the frozen state that keeps the last good plan, and the end rule (A5, A6,
  A7; design §3 l50-51, l58-61).
- The launch preflight: `preflight` and `read` keep refusing the board for every error, a foreign claim included
  (design §3 l55).
- The dispatch race (`ClaimedError` at dispatch from the milestone's own run; design §3 l56-57): the loop's work.
- Any change to the logic modules, `BoardReread`, `BoardPreflight`, `bootstrap/` or `wired.py`.
- `docs/project/engine-deviations.md` (design §6 l110): a later task.
- Changes inside a started milestone (Phase 2, design §8).

## 8. Notes for the planner

- One task: the service change, the eight tests and the two carried tests are one reviewable unit of about 250 lines.
- `board_prefixes` and `milestone_bases` refuse all-or-nothing; do not change them. Judge per card instead: check the
  prefix pairs in a small loop in the service with the same texts (or call `board_prefixes` on one pair against the
  holders found so far), and call `bases_lookups`/`milestone_bases` once per fresh milestone on that milestone plus
  its blocker roots, taking only its own key.
- Shape and outside blockers: one `try` per fresh milestone around `assert_card_shape(card)` then
  `assert_no_open_outside_blockers(...)`, catching `CardShapeError`, `CensusOrderError`, `StoryBlockedError`.
- Claims: a `reread`-only variant of `_adopted` that records a set-aside instead of raising and goes on with the
  milestones after the judged one; `_adopted` itself stays as `preflight` uses it.
