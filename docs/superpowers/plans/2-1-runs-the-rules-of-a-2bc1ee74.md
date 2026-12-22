STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 2.1 runs: the rules of a resume's bounds Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the pure rules for `unlit resume`'s two new bounds (`--max-concurrent`, `--max-limit-wait`) and the two `ResumeRun` fields that carry them, with nothing calling them yet.

**Architecture:** One new application-logic file `resume_settings.py` holds two pure functions (`with_resume_settings` copies a run with the given bounds; `refuse_unbounded_run` refuses a concurrency on a card or story run). `RunFlagsService` gains `resume_bounds`, which checks the two raw values and reads nothing. `ResumeRun` gains two defaulted fields at its end.

**Tech Stack:** Python 3.13, pydantic models (`Run`, `RunConfig`), frozen dataclasses, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/2-1-runs-the-rules-of-a-2bc1ee74.md` (copied in full at the end of this plan, under "Appendix: the spec").

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4` and never a whole folder (`tests/`, `tests/modules`, ...). Run only the three test files below, plus `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests; the card is green on its own.
- `uv run xarch where <path>` before creating a file (already done for the two new files: `application/logic/` in module `runs`, unit tier test).
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only; each touched docstring is updated to the new contract.
- Tests run real code and fake only the edges. No new `Fake*` class. `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited. Nothing under `tests/scenario/` is edited. No workflow digest change. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock.
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- Never loosen the profile, a guard, a gate or an existing test.
- Commit message: `feat(runs): the rules of a resume's concurrency and limit wait`.

The three test files this card may run:

- `tests/modules/runs/application/logic/test_resume_settings.py`
- `tests/modules/runs/application/services/test_run_flags_service.py`
- `tests/modules/runs/contract/test_commands.py`

## Review Focus

1. An infinite `--max-limit-wait` (`float("inf")`): refused like a negative one, text `--max-limit-wait must be 0 or more, got inf`, because a copied config with `inf` would fail to load (`allow_inf_nan=False`). Pinned by the `an infinite wait` row of `test_resume_bounds` (Task 1, Step 1b).
2. A negative `--max-concurrent` (for example `-2`), not only `0`: refused with `--max-concurrent must be at least 1, got -2`. Pinned by the `negative stories` row of `test_resume_bounds`.
3. Only one of the two values given: the other keeps the recorded value (a resume with only `--max-limit-wait` must not reset the concurrency, and the reverse). Pinned by `test_one_value_given_keeps_the_other_recorded_one` (Task 1, Step 1a).
4. A board-started milestone run (`workflow == "milestone"`, `story_id is None`, no `milestone_id` checked) is not refused a concurrency. Pinned by the `a board-started milestone run` row of `test_a_milestone_run_and_no_value_are_not_refused`.
5. Neither value given (`resume_bounds(None, None)`) and a wait of exactly `0.0`: both accepted, so a run recorded with `max_limit_wait_hours: 0.0` keeps working. Pinned by the `none given` and `both fine` rows of `test_resume_bounds`.

---

### Task 1: The rules of a resume's concurrency and limit wait

**Files:**
- Create: `unlit/modules/runs/application/logic/resume_settings.py`
- Create: `tests/modules/runs/application/logic/test_resume_settings.py`
- Modify: `unlit/modules/runs/application/services/run_flags_service.py` (imports at lines 1-16, class docstring at lines 20-22, new method after `resume_flags` which ends at line 50)
- Modify: `tests/modules/runs/application/services/test_run_flags_service.py` (new test after `test_resume_flags_refuse_a_bad_flag`, which ends at line 114)
- Modify: `unlit/modules/runs/contract/commands.py:133-149` (`ResumeRun`)
- Modify: `tests/modules/runs/contract/test_commands.py:106-128` (`RESUME_FIELDS` and `test_the_resume_command_is_frozen_and_compares_by_value`)

**Interfaces:**
- Consumes (existing code):
  - `unlit.modules.runs.domain.models.Run` (pydantic; fields `id`, `workflow`, `repo_dir`, `base_branch`, `branch_prefix`, `status`, `config`, `milestone_id`, ...) and `RunConfig` (`max_concurrent_stories: int`, `max_limit_wait_hours: float`, `story_id: str | None`, ...).
  - `unlit.modules.runs.domain.resume.CARD_WORKFLOW == "task"`.
  - `unlit.modules.runs.domain.errors.RunFlagError(option: str, message: str)`; `.option`, `.message`, `str(e) == message`.
  - Test helpers in `tests/modules/runs/application/services/test_run_flags_service.py`: `wired_over() -> Wired`, `probed(w: Wired) -> list[str]`, `w.flags() -> RunFlagsService`.
- Produces (tasks 2.2 and 2.3 rely on these exact names):
  - `with_resume_settings(run: Run, *, max_concurrent: int | None, max_limit_wait_hours: float | None) -> Run` in `unlit/modules/runs/application/logic/resume_settings.py`.
  - `refuse_unbounded_run(run: Run, max_concurrent: int | None) -> None` in the same file.
  - `RunFlagsService.resume_bounds(self, max_concurrent: int | None, max_limit_wait_hours: float | None) -> None`.
  - `ResumeRun.max_concurrent: int | None = None` and `ResumeRun.max_limit_wait_hours: float | None = None`, the last two fields, in that order.

- [ ] **Step 1a: Write the failing test for the pure rules**

Create `tests/modules/runs/application/logic/test_resume_settings.py` with exactly this content:

```python
from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.resume_settings import refuse_unbounded_run, with_resume_settings
from unlit.modules.runs.domain.errors import RunFlagError
from unlit.modules.runs.domain.models import Run, RunConfig

MILESTONE = Run(
    id="r3",
    workflow="milestone",
    repo_dir=Path("/repo"),
    base_branch="main",
    branch_prefix="m3",
    status="stopped",
    milestone_id="m3",
    config=RunConfig(max_concurrent_stories=3, max_limit_wait_hours=0.0, verify=["uv run pytest"], launcher="bwrap"),
)
BOARD_MILESTONE = MILESTONE.model_copy(update={"id": "r4", "branch_prefix": "sprint9"})
CARD = Run(
    id="r1", workflow="task", repo_dir=Path("/repo"), base_branch="main", branch_prefix="m3", status="stopped",
)
STORY = Run(
    id="r2",
    workflow="milestone",
    repo_dir=Path("/repo"),
    base_branch="main",
    branch_prefix="m3",
    status="stopped",
    milestone_id="m3",
    config=RunConfig(story_id="s1"),
)


def recorded_with(run: Run, **config: object) -> Run:
    return run.model_copy(update={"config": run.config.model_copy(update=config)})


def test_no_value_given_answers_the_run_itself():
    assert with_resume_settings(MILESTONE, max_concurrent=None, max_limit_wait_hours=None) is MILESTONE


def test_the_given_values_replace_the_recorded_ones_and_the_run_is_not_changed():
    answer = with_resume_settings(MILESTONE, max_concurrent=4, max_limit_wait_hours=8.0)

    assert (
        answer.config.max_concurrent_stories,
        answer.config.max_limit_wait_hours,
        MILESTONE.config.max_concurrent_stories,
        MILESTONE.config.max_limit_wait_hours,
        answer,
    ) == (4, 8.0, 3, 0.0, recorded_with(MILESTONE, max_concurrent_stories=4, max_limit_wait_hours=8.0))


@pytest.mark.parametrize("max_concurrent, max_limit_wait_hours, bounds", [
    pytest.param(4, None, (4, 0.0), id="only the concurrency"),
    pytest.param(None, 8.0, (3, 8.0), id="only the wait"),
])
def test_one_value_given_keeps_the_other_recorded_one(max_concurrent, max_limit_wait_hours, bounds):
    answer = with_resume_settings(MILESTONE, max_concurrent=max_concurrent, max_limit_wait_hours=max_limit_wait_hours)

    assert ((answer.config.max_concurrent_stories, answer.config.max_limit_wait_hours), answer.config.verify) == (
        bounds, ["uv run pytest"],
    )


@pytest.mark.parametrize("run, drives", [
    pytest.param(CARD, "one card", id="a card run"),
    pytest.param(STORY, "one story", id="a story run"),
])
def test_a_run_of_one_card_or_story_refuses_a_concurrency(run, drives):
    with pytest.raises(RunFlagError) as caught:
        refuse_unbounded_run(run, 4)

    assert (caught.value.option, caught.value.message) == (
        "'--max-concurrent'", f"applies only to a milestone run; run {run.id} drives {drives}",
    )


@pytest.mark.parametrize("run, max_concurrent", [
    pytest.param(MILESTONE, 4, id="a milestone run"),
    pytest.param(BOARD_MILESTONE, 4, id="a board-started milestone run"),
    pytest.param(CARD, None, id="a card run with no value"),
    pytest.param(STORY, None, id="a story run with no value"),
])
def test_a_milestone_run_and_no_value_are_not_refused(run, max_concurrent):
    assert refuse_unbounded_run(run, max_concurrent) is None
```

- [ ] **Step 1b: Write the failing test for `resume_bounds`**

In `tests/modules/runs/application/services/test_run_flags_service.py`, insert this block right after `test_resume_flags_refuse_a_bad_flag` (after line 114, before the `@pytest.mark.parametrize("when, option", [` of `test_a_flag_refusal_locates_nothing_and_reads_no_profile`), keeping two blank lines around it:

```python
@pytest.mark.parametrize("max_concurrent, max_limit_wait_hours, refusal", [
    pytest.param(0, None, ("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"), id="zero stories"),
    pytest.param(-2, None, ("'--max-concurrent'", "--max-concurrent must be at least 1, got -2"), id="negative stories"),
    pytest.param(None, -1.0, ("'--max-limit-wait'", "--max-limit-wait must be 0 or more, got -1.0"), id="a negative wait"),
    pytest.param(
        None, float("nan"), ("'--max-limit-wait'", "--max-limit-wait must be 0 or more, got nan"),
        id="a wait that is not a number",
    ),
    pytest.param(None, float("inf"), ("'--max-limit-wait'", "--max-limit-wait must be 0 or more, got inf"), id="an infinite wait"),
    pytest.param(0, -1.0, ("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"), id="the concurrency first"),
    pytest.param(4, 0.0, None, id="both fine"),
    pytest.param(None, None, None, id="none given"),
])
def test_resume_bounds(max_concurrent, max_limit_wait_hours, refusal):
    w = wired_over()

    with pytest.raises(RunFlagError) if refusal else contextlib.nullcontext() as caught:
        answer = w.flags().resume_bounds(max_concurrent, max_limit_wait_hours)

    if refusal:
        assert ((caught.value.option, caught.value.message), probed(w)) == (refusal, [])
    else:
        assert (answer, probed(w)) == (None, [])
```

`contextlib` and `RunFlagError` are already imported at the top of this file (lines 1 and 16); add no import.

- [ ] **Step 1c: Write the failing test for the `ResumeRun` fields**

In `tests/modules/runs/contract/test_commands.py`, replace `RESUME_FIELDS` (lines 106-109) with:

```python
RESUME_FIELDS = [
    "run_id", "repo_dir", "verify", "allow_no_verification", "isolation", "harness_timeouts", "verify_from_env",
    "verify_json", "max_concurrent", "max_limit_wait_hours",
]
```

and replace the body of `test_the_resume_command_is_frozen_and_compares_by_value` (keep its name) with:

```python
def test_the_resume_command_is_frozen_and_compares_by_value():
    resume = ResumeRun("r1", Path("."))

    with pytest.raises(dataclasses.FrozenInstanceError):
        resume.run_id = "r2"

    assert [each.name for each in dataclasses.fields(ResumeRun)] == RESUME_FIELDS
    assert [
        (resume.verify, resume.allow_no_verification, resume.isolation, resume.harness_timeouts, resume.verify_from_env,
         resume.verify_json, resume.max_concurrent, resume.max_limit_wait_hours) == ((), False, None, (), False, None,
                                                                                    None, None),
        resume == ResumeRun("r1", Path(".")),
        resume != ResumeRun("r2", Path(".")),
        resume != ResumeRun("r1", Path("."), verify=("x",)),
        resume != ResumeRun("r1", Path("."), allow_no_verification=True),
        resume != ResumeRun("r1", Path("."), isolation="none"),
        resume != ResumeRun("r1", Path("."), harness_timeouts=("600",)),
        resume != ResumeRun("r1", Path("."), verify_from_env=True),
        resume != ResumeRun("r1", Path("."), verify_json="[]"),
        resume != ResumeRun("r1", Path("."), max_concurrent=4),
        resume != ResumeRun("r1", Path("."), max_limit_wait_hours=8.0),
        resume != ResetRun("r1", Path(".")),
    ] == [True] * 12
```

Leave `test_the_verify_json_never_shows_in_the_resume_command_s_repr` unchanged.

- [ ] **Step 2: Run the three files to verify they fail**

Run:
```bash
timeout 600 uv run pytest -q tests/modules/runs/application/logic/test_resume_settings.py tests/modules/runs/application/services/test_run_flags_service.py tests/modules/runs/contract/test_commands.py
```
Expected: FAIL. `test_resume_settings.py` errors at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.resume_settings'`; every `test_resume_bounds` row fails with `AttributeError: 'RunFlagsService' object has no attribute 'resume_bounds'`; `test_the_resume_command_is_frozen_and_compares_by_value` fails on the field-list assertion. Every other test in those files passes.

- [ ] **Step 3a: Write `resume_settings.py`**

Create `unlit/modules/runs/application/logic/resume_settings.py` with exactly this content:

```python
from unlit.modules.runs.domain.errors import RunFlagError
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import CARD_WORKFLOW


def with_resume_settings(run: Run, *, max_concurrent: int | None, max_limit_wait_hours: float | None) -> Run:
    """The run a resume of `run` runs with under its bounds: `run` itself when neither value is given, else a copy of
    `run` whose config's `max_concurrent_stories` is `max_concurrent` and whose `max_limit_wait_hours` is
    `max_limit_wait_hours`, a value given as `None` keeping the recorded one. Every other field of the run and its
    config is kept, and `run` is not changed. Checks no bound and no workflow (`resume_bounds` and
    `refuse_unbounded_run` do, before)."""
    if max_concurrent is None and max_limit_wait_hours is None:
        return run
    update: dict[str, int | float] = {}
    if max_concurrent is not None:
        update["max_concurrent_stories"] = max_concurrent
    if max_limit_wait_hours is not None:
        update["max_limit_wait_hours"] = max_limit_wait_hours
    return run.model_copy(update={"config": run.config.model_copy(update=update)})


def refuse_unbounded_run(run: Run, max_concurrent: int | None) -> None:
    """Raise `RunFlagError` with the option `'--max-concurrent'` when a concurrency is given for a run that drives one
    story (its config's `story_id` set: `applies only to a milestone run; run <id> drives one story`) or one card (its
    workflow `task`: `... drives one card`), the story checked first. Return when `max_concurrent` is `None`, whatever
    the run, and for a milestone run, one a board run started included."""
    if max_concurrent is None:
        return
    if run.config.story_id is not None:
        raise RunFlagError("'--max-concurrent'", f"applies only to a milestone run; run {run.id} drives one story")
    if run.workflow == CARD_WORKFLOW:
        raise RunFlagError("'--max-concurrent'", f"applies only to a milestone run; run {run.id} drives one card")
```

- [ ] **Step 3b: Add `resume_bounds` to `RunFlagsService`**

In `unlit/modules/runs/application/services/run_flags_service.py`:

1. Add `import math` as the first line of the file, followed by a blank line, above `from collections.abc import Sequence` (ruff's `I` rule wants the stdlib `import math` before `from collections.abc import ...` in the same block; if `uv run ruff check` reorders differently, run `uv run ruff check --fix` on this file and keep its order).

2. Replace the class docstring (lines 20-22):

```python
    """Checks the flags `run` and `resume` are given before any run is touched, and settles what a new run starts
    with from `run`'s: its settings, the launcher its isolation gives and the branch it starts from. Construction does
    nothing."""
```

with:

```python
    """Checks the flags `run` and `resume` are given before any run is touched, a resume's bounds included, and
    settles what a new run starts with from `run`'s: its settings, the launcher its isolation gives and the branch it
    starts from. Construction does nothing."""
```

3. Insert this method right after `resume_flags` (after its `return commands, (default, per_phase)` line) and before `def settle`:

```python
    def resume_bounds(self, max_concurrent: int | None, max_limit_wait_hours: float | None) -> None:
        """Check a resume's `--max-concurrent` and `--max-limit-wait` values before anything is read. In this order,
        the first refusal winning: a `max_concurrent` below 1 raises `RunFlagError` with the option
        `'--max-concurrent'` and the text `--max-concurrent must be at least 1, got <n>`; a `max_limit_wait_hours`
        below 0, NaN or infinite raises `RunFlagError` with the option `'--max-limit-wait'` and the text
        `--max-limit-wait must be 0 or more, got <hours>`. `None` is not given and is never refused. Reads no record
        and no profile and runs no probe."""
        if max_concurrent is not None and max_concurrent < 1:
            raise RunFlagError("'--max-concurrent'", f"--max-concurrent must be at least 1, got {max_concurrent}")
        if max_limit_wait_hours is not None and not (0 <= max_limit_wait_hours < math.inf):
            raise RunFlagError(
                "'--max-limit-wait'", f"--max-limit-wait must be 0 or more, got {max_limit_wait_hours}",
            )
```

`RunFlagError` is already imported in this file (line 14).

- [ ] **Step 3c: Add the two fields to `ResumeRun`**

In `unlit/modules/runs/contract/commands.py`, replace the `ResumeRun` class (lines 133-149) with:

```python
@dataclass(frozen=True)
class ResumeRun:
    """Continue the run `run_id` of the repository `repo_dir` (as typed) from its checkpoints, with its recorded
    settings: a non-empty `verify` replaces the recorded suite; `allow_no_verification` adds the opt-out;
    `isolation="none"` runs the rest direct. `harness_timeouts` are the `--harness-timeout` values as typed (each
    `SECONDS` or `PHASE=SECONDS`); when any is given they replace both recorded timeouts. With `verify_from_env` the
    suite is the JSON list `verify_json` holds and `verify` must be empty. `verify_json` is not in the command's
    `repr`. `max_concurrent` replaces the recorded concurrency, for a milestone run only; `max_limit_wait_hours`
    replaces the recorded limit wait; `None` for either means not given."""

    run_id: str
    repo_dir: Path
    verify: tuple[str, ...] = ()
    allow_no_verification: bool = False
    isolation: Literal["none"] | None = None
    harness_timeouts: tuple[str, ...] = ()
    verify_from_env: bool = False
    verify_json: str | None = field(default=None, repr=False)
    max_concurrent: int | None = None
    max_limit_wait_hours: float | None = None
```

- [ ] **Step 4: Run the three files to verify they pass**

Run:
```bash
timeout 600 uv run pytest -q tests/modules/runs/application/logic/test_resume_settings.py tests/modules/runs/application/services/test_run_flags_service.py tests/modules/runs/contract/test_commands.py
```
Expected: PASS, no failures, no errors.

- [ ] **Step 5: Run ruff and xarch**

Run:
```bash
uv run ruff check
uv run xarch check --strict
```
Expected: both clean. If either reports a violation, fix the code by its `fix:` line (never the profile, a guard or a test), then rerun Step 4 and Step 5. Do not run the whole suite.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/resume_settings.py \
        tests/modules/runs/application/logic/test_resume_settings.py \
        unlit/modules/runs/application/services/run_flags_service.py \
        tests/modules/runs/application/services/test_run_flags_service.py \
        unlit/modules/runs/contract/commands.py \
        tests/modules/runs/contract/test_commands.py
git commit -m "feat(runs): the rules of a resume's concurrency and limit wait"
```

---

## Self-review against the spec

- 4.1 `with_resume_settings`: Step 3a; pinned by `test_no_value_given_answers_the_run_itself`, `test_the_given_values_replace_the_recorded_ones_and_the_run_is_not_changed`, `test_one_value_given_keeps_the_other_recorded_one`.
- 4.2 `refuse_unbounded_run`: Step 3a; story checked before workflow; pinned by `test_a_run_of_one_card_or_story_refuses_a_concurrency` and `test_a_milestone_run_and_no_value_are_not_refused`.
- 4.3 `resume_bounds` and the class docstring: Step 3b; every row of section 5's table for it is a row of `test_resume_bounds`, each also asserting `probed(w) == []`.
- 4.4 `ResumeRun`: Step 3c; docstring says `None` means not given; `RESUME_FIELDS`, defaults, two inequality rows and `[True] * 12` per section 6.
- Section 6 test names and ids kept as written; added rows (`negative stories`, `an infinite wait`, `the concurrency first`, `none given`, `a board-started milestone run`) and the one added test pin the Review Focus lines. No test renamed or removed.
- Section 7 out of scope: nothing calls the new rules; no CLI option; no `RunConfig` or `SCHEMA_VERSION` change.

---

## Appendix: the spec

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
<!-- task-pipeline: validated -->
