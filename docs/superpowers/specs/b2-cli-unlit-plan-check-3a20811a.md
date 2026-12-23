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
