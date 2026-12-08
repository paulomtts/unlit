# Phase 03: the architecture review

`uv run xarch review unlit/modules/runs unlit/modules/workflow unlit/modules/harness unlit/modules/runstore
--max-files 1000 --format json`, run on 2026-12-07 on the tree of pull request 43 with the decision model `jev-1.14.0`:
407 files found, 313 judged, nothing unanswered. The answers are committed in `.xarch/cache/review/`, so `--offline`
reproduces it.

It raised 46 doubts: 40 placements and 6 `restated-fact` readings. Each file was read against its part's litmus.
**37 are fine as they are; 9 have something to change.** No file is in the wrong part as a whole. Nothing was changed.

## To change

| # | File (under `unlit/modules/`) | What |
|---|---|---|
| 1 | `workflow/domain/phases.py` | `AgentPhase.timeout` defaults to 30 minutes, which the file's own check refuses (it must exceed the 30-minute launcher timeout by the margin). A phase declared without `timeout=` is always refused; all 8 declared phases pass one today |
| 2 | `runs/domain/models.py` | The record defaults `4` and `0.0` repeat `DEFAULT_MAX_CONCURRENT` and `DEFAULT_MAX_LIMIT_WAIT_HOURS` of `runs/domain/settings.py` |
| 3 | `harness/domain/launcher_form.py` | Two refusal texts type out the launcher modes that `LauncherMode` declares |
| 4 | `harness/adapters/launchers.py` | `spawning` repeats the refusal rule of `LauncherForm.of` |
| 5 | `workflow/adapters/workflow_compiler.py` | Three workflow rules (a turn's timeout, the `on_fail` loop budget, which phases are skipped) sit in the adapter; they belong in `workflow/domain/phases.py` |
| 6 | `workflow/domain/run_state.py` | The process-wide `current_run` context variable is used by three adapters only and is no domain rule; the test map records its place as by design |
| 7 | `workflow/domain/results.py` | `RESULT_MODELS`, with `logic/result_model.py`, has no reader outside tests |
| 8 | `harness/domain/adapter.py` | `LimitReporting` is named by no caller: `LimitService` calls claude's parser directly |
| 9 | `runstore/domain/errors.py` | `CliError`'s docstring says arguments are refused before anything is read; some uses refuse after reading |

Items 7 and 8 delete code that existing tests name, so each needs the maintainer's word.

## Fine as they are

- **Adapters (13 of the placements), one port, one service.** `runstore/adapters`: `run_replay`, `sleeping_polls`,
  `db_projects`, `busy_retry`, `live_control`, `runs_database`. `harness/adapters`: `interpreter_reexec`,
  `process_lock`, `fork_detacher`, `process_project_locks`. `workflow/adapters`: `thread_bridge`, `checkpoint_hooks`.
  `runs/application/ports/graph_runner`, `runstore/application/services/record_read_service`. Each implements a port or
  wraps a real system for its own module. `run_replay` holds a pure fold that needs `contract` records, which `domain/`
  and `logic/` may not import.
- **Domain (16).** Types a port's signature names, or that logic needs and may not import from elsewhere:
  `harness/domain/{published,errors}`, `runs/domain/{published,errors}`, `runstore/domain/{store_layout,run_summary,
  journal,status_read,event_row}`, `workflow/domain/{context_codec,child_environment,errors,prompt,walk_plan,journal,
  board}`. The model read several as `contract`, which may not import pydantic and which ports may not import.
- **Logic (4).** `runs/.../harness_timeouts`, `harness/.../claude`, `harness/.../argv_guard`, `runstore/.../watch`: pure
  functions with no I/O.
- **Restated facts (3).** `workflow/domain/board.py` and `runs/domain/published.py` are two modules' own board records;
  `harness/domain/published.py` holds two vocabularies that share two names.

## Seen beside the doubts

Copies across modules that agree today and that no test compares: the run defaults (`profile/domain/settings.py` and
`runs/domain/settings.py`), the harness timeout bounds 60 and 86400 (four places), the isolation names (three places),
and the two board records that `bootstrap/board_module_runs_board.py` converts by dump and validate, ignoring unknown
keys.
