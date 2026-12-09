# 06.1.7 workflow: the use case that checks a worktree — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `WorkflowController.check_worktree`, which runs a checker once in a worktree through `CheckService.run` (no attempt folder, no run id, no card id) and answers `WorktreeChecked`, `CheckUnrunnable` or `StepRefused`.

**Architecture:** Three new contract types in `unlit/modules/workflow/contract/`, one new use case method on the existing `WorkflowController`, which gains a required keyword-only `checks: CheckService`. The three places that build the controller (`unlit/bootstrap/app.py`, `tests/modules/workflow/application/helpers.py`, `tests/modules/workflow/walk_rig.py`) pass it. One new integration test file drives every result variant through the real controller over `tests/fakes/`.

**Tech Stack:** Python 3, frozen dataclasses, pytest, ruff (line length 140), `xarch check --strict`.

**Spec:** `docs/superpowers/specs/06-1-7-workflow-the-use-7b6b749c.md` (prepended verbatim below).

## Global Constraints

- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on): not history, not implementation, no comparison with `am`.
- Nothing under `tests/scenario/` is touched. No `xarch` (or any checker name) appears under `unlit/`.
- `contract/` may not use `typing.Any`; `Mapping` comes from `collections.abc`.
- `unlit/bootstrap/` gets no new file and no new class; only `checks=checks` is added in `_workflow` of `app.py`.
- No change to `CheckService`, `CheckError` or `StepRefused`. No workflow, digest, event, binding or run row changes.
- This card turns no existing test red and changes no existing assertion.
- Never loosen the profile, a guard, a gate or an existing test.
- Never run `pkill -f`, `pkill` by name or `killall`; stop a stuck test with `timeout` (for example `timeout 600 uv run pytest -q`).

## Review Focus

The spec's rows cover each result variant once. The five inputs a caller is next most likely to send, each pinned by a
row added to `ROWS` in Task 1 (values checked against `CheckService` today):

1. A **relative worktree** (`Path("wt")`): refused, nothing run —
   `StepRefused("check.run needs an existing absolute worktree directory, got PosixPath('wt')")`.
2. A **protected entry that leaves the repository** (`protected=("../x",)`): refused before any command runs —
   `StepRefused("a protected path must be a relative path inside the repository, got '../x'")`. Proves a bad
   `checks.protected` is a refusal, not a crash.
3. **Only blank commands** (`CheckSettings(("  ",))`): refused, nothing run —
   `StepRefused("check.run needs at least one checker command, got ('  ',)")`.
4. A **checker that prints no findings document** (exit 0, stdout `not json`): unrunnable, not clean —
   `CheckUnrunnable('lint printed no findings document (one JSON object with a "findings" list): the output is not JSON: Expecting value: line 1 column 1 (char 0) (argv=[\'lint\'])')`.
   The most dangerous misreading would be "no findings, so clean".
5. An **unexpected error** (`RuntimeError("boom")`, and `CheckError` is itself a `RuntimeError`): propagates; pinned
   by `test_an_unexpected_error_propagates`, which also proves the `except CheckError` branch does not catch a plain
   `RuntimeError`.

---

# The spec (prepended verbatim)

# 06.1.7 workflow: the use case that checks a worktree

Card `7b6b749c-1f6a-4313-b0b7-aeaf8f832308`, subtask of story S1 (`4dbd9e76`). Parent design:
`git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (cited below as **M06**, by
section and line). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part
`06.1.6` (lines 153-176), the `check_worktree` lines (159, 161, 162-163) and `test_check_worktree.py` (line 176).

## 1. What this card delivers

One new use case of the `workflow` module, `WorkflowController.check_worktree`: run a checker once in a worktree and
answer its report as a result, with no attempt folder, no run id and no card id. It is what a milestone run will call on
the integrated branch after Integrate (M06 8, lines 284-290); the caller in `runs` and its port are a later card.

Card 06.1.6 as landed (commits `d0529cc3`..`cb331c99`) did the walk only; the plan put these lines in its part, so this
card adds them. Nothing else of part 06.1.6 is reopened.

## 2. Inherited constraints

- M06 5.5, lines 209-211: `CheckWorktree(worktree: Path, checks: CheckSettings)` →
  `WorktreeChecked(report)` | `CheckUnrunnable(message)` | `StepRefused(message)`, over `CheckService.run` with no
  attempt folder.
- M06 5.1, lines 141-150: `CheckService.run(checks, worktree, protected=(), *, log_dir=None, run_id=None, card=None)`;
  `ValueError` before anything runs for a worktree that is not an existing absolute folder or a malformed command;
  `CheckError` for a broken checker.
- M06 3.1, lines 88-112: the report is exactly `clean`, `count`, `findings`, `detail`, `protected`, in that order; the
  brief's last line `All of them: ...` appears only when the step has an attempt folder, so here it never does.
- M06 6.2 (lines 223-228) and 6.1 (lines 215-221): the report's `protected` fingerprint always covers `unlit.toml` when
  it exists, plus each entry of `checks.protected`.
- M06 9, lines 320-323: **no checker, no difference.** This card adds a use case nobody calls yet; no workflow, digest,
  event, binding or run row changes.
- M06 9, lines 326-331: the only existing tests this milestone may turn are the named table pins; none belongs to this
  card. **This card turns no existing test red** and changes no existing assertion.
- M06 10, line 345: `test_check_worktree.py` is an integration test.
- M06 8, lines 299-302: `unlit/bootstrap/` gets no new file and no new class; `app.py` builds `CheckService` (it
  already does, `_workflow`, line 590).
- The card's rules: the engine names no checker (no `xarch` under `unlit/`); no `#` comments; docstrings state the
  contract only; nothing under `tests/scenario/`; `uv run xarch where` before any new file; the test of each verdict and
  refusal first.

## 3. Behavior

### 3.1 The contract (`unlit/modules/workflow/contract/`)

- `commands.py`: a frozen dataclass `CheckWorktree` with exactly the fields `worktree: Path`, `checks: CheckSettings`,
  in that order. Its docstring: run the checker `checks.commands` once, in order, in `worktree`, an existing absolute
  folder, and fingerprint `unlit.toml` and `checks.protected`; `checks.max_fixes` is not used. It validates nothing.
- `results.py`:
  - `WorktreeChecked(report: Mapping[str, object])`, frozen: every checker command ran; `report` is the check's report
    (`clean`, `count`, `findings`, `detail`, `protected`), clean or not. Findings are not a failure of this use case:
    the caller reads `report["clean"]`.
  - `CheckUnrunnable(message: str)`, frozen: a checker command could not be started, printed no findings document, or
    exited non-zero with no finding; no later command ran; `message` names it and its arguments.
  - `CheckWorktreeResult = WorktreeChecked | CheckUnrunnable | StepRefused`, with a one-line docstring after it
    ("What checking a worktree answers."), placed like `VerifySuiteResult`.
  - `contract/` may not use `typing.Any`; `Mapping` comes from `collections.abc`.
- `contract/__init__.py` imports `CheckWorktree`, `WorktreeChecked`, `CheckUnrunnable`, `CheckWorktreeResult` and lists
  each in `__all__`, in the file's existing order convention.
- `StepRefused` is reused unchanged. Its docstring says "refused before git ran"; `verify_suite` already uses it for a
  refusal before any command ran, and this card does not edit it.

### 3.2 The use case (`WorkflowController.check_worktree`)

`WorkflowController.__init__` gains a required keyword-only argument `checks: CheckService`, placed after `suite`
(stored as `self._checks`). It is required, like every other service the controller takes.

`check_worktree(cmd: CheckWorktree) -> CheckWorktreeResult` calls exactly
`self._checks.run(cmd.checks.commands, cmd.worktree, cmd.checks.protected)`: no `log_dir`, no `run_id`, no `card`.

| What happens | Answer | Observable |
|---|---|---|
| every command printed a findings document with no finding | `WorktreeChecked(report)`, `report["clean"] is True`, `detail == ""` | each command ran once, in order, in `worktree`, with no environment overlay (`env is None`) |
| one or more findings | `WorktreeChecked(report)`, `clean` `False`, the brief as `detail`, **no** `All of them:` line | as above; a command with findings and a non-zero exit is still a finding, not a failure |
| `CheckError` (cannot start; no findings document; non-zero exit with no finding) | `CheckUnrunnable(str(error))` | no later command ran; nothing written |
| `ValueError` (worktree not an existing absolute folder; no non-blank command; malformed commands or `protected`) | `StepRefused(str(error))` | no command ran |
| anything else (for example an `OSError` other than the three a start failure maps, or a `RuntimeError`) | propagates unchanged | — |

Nothing is written: no suite log, no `findings.json`. The report's `protected` holds the sha256 of `unlit.toml` and of
each file at or under an entry of `cmd.checks.protected`, keyed by posix path relative to the worktree.

The docstring states this contract, in the shape of `verify_suite`'s: one sentence per result variant, then "Any other
exception propagates."

### 3.3 Wiring (the lines the card names, plus one the card missed)

- `unlit/bootstrap/app.py`, `_workflow`: pass `checks=checks` to `WorkflowController(...)`; `checks` is already built
  there. No other line of `bootstrap/` changes.
- `tests/modules/workflow/application/helpers.py`, `walk_parts`: pass
  `checks=CheckService(runner, FakeSuiteLogs(), files, git)`, importing `CheckService`. Its docstring gains that the
  check service shares `runner`, `files` and `git` and never writes its logs.
- **Disagreement with the card, the code wins:** the card names two places that build the controller; there is a third,
  `tests/modules/workflow/walk_rig.py` (the `WorkflowController(...)` call near line 532). With a required argument,
  every walk-rig test would turn red without it. It gains one line,
  `checks=CheckService(self.runner, self.logs, self.files, self.git)` (`CheckService` is already imported there). No
  assertion changes.

## 4. Tests

All new tests go in one new file, `tests/modules/workflow/application/test_check_worktree.py`. `uv run xarch where`
gives it: **integration tier**, mirrors `application/controller.py`; one `Result` variant per path, driven through the
real controller, ports from `tests/fakes/`. That is why it is integration and not unit: it drives a use case through its
controller with a fake runner and fake files, and asserts the `Result`. Its shape follows `test_verify_suite.py`: a
module docstring starting `Integration:`, a `ROWS` list of `pytest.param(given, when, then, ran, id=...)`, one
parametrized test asserting `(result, runner.calls) == (then, ran)` (the full call triples, so `env is None` is pinned).

Fixtures: `WT = "/case/wt"`, `ROOT = Path(WT)`; `files = FakeFiles(files={ROOT / "unlit.toml": PROFILE, ROOT /
"pyproject.toml": b"project"}, folders=[ROOT])` with `PROFILE = b"[verify]\ncommands = []\n"`; the runner
`FakeCommandRunner(given, directories=[WT])`; the controller `walk_parts(runner=runner, files=files).controller`.
`FINGERPRINT = {"pyproject.toml": sha(b"project"), "unlit.toml": sha(PROFILE)}` when `protected=("pyproject.toml",)`,
`{"unlit.toml": sha(PROFILE)}` otherwise.

`test_check_worktree` rows (values pinned against `CheckService` today):

1. **a clean check is checked and clean**: `lint` answers `CommandResult(0, '{"findings": []}\n', "")`;
   `CheckWorktree(ROOT, CheckSettings(("lint",)))` →
   `WorktreeChecked({"clean": True, "count": 0, "findings": [], "detail": "", "protected": {"unlit.toml": sha(PROFILE)}})`;
   ran `[(["lint"], WT, None)]`.
2. **findings are checked, not unrunnable, and name no findings file**: `lint` answers
   `CommandResult(1, '{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}\n', "")`;
   `CheckWorktree(ROOT, CheckSettings(("lint",), protected=("pyproject.toml",)))` →
   `WorktreeChecked({"clean": False, "count": 1, "findings": [{"command": "lint", "message": "unused import", "file":
   "a.py", "line": 3, "rule": "F401", "fix": None, "hint": None}], "detail": "1 finding(s) from the check:\n- a.py:3:
   unused import [F401]", "protected": FINGERPRINT})`; ran `[(["lint"], WT, None)]`. This row also proves
   `cmd.checks.protected` reaches the service.
3. **two commands run in order**: `lint-a` clean, `lint-b` clean → `WorktreeChecked` clean; ran
   `[(["lint-a"], WT, None), (["lint-b"], WT, None)]`.
4. **a checker that cannot start is unrunnable naming it**: `nope` raises
   `FileNotFoundError(2, "No such file or directory", "nope")`; `CheckSettings(("nope", "lint"))` →
   `CheckUnrunnable("could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])")`; ran
   `[(["nope"], WT, None)]` (the later `lint` did not run).
5. **a checker that fails with no finding is unrunnable**: `lint` answers `CommandResult(2, '{"findings": []}\n', "")`
   → `CheckUnrunnable("lint exited 2 but reported no finding (argv=['lint'])")`; ran `[(["lint"], WT, None)]`.
6. **a worktree that does not exist is refused**: `CheckWorktree(Path("/case/missing"), CheckSettings(("lint",)))` →
   `StepRefused("check.run needs an existing absolute worktree directory, got PosixPath('/case/missing')")`; ran `[]`.
7. **a checker with no command is refused**: `CheckSettings(())` →
   `StepRefused("check.run needs at least one checker command, got ()")`; ran `[]`.

`test_an_unexpected_error_propagates` (separate test): `lint` raises `RuntimeError("boom")`; `check_worktree` raises
`RuntimeError` matching `boom` (`pytest.raises`), proving neither `except` branch swallows it.

Write the file first; it fails on the import of `CheckWorktree` (and after the contract exists, on
`walk_parts(...).controller` lacking `check_worktree`), then passes.

No other test is added. The contract tables in `tests/modules/workflow/contract/test_commands.py` and
`test_results.py` are not pins of every contract type (they already omit `VerifySuite` and the `Suite*` results), so
they gain no row; the rows above construct every new type through the controller.

## 5. Files

- Modify: `unlit/modules/workflow/contract/commands.py` (`CheckWorktree`)
- Modify: `unlit/modules/workflow/contract/results.py` (`WorktreeChecked`, `CheckUnrunnable`, `CheckWorktreeResult`)
- Modify: `unlit/modules/workflow/contract/__init__.py` (imports, `__all__`)
- Modify: `unlit/modules/workflow/application/controller.py` (`checks` argument, `check_worktree`, imports of
  `CheckService` and `CheckError`)
- Modify: `unlit/bootstrap/app.py` (`_workflow`: `checks=checks` only)
- Modify: `tests/modules/workflow/application/helpers.py` (`walk_parts`: the `checks` argument)
- Modify: `tests/modules/workflow/walk_rig.py` (the `checks` argument only)
- Create: `tests/modules/workflow/application/test_check_worktree.py`

## 6. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone.

## 7. Out of scope

- The port `WorkflowSteps.check` in `runs` and its implementation in `unlit/bootstrap/workflow_controller_steps.py`
  (card 06.3.2), and everything else of M06 8 (Integrate's four outcomes, `walk_repair`).
- The walk, `WalkService`, `CheckSettings` itself, the workflows (card 06.1.6 and earlier).
- Any change to `CheckService`, `CheckError` or `StepRefused`.
- No command, flag, exit code, event kind, envelope change or engine deviation; no edit under `tests/scenario/`.
- Milestone-wide (M06 12, lines 377-396; 13, lines 398-404): `xarch`, a `[check]` table in this repository's
  `unlit.toml`, a `--check` flag, a report mode, a warn-only checker, severities, patterns in `check.protected`, a time
  limit for `fix`, checks of the resolver's walks, phases 07 to 09, moves out of `bootstrap/`, `docs/roadmap.html`.

---

# Tasks

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/workflow/contract/commands.py` | Modify (append after `VerifySuite`) | `CheckWorktree` command |
| `unlit/modules/workflow/contract/results.py` | Modify (after `VerifySuiteResult`) | `WorktreeChecked`, `CheckUnrunnable`, `CheckWorktreeResult` |
| `unlit/modules/workflow/contract/__init__.py` | Modify | re-export the four names, listed in `__all__` |
| `unlit/modules/workflow/application/controller.py` | Modify | `checks: CheckService` argument; `check_worktree` use case |
| `unlit/bootstrap/app.py` | Modify (`_workflow`, the `WorkflowController(...)` call at line ~630) | `checks=checks` |
| `tests/modules/workflow/application/helpers.py` | Modify (`walk_parts`) | pass a `CheckService` over the same fakes |
| `tests/modules/workflow/walk_rig.py` | Modify (the `WorkflowController(...)` call at line ~532) | pass a `CheckService` over the rig's fakes |
| `tests/modules/workflow/application/test_check_worktree.py` | Create | integration test: one row per result path |

`uv run xarch where tests/modules/workflow/application/test_check_worktree.py` says: test, **integration tier**,
mirrors `application/controller.py` in module `workflow`; may import the module's `application/`, `domain/`,
`contract/`, `kernel/`, `tests/fakes/` and test code from `tests/modules/workflow/` only.

One task: the contract, the use case, the three constructor sites and the test are one deliverable. The controller's
new argument is required, so the three constructor sites must change in the same commit or every walk test and the
app's tests turn red; the contract types have no test of their own (the spec adds no contract-table rows), the
integration test constructs each one.

### Task 1: `WorkflowController.check_worktree`

**Files:**
- Create: `tests/modules/workflow/application/test_check_worktree.py`
- Modify: `unlit/modules/workflow/contract/commands.py` (append after `VerifySuite`, before `SetCardStatus`)
- Modify: `unlit/modules/workflow/contract/results.py` (insert after the `VerifySuiteResult` alias and its docstring)
- Modify: `unlit/modules/workflow/contract/__init__.py`
- Modify: `unlit/modules/workflow/application/controller.py`
- Modify: `unlit/bootstrap/app.py:630-639`
- Modify: `tests/modules/workflow/application/helpers.py:115-190` (`walk_parts`)
- Modify: `tests/modules/workflow/walk_rig.py:532-541`

**Interfaces:**
- Consumes (already exist, do not change):
  - `CheckService.run(checks: object, worktree: object, protected: object = (), *, log_dir: Path | None = None, run_id: str | None = None, card: str | None = None) -> dict[str, object]`
    in `unlit/modules/workflow/application/services/check_service.py`; raises `ValueError` before anything runs,
    `CheckError` for a broken checker.
  - `CheckService(runner: CommandRunner, logs: SuiteLogs, files: Files, git: GitPort)`.
  - `CheckError(RuntimeError)` in `unlit/modules/workflow/domain/errors.py`.
  - `CheckSettings(commands: tuple[str, ...], max_fixes: int = 2, protected: tuple[str, ...] = ())` in `contract/commands.py`.
  - `StepRefused(message: str)` in `contract/results.py`.
- Produces (card 06.3.2 relies on these names):
  - `CheckWorktree(worktree: Path, checks: CheckSettings)` — frozen dataclass.
  - `WorktreeChecked(report: Mapping[str, object])`, `CheckUnrunnable(message: str)` — frozen dataclasses.
  - `CheckWorktreeResult = WorktreeChecked | CheckUnrunnable | StepRefused`.
  - `WorkflowController.__init__(..., suite: SuiteVerdictService, checks: CheckService, rollup: ..., workflows: ...)` — `checks` keyword-only, required.
  - `WorkflowController.check_worktree(cmd: CheckWorktree) -> CheckWorktreeResult`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/workflow/application/test_check_worktree.py` with exactly:

```python
"""Integration: a checker run once in a worktree, with no attempt folder, answered as a result through the controller."""

import hashlib
from pathlib import Path

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.application.helpers import walk_parts
from unlit.modules.workflow.contract import (
    CheckSettings,
    CheckUnrunnable,
    CheckWorktree,
    StepRefused,
    WorktreeChecked,
)
from unlit.modules.workflow.domain.command_result import CommandResult

WT = "/case/wt"
ROOT = Path(WT)
PROFILE = b"[verify]\ncommands = []\n"
NONE_FOUND = CommandResult(0, '{"findings": []}\n', "")
ONE_FINDING = CommandResult(
    1, '{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}\n', ""
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


ONLY_PROFILE = {"unlit.toml": sha(PROFILE)}
FINGERPRINT = {"pyproject.toml": sha(b"project"), "unlit.toml": sha(PROFILE)}
CLEAN_REPORT = {"clean": True, "count": 0, "findings": [], "detail": "", "protected": ONLY_PROFILE}
NO_DOCUMENT = (
    'lint printed no findings document (one JSON object with a "findings" list): the output is not JSON: Expecting value:'
    " line 1 column 1 (char 0) (argv=['lint'])"
)

ROWS = [
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, CheckSettings(("lint",))), WorktreeChecked(CLEAN_REPORT),
                 [(["lint"], WT, None)], id="a clean check is checked and clean"),
    pytest.param([(["lint"], ONE_FINDING)], CheckWorktree(ROOT, CheckSettings(("lint",), protected=("pyproject.toml",))),
                 WorktreeChecked({
                     "clean": False,
                     "count": 1,
                     "findings": [{"command": "lint", "message": "unused import", "file": "a.py", "line": 3, "rule": "F401",
                                   "fix": None, "hint": None}],
                     "detail": "1 finding(s) from the check:\n- a.py:3: unused import [F401]",
                     "protected": FINGERPRINT,
                 }),
                 [(["lint"], WT, None)], id="findings are checked, not unrunnable, and name no findings file"),
    pytest.param([(["lint-a"], NONE_FOUND), (["lint-b"], NONE_FOUND)], CheckWorktree(ROOT, CheckSettings(("lint-a", "lint-b"))),
                 WorktreeChecked(CLEAN_REPORT), [(["lint-a"], WT, None), (["lint-b"], WT, None)], id="two commands run in order"),
    pytest.param([(["nope"], FileNotFoundError(2, "No such file or directory", "nope")), (["lint"], NONE_FOUND)],
                 CheckWorktree(ROOT, CheckSettings(("nope", "lint"))),
                 CheckUnrunnable("could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])"),
                 [(["nope"], WT, None)], id="a checker that cannot start is unrunnable naming it"),
    pytest.param([(["lint"], CommandResult(2, '{"findings": []}\n', ""))], CheckWorktree(ROOT, CheckSettings(("lint",))),
                 CheckUnrunnable("lint exited 2 but reported no finding (argv=['lint'])"),
                 [(["lint"], WT, None)], id="a checker that fails with no finding is unrunnable"),
    pytest.param([(["lint"], CommandResult(0, "not json\n", ""))], CheckWorktree(ROOT, CheckSettings(("lint",))),
                 CheckUnrunnable(NO_DOCUMENT), [(["lint"], WT, None)],
                 id="a checker that prints no findings document is unrunnable, not clean"),
    pytest.param([], CheckWorktree(Path("/case/missing"), CheckSettings(("lint",))),
                 StepRefused("check.run needs an existing absolute worktree directory, got PosixPath('/case/missing')"),
                 [], id="a worktree that does not exist is refused"),
    pytest.param([], CheckWorktree(Path("wt"), CheckSettings(("lint",))),
                 StepRefused("check.run needs an existing absolute worktree directory, got PosixPath('wt')"),
                 [], id="a relative worktree is refused"),
    pytest.param([], CheckWorktree(ROOT, CheckSettings(())),
                 StepRefused("check.run needs at least one checker command, got ()"),
                 [], id="a checker with no command is refused"),
    pytest.param([], CheckWorktree(ROOT, CheckSettings(("  ",))),
                 StepRefused("check.run needs at least one checker command, got ('  ',)"),
                 [], id="a checker of blank commands is refused"),
    pytest.param([], CheckWorktree(ROOT, CheckSettings(("lint",), protected=("../x",))),
                 StepRefused("a protected path must be a relative path inside the repository, got '../x'"),
                 [], id="a protected path outside the repository is refused"),
]


def a_tree() -> FakeFiles:
    return FakeFiles(files={ROOT / "unlit.toml": PROFILE, ROOT / "pyproject.toml": b"project"}, folders=[ROOT])


@pytest.mark.parametrize("given, when, then, ran", ROWS)
def test_check_worktree(given, when, then, ran):
    runner = FakeCommandRunner(given, directories=[WT])

    result = walk_parts(runner=runner, files=a_tree()).controller.check_worktree(when)

    assert (result, runner.calls) == (then, ran)


def test_an_unexpected_error_propagates():
    runner = FakeCommandRunner([(["lint"], RuntimeError("boom"))], directories=[WT])

    with pytest.raises(RuntimeError, match="boom"):
        walk_parts(runner=runner, files=a_tree()).controller.check_worktree(CheckWorktree(ROOT, CheckSettings(("lint",))))
```

Notes for the engineer:
- `runner.calls` holds `(argv, cwd, env)` triples; asserting the whole list pins that no environment overlay is passed
  (`env is None`), which is what "no run id, no card id" looks like from outside.
- `walk_parts` already takes `runner` and `files`; the default `git` (`FakeGitPort()`, answering nothing) is fine:
  `check_worktree` never calls git.
- No `#` comments anywhere in this file.
- Each `then` column must call the result variant itself (`WorktreeChecked(...)`, not a constant holding one): the
  `xarch` guard `scenario-coverage` rejects a bare name there.

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/test_check_worktree.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'CheckUnrunnable' from 'unlit.modules.workflow.contract'`
(or `CheckWorktree`; whichever the interpreter reports first).

- [ ] **Step 3: Add the command `CheckWorktree`**

In `unlit/modules/workflow/contract/commands.py`, insert directly after the `VerifySuite` class (and before
`SetCardStatus`):

```python
@dataclass(frozen=True)
class CheckWorktree:
    """Run the checker `checks.commands` once, in order, in `worktree`, an existing absolute folder, and fingerprint
    `unlit.toml` and `checks.protected`; `checks.max_fixes` is not used. Nothing is validated here."""

    worktree: Path
    checks: CheckSettings
```

(Two blank lines before and after the class, as the file already does. `Path` and `CheckSettings` are already in
scope in this file.)

- [ ] **Step 4: Add the results**

In `unlit/modules/workflow/contract/results.py`:

1. Change the first import line from `from dataclasses import dataclass` to:

```python
from collections.abc import Mapping
from dataclasses import dataclass
```

2. Insert directly after the `VerifySuiteResult` alias and its docstring line `"""What judging a verification suite answers."""`
   (and before `SetCardStatusResult`):

```python
@dataclass(frozen=True)
class WorktreeChecked:
    """Every checker command ran; `report` is the check's report (`clean`, `count`, `findings`, `detail`, `protected`),
    clean or not. Findings are not a failure: `report["clean"]` says whether there were any."""

    report: Mapping[str, object]


@dataclass(frozen=True)
class CheckUnrunnable:
    """A checker command could not be started, printed no findings document, or exited non-zero with no finding, and no
    later command ran; `message` names it and its arguments."""

    message: str


CheckWorktreeResult = WorktreeChecked | CheckUnrunnable | StepRefused
"""What checking a worktree answers."""
```

Keep two blank lines between top-level definitions, so the surrounding block reads:

```python
VerifySuiteResult = SuiteVerified | SuiteMissing | SuiteFailed | SuiteUnrunnable | StepRefused
"""What judging a verification suite answers."""


@dataclass(frozen=True)
class WorktreeChecked:
    ...


CheckWorktreeResult = WorktreeChecked | CheckUnrunnable | StepRefused
"""What checking a worktree answers."""


SetCardStatusResult = CardStatusSet | BoardFailed | StepRefused
```

- [ ] **Step 5: Export the new names**

In `unlit/modules/workflow/contract/__init__.py`:

1. In the `from unlit.modules.workflow.contract.commands import (...)` block, add `CheckWorktree,` between
   `CheckSettings,` and `DescribeWorkflows,` (the block is alphabetical):

```python
from unlit.modules.workflow.contract.commands import (
    AgentSettings,
    CheckRef,
    CheckSettings,
    CheckWorktree,
    DescribeWorkflows,
    EnsureWorktree,
    MeasureMerge,
    MergeTip,
    RefreshRepository,
    RunGit,
    SetCardStatus,
    VerifySuite,
    WalkSubtask,
)
```

2. In the `from unlit.modules.workflow.contract.results import (...)` block, add `CheckUnrunnable,` and
   `CheckWorktreeResult,` after `CheckRefResult,`, and `WorktreeChecked,` after `WorkflowsDescribed,` (ruff's isort
   order; if `uv run ruff check` reports `I001`, run `uv run ruff check --fix unlit/modules/workflow/contract/__init__.py`):

```python
from unlit.modules.workflow.contract.results import (
    BoardFailed,
    CardStatusSet,
    CheckpointMismatched,
    CheckRefResult,
    CheckUnrunnable,
    CheckWorktreeResult,
    EnsureWorktreeResult,
    GitFailed,
    GitRan,
    MeasureMergeResult,
    MergeInProgress,
    MergeMeasured,
    MergeTipResult,
    RefChecked,
    RefreshRepositoryResult,
    RepositoryBusy,
    RepositoryRefreshed,
    RunGitResult,
    SetCardStatusResult,
    StepRefused,
    SubtaskWalked,
    SuiteFailed,
    SuiteMissing,
    SuiteUnrunnable,
    SuiteVerified,
    TipMerged,
    VerifySuiteResult,
    WalkBusy,
    WalkRefused,
    WalkSubtaskResult,
    WorkflowDescription,
    WorkflowsDescribed,
    WorktreeChecked,
    WorktreeEnsured,
)
```

3. In `__all__`, which groups each command with its results in use-case order, insert after `"VerifySuiteResult",`
   (and before `"SetCardStatus",`):

```python
    "CheckWorktree",
    "WorktreeChecked",
    "CheckUnrunnable",
    "CheckWorktreeResult",
```

- [ ] **Step 6: Run the test to verify it now fails on the controller**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/test_check_worktree.py -q`
Expected: every test FAILS with `AttributeError: 'WorkflowController' object has no attribute 'check_worktree'`.

- [ ] **Step 7: Add the use case to the controller**

In `unlit/modules/workflow/application/controller.py`:

1. Add the service import, in alphabetical place (before `declared_workflows_service`):

```python
from unlit.modules.workflow.application.services.check_service import CheckService
```

2. In the `from unlit.modules.workflow.contract import (...)` block, add `CheckUnrunnable,` and `CheckWorktree,` and
   `CheckWorktreeResult,` after `CheckRefResult,`, and `WorktreeChecked,` after `WorkflowsDescribed,`:

```python
    CheckRef,
    CheckRefResult,
    CheckUnrunnable,
    CheckWorktree,
    CheckWorktreeResult,
    DescribeWorkflows,
```

```python
    WorkflowsDescribed,
    WorktreeChecked,
    WorktreeEnsured,
)
```

3. In the `from unlit.modules.workflow.domain.errors import (...)` block, add `CheckError,` after `BoardError,`:

```python
from unlit.modules.workflow.domain.errors import (
    BoardError,
    CheckError,
    CheckpointMismatch,
    EngineError,
    GitError,
    JournalBusy,
    MergeInProgressError,
    RepositoryLockTimeoutError,
    VerifyError,
)
```

(If ruff's isort wants a different order in any of these three blocks, `uv run ruff check --fix
unlit/modules/workflow/application/controller.py` settles it.)

4. Replace `__init__` with:

```python
    def __init__(
        self,
        walk: WalkService,
        *,
        worktree: WorktreeService,
        integrate: IntegrateService,
        merge_gate: MergeGateService,
        repository: RepositoryGitService,
        suite: SuiteVerdictService,
        checks: CheckService,
        rollup: RollupService,
        workflows: DeclaredWorkflowsService,
    ) -> None:
        self._walk = walk
        self._worktree = worktree
        self._integrate = integrate
        self._merge_gate = merge_gate
        self._repository = repository
        self._suite = suite
        self._checks = checks
        self._rollup = rollup
        self._workflows = workflows
```

5. Insert this method directly after `verify_suite` (and before `set_card_status`):

```python
    def check_worktree(self, cmd: CheckWorktree) -> CheckWorktreeResult:
        """Run the checker `checks.commands` once, in order, in `worktree`, as `CheckService.run` does with
        `checks.protected` and no attempt folder, run id or card id: nothing is written.

        `WorktreeChecked` with the check's report when every command ran, clean or with findings; its `protected` holds
        the sha256 of `unlit.toml` and of each file at or under an entry of `checks.protected`. `CheckUnrunnable` with
        the message naming the command and its arguments when one could not start, printed no findings document, or
        exited non-zero with no finding: no later command ran. `StepRefused` with the message when `worktree` is not an
        existing absolute folder, no command is left once blank ones are dropped, or the commands or `checks.protected`
        are malformed: nothing ran. Any other exception propagates."""
        try:
            return WorktreeChecked(self._checks.run(cmd.checks.commands, cmd.worktree, cmd.checks.protected))
        except ValueError as error:
            return StepRefused(str(error))
        except CheckError as error:
            return CheckUnrunnable(str(error))
```

Do not pass `log_dir`, `run_id` or `card`: the call is exactly `self._checks.run(cmd.checks.commands, cmd.worktree,
cmd.checks.protected)`.

- [ ] **Step 8: Wire the controller in the test helper**

In `tests/modules/workflow/application/helpers.py`:

1. Add the import, in alphabetical place (after `agent_runner`/`attempt_service`, before `checkpoint_service`):

```python
from unlit.modules.workflow.application.services.check_service import CheckService
```

2. In `walk_parts`'s docstring, replace the sentence
   `` `runner` by default answers nothing (any command is a test bug) and knows no folder; the suite's logs are never written.``
   with:

```
`runner` by default answers nothing (any command is a test bug) and knows no folder; the suite's logs are never written.
The check service shares `runner`, `files` and `git`, and never writes its logs.
```

   keeping the docstring's lines within 120 characters, wrapped like the rest of it.

3. In the `WorkflowController(...)` call at the end of `walk_parts`, add the `checks` argument after `suite`:

```python
    controller = WorkflowController(
        service,
        worktree=worktree,
        integrate=IntegrateService(git, worktree),
        merge_gate=MergeGateService(git, files),
        repository=RepositoryGitService(git, lock),
        suite=SuiteVerdictService(VerifyService(runner, FakeSuiteLogs())),
        checks=CheckService(runner, FakeSuiteLogs(), files, git),
        rollup=RollupService(board),
        workflows=workflows,
    )
```

- [ ] **Step 9: Wire the controller in the walk rig**

In `tests/modules/workflow/walk_rig.py`, the `WorkflowController(...)` call near line 532 (`CheckService` is already
imported at line 57), add one line after `suite=`:

```python
        return WorkflowController(
            service,
            worktree=worktree,
            integrate=IntegrateService(self.git, worktree),
            merge_gate=MergeGateService(self.git, self.files),
            repository=RepositoryGitService(self.git, lock),
            suite=SuiteVerdictService(VerifyService(self.runner, self.logs)),
            checks=CheckService(self.runner, self.logs, self.files, self.git),
            rollup=RollupService(self.board),
            workflows=workflows,
        )
```

No assertion in the rig or its tests changes.

- [ ] **Step 10: Wire the controller in the app**

In `unlit/bootstrap/app.py`, `_workflow`, the final `return WorkflowController(...)` (line ~630), add
`checks=checks,` after `suite=`. `checks` is already built at line 590 (`checks = CheckService(runner, logs, disk, git)`).
No other line of `unlit/bootstrap/` changes.

```python
    return WorkflowController(
        walk,
        worktree=worktree,
        integrate=IntegrateService(git, worktree),
        merge_gate=merge_gate,
        repository=RepositoryGitService(git, lock),
        suite=SuiteVerdictService(verify),
        checks=checks,
        rollup=rollup,
        workflows=declared,
    )
```

- [ ] **Step 11: Run the new test to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/test_check_worktree.py -q`
Expected: `12 passed` (11 rows of `test_check_worktree` plus `test_an_unexpected_error_propagates`).

- [ ] **Step 12: Run every gate**

Run, one after the other:

```bash
timeout 1200 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all three exit 0; pytest reports no failure and no error (every walk, walk-rig and app test still passes
with the new required argument). If `xarch check --strict` reports a violation, follow its `fix:` and `hint:` lines;
do not loosen the profile. If ruff reports `I001` on an import block, run `uv run ruff check --fix <file>` on that
file and re-run.

Also confirm no comment and no checker name slipped in:

```bash
git diff -U0 -- unlit tests | grep -nE '^\+.*(#|xarch)' | grep -vE '# (noqa|type: ignore|pragma:)'
```

Expected: no output.

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/workflow/contract/commands.py unlit/modules/workflow/contract/results.py \
  unlit/modules/workflow/contract/__init__.py unlit/modules/workflow/application/controller.py \
  unlit/bootstrap/app.py tests/modules/workflow/application/helpers.py tests/modules/workflow/walk_rig.py \
  tests/modules/workflow/application/test_check_worktree.py
git commit -m "workflow: the use case that checks a worktree"
```

(If the card branch's commits need the `Plan-Hash` trailer, the run's workflow adds it; copy the trailer from the
branch's previous commit when committing by hand.)

---

## Self-review against the spec

- **3.1 contract:** `CheckWorktree(worktree, checks)` in order, frozen, validates nothing — Step 3.
  `WorktreeChecked(report: Mapping[str, object])`, `CheckUnrunnable(message)`, `CheckWorktreeResult` with
  "What checking a worktree answers." placed after `VerifySuiteResult` — Step 4. `Mapping` from `collections.abc`, no
  `Any` — Step 4. `__init__` imports and `__all__` — Step 5. `StepRefused` unchanged — nowhere edited.
- **3.2 use case:** `checks: CheckService` keyword-only, required, after `suite`, stored as `self._checks` — Step 7.4.
  The exact call with no `log_dir`/`run_id`/`card` — Step 7.5. Table rows: clean (row 1), findings with non-zero exit
  and no `All of them:` line (row 2, the full `detail` pinned), order (row 3), `CheckError` three ways (rows 4, 5, 6),
  `ValueError` (rows 7-11), anything else propagates (`test_an_unexpected_error_propagates`). Docstring: one sentence
  per variant, then "Any other exception propagates." — Step 7.5. `env is None` — every row asserts the full triples.
- **3.3 wiring:** `app.py` — Step 10; `helpers.py` with docstring — Step 8; `walk_rig.py` — Step 9.
- **4 tests:** one new file at the spec's path, integration docstring `Integration:`, `ROWS` of
  `pytest.param(given, when, then, ran, id=...)`, `(result, runner.calls) == (then, ran)` — Step 1. The spec's seven
  rows are all present with the spec's ids and values (each value re-checked against `CheckService` today); four more
  rows from Review Focus. No contract-table rows — none added.
- **6 gates** — Step 12. **7 out of scope** — no change to `CheckService`, `CheckError`, `StepRefused`, runs ports,
  workflows or `tests/scenario/`.
- Placeholder scan: none. Type consistency: `CheckWorktree`, `WorktreeChecked`, `CheckUnrunnable`,
  `CheckWorktreeResult`, `check_worktree`, `checks=` are spelled the same in every step.
<!-- task-pipeline: validated -->
