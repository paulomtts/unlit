STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# B2 cli: `unlit plan check`: design spec

Card `3a20811a` (M10, plan Task 8 / B2). Parent design spec:
`docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` (below "the design"). Parent plan:
`docs/unlit-plan-v2-spec:docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` (below "the plan"), Task 8, lines
418-443.

## 0. Step limit (read first)

In every step of this card (plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`) and never
a whole folder such as `tests/` or `tests/modules/` or `tests/cli/`. A step has a 30-minute limit, and the whole suite
with the run's temp folder on disk does not fit in it. Run only:

- `uv run pytest -q tests/cli/commands/test_plan.py`
- `uv run pytest -q tests/cli/commands/test_check.py` (a sanity file for the changed `tests/cli/conftest.py`)
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. This rule wins over any methodology text or "Global
Constraints" line that says to run the gates after every task.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. Goal

`unlit plan check PROPOSAL [--pretty]` asks the `planning` controller to judge one proposal file and prints its answer
as a JSON envelope. It implements requirement **V1** (the design, section 3, line 41) for the terminal: every finding
with its rule id, the path of the field at fault and a message, plus the metrics.

## 2. What already exists (consumed, not changed)

- `CheckProposal(path: Path)` in `unlit/modules/planning/contract/commands.py`.
- `CheckProposalResult = Checked | Invalid | Malformed | Unreadable` in `unlit/modules/planning/contract/results.py`:
  `Checked(metrics: PlanMetrics)`, `Invalid(findings: tuple[Finding, ...], metrics: PlanMetrics | None)`,
  `Malformed(problems: tuple[ProposalProblem, ...])`, `Unreadable(reason: str)`.
- `Finding(rule, path, message)`, `ProposalProblem(path, message)`,
  `PlanMetrics(critical_path: tuple[str, ...], lanes: tuple[str, ...])` in
  `unlit/modules/planning/domain/published.py` (all exported through `planning.contract`; import them from there).
- `PlanningController.check(cmd: CheckProposal) -> CheckProposalResult` in
  `unlit/modules/planning/application/controller.py`.
- `App.planning` is built in `unlit/bootstrap/app.py`, and `bootstrap/main.py` passes `obj=app`, so `ctx.obj.planning`
  is the controller at run time.
- `show(data, *, pretty)` and `fail(type, message, *, pretty, **more)` in `unlit/cli/terminal.py`: `show` prints
  `{"ok": true, "data": data}`; `fail` prints `{"ok": false, "error": {"type", "message", **more}}` and exits 1. Both
  print `json.dumps(document, indent=2 if pretty else None)`: insertion key order (not sorted), default separators
  (`", "` and `": "`) when compact.

## 3. Observable behavior

The command takes one positional argument, `PROPOSAL` (a path; Typer does not check that it exists or is readable:
`readable=False`, the controller reports that), and one flag, `--pretty` (indent the JSON by 2). It builds
`CheckProposal(Path(PROPOSAL))` from the argument as typed (a relative path stays relative) and sends it to
`planning_controller(ctx).check`, once. `<path>` below is `str()` of that same `Path`.

`metrics`, wherever it appears, is a JSON object with exactly these keys in this order (the design, section 7, line
197):

```
{"critical_path": [<subtask keys, in order>], "critical_cards": <len(critical_path)>,
 "lanes": [<story keys, in order>], "lane_count": <len(lanes)>}
```

`critical_cards` and `lane_count` are not fields of `PlanMetrics`; the command counts them. Lists are JSON arrays.

Per controller answer (the design, section 8, lines 201-208 and 219-220):

| Answer | Printed (through) | Exit |
|---|---|---|
| `Checked(m)` | `show({"proposal": "<path>", "findings": [], "metrics": <metrics of m>})` | 0 |
| `Invalid(fs, m)` | `fail("ProposalInvalid", "<n> finding(s) in <path>", findings=[{"rule", "path", "message"} per finding, in order], metrics=<metrics of m, or null when m is None>)` | 1 |
| `Malformed(ps)` | `fail("ProposalMalformed", "<n> problem(s) in <path>", problems=[{"path", "message"} per problem, in order])` | 1 |
| `Unreadable(r)` | `fail("ProposalUnreadable", r)`, the reason verbatim (the adapter's reason already names the path of a missing file) | 1 |

- `<n>` is the number of findings (problems); the text `finding(s)` / `problem(s)` is written literally, never
  pluralized by hand (the design writes `<n> finding(s) in <path>` literally, section 8, line 204).
- The `error` object's keys appear in the order `type`, `message`, then `findings`, `metrics` (Invalid) or `problems`
  (Malformed).
- Every failure exits **1**, never 3 like `unlit check` (the design, section 12, Q5, and section 8, line 220).
- `--pretty` changes only the indentation, for every answer.
- `check` reads no board and needs no project (the plan, Review Focus 4): the command touches no controller but
  `planning`.

Help (`unlit plan check --help`) shows:

- the group help of `unlit plan`: `Check a milestone proposal file and apply it to the board.`
- the command help (its docstring): `Judge a milestone proposal file by the planning rules, and write nothing.`
- the argument help: `The proposal JSON file.` and the metavar `PROPOSAL`;
- the option help: `Print indented JSON.` and the flag `--pretty` (same text as `workflow.py`'s `--pretty`).

A usage error (no argument, unknown option) is Typer's own: exit 2, controller not called. Not tested by this card
beyond what Typer guarantees.

## 4. Files

- **Create** `unlit/cli/commands/plan.py`. `xarch where`: part `cli/`; may import `cli/`, any module's
  `application/controller.py` and `contract/`, `kernel/`; library typer only; never `os.environ`/`os.getenv`; tested by
  the rendering tier `tests/cli/commands/test_plan.py`. Shape: `app = typer.Typer(help=...)` and
  `@app.command("check")`, as `unlit/cli/commands/workflow.py`. No `register` function: the group is added by
  `add_typer`.
- **Modify** `unlit/cli/dependencies.py`: `def planning_controller(ctx: typer.Context) -> PlanningController: return
  ctx.obj.planning`, beside `workflow_controller`.
- **Modify** `unlit/bootstrap/app.py`: import `plan as plan_commands` in the alphabetical block (between `pause` and
  `profile`) and `cli.add_typer(plan_commands.app, name="plan")` in `_cli()`, next to the `profile` / `workflow`
  `add_typer` lines.
- **Modify** `tests/cli/conftest.py`: `_Obj` takes `planning: PlanningController | None = None` (last, keyword) and sets
  `self.planning`; `build(...)` takes `planning` and passes it on; `build` registers
  `cli.add_typer(plan_commands.app, name="plan")`.
- **Create** `tests/cli/commands/test_plan.py`. `xarch where`: rendering tier, mirrors `cli/`; the controller class
  only as a type; no fakes; test code from `tests/cli/` only.

About 160 changed lines in all, under the 300-line limit; no split.

## 5. Tests

All in `tests/cli/commands/test_plan.py`, **rendering tier**: they prove what the terminal shows for each `Result` of
`PlanningController.check`, with a `Mock` controller injected through the `client` fixture, as
`tests/cli/commands/test_check.py` does (the card's guard wiring: a Mock of a controller in a cli test is allowed; it is
no port and no edge). The tier litmus says "never asserting an exit code", but the card and the plan (Task 8, Step 1)
demand the exit code in the table and `test_check.py`, the model, asserts it; follow the card. If `xarch check --strict`
refuses that, follow its `fix:` line, and escalate rather than loosen anything.

1. `test_plan_check_renders_the_controllers_answer`: one `pytest.mark.parametrize` table
   `answer, args, code, printed`, every row a `pytest.param` with an `id`; the body has no `if`, `match`, `try`, `for`
   or `while`. It builds `planning = Mock(check=Mock(return_value=answer))`, runs `client(planning=planning)(args)` and
   asserts in one tuple `(result.exit_code, result.stdout, planning.check.call_args.args) == (code, printed,
   (CheckProposal(Path("p.json")),))`. `printed` is the exact text, as a string constant (compact: one line with
   `", "` / `": "` separators and a trailing newline; pretty: `indent=2`). Rows:
   - `checked`: `Checked(PlanMetrics(("a1", "a2", "b1"), ("r", "s")))`, `["plan", "check", "p.json"]`, 0,
     `{"ok": true, "data": {"proposal": "p.json", "findings": [], "metrics": {"critical_path": ["a1", "a2", "b1"],
     "critical_cards": 3, "lanes": ["r", "s"], "lane_count": 2}}}`.
   - `checked-pretty`: the same answer with `--pretty`, 0, the same document indented by 2.
   - `invalid`: `Invalid((Finding("SIZE", "$.stories[0].subtasks[1]", "..."), Finding("COVERAGE", "$.spec_refs[2]",
     "...")), PlanMetrics(...))`, 1, error `ProposalInvalid`, message `2 finding(s) in p.json`, both findings with
     `rule`, `path`, `message` in order, and the metrics object.
   - `invalid-without-metrics`: `Invalid((Finding("STRUCTURE", ...),), None)`, 1, message `1 finding(s) in p.json`,
     `"metrics": null`.
   - `malformed`: `Malformed((ProposalProblem("$", "..."), ProposalProblem("$.stories[0].key", "...")))`, 1, error
     `ProposalMalformed`, message `2 problem(s) in p.json`, `problems` with `path`, `message` in order.
   - `unreadable`: `Unreadable("no such file: p.json")`, 1, error `ProposalUnreadable`, message
     `no such file: p.json`.
2. `test_plan_check_help_names_its_argument`: `client()(["plan", "check", "--help"]).output`, with ANSI codes and the
   box character `│` stripped and whitespace collapsed (the `_plain` helper of `test_check.py`), shows the four help
   texts of section 3 and `PROPOSAL` and `--pretty`; one tuple assertion of two lists of booleans, as
   `test_check_help_names_its_argument_and_options`.

Expected failure before the implementation: both tests fail with Typer's "No such command 'plan'" (exit 2), since the
conftest change lands in the same task; `tests/cli/commands/test_check.py` stays green after the conftest change.

## 6. Constraints inherited

- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (CLAUDE.md; the plan, Global
  Constraints, line 31).
- No Pydantic in `planning` (unchanged here); no new `Fake*` class; the two `planning` ports are not mocked (none is
  touched: the Mock is of the controller, rendering tier only).
- No change to the modules `runs`, `runstore`, `workflow`, nor to `planning` itself, the profile
  `architecture/unlit/unlit.yaml` or `tests/architecture/`.
- Temporary files only through `tmp_path`/`tempfile` (this card needs none: the controller is a Mock and the path is
  never opened).
- Commit line: `cli: unlit plan check judges a proposal file`.

## 7. Out of scope

- `unlit plan apply` and its envelopes (plan Task 11, B5), and anything in `apply_service`/`PlanBoard` (Tasks 9, 10).
- The round-trip acceptance test `tests/acceptance/test_plan.py` (Task 12, B6) and the docs (Task 13, F1).
- Exit code 3 like `unlit check`: both `plan` commands exit 1 (the design, section 12, Q5).
- Any change to the controller, its results, the rules or the metrics (Tasks 1-7b); a wired test through `wired_app`
  (the use case is proven by `tests/modules/planning/application/test_check_proposal.py`).

## 8. Review focus for the planner

1. A relative `PROPOSAL` stays as typed in `proposal` and in the message (no `resolve()`).
2. An `Invalid` with `metrics=None` prints `"metrics": null`, not a missing key and not `{}`.
3. Findings and problems keep the controller's order; tuples become JSON arrays.
4. `--pretty` on a failure still exits 1 and indents the error envelope.
5. `critical_cards` and `lane_count` equal the lengths of the lists, including 0 for an empty `lanes`.

---

# B2 cli: `unlit plan check` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit plan check PROPOSAL [--pretty]`, which asks the `planning` controller to judge one proposal file and prints its answer as a JSON envelope (exit 0 when clean, 1 otherwise).

**Architecture:** A new Typer group `unlit/cli/commands/plan.py` (shaped like `unlit/cli/commands/workflow.py`) with one command `check`. It fetches the controller through a new `planning_controller(ctx)` in `unlit/cli/dependencies.py`, sends `CheckProposal(Path(PROPOSAL))`, and renders each of the four answers (`Checked`, `Invalid`, `Malformed`, `Unreadable`) through the existing `show` / `fail` of `unlit/cli/terminal.py`. The group is added to the real app in `unlit/bootstrap/app.py` and to the test app in `tests/cli/conftest.py`.

**Tech Stack:** Python 3, Typer, pytest with `typer.testing.CliRunner` and `unittest.mock.Mock`, ruff, xarch.

**Spec:** `docs/superpowers/specs/b2-cli-unlit-plan-check-3a20811a.md` (copied in full above this plan, as the brief asks).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, and never a whole folder (`tests/`, `tests/modules/`, `tests/cli/`). Run only `uv run pytest -q tests/cli/commands/test_plan.py`, `uv run pytest -q tests/cli/commands/test_check.py`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); docstrings state the contract only.
- No change to the modules `runs`, `runstore`, `workflow`, nor to `planning` itself, the profile `architecture/unlit/unlit.yaml` or `tests/architecture/`.
- No new `Fake*` class; the Mock is of the `planning` controller only (rendering tier).
- Import `CheckProposal`, `Checked`, `Invalid`, `Malformed`, `Unreadable`, `Finding`, `ProposalProblem`, `PlanMetrics` from `unlit.modules.planning.contract`.
- `show` / `fail` print `json.dumps(document, indent=2 if pretty else None)`: insertion key order, default separators `", "` / `": "`.
- Every failure exits **1**, never 3.
- The texts `finding(s)` / `problem(s)` are written literally.
- Help texts, exactly: group `Check a milestone proposal file and apply it to the board.`; command `Judge a milestone proposal file by the planning rules, and write nothing.`; argument `The proposal JSON file.` with metavar `PROPOSAL`; option `Print indented JSON.` on `--pretty`.
- Never loosen a guard, a gate or an existing test. If `xarch check --strict` refuses the exit-code assertion, follow its `fix:` line, and escalate rather than loosen anything.
- Commit line: `cli: unlit plan check judges a proposal file`.

## Review Focus

1. A relative `PROPOSAL` stays as typed (no `resolve()`) in `proposal`, in the message and in the `CheckProposal` sent: every table row passes the relative `p.json` and asserts `CheckProposal(Path("p.json"))` and the text `p.json`.
2. An `Invalid` with `metrics=None` prints `"metrics": null`, not a missing key and not `{}`: row `invalid-without-metrics`.
3. Findings and problems keep the controller's order, tuples become JSON arrays: rows `invalid` and `malformed` carry two entries each, in an order that is not alphabetical (`SIZE` before `COVERAGE`; `$` before `$.stories[0].key`).
4. `--pretty` on a failure still exits 1 and indents the error envelope: row `invalid-pretty-empty-metrics`.
5. `critical_cards` and `lane_count` equal the lengths of the lists, including 0 for empty lists: row `invalid-pretty-empty-metrics` uses `PlanMetrics((), ())` and expects `0` for both counts.

---

## File Structure

- **Create** `unlit/cli/commands/plan.py`: the `plan` Typer group and its `check` command; renders the controller's answer. Nothing else.
- **Modify** `unlit/cli/dependencies.py`: add `planning_controller(ctx)`.
- **Modify** `unlit/bootstrap/app.py`: import the group and `add_typer` it in `_cli()`.
- **Modify** `tests/cli/conftest.py`: the test `_Obj` carries `planning`; `build` takes it and registers the group.
- **Create** `tests/cli/commands/test_plan.py`: the rendering-tier tests.

One task: the test cannot pass without the conftest, the dependency and the command together, and the change is about 160 lines.

### Task 1: `unlit plan check` renders the controller's answer

**Files:**
- Create: `unlit/cli/commands/plan.py`
- Modify: `unlit/cli/dependencies.py:3-4` (import) and before `def verify_json` (line 40)
- Modify: `unlit/bootstrap/app.py` (import block after `pause as pause_commands`; `_cli()` after `cli.add_typer(workflow_commands.app, name="workflow")`, about line 841)
- Modify: `tests/cli/conftest.py` (imports; `_Obj.__init__` lines 40-54; `build` lines 57-92)
- Test: `tests/cli/commands/test_plan.py`

**Interfaces:**
- Consumes (exist already, do not change):
  - `CheckProposal(path: Path)`, frozen dataclass, equality by value.
  - `Checked(metrics: PlanMetrics)`, `Invalid(findings: tuple[Finding, ...], metrics: PlanMetrics | None)`, `Malformed(problems: tuple[ProposalProblem, ...])`, `Unreadable(reason: str)`.
  - `Finding(rule: str, path: str, message: str)`, `ProposalProblem(path: str, message: str)`, `PlanMetrics(critical_path: tuple[str, ...], lanes: tuple[str, ...])`.
  - `PlanningController` in `unlit/modules/planning/application/controller.py`, method `check(cmd: CheckProposal) -> CheckProposalResult`.
  - `show(data: object, *, pretty: bool) -> None` and `fail(type: str, message: str, *, pretty: bool, **more: object) -> NoReturn` in `unlit/cli/terminal.py`.
  - The `client` fixture of `tests/cli/conftest.py`: `client(**controllers)` returns a callable taking the argv list and returning a Click `Result`.
- Produces:
  - `unlit.cli.dependencies.planning_controller(ctx: typer.Context) -> PlanningController`.
  - `unlit.cli.commands.plan.app: typer.Typer`, with the command `check`.
  - `client(planning=...)` keyword in the test fixture (later cards, `plan apply`, reuse it).

- [ ] **Step 1: Write the failing tests**

Create `tests/cli/commands/test_plan.py` with exactly this content (the strings are the exact output of `json.dumps`; they were generated, not typed by hand; keep them byte for byte):

```python
import re
from pathlib import Path
from unittest.mock import Mock

import pytest

from unlit.modules.planning.contract import (
    Checked,
    CheckProposal,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    ProposalProblem,
    Unreadable,
)

METRICS = PlanMetrics(("a1", "a2", "b1"), ("r", "s"))

METRICS_SHOWN = '{"critical_path": ["a1", "a2", "b1"], "critical_cards": 3, "lanes": ["r", "s"], "lane_count": 2}'

CHECKED = f'{{"ok": true, "data": {{"proposal": "p.json", "findings": [], "metrics": {METRICS_SHOWN}}}}}\n'

CHECKED_PRETTY = (
    '{\n  "ok": true,\n  "data": {\n    "proposal": "p.json",\n    "findings": [],\n    "metrics": {\n'
    '      "critical_path": [\n        "a1",\n        "a2",\n        "b1"\n      ],\n      "critical_cards": 3,\n'
    '      "lanes": [\n        "r",\n        "s"\n      ],\n      "lane_count": 2\n    }\n  }\n}\n'
)

INVALID = (
    '{"ok": false, "error": {"type": "ProposalInvalid", "message": "2 finding(s) in p.json", "findings": ['
    '{"rule": "SIZE", "path": "$.stories[0].subtasks[1]", "message": "changes 420 lines; the limit is 300"}, '
    '{"rule": "COVERAGE", "path": "$.spec_refs[2]", "message": "names no requirement of the spec"}], '
    f'"metrics": {METRICS_SHOWN}}}}}\n'
)

INVALID_WITHOUT_METRICS = (
    '{"ok": false, "error": {"type": "ProposalInvalid", "message": "1 finding(s) in p.json", "findings": ['
    '{"rule": "STRUCTURE", "path": "$.stories[1].after[0]", "message": "names no story"}], "metrics": null}}\n'
)

INVALID_PRETTY_EMPTY_METRICS = (
    '{\n  "ok": false,\n  "error": {\n    "type": "ProposalInvalid",\n    "message": "1 finding(s) in p.json",\n'
    '    "findings": [\n      {\n        "rule": "SIZE",\n        "path": "$.stories[0]",\n'
    '        "message": "has no subtask"\n      }\n    ],\n    "metrics": {\n      "critical_path": [],\n'
    '      "critical_cards": 0,\n      "lanes": [],\n      "lane_count": 0\n    }\n  }\n}\n'
)

MALFORMED = (
    '{"ok": false, "error": {"type": "ProposalMalformed", "message": "2 problem(s) in p.json", "problems": ['
    '{"path": "$", "message": "is not a JSON object"}, {"path": "$.stories[0].key", "message": "is missing"}]}}\n'
)

UNREADABLE = '{"ok": false, "error": {"type": "ProposalUnreadable", "message": "no such file: p.json"}}\n'


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


@pytest.mark.parametrize("answer, args, code, printed", [
    pytest.param(Checked(METRICS), ["plan", "check", "p.json"], 0, CHECKED, id="checked"),
    pytest.param(Checked(METRICS), ["plan", "check", "p.json", "--pretty"], 0, CHECKED_PRETTY, id="checked-pretty"),
    pytest.param(
        Invalid((Finding("SIZE", "$.stories[0].subtasks[1]", "changes 420 lines; the limit is 300"),
                 Finding("COVERAGE", "$.spec_refs[2]", "names no requirement of the spec")), METRICS),
        ["plan", "check", "p.json"], 1, INVALID, id="invalid",
    ),
    pytest.param(
        Invalid((Finding("STRUCTURE", "$.stories[1].after[0]", "names no story"),), None),
        ["plan", "check", "p.json"], 1, INVALID_WITHOUT_METRICS, id="invalid-without-metrics",
    ),
    pytest.param(
        Invalid((Finding("SIZE", "$.stories[0]", "has no subtask"),), PlanMetrics((), ())),
        ["plan", "check", "p.json", "--pretty"], 1, INVALID_PRETTY_EMPTY_METRICS, id="invalid-pretty-empty-metrics",
    ),
    pytest.param(
        Malformed((ProposalProblem("$", "is not a JSON object"), ProposalProblem("$.stories[0].key", "is missing"))),
        ["plan", "check", "p.json"], 1, MALFORMED, id="malformed",
    ),
    pytest.param(Unreadable("no such file: p.json"), ["plan", "check", "p.json"], 1, UNREADABLE, id="unreadable"),
])
def test_plan_check_renders_the_controllers_answer(client, answer, args, code, printed):
    planning = Mock(check=Mock(return_value=answer))
    result = client(planning=planning)(args)
    assert (result.exit_code, result.stdout, planning.check.call_args.args) == (
        code, printed, (CheckProposal(Path("p.json")),),
    )


def test_plan_check_help_names_its_argument(client):
    shown = _plain(client()(["plan", "check", "--help"]).output)
    group = _plain(client()(["plan", "--help"]).output)
    texts = ("Judge a milestone proposal file by the planning rules, and write nothing.", "The proposal JSON file.",
             "Print indented JSON.")
    flags = ("PROPOSAL", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags],
            "Check a milestone proposal file and apply it to the board." in group) == ([True] * 3, [True] * 2, True)
```

Notes for the engineer:
- `CHECKED` and the other compact constants are one line with `", "` / `": "` separators and a trailing `\n` (from `typer.echo`).
- The body has no `if`, `match`, `try`, `for` or `while`: one tuple assertion, as `tests/cli/commands/test_check.py` does. Do not split it.
- The exit code is asserted on purpose (the card demands it; `test_check.py` does the same).

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/cli/commands/test_plan.py`
Expected: FAIL, 8 failed. The 7 rows of `test_plan_check_renders_the_controllers_answer` fail with `TypeError: ... got an unexpected keyword argument 'planning'` (the fixture does not take it yet); `test_plan_check_help_names_its_argument` fails on its assertion (the output says `No such command 'plan'`).

- [ ] **Step 3: Teach the test fixture about `planning`**

Edit `tests/cli/conftest.py`.

Add the import after `from unlit.cli.commands import pause as pause_commands`:

```python
from unlit.cli.commands import plan as plan_commands
```

Add the import after `from unlit.modules.board.application.controller import BoardController`:

```python
from unlit.modules.planning.application.controller import PlanningController
```

Replace the last signature line of `_Obj.__init__`:

```python
                 workflow: WorkflowController | None = None, resources: ResourcesController | None = None) -> None:
```

with:

```python
                 workflow: WorkflowController | None = None, resources: ResourcesController | None = None,
                 planning: PlanningController | None = None) -> None:
```

and after `        self.resources = resources` add:

```python
        self.planning = planning
```

In `build`, replace the line:

```python
              resources: ResourcesController | None = None):
```

with:

```python
              resources: ResourcesController | None = None, planning: PlanningController | None = None):
```

after `        cli.add_typer(workflow_commands.app, name="workflow")` add:

```python
        cli.add_typer(plan_commands.app, name="plan")
```

and replace:

```python
            obj=_Obj(version, profile, projects, board, runstore, runs, verify_json, argv_warnings, workflow, resources),
```

with:

```python
            obj=_Obj(version, profile, projects, board, runstore, runs, verify_json, argv_warnings, workflow, resources,
                     planning=planning),
```

(The conftest now imports `unlit.cli.commands.plan`, so every cli test fails to collect until Step 5 creates it. That is expected.)

- [ ] **Step 4: Add `planning_controller` to the dependencies**

Edit `unlit/cli/dependencies.py`. After `from unlit.modules.board.application.controller import BoardController` add:

```python
from unlit.modules.planning.application.controller import PlanningController
```

and directly before `def verify_json(ctx: typer.Context) -> str | None:` add:

```python
def planning_controller(ctx: typer.Context) -> PlanningController:
    return ctx.obj.planning


```

(two blank lines after the function, so the file keeps two blank lines between top-level definitions.)

- [ ] **Step 5: Write the command**

Create `unlit/cli/commands/plan.py` with exactly this content:

```python
from pathlib import Path

import typer

from unlit.cli.dependencies import planning_controller
from unlit.cli.terminal import fail, show
from unlit.modules.planning.contract import CheckProposal, Invalid, Malformed, PlanMetrics, Unreadable

app = typer.Typer(help="Check a milestone proposal file and apply it to the board.")

_Proposal = typer.Argument(..., metavar="PROPOSAL", readable=False, help="The proposal JSON file.")
_Pretty = typer.Option(False, "--pretty", help="Print indented JSON.")


def _metrics(metrics: PlanMetrics) -> dict[str, object]:
    return {
        "critical_path": list(metrics.critical_path),
        "critical_cards": len(metrics.critical_path),
        "lanes": list(metrics.lanes),
        "lane_count": len(metrics.lanes),
    }


@app.command("check")
def check_proposal(ctx: typer.Context, proposal: Path = _Proposal, pretty: bool = _Pretty) -> None:
    """Judge a milestone proposal file by the planning rules, and write nothing."""
    answer = planning_controller(ctx).check(CheckProposal(proposal))
    if isinstance(answer, Invalid):
        fail("ProposalInvalid", f"{len(answer.findings)} finding(s) in {proposal}", pretty=pretty,
             findings=[{"rule": f.rule, "path": f.path, "message": f.message} for f in answer.findings],
             metrics=None if answer.metrics is None else _metrics(answer.metrics))
    if isinstance(answer, Malformed):
        fail("ProposalMalformed", f"{len(answer.problems)} problem(s) in {proposal}", pretty=pretty,
             problems=[{"path": p.path, "message": p.message} for p in answer.problems])
    if isinstance(answer, Unreadable):
        fail("ProposalUnreadable", answer.reason, pretty=pretty)
    show({"proposal": str(proposal), "findings": [], "metrics": _metrics(answer.metrics)}, pretty=pretty)
```

Why this shape:
- `readable=False`: Typer must not check the file; the controller answers `Unreadable` for a missing file.
- `str(proposal)` / `{proposal}` use the `Path` as typed; never call `resolve()` or `absolute()`.
- `fail` raises `typer.Exit(1)`, so each `if` ends the command; when none matches, the answer is `Checked`.
- `metrics=None` makes `json.dumps` print `null`; the key is always present.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/cli/commands/test_plan.py`
Expected: PASS, 8 passed.

Run: `uv run pytest -q tests/cli/commands/test_check.py`
Expected: PASS, 9 passed (the changed conftest breaks nothing).

- [ ] **Step 7: Add the group to the real app**

Edit `unlit/bootstrap/app.py`. After the line `from unlit.cli.commands import pause as pause_commands` add:

```python
from unlit.cli.commands import plan as plan_commands
```

In `_cli()`, after `    cli.add_typer(workflow_commands.app, name="workflow")` add:

```python
    cli.add_typer(plan_commands.app, name="plan")
```

Check it end to end from an empty temporary folder (the path is not there, so the controller answers `Unreadable`):

Run: `cd "$(mktemp -d)" && uv run --project <worktree> unlit plan check nope.json; echo "exit=$?"` (replace `<worktree>` with the absolute path of this worktree)
Expected:

```
{"ok": false, "error": {"type": "ProposalUnreadable", "message": "no such file: nope.json"}}
exit=1
```

- [ ] **Step 8: Run lint and the architecture check**

Run: `uv run ruff check`
Expected: `All checks passed!` (if it reports `I001` on the test's import block, run `uv run ruff check --fix` and check that only the import order changed: `Checked` sorts before `CheckProposal`).

Run: `uv run xarch check --strict`
Expected: exit 0, no violation. Do not change the profile or a guard to get there.

Run again: `uv run pytest -q tests/cli/commands/test_plan.py tests/cli/commands/test_check.py`
Expected: PASS, 17 passed.

- [ ] **Step 9: Commit**

```bash
git add unlit/cli/commands/plan.py unlit/cli/dependencies.py unlit/bootstrap/app.py tests/cli/conftest.py tests/cli/commands/test_plan.py
git commit -m "cli: unlit plan check judges a proposal file"
```

---

## Self-review against the spec

- §1 goal, V1: every finding with rule, path, message and the metrics: rows `invalid`, `invalid-without-metrics`, `invalid-pretty-empty-metrics`.
- §2 consumed, not changed: only imports from `planning.contract` and the controller class.
- §3 behavior table: one row per answer (`checked`, `invalid`, `malformed`, `unreadable`) plus the `None` metrics and the pretty variants; the `call_args` assertion pins one `CheckProposal(Path("p.json"))`; error key order `type`, `message`, then the extras, by the exact strings; exit 1 for every failure; help texts in `test_plan_check_help_names_its_argument` (the group help is read from `plan --help`, where Typer shows it reliably).
- §4 files: all five, with the placement the spec names (`plan_commands` between `pause` and `profile`; `add_typer` next to `profile` / `workflow`).
- §5 tests: the two named tests; one parametrize table with ids; no branching in the body. One extra row, `invalid-pretty-empty-metrics`, pins Review Focus 4 and 5.
- §6 constraints: no comments, no fakes, no module changes, no temp files.
- §0 step limit: the first line of this plan, and Global Constraints.
- The code and the test strings in this plan were run once in the worktree (17 passed, ruff and xarch green, the end-to-end `Unreadable` output above), then reverted; the engineer writes them again.

<!-- task-pipeline: validated -->
