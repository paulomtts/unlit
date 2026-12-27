# 2.1 tests: the composition tests read `App.ports` — design

Card: `2fa548d7-2b69-454a-bf9e-3aee823f461d`, Plan-Key `bootstrap-untangle/compose-ports`. Kind: refactor.

Parent spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on branch `docs/bootstrap-untangle-spec`
(read with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, section `compose-ports`.

## 1. Goal

`tests/acceptance/test_composition.py` reaches the adapters of `runs` through `app.ports.runs`, the very objects
`build_app` wired and the program runs on, and no longer builds its own copies of them from the bootstrap translator
classes. Every test in the file keeps its assertions and passes unchanged in outcome.

Inherited constraints:

- Parent spec 5.4, lines 336-350: the table of edits for this file; "No assertion changes"; all rows but the last
  (`_EDITED_WALKS`) work before any file moves, so they are one task ahead of the moves.
- Parent spec line 51, `R-SAME`: every contract of section 8 holds, pinned by tests none of which is edited but for
  the lines the spec names.
- Parent spec line 50, `R-WIRES`: `unlit/bootstrap/` ends with only `app.py`, `edges.py`, `ports.py`, `main.py`,
  `settings.py` and `migrations/`. This card serves that goal by removing the test file's imports of the translator
  modules `unlit/bootstrap/board_module_runs_board.py`, `workflow_controller_steps.py`, `runstore_run_records.py`,
  `runstore_outbox_records.py` and `workflow_subtask_walker.py` (all but the one in `_EDITED_WALKS`), so later cards can
  move those modules without touching these lines.
- Parent plan `compose-ports`: requirements `R-WIRES`, `R-SAME`; file `tests/acceptance/test_composition.py` only;
  moves no file. Where the plan and the card differ, the card is right.

## 2. What exists today (fixed facts the change relies on)

- `App.ports: Ports` (`unlit/bootstrap/app.py:259`, built at `app.py:312-322`) has `runs: RunsPorts`
  (`unlit/bootstrap/ports.py:176-202`) with `records`, `outbox`, `board`, `steps` and `walker: Callable[[Run],
  SubtaskWalker]`.
- `_runs` in `app.py` (around lines 760-785) builds them as `RunstoreRunRecords(runstore)`,
  `RunstoreOutboxRecords(runstore)`, `BoardModuleRunsBoard(board)`, `WorkflowControllerSteps(workflow)` and
  `walker(run) = WorkflowSubtaskWalker(workflow, run, StoreLayout(settings.data_dir).run_path(run.id))`: the same
  classes over the same controllers the test builds today, and the walker binds the same run folder the child scripts
  compute as `StoreLayout(app.settings.data_dir).run_path(run_id)` (the scripts' `run.id == run_id`).

So the change swaps a hand-built twin for the wired object; behavior under test does not change.

## 3. Required behavior (observable)

In `tests/acceptance/test_composition.py`, and nowhere else:

| Where | Today | After |
|---|---|---|
| module imports (lines 16, 18) | `from unlit.bootstrap.board_module_runs_board import BoardModuleRunsBoard`, `from unlit.bootstrap.workflow_controller_steps import WorkflowControllerSteps` | both lines gone |
| `test_the_runs_board_write_lock_is_the_repositorys_board_lock_across_processes` | `BoardModuleRunsBoard(app.workflow_board).write_lock(repo)` | `app.ports.runs.board.write_lock(repo)` |
| the 10 steps tests (calls near lines 593, 600, 606, 621, 628, 639, 651, 666, 681, 692) | `WorkflowControllerSteps(app.workflow)` | `app.ports.runs.steps` |
| child script `_LOST_LEASE` | imports `RunstoreRunRecords`; `records = RunstoreRunRecords(app.runstore)` | import gone; `records = app.ports.runs.records` |
| child script `_QUEUED` | imports `RunstoreOutboxRecords`, `RunstoreRunRecords`; builds both | imports gone; `records, outbox = app.ports.runs.records, app.ports.runs.outbox` |
| child script `_RUN_CHECKPOINT` | imports `RunstoreRunRecords`; `records = RunstoreRunRecords(app.runstore)` | import gone; `records = app.ports.runs.records` |
| child script `_BUSY_WALK` | imports `WorkflowSubtaskWalker`, `StoreLayout`; `folder = ...`; `WorkflowSubtaskWalker(app.workflow, run, folder).walk_task(` | the `WorkflowSubtaskWalker` import, the `StoreLayout` import and the `folder =` line gone (nothing else in the script reads them); `app.ports.runs.walker(run).walk_task(` |
| child script `_REPAIR_WALK` | imports `WorkflowSubtaskWalker`; `WorkflowSubtaskWalker(app.workflow, run, folder).walk_repair(` | import gone; `app.ports.runs.walker(run).walk_repair(`; the `StoreLayout` import and `folder =` stay, since the script reads `folder.rglob("prompt.txt")` for its prompts |

Every argument passed to `write_lock`, `run_git`, `workflow_digests`, `check`, `walk_task` and `walk_repair` stays as
it is. Every `assert`, `pytest.raises` and `match=` stays byte for byte. After the change, `grep -n
"WorkflowControllerSteps\|BoardModuleRunsBoard\|RunstoreRunRecords\|RunstoreOutboxRecords" tests/acceptance/test_composition.py`
prints nothing, and `grep -n WorkflowSubtaskWalker` prints only the lines inside `_EDITED_WALKS`.

Error paths stay as they are and are still pinned by the same tests: `run_git` on a relative path raises `ValueError`
("run_git needs an absolute path for repo"); a bad workflow declaration raises `InvalidWorkflowError` with its problems;
`check` on a missing worktree raises `ValueError`; a busy store during a walk surfaces the `save_checkpoint` "stayed busy
or locked" error; the repair walk refuses a run with no checker. If any of these turns red after the swap, the wired
adapter differs from the hand-built one: that is a finding to report, not an assertion to edit.

Formatting: lines stay within the repository's ruff line length; a call that becomes shorter may fit on one line, but
the engineer does not reflow code the card does not touch.

## 4. Tests that prove it

No test is added and no assertion changes (card; parent spec 5.4 line 350). The proof is the existing tests of the
file, run on real code, all in the **acceptance** tier (`tests/acceptance/`), because they build the real app with
`build_app` and, for the child scripts, in a real child process — the composition of the whole program, which is what
acceptance owns:

1. `test_the_runs_board_write_lock_is_the_repositorys_board_lock_across_processes` — the wired `runs.board` lock is the
   repository's board lock seen by another process.
2. `test_the_runs_steps_adapter_runs_git_through_workflow` (both parameters) — wired `runs.steps.run_git`.
3. `test_the_runs_steps_adapter_raises_what_workflow_refuses_as_a_value_error`.
4. `test_the_steps_adapter_answers_the_two_bundled_digests`.
5. `test_the_steps_adapter_answers_the_workflows_its_fake_answers` (four parameters).
6. `test_the_steps_adapter_raises_what_workflow_refuses_of_a_declaration`.
7. `test_the_runs_steps_adapter_checks_a_clean_worktree`.
8. `test_the_runs_steps_adapter_answers_findings_with_the_report`.
9. `test_the_runs_steps_adapter_fingerprints_the_run_s_protected_paths`.
10. `test_the_runs_steps_adapter_answers_a_broken_checker_with_its_message`.
11. `test_the_runs_steps_adapter_refuses_a_worktree_that_is_not_there_as_a_value_error`.
12. The tests that run `_LOST_LEASE`, `_QUEUED`, `_RUN_CHECKPOINT`, `_BUSY_WALK` and `_REPAIR_WALK` in a child process
    (wired `runs.records`, `runs.outbox`, `runs.walker(run)`), including the repair-walk modes (checked, unchecked,
    reserved, paused) and the prompt marker check that reads `folder`.
13. The test that runs `_EDITED_WALKS` — untouched, still green, shows the out-of-scope script is unaffected.

Verification: `uv run pytest -q tests/acceptance/test_composition.py` during the work; the gates
`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` at the end, all green with this card alone.

## 5. Out of scope

- `_EDITED_WALKS`: it builds the walker around a recording stub with no app; its import line changes in the card that
  moves the walker (parent spec 5.4, last row).
- `_WALK`, `_RUN_LOG`, `_APP`, `_LOCK_PROBE`, `_BOARD_LOCK_PROBE`, `_WORKTREE` and every helper not listed in section 3.
- Every other test file, including the `workflow` tests of parent spec 5.4 lines 352-355 (sibling work).
- Any file under `unlit/`; moving or deleting any translator module (sibling cards of the `bootstrap-untangle`
  milestone); `tests/fakes/`, `tests/architecture/`, `tests/recordings/`, `architecture/unlit/unlit.yaml`, `ruff.toml`,
  `pyproject.toml`.

## 6. Rules and stop conditions

- No `#` comments in `tests/` (tool directives excepted). No new docstrings are needed.
- No file is created or moved, so `xarch where` is not needed.
- Expected size: about 30-45 changed lines (`git diff -M --numstat`), far under 300. If it would pass 300, stop and say
  so.
- If an existing assertion turns red, or `app.ports.runs` lacks an attribute named here, stop and report it; do not
  edit the assertion, the product code or a guard.

## 7. Handoff to the planner

One task is enough: the edits are a single mechanical swap in one file whose existing tests are the proof, and a
reviewer could not usefully approve half of it. Steps, in the writing-plans format: (1) run the file's tests to record
the green baseline; (2) make the module-level edits (imports, `write_lock`, the 10 `steps` calls); (3) make the five
child-script edits; (4) grep as in section 3 to confirm no stray reference; (5) run the file's tests, then
`uv run ruff check` and `uv run xarch check --strict`; (6) commit with the `Plan-Hash` trailer.

Review Focus candidates for the plan (inputs a swap like this can break without a red test):

- `_BUSY_WALK` keeps an unused `StoreLayout` import or `folder` variable — ruff does not lint code inside a string, so
  the reviewer reads the script by eye.
- `_REPAIR_WALK` loses `folder` or its `StoreLayout` import — the script would fail with `NameError` in the child and
  the test would read it as a changed outcome.
- A child-script edit breaks the dedented indentation of the string, giving an `IndentationError` in the child.
- A stray import of a translator module stays inside a script string, where ruff's unused-import check cannot see it.
- `_EDITED_WALKS` edited by mistake.
