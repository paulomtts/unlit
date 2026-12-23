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
