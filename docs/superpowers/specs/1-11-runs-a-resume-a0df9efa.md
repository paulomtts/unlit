# 1.11 runs: a resume opens a story again before it records the plan

Card `a0df9efa`, parent milestone `580241cd`, plan key `live-board-2/story-reopen`. Plan task A7. Parent design spec:
`docs/superpowers/specs/2026-12-27-live-board-2-design.md` on branch `docs/live-board-2-spec` (cited below as
"parent", by section and line). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md` on the same branch
(cited as "plan"). Where this card differs from the plan or the parent, the card is right.

## 1. Goal

A story whose card is `done` on the board and that holds a card still to build is `in_progress` on the board when a
resumed milestone run has recorded its run row, before the run records its plan rows and before any lane runs. A
board that refuses the write is a warning in the run's report, not a failure. A fresh run and a resumed story run
write no story.

Why before the plan rows: after a kill between the two writes, the next plan, a resume and a fresh run all read the
same open story (parent D5 rule 3, lines 275-278).

## 2. Inherited constraints

- `R-REOPEN` (parent §2, line 98): a card added under a `done` story is run, whoever closed the story and whenever:
  the story is opened on the board when the plan that holds the card is accepted.
- D5 rule 3 (parent lines 275-278): the run writes `in_progress` on that story's card "when the plan is accepted, and
  before its rows are recorded".
- D5 consequence (parent line 288): the story write is made by the engine, under the lease.
- §6.2 preflight (parent line 481): "The preflight still writes nothing." The write must not move into
  `MilestonePreflightService` or `unlit/modules/runs/domain/preflight.py` logic; that file only gains a field.
- §6.2 upkeep (parent lines 489-490): `reopen_stories(story_ids, root) -> list[str]` writes `in_progress` through
  `WorkflowSteps.set_card_status` (which rolls the milestone up); a board refusal is a warning.
- §6.2 engine (parent lines 553-554): `recorded`, on a resume of a milestone run, calls `reopen_stories(
  reopened_stories(pre.milestone_card), pre.root)` before `record_plan`. The card corrects the signature:
  `reopened_stories(pre.milestone_card, pre.plan)` (it exists in
  `unlit/modules/runs/application/logic/built_tree.py:20` with two arguments).
- §6.3 (parent line 590): the story write is one of the writers a concurrent board re-read must tolerate; pending work
  does not read it.
- Plan "Global constraints" (plan lines 32-58): gates `uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict` green after the card; at most about 300 changed lines and ten files; no `#` comments in
  `unlit/` or `tests/`; docstrings state the contract only; tests run real code wired by `bootstrap/`, only edges
  faked, nothing added to `tests/fakes/`; no wall-clock wait; no existing assertion edited; no edit of
  `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`; no new event kind, run status,
  command or exit code.

## 3. Behaviour

### 3.1 `RepositoryUpkeepService.reopen_stories`

File: `unlit/modules/runs/application/services/repository_upkeep_service.py`.

Signature: `reopen_stories(self, story_ids: Sequence[str], root: Path) -> list[str]`.

- For each id of `story_ids`, in the order given, it calls `WorkflowSteps.set_card_status(root, id, "in_progress")`
  once. The board writes the status and rolls it up the story's ancestors, so a `done` milestone over the story reads
  `in_progress` afterwards.
- A `CardStatusError` from one write becomes the warning `could not open story <id> again: <message>`, where
  `<message>` is `str(error)` (the board's message). The next id is still written.
- Any other exception (for example `ValueError` for a relative `root`) propagates unchanged; ids after it are not
  written.
- It answers the warnings in the order of `story_ids`, `[]` when there are none. An empty `story_ids` writes nothing
  and answers `[]`.
- Its docstring states this contract and only it.

### 3.2 `RecordedMilestoneRun.warnings`

File: `unlit/modules/runs/domain/preflight.py`.

- `RecordedMilestoneRun` gains a last field `warnings: tuple[str, ...] = ()`: what the recorded stage warned of, in
  order. Every existing construction stays valid (the field has a default).
- The class docstring names the field. Equality by value still holds.

### 3.3 `MilestoneEngineService.recorded`

File: `unlit/modules/runs/application/services/milestone_engine_service.py`.

- On a resume (`pre.resumed` set) of a run whose row names no story (`pre.run_record.config.story_id is None`): under
  the hold, after `record_run(pre.run_record)` and before `record_plan`, the engine calls
  `self._upkeep.reopen_stories(reopened_stories(pre.milestone_card, pre.plan), pre.root)`.
  - `pre.milestone_card` is the board's own tree as the preflight read it (card 1.6), so the ids are the stories that
    the board shows `done` and the plan shows `in_progress` (D5 rule 3), in board order.
  - The answer's warnings become `RecordedMilestoneRun.warnings`, as a tuple.
  - The refusals that today happen before this point (checkpoint mismatch, `RunIsLiveError`, `ClaimedError`, a run no
    longer resumable, a failed git refresh) still happen with no story written.
- On a fresh run and on a resumed story run, no story is written and `warnings` is `()`.
- A resume where no story is both `done` on the board and `in_progress` in the plan writes no story and yields
  `warnings == ()`.
- An exception from `reopen_stories` other than the warnings (anything not a `CardStatusError`) propagates from
  `recorded`'s entry, the hold is released, the run row stays recorded and no plan rows are written.
- The docstring of `recorded` says, in its resume paragraph, that the stories the board shows `done` and the plan
  shows `in_progress` are written `in_progress` between the run row and the plan, and that the yielded value carries
  the warnings of that write (empty on a fresh run and a story run).

### 3.4 `MilestoneEngineService.run`

- The report's `warnings` begins with `recorded.warnings`, in order, then the start flush's, the re-roll's, the lanes'
  in wave order, then the engine's comments', as today. This holds for every report shape (`done`, `escalated`,
  cancel, pause, Integrate escalation).
- The `run` docstring's sentence "Its `warnings` is one list: ..." begins with the recorded stage's.

## 4. Tests

Every test runs real code wired as `bootstrap/` wires it (`wired`, `a_board`, `a_story`, `added`, `marked`,
`playing`, `resumed`, `interrupted`, `killed_at_the_review`, `drive`, `events`, `written`, `stored`). Only edges are
faked. No test sleeps or reads the wall clock; stopping at a chosen point is done by entering `recorded(pre)` and
asserting inside its block, before `run` is called, or with the existing `Held`/`Steering` holds of
`tests/modules/runs/application/services/milestone_program.py`.

### 4.1 `tests/modules/runs/application/services/test_repository_upkeep_service.py` (service tier)

Service tier: `reopen_stories` is a service method over the real board port; the board and its roll-up are real.

1. `test_reopen_stories_writes_each_and_rolls_the_milestone_up`: a board with a milestone `M` `done` and two stories
   under it `done`, each with a `done` subtask (seed with `CardSeed(..., status="done")`; check how the real board
   rolls up before choosing the seeds). `reopen_stories([story 1, story 2], REPO)` answers `[]`; `w.statuses()` shows
   both stories `in_progress`, `M` `in_progress`, and the subtasks unchanged.
2. `test_a_refused_write_is_a_warning`: `reopen_stories([MISSING, story], REPO)` answers exactly
   `[f"could not open story {MISSING} again: no card, issue, or document with id {MISSING}"]`, and the real story
   still reads `in_progress` (the next id was written after the refusal).

### 4.2 `tests/modules/runs/application/services/test_milestone_engine_service.py` (service tier, engine wired)

Service tier: the engine is the unit under test; preflight, store, board and git are the real wired ones.

3. `test_a_resume_with_a_card_under_a_done_story_shows_the_story_in_progress_before_any_lane_runs`: start from a
   killed milestone run (for example `killed_at_the_review()`), then make a story `done` on the board with a card
   still to build under it (for example `marked(w, "B", "done")` with `b1` open, or a new card added with `added`
   under a story marked `done`). `pre = resumed(w)`. Inside `with w.engine().recorded(pre) as recorded:` and before
   any `run`: the story reads `in_progress` in `w.statuses()`, and `recorded.warnings == ()`. The order is pinned: at
   the moment of the board write, the run row is recorded and no `story_upsert` of this entry is yet written. Observe
   it with a spy that wraps the real `set_card_status` of the wired steps port (`w.app.ports.runs.steps`) through
   `monkeypatch`, records `(card_id, status, events-written-so-far kinds)` and then calls the real method, as
   `git_seen` does for git; assert the story's write sees `run_upsert` as the last event of this entry and no
   `story_upsert` after `before`.
4. `test_a_resume_with_no_such_story_writes_no_story`: `killed_at_the_review()` with no story `done`; take
   `w.statuses()` before; inside `recorded(pre)` the statuses are equal to those before, the spy of test 3 (or a
   statuses comparison alone) shows no `set_card_status` call for a story, and `recorded.warnings == ()`.
5. `test_a_fresh_run_and_a_story_resume_write_no_story`, parametrized:
   - `fresh`: a board with a story `done` on the board holding an open card; `of_m(w)`; entering `recorded` leaves the
     story `done`, `recorded.warnings == ()`.
   - `story resume`: `interrupted(w, story_id=w.ids["A"])` with a story `done` holding an open card; `resumed(w)`;
     entering `recorded` leaves the story statuses as they were and `recorded.warnings == ()`.
   If a seed makes the preflight refuse for an unrelated reason, choose the board so that it does not; the assertion
   is only "no story written".
6. `test_the_recorded_stages_warnings_come_first_in_the_report`: a run that produces another warning (for example
   `a_stale_story()` with its stale re-roll warning, or a refused start flush as in
   `test_a_start_flush_the_board_refuses_is_a_warning_and_the_run_goes_on`) is recorded through the real `recorded`,
   and `run` is given `dataclasses.replace(recorded, warnings=("could not open story X again: refused",))`; the
   report's `warnings[0]` is that text and the other warnings follow in their existing order. (Service tier: it pins
   the `run` contract of §3.4; producing a real board refusal between preflight and write would need a board that
   changes in the middle of `recorded`, which no edge allows.)

No existing test is edited. Existing resumes whose board has no `done` story with open work must still pass
unchanged; if one fails because the new write changes a status it asserts, stop and report it.

## 5. Out of scope

- Opening a story in a replan (card 4.11, plan §6.2 lines 561-562): `ReplanService` and the replan loop are not touched.
- Any change to the preflight's reading, `built_tree`, `reopened_stories` or the D11/D12 refusals (cards 1.6-1.10).
- New event kinds, run statuses, commands, exit codes; any edit of the files the milestone forbids (§2).
- A board comment or notice for the reopened story.

## 6. Stop conditions

- Stop, and say so, if the write would have to happen in the preflight: the preflight writes nothing.
- Stop if the change passes 300 changed lines (`git diff -M --numstat`), or if an existing test fails.

## 7. Size

Five files, all already present: `repository_upkeep_service.py` (~15), `milestone_engine_service.py` (~20 with
docstrings), `domain/preflight.py` (~3), `test_repository_upkeep_service.py` (~35), `test_milestone_engine_service.py`
(~130). About 210 lines.
