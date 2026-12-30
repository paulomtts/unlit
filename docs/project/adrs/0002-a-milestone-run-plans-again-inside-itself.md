# ADR 0002: A milestone run plans again inside itself

## Status

Proposed.

## Context

A milestone run planned once, at its start. A person or an agent edits the board while it runs.
To stop the run and resume it opens gaps. The lease is released, so another process can take the run.
A pause sent in the gap is lost. A plain `unlit run --milestone` gets nothing.

## Decision

**A milestone run whose board changed plans again inside itself, under the lease it holds, with the same preflight
`unlit resume` uses.**

- The watch: `PlanWatchService` in `unlit/modules/runs/application/services/plan_watch_service.py`. Before a card
  starts, its lane asks `pick`. Drift is pending work only: `drifted` and `misplaced` in
  `unlit/modules/runs/application/logic/pending_work.py`. On drift every later pick answers no until `replanned`.
- The replan: `ReplanService.replan` in `unlit/modules/runs/application/services/replan_service.py`. It reads the
  board again, swaps the claims, prepares the new plan and records one `board_replan` notice.
- The loop: `MilestoneEngineService` in `unlit/modules/runs/application/services/milestone_engine_service.py`.
  A milestone run gets one watch for all rounds. Rounds repeat until the board answers the plan in force.
  A story run and a card run get no watch.
- One plan function: `MilestonePreflightService.preflight` in
  `unlit/modules/runs/application/services/milestone_preflight_service.py`. Every replan passes
  `resume_run_id`, a fresh run too. Only `accepted` differs: the first tree of a fresh run, `None` after a resume.
- The claim swap: `RunRecords.reclaim` in `unlit/modules/runs/application/ports/run_records.py` reaches `SwapClaims`
  in `unlit/modules/runstore/contract/commands.py`. Token, lease and heartbeat stay. A key another live run holds
  is a refusal.
- The card in hand: `LaneService` in `unlit/modules/runs/application/services/lane_service.py` judges it.
  A card once driven is never shown to the watch.
- The lanes together: `SuperviseService.supervise` in `unlit/modules/runs/application/services/supervise_service.py`
  hands one watch to every lane. A lane that escalates settles it.
- The last guard: `LeftOutService.judge` in `unlit/modules/runs/application/services/left_out_service.py` runs
  before Integrate. It judges from git and writes nothing.
- The tests that hold it:
  - `tests/modules/runs/application/services/test_plan_watch_service.py`
  - `tests/modules/runs/application/services/test_replan_service.py`
  - `tests/modules/runs/application/services/test_milestone_engine_service.py`
  - `tests/modules/runs/application/services/test_milestone_preflight_service.py`
  - `tests/modules/runs/application/services/test_lane_service.py`
  - `tests/modules/runs/application/services/test_supervise_service.py`
  - `tests/modules/runs/application/services/test_left_out_service.py`
  - `tests/modules/runstore/application/test_swap_claims.py`

## Consequences

- Put a rule for a run that has rows into the resume preflight, never into the replan alone.
  Otherwise the run and its resume plan two boards.
- Do not let a run write what pending work reads: subtask ids, the finished state, `blocked_by`.
- Do not interrupt work in hand. A started card goes on to its end; ask the watch only before a card starts.
- Wait for every refusal with two limits: 30 reads with one text, 240 in all. Then the run ends `escalated`,
  with no Integrate.
- Keep run state out of a service that serves several runs. Make the watch per run; `ReplanService` holds none.
- Keep the board loop out: `unlit/modules/runs/application/services/board_run_service.py` holds no replan.
- Change nothing stored: no field, table, event kind, run status, command or exit code.

## Alternatives

- End the run and resume it from the board loop. Rejected: the gaps of the Context, and a plain run gets nothing.
- Compare a fingerprint of the whole tree. Rejected: the run's own writes change it.
  Every exception missed is a replan loop.
- A second, smaller check for the replan. Rejected: a board the replan accepts must be one `unlit resume` accepts.
- Go on with the old plan on a refused board. Rejected: a canceled card would be built.
- End at once on a refused board. Rejected: to add a card and to chain it are two commands.
- Keep the other lanes picking cards while the board is held. Rejected: they would build on a stale plan.
- Leave an added card without a claim. Rejected: two runs could build one card.
