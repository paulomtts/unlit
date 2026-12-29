# 4.17 runs: every milestone run follows its board — design spec

> Decision of the manager (2026-12-29), wins over every other text: this card also changes ONE test helper, `drive` in `tests/modules/runs/application/services/test_milestone_engine_service.py`. It passes its `replans` straight to `w.engine(...)`, also when it is `None`, so that a test asking for no replans really gets none now that the wired engine has one by default. Its docstring follows. No assertion and no other test in that file changes; `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch` and `test_an_engine_with_no_replans_plans_once` must pass as they are. If `Wired.engine` cannot tell "none given" from `None`, give it a sentinel default in `wired.py`.

Card `dde405f9` (plan card 4.15 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`, line 825). Kind: behavior. Plan-Key `live-board-3/wiring`. Estimate about 180 counted lines.

## 1. Goal

Every milestone run plans again when its board changes: `unlit run --milestone`, each milestone of
`unlit run --board`, a detached milestone run and `unlit resume` of a milestone (attached or `--detach`). Story runs
and card runs still plan once. The replan service exists already (`ReplanService`, `PlanWatchService`); the engine
already accepts it (`MilestoneEngineService(..., replans=None)`). This card only wires it in `bootstrap/` and makes the
test program build the same wiring by default.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-SCOPE`: every milestone run has the feature; a story run and a card run plan once. | design `2026-12-28-live-board-3-design.md` l.227 |
| `R-SAME`: no event kind, run status, command, exit code or stored field changes; a run whose board did not change writes the rows and events it writes today (two exceptions, both owned by other cards: a resumed story on a merged base whose first card is finished builds no base; a story a kill left `started` with every card built is written `done`). | design l.228 |
| D6: `bootstrap/` gives the engine the replan service; nothing is opt-in at the command line; in code it is opt-in by wiring (`replans=None` behaves as before). Cost: one more read of the milestone's tree before each card starts. | design l.384-388 |
| 8.1: `tests/modules/runs/application/wired.py` — `Wired.engine` builds the engine with a `ReplanService`, as `bootstrap/` does. | design l.756 ff. (table row "wired.py") |
| 6.3 "A board run": each milestone of a board run plans again by itself in the one event loop; `LiveBoardService`, `BoardPreflightService`, `BoardMilestoneService`, `BoardRunService` are not changed; the replan does not take `MilestoneRunService._starting`. | design l.623 ff., paragraph "A board run" |
| 6.3 "Replan loops that make no progress": a second round needs a second change by a person; no write of the run is drift. | design §6.3, last paragraph |
| Plan card 4.15: `milestone_preflights` built before `engine`; nothing else moves; the engine object is the one `MilestoneRunService`, `StoryRunService`, `DetachRunService` and the board run share. | plan l.825-845 |
| Card rules: no `#` comments; docstrings state the contract only; tests run real wiring and fake only edges; no sleeps or wall clock; nothing added to `tests/fakes/`; nothing stored changes shape; stop at more than 400 changed lines. | card description, "Rules" and "Safety" |

Where the card differs from the plan or the design, the card is right.

## 3. Observable behavior

### 3.1 Production wiring (`unlit/bootstrap/app.py`, `_runs`)

- B1. The engine every milestone run uses holds
  `ReplanService(milestone_preflights, ports.board, ports.records, asyncio.sleep, PlanWatchService, clock)`.
  `milestone_preflights` is the same `MilestonePreflightService` object `MilestoneRunService` and
  `DetachRunService` already receive; it is now built before the engine. No other statement of `_runs` moves, is
  added or removed, besides the two imports (`ReplanService`, `PlanWatchService`).
- B2. One engine object, so: an attached milestone run, each milestone of a board run (through
  `milestones.run_async` → `BoardMilestoneService`), a detached milestone run, and `unlit resume` of a milestone run
  (attached or `--detach`) all replan.
- B3. A story run keeps planning once: the engine already drops replans when `config.story_id` is set
  (`milestone_engine_service.py` l.355, l.378). Nothing changes there. A card run does not use the engine.
- B4. A milestone run whose board does not change during the run (R-SAME): the same run rows, story rows, subtask
  rows, events, comments, report and exit code as today. The only difference is one more read of the board before
  each card; that read writes nothing.
- B5. A milestone run whose board gains a card in a running story while the run is live: the card is planned,
  launched once and built, and its id is in the `done` report's `completed`.
- B6. No new command, option, exit code, event kind, run status, field, table or migration.

### 3.2 Test program (`tests/modules/runs/application/wired.py`)

- W1. `Wired.engine(supervisors=None, workflow_digests=None, integrations=None, replans="wired")`:
  `replans` is typed `ReplanService | None | Literal["wired"]`. `"wired"` (the default) builds `self.replans()`, the
  replan `bootstrap/` builds (its pause `unscripted(self)`, so a run that waits for its board in a test that scripted
  no wait fails that test). An explicit `ReplanService` is used as given. An explicit `None` builds an engine with no
  replan, as today.
- W2. `Wired.milestone_runs(supervisors=None, replans="wired")` hands `replans` to `self.engine(supervisors,
  replans=replans)`.
- W3. `Wired.board_runs(statuses=None, pause=None, replans="wired")` hands `replans` to
  `self.milestone_runs(replans=replans)`.
- W4. Every other builder of `Wired` that calls `engine()` or `milestone_runs()` with no `replans` (`story_runs`,
  `resumes`, the detached builders) gets the wired replan, as `bootstrap/` does.
- W5. The docstrings of `engine`, `milestone_runs` and `board_runs` say what each default and `None` mean; the
  current "none when none is given" is replaced.
- W6. `Literal` joins the existing `from typing import Any` import.

### 3.3 Error paths

- E1. A replan that has to wait for its board in a test built through `Wired` with no scripted pause fails that test
  (via `unscripted`), never hangs the suite.
- E2. A run driven through the real controller (`w.runs`, built by `bootstrap/`) pauses with the real
  `asyncio.sleep`. The new `test_run.py` case must therefore change the board only in a way the replan accepts at
  once (a valid card added under a running story), so no wait happens.
- E3. Nothing in this card adds an error type, a refusal or a message.

## 4. Tests

| # | Test | File | Tier | Why this tier |
|---|---|---|---|---|
| T1 | `test_a_milestone_run_takes_a_card_added_while_it_runs` (name free; one case): through `w.runs.run(StartRun(RunMilestone(w.ids["M"], PREFIX), ...))`; board `a_board(a_story("A", "a1", "a2"))` of `milestone_program.py`; from `("a1", "implement")` an effect calls `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))`; the answer is `RunReported` and its report's `completed` contains `w.ids["a3"]` (the id `added` gave, put in `w.ids` by `joined`, never `card(n)`); `a3` is launched once (count its phases with `phases(w)`). | `tests/modules/runs/application/test_run.py` | Integration | Proves B1/B2 through the real controller and the real `bootstrap/` wiring, the only place that shows production gets the replan. |
| T2 | `test_a_board_run_takes_a_card_added_inside_a_running_milestone`: a board run (`run_board(w)` over `w.board_runs()`); from an agent phase of a card of Milestone 1 an effect calls `joined(w, <new subtask under that milestone's story>, prefix=a_prefix(milestone(w, 1)))`; the payload's `ok` is true, `changes` is empty, and the new card is built (in Milestone 1's entry or run as completed, read from the store or report). | `tests/modules/runs/application/services/test_board_run_service.py` | Service (application, wired) | Proves 6.3 "A board run": a milestone inside a board run replans by itself and the board loop sees no change (`changes` empty). |
| T3 | Every existing test of the files named in §6, unchanged. | the named files | as they are | Proves B4/R-SAME and W1-W4: they now all run with the wired replan. |

Test rules: the board change is made from inside an agent's phase with `playing(w, calls={(title, phase): effect})`
(keyed by titles `w.ids` holds when `playing` is called); only one card changes the board at a time; no sleep, no
wall clock; with two lanes, order them with `Held` or an event set by another phase, waited at most `HANG_GUARD`,
and assert it was set. `test_board_run_service.py`'s own `a_board` seeds `Milestone n` / `Story n` /
`Story n subtask 1`; T2 uses those titles (`CardSeed("Story 1 subtask 2", parent="Story 1")` or similar) and imports
`playing`, `joined` (and `phases` if used) from `tests/modules/runs/application/services/milestone_program.py`. The
new worktree must be held: `joined` registers it under the prefix it is given, which is why the prefix must be
`a_prefix(milestone(w, 1))`.

## 5. The engine test's `drive` helper (part of this card)

`tests/modules/runs/application/services/test_milestone_engine_service.py` `drive(...)` (l.152-165) calls
`w.engine(supervisors, workflow_digests, integrations)` — with no `replans` — whenever its own `replans` is `None`,
its default. After W1 that call would build the wired replan. The plan critic applied W1 and ran the file: two
existing tests fail, `test_a_milestone_run_without_replans_is_supervised_once_with_no_watch` (l.1609, asserts `a3` is
not launched and no `watch`) and `test_an_engine_with_no_replans_plans_once` (l.1778, `drive(..., replans=None)`).
Both mean "no replans", which the card itself requires to keep its meaning ("`replans=None` must still mean no
replans").

- D1. So this card also changes that one helper: `drive` hands its `replans` straight on,
  `engine = w.engine(supervisors, workflow_digests, integrations, replans)`, and its docstring says no replan is built
  when none is given. Every call of `drive` keeps its meaning: with no `replans` or with `replans=None` it builds no
  replan, as today; with a replan it passes that replan, as today. No test, no assertion and no other line of the file
  changes.
- Why this is in scope: it is a fifth file beside the card's four, but it is the obvious fix of a helper whose meaning
  the card's own wiring change would otherwise alter (`CLAUDE.md`: an obvious, fixable issue is fixed). It works
  around no failing test: no expectation is touched, and the helper keeps the contract it has today. About 4 lines.
- If any test of that file still fails after D1, stop and report which test and what it shows.

Other callers to watch (they now replan; one more board read per card, which must not change rows or events):
`test_resume_after_an_edit.py` (many `w.milestone_runs(...).run(...)`), `test_resume.py`, `test_missed_marks.py`,
`test_milestone_run_service.py`, `test_board_run_service.py`, `test_run.py` (its `a clean milestone run is reported`
row compares the whole report and now runs with the real `asyncio.sleep` pause), `test_wired.py` l.209-212.

## 6. Out of scope

- `LiveBoardService`, `BoardPreflightService`, `BoardMilestoneService`, `BoardRunService` (6.3 "A board run").
- `MilestoneEngineService`, `ReplanService`, `PlanWatchService`, `SuperviseService`, `LaneService`,
  `MilestonePreflightService` (card 3.2 only), `models.py`, `runstore/domain/`, and every file the card lists as not
  to be edited.
- The README text of design 8.1 and the two R-SAME exceptions: sibling cards.
- Card 4.18 (plan 4.16): tests of renames, merged bases and a cancellation over whole runs.
- Any CLI option, `pyproject.toml`, `uv.lock`, `tests/fakes/`, `tests/architecture/`, `architecture/`, `ruff.toml`,
  `tests/recordings/`.
- Every line of `test_milestone_engine_service.py` other than `drive`'s body and docstring (see §5).

## 7. Handoff to the planner

Plan file: `docs/superpowers/plans/` per the writing-plans format, header and Global Constraints copied from §2.
Suggested tasks (each green on its own, TDD):

1. **Wiring of the test program** — `wired.py` W1-W6 and `drive` D1 (§5). Then run, one file at a time:
   `test_wired.py`, `test_milestone_engine_service.py`, `test_milestone_run_service.py`, `test_resume.py`,
   `test_resume_after_an_edit.py`, `test_missed_marks.py`, `test_board_run_service.py`, `test_run.py`.
   Any failure: stop and report.
2. **Board run takes an added card** — T2 first (it passes after task 1, since `w.board_runs()` now carries the
   replan; write it, run it, confirm it fails with `replans=None` handed to `board_runs` if a red step is wanted,
   then with the default).
3. **Production wiring** — T1 first (fails today: `a3` is not in `completed`), then the `app.py` change B1, then T1
   passes; rerun `test_run.py`.

Then `uv run ruff check` and `uv run xarch check --strict`. Never the whole suite or a whole folder inside a step.

Review Focus candidates for the plan: (a) a run whose board did not change still matches every exact-row test
(B4); (b) `replans=None` still means no replan at every level (W1-W3); (c) a story run through the wired engine still
plans once (B3); (d) the real-controller test never reaches `asyncio.sleep` (E2); (e) the board run's
`changes` stays empty when only a milestone's inside changes (T2).

Size check: `git diff -M --numstat` (plans and specs not counted); aim 300, stop above 400.
