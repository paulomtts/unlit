# 4.14 runs: a run whose board stays refused ends escalated

Card `b12e7a70`, milestone live-board-3, plan key `live-board-3/engine-refused-end`. Plan card 4.13 of
`docs/superpowers/plans/2026-12-28-live-board-3.md` (branch `docs/live-board-3-spec`), its first part: the refused
end. Its second part, the order of the ends when a stop or an escalation meets the wait, is card 4.15. Comes after
card 4.13 `800d3f47` (the preparation inside the replan, merged at `40caf5b0`/`6985b7b7`).

Parent design: `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on branch `docs/live-board-3-spec` (read
with `git show docs/live-board-3-spec:<path>`). Line numbers below are of that file.

## Goal

A milestone run whose replan gave up on the board (`ReplanService.replan` answered `PlanRefused(detail)`) ends
`escalated`: it does not integrate, its report says why and lists every card it built, its run-end comment says the
board could not be planned and how to go on (`unlit resume <run>`), and the run can be resumed. Today the same answer
falls through to Integrate as if nothing had changed.

## Inherited constraints

| Constraint | Source |
|---|---|
| `R-WAIT`: after `BOARD_WAIT_POLLS` reads with the same refusal, or `BOARD_WAIT_LIMIT` refused reads in all, the run ends `escalated` and can be resumed. | design l.223 |
| `R-REPORT`: a run that planned again reports every completed card once; a refused end reports them. | design l.226 |
| A refused read is one of `BoardError`, `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`, `ClaimedError`, `NotResumableError`, `WorkflowStepError`, `RecordsRefusedError`, `BoardLockError` of `runs`; the read covers the preparation of the next round. | design D4 l.368-375 |
| `BLOCKER_POLL_SECONDS` = 60 s between reads, `BOARD_WAIT_POLLS = 30`, `BOARD_WAIT_LIMIT = 240`; two refusals are the same when `refusal_text` gives the same text. | design D4 l.362-366 |
| The engine loop: `replans.replan(...)` answering `pre` ends the loop (Integrate follows), `None` ends it, `PlanRefused` ends it. | design §6.2 l.600 |
| After the loop every end reads the last preflight and rows; the report's levels are the carried ones. The ends are looked at in this order: a cancel, an escalated lane, a pause, a refused board, then Integrate. | design §6.2 l.607-611 |
| The `PlanRefused` end: run row `escalated`; no Integrate; report `integrate_escalated_payload(run_id, IntegrateEscalation(None, (), detail, phase="replan"), warnings)` with `completed` added, then `resumed`, `took_over` and `bases` as every report. Only `compose_run_end` reads `phase`. | design §6.2 l.613-616 |
| Nothing stored changes; the refused end's report has the keys of an Integrate escalation and `completed`; `phase` is `replan`, a new value of an existing key only the run-end comment reads. | design §8.3 l.782-787 |

Where the design or the plan differs from the card, the card is right. Two differences apply: the card puts
`completed` *before* `warnings` (the design says only "added"), and the card has no `R-CONTROL` part and only three of
the plan's seven tests (the other four are card 4.15).

The stop condition of the card is checked and not met: no reader of the report other than `compose_run_end`
(`unlit/modules/runs/application/logic/comments.py`) reads `phase`; `milestone_status.py`,
`board_milestone_service.py` and `unlit/cli/` do not. `compose_run_end` already reads a payload with `escalated`,
`phase == "replan"` and no `failed_phase` as the refused board (card 4.2): the line
`the board could not be planned: <detail>` and the next command `unlit resume <run>`.

## Behavior

File: `unlit/modules/runs/application/services/milestone_engine_service.py` only.

### B1. `_supervised` hands the refusal back

- When `replans.replan(...)` answers a `PlanRefused`, the loop ends with nothing more written (as today) and the
  refusal is part of what `_supervised` returns to `run`, beside the outcomes, preflight, rows, round warnings and
  carried levels it returns today.
- Every other way the loop ends hands back no refusal: a story run, a run with no `replans`, a stop requested after a
  round, an escalated outcome, a replan answering `pre` itself, and a replan answering `None` (a stop was requested
  during the wait; that run then ends on its stop, as today).
- The preflight and rows in force at a refused end are those of the last round that ran: a refused replan answers no
  new plan, so nothing of it is merged.

### B2. `run` ends a refused run `escalated`

The new end is looked at after the three ends that exist before Integrate, and before the story-run end and
Integrate. So, after the loop, the first that holds wins: a cancel (`canceled`), an escalated lane (`escalated`), a
pause (`stopped`), **a refusal (`escalated`)**, a story run (`done`), Integrate. (A story run never replans, so it
never meets a refusal; card 4.15 proves the order against stops and escalations.)

On a refusal `PlanRefused(detail)`:

1. The run row is written once more, its status `escalated` and nothing else changed
   (`pre.run_record.model_copy(update={"status": "escalated"})`). No integration is built (the integration factory is
   not called) and Integrate does not run, so no integration branch is made.
2. The report, in this key order:
   `escalated` (`True`), `phase` (`"replan"`), `story` (`None`), `files` (`[]`), `detail` (the refusal's `detail`,
   the text `refusal_text` gave: `<error type name>: <message>`), `run_id`, `completed`, `warnings`; then, as every
   report (`_report`): `resumed: true` on a resume, `took_over` when the hold displaced a lease, `bases` when a lane
   built a merged base. There is no `failed_phase` key and no `levels`, `integrated` or `control` key.
   - The first part is `integrate_escalated_payload(run_id, IntegrateEscalation(None, (), detail, phase="replan"),
     warnings)` with `completed` placed just before `warnings`.
   - `completed` is the list every report of this run uses: the completed card ids of every outcome carried over
     every round, in outcome order, each once.
   - `warnings` is the one list of the run (the same object the run-end comment's refusal is added to), in the order
     the `run` docstring states: the recorded stage's, the start flush's, the re-roll's, each replan's, the lanes',
     then the engine's comments'.
3. The run-end comment is posted on the milestone through the poster, composed from that report with
   `total` (the subtasks of the preflight in force). It reads `done: <completed> of <total>`, then
   `the board could not be planned: <detail>`, then `unlit resume <run>`. A comment the board refuses is one more
   warning, as for every end. The answer of `run` is the report.
4. No new field, status, event kind, notice code, command, option or exit code. `escalated` is a run status that
   exists; `unlit resume` accepts an `escalated` run as it does today.

### B3. Docstring of `run`

- The paragraph on the ends names the new end in its place: `canceled` on a cancel, `escalated` when a lane
  escalated, `stopped` on a pause, then `escalated` when a replan answered `PlanRefused`, with no Integrate; otherwise
  a story run ends `done`, a milestone run integrates.
- The report paragraph names the refused end's report: `integrate_escalated_payload`'s with phase `replan`, story
  `None`, no files and the refusal's text as `detail`, with `completed` before `warnings`, no `failed_phase`.
- The sentence on how the loop ends already names `PlanRefused`; it states that the refusal then ends the run.
- Contract only: no history, no milestone, no implementation detail; no `#` comments.

## Tests

All in `tests/modules/runs/application/services/test_milestone_engine_service.py` (tier: application services, the
mirror of `xarch where unlit/modules/runs/application/services/milestone_engine_service.py`). Why this tier: the
behavior is the whole run of the engine (rows, report, comment, no Integrate) over the real replan service, store,
board and git of the sandbox, as `bootstrap/` wires them; only the agent, the clock and the pause are faked. The
pause is `w.replans(lifting(seconds, lifts))` (file l.2031): it records the seconds asked and makes the lift for that
pause's number, never sleeping. Nothing is added to `tests/fakes/`, `milestone_program.py` or `wired.py`; a helper a
test needs lives in the test file. No existing assertion is edited.

1. `test_an_unsound_board_is_waited_for_and_the_run_then_goes_on`.
   Board `a_board(a_story("A", "a1", "a2"), ...)`, one more story allowed. While `a1` is implemented
   (`playing(w, calls={("a1", "implement"): effect})`) a card `a3` joins `A` with no blocker
   (`joined(w, CardSeed("a3", parent="A"))`), so `A` is not one chain and every read is refused with a
   `CardShapeError`. The first pause chains it after `a2` (`rechained(w, "a3", "a2")`, with `w.ids` holding `a3`).
   Asserts: the run ends `done` (`run_rows(w)[-1] == "done"`); the seconds asked are `[60.0]`; one
   `board_change_refused` notice, whose text starts with `CardShapeError: `; `a3`'s phases appear once each
   (`[p for t, p in phases(w) if t == "a3"] == list(TASK_PHASES)`); `a3` is in the report's `completed`.
2. `test_a_board_never_fixed_ends_the_run_escalated_without_integrate_and_reports_what_was_built`.
   Same board and effect; no pause fixes it (`lifting(seconds)` with no lifts). The integration factory given to
   `drive` fails the test if it is ever called. Asserts:
   - the whole report equals `{"escalated": True, "phase": "replan", "story": None, "files": [], "detail": text,
     "run_id": run_id(w), "completed": [<ids built in the first round, in order>], "warnings": [...]}`, keys in
     that order (`list(report) == [...]`), where `text` is the last `board_change_refused` notice's text and starts
     with `CardShapeError: `; no `failed_phase`, `resumed`, `took_over` or `bases` key on this fresh run;
   - the run rows are `["started", "escalated"]` (`run_rows(w)`; at the least the last is `escalated` and no row is
     `done`);
   - the seconds asked are `[60.0] * 29` (`BOARD_WAIT_POLLS - 1`, `BOARD_WAIT_POLLS` read from `replan_service`);
   - the run-end comment posted on `M` equals `ended(w, report, total)` and holds
     `the board could not be planned` and `unlit resume`;
   - no integration branch: `merged_into_the_integration(w) == []` and `INTEGRATED_BRANCH` does not exist in the
     sandbox repository;
   - `a3` was never driven (`("a3", "implement") not in phases(w)`).
3. `test_a_preparation_never_possible_ends_the_run_escalated_with_its_report`.
   The refusal comes from the preparation, not the plan: a card that is sound joins (`joining_a3(w)` or
   `CardSeed("a3", parent="A", blocked_by=["a2"])`) and the board's write lock is refused after the replan's swap and
   never lifted (`after_the_swap(w, monkeypatch, partial(board_lock_refused, w))`, `lifting(seconds)`), so every
   read plans, swaps and is refused at `prepare`. Asserts: the run rows end `escalated`, no `done`; the report's
   `phase` is `"replan"`, `story` `None`, `detail` is `f"BoardLockError: [Errno 21] Is a directory: '{board_lock()}'"`,
   `completed` holds the cards built in the first round and not `a3`, no `failed_phase`; the seconds asked are
   `[60.0] * 29`; one `board_change_refused` notice; the run-end comment is `ended(w, report, total)`, or, when the
   board's refused lock refuses the comment, the report's `warnings` end with that refusal (the planner checks which
   one the program does and asserts that one, never both).

## Out of scope

- A stop, a cancel or an escalated lane beside the wait, and the order of the ends against them (card 4.15, with the
  plan's tests `test_a_pause_while_the_board_is_waited_for_ends_the_run_stopped`,
  `test_a_cancel_while_the_run_waits_on_a_card_another_run_holds_ends_it_canceled_with_its_report_and_comments`,
  `test_an_escalation_in_a_card_in_hand_wins_over_a_replan`,
  `test_a_cancel_asked_as_the_wait_gives_up_ends_the_run_canceled`).
- The story rows left `started` and the run-end total (cards 4.16, 4.16b).
- `ReplanService`, `compose_run_end`, `integrate_escalated_payload`, `domain/preflight.py` and every file the card's
  list forbids: unchanged.
- Resuming an escalated run: it works as today; no test of it here.

## Size

About 20-30 lines of code and 100-130 lines of tests; well under the 400-line stop.
