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
