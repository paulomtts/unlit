# 4.10 tests: cards added, canceled and reordered under the engine

Card `c194640f`, the first part of plan card 4.10 (the second part, 4.10b, holds a card added at the last moment, two
lanes, and the runs that plan once). Goal: **tests pin what a milestone run that plans again does with each ordinary
edit of cards that have not started.**

Sources, and which one wins:

- the card text (wins wherever it differs from the documents below);
- plan card 4.10: `git show docs/live-board-3-spec:docs/superpowers/plans/2026-12-28-live-board-3.md | sed -n
  '/^### Card 4.10:/,/^##/p'`;
- the plan's rules for every card, same file, section `## Rules for every card` (from line 45);
- design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the branch `docs/live-board-3-spec`:
  section 9, the rows at lines 795 (add a subtask chained after the last one), 798 (add a story with subtasks), 800
  (cancel a card that has not started, last of its chain) and 802 (reorder cards that have not started); section 6.2,
  the lane's `watch.pick` before each subtask (lines 548-551) and the engine's loop (lines 593-606);
- `CLAUDE.md` and `AGENTS.md` of this repository.

Where the plan and the card differ, this spec follows the card: of the plan's seven tests only the first three are
here (section 4).

## 1. What changes

One file: `tests/modules/runs/application/services/test_milestone_engine_service.py`. Three tests are appended at
its end, after `test_a_round_that_escalates_or_is_stopped_is_not_planned_again`. The import list of
`tests.modules.runs.application.wired` gains `rechained`; nothing else is imported that the file does not import
today. No file of `unlit/` changes; nothing is added to `tests/fakes/`, `milestone_program.py` or `wired.py`.

Size: about 60 to 120 changed lines (card: about 190; stop above 400, report the count between 300 and 400).

## 2. Behavior the tests pin

Every test runs a fresh milestone run of `M` through the file's `drive(w, of_m(w), ..., replans=w.replans())`, so the
engine is `w.engine(..., replans)` with the real `ReplanService`, `PlanWatchService` and lanes as `bootstrap/` wires
them (design 6.2, lines 563-566 and 593). The board is built with `a_board(a_story(...))` of
`tests/modules/runs/application/services/milestone_program.py`. The board is changed from inside an agent's phase
with `playing(w, calls={("a1", "implement"): effect})`: the effect runs on the lane's own thread before the agent
answers, so the change lands while `a1` is in hand and before the lane picks its next subtask. Only one lane runs
in each test, so only one card at a time changes the board, as `joined`, `marked` and `rechained` require. None of
the three runs waits for the board (each replan reads a sound board), so `w.replans()` is given no pause; a run that
waited would fail the test, which is the intended guard.

### 2.1 A card canceled before it starts is never driven (design line 800)

Board: story `A` with `a1`, `a2`, `a3`, chained. While `a1` is implemented, `a3` is set `canceled` with
`marked(w, "a3", "canceled")`.

The run must:

- launch no agent for `a3`: `"a3" not in launched(w)`, and `launched(w) == ["a1", "a2"]`;
- record no `started` row for `a3`: no pair `(w.ids["a3"], "started")` in `recorded_rows(w)` (a `pending` row of
  the first plan may be there; it is not asserted either way);
- not list `a3` as completed: `report["completed"] == [w.ids["a1"], w.ids["a2"]]`;
- not integrate it: `merged_into_the_integration(w) == [branch(w, "a2")]` (the story's tip is its last live
  subtask; a canceled card is out of the census) and `report["integrated"]["merged"] == [w.ids["A"]]`;
- end `done`: `run_rows(w) == ["started", "done"]`.

### 2.2 A card inserted before a card not started runs in the new order (design lines 795 and 802)

Board: story `A` with `a1`, `a2`. While `a1` is implemented, the effect first adds `a2b` with
`joined(w, CardSeed("a2b", parent="A", blocked_by=["a1"]))`, then rechains `a2` behind it with
`rechained(w, "a2", "a2b")`. Both calls are made in that order inside the one effect, on the lane's thread; the
board is read by the lane only after the effect returns, so the half-made shape between the two calls is never seen.

The run must:

- launch in the new order, each card once: `launched(w) == ["a1", "a2b", "a2"]`, and
  `phases(w).count(("a2", "implement")) == 1` and `phases(w).count(("a2b", "implement")) == 1`;
- record each subtask on the base the new order gives, read from the stored run
  (`stored(w).stories` → each `SubtaskRun`'s `card_id` and `base_branch`): `a1` on `"main"`, `a2b` on
  `branch(w, "a1")`, `a2` on `branch(w, "a2b")`;
- complete all three, in that order: `report["completed"] == [w.ids["a1"], w.ids["a2b"], w.ids["a2"]]`;
- integrate the story's tip, now `a2`: `merged_into_the_integration(w) == [branch(w, "a2")]`;
- end `done`: `run_rows(w) == ["started", "done"]`.

### 2.3 A story added meanwhile is run and integrated (design line 798)

Board: story `A` with `a1`, `a2`. While `a1` is implemented, the effect adds story `B` with its subtask `b1` through
`joined(w, *a_story("B", "b1"))` (no blocker: `B` roots on `main`).

The run must:

- launch `b1` once: `"b1" in launched(w)` and `phases(w).count(("b1", "implement")) == 1`;
- complete it: `w.ids["b1"] in report["completed"]`, with `a1` and `a2` also there;
- merge both stories: `report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]` and
  `merged_into_the_integration(w) == [branch(w, "a2"), branch(w, "b1")]` (`B`'s tip is `b1`);
- end `done`: `run_rows(w) == ["started", "done"]`.

## 3. Tests

All three are **integration** tier (`docs/project/testing.md` section 3.2): they drive one use case, a milestone
run, through the real engine and the services behind it, wired as `bootstrap/` wires them, with fakes only at the
edges (the scripted agent, the command runner, the clock); `git` is real in the sandbox repository. They live in the
existing `test_milestone_engine_service.py` because that file owns the engine's behavior and already holds the
helpers they need (`drive`, `of_m`, `recorded_rows`).

| Test | Proves |
|---|---|
| `test_a_card_canceled_before_it_starts_is_never_driven` | 2.1 |
| `test_a_card_inserted_before_a_card_not_started_runs_in_the_new_order` | 2.2 |
| `test_a_story_added_meanwhile_is_run_and_integrated` | 2.3 |

Conventions of the file hold: no docstrings on tests, no `#` comments, no sleeps, no wall-clock assertions, one
board change at a time, `w.ids` keys as titles. Run them with
`uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k "canceled_before or
inserted_before or story_added"`, then the whole file, `uv run ruff check` and `uv run xarch check --strict`.

## 4. Out of scope

- The plan's other 4.10 tests: `test_a_card_added_after_the_last_lane_ended_is_run_before_integrate`,
  `test_with_two_lanes_every_card_is_driven_once_and_the_report_carries_all_of_them`, `test_a_story_run_never_plans_again`,
  `test_an_engine_with_no_replans_plans_once`: card 4.10b.
- Any change to `unlit/`. If a test of this card fails, that is a defect of an earlier card (4.1 to 4.9b): **stop**,
  report the test and what it shows, and do not edit `unlit/` or loosen the assertion.
- Cards canceled or edited while being built, stories canceled, refused shapes, waits for an unsound board, pauses and
  cancels during a wait: other cards of story 4 and the design's other section 9 rows.
- New helpers in `milestone_program.py`, `wired.py` or `tests/fakes/`; any stored shape, event kind, status, command,
  option or exit code; `pyproject.toml` and `uv.lock`.

## 5. Risks for the planner

- `rechained` changes the working directory; it must run inside the effect, after `joined` returns, never in parallel
  with another board change.
- `a2b` must be a lowercase title so `launched(w)` counts it as a subtask.
- The order of `report["integrated"]["merged"]` for 2.3 is the engine's level-then-board order; `A` was on the board
  first. If the run lists them otherwise, that is a finding to report, not an assertion to change.
- `report["completed"]` for 2.3 is asserted by membership and for 2.1 and 2.2 by equality, because the place of `b1`
  among `a2` is a matter of lane order this card does not pin.
