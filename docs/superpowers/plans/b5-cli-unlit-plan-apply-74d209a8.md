STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# B5 cli: `unlit plan apply`: design spec

Card `74d209a8` (M10, plan Task 11 / B5). Parent design spec:
`docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` (below "the design"). Parent plan:
`docs/unlit-plan-v2-spec:docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` (below "the plan"), Task 11, lines
598-622.

## 0. Step limit (read first)

In every step of this card (plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`) and never
a whole folder such as `tests/`, `tests/modules/` or `tests/cli/`. A step has a 30-minute limit, and the whole suite
with the run's temp folder on disk does not fit in it. Steps of two earlier milestones were killed for this. Run only:

- `uv run pytest -q tests/cli/commands/test_plan.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. This rule wins over any methodology text or "Global
Constraints" line (the plan, line 21) that says to run the gates after every task.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. Goal

`unlit plan apply PROPOSAL [--repo-dir DIR] [--dry-run] [--pretty]` turns an accepted proposal file into cards and
then runs the shape check on the new milestone, or with `--dry-run` only lists what an apply would do. It implements,
for the terminal:

- **V10** (the design, section 3, lines 53-54): check the file as `check` does, refuse on a finding, then create the
  cards through the board contract (the `planning` controller does the work; the command renders it);
- **V12** (lines 58-59): after an apply the shape check runs on the milestone; its refusal is the command's failure;
- **V13** (line 60): `--dry-run` lists what an apply would create and block, and writes nothing.

The envelopes are those of the design, section 8, lines 211-220. The sequencing of two controllers in `cli/` is the
design, section 4, lines 91-94.

## 2. What already exists (consumed, not changed)

- `PreviewApply(repo_dir: Path, path: Path)` and `ApplyProposal(repo_dir: Path, path: Path)` in
  `unlit/modules/planning/contract/commands.py`.
- `PreviewApplyResult = Previewed | Invalid | Malformed | Unreadable | Refused` and
  `ApplyProposalResult = Applied | Invalid | Malformed | Unreadable | Refused` in
  `unlit/modules/planning/contract/results.py`:
  - `Previewed(plan: ApplyPlan)`;
  - `Applied(milestone_id: str, created: tuple[str, ...], blocked: tuple[tuple[str, str], ...], kept: tuple[str, ...],
    unplanned: tuple[str, ...])`;
  - `Refused(message: str, created: tuple[str, ...] = ())`;
  - `Invalid`, `Malformed`, `Unreadable` as `plan check` already renders them.
- `ApplyPlan(steps: tuple[PlannedCard | PlannedEdge, ...], kept: tuple[str, ...], unplanned: tuple[str, ...])`,
  `PlannedCard(key, title, text, parent: str | None, blocked_by: tuple[str, ...])`, `PlannedEdge(key, by)`; all
  exported from `unlit.modules.planning.contract`.
- `PlanningController.preview(cmd: PreviewApply)` and `.apply(cmd: ApplyProposal)`; both answer every outcome as a
  value and raise nothing.
- `CheckShape(repo_dir: Path, milestone: str | None = None)`, `ShapeChecked(data: dict)`,
  `CheckRefused(kind: str, message: str)` from `unlit.modules.runs.contract`; `RunsController.check(cmd)`.
- `planning_controller(ctx)` and `runs_controller(ctx)` in `unlit/cli/dependencies.py`.
- `show(data, *, pretty)` and `fail(type, message, *, pretty, **more)` in `unlit/cli/terminal.py`: insertion key
  order, `indent=2` with `pretty`, `fail` exits 1.
- The `client` fixture in `tests/cli/conftest.py` already takes `planning=` and `runs=` and registers the `plan`
  group. No conftest change.

## 3. Observable behavior

### 3.1 Arguments

- `PROPOSAL`: positional, required, the same `_Proposal` argument `check` uses (`readable=False`: the controller
  reports a missing file). It is passed on as `Path(PROPOSAL)`, as typed; a relative path stays relative.
- `--repo-dir DIR`: optional. The repository is `(DIR or the working directory).resolve()`: the board commands
  resolve the working directory with `Path.cwd().resolve()` (`unlit/cli/commands/board.py:92`), and a given `DIR` is
  resolved the same way. That one resolved path is sent to `PreviewApply`, `ApplyProposal` and `CheckShape`.
- `--dry-run`: flag, default off.
- `--pretty`: the same `_Pretty` option `check` uses (indent by 2).
- The docstring (the help text) is: `Create the cards of a milestone proposal file on the board, then check the
  milestone's shape.` The `--repo-dir` help is `The repository whose board gets the cards.`; the `--dry-run` help is
  `List what an apply would create and block, and write nothing.`

### 3.2 With `--dry-run`

The command calls `planning_controller(ctx).preview(PreviewApply(repo, Path(PROPOSAL)))` once, and never calls
`.apply` nor `runs_controller(ctx).check`.

- `Previewed(plan)`: `show` of, in this key order:
  `{"would_create": [...], "would_block": [...], "kept": [...], "unplanned": [...]}`, exit 0, where
  - `would_create` has one object `{"key", "title", "parent", "blocked_by"}` per `PlannedCard` of `plan.steps`, in
    step order; `parent` is the string or `null`; `blocked_by` is a list;
  - `would_block` has one object `{"key", "by"}` per `PlannedEdge` of `plan.steps`, in step order;
  - `kept` and `unplanned` are lists of `plan.kept` and `plan.unplanned`, in order.
  The card's `text` is not shown.
- `Invalid`, `Malformed`, `Unreadable`: exactly what `plan check` prints for the same value and path (section 3.4),
  exit 1.
- `Refused(message, created)`: `fail("PlanBoardRefused", message, created=[...])`, exit 1 (the preview creates
  nothing, so `created` is `[]` in practice; it is shown as given).

### 3.3 Without `--dry-run`

The command calls `planning_controller(ctx).apply(ApplyProposal(repo, Path(PROPOSAL)))` once and never calls
`.preview`.

- `Applied(milestone_id, created, blocked, kept, unplanned)`: then it calls
  `runs_controller(ctx).check(CheckShape(repo, milestone_id))` once (the milestone by its board id, the design line
  213).
  - `ShapeChecked(_)`: `show` of, in this key order:
    `{"milestone_id": milestone_id, "created": [...], "blocked": [{"key", "by"}, ...], "kept": [...],
    "unplanned": [...], "check": "passed"}`, exit 0. `ShapeChecked.data` is not shown.
    **Decision:** each `(card, blocker)` pair of `blocked` is shown as `{"key": card, "by": blocker}`, the same shape
    as `would_block`, so a dry run and the apply after it list edges alike. The design (line 213) says only
    `"blocked"`.
  - `CheckRefused(kind, message)`: `fail(kind, message, milestone_id=milestone_id, created=[...])`, exit 1 (not 3:
    the design, Q5, line 288).
- `Invalid`, `Malformed`, `Unreadable`: as `plan check` prints them (section 3.4), exit 1; the shape check is not
  asked.
- `Refused(message, created)`: `fail("PlanBoardRefused", message, created=[...])`, exit 1; `created` lists the keys
  created before the refusal (the design, lines 216-217). The shape check is not asked.

### 3.4 The shared rendering of a file not accepted

One helper in `plan.py` renders `Invalid`, `Malformed` and `Unreadable` for a proposal path and `pretty`, and never
returns (`NoReturn`): `ProposalInvalid` with `findings` and `metrics`, `ProposalMalformed` with `problems`,
`ProposalUnreadable` with the reason (the design, section 8, lines 202-207). `check` and `apply` (both modes) use it.
The output of `plan check` stays byte for byte what its existing tests pin: those tests are not changed.

### 3.5 Example envelopes (compact)

```
{"ok": true, "data": {"would_create": [{"key": "m", "title": "M", "parent": null, "blocked_by": []}, {"key": "a", "title": "A", "parent": "m", "blocked_by": ["b"]}], "would_block": [{"key": "c", "by": "a"}], "kept": ["b", "c"], "unplanned": ["z"]}}
{"ok": true, "data": {"milestone_id": "mid-1", "created": ["m", "a"], "blocked": [{"key": "c", "by": "a"}], "kept": ["b", "c"], "unplanned": ["z"], "check": "passed"}}
{"ok": false, "error": {"type": "ShapeInvalid", "message": "story a has no subtask", "milestone_id": "mid-1", "created": ["m", "a"]}}
{"ok": false, "error": {"type": "PlanBoardRefused", "message": "no card c-9", "created": ["m", "a"]}}
```

(`ShapeInvalid` is only a sample kind; the command shows whatever `kind` the check gives.)

## 4. Guard wiring and placement

- No new file, so no `xarch where`. No port, no service: the command names two controllers, as
  `cli/commands/profile.py` does (the design, lines 91-94; the plan, line 616).
- `planning` gets no port to `runs`; `plan.py` in `cli/` imports `unlit.modules.runs.contract`, as
  `cli/commands/check.py` does.
- No `#` comments; the command's docstring states its contract.

## 5. Tests (all in `tests/cli/commands/test_plan.py`, tier: cli)

Tier and why: the cli tier (`tests/cli/`) is where a command's rendering is tested against `Mock` controllers through
the `client` fixture, as Task 8's `plan check` tests already do. The controllers' behavior is tested in the module tier
by Tasks 9b and 10; here only the command's sequencing and envelopes are under test, so the two controllers are
`Mock`s (they are controllers, not the ports `ProposalFiles`/`PlanBoard`, which stay unmocked). No new Fake* class.

### 5.1 The table

`test_plan_apply_renders_the_controllers_answers(client, preview, apply, check, args, code, printed, asked)`: one
`pytest.mark.parametrize` table, every row a `pytest.param` with an `id`. Each row builds
`planning = Mock(preview=Mock(return_value=preview), apply=Mock(return_value=apply))` and
`runs = Mock(check=Mock(return_value=check))`, invokes `client(planning=planning, runs=runs)(args)`, and makes one
assert on `(exit_code, stdout, planning.preview.call_args, planning.apply.call_args, runs.check.call_args)` against
`(code, printed, *asked)`, where each expected call is `call(<command>)` or `None`. No `if`/`match`/`for`/`try`/`while`
in the test. `REPO = Path.cwd().resolve()` at module level is the expected repository of rows without `--repo-dir`.

| id | answers | args | exit | asked (preview, apply, check) |
|---|---|---|---|---|
| `dry-run` | preview `Previewed` (a milestone card, a card with a parent and a blocker, an edge, kept, unplanned) | `plan apply p.json --dry-run` | 0 | `PreviewApply(REPO, p.json)`, None, None |
| `dry-run-refused` | preview `Refused("…")` | `… --dry-run` | 1 | preview only |
| `dry-run-unreadable` | preview `Unreadable` | `… --dry-run` | 1, same text as `plan check`'s `UNREADABLE` | preview only |
| `applied-and-checked` | apply `Applied("mid-1", …)` with one `blocked` pair; check `ShapeChecked({...})` | `plan apply p.json` | 0 | None, `ApplyProposal(REPO, p.json)`, `CheckShape(REPO, "mid-1")` |
| `applied-and-checked-pretty` | as above | `… --pretty` | 0, indented | as above |
| `applied-but-the-check-refused` | apply `Applied("mid-1", …)`; check `CheckRefused(kind, msg)` | `plan apply p.json` | 1 | None, apply, `CheckShape(REPO, "mid-1")` |
| `invalid` | apply `Invalid(...)` | `plan apply p.json` | 1, same text as `plan check`'s `INVALID` | None, apply, None |
| `malformed` | apply `Malformed(...)` | `plan apply p.json` | 1, `MALFORMED` | None, apply, None |
| `unreadable` | apply `Unreadable(...)` | `plan apply p.json` | 1, `UNREADABLE` | None, apply, None |
| `refused-half-way` | apply `Refused("no card c-9", ("m", "a"))` | `plan apply p.json` | 1, `created: ["m", "a"]` shown | None, apply, None |

The `invalid`, `malformed` and `unreadable` rows reuse the module's existing `INVALID`, `MALFORMED` and `UNREADABLE`
constants: that pins section 3.4 (the same text as `plan check`).

### 5.2 Standalone tests

- `test_a_dry_run_never_asks_for_the_apply_or_the_check`: a `Previewed` dry run; `planning.apply` and `runs.check` were
  not called (V13: nothing written, no shape check).
- `test_a_refused_apply_never_asks_for_the_check`: apply answers `Refused`; `runs.check` was not called (V12 only
  after an apply).
- `test_plan_apply_resolves_the_repo_dir(client, tmp_path)`: `--repo-dir <tmp_path>/sub/..` sends
  `ApplyProposal(tmp_path.resolve(), Path("p.json"))` and `CheckShape(tmp_path.resolve(), "mid-1")`.
- `test_plan_apply_help_names_its_arguments`: `plan apply --help` shows the docstring, the `PROPOSAL` metavar and
  `--repo-dir`, `--dry-run`, `--pretty` with their help texts (section 3.1), as
  `test_plan_check_help_names_its_argument` does with `_plain`.

The existing `plan check` tests stay as they are and must still pass (the helper refactor of section 3.4).

## 6. Out of scope

- Any change to `runs`, to `unlit check` or to its exit code 3; exit 3 for `plan apply` (the design, Q5, line 288).
- Any change to the `planning` module, its controller, contract or ports (Tasks 9b and 10, done).
- The round trip acceptance test check, apply, `unlit check` (Task 12 / B6) and the docs (Task 13 / F1).
- Concurrency of two applies (the design, section 9, lines 238-240).
- `tests/cli/conftest.py`: no change needed.

## 7. Size and commit

About 190 changed lines (the plan, line 600): about 45 in `plan.py`, the rest tests. Over about 300, stop and
escalate; the split point is the tests of the `--dry-run` branch (rows `dry-run*` and
`test_a_dry_run_never_asks_for_the_apply_or_the_check`) into a second card. Commit line:
`cli: unlit plan apply creates the cards and runs the shape check`.

---

# B5 cli: `unlit plan apply` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `unlit plan apply PROPOSAL [--repo-dir DIR] [--dry-run] [--pretty]`, which renders the `planning`
controller's preview or apply and, after an apply, the `runs` controller's shape check of the new milestone.

**Architecture:** One command in `unlit/cli/commands/plan.py` names two controllers (`planning_controller(ctx)` and
`runs_controller(ctx)`), as `cli/commands/profile.py` does. The rendering of a file not accepted (`Invalid`,
`Malformed`, `Unreadable`) moves out of `check_proposal` into one `NoReturn` helper `_not_accepted` that `check` and
both modes of `apply` use, so the three commands print the same text. Tests are cli-tier: `Mock` controllers through
the `client` fixture.

**Tech Stack:** Python 3.13, Typer, pytest, `unittest.mock`, ruff, xarch.

**Spec:** `docs/superpowers/specs/b5-cli-unlit-plan-apply-74d209a8.md` (prepended above).

## Global Constraints

- Run only `uv run pytest -q tests/cli/commands/test_plan.py`, `uv run ruff check`, `uv run xarch check --strict`.
  Never the whole suite (`uv run pytest -q -n 4`) and never a whole folder (`tests/`, `tests/cli/`, ...). The run's
  verify step runs the gate.
- No `#` comments in `unlit/` or `tests/` (the `no-comments` guard); tool directives such as `# noqa` stay.
- Docstrings state the contract only.
- No new file; no change to `tests/cli/conftest.py`, to the `planning` module or to `runs`.
- The existing `plan check` tests are not changed and must still pass byte for byte.
- `plan apply` fails with exit 1 (through `fail`), never 3.
- Never loosen a guard, a gate, the profile or an existing test.
- Temporary files only through pytest's `tmp_path`.
- About 190 changed lines; over about 300, stop and escalate (split point: the `--dry-run` rows and
  `test_a_dry_run_never_asks_for_the_apply_or_the_check` to a second card). This plan's code was dry-run against the
  worktree: 214 lines added, 9 removed; the 24 tests of `test_plan.py` pass, ruff and `xarch check --strict` are clean.
- Commit line: `cli: unlit plan apply creates the cards and runs the shape check`.

## Review Focus

1. **A re-apply that creates nothing** (every card kept): `created` and `blocked` are `[]`, the shape check still runs
   and the command exits 0. Pinned by the table row `applied-nothing-new-and-checked`.
2. **A dry run where everything is already on the board**: `would_create` and `would_block` are `[]`, exit 0, not an
   error. Pinned by the table row `dry-run-nothing-to-do`.
3. **`--repo-dir` with `..` or a relative path**: resolved once, and the same resolved path goes to both the apply and
   the shape check; the proposal path stays as typed (`Path("p.json")`, not joined to the repo). Pinned by
   `test_plan_apply_resolves_the_repo_dir`.
4. **The shape check refuses after the cards were created**: exit 1 (not 3), the check's own `kind` as the error
   type, and `milestone_id` and `created` in the envelope so the user knows what is now on the board. Pinned by the
   row `applied-but-the-check-refused`.
5. **The board refuses half-way**: `created` lists what was made before the refusal, and the shape check is not
   asked. Pinned by the row `refused-half-way` and `test_a_refused_apply_never_asks_for_the_check`.

## File Structure

- Modify: `unlit/cli/commands/plan.py` — add the `apply` command, its two private helpers `_preview` and `_apply`, and
  the shared `_not_accepted` helper; `check_proposal` now calls `_not_accepted`.
- Modify: `tests/cli/commands/test_plan.py` — widen the imports, append the `plan apply` constants, the table and four
  standalone tests. The existing constants and `plan check` tests are left as they are.

---

### Task 1: `unlit plan apply`

**Files:**
- Modify: `unlit/cli/commands/plan.py` (whole file, 37 lines today)
- Test: `tests/cli/commands/test_plan.py` (imports at lines 1-16; append after the last line)

**Interfaces:**
- Consumes (all existing, unchanged):
  - `unlit.modules.planning.contract`: `PreviewApply(repo_dir: Path, path: Path)`, `ApplyProposal(repo_dir: Path,
    path: Path)`, `Previewed(plan: ApplyPlan)`, `Applied(milestone_id: str, created: tuple[str, ...], blocked:
    tuple[tuple[str, str], ...], kept: tuple[str, ...], unplanned: tuple[str, ...])`, `Refused(message: str, created:
    tuple[str, ...] = ())`, `Invalid`, `Malformed`, `Unreadable`, `ApplyPlan(steps, kept, unplanned)`,
    `PlannedCard(key, title, text, parent, blocked_by)`, `PlannedEdge(key, by)`.
  - `unlit.modules.runs.contract`: `CheckShape(repo_dir: Path, milestone: str | None = None)`,
    `ShapeChecked(data: dict)`, `CheckRefused(kind: str, message: str)`.
  - `PlanningController.preview(cmd) -> PreviewApplyResult`, `.apply(cmd) -> ApplyProposalResult`,
    `RunsController.check(cmd) -> ShapeChecked | CheckRefused`.
  - `unlit.cli.dependencies.planning_controller(ctx)`, `runs_controller(ctx)`; `unlit.cli.terminal.show(data, *,
    pretty)`, `fail(type, message, *, pretty, **more) -> NoReturn` (exit 1).
- Produces: the Typer command `apply` on `plan_commands.app` (function `apply_proposal`); nothing else imports it.
  Task 12 / B6 will drive `unlit plan apply` end to end.

- [ ] **Step 1: Widen the test module's imports**

In `tests/cli/commands/test_plan.py`, replace lines 1-16 (from `import re` to the closing `)` of the
`unlit.modules.planning.contract` import) with exactly this (ruff's isort order: `PreviewApply` before `Previewed`):

```python
import re
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from unlit.modules.planning.contract import (
    Applied,
    ApplyPlan,
    ApplyProposal,
    Checked,
    CheckProposal,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    PlannedCard,
    PlannedEdge,
    PreviewApply,
    Previewed,
    ProposalProblem,
    Refused,
    Unreadable,
)
from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked
```

- [ ] **Step 2: Write the failing tests**

Append this to the end of `tests/cli/commands/test_plan.py`, after `test_plan_check_help_names_its_argument`, with two
blank lines before it. It reuses the module's existing `METRICS`, `INVALID`, `MALFORMED`, `UNREADABLE` and `_plain`;
`NOT_VALID`, `NOT_WELL_FORMED` and `NOT_READABLE` are the same values the `plan check` rows `invalid`, `malformed` and
`unreadable` pass, so equal text pins section 3.4. Every table row asserts once on the exit code, the whole stdout and
the three controller calls (`call(...)` or `None` when not asked). No `if`/`for`/`match` in a test body.

```python
REPO = Path.cwd().resolve()

PROPOSAL = Path("p.json")

PREVIEWED = Previewed(ApplyPlan(
    (PlannedCard("m", "M", "the milestone", None, ()), PlannedCard("a", "A", "a story", "m", ("b",)),
     PlannedEdge("c", "a")),
    ("b", "c"), ("z",),
))

PREVIEWED_SHOWN = (
    '{"ok": true, "data": {"would_create": [{"key": "m", "title": "M", "parent": null, "blocked_by": []}, '
    '{"key": "a", "title": "A", "parent": "m", "blocked_by": ["b"]}], "would_block": [{"key": "c", "by": "a"}], '
    '"kept": ["b", "c"], "unplanned": ["z"]}}\n'
)

NOTHING_TO_DO_SHOWN = '{"ok": true, "data": {"would_create": [], "would_block": [], "kept": ["m", "a"], "unplanned": []}}\n'

APPLIED = Applied("mid-1", ("m", "a"), (("c", "a"),), ("b", "c"), ("z",))

APPLIED_SHOWN = (
    '{"ok": true, "data": {"milestone_id": "mid-1", "created": ["m", "a"], "blocked": [{"key": "c", "by": "a"}], '
    '"kept": ["b", "c"], "unplanned": ["z"], "check": "passed"}}\n'
)

APPLIED_PRETTY = (
    '{\n  "ok": true,\n  "data": {\n    "milestone_id": "mid-1",\n    "created": [\n      "m",\n      "a"\n    ],\n'
    '    "blocked": [\n      {\n        "key": "c",\n        "by": "a"\n      }\n    ],\n    "kept": [\n      "b",\n'
    '      "c"\n    ],\n    "unplanned": [\n      "z"\n    ],\n    "check": "passed"\n  }\n}\n'
)

NOTHING_NEW_SHOWN = (
    '{"ok": true, "data": {"milestone_id": "mid-1", "created": [], "blocked": [], "kept": ["m", "a"], '
    '"unplanned": [], "check": "passed"}}\n'
)

CHECKED_SHAPE = ShapeChecked({"milestones": [{"milestone_id": "mid-1", "title": "M"}]})

SHAPE_REFUSED = (
    '{"ok": false, "error": {"type": "ShapeInvalid", "message": "story a has no subtask", "milestone_id": "mid-1", '
    '"created": ["m", "a"]}}\n'
)

PREVIEW_REFUSED = '{"ok": false, "error": {"type": "PlanBoardRefused", "message": "no board here", "created": []}}\n'

REFUSED_HALF_WAY = '{"ok": false, "error": {"type": "PlanBoardRefused", "message": "no card c-9", "created": ["m", "a"]}}\n'

NOT_VALID = Invalid((Finding("SIZE", "$.stories[0].subtasks[1]", "changes 420 lines; the limit is 300"),
                     Finding("COVERAGE", "$.spec_refs[2]", "names no requirement of the spec")), METRICS)

NOT_WELL_FORMED = Malformed((ProposalProblem("$", "is not a JSON object"),
                             ProposalProblem("$.stories[0].key", "is missing")))

NOT_READABLE = Unreadable("no such file: p.json")

APPLY = ["plan", "apply", "p.json"]

DRY_RUN = ["plan", "apply", "p.json", "--dry-run"]


@pytest.mark.parametrize("preview, apply, check, args, code, printed, asked", [
    pytest.param(PREVIEWED, None, None, DRY_RUN, 0, PREVIEWED_SHOWN,
                 (call(PreviewApply(REPO, PROPOSAL)), None, None), id="dry-run"),
    pytest.param(Previewed(ApplyPlan((), ("m", "a"), ())), None, None, DRY_RUN, 0, NOTHING_TO_DO_SHOWN,
                 (call(PreviewApply(REPO, PROPOSAL)), None, None), id="dry-run-nothing-to-do"),
    pytest.param(Refused("no board here"), None, None, DRY_RUN, 1, PREVIEW_REFUSED,
                 (call(PreviewApply(REPO, PROPOSAL)), None, None), id="dry-run-refused"),
    pytest.param(NOT_READABLE, None, None, DRY_RUN, 1, UNREADABLE,
                 (call(PreviewApply(REPO, PROPOSAL)), None, None), id="dry-run-unreadable"),
    pytest.param(None, APPLIED, CHECKED_SHAPE, APPLY, 0, APPLIED_SHOWN,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), call(CheckShape(REPO, "mid-1"))),
                 id="applied-and-checked"),
    pytest.param(None, APPLIED, CHECKED_SHAPE, [*APPLY, "--pretty"], 0, APPLIED_PRETTY,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), call(CheckShape(REPO, "mid-1"))),
                 id="applied-and-checked-pretty"),
    pytest.param(None, Applied("mid-1", (), (), ("m", "a"), ()), CHECKED_SHAPE, APPLY, 0, NOTHING_NEW_SHOWN,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), call(CheckShape(REPO, "mid-1"))),
                 id="applied-nothing-new-and-checked"),
    pytest.param(None, APPLIED, CheckRefused("ShapeInvalid", "story a has no subtask"), APPLY, 1, SHAPE_REFUSED,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), call(CheckShape(REPO, "mid-1"))),
                 id="applied-but-the-check-refused"),
    pytest.param(None, NOT_VALID, None, APPLY, 1, INVALID,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), None), id="invalid"),
    pytest.param(None, NOT_WELL_FORMED, None, APPLY, 1, MALFORMED,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), None), id="malformed"),
    pytest.param(None, NOT_READABLE, None, APPLY, 1, UNREADABLE,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), None), id="unreadable"),
    pytest.param(None, Refused("no card c-9", ("m", "a")), None, APPLY, 1, REFUSED_HALF_WAY,
                 (None, call(ApplyProposal(REPO, PROPOSAL)), None), id="refused-half-way"),
])
def test_plan_apply_renders_the_controllers_answers(client, preview, apply, check, args, code, printed, asked):
    planning = Mock(preview=Mock(return_value=preview), apply=Mock(return_value=apply))
    runs = Mock(check=Mock(return_value=check))
    result = client(planning=planning, runs=runs)(args)
    assert (result.exit_code, result.stdout, planning.preview.call_args, planning.apply.call_args,
            runs.check.call_args) == (code, printed, *asked)


def test_a_dry_run_never_asks_for_the_apply_or_the_check(client):
    planning = Mock(preview=Mock(return_value=PREVIEWED))
    runs = Mock()
    result = client(planning=planning, runs=runs)(DRY_RUN)
    assert (result.exit_code, planning.apply.called, runs.check.called) == (0, False, False)


def test_a_refused_apply_never_asks_for_the_check(client):
    planning = Mock(apply=Mock(return_value=Refused("no card c-9", ("m",))))
    runs = Mock()
    result = client(planning=planning, runs=runs)(APPLY)
    assert (result.exit_code, runs.check.called) == (1, False)


def test_plan_apply_resolves_the_repo_dir(client, tmp_path):
    (tmp_path / "sub").mkdir()
    planning = Mock(apply=Mock(return_value=APPLIED))
    runs = Mock(check=Mock(return_value=CHECKED_SHAPE))
    result = client(planning=planning, runs=runs)([*APPLY, "--repo-dir", str(tmp_path / "sub" / "..")])
    assert (result.exit_code, planning.apply.call_args, runs.check.call_args) == (
        0, call(ApplyProposal(tmp_path.resolve(), PROPOSAL)), call(CheckShape(tmp_path.resolve(), "mid-1")),
    )


def test_plan_apply_help_names_its_arguments(client):
    shown = _plain(client()(["plan", "apply", "--help"]).output)
    texts = ("Create the cards of a milestone proposal file on the board, then check the milestone's shape.",
             "The proposal JSON file.", "The repository whose board gets the cards.",
             "List what an apply would create and block, and write nothing.", "Print indented JSON.")
    flags = ("PROPOSAL", "--repo-dir", "--dry-run", "--pretty")
    assert ([text in shown for text in texts], [flag in shown for flag in flags]) == ([True] * 5, [True] * 4)
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_plan.py`
Expected: the 8 `plan check` tests PASS; the 12 rows of `test_plan_apply_renders_the_controllers_answers` and the four
standalone `plan apply` tests FAIL, with exit code 2 (Typer's `No such command 'apply'`) where 0 or 1 is expected.

- [ ] **Step 4: Write the implementation**

Replace the whole of `unlit/cli/commands/plan.py` with this. `check_proposal` keeps its output byte for byte: its three
`fail` calls move unchanged into `_not_accepted`. `--repo-dir` defaults to `None` and is resolved as
`(repo_dir or Path.cwd()).resolve()` (a `Path` is always truthy, so a given `DIR` is used); that one path is sent to
`PreviewApply`, `ApplyProposal` and `CheckShape`. The proposal path is passed on as typed.

```python
from pathlib import Path
from typing import NoReturn

import typer

from unlit.cli.dependencies import planning_controller, runs_controller
from unlit.cli.terminal import fail, show
from unlit.modules.planning.contract import (
    Applied,
    ApplyProposal,
    Checked,
    CheckProposal,
    Invalid,
    Malformed,
    PlanMetrics,
    PlannedCard,
    PlannedEdge,
    PreviewApply,
    Previewed,
    Refused,
    Unreadable,
)
from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked

app = typer.Typer(help="Check a milestone proposal file and apply it to the board.")

_Proposal = typer.Argument(..., metavar="PROPOSAL", readable=False, help="The proposal JSON file.")
_Pretty = typer.Option(False, "--pretty", help="Print indented JSON.")
_RepoDir = typer.Option(None, "--repo-dir", help="The repository whose board gets the cards.")
_DryRun = typer.Option(False, "--dry-run", help="List what an apply would create and block, and write nothing.")


def _metrics(metrics: PlanMetrics) -> dict[str, object]:
    return {
        "critical_path": list(metrics.critical_path),
        "critical_cards": len(metrics.critical_path),
        "lanes": list(metrics.lanes),
        "lane_count": len(metrics.lanes),
    }


def _not_accepted(answer: Invalid | Malformed | Unreadable, proposal: Path, pretty: bool) -> NoReturn:
    if isinstance(answer, Invalid):
        fail("ProposalInvalid", f"{len(answer.findings)} finding(s) in {proposal}", pretty=pretty,
             findings=[{"rule": f.rule, "path": f.path, "message": f.message} for f in answer.findings],
             metrics=None if answer.metrics is None else _metrics(answer.metrics))
    if isinstance(answer, Malformed):
        fail("ProposalMalformed", f"{len(answer.problems)} problem(s) in {proposal}", pretty=pretty,
             problems=[{"path": p.path, "message": p.message} for p in answer.problems])
    fail("ProposalUnreadable", answer.reason, pretty=pretty)


@app.command("check")
def check_proposal(ctx: typer.Context, proposal: Path = _Proposal, pretty: bool = _Pretty) -> None:
    """Judge a milestone proposal file by the planning rules, and write nothing."""
    answer = planning_controller(ctx).check(CheckProposal(proposal))
    if not isinstance(answer, Checked):
        _not_accepted(answer, proposal, pretty)
    show({"proposal": str(proposal), "findings": [], "metrics": _metrics(answer.metrics)}, pretty=pretty)


def _preview(ctx: typer.Context, repo: Path, proposal: Path, pretty: bool) -> None:
    match planning_controller(ctx).preview(PreviewApply(repo, proposal)):
        case Previewed(plan):
            show({
                "would_create": [{"key": s.key, "title": s.title, "parent": s.parent, "blocked_by": list(s.blocked_by)}
                                 for s in plan.steps if isinstance(s, PlannedCard)],
                "would_block": [{"key": s.key, "by": s.by} for s in plan.steps if isinstance(s, PlannedEdge)],
                "kept": list(plan.kept),
                "unplanned": list(plan.unplanned),
            }, pretty=pretty)
        case Refused(message, created):
            fail("PlanBoardRefused", message, pretty=pretty, created=list(created))
        case Invalid() | Malformed() | Unreadable() as answer:
            _not_accepted(answer, proposal, pretty)


def _apply(ctx: typer.Context, repo: Path, proposal: Path, pretty: bool) -> None:
    match planning_controller(ctx).apply(ApplyProposal(repo, proposal)):
        case Applied(milestone_id, created, blocked, kept, unplanned):
            match runs_controller(ctx).check(CheckShape(repo, milestone_id)):
                case ShapeChecked():
                    show({"milestone_id": milestone_id, "created": list(created),
                          "blocked": [{"key": card, "by": blocker} for card, blocker in blocked],
                          "kept": list(kept), "unplanned": list(unplanned), "check": "passed"}, pretty=pretty)
                case CheckRefused(kind, message):
                    fail(kind, message, pretty=pretty, milestone_id=milestone_id, created=list(created))
        case Refused(message, created):
            fail("PlanBoardRefused", message, pretty=pretty, created=list(created))
        case Invalid() | Malformed() | Unreadable() as answer:
            _not_accepted(answer, proposal, pretty)


@app.command("apply")
def apply_proposal(ctx: typer.Context, proposal: Path = _Proposal, repo_dir: Path | None = _RepoDir,
                   dry_run: bool = _DryRun, pretty: bool = _Pretty) -> None:
    """Create the cards of a milestone proposal file on the board, then check the milestone's shape."""
    repo = (repo_dir or Path.cwd()).resolve()
    if dry_run:
        _preview(ctx, repo, proposal, pretty)
    else:
        _apply(ctx, repo, proposal, pretty)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/cli/commands/test_plan.py`
Expected: `24 passed`.

- [ ] **Step 6: Run ruff and xarch**

Run: `uv run ruff check`
Expected: `All checks passed!` (if `I001` shows, run `uv run ruff check --fix` and check the diff only reorders imports).

Run: `uv run xarch check --strict`
Expected: `OK: no violations`, no `strict:` finding.

Then `git diff --stat`: about 214 insertions and 9 deletions in the two files. Over about 300, stop and escalate
(section 7 of the spec).

- [ ] **Step 7: Commit**

```bash
git add unlit/cli/commands/plan.py tests/cli/commands/test_plan.py
git commit -m "cli: unlit plan apply creates the cards and runs the shape check"
```

(The card branch needs the `Plan-Hash` trailer on hand commits; the run's implement step adds it when it commits.)

---

## Self-review (done by the planner)

- **Spec coverage.** 3.1 arguments, help texts, repo resolution: Step 4, pinned by the help and repo-dir tests. 3.2
  dry run (`Previewed`, `Refused`, not-accepted; never apply/check): `_preview`, rows `dry-run*`,
  `test_a_dry_run_never_asks_for_the_apply_or_the_check`. 3.3 apply (`ShapeChecked`, `CheckRefused` exit 1 with
  `milestone_id` and `created`, `blocked` as `{key, by}`, not-accepted, `Refused` without check): `_apply`, rows
  `applied*`, `invalid`, `malformed`, `unreadable`, `refused-half-way`, `test_a_refused_apply_never_asks_for_the_check`.
  3.4 shared helper: `_not_accepted`, the `plan check` tests untouched plus the reuse of `INVALID`/`MALFORMED`/
  `UNREADABLE`. 3.5 envelopes: the constants match the samples (sample messages kept: `no card c-9`, `story a has no
  subtask`). Section 4: no new file, `runs.contract` imported from `cli/` as `check.py` does; xarch clean. Section 5:
  the ten rows of 5.1 plus two Review Focus rows, the four tests of 5.2. Section 7: one commit with the given line.
- **Placeholders.** None; every code step carries the full code, verified in the worktree before the plan was written
  (then reverted).
- **Type consistency.** Names used in the tests (`PreviewApply`, `ApplyProposal`, `CheckShape`, `Applied`, `Refused`,
  `Previewed`, `ApplyPlan`, `PlannedCard`, `PlannedEdge`, `ShapeChecked`, `CheckRefused`) are the contract's exports;
  field orders match `results.py` and `published.py`.
- **Review Focus.** Five lines, each with a test in Task 1.
<!-- task-pipeline: validated -->
