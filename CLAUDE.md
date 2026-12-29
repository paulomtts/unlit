# unlit

`unlit` is a dark software factory: a board and a run engine in one tool; command line `unlit`, alias `un`.
The board and the run engine are built, and replaced `brd` and `am` on 2026-12-07; the engine is the modules `harness`,
`resources` (the machine's slot limits), `runs`, `runstore` and `workflow` in `unlit/modules/`.
`AGENTS.md` carries the architecture instructions (`xarch where`, `xarch check --strict`, test shape); this file does
not repeat them.

The module `planning` holds `unlit plan check` and `unlit plan apply` and is not part of the engine.

## Gates

```
uv run pytest -q -n 4
uv run ruff check
uv run xarch check --strict
```

- `uv run pytest -q -n 4` runs the suite on four `pytest-xdist` workers. It does not collect `tests/soak/`.
- Every card leaves all three green.

## Cutting cards

- A card changes at most about 300 lines of code and tests (plans and `uv.lock` not counted): as a rule one service or
  one test file. On M09, time per card and review findings grew with the lines a card changed; cards over 500 lines
  took about twice as long and drew every major review finding.
- `unlit plan check` enforces the 300 lines and the 10 files (rule SIZE, `MAX_LINES` and `MAX_FILES`); the 10 do not
  count `__init__.py` files or files under `tests/`.
- Split a bigger task into several cards, each green on its own.

## Rules for every card

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. The `xarch`
  guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- The `am` recordings in `tests/recordings/` stay as `am` made them. Never edit them. They are data read by the
  runstore, seam and git tests; the scenario tier that replayed them, `tests/scenario/`, was deleted by milestone M11,
  and the stand-in agent lives in `tests/acceptance/`.
- The pinned `am` checkout (`/home/mtts/Code/agent-manager-pin`, commit `74cc2a0`) is read, never edited.
- An obvious, fixable issue is fixed even when that deviates from `am` or a recording.
- Never loosen the profile, a guard, a gate or an existing test.
- Tests and agents write temporary files only through `tempfile` or pytest's `tmp_path`, so they land under the run's
  `$TMPDIR`. Never set `TMPDIR` to `/tmp` or `/dev/shm`, and never write scratch files there by name: both are small
  RAM disks shared by every run on the machine.

## The audit

The audit has two axes, one folder each under `.claude/skills/audit/dimensions/`: domain-correctness and
test-quality.

1. **Mechanical, every gate.** The meta-test `tests/architecture/test_no_wall_clock.py` runs under
   `uv run pytest -q -n 4`, so on every card and on the integrate branch: no test asserts on the wall clock; only
   `wait_until` in `tests/modules/runstore/wait.py` waits on a deadline.
2. **Judgment, when a run finishes.** When an `unlit` run goes `done`, the session that shepherds it runs `/audit` on the
   run's integrate branch (the `branch` scope of `.claude/skills/audit/SKILL.md`), verifies the findings, fixes the
   real ones, and reports before it offers the pull request. A fixed finding becomes a new test, so it stays closed.
   `/audit` itself changes no code.
   A workflow status of `clean` means every selected axis ran and every finding was resolved; `incomplete` (an axis
   not audited or a finding not verified) is not a pass.
   Work done outside a run is audited the same way before it is merged into `dev`, and `xarch review` is run on the
   files any merge into `dev` changes.
3. **Not in place.** No CI step runs the audit on a pull request: it needs an API key and costs tokens. Revisit after a
   few audit runs.
