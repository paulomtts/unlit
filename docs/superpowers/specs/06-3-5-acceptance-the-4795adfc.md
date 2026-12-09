# 06.3.5 acceptance: the integrated branch's check through the real wiring

Card `4795adfc-0b61-452b-bcc2-b7f7567b5434`, story S3 (`49f241f5`). Test-only.

Parent spec: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` ("the M06 spec").
Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part "06.3.3 acceptance:
the loop through the real wiring" (plan lines 267-289). The plan numbers this part 06.3.3; the board numbers the card
06.3.5. The test this card adds is the last of the five that part names (plan lines 284-288).

## 1. What this card proves

A milestone run, driven through `bootstrap/` (`build_app` and the `unlit` CLI), over a repository whose `unlit.toml`
names a checker, checks the integrated branch after the last tip is merged and before the final verification; when the
check finds something that no single story has, the `repair` workflow fixes it, and the run ends `done`.

Inherited constraints, each cited:

- After the last tip is merged and **before** the final verification, the integrated worktree is checked (M06 spec,
  section 8, lines 289-292).
- `clean` records nothing (section 8, line 296). `findings` records the story `integrate` as `started` if it was not,
  records the subtask `check` (card id `check`, the integration branch, the base branch, the worktree), and walks
  `repair` with the report, never resumed; a walk that ends `done` goes on to the final verification, unchanged
  (section 8, lines 299-304).
- "So the suite runs after the loop here too." (section 8, line 306).
- A checked run adds, after Integrate, a subtask `check` under the story `integrate`; the envelope, exit codes, event
  line and its ten kinds are untouched (section 9, lines 328-329).
- The acceptance row: "a milestone run fixes a finding that only the integrated branch has" (section 10, line 354).
- No scenario test and no recording (section 10, line 356); nothing under `tests/scenario/` is edited (section 9,
  line 330).
- A run with no checker behaves exactly as today (section 9, lines 325-327); this card keeps the existing four tests
  of `tests/acceptance/test_checker_loop.py` green, including `test_a_repository_with_no_checker_runs_the_fourteen_phases`.

## 2. Observable behavior the test pins

The scene:

- One repository, seeded as the existing `bench` fixture seeds it (`main`, `.gitignore` holding `.claude/`, a git
  identity, the stand-in `claude` on `PATH`, fixer mode `mark`), with an `unlit.toml` whose `[check]` table has one
  command and `max_fixes = 2`.
- The checker command names two files, `story-a.txt` and `story-b.txt`. The checker reports exactly one finding and
  exits 1 **only while both files exist in its working folder and `checked-ok` does not**; otherwise it prints
  `{"findings": []}` and exits 0.
- A milestone with two stories, A and B, independent of each other, one card each.
- The implement phase of A's card writes `story-a.txt`; that of B's card writes `story-b.txt`. Both also write the
  same `IMPLEMENTATION.md` content, so the two tips merge without a conflict. This is not the stand-in's default: on
  its own `fake_claude.py` writes `IMPLEMENTATION.md` naming the card's own plan path, so the tips would conflict
  (add/add). Each branch's edits entry must therefore override `IMPLEMENTATION.md` (see section 4).
- The suite (`--verify`) is the one command `test ! -e story-a.txt -o ! -e story-b.txt -o -e checked-ok`. It passes in
  each card's worktree (only one story file there) and in the integrated worktree only once the marker is present. A
  final verification run before the fix would fail the run; so a `done` run proves the fix came first.

Run: `run --milestone <id> --branch-prefix t --base-branch main --isolation none --verify <suite> --repo-dir <repo>`.

Expected, all through the CLI's parsed envelopes:

1. The run command exits 0 and its `data.done` is `true`.
2. `data.integrated.resolved` is `[]` (no resolve walk; the only subtask under `integrate` is `check`).
3. `status <run_id> --repo-dir <repo>`: the story whose `card_id` is `integrate` holds exactly one subtask, card id
   `check`, whose phase names are `["fix", "recheck"]` (in that order, as the `repair` workflow names them).
4. Each of the two cards' subtasks walked `check` and walked neither `fix` nor `recheck` (each story's own check was
   clean).
5. `t-integrate` holds `checked-ok`, `story-a.txt` and `story-b.txt` (`git cat-file -e t-integrate:<path>` succeeds for
   each).

The phase list matches the code: `DeclaredWorkflowsService.repair(max_fixes)` in
`unlit/modules/workflow/application/services/declared_workflows_service.py` (line 172) declares exactly `fix` then
`recheck`.

## 3. Error paths

None is exercised by this card. The `broken` checker and the walk that does not end `done` after Integrate are
pinned in the `runs` integration tier by card 06.3.2 (M06 spec, section 10, the `tests/modules/runs/` row). If the test
turns red for a reason inside `unlit/`, the defect is fixed with a test of its own in the tier that owns the code and
named in the report (card description).

## 4. The stand-ins: what changes and what must not

All under `tests/acceptance/`; `uv run xarch where` places them in the acceptance tier.

- `fake_checker.py`: takes optional file names as arguments. With none, its behavior is today's exactly (a finding
  while `checked-ok` is missing). With names, it reports the same finding only while every named file exists and
  `checked-ok` does not. Its output document, message `the marker checked-ok is missing`, and exit codes are unchanged.
  Standard library only; docstring updated to state both contracts.
- `checker_stand_ins.py`: `seed_repository` gains a keyword argument, defaulting to no names, whose names are appended
  (shell-quoted) to the checker command. Its docstring and the module docstring state the new contract. `FINDING` and
  `MARKER` keep their values.
- `fake_fixer.py`: unchanged. Mode `mark` commits `checked-ok` in its working folder, which in the `repair` walk is the
  integrated worktree.
- `test_checker_loop.py`: the `Bench` and its fixture grow only as far as this test needs (a milestone id, a second
  story and card, a milestone run, the dry-run branches). The four existing tests keep their names, bodies and
  assertions. The module docstring states that a milestone run's integrated branch is checked too.
- Each story's file is given through `fake_claude.py`'s existing hook: a JSON file `<repo>/.git/fake-claude-implement-edits`
  mapping a subtask's branch to `{path: content}`. Each entry holds two paths: the story's own file, and
  `IMPLEMENTATION.md` with one constant content shared by both entries (the edits are written after the stand-in's own
  `IMPLEMENTATION.md`, so they replace it). The branches come from `run --milestone ... --dry-run`
  (`data.levels[].stories[].subtasks[]`, keys `id` and `branch`), as `tests/scenario/test_bootstrap_milestone_run.py`
  lines 71-87 do. That technique is copied; nothing is imported from `tests/scenario/` (acceptance code imports only
  from `tests/acceptance/`, `unlit/` and third parties), and the file name is written as a constant in
  `tests/acceptance/`.

## 5. Tests

| Test | Tier | Why this tier |
|---|---|---|
| `tests/acceptance/test_checker_loop.py::test_a_finding_of_the_integrated_branch_is_fixed_before_the_final_verification` (new) | acceptance | The claim is about the real wiring: `bootstrap/` builds the app, `unlit run --milestone` reads the profile, the engine passes `config.check` to Integrate, `WorkflowControllerSteps.check` and `WorkflowSubtaskWalker.walk_repair` run real processes. Only the acceptance tier builds the app with `bootstrap/` and asserts on parsed output and exit codes (M06 spec, section 10, acceptance row). |
| The four existing tests of `tests/acceptance/test_checker_loop.py` | acceptance | Re-run unchanged; they prove the stand-ins' default behavior did not move. |

No unit or integration test is added unless a defect is found (section 3). No test asserts on the wall clock, none is
skipped or marked xfail, none reaches a private name, and no `#` comment is written.

Keep the run small: two stories, one card each, one suite command.

## 6. Out of scope

- Any file under `unlit/` (unless a defect is found, section 3).
- Anything under `tests/scenario/` (read and copied at run time only).
- The README and `docs/project/engine-deviations.md` (card "06.3.4 docs" in the plan, the board's docs card).
- A scenario recording or replay expectation.
- The `broken` and not-`done` outcomes after Integrate (card 06.3.2, `runs` integration tier).
- A conflict at Integrate combined with a check (the resolve walk); the test avoids it on purpose.
- This repository's `unlit.toml` `[check]` table, `xarch`, a `--check` flag, and everything else listed in M06 spec
  sections 12 and 13.

## 7. Hand-off to the planner

One task: extend the two stand-ins with defaulted arguments, extend the bench, write the test, run it, then run the
three gates (`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`). The test is new behavior of the
system already built by earlier cards, so it is expected to pass once written; if it fails, the failure is read before
anything changes (section 3). Review focus for the planner to carry: the add/add conflict on `IMPLEMENTATION.md` (both
edits must carry identical content), the per-card suite that must pass with one story file, the stand-in checker's
no-argument default (the four existing tests rely on it), and `--isolation none` (the default `auto` is not wanted
here).
