# 2.1 runs: the rules of a resume's bounds — design

## 0. Step limit (read first)

STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and
xarch; the verify step runs the gate.

- In every step of this card (spec, plan, implement, review) never run `uv run pytest -q -n 4` and never a whole
  folder such as `tests/` or `tests/modules`. A step has a 30-minute limit, and the whole suite with the run's temp
  folder on disk does not fit in it.
- Run only the three test files this card names (section 6), plus `uv run ruff check` and
  `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
- The plan written from this spec must open with this exact first line:
  `STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`
  Implement and review obey that line even where a methodology text says to run the whole suite.

## 1. What this card delivers

Pure rules for the two new bounds of `unlit resume` (`--max-concurrent` and `--max-limit-wait`), and the two new
fields of the `ResumeRun` command that carry them. Nothing calls the rules yet; tasks 2.2 and 2.3 wire them in.

Parent: `docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (branch `docs/m08-recut-spec`),
section 5 "Resume flags", lines 112-126; plan
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md`, Task 2.1, lines 191-219.

## 2. Inherited constraints

From the parent spec section 5 (lines 116-126):

- `--max-concurrent N`: an integer of 1 or more; applies to a milestone run, one started by a board run included;
  replaces `config.max_concurrent_stories` (table, line 118).
- `--max-limit-wait HOURS`: a number of 0 or more; applies to every run; replaces `config.max_limit_wait_hours`
  (line 119).
- `--max-concurrent` on a run of one card or one story is refused with
  `applies only to a milestone run; run <id> drives one card` (or `one story`) (lines 122-123).
- A value below 1 is refused before anything is read: `--max-concurrent must be at least 1, got <n>` (lines 123-124).
- A run recorded with `max_limit_wait_hours: 0.0` keeps 0 unless the option is given (lines 125-126): giving no value
  changes nothing.

From the plan's Global Constraints (lines 20-42), for this card:

- At most about 300 changed lines of code and tests; the card is green on its own.
- `uv run xarch where <path>` before creating a file. No `#` comments in `unlit/` or `tests/` (tool directives
  stay). Docstrings state the contract only; each touched docstring is updated to the new contract.
- Tests run real code and fake only the edges. No new `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and
  `tests/architecture/` are not edited. Nothing under `tests/scenario/` is edited. No workflow digest change.
  `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock.
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.

## 3. Facts from the code this spec relies on

- `Run` (`unlit/modules/runs/domain/models.py:227`) is a pydantic model with `id`, `workflow` and `config: RunConfig`.
- `RunConfig` (`models.py:156`) holds `max_concurrent_stories: int` (`gt=0`), `max_limit_wait_hours: float` (`ge=0`,
  no NaN or infinity) and `story_id: str | None`.
- A card run records `workflow == CARD_WORKFLOW` (`"task"`, `unlit/modules/runs/domain/resume.py`).
- A story run records `workflow == MILESTONE_WORKFLOW` (`"milestone"`) with `config.story_id` set
  (`story_preflight_service.py:98-108`). So "one story" is decided by `config.story_id`, not by the workflow, and it
  is checked first.
- A milestone run, including one started by a board run, records `"milestone"` and `story_id is None`.
- `RunFlagError(option, message)` (`unlit/modules/runs/domain/errors.py:378`): keeps `option` and `message` as given;
  `str(error) == message`.

## 4. Behavior

### 4.1 `with_resume_settings`

New file `unlit/modules/runs/application/logic/resume_settings.py` (application logic: pure, no clock, no I/O).

`with_resume_settings(run: Run, *, max_concurrent: int | None, max_limit_wait_hours: float | None) -> Run`

- Both `None`: returns `run` itself (the same object).
- Otherwise: returns a new `Run` equal to `run` except that its config holds each given value:
  `max_concurrent` replaces `config.max_concurrent_stories`, `max_limit_wait_hours` replaces
  `config.max_limit_wait_hours`. A value given as `None` keeps the recorded one. Every other field of the run and
  config is unchanged.
- `run` and its config are never changed.
- It checks no bound and no workflow: the bounds are checked by `resume_bounds` (4.3), the workflow by
  `refuse_unbounded_run` (4.2), both before it is called (task 2.2).

### 4.2 `refuse_unbounded_run`

Same file.

`refuse_unbounded_run(run: Run, max_concurrent: int | None) -> None`

- `max_concurrent is None`: returns, whatever the run.
- `run.config.story_id` is set: raises `RunFlagError("'--max-concurrent'", f"applies only to a milestone run; run {run.id} drives one story")`.
- Else `run.workflow == "task"`: raises `RunFlagError("'--max-concurrent'", f"applies only to a milestone run; run {run.id} drives one card")`.
- Else returns (a milestone run, a board-started one included).
- `--max-limit-wait` is never refused here: it applies to every run.

### 4.3 `RunFlagsService.resume_bounds`

Method on `RunFlagsService` (`unlit/modules/runs/application/services/run_flags_service.py`), next to
`resume_flags`. It reads no record, no profile and runs no probe.

`resume_bounds(self, max_concurrent: int | None, max_limit_wait_hours: float | None) -> None`

In this order, the first refusal winning:

1. `max_concurrent is not None and max_concurrent < 1`: raises
   `RunFlagError("'--max-concurrent'", f"--max-concurrent must be at least 1, got {max_concurrent}")`.
2. `max_limit_wait_hours is not None` and it is below 0, NaN or infinite (`not (0 <= hours < math.inf)`; NaN fails the
   comparison): raises
   `RunFlagError("'--max-limit-wait'", f"--max-limit-wait must be 0 or more, got {max_limit_wait_hours}")`.
3. Otherwise returns. `None` for either is not given and is never refused.

NaN and infinity are refused with the same text because `with_resume_settings` copies the config without validating
it, and `RunConfig` (`allow_inf_nan=False`) would then fail to load the recorded run.

The class docstring is extended to say it also checks a resume's bounds.

### 4.4 `ResumeRun`

`unlit/modules/runs/contract/commands.py`, frozen dataclass `ResumeRun`: two fields appended after `verify_json`, in
this order:

- `max_concurrent: int | None = None` — replaces the recorded concurrency; a milestone run only.
- `max_limit_wait_hours: float | None = None` — replaces the recorded limit wait.

`None` means not given. The docstring says so. Existing positional and keyword constructions keep working because
the new fields are last and defaulted. Both new fields show in `repr` and take part in equality.

## 5. Error paths

| Input | Result |
|---|---|
| `resume_bounds(0, None)` | `RunFlagError`, option `'--max-concurrent'`, text `--max-concurrent must be at least 1, got 0` |
| `resume_bounds(None, -1.0)` | `RunFlagError`, option `'--max-limit-wait'`, text `--max-limit-wait must be 0 or more, got -1.0` |
| `resume_bounds(None, float("nan"))` | `RunFlagError`, `'--max-limit-wait'`, text `--max-limit-wait must be 0 or more, got nan` |
| `resume_bounds(0, -1.0)` | the `--max-concurrent` refusal (first wins) |
| `resume_bounds(4, 0.0)`, `resume_bounds(None, None)` | returns `None` |
| `refuse_unbounded_run(card run r1, 4)` | `RunFlagError`, `'--max-concurrent'`, `applies only to a milestone run; run r1 drives one card` |
| `refuse_unbounded_run(story run r2, 4)` | `RunFlagError`, `'--max-concurrent'`, `applies only to a milestone run; run r2 drives one story` |
| `refuse_unbounded_run(any run, None)`, `refuse_unbounded_run(milestone run, 4)` | returns `None` |

## 6. Tests

All are unit tier: the units are pure functions or a method that reads nothing, so real code runs with no edge to
fake. Run only these three files.

`tests/modules/runs/application/logic/test_resume_settings.py` (new; unit tier, pure logic). Runs built directly as
`Run(...)`, as `tests/modules/runs/application/logic/test_resumed_run.py:10` does.

- `test_no_value_given_answers_the_run_itself`: `with_resume_settings(run, max_concurrent=None, max_limit_wait_hours=None) is run`.
- `test_the_given_values_replace_the_recorded_ones_and_the_run_is_not_changed`: a run recorded with
  `max_concurrent_stories=3`, `max_limit_wait_hours=0.0`; given 4 and 8.0 the answer holds 4 and 8.0, the original
  still holds 3 and 0.0, and the answer equals the original with only those two config values changed.
- `test_a_run_of_one_card_or_story_refuses_a_concurrency`: parametrized over a `task` run (`drives one card`) and a
  `milestone` run with `config.story_id` set (`drives one story`); asserts `option == "'--max-concurrent'"` and the
  exact message with the run's id.
- `test_a_milestone_run_and_no_value_are_not_refused`: a milestone run with 4, and a card run and a story run with
  `None`, all return `None`.

`tests/modules/runs/application/services/test_run_flags_service.py` (existing; unit tier through the wired service,
as `test_resume_flags_refuse_a_bad_flag` does, so the method is proved on the object the controller holds and proved
to probe nothing).

- `test_resume_bounds`, parametrized with ids `zero stories` (`(0, None)` → `'--max-concurrent'`,
  `--max-concurrent must be at least 1, got 0`), `a negative wait` (`(None, -1.0)` → `'--max-limit-wait'`,
  `--max-limit-wait must be 0 or more, got -1.0`), `a wait that is not a number` (`(None, float("nan"))` → `'--max-limit-wait'`,
  `--max-limit-wait must be 0 or more, got nan`), `both fine` (`(4, 0.0)` → returns `None`). Each row also asserts
  `probed(w) == []`.

`tests/modules/runs/contract/test_commands.py` (existing; unit tier, contract shape).

- `RESUME_FIELDS` gains `"max_concurrent", "max_limit_wait_hours"` at the end.
- `test_the_resume_command_is_frozen_and_compares_by_value`: the defaults tuple gains `None, None`; two inequality
  rows are added (`max_concurrent=4`, `max_limit_wait_hours=8.0`); the count becomes `[True] * 12`. The test keeps
  its name.

Red state before the implementation: `ModuleNotFoundError: ...resume_settings` for the new file, `AttributeError`
for `resume_bounds`, and the field list mismatch for `ResumeRun`.

## 7. Out of scope

- Calling `resume_bounds`, `refuse_unbounded_run` or `with_resume_settings` from the controller, `ResumeService`,
  `MilestoneRunService` or `MilestonePreflightService`, and recording the values in the resume's run row: task 2.2.
- The `unlit resume --max-concurrent` and `--max-limit-wait` CLI options and their usage errors: task 2.3.
- `auto` as a value of `--max-concurrent`.
- The default limit wait of five hours (task 4.2) and the governor (stories 5-8).
- Changing `RunConfig`'s own validation, or `SCHEMA_VERSION`.

## 8. Handoff to the planner

One task, Task 2.1, files exactly as section 6 and 4 name them. The plan opens with the step limit line of section 0
verbatim, then follows the writing-plans format. Commit message:
`feat(runs): the rules of a resume's concurrency and limit wait`.
