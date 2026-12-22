STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

## The spec

Copied verbatim from `docs/superpowers/specs/3-2-runs-an-escalating-f43633e9.md` (headings one level down).

## 3.2 runs: an escalating lane leaves the run's stop alone: design

Card `f43633e9` (milestone M08 run ergonomics, story 3 "A stuck story stops alone"). Blocked by card `48b536b0`
(3.1, merged on this branch as `c2dde878`: the graph withholds only the dependents of a failed node). Parent spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`, called **RCD** below; parent plan:
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, called **RCP** below. Neither file is in this
checkout's tree: read them with `git show docs/m08-recut-spec:<path>`.

### 0. Step limit (read first)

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

### 1. Goal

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

### 2. Inherited constraints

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

### 3. Observable behavior

#### 3.1 `LaneService.run`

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

#### 3.2 `BaseOnlyLaneService.run`

1. **A failed base** (missing tip, red suite, conflict with no resolver): the base-failed comment is posted on the
   story card and `LaneEscalated` is raised with `failed_phase="base"` and the failure's detail, exactly as today.
   The stop is left as it was. A flush of that comment failing other than on the board still raises `LaneEscalated`
   with no phase; whether that path fires the stop is unchanged by this card (it is not the `BaseFailed` call).
2. **Any other `Exception`**: unchanged, the stop is triggered for the story.

#### 3.3 `SuperviseService.supervise` (through the real lanes and the real graph)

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

#### 3.4 What a person sees on a run (consequences, through the engine)

- A run with two independent stories where one escalates: the other one finishes, gets its own done comments, and
  the run ends `escalated` without a `parked:` entry for it in the run-end comment. Its report's `stopped` is `[]`.
- A pause or cancel asked while a lane escalates still ends the run as that control (`escalated` with
  `control: "pause"`, or `canceled`), provided the control reached the run's stop before the sibling started. A
  control that lands later does not undo the sibling's work already done.

#### 3.5 Docstrings (contract text)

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

### 4. Blast radius (measured)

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

### 5. Tests

All tests are in the existing files below; no file is created. Every test runs the real lane, graph, recorder and
comment code and fakes only the edges already faked in its file. Tier: the application-service tier
(`tests/modules/runs/application/services/`), because the behavior is the contract of three application services and
the engine services that compose them; the graph's withholding is card 3.1's adapter test and the controller-level
proof is card 3.3's.

#### 5.1 `tests/modules/runs/application/services/test_lane_service.py`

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

#### 5.2 `tests/modules/runs/application/services/test_base_only_lane_service.py`

1. `test_a_failed_base_escalates_at_base_and_triggers_the_stop` (three params) is renamed
   `test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone`; `(True, rig.j)` becomes `(False, None)`.
2. Unchanged and must stay green: `test_any_other_error_escalates_with_its_type_and_message_and_no_phase`
   (`(True, rig.j)`).

#### 5.3 `tests/modules/runs/application/services/test_supervise_service.py`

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

#### 5.4 `tests/modules/runs/application/services/test_milestone_run_service.py`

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

#### 5.5 `tests/modules/runs/application/services/test_milestone_engine_service.py`

1. `test_an_escalated_lane_comments_only_its_subtask_and_the_milestone` (both params): the board becomes one where B
   depends on A (`a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))`), so the escalated lane
   is still the only lane that posts and the expected comments and warnings stay exactly as today. The name stays.
   Rationale: the test pins which cards an escalation comments, not sibling behavior, which 5.3 and 5.4 pin.

### 6. Engine test map (`docs/project/engine-test-map/test_orchestrate.md`)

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

### 7. Error paths and edge inputs

- A base failed because its resolver was stopped (`BaseFailed.stopped`): still `LaneStopped`, the stop untouched
  (unchanged, `test_a_base_whose_resolver_was_stopped_ends_stopped_not_escalated`).
- Two stories escalate at once: neither fires the stop; `collect_outcomes` still names one `primary`
  (`test_two_escalations_in_one_tick_give_one_primary` stays green).
- An escalation under a shared slot budget: the other call keeps its slots and runs (5.3 item 2).
- An escalation while another lane waits for a slot: that lane now gets the slot and runs; only a pause, a cancel or
  a lane error ends the wait as `stopped` (5.3 item 4).
- An escalation followed by an unexpected error in another lane: the error's lane fires the stop as before, and any
  lane still running is parked (unchanged code path; `test_any_error_inside_a_subtask_...` pins the trigger).

### 8. Out of scope

- `unlit pause`, `unlit cancel` and an unexpected lane error still stop the whole run: no change to them.
- `collect_outcomes`, how the engine ends the run, the run-end comment's composition, `StopSignal` itself: no change.
- `GraphRunner` / `GrafoGraphRunner` withholding: card 3.1 (done).
- The end-to-end proof through the controller (`test_run.py`, `test_resume.py`): card 3.3.
- The deviation section "A story that escalates stops alone" in `docs/project/engine-deviations.md`: story 12
  (RCD 15, item 3).
- The recorded scenarios that pin `am`'s parking: not edited (RCD 6.3 lines 161-162).
- Story 11 later edits `lane_service.py` for missed marks: nothing of it here.

### 9. Size

Production: three deleted lines and three docstring edits (about 15 lines). Tests: about 80 changed lines across five
files. Map: seven rows. Well under the 300-line limit.

---

# 3.2 runs: an escalating lane leaves the run's stop alone — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A lane that escalates (an `escalated` drive or a failed merged base) no longer fires the run's `StopSignal`;
its siblings run to their own end and only its dependents wait. A pause, a cancel or an unexpected lane error still
stops the whole run.

**Architecture:** Delete three `stop.trigger(...)` calls: two in `LaneService` (`_build_base`'s `except BaseFailed`,
`_run_subtask`'s `escalated` branch) and one in `BaseOnlyLaneService.run`'s `except BaseFailed`. The `except
Exception` triggers stay. The graph already withholds only a failed node's dependents (card 3.1, commit `c2dde878`).
Three docstrings are updated to the new contract; 17 test cases in five test files and seven map rows follow.

**Tech Stack:** Python 3.13, `asyncio`, worker threads, pytest (no asyncio plugin; tests call `asyncio.run`),
`pytest-xdist`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/3-2-runs-an-escalating-f43633e9.md` (copied above under "The spec").

## Deviations from the spec (read before Task 1)

1. **Spec 3.4 and 5.4 item 1 say the report's `stopped` is `[]`.** The escalated report has no `stopped` key at all
   when no outcome is `stopped`: `unlit/modules/runs/application/logic/escalated_payload.py:41-42` writes
   `payload["stopped"]` only `if stopped:`. The test therefore asserts `"stopped" not in report`, which is what "no
   lane parked" means for this payload. The run-end comment's `parked:` line is read from the same key
   (`comments.py:308-311`), so it is absent too.
2. **Spec 5.4 item 1 keeps `a1`'s plays as `{"review": [BLOCKED]}` implicitly.** `CallingAgent` is one
   `ScriptedAgent` for every card, and its plays are counted per phase across all cards, the last one repeating
   (`tests/fakes/scripted_agent.py`, class docstring). With `[BLOCKED]`, `b1`'s review would also leave a blocker and
   B would escalate. The test plays `{"review": [BLOCKED, Passes()]}` and holds `b1`'s review until A's story row is
   `escalated`, so `a1`'s review is provably the first review played (BLOCKED) and `b1`'s the second (passes). The
   hold also proves B still drives after A escalated, the same proof 5.3 item 1 uses.
3. **Spec 5.3 item 4 asks the plan to state F's observed `before_phase` under a triggered stop.** It is
   `mark_in_progress`, the same as under a pause: `StopSignal.trigger` and `StopSignal.request` both set `triggered`
   and pause every registered agent (`unlit/kernel/stop.py:25-50`), and no code of the walk reads `stop.requested`
   or `stop.primary` (only `card_outcome_comment.py`, `card_run_status.py`, `controlled_payload.py` and
   `milestone_engine_service.py` do, all after the lanes). So `parked[0]` is F's outcome on both rows.

## Global Constraints

- STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and
  xarch; the verify step runs the gate. Never `uv run pytest -q -n 4` alone, never `tests/` or `tests/modules`.
- The only test commands allowed:
  - `uv run pytest -q -n 4 tests/modules/runs/application/services/test_lane_service.py tests/modules/runs/application/services/test_base_only_lane_service.py tests/modules/runs/application/services/test_supervise_service.py tests/modules/runs/application/services/test_milestone_run_service.py tests/modules/runs/application/services/test_milestone_engine_service.py`
  - `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
  - `uv run ruff check`
  - `uv run xarch check --strict`
  - single tests by node id from those five files (for RED checks).
- One card, at most about 300 changed lines of code and tests; green on its own.
- `uv run xarch where <path>` before creating or moving a file (this card creates and moves none).
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay); docstrings
  state the contract only (no history, no card ids, no comparison with `am`); each touched docstring states the new
  contract.
- Tests run real code and fake only the edges; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- A renamed test: update every row of `docs/project/engine-test-map/` that names it, in this card.
- No test asserts on the wall clock; only `wait_until` (`tests/modules/runstore/wait.py`) waits on a deadline.
- Commit message: `feat(runs): a story that escalates stops alone`, with the `Plan-Hash` trailer of this card branch.
- Never use `pkill`, `killall` or `kill` with a pattern; stop a stuck test with `timeout 600 uv run pytest ...`.

## Review Focus

1. **A sibling that is already running when a lane escalates must run to `done`, not end `stopped`.** Pinned by
   `test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending` (supervise tier: B drives `b2`
   after A's row is `escalated`) and `test_a_lane_escalation_comments_its_subtask_and_its_sibling_runs_to_done`
   (engine tier: B walks every task phase and posts its done comment). Task 1, Steps 4 and 6.
2. **A pause or cancel that reached the stop before an escalation still keeps the sibling waiting for a slot from
   starting.** Pinned by the rows `escalation-under-pause` and `cancel-with-an-escalated-lane` of
   `test_a_pause_or_cancel_ends_the_run_before_integrate`, whose helper now waits until the stop holds the request.
   Task 1, Step 6.
3. **An unexpected error inside a lane still fires the stop and still ends a lane waiting for a slot as `stopped`.**
   Pinned by the kept `test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message`,
   `test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask`,
   `test_any_other_error_escalates_with_its_type_and_message_and_no_phase` and the new `a lane error` row of
   `test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped`. Task 1, Steps 1-5.
4. **The escalated story's dependents still never start and are collected `pending`**, the escalation still `primary`
   on its outcome though the stop's `primary` stays `None`. Pinned by
   `test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` (both rows, `outcomes[0] ==
   lane_blocked(...)` with `primary=True`, stop `(False, None)`) and the C row of the renamed supervise test. Task 1,
   Step 4.
5. **Two escalations at once still name exactly one `primary`** although neither fires the stop. Pinned by the kept
   `test_two_escalations_in_one_tick_give_one_primary` (run in Step 8). Task 1.

---

## File Structure

- `unlit/modules/runs/application/services/lane_service.py`: two `stop.trigger(story_id)` lines deleted; the
  `LaneService.run` docstring updated (two sentences).
- `unlit/modules/runs/application/services/base_only_lane_service.py`: one `stop.trigger(story.id)` line deleted; the
  `run` docstring updated (one sentence).
- `unlit/modules/runs/application/services/supervise_service.py`: the `supervise` docstring updated (one sentence).
- `tests/modules/runs/application/services/test_lane_service.py`: one rename, three stop assertions.
- `tests/modules/runs/application/services/test_base_only_lane_service.py`: one rename, one stop assertion.
- `tests/modules/runs/application/services/test_supervise_service.py`: one test renamed and rewritten, one test
  reparametrised, two stop assertions, one import.
- `tests/modules/runs/application/services/test_milestone_run_service.py`: one test renamed and rewritten, one helper
  rewritten, the now unused `Parking` class deleted, one import.
- `tests/modules/runs/application/services/test_milestone_engine_service.py`: one test's board changed.
- `docs/project/engine-test-map/test_orchestrate.md`: rows 480, 484, 500, 514, 520, 576, 875.

One task: deleting the three calls breaks 17 cases in five files at once, so the code, the tests and the map rows are
one reviewable unit and one commit.

---

### Task 1: A story that escalates stops alone

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py:88-91,100-103,193,229`
- Modify: `unlit/modules/runs/application/services/base_only_lane_service.py:53-54,80`
- Modify: `unlit/modules/runs/application/services/supervise_service.py:54-57`
- Test: `tests/modules/runs/application/services/test_lane_service.py:324-337,777,848`
- Test: `tests/modules/runs/application/services/test_base_only_lane_service.py:228,242`
- Test: `tests/modules/runs/application/services/test_supervise_service.py:14-27,364-457,703`
- Test: `tests/modules/runs/application/services/test_milestone_run_service.py:13-87,115-119,647-671`
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py:961-962`
- Modify: `docs/project/engine-test-map/test_orchestrate.md:480,484,500,514,520,576,875`

**Interfaces:**
- Consumes: `StopSignal` (`unlit/kernel/stop.py`: `trigger(story_id)`, `request(command)`, `triggered`, `primary`,
  `requested`); `wait_until(condition: Callable[[], bool], timeout: float, message: str) -> None` from
  `tests/modules/runstore/wait.py`; `Steering(w)` from `tests/modules/runs/application/services/milestone_program.py`
  (`.supervisors` to hand to `run_milestone`, `.stop` the run's stop once the lanes started).
- Produces: no new names in `unlit/`. The public signatures of `LaneService.run`, `BaseOnlyLaneService.run` and
  `SuperviseService.supervise` do not change. Renamed tests:
  `test_an_escalated_drive_escalates_at_its_phase_and_leaves_the_stop_alone`,
  `test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone`,
  `test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`,
  `test_a_lane_escalation_comments_its_subtask_and_its_sibling_runs_to_done`.

- [ ] **Step 1: Write the failing lane tests**

In `tests/modules/runs/application/services/test_lane_service.py`:

(a) Lines 324-338: rename the test and change its stop assertion. The test becomes:

```python
def test_an_escalated_drive_escalates_at_its_phase_and_leaves_the_stop_alone():
    w = a_board()
    agent = playing(w, {"review": [BLOCKED]})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "escalated", "s1", failed_phase="review", detail=BLOCKED_DETAIL)
    assert lane.written() == [*STARTED, *walked("s1", "escalated"), (S, "escalated")]
    assert lane.stored() == {S: "escalated", "s1": "escalated", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}
```

(b) In `test_a_failed_base_escalates_the_story_at_base` (line 777), replace

```python
    assert (stop.triggered, stop.primary) == (True, w.ids[J])
```

with

```python
    assert (stop.triggered, stop.primary) == (False, None)
```

(c) In `test_an_escalation_after_the_base_keeps_the_base_on_its_outcome` (line 848), the same replacement:

```python
    assert (stop.triggered, stop.primary) == (False, None)
```

Do **not** touch line 458 (`test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message`) or
line 828 (`test_any_other_error_from_the_base_is_a_lane_escalation_with_no_subtask`): both keep `(True, ...)`; they pin
the `except Exception` trigger that stays.

In `tests/modules/runs/application/services/test_base_only_lane_service.py`:

(d) Line 228: rename `test_a_failed_base_escalates_at_base_and_triggers_the_stop` to
`test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone` (keep its `@pytest.mark.parametrize` and its
parameters `given, tips, detail, left`). Line 242, replace

```python
        assert (stop.triggered, stop.primary) == (True, rig.j)
```

with

```python
        assert (stop.triggered, stop.primary) == (False, None)
```

Do **not** touch line 280 (`test_any_other_error_escalates_with_its_type_and_message_and_no_phase`); it keeps
`(True, rig.j)`.

- [ ] **Step 2: Run the lane tests to verify they fail**

Run:
`timeout 600 uv run pytest -q tests/modules/runs/application/services/test_lane_service.py tests/modules/runs/application/services/test_base_only_lane_service.py`

Expected: exactly 6 failed — `test_an_escalated_drive_escalates_at_its_phase_and_leaves_the_stop_alone`,
`test_a_failed_base_escalates_the_story_at_base[a missing tip]`, `[a red suite]`,
`test_an_escalation_after_the_base_keeps_the_base_on_its_outcome`, and
`test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone` with its 3 ids — each with
`AssertionError: assert (True, '...') == (False, None)`. Every other test passes.

- [ ] **Step 3: Delete the three triggers**

In `unlit/modules/runs/application/services/lane_service.py`, `_build_base` (around line 190), the block becomes:

```python
        except BaseFailed as error:
            if error.stopped:
                raise LaneStopped(recorder.stopped(None, None)) from error
            outcome = recorder.escalated(None, "base", error.detail)
            comment = compose_base_failed(
                run_id=self._comments.run_id, story_id=story_id, base_branch=root_plan.branch, detail=error.detail,
            )
            raise LaneEscalated(_warned(outcome, self._comments.post(comment, repo_dir))) from error
```

(the line `stop.trigger(story_id)` after the `if error.stopped` raise is deleted; nothing else changes).

In the same file, `_run_subtask` (around line 228), the `escalated` branch becomes:

```python
        if result.status == "escalated":
            outcome = recorder.escalated(subtask.id, result.failed_phase, result.detail, subtask_row="started")
            phase = result.failed_phase or ""
            comment = compose_escalated(
                run_id=self._comments.run_id, card_id=subtask.id, token=self._comments.token, failed_phase=phase,
                detail=result.detail, reason=agent_reason(result.results, phase),
            )
            raise LaneEscalated(_warned(outcome, self._comments.post(comment, repo_dir)))
```

(the line `stop.trigger(story_id)` is deleted). The `stop.trigger(story.id)` in `LaneService.run`'s
`except Exception as error:` block (line 151) stays.

In `unlit/modules/runs/application/services/base_only_lane_service.py`, `run` (around line 77), the `except
BaseFailed` block becomes:

```python
        except BaseFailed as error:
            if error.stopped:
                raise LaneStopped(recorder.stopped(None, None)) from error
            outcome = recorder.escalated(None, "base", error.detail)
            comment = compose_base_failed(
                run_id=self._comments.run_id, story_id=story.id, base_branch=root_plan.branch, detail=error.detail,
            )
            try:
                posted = self._comments.post(comment, repo_dir)
            except Exception as failure:
                raise LaneEscalated(
                    recorder.escalated(None, None, f"{type(failure).__name__}: {failure}")
                ) from failure
            raise LaneEscalated(replace(outcome, warnings=(*outcome.warnings, *posted))) from error
```

(the line `stop.trigger(story.id)` is deleted). The `stop.trigger(story.id)` in the following `except Exception as
error:` block (line 93) stays.

Check: `grep -n "stop.trigger" unlit/modules/runs/application/services/lane_service.py unlit/modules/runs/application/services/base_only_lane_service.py`
Expected: exactly two lines, one per file, each inside an `except Exception as error:` block.

- [ ] **Step 4: Rewrite the supervise tests**

In `tests/modules/runs/application/services/test_supervise_service.py`:

(a) Add the import right after line 19 (`from tests.modules.runs.graph_works import Killed`), the last `tests.`
import: `tests.modules.runs.*` sorts before `tests.modules.runstore.*` (`uv run ruff check --select I` confirms):

```python
from tests.modules.runstore.wait import wait_until
```

(b) In `test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots` (line 386), replace

```python
    assert (x_stop.primary, y_stop.triggered, y_stop.primary) == (w.ids["X"], False, None)
```

with

```python
    assert (x_stop.triggered, x_stop.primary, y_stop.triggered, y_stop.primary) == (False, None, False, None)
```

(c) Replace the whole test `test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` (lines
390-416) with:

```python
def test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1", "b2"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    b_running = threading.Event()
    stop = StopSignal()

    with recorded(w, "M") as lanes:

        def b2() -> None:
            wait_until(lambda: stored(w, lanes)["A"] == "escalated", HANG_GUARD, "A never escalated while B ran")

        playing = agents(
            w, lanes, holds={"a1": waits(b_running), "b1": b_running.set, "b2": b2}, plays={"a1": BLOCKED},
        )

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3))

    assert outcomes == [
        lane_blocked(w, "A", "a1"),
        lane_done(w, "B", "b1", "b2"),
        LaneOutcome(kind="pending", story=w.ids["C"], level=1),
    ]
    assert sorted(playing.driven) == ["a1", "b1", "b2"]
    assert stored(w, lanes) == {
        "A": "escalated", "a1": "escalated", "B": "done", "b1": "done", "b2": "done", "C": "pending", "c1": "pending",
    }
    assert (stop.triggered, stop.primary) == (False, None)
```

(d) Replace the parametrize and the whole test `test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped`
(lines 419-457) with:

```python
@pytest.mark.parametrize("answer, primary, requested", [
    pytest.param(lambda stop: stop.trigger(GHOST), GHOST, None, id="a lane error"),
    pytest.param(lambda stop: stop.request("pause"), None, "pause", id="a pause"),
])
def test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped(answer, primary, requested):
    w = a_board(a_milestone("M", {"F": ["f1"], "N": ["n1"], "Q": ["q1"]}))
    slots = CountingSlots(2)
    second_running = threading.Event()
    agent = Parking()
    stop = StopSignal()

    def f1() -> None:
        assert slots.someone_waits.wait(HANG_GUARD)
        assert second_running.wait(HANG_GUARD)
        answer(stop)

    def n1() -> None:
        stop.register(agent)
        second_running.set()
        assert agent.paused.wait(HANG_GUARD)

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"f1": f1, "n1": n1}, slots=slots)

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3, slots=slots))

    parked = [
        LaneOutcome(kind="stopped", story=w.ids[story], level=0, subtask=w.ids[subtask], before_phase="mark_in_progress")
        for story, subtask in (("F", "f1"), ("N", "n1"))
    ]
    assert outcomes == [
        parked[0],
        parked[1],
        LaneOutcome(kind="stopped", story=w.ids["Q"], level=0, subtask=w.ids["q1"], before_phase=None),
    ]
    assert sorted(playing.driven) == ["f1", "n1"]
    assert (stored(w, lanes)["Q"], stored(w, lanes)["q1"]) == ("stopped", "pending")
    assert (stop.triggered, stop.primary, stop.requested) == (True, primary, requested)
    assert (slots.acquired, slots.held, slots.waiting) == (2, 0, 0)
```

The `a lane error` row fires `stop.trigger(GHOST)` directly, which is what the `except Exception` path of another
lane does. F parks before `mark_in_progress` on both rows (see "Deviations", item 3).

(e) In `test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` (line 703), replace

```python
    assert stop.primary == w.ids["A"]
```

with

```python
    assert (stop.triggered, stop.primary) == (False, None)
```

Leave `test_a_lane_queued_on_a_slot_another_run_holds_ends_stopped_without_it` as it is (its `an escalation` row
fires `stop.trigger(GHOST)` directly). `Parking` stays: (d) still uses it.

- [ ] **Step 5: Run the supervise tests**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_supervise_service.py`

Expected: all passed (the triggers are already deleted in Step 3). Specifically
`test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`, both rows of
`test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped`, both rows of
`test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base` and
`test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots` pass. If the renamed test fails with `A never
escalated while B ran`, check that Step 3 deleted the trigger in `_run_subtask`: with the trigger, B ends `stopped`
before `b2` launches and the test fails on the outcomes instead.

- [ ] **Step 6: Rewrite the milestone run and engine tests**

In `tests/modules/runs/application/services/test_milestone_run_service.py`:

(a) Add the import right after line 61 (`from tests.modules.runs.graph_works import Killed`), the last `tests.`
import: `tests.modules.runs.*` sorts before `tests.modules.runstore.*` (`uv run ruff check --select I` confirms):

```python
from tests.modules.runstore.wait import wait_until
```

(b) Delete the class `Parking` (lines 77-84, its docstring included) and the two blank lines after it: after (d) no
test of this file uses it. Check afterwards: `grep -n "Parking" tests/modules/runs/application/services/test_milestone_run_service.py`
prints nothing.

(c) Replace the helper `run_asked_during_a_blocked_review` (lines 115-119) with:

```python
def run_asked_during_a_blocked_review(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of while the review of `a1`, which leaves a blocker,
    ran; the review ends only once the run's stop holds the last of them."""
    steer = Steering(w)

    def review() -> None:
        ask(w, *commands)
        wait_until(
            lambda: steer.stop.requested == commands[-1], HANG_GUARD, f"the run's stop never took {commands[-1]}",
        )

    playing(w, {"review": [BLOCKED]}, {("a1", "review"): review})
    return run_milestone(w, steer.supervisors)
```

The run's `LiveControl` polls the store on the event loop while `a1`'s lane runs on a worker thread, so the request
reaches `steer.stop` while the review waits. Once it has, `a1`'s lane escalates, B (one slot) finds the stop fired and
ends `stopped` without launching: `launched(w) == ["a1"]` as before.

(d) Replace the whole test `test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked` (lines
647-671) with:

```python
def test_a_lane_escalation_comments_its_subtask_and_its_sibling_runs_to_done():
    w = two_stories()
    b1_works = threading.Event()

    def a_escalated() -> bool:
        return {story.card_id: story.status for story in stored(w).stories}[w.ids["A"]] == "escalated"

    def review() -> None:
        assert b1_works.wait(HANG_GUARD)

    def b1_review() -> None:
        wait_until(a_escalated, HANG_GUARD, "A never escalated while B ran")

    playing(
        w, {"review": [BLOCKED, Passes()]},
        {("a1", "review"): review, ("b1", "implement"): b1_works.set, ("b1", "review"): b1_review},
    )

    report = run_milestone(w, max_concurrent=2)

    end = ended(w, report, total=3)
    escalation = escalated_on("a1")(w)
    comments = posted(w)
    [b1_done] = [body for card, body in comments[:-1] if card == w.ids["b1"]]
    assert (report["escalated"], "stopped" in report, sorted(launched(w))) == (True, False, ["a1", "b1"])
    assert [phase for title, phase in phases(w) if title == "b1"] == list(TASK_PHASES)
    assert comments[-1] == (w.ids["M"], end)
    assert sorted(card for card, _ in comments[:-1]) == sorted([w.ids["a1"], w.ids["b1"]])
    assert (escalation.card_id, escalation.body) in comments[:-1]
    assert b1_done.splitlines()[:2] == [f"unlit · done · run {run_id(w)}", f"branch: {branch(w, 'b1')}"]
    assert not [line for line in end.splitlines() if line.startswith("parked:")]
```

Why the plays are `[BLOCKED, Passes()]` and `b1`'s review is held: see "Deviations", item 2. `escalated_on`,
`posted`, `ended`, `phases`, `launched`, `branch`, `run_id`, `stored`, `two_stories`, `playing`, `Passes`,
`TASK_PHASES` and `HANG_GUARD` are already imported or defined in this file; `stored` is `milestone_program.stored`
(it answers the stored `Run`). The comments are compared without depending on which lane posts first; only the
run-end comment is fixed last.

In `tests/modules/runs/application/services/test_milestone_engine_service.py`:

(e) In `test_an_escalated_lane_comments_only_its_subtask_and_the_milestone` (line 962), replace

```python
    w = two_stories()
```

with

```python
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
```

Nothing else in that test changes (`a_board` and `a_story` are already imported from `milestone_program`). B depends
on A, so it never starts and the escalated lane stays the only one that posts. `two_stories` is still used elsewhere
in the file; leave its import.

- [ ] **Step 7: Update the docstrings**

In `unlit/modules/runs/application/services/lane_service.py`, `LaneService.run` docstring:

- lines 88-89: ``A failed base triggers the stop for the story, records the story `escalated`, posts the base-failed``
  becomes ``A failed base leaves the stop as it was, records the story `escalated`, posts the base-failed``
  (rewrap the paragraph to 120 columns as the file does);
- lines 100-101: ``An `escalated` drive triggers the stop for the story, records it`` becomes ``An `escalated` drive
  leaves the stop as it was, records it`` (rewrap).
- The paragraph at line 108 (``Any other `Exception`, ... triggers the stop for the story, ...``) stays as it is.

The two sentences read afterwards; the sentences around them (`A base whose resolver a stop parked ...` after the
first, ``A `done` drive is recorded ...`` after the second) stay word for word:

```
        A failed base leaves the stop as it was, records the story `escalated`, posts the base-failed comment on the
        story card (the base's branch and the failure's detail), then raises `LaneEscalated` with no subtask,
        `failed_phase="base"`, the failure's detail and the comment's warnings after the recorder's.
```

```
        An `escalated` drive leaves the stop as it was, records it `escalated`, posts the escalation comment on the
        subtask card (keyed by the poster's lease token, its phase the drive's `failed_phase` or `""`, its detail and
        the agent's reason), then raises `LaneEscalated` at the drive's phase with its detail and the comment's
        warnings appended.
```

In `unlit/modules/runs/application/services/base_only_lane_service.py`, `run` docstring, lines 53-54:
`A failed base triggers the stop for the story, posts` becomes `A failed base leaves the stop as it was, posts`
(rewrap). ``Any other `Exception` triggers the stop for the story`` stays.

In `unlit/modules/runs/application/services/supervise_service.py`, `supervise` docstring, lines 54-57, replace

```
        under a slot on a worker thread; any other runs it on the loop with no slot. A lane's exceptions pass to the
        graph unchanged: an escalation or a stop keeps every story behind it from starting, and a lane's
        `BaseException` that is not an `Exception`, or a cancellation, propagates from here with nothing collected, after
        `stop.abort()` and the return of every lane's thread.
```

with

```
        under a slot on a worker thread; any other runs it on the loop with no slot. A lane's exceptions pass to the
        graph unchanged: an escalated or stopped lane keeps only the stories that depend on it, directly or not, from
        starting, and every other story still starts and runs. A pause, a cancel or an unexpected lane error fires the
        run's stop, which ends the lanes that have not finished as `stopped`. A lane's `BaseException` that is not an
        `Exception`, or a cancellation, propagates from here with nothing collected, after `stop.abort()` and the
        return of every lane's thread.
```

Keep every line at most 120 characters (ruff's `E501` will tell you). The class docstring (lines 19-29) stays.

- [ ] **Step 8: Run the five files**

Run:
`timeout 1500 uv run pytest -q -n 4 tests/modules/runs/application/services/test_lane_service.py tests/modules/runs/application/services/test_base_only_lane_service.py tests/modules/runs/application/services/test_supervise_service.py tests/modules/runs/application/services/test_milestone_run_service.py tests/modules/runs/application/services/test_milestone_engine_service.py`

Expected: all passed (about 440 cases, about five minutes), no failure, no hang. In particular the kept
`test_two_escalations_in_one_tick_give_one_primary`, `test_an_escalation_stops_the_run_and_reports_its_level` (both
ids), `test_a_cancel_with_an_escalated_lane_lists_its_escalation`, all ids of
`test_a_pause_or_cancel_ends_the_run_before_integrate` and of
`test_a_cancel_comments_each_parked_subtask_and_the_milestone` pass.

- [ ] **Step 9: Update the engine test map**

In `docs/project/engine-test-map/test_orchestrate.md`:

- line 480: `SU::test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` →
  `SU::test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`. The row becomes:

```
| `test_an_escalation_parks_the_other_lane_and_its_dependent_stays_pending:2837` | reshaped | `SU::test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending` |  |
```

- line 484: the note ``row `an escalation` `` → ``row `a lane error` ``:

```
| `test_stop_while_waiting_for_a_slot_ends_stopped:3002` | reshaped | `SU::test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` | row `a lane error` |
```

- line 500 becomes:

```
| `test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559` | reshaped | `SU::test_an_escalation_leaves_the_running_lane_to_finish_and_its_dependent_pending`, `GG::test_after_an_error_a_node_that_does_not_depend_on_it_still_starts` | the running sibling now runs to its end and the dependent stays `pending` (RCD 6.1); parking running lanes on an escalation is a deviation written by story 12 (RCD 15, item 3); the recordings stay in `tests/recordings` |
```

- line 514: `BO::test_a_failed_base_escalates_at_base_and_triggers_the_stop` →
  `BO::test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone` (rest of the row unchanged):

```
| `test_a_failed_base_escalates_the_story_at_base_and_parks_a_running_sibling:4168` | reshaped | `LS::test_a_failed_base_escalates_the_story_at_base`, `BO::test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone` | parking the sibling is the graph's (Finding 34). The base-only half is the `BO` test |
```

- line 520 becomes:

```
| `test_a_subtask_less_storys_failed_base_escalates_the_run_and_its_dependent_stays_pending:4393` | reshaped | `BO::test_a_failed_base_escalates_at_base_and_leaves_the_stop_alone` | the escalation (`level` None, subtask None, `base`), the stop left alone; the run's payload and the dependent left `pending` are the graph's and the engine's (Finding 34) |
```

- line 576 becomes:

```
| `test_a_lane_escalation_leaves_an_escalated_run_end_comment_naming_the_parked:6323` | reshaped | `MN::test_a_lane_escalation_comments_its_subtask_and_its_sibling_runs_to_done` | the sibling is no longer parked: it runs to `done` and the run-end comment has no `parked:` line (RCD 6.1) |
```

- line 875 becomes:

```
| `LS::test_an_escalated_drive_escalates_at_its_phase_and_leaves_the_stop_alone` | a review that leaves a blocker: the subtask's and the story's rows `escalated`, the stop left alone, no agent of a later subtask launched |
```

Then check that no old name is left anywhere outside `docs/superpowers/`:

Run:
`grep -rn "test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending\|test_a_failed_base_escalates_at_base_and_triggers_the_stop\|test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked\|test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase" docs/project tests unlit`

Expected: no output.

- [ ] **Step 10: Run the map tests, ruff and xarch**

Run: `timeout 600 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: all passed.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `timeout 600 uv run xarch check --strict`
Expected: exit code 0, no violation and no `strict:` finding (in particular no `no-comments` finding).

Do not run the whole suite (see the STEP LIMIT line): the verify step runs it.

- [ ] **Step 11: Commit**

Copy the `Plan-Hash` trailer from the spec-and-plan commit on this branch (the newest commit whose subject starts
with `docs: add spec and plan for 3.2`):

Run: `git log --format='%h %s %(trailers:key=Plan-Hash,valueonly)' -5`

Then commit with that hash in place of `<hash>`:

```bash
git add unlit/modules/runs/application/services/lane_service.py \
        unlit/modules/runs/application/services/base_only_lane_service.py \
        unlit/modules/runs/application/services/supervise_service.py \
        tests/modules/runs/application/services/test_lane_service.py \
        tests/modules/runs/application/services/test_base_only_lane_service.py \
        tests/modules/runs/application/services/test_supervise_service.py \
        tests/modules/runs/application/services/test_milestone_run_service.py \
        tests/modules/runs/application/services/test_milestone_engine_service.py \
        docs/project/engine-test-map/test_orchestrate.md
git commit -m "feat(runs): a story that escalates stops alone" -m "Plan-Hash: <hash>"
```

---

## Self-review against the spec

- Spec 0 (step limit): the first line of this plan and the Global Constraints; Steps 2, 5, 8 and 10 run only the
  named commands.
- Spec 1 (the three calls): Step 3 deletes exactly `lane_service.py:193`, `:229` and `base_only_lane_service.py:80`
  and keeps `:151` and `:93`, checked by the `grep` at the end of Step 3.
- Spec 2 (inherited constraints): Global Constraints; commit message and trailer in Step 11; no file created; no
  `Fake*`; map rows in Step 9.
- Spec 3.1 items 1-3: Step 1 (a)-(c) and the kept `(True, ...)` tests; item 4: the kept stopped, resolver and
  `BaseException` tests run in Step 8.
- Spec 3.2: Step 1 (d) and the kept `test_any_other_error_escalates_with_its_type_and_message_and_no_phase`.
- Spec 3.3 items 1-5: Step 4 (c) (items 1, 3, 5), Step 4 (b) (item 2 under a shared budget), Step 4 (d) (item 4),
  Step 4 (e) (items 3 and 5).
- Spec 3.4: Step 6 (d) (sibling done, its done comment, no `parked:` line, report without stopped lanes — see
  "Deviations", item 1) and Step 6 (c) (a control that reached the stop first keeps B from starting).
- Spec 3.5: Step 7, the three docstrings, wording as specified.
- Spec 4 (17 failing cases): lane 4 + base-only 3 (Step 1), supervise 1 + 1 + 1 + 2 (Step 4), milestone run 1 + 2
  (Step 6 (c), (d)), engine 2 (Step 6 (e)) = 17.
- Spec 5.1-5.5: Steps 1, 4 and 6, names and assertions as specified, with the deviations listed above.
- Spec 6 (map rows 480, 484, 500, 514, 520, 576, 875 and the grep): Step 9.
- Spec 7 (error paths): stopped resolver and `BaseException` kept; two escalations kept
  (`test_two_escalations_in_one_tick_give_one_primary`); shared budget Step 4 (b); slot wait Step 4 (d); lane error
  trigger kept by the `(True, ...)` tests.
- Spec 8 (out of scope): `collect_outcomes`, `StopSignal`, the graph, `engine-deviations.md`, `test_run.py`,
  `test_resume.py` and recordings are not touched.
- Spec 9 (size): about 15 production lines, about 110 test lines, seven map rows.
- Placeholder scan: the only `<hash>` is the trailer the engineer copies in Step 11, with the command that prints it.
- Names: the four renamed tests are spelled the same in Steps 1, 4, 6, 9 and the Review Focus.
<!-- task-pipeline: validated -->
