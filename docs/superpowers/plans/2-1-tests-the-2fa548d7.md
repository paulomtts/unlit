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

---

# 2.1 tests: the composition tests read `App.ports` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/acceptance/test_composition.py` reaches the `runs` adapters through `app.ports.runs` (the objects
`build_app` wired) instead of building twins from the bootstrap translator classes, with every assertion unchanged.

**Architecture:** One mechanical swap in one test file. Module-level tests replace `BoardModuleRunsBoard(app.workflow_board)`
with `app.ports.runs.board` and `WorkflowControllerSteps(app.workflow)` with `app.ports.runs.steps`; four child-process
script strings replace their hand-built `RunstoreRunRecords`, `RunstoreOutboxRecords` and `WorkflowSubtaskWalker` with
`app.ports.runs.records`, `.outbox` and `.walker(run)`. The existing tests are the proof; none is added.

**Tech Stack:** Python 3, pytest, ruff (line length 140), xarch.

**Spec:** `docs/superpowers/specs/2-1-tests-the-2fa548d7.md` (prepended below in full).

## Global Constraints

- Edit `tests/acceptance/test_composition.py` only. No file under `unlit/` changes; no file is created or moved.
- "No assertion changes": every `assert`, `pytest.raises` and `match=` stays byte for byte.
- Every argument passed to `write_lock`, `run_git`, `workflow_digests`, `check`, `walk_task` and `walk_repair` stays as it is.
- `_EDITED_WALKS` is not touched (its `WorkflowSubtaskWalker` import and use stay).
- No `#` comments in `tests/` (tool directives excepted).
- Lines stay within ruff's 140; a call that becomes shorter may fit on one line, but do not reflow code the card does not touch.
- Expected size: about 30-45 changed lines; if it would pass 300, stop and say so.
- If an existing assertion turns red, or `app.ports.runs` lacks an attribute named here, stop and report it; do not edit the assertion, the product code or a guard.
- Never write scratch files to `/tmp` or `/dev/shm` by name.

## Review Focus

- `_BUSY_WALK` keeps an unused `StoreLayout` import or `folder =` line: ruff does not lint inside a string, so the reviewer reads the script by eye; the grep in Task 1 Step 6 prints both lines' absence.
- `_REPAIR_WALK` loses `folder` or its `StoreLayout` import: the child would die with `NameError` and the repair-walk tests would fail; Step 6's grep checks both are still there, and Step 7 runs the four repair-walk tests.
- A child-script edit breaks the indentation inside the `textwrap.dedent` string, giving `IndentationError` in the child: Step 7 runs every child-script test.
- A stray translator import stays inside a script string, invisible to ruff: Step 6's grep over the whole file catches it.
- `_EDITED_WALKS` edited by mistake: Step 6 checks `WorkflowSubtaskWalker` appears only on its two lines, and `git diff` must show no hunk between `_EDITED_WALKS = ` and `_CHECKER = `.

---

### Task 1: The composition tests read `app.ports.runs`

**Files:**
- Modify: `tests/acceptance/test_composition.py` (lines 16, 18, 123-270, 365-425, 572-693)
- Test: `tests/acceptance/test_composition.py` (the file's own tests are the proof)

**Interfaces:**
- Consumes (existing, `unlit/bootstrap/ports.py:176-202`, built in `unlit/bootstrap/app.py` `_runs`):
  `App.ports.runs: RunsPorts` with `records: RunRecords` (`RunstoreRunRecords(runstore)`),
  `outbox: OutboxRecords` (`RunstoreOutboxRecords(runstore)`), `board: RunsBoard` (`BoardModuleRunsBoard(workflow_board)`),
  `steps: WorkflowSteps` (`WorkflowControllerSteps(workflow)`), `walker: Callable[[Run], SubtaskWalker]`
  (`WorkflowSubtaskWalker(workflow, run, StoreLayout(settings.data_dir).run_path(run.id))`).
- Produces: nothing new.

- [ ] **Step 1: Record the green baseline**

Run: `timeout 600 uv run pytest -q tests/acceptance/test_composition.py`
Expected: all tests pass (note the count, e.g. `N passed`). If anything is red before you edit, stop and report it.

- [ ] **Step 2: Remove the two module imports**

In `tests/acceptance/test_composition.py`, the imports block reads:

```python
from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.board_module_runs_board import BoardModuleRunsBoard
from unlit.bootstrap.settings import Settings
from unlit.bootstrap.workflow_controller_steps import WorkflowControllerSteps
```

Replace it with:

```python
from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.settings import Settings
```

- [ ] **Step 3: Swap the board lock and the ten steps calls**

Make exactly these replacements (left: today, right: after). Nothing else on each line changes.

In `test_the_runs_board_write_lock_is_the_repositorys_board_lock_across_processes`:

```python
    with BoardModuleRunsBoard(app.workflow_board).write_lock(repo):
```
becomes
```python
    with app.ports.runs.board.write_lock(repo):
```

In `test_the_runs_steps_adapter_runs_git_through_workflow`:

```python
    assert WorkflowControllerSteps(app.workflow).run_git(repo, argv) == answered
```
becomes
```python
    assert app.ports.runs.steps.run_git(repo, argv) == answered
```

In `test_the_runs_steps_adapter_raises_what_workflow_refuses_as_a_value_error`:

```python
        WorkflowControllerSteps(app.workflow).run_git(Path("repo"), ("status",))
```
becomes
```python
        app.ports.runs.steps.run_git(Path("repo"), ("status",))
```

In `test_the_steps_adapter_answers_the_two_bundled_digests`:

```python
    assert WorkflowControllerSteps(app.workflow).workflow_digests(None, None) == {
```
becomes
```python
    assert app.ports.runs.steps.workflow_digests(None, None) == {
```

In `test_the_steps_adapter_answers_the_workflows_its_fake_answers`:

```python
    assert list(WorkflowControllerSteps(app.workflow).workflow_digests(max_fixes, task_edits)) == names
```
becomes
```python
    assert list(app.ports.runs.steps.workflow_digests(max_fixes, task_edits)) == names
```

In `test_the_steps_adapter_raises_what_workflow_refuses_of_a_declaration`:

```python
        WorkflowControllerSteps(app.workflow).workflow_digests(None, {"steps": ["worktree"]})
```
becomes
```python
        app.ports.runs.steps.workflow_digests(None, {"steps": ["worktree"]})
```

In `test_the_runs_steps_adapter_checks_a_clean_worktree`:

```python
    verdict = WorkflowControllerSteps(app.workflow).check(repo, Checker(commands=[a_checker(tmp_path, "clean")]))
```
becomes
```python
    verdict = app.ports.runs.steps.check(repo, Checker(commands=[a_checker(tmp_path, "clean")]))
```

In `test_the_runs_steps_adapter_answers_findings_with_the_report`:

```python
    verdict = WorkflowControllerSteps(app.workflow).check(repo, Checker(commands=[a_checker(tmp_path, "findings")]))
```
becomes
```python
    verdict = app.ports.runs.steps.check(repo, Checker(commands=[a_checker(tmp_path, "findings")]))
```

In `test_the_runs_steps_adapter_fingerprints_the_run_s_protected_paths` (keep the two-line call shape; only the callee changes):

```python
    verdict = WorkflowControllerSteps(app.workflow).check(
        repo, Checker(commands=[a_checker(tmp_path, "clean")], protected=["guard.md"]),
    )
```
becomes
```python
    verdict = app.ports.runs.steps.check(
        repo, Checker(commands=[a_checker(tmp_path, "clean")], protected=["guard.md"]),
    )
```

In `test_the_runs_steps_adapter_answers_a_broken_checker_with_its_message`:

```python
    verdict = WorkflowControllerSteps(app.workflow).check(repo, Checker(commands=[command]))
```
becomes
```python
    verdict = app.ports.runs.steps.check(repo, Checker(commands=[command]))
```

In `test_the_runs_steps_adapter_refuses_a_worktree_that_is_not_there_as_a_value_error`:

```python
        WorkflowControllerSteps(app.workflow).check(tmp_path / "nowhere", Checker(commands=[a_checker(tmp_path, "clean")]))
```
becomes
```python
        app.ports.runs.steps.check(tmp_path / "nowhere", Checker(commands=[a_checker(tmp_path, "clean")]))
```

- [ ] **Step 4: Edit the three records scripts**

`_LOST_LEASE` — the head of the string reads:

```python
    import sqlite3
    from unlit.bootstrap.runstore_run_records import RunstoreRunRecords
    from unlit.modules.runs.contract import Run
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records = RunstoreRunRecords(app.runstore)
    records.locate(repo)
```

Replace it with (same four-space indentation as the rest of the string):

```python
    import sqlite3
    from unlit.modules.runs.contract import Run
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records = app.ports.runs.records
    records.locate(repo)
```

`_QUEUED` — the head reads:

```python
    from datetime import UTC, datetime
    from unlit.bootstrap.runstore_outbox_records import RunstoreOutboxRecords
    from unlit.bootstrap.runstore_run_records import RunstoreRunRecords
    from unlit.modules.runs.contract import Run
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records, outbox = RunstoreRunRecords(app.runstore), RunstoreOutboxRecords(app.runstore)
    records.locate(repo)
```

Replace it with:

```python
    from datetime import UTC, datetime
    from unlit.modules.runs.contract import Run
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records, outbox = app.ports.runs.records, app.ports.runs.outbox
    records.locate(repo)
```

`_RUN_CHECKPOINT` — the head reads:

```python
    from datetime import UTC, datetime
    from unlit.bootstrap.runstore_run_records import RunstoreRunRecords
    from unlit.modules.runs.contract import Run, StoryRun, SubtaskRun
    from unlit.modules.runs.domain.errors import RecordsRefusedError
    from unlit.modules.runstore.contract import CheckpointEntry, Recorded, SaveCheckpoint
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records = RunstoreRunRecords(app.runstore)
    records.locate(repo)
```

Replace it with:

```python
    from datetime import UTC, datetime
    from unlit.modules.runs.contract import Run, StoryRun, SubtaskRun
    from unlit.modules.runs.domain.errors import RecordsRefusedError
    from unlit.modules.runstore.contract import CheckpointEntry, Recorded, SaveCheckpoint
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records = app.ports.runs.records
    records.locate(repo)
```

- [ ] **Step 5: Edit the two walk scripts**

`_BUSY_WALK` — remove the line

```python
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
```

remove the line

```python
    from unlit.modules.runstore.domain.store_layout import StoreLayout
```

remove the line (after `assert isinstance(held, RunHeld)`)

```python
    folder = StoreLayout(app.settings.data_dir).run_path(run_id)
```

and change

```python
            WorkflowSubtaskWalker(app.workflow, run, folder).walk_task(
```
to
```python
            app.ports.runs.walker(run).walk_task(
```

After the edit the head of `_BUSY_WALK` reads:

```python
    import sqlite3
    from unlit.kernel.stop import StopSignal
    from unlit.modules.runs.contract import Card, Run, SubtaskRun
    from unlit.modules.runstore.contract import HoldRun, RecordRun, RecordStory, RecordSubtaskRow, ReleaseRun, RunHeld
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    run = Run(
```

`_REPAIR_WALK` — remove only the line

```python
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
```

and change

```python
            end = WorkflowSubtaskWalker(app.workflow, run, folder).walk_repair(
```
to
```python
            end = app.ports.runs.walker(run).walk_repair(
```

Keep `from unlit.modules.runstore.domain.store_layout import StoreLayout` and
`folder = StoreLayout(app.settings.data_dir).run_path(run_id)` in `_REPAIR_WALK`: its last lines read
`folder.rglob("prompt.txt")`. The walker binds the same folder (`StoreLayout(settings.data_dir).run_path(run.id)`, and
`run.id == run_id`), so the prompts the walk writes land where the script reads them.

Do not touch `_EDITED_WALKS` or any other script.

- [ ] **Step 6: Grep for strays**

Run:

```bash
grep -n "WorkflowControllerSteps\|BoardModuleRunsBoard\|RunstoreRunRecords\|RunstoreOutboxRecords\|unlit.bootstrap.runstore_\|unlit.bootstrap.board_module\|unlit.bootstrap.workflow_controller" tests/acceptance/test_composition.py
grep -n "WorkflowSubtaskWalker" tests/acceptance/test_composition.py
grep -n "StoreLayout\|folder = " tests/acceptance/test_composition.py
git diff --stat
```

Expected:
- the first grep prints nothing;
- the second prints exactly two lines, both inside `_EDITED_WALKS` (its `from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker` and `walker = WorkflowSubtaskWalker(workflow, run, repo.parent / "run")`);
- the third prints the `StoreLayout` import and `folder =` lines of `_WALK`, the `StoreLayout` import and use of `_RUN_LOG`, and the `StoreLayout` import and `folder =` line of `_REPAIR_WALK` — and none from `_BUSY_WALK`;
- `git diff --stat` shows only `tests/acceptance/test_composition.py`, roughly 20 insertions and 30 deletions.

Also read `git diff` and confirm no hunk touches `_EDITED_WALKS` and no `assert`/`pytest.raises`/`match=` line changed.

- [ ] **Step 7: Run the file's tests and the static gates**

Run: `timeout 600 uv run pytest -q tests/acceptance/test_composition.py`
Expected: the same count passes as in Step 1, nothing fails. A red test here means the wired adapter differs from the
hand-built one (or a script edit broke its string): report it, do not edit an assertion.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violations.

- [ ] **Step 8: Commit**

```bash
hash=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/2-1-tests-the-2fa548d7.md | head -1)
echo "Plan-Hash is [$hash]"
git add tests/acceptance/test_composition.py
git commit -m "tests(acceptance): the composition tests read the wired runs adapters from App.ports" \
  -m "The runs board, steps, records, outbox and walker come from app.ports.runs instead of twins built from the bootstrap translator classes. No assertion changes; _EDITED_WALKS is untouched." \
  -m "Plan-Hash: $hash"
```

Expected: the hash printed is not empty.

---

## Self-review

- Spec coverage: section 3 table rows — imports (Step 2), `write_lock` and the 10 steps calls (Step 3, eleven
  replacements: one board, two `run_git`, three `workflow_digests`, five `check`), `_LOST_LEASE`/`_QUEUED`/`_RUN_CHECKPOINT`
  (Step 4), `_BUSY_WALK`/`_REPAIR_WALK` (Step 5); the greps of section 3 (Step 6); section 4 verification (Steps 1, 7);
  section 6 stop conditions (Global Constraints, Step 7); section 7 handoff order (Steps 1-8).
- Placeholders: none.
- Names: `app.ports.runs.{board,steps,records,outbox,walker}` match `RunsPorts` in `unlit/bootstrap/ports.py`.
- Review Focus: each line is checked by Step 6 or Step 7.

<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text e4e321b5 -->
