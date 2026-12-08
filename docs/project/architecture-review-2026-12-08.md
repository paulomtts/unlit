# Architecture review, 2026-12-08

`uv run xarch review --all --max-files 1000 --format json` on the tree of pull request 48 (`02d1a0df`) with the decision
model `jev-1.14.0`: 426 files judged, nothing unanswered. The answers are committed in `.xarch/cache/review/`, so
`--offline` reproduces it.

It raised 48 placement doubts and 5 `restated-fact` readings. Those already read on 2026-12-07 are in
[phase-03-review.md](phase-03-review.md). The new ones follow. **Nothing was changed.**

## Right where it is, for a reason the model cannot see

`bootstrap/runstore_outbox_records`, `runstore_run_records`, `harness_isolation_probe`, `harness_run_detacher`,
`workflow_controller_steps` and `workflow_subtask_walker` each implement a port of `runs` over another module's
controller. The model reads them as `adapters/` (0.83 to 0.98), and the litmus of `adapters/` agrees. They cannot move:
`runs/adapters/` importing another engine module's `contract/` closes an import cycle that `xarch check --strict`
refuses ([test_runs.md](engine-test-map/test_runs.md), Finding 4).

The cost is real. With `bootstrap/board_module_runs_board.py` these are about 800 lines that translate between modules,
in a part that no test tier covers on its own; they are proved only through the real wiring. Removing the cycle (the run
records `runstore`'s adapters name live in `runs`' contract) would let them move and be unit tested. That is a design
change of its own and the maintainer's call.

## Fine as they are

- `bootstrap/board_module_runs_board.py`: it names `workflow`'s port and domain, which only `bootstrap/` may.
- `workflow/adapters/pygents_engine.py`: implements `SubtaskEngine`, and `pygents` is allowed in `adapters/` only.
- `restated-fact` on `board/domain/published.py` and `runs/domain/models.py`: separate records that share field
  constraints and defaults, not one fact stated twice.
