# Not recorded

## wiring_pygents_walk

Re-expresses `tests/e2e/test_production_wiring.py::test_the_run_went_through_the_pygents_walk`, which counts the rows
`am` wrote to its checkpoints table for the run. That table is private to `am`: no command prints a checkpoint, so only
`am`'s own tables could answer it. The walk's order it stands for is proved by `wiring_card_run` (the stand-in's
launches and the phase statuses).
