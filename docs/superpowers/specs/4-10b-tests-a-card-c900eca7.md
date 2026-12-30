# 4.10b tests: a card added at the last moment, two lanes, and the runs that plan once

Card `c900eca7`, the second part of plan card 4.10 (the first part, 4.10, card `c194640f`, holds a card canceled, a
card inserted and a story added). Goal: **tests pin what the engine's loop does with a card added after the last
lane ended and with two lanes, and which runs never plan again.**

Sources, and which one wins:

- the card text (wins wherever it differs from the documents below);
- plan card 4.10: `git show docs/live-board-3-spec:docs/superpowers/plans/2026-12-28-live-board-3.md | sed -n
  '/^### Card 4.10:/,/^##/p'`; it names the four tests of this card and says "hold the run between the last lane's
  end and the engine's last pick with `Held`" and "`w.engine(replans=None)`, said in so many words";
- the plan's rules for every card, same file, section `## Rules for every card`;
- design `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the branch `docs/live-board-3-spec`:
  section 9, line 795 (add a subtask chained after the last one: cards in hand finish, then the run plans again and
  builds it), line 798 (a story's lane), line 824 (a story run builds what it planned); section 6.2, lines 548-551
  (the lane's `watch.pick(subtask.id)` before each subtask, `watch.pick(None)` only before a merged base), lines
  576-579 (the replan's step 2: `watch.pick(None)` when the watch does not ask, `True` answers `pre`), lines 593-606
  (the engine's loop: only a run with `replans` **and no story id** loops; a new preflight runs again from step 1;
  `pre` itself ends the loop and Integrate follows);
- `CLAUDE.md` and `AGENTS.md` of this repository.

## 1. What changes

One file: `tests/modules/runs/application/services/test_milestone_engine_service.py`. Four tests are appended at its
end, after `test_a_story_added_meanwhile_is_run_and_integrated`. One import may be added at the top of the file
(`from concurrent.futures import ThreadPoolExecutor`, section 2.1); every other name the tests use is imported or
defined in the file today: `Held`, `HANG_GUARD`, `Steering`, `a_board`, `a_story`, `joined`, `playing`, `launched`,
`phases`, `run_rows`, `branch`, `merged_into_the_integration` (from `milestone_program.py`), `CardSeed`,
`TASK_PHASES` (from `wired.py`), `PlanWatchService`, `threading`, and the file's own `drive`, `of_a`, `of_m`,
`built_by`, `joining_a3`, `Answered`.

No file of `unlit/` changes. Nothing is added to `tests/fakes/`, `milestone_program.py` or `wired.py`. Nothing
stored changes shape.

Size: about 100 to 150 changed lines (card: about 220; aim at 300, stop above 400, name the count between 300 and
400).

## 2. Behavior the tests pin

Every test runs a fresh run through the file's `drive`. The engine is real, its lanes, `ReplanService` and
`PlanWatchService` wired as `bootstrap/` wires them; only the edges are faked (the scripted agent, the command runner,
the clock). `git` is real in the sandbox repository. No run in this card waits for the board: every replan reads a
sound board, so `w.replans()` is given no pause, and a run that waited would fail the test by `unscripted`, which is
the intended guard.

### 2.1 A card added after the last lane ended is run before Integrate (design lines 795, 576-579, 600)

Board: `a_board(a_story("A", "a1", "a2"))`; `pre = of_m(w)`; `built: list[Run] = []` (`Run` is imported in the file);
the engine is given `replans=w.replans()` and `integrations=built_by(w, built)`.

**The exact point.** Story `A` roots on `main`, so its lane never asks `pick(None)` (that is asked only before a
merged base, design lines 551-552). The first call `PlanWatchService.pick(watch, None)` of the run is therefore the
replan's step 2, made on a worker thread after the only lane has returned and before anything is integrated. The test
holds exactly that call:

- `held = Held(lambda _watch, subtask: subtask is None)`;
- `monkeypatch.setattr(PlanWatchService, "pick", held.before(PlanWatchService.pick))`. The lanes' `pick(subtask.id)`
  calls go straight through; only the first `pick(None)` is held, every later one goes straight on.

**How the run is driven.** `drive` calls `asyncio.run`, so it runs on a second thread:
`ThreadPoolExecutor(max_workers=1)` in a `with` block, `ran = pool.submit(drive, w, pre, integrations=built_by(w,
built), replans=w.replans())`. The test's own thread then:

1. asserts `held.entered.wait(HANG_GUARD)` is true;
2. while the run is held, records what the run has done so far: `launched(w) == ["a1", "a2"]` and
   `w.statuses()["a2"] == "done"` (the last lane has ended), and `built == []` (Integrate has not started);
3. adds `a3` with `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))`: only this thread changes the board,
   the run's threads being idle under the hold;
4. sets `held.go`; then `report = ran.result()` (any exception of the run is raised here).

The run must then:

- release the hold within `HANG_GUARD`: `held.released == [True]`;
- read drift at the held pick, plan again, and drive `a3` once, after `a2`: `launched(w) == ["a1", "a2", "a3"]` and
  the phases of `a3` in `phases(w)` are exactly `list(TASK_PHASES)`;
- complete all three in that order: `report["completed"] == [w.ids["a1"], w.ids["a2"], w.ids["a3"]]`;
- integrate only after `a3`, once, with `a3` as the story's tip: `len(built) == 1`,
  `merged_into_the_integration(w) == [branch(w, "a3")]`, `report["integrated"]["merged"] == [w.ids["A"]]`;
- end `done`: `run_rows(w) == ["started", "done"]`, and `w.statuses()["a3"] == "done"`.

### 2.2 With two lanes every card is driven once and the report carries all of them (design lines 795, 798, 593-606)

Board: `a_board(a_story("A", "a1"), a_story("B", "b1"))`; `pre = of_m(w, max_concurrent=2)`; `replans=w.replans()`.

The two lanes are ordered by two `threading.Event`s, `b_in_hand` and `added`, from inside the agents' phases with
`playing(w, calls={...})` (each effect runs on its lane's own thread before the agent answers):

- `("b1", "implement")`: sets `b_in_hand`, then appends `added.wait(HANG_GUARD)` to a list `waits`;
- `("a1", "implement")`: appends `b_in_hand.wait(HANG_GUARD)` to `waits`, then
  `joined(w, CardSeed("a2", parent="A", blocked_by=["a1"]))`, then sets `added`.

So `a2` joins the board while `b1` is in hand, and `b1` goes on only after the board change is complete: one card at
a time changes the board. Whichever lane starts first, both waits end true when the two lanes run side by side.

The run must:

- have run the lanes side by side: `waits == [True, True]`;
- launch each card once: `sorted(launched(w)) == ["a1", "a2", "b1"]`, and for each of the three titles its phases in
  `phases(w)` are exactly `list(TASK_PHASES)`;
- miss none in the report: `sorted(report["completed"]) == sorted(w.ids[t] for t in ("a1", "a2", "b1"))` and
  `len(report["completed"]) == 3` (no id twice);
- merge both stories, `A` with its new tip: `report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]` and
  `sorted(merged_into_the_integration(w)) == sorted([branch(w, "a2"), branch(w, "b1")])`;
- end `done`: `run_rows(w) == ["started", "done"]`.

### 2.3 A story run never plans again (design lines 593, 824)

Board: `a_board(a_story("A", "a1", "a2"))`, with `joining_a3(w)` (while `a1` is implemented, `a3` joins `A`, blocked
by `a2`). `steer = Steering(w)`, `answers: list[object] = []`; `drive(w, of_a(w), steer.supervisors,
replans=Answered(w, answers))`. The engine has a replan service; the run is a story run (`of_a`, a story id).

The run must:

- never call `replan`: `answers == []`;
- supervise once: `len(steer.stops) == 1`;
- build only what it planned: `"a3" not in launched(w)`, `report["completed"] == [w.ids["a1"], w.ids["a2"]]`,
  and `a3` is left as it was added: `w.statuses()["a3"] == "todo"`;
- end `done`: `run_rows(w) == ["started", "done"]`.

This differs from the existing `test_a_story_run_given_replans_does_not_plan_again`, which looks at the keywords of
`supervise` (no watch); this one looks at the replan service itself (never called) and the board card left alone. The
existing test is not edited.

### 2.4 An engine with no replans plans once (design line 593)

Board and change as 2.3 (`joining_a3(w)`). `steer = Steering(w)`; `report = drive(w, of_m(w), steer.supervisors,
replans=None)`, the keyword written out in the call, so the test says in so many words that the engine is built with
no replan service (`drive` builds `w.engine(supervisors, workflow_digests, integrations)`, design 6.2's
`replans: ReplanService | None = None`).

The run must:

- supervise once: `len(steer.stops) == 1`;
- not drive the card added meanwhile: `"a3" not in launched(w)` and `phases(w).count(("a3", "implement")) == 0`;
- complete and integrate the plan it started with: `report["completed"] == [w.ids["a1"], w.ids["a2"]]`,
  `merged_into_the_integration(w) == [branch(w, "a2")]`;
- leave `a3` as it was added: `w.statuses()["a3"] == "todo"`;
- end `done`: `run_rows(w) == ["started", "done"]`.

This differs from the existing `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch` (keywords of
`supervise`) by counting the rounds through the stop each round is handed and by pinning the integration of the old
plan; the existing test is not edited.

## 3. Tests

All four are **integration** tier (`docs/project/testing.md` section 3.2): each drives one use case, a run, through
the real engine and the services behind it, wired as `bootstrap/` wires them, with fakes only at the edges. They live
in `test_milestone_engine_service.py` because that file owns the engine's behavior and holds the helpers they need.

| Test | Proves |
|---|---|
| `test_a_card_added_after_the_last_lane_ended_is_run_before_integrate` | 2.1 (takes `monkeypatch`) |
| `test_with_two_lanes_every_card_is_driven_once_and_the_report_carries_all_of_them` | 2.2 |
| `test_a_story_run_never_plans_again` | 2.3 |
| `test_an_engine_with_no_replans_plans_once` | 2.4 |

Conventions of the file hold: no docstrings on tests, no `#` comments, no sleeps, no wall-clock assertions; waits
only on an event, at most `HANG_GUARD`, each asserted true; one board change at a time; `w.ids` keys as titles. Run
them with `uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py -k
"last_lane_ended or two_lanes or never_plans_again or no_replans_plans_once"`, then the whole file, `uv run ruff check`
and `uv run xarch check --strict`.

## 4. Out of scope

- The first part of 4.10 (card `c194640f`, already on this branch): a card canceled before it starts, a card inserted,
  a story added meanwhile.
- Any change to `unlit/`. If a test of this card fails, that is a defect of an earlier card (4.1 to 4.10): **stop**,
  report the test and what it shows, and do not edit `unlit/` or loosen the assertion.
- Editing or removing the two existing near-twins (`test_a_story_run_given_replans_does_not_plan_again`,
  `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch`).
- What a round hands to the next (checkpoints, carried outcomes): card 4.11 and later. Waits for an unsound board,
  refusals, pauses and cancels during a wait, cards canceled or edited while built: other cards of story 4.
- New helpers in `milestone_program.py`, `wired.py` or `tests/fakes/`; any stored shape, event kind, status, command,
  option or exit code; `pyproject.toml` and `uv.lock`.

## 5. Risks for the planner

- 2.1: `Held.before` hands `when` the bound method's arguments, `self` first: the lambda takes two parameters. The
  monkeypatch must be set before `pool.submit`. Never call `joined` before `held.entered` is true, and never wait on
  `ran.result()` before `held.go` is set (that would hang until `HANG_GUARD`, then the test fails on
  `held.released`). If `held.entered.wait(HANG_GUARD)` is false, the run never asked `pick(None)`: that is a finding
  to report (the loop did not plan again after the last lane), not an assertion to change. Set `held.go` in a
  `finally` so a failed assertion at the hold does not leave the run thread waiting.
- 2.1: a name that is not a lowercase title is not counted by `launched`; `a3` is lowercase.
- 2.2: `a2` must be added by `a1`'s effect only, and `b1`'s effect must not touch the board. The order of
  `report["completed"]` and of the merges between `A` and `B` is lane order and is asserted as a set; the order of
  `report["integrated"]["merged"]` is the engine's level-then-board order (`A` first, as in 4.10's story test); if the
  run lists it otherwise, that is a finding to report.
- 2.2: two stories with no blocker write different files in the sandbox, so their integration does not conflict (as in
  `test_a_story_added_meanwhile_is_run_and_integrated`); do not set `BOTH_WRITE`.
- 2.3 and 2.4: `joining_a3` keys its call by `a1`'s title, which `w.ids` holds when it is called; call it before
  `drive`.
- `xarch` `no-duplicates`: 2.3 and 2.4 share their setup; if four equal statements appear in both, fold them into a
  parametrized test or a small helper in this file, keeping the two test names.
