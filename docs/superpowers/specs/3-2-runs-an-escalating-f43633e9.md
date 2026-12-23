# 3.2 runs: an escalating lane leaves the run's stop alone: design

Card `f43633e9` (milestone M08 run ergonomics, story 3 "A stuck story stops alone"). Blocked by card `48b536b0`
(3.1, merged on this branch as `c2dde878`: the graph withholds only the dependents of a failed node). Parent spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`, called **RCD** below; parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, called **RCP** below. Neither file is in this
checkout's tree: read them with `git show docs/m08-recut-spec:<path>`.

## 0. Step limit (read first)

In EVERY step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit and the whole suite with
the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only:

- `uv run pytest -q -n 4 tests/modules/runs/application/services/test_lane_service.py tests/modules/runs/application/services/test_base_only_lane_service.py tests/modules/runs/application/services/test_supervise_service.py tests/modules/runs/application/services/test_milestone_run_service.py tests/modules/runs/application/services/test_milestone_engine_service.py`
  (about five minutes on four workers; these five files are the whole blast radius, see section 4)
- `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. Reviewer: do not run the suite either. The plan must open
with this exact first line:

`STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 1. Goal

A lane that escalates (a subtask's drive answered `escalated`, or its merged base failed) no longer fires the run's
`StopSignal`. Its siblings keep running to their own end; only its dependents wait, which the graph already does
since card 3.1. `unlit pause`, `unlit cancel` and an unexpected error inside a lane still stop the whole run.

Today three calls fire the stop on an escalation:

- `unlit/modules/runs/application/services/lane_service.py:193`, `_build_base`, `except BaseFailed` after the
  `if error.stopped` raise: `stop.trigger(story_id)`;
- `lane_service.py:229`, `_run_subtask`, `if result.status == "escalated"`: `stop.trigger(story_id)`;
- `unlit/modules/runs/application/services/base_only_lane_service.py:80`, `except BaseFailed` after the
  `if error.stopped` raise: `stop.trigger(story.id)`.

The two calls that stay are `lane_service.py:151` (`LaneService.run`, `except Exception`) and
`base_only_lane_service.py:93` (`BaseOnlyLaneService`, `except Exception`).

## 2. Inherited constraints

- RCD 6.1 (lines 132-140): a story is stuck when its lane escalated (a subtask's walk ended `escalated`, or its
  merged base failed); the stories that do not depend on it keep running and keep starting; its dependents never
  start in this run; `unlit pause`, `unlit cancel` and an unexpected error in a lane (an exception that is not an
  escalation the walk reported) stop the whole run as before.
- RCD 6.2 (lines 144-145): `LaneService` and `BaseOnlyLaneService` no longer call `stop.trigger` when a drive answers
  `escalated` or a base fails. The call stays in the `except Exception` path of `LaneService.run`.
- RCD 6.2 (lines 148-149): nothing else changes: `collect_outcomes` marks the first escalation `primary`, the engine
  ends the run `escalated` when any lane escalated.
- RCD 6.4 (lines 166-167): a cause that hits every story now escalates each story on its own; each resumes from its
  own checkpoint. (No code in this card: it is the consequence the tests of section 5 show for two stories.)
- RCD 6.3 (lines 157-162): the end-to-end proof through the controller is card 3.3's, not this card's.
- RCP Task 3.2 (lines 296-318): files, produced interface, the tests and renames of section 5, the "Fails with" and
  the commit message.
- RCP Global Constraints (lines 20-42), each binding on this card:
  - one card, at most about 300 changed lines of code and tests; green on its own;
  - the three gates green (run by the verify step, see section 0);
  - `uv run xarch where <path>` before creating or moving a file (this card creates and moves none);
  - no `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only, and each
    touched docstring is updated to the new contract;
  - tests run real code and fake only the edges; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards
    and `tests/architecture/` are not edited;
  - nothing under `tests/scenario/` is edited; no workflow digest change; `SCHEMA_VERSION` stays 1;
  - temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`;
  - a renamed test: update every row of `docs/project/engine-test-map/` that names it, in this card;
  - no test asserts on the wall clock; only `wait_until` (`tests/modules/runstore/wait.py`) waits on a deadline.
- Commit message: `feat(runs): a story that escalates stops alone` (RCP line 318), with the `Plan-Hash` trailer the
  card branch needs.

## 3. Observable behavior

### 3.1 `LaneService.run`

1. **A failed base** (`BaseFailed` with `stopped=False`): the story is recorded `escalated`, the base-failed comment
   is posted on the story card, `LaneEscalated` is raised with no subtask, `failed_phase="base"` and the failure's
   detail, exactly as today. The stop is left as it was: `stop.triggered` and `stop.primary` are unchanged by the
   call (on a fresh signal: `False` and `None`).
2. **An `escalated` drive**: the subtask and the story are recorded `escalated`, the escalation comment is posted on
   the subtask card, `LaneEscalated` is raised at the drive's phase, exactly as today. The stop is left as it was.
   This holds for a merged story whose base was built first (the outcome still carries the base).
3. **Any other `Exception`** (the `except Exception` path, a base's non-`BaseFailed` error included): unchanged, the
   stop is triggered for the story (`stop.triggered is True`, `stop.primary` the story's id when it was the first).
4. A `stopped` drive, a stopped base resolver, a stop already fired before the base or a subtask, and a
   `BaseException` that is not an `Exception`: unchanged.

### 3.2 `BaseOnlyLaneService.run`

1. **A failed base** (missing tip, red suite, conflict with no resolver): the base-failed comment is posted on the
   story card and `LaneEscalated` is raised with `failed_phase="base"` and the failure's detail, exactly as today.
   The stop is left as it was. A flush of that comment failing other than on the board still raises `LaneEscalated`
   with no phase; whether that path fires the stop is unchanged by this card (it is not the `BaseFailed` call).
2. **Any other `Exception`**: unchanged, the stop is triggered for the story.

### 3.3 `SuperviseService.supervise` (through the real lanes and the real graph)

1. A lane that escalates does not stop a sibling that is running: the sibling drives every remaining subtask and
   ends `done`; its stored rows are `done`.
2. A lane that escalates does not stop a sibling that has not started yet and does not depend on it: that sibling
   starts when its blockers answered (and, under a shared slot budget, when it gets a slot) and runs to its end.
3. The escalated story's dependents, direct or not, never start and are collected `pending` (the graph's rule, card
   3.1; unchanged here).
4. A stop fired by a pause, a cancel or an unexpected lane error still ends a lane that waits for a slot as
   `stopped`, and still parks a running lane at its agent.
5. The outcomes are still `collect_outcomes` over the graph's answers; the first escalation is still `primary` on its
   outcome (independent of the stop).

### 3.4 What a person sees on a run (consequences, through the engine)

- A run with two independent stories where one escalates: the other one finishes, gets its own done comments, and
  the run ends `escalated` without a `parked:` entry for it in the run-end comment. Its report's `stopped` is `[]`.
- A pause or cancel asked while a lane escalates still ends the run as that control (`escalated` with
  `control: "pause"`, or `canceled`), provided the control reached the run's stop before the sibling started. A
  control that lands later does not undo the sibling's work already done.

### 3.5 Docstrings (contract text)

- `LaneService.run` (`lane_service.py:88-91`, `:100-103`): "A failed base triggers the stop for the story, records
  ..." becomes "A failed base leaves the stop as it was, records ..."; "An `escalated` drive triggers the stop for the
  story, records it ..." becomes "An `escalated` drive leaves the stop as it was, records it ...". The `except
  Exception` paragraph (line 108) keeps "triggers the stop for the story".
- `BaseOnlyLaneService.run` (`base_only_lane_service.py:53-57`): "A failed base triggers the stop for the story,
  posts ..." becomes "A failed base leaves the stop as it was, posts ...". "Any other `Exception` triggers the stop"
  stays.
- `SuperviseService.supervise` (`supervise_service.py:54-57`): "A lane's exceptions pass to the graph unchanged: an
  escalation or a stop keeps every story behind it from starting" becomes a statement that a lane's exceptions pass
  to the graph unchanged, an escalated or stopped lane keeping only the stories that depend on it, directly or not,
  from starting, while every other story still starts and runs; a pause, a cancel or an unexpected lane error fires
  the run's stop, which ends the lanes that have not finished as `stopped`. The rest of the paragraph (the
  `BaseException` and cancellation sentence) stays. The class docstring (lines 19-29) speaks of the stop only for
  slot waits and abort: it stays.

## 4. Blast radius (measured)

The spec author removed the three calls of section 1 in a scratch copy and ran the five files of section 0 (then
reverted; nothing of it is committed). Exactly these 17 cases failed, all in the five files; 423 passed. Every one of
them is handled in section 5. `test_run.py`, `test_resume.py`, `test_pause.py`, `test_cancel.py`,
`test_board_run_service.py` and `test_story_run_service.py` passed with the change.

| File | Test (params) | Why it fails |
|---|---|---|
| `test_lane_service.py` | `test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase` | asserts `(True, S)` |
| `test_lane_service.py` | `test_a_failed_base_escalates_the_story_at_base` [a missing tip, a red suite] | asserts `(True, J)` |
| `test_lane_service.py` | `test_an_escalation_after_the_base_keeps_the_base_on_its_outcome` | asserts `(True, J)` |
| `test_base_only_lane_service.py` | `test_a_failed_base_escalates_at_base_and_triggers_the_stop` [3 params] | asserts `(True, rig.j)` |
| `test_supervise_service.py` | `test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` | B's hold waits for a pause that never comes; B escalates with an `AssertionError` after the 30 s hang guard |
| `test_supervise_service.py` | `test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots` | asserts `x_stop.primary == X` |
| `test_supervise_service.py` | `test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` [an escalation] | the escalation no longer fires the stop; N's hold hangs |
| `test_supervise_service.py` | `test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` [2 params] | asserts `stop.primary == A` |
| `test_milestone_run_service.py` | `test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked` | B's implement waits for a pause that never comes |
| `test_milestone_run_service.py` | `test_a_pause_or_cancel_ends_the_run_before_integrate` [escalation-under-pause, cancel-with-an-escalated-lane] | `launched` is `["a1", "b1"]`, not `["a1"]`: B (one slot, `max_concurrent=1`) starts after A's escalation because the control asked in a1's review has not reached the stop yet |
| `test_milestone_engine_service.py` | `test_an_escalated_lane_comments_only_its_subtask_and_the_milestone` [posted, refused] | B now runs and posts its own done comments (and, under the refused board lock, more warnings) |

## 5. Tests

All tests are in the existing files below; no file is created. Every test runs the real lane, graph, recorder and
comment code and fakes only the edges already faked in its file. Tier: the application-service tier
(`tests/modules/runs/application/services/`), because the behavior is the contract of three application services and
the engine services that compose them; the graph's withholding is card 3.1's adapter test and the controller-level
proof is card 3.3's.

### 5.1 `tests/modules/runs/application/services/test_lane_service.py`

1. `test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase` is renamed
   `test_an_escalated_drive_escalates_at_its_phase_and_leaves_the_stop_alone`; its last stop assertion becomes
   `assert (stop.triggered, stop.primary) == (False, None)`. Everything else stays. **This is the "Fails with" test:**
   before the change it fails on `stop.triggered` being `True` (RCP: `assert stop.triggered is False`).
2. `test_a_failed_base_escalates_the_story_at_base` (both params): `(True, w.ids[J])` becomes `(False, None)`.
3. `test_an_escalation_after_the_base_keeps_the_base_on_its_outcome`: `(True, w.ids[J])` becomes `(False, None)`
   (an escalated drive after a built base).
4. Unchanged and must stay green, proving the kept path: `test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message`
   (`(True, w.ids[S])`) and `test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask`
   (`(True, w.ids[J])`).

### 5.2 `tests/modules/runs/application/services/test_base_only_lane_service.py`

1. `test_a_failed_base_escalates_at_base_and_triggers_the_stop` (three params) is renamed
   `test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone`; `(True, rig.j)` becomes `(False, None)`.
2. Unchanged and must stay green: `test_any_other_error_escalates_with_its_type_and_message_and_no_phase`
   (`(True, rig.j)`).

### 5.3 `tests/modules/runs/application/services/test_supervise_service.py`

1. `test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` is renamed
   `test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`. Board unchanged: A (`a1`), B
   (`b1`, `b2`), C (`c1`) blocked by A; `a1` plays `BLOCKED` and its hold waits for `b_running`. B's `b1` hold no
   longer registers a `Parking` agent: it only sets `b_running`. A hold on `b2` waits, with `wait_until`
   (`tests/modules/runstore/wait.py`), until `stored(w, lanes)["A"] == "escalated"`, so B provably still drives a
   subtask after A escalated. No wall-clock assertion. Expected:
   - outcomes `[lane_blocked(w, "A", "a1"), lane_done(w, "B", "b1", "b2"), LaneOutcome(kind="pending", story=w.ids["C"], level=1)]`;
   - `sorted(playing.driven) == ["a1", "b1", "b2"]`;
   - stored `{"A": "escalated", "a1": "escalated", "B": "done", "b1": "done", "b2": "done", "C": "pending", "c1": "pending"}`;
   - `(stop.triggered, stop.primary) == (False, None)`.
   Before the change this fails (B ends `stopped`); after it, it passes.
2. `test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots`: the stop assertion becomes
   `(x_stop.triggered, x_stop.primary, y_stop.triggered, y_stop.primary) == (False, None, False, None)`.
3. `test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` (both params):
   `assert stop.primary == w.ids["A"]` becomes `assert (stop.triggered, stop.primary) == (False, None)`.
4. `test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped`: the `an escalation` row can no longer fire the
   stop. It is replaced by a row `a lane error` whose `answer` is `lambda stop: stop.trigger(GHOST)` (what the
   `except Exception` path of another lane does) with no plays; F is then parked like under a pause. The parameters
   become `answer, primary, requested` with rows `("a lane error": trigger GHOST, GHOST, None)` and
   `("a pause": request pause, None, "pause")`; the outcomes' first entry is always `parked[0]`, and the last
   assertion is `(stop.triggered, stop.primary, stop.requested) == (True, primary, requested)`. The `plays` column
   goes. If F's walk under a triggered stop does not park before `mark_in_progress` exactly as under a pause, the
   plan states the observed `before_phase`; it must not hang.
5. Unchanged and must stay green: `test_a_lane_queued_on_a_slot_another_run_holds_ends_stopped_without_it` (its
   `an escalation` row already fires `stop.trigger(GHOST)` directly).

### 5.4 `tests/modules/runs/application/services/test_milestone_run_service.py`

1. `test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked` is renamed
   `test_a_lane_escalation_comments_its_subtask_and_its_sibling_runs_to_done`. `two_stories`, `max_concurrent=2`;
   `a1`'s review leaves a blocker after `b1`'s implement has started; `b1`'s implement no longer registers a
   `Parking` agent or waits for a pause. Expected: `report["escalated"] is True`, `report["stopped"] == []`,
   `"b1"` in `launched(w)` with every phase of `b1` walked, the escalation comment of `a1` and B's done comment(s)
   posted before the run-end comment (compared without depending on which lane posts first: sort the comments before
   the last, or sequence the two lanes with events), the run-end comment has no `parked:` line. The run-end
   comment's `total` is the one `ended(...)` computes for the report.
2. `test_a_pause_or_cancel_ends_the_run_before_integrate`, rows `escalation-under-pause` and
   `cancel-with-an-escalated-lane`: their expected values stay (`walked == ["a1"]`, run rows `started` then
   `escalated` or `canceled`, shape as today). What changes is the helper `run_asked_during_a_blocked_review`: after
   `ask(w, *commands)` inside a1's review it waits, with `wait_until`, until the run's stop has the request
   (`steer.stop.requested` is the last command asked, through a `Steering(w)` whose `supervisors` the helper passes
   to `run_milestone`), so the control has reached the stop before a1's lane escalates and B never starts. This pins
   RCD 6.1 line 139-140: a pause or cancel stops the whole run. `test_a_cancel_with_an_escalated_lane_lists_its_escalation`
   uses the same helper and must stay green.
3. Unchanged and must stay green: `test_an_escalation_stops_the_run_and_reports_its_level` (both params; B depends
   on A or A is done) and `test_two_escalations_in_one_tick_give_one_primary`.

### 5.5 `tests/modules/runs/application/services/test_milestone_engine_service.py`

1. `test_an_escalated_lane_comments_only_its_subtask_and_the_milestone` (both params): the board becomes one where B
   depends on A (`a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))`), so the escalated lane
   is still the only lane that posts and the expected comments and warnings stay exactly as today. The name stays.
   Rationale: the test pins which cards an escalation comments, not sibling behavior, which 5.3 and 5.4 pin.

## 6. Engine test map (`docs/project/engine-test-map/test_orchestrate.md`)

Every row naming a renamed test is updated in this card (rows checked by
`tests/architecture/test_map_rows_name_real_tests.py`):

- line 480 and line 500: `SU::test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` →
  `SU::test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`; line 500's note about the
  parked lane's agent held until the stop pauses a stand-in is rewritten: the running sibling now runs to its end and
  the dependent stays `pending` (RCD 6.1); the am behavior of parking running lanes is a deviation written by story
  12 (RCD 15, item 3).
- line 484: `row \`an escalation\`` → `row \`a lane error\``.
- line 514 and line 520: `BO::test_a_failed_base_escalates_at_base_and_triggers_the_stop` →
  `BO::test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone`; line 520's note "the escalation ... and the
  stop" becomes "the escalation ..., the stop left alone".
- line 576: `MN::test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked` →
  `MN::test_a_lane_escalation_comments_its_subtask_and_its_sibling_runs_to_done`; verdict `moved` becomes `reshaped`
  with a note that the sibling is no longer parked (RCD 6.1).
- line 875: `LS::test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase` →
  `LS::test_an_escalated_drive_escalates_at_its_phase_and_leaves_the_stop_alone`; "the stop triggered for the story"
  → "the stop left alone".

After editing, `grep -rn` the map folder for each old name: none may remain. Plans and specs under
`docs/superpowers/` that name the old tests are history and stay.

## 7. Error paths and edge inputs

- A base failed because its resolver was stopped (`BaseFailed.stopped`): still `LaneStopped`, the stop untouched
  (unchanged, `test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated`).
- Two stories escalate at once: neither fires the stop; `collect_outcomes` still names one `primary`
  (`test_two_escalations_in_one_tick_give_one_primary` stays green).
- An escalation under a shared slot budget: the other call keeps its slots and runs (5.3 item 2).
- An escalation while another lane waits for a slot: that lane now gets the slot and runs; only a pause, a cancel or
  a lane error ends the wait as `stopped` (5.3 item 4).
- An escalation followed by an unexpected error in another lane: the error's lane fires the stop as before, and any
  lane still running is parked (unchanged code path; `test_any_error_inside_a_subtask_...` pins the trigger).

## 8. Out of scope

- `unlit pause`, `unlit cancel` and an unexpected lane error still stop the whole run: no change to them.
- `collect_outcomes`, how the engine ends the run, the run-end comment's composition, `StopSignal` itself: no change.
- `GraphRunner` / `GrafoGraphRunner` withholding: card 3.1 (done).
- The end-to-end proof through the controller (`test_run.py`, `test_resume.py`): card 3.3.
- The deviation section "A story that escalates stops alone" in `docs/project/engine-deviations.md`: story 12
  (RCD 15, item 3).
- The recorded scenarios that pin `am`'s parking: not edited (RCD 6.3 lines 161-162).
- Story 11 later edits `lane_service.py` for missed marks: nothing of it here.

## 9. Size

Production: three deleted lines and three docstring edits (about 15 lines). Tests: about 80 changed lines across five
files. Map: seven rows. Well under the 300-line limit.
