# 06.2.4 runs: the run command hands its checker to the preflights

Card `fe8db0cf-223c-48e3-a155-ffb294b28fb7`, subtask of story S2 (`ed6f3b7a`), blocked by 06.2.3 (present in this
checkout: `RunConfig.check` in `unlit/modules/runs/domain/models.py`; the card, story and milestone preflights take
`checks: CheckConfig | None = None` and write it into the recorded `RunConfig`; `RecordedSettings.check` in
`unlit/modules/runs/domain/settings.py`).

Parent spec: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (called "M06"
below). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part "06.2.3"
(lines 208-226); card 06.2.3 took its `RunConfig` and preflight lines, this card takes the rest: the `StartRun`,
controller, service and command lines.

## 1. What this card delivers

The checker a new run settles on (`RunSettled.settings.check`) travels from `unlit run` down to the preflight that
records the run, so the recorded run row's `config.check` is that checker; every place that carries
`max_limit_wait_hours` from the command to a preflight carries `checks` beside it.

- `StartRun` gains `checks: CheckConfig | None = None`.
- The controller hands `cmd.checks` as `checks` to whichever run service or detach service starts the run.
- The card, story, milestone and board run services and the detach run and detach board services each take
  `checks: CheckConfig | None = None` and hand it on, until it reaches a preflight's `checks` argument.
- `unlit run` builds its `StartRun` with `checks=settled.settings.check`.

Nothing reads `RunConfig.check` after this card, and with no checker configured nothing observable changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| "`StartRun.checks: CheckConfig \| None = None`, passed by `unlit run` from the settled settings, carried by `_arguments` to every run service and written by the three preflights into `RunConfig.check`" | M06 §7.2, third point (lines 276-277) |
| A new run takes the profile's checker; a resume keeps the run's recorded one and reads no profile | M06 §7.2, second point (lines 274-275) |
| A `RunConfig` whose `check` is `None` dumps with no `check` key; this keeps the `run_upsert` event and the stored row of a run with no checker identical to today's | M06 §7.2, fourth point (lines 278-280) |
| There is no flag of `run` or `resume` for the checker | M06 §7.1 (line 268); §12 question 5; §13 (line 403) |
| A run with no checker configured behaves exactly as today: same phases, digests, events, stored run row, binding table | M06 §1 (lines 30-31) |
| No checker, no difference: "a `RunConfig` dump has no new key; no event is added" | M06 §9, first point (lines 320-322) |
| The envelope, exit codes, event line and its ten kinds are untouched | M06 §9, second point (line 323) |
| The recordings stay as they are; nothing under `tests/scenario/` is edited; no replay expectation is added | M06 §9, third point (line 325) |
| The tests this milestone turns are exact pins of a table that grows; any other red test means something is wrong | M06 §9, fourth point (lines 326-331) |
| `runs` tests: "each run service hands `checks` to its preflight" | M06 §10, `tests/modules/runs/` row (line 347) |
| The engine names no checker: no `xarch` under `unlit/` | M06 §1 (lines 27-28) |

## 3. Observable behavior

### 3.1 `StartRun.checks` (`unlit/modules/runs/contract/commands.py`)

- `StartRun` gains one field, last (after `max_limit_wait_hours`): `checks: CheckConfig | None = None`. `CheckConfig`
  is imported from `unlit.modules.runs.domain.published`, as `IsolationRequest` and `Launcher` are.
- `StartRun(target, root, base_branch).checks is None`.
- The docstring names it: `checks` is the checker the run records, or `None` for none; and `checks` joins the list of
  run-only values a dry run does not read.
- `SettleRun` and `ResumeRun` are unchanged.

### 3.2 The controller (`unlit/modules/runs/application/controller.py`)

- `_arguments(cmd)` holds `"checks": cmd.checks`, so both `_started` (foreground) and `_detach` hand it to the service
  of the target's kind: card, story, milestone, board; detached card, story, milestone, board.
- `_previewed` (dry run) does not read it: a dry run's preview with a `checks` given equals one without, and records
  nothing.
- `resume` is unchanged: a resume keeps the run row's own `check` (06.2.3 made the milestone preflight and
  `resumed_run` keep it).

### 3.3 The run services (`unlit/modules/runs/application/services/`)

Each method below gains a keyword-only parameter `checks: CheckConfig | None = None`, placed right after
`max_limit_wait_hours`, and hands it on unchanged. Omitted, it is `None`, which is what each preflight records today.

| Service, method | Hands `checks` to |
|---|---|
| `CardRunService.run` (`card_run_service.py`) | `CardPreflightService.preflight(checks=...)` |
| `StoryRunService.run` (`story_run_service.py`) | `StoryPreflightService.preflight(checks=...)` |
| `MilestoneRunService.run` and `MilestoneRunService.run_async` (`milestone_run_service.py`) | `MilestonePreflightService.preflight(checks=...)` (in `run_async` through the same `partial` that carries `max_limit_wait_hours`) |
| `BoardRunService.run` (`board_run_service.py`) | `BoardRunService.engine(checks=...)` |
| `BoardRunService.engine` | every milestone, through the `given` mapping, so each `run_async` call gets `checks` |
| `DetachRunService.card`, `.story`, `.milestone` (`detach_run_service.py`) | the matching preflight, in the parent, before the child is detached |
| `DetachBoardService.run` (`detach_board_service.py`) | `BoardRunService.engine(checks=...)` in the child's body |

- **Fresh run.** The recorded run's `config.check` equals the `checks` the start was given, for each target kind,
  foreground or detached; a board run records it in every milestone's run.
- **No checker.** With `checks` omitted or `None`, the recorded config's `check` is `None` and its dump
  (`model_dump()`, `model_dump(mode="json")`) has no `check` key.
- **Refusals.** Every refusal, its order and its text are unchanged; `checks` is never validated beyond its type and
  never read before a preflight.
- **Docstrings.** Each touched docstring that lists what is recorded or handed on names the checker (e.g. the story
  service's "...harness timeouts and limit wait" gains "and checker"); "run arguments" in the board services covers
  `checks` with no change of wording needed beyond that.
- `BoardPreflightService`, `run_flags_service.py`, `application/logic/new_run_settings.py`,
  `application/logic/resumed_run_settings.py`, the resume services and the detached child engines (which take only
  `commands` and `allow_no_verification`) are unchanged.

### 3.4 `unlit run` (`unlit/cli/commands/run.py`)

- The `StartRun` built for a settled run carries `checks=settled.settings.check`, beside
  `max_limit_wait_hours=settled.settings.max_limit_wait_hours`, for every target, with or without `--detach` or
  `--dry-run`.
- No option is added, no help text changes, no output changes.

### 3.5 No checker, no difference

This repository's `unlit.toml` has no `[check]` table (M06 §12 question 2), so `settled.settings.check` is `None`
for every run here: the stored row, the `run_upsert` event, `unlit status`, `unlit logs`, every envelope and every
replay are byte for byte what they are today.

## 4. Where the card, the plan and the code differ

- **The plan's part "06.2.3" names both cards' work**; M06 does not split it. This spec follows the card: 06.2.3 took
  `RunConfig` and the preflights, this card the rest.
- **The card asks for a test row of "a detached run".** The existing pin `test_the_limit_wait_reaches_a_detached_run_s_record`
  in `tests/modules/runs/application/test_run.py` covers a detached card, story and milestone; this card follows it.
  A detached board is covered through `DetachBoardService` (§5, test 8), as its limit wait is today.
- **Two existing tests turn red that M06 §9 does not list**, both exact pins of a table that grows by this card's one
  field or key, the category §9 describes:
  - `tests/modules/runs/contract/test_commands.py::test_start_run_defaults_and_field_order`: `FIELDS` is the exact
    ordered field list of `StartRun`. It gains `"checks"` last, and the defaults tuple gains `first.checks` / `None`.
  - `tests/modules/runs/application/services/test_board_run_service.py::test_every_run_argument_reaches_each_milestone`
    compares the exact keyword arguments each milestone receives. The `run_board(...)` call and `common` both gain
    `checks=CHECK` / `"checks": CHECK`.
  Each is extended, never weakened; the report names both. Any other red test stops the work.
- Helpers that build a service with every argument (`EVERY_ARGUMENT` in `test_detach_run_service.py` and
  `test_detach_board_service.py`) grow by `"checks": CHECK`, as the card says; the tests that use them then also prove
  the checker reaches the record.

## 5. Tests (written first; each fails for the right reason, then passes)

`CHECK` is a `CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])` built in each test
file (the convention of `test_card_preflight_service.py`); no `xarch` in any value. `tests/cli/commands/test_run.py` and
`tests/modules/runs/contract/test_commands.py` import `CheckConfig` from `unlit.modules.runs.contract` (the CLI tier may
not import `domain/`). Tests reach no private name,
assert nothing on the wall clock, skip nothing. Tiers are as `uv run xarch where` gives them.

| # | File | Tier | Why that tier | Test |
|---|---|---|---|---|
| 1 | `tests/modules/runs/application/test_run.py` | integration | driven through the real controller over fakes; it proves the whole path from `StartRun` to the record | `test_the_checker_reaches_the_recorded_run`, one row per target (card, story, milestone, board, as `test_the_limit_wait_reaches_the_recorded_run`): `controller(rig).run(start(target, checks=CHECK))`, then `rig.runs()[0].config.check == CHECK`. Fails before the code (`StartRun` has no `checks`). |
| 2 | same | integration | same | `test_the_checker_reaches_a_detached_run_s_record`: card, story, milestone with `detach=True`, the same assertion. |
| 3 | same | integration | same | `test_a_run_without_a_checker_records_no_check_key`: the same four targets started with no `checks`; `"check" not in rig.runs()[0].config.model_dump(mode="json")` and `rig.runs()[0].config.check is None`. Passes before and after: the pin of M06 §9. |
| 4 | same | integration | same | `RUN_ONLY` of `test_a_dry_run_reads_no_run_only_value` gains `"checks": CHECK`: a dry run with a checker previews what one without previews. |
| 5 | `tests/cli/commands/test_run.py` | rendering | the command is driven against a fake controller; what it proves is the `StartRun` it sends | `FULL`'s `RecordedSettings` gains `check=CHECK` and the `every-settled-value` row's expected `StartRun` gains `checks=CHECK` in `test_the_settled_values_reach_run`; plus a row `checker-with-detach` (`[*CARD_ARGS, "--detach"]`, settled with `check=CHECK`, sent `StartRun(..., detach=True, checks=CHECK)`). The rows with `SETTLED` keep `checks` `None`. Fails before the code (the command sends no checker). |
| 6 | `tests/modules/runs/contract/test_commands.py` | integration | the folder's tier | `test_start_run_defaults_and_field_order` extended as §4 says. |
| 7 | `tests/modules/runs/application/services/test_card_run_service.py`, `test_story_run_service.py`, `test_milestone_run_service.py` | integration | a service over fakes, the folder's tier; M06 §10 "each run service hands `checks` to its preflight" | a `checker` row in each existing parametrized table beside its `max-limit-wait` row: card `({"checks": CHECK}, RunConfig(check=CHECK))`; story `({"checks": CHECK}, RunConfig(max_concurrent_stories=1, story_id=A, check=CHECK))`; milestone `({"checks": CHECK}, {"check": CHECK.model_dump()}, ((), False))`. |
| 8 | `tests/modules/runs/application/services/test_detach_run_service.py`, `test_detach_board_service.py` | integration | same | `EVERY_ARGUMENT` gains `"checks": CHECK` in both. In the run file, `test_every_run_argument_reaches_the_card_preflight` also asserts `recorded.config.check == CHECK`, and `test_a_detached_run_records_its_checker_in_the_parent` (card, story, milestone) mirrors the limit-wait test. In the board file the existing exact-kwargs test then proves each milestone receives `checks`. |
| 9 | `tests/modules/runs/application/services/test_board_run_service.py` | integration | same | `test_every_run_argument_reaches_each_milestone` extended as §4 says. |

After the gates, run `uv run pytest tests/scenario/test_replay_runs.py -q -k "one_card_run or wiring_card_run"` and
report what it printed; it must stay green with no edit under `tests/scenario/`. A replay that differs because of this
card stops the work: M06 §9 expects none.

## 6. Error paths

- A `CheckConfig` that breaks its own rules cannot be built, so it never reaches `StartRun`.
- No service, controller path or command gains a refusal; every existing refusal keeps its order and text.
- A run whose preflight refuses records nothing, with or without `checks`, as today.

## 7. Out of scope

- Anything that reads `RunConfig.check`: the walker, the digests by cap, the check after Integrate (story S3).
- `resume` and `ResumeRun`: a resume keeps the run row's own value (06.2.3).
- A `--check` flag, a help text change, a `[check]` table in this repository's `unlit.toml`.
- `RunConfig`, the preflights (06.2.3); the profile and `RecordedSettings` (06.2.1, 06.2.2).
- Any change under `unlit/bootstrap/`, `unlit/modules/runstore/`, `unlit/modules/workflow/`, `tests/scenario/`.
- `docs/project/engine-deviations.md`: no deviation (with `checks=None` nothing differs).

## 8. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. No `#` comments; docstrings state
the contract only; `xarch` written nowhere under `unlit/`. No new file, so no placement question.

---

# 06.2.4 runs: the run command hands its checker to the preflights — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit run` hands the settled checker (`settled.settings.check`) through `StartRun.checks`, the controller and
every run / detach service down to the card, story and milestone preflights, so the recorded run's `config.check` is
that checker.

**Architecture:** One new keyword (`checks: CheckConfig | None = None`) is threaded beside `max_limit_wait_hours` at every
hop: `StartRun` → `_arguments` → `CardRunService.run`, `StoryRunService.run`, `MilestoneRunService.run`/`run_async`,
`BoardRunService.run`/`engine` (through `given`), `DetachRunService.card`/`story`/`milestone`, `DetachBoardService.run`
→ the preflights' existing `checks` argument (added by 06.2.3). Nothing reads it yet.

**Tech Stack:** Python 3.13, pydantic, typer, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/06-2-4-runs-the-run-fe8db0cf.md` (prepended above).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green after every task.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted).
- Docstrings state the contract only.
- `xarch` written nowhere under `unlit/`; no `xarch` in any test value.
- Nothing under `tests/scenario/` is edited; no replay expectation is added.
- No new flag of `run` or `resume`; no help text or output change.
- `CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])`, built in each test file.
- `tests/cli/commands/test_run.py` and `tests/modules/runs/application/test_run.py` import `CheckConfig` from
  `unlit.modules.runs.contract`; the service tests import it from `unlit.modules.runs.domain.models`.
- Every new keyword is `checks: CheckConfig | None = None`, placed right after `max_limit_wait_hours`.
- Existing tests are only extended, never weakened; the only expected red pins are
  `test_start_run_defaults_and_field_order` and `test_every_run_argument_reaches_each_milestone`. Any other red test
  stops the work.
- Line length 140 (`ruff.toml`). Imports sorted (ruff `I`).
- Never `pkill`/`killall`; bound long runs with `timeout`.
- Each commit made by hand carries the `Plan-Hash` trailer of this card's plan commit (see the last commit on the
  branch, e.g. `git log -1 --format=%B`, for the trailer to copy), plus `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. A run with no checker: the recorded `RunConfig` dump has no `check` key — pinned by Task 5's
   `test_a_run_without_a_checker_records_no_check_key` for all four targets.
2. A dry run with a checker previews exactly what one without does and records nothing — pinned by Task 5's `RUN_ONLY`
   row.
3. A board run records the checker in every milestone's run, not just the first — pinned by Task 3's extra
   `rig.runs()` assertion.
4. A detached run records the checker in the parent before the child is detached — pinned by Task 4's
   `test_a_detached_run_records_its_checker_in_the_parent`.
5. `unlit run --detach` with a profile checker sends it — pinned by Task 6's `checker-with-detach` row.

---

### Task 1: `StartRun.checks`

**Files:**
- Modify: `unlit/modules/runs/contract/commands.py` (import line 6; `StartRun` docstring and fields, lines 47-76)
- Test: `tests/modules/runs/contract/test_commands.py:21-32`

**Interfaces:**
- Consumes: `CheckConfig` from `unlit.modules.runs.domain.published` (already exported there).
- Produces: `StartRun.checks: CheckConfig | None = None`, the last field.

- [ ] **Step 1: Extend the failing pin**

In `tests/modules/runs/contract/test_commands.py` replace lines 21-32 with:

```python
FIELDS = ["target", "root", "base_branch", "commands", "allow_no_verification", "launcher", "isolation_warning",
          "harness_timeout", "harness_timeouts", "detach", "dry_run", "max_limit_wait_hours", "checks"]


def test_start_run_defaults_and_field_order():
    first, second = StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main"), StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main")

    assert [each.name for each in dataclasses.fields(StartRun)] == FIELDS
    assert (first.commands, first.allow_no_verification, first.launcher, first.isolation_warning, first.harness_timeout,
            first.harness_timeouts, first.detach, first.dry_run, first.max_limit_wait_hours, first.checks) == (
        (), False, None, None, None, {}, False, False, 0.0, None,
    )
    assert first.harness_timeouts is not second.harness_timeouts
```

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 300 uv run pytest tests/modules/runs/contract/test_commands.py -q`
Expected: FAIL in `test_start_run_defaults_and_field_order` (field list lacks `checks`).

- [ ] **Step 3: Add the field**

In `unlit/modules/runs/contract/commands.py` change line 6 to:

```python
from unlit.modules.runs.domain.published import CheckConfig, IsolationRequest, Launcher
```

Replace the `StartRun` class (docstring and fields) with:

```python
@dataclass(frozen=True)
class StartRun:
    """Start one fresh run of the target's kind in the repository at `root`, an absolute path, from `base_branch`.

    Every value is already resolved: nothing is read from a profile and no default is derived. `commands` is the
    verification suite and `allow_no_verification` lets an empty suite pass; `launcher` contains each agent (`direct`
    when `None`), `isolation_warning` says why it is weaker than asked, or is `None`; `harness_timeout` is the default
    attempt timeout in seconds, or `None`, and `harness_timeouts` its overrides per phase name;
    `max_limit_wait_hours` is the longest wait for a usage-limit reset, in hours, that the run records, and 0 never
    waits; `checks` is the checker the run records, or `None` for none. With `detach`, a fresh run's engine runs in a
    detached child and the start answers at once. With `dry_run`, nothing runs and nothing is written: the answer is a
    preview of the target's run, and every run-only value (`commands`, `allow_no_verification`, `launcher`,
    `isolation_warning`, `harness_timeout`, `harness_timeouts`, `max_limit_wait_hours`, `checks`) is not read.
    """

    target: RunCard | RunStory | RunMilestone | RunBoard
    root: Path
    base_branch: str
    commands: tuple[str, ...] = ()
    allow_no_verification: bool = False
    launcher: Launcher | None = None
    isolation_warning: str | None = None
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] = field(default_factory=dict)
    detach: bool = False
    dry_run: bool = False
    max_limit_wait_hours: float = 0.0
    checks: CheckConfig | None = None
```

- [ ] **Step 4: Run it to see it pass**

Run: `timeout 300 uv run pytest tests/modules/runs/contract/test_commands.py -q && uv run ruff check && uv run xarch check --strict`
Expected: PASS, both checks clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/contract/commands.py tests/modules/runs/contract/test_commands.py
git commit -m "runs: StartRun carries the run's checker

Plan-Hash: <copy from the branch's plan commit>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: the card, story and milestone run services hand `checks` to their preflights

**Files:**
- Modify: `unlit/modules/runs/application/services/card_run_service.py:15,41-84`
- Modify: `unlit/modules/runs/application/services/story_run_service.py:7,18-34,35-53`
- Modify: `unlit/modules/runs/application/services/milestone_run_service.py:12,24-70,72-120`
- Test: `tests/modules/runs/application/services/test_card_run_service.py:43,~259-269`
- Test: `tests/modules/runs/application/services/test_story_run_service.py:25,~137-152`
- Test: `tests/modules/runs/application/services/test_milestone_run_service.py:39-40,~154-166`

**Interfaces:**
- Consumes: `CardPreflightService.preflight(..., checks=)`, `StoryPreflightService.preflight(..., checks=)`,
  `MilestonePreflightService.preflight(..., checks=)` (from 06.2.3).
- Produces: `CardRunService.run(..., max_limit_wait_hours: float = 0.0, checks: CheckConfig | None = None)`,
  `StoryRunService.run(..., checks=...)`, `MilestoneRunService.run(..., max_limit_wait_hours, checks, harness_override)`
  and `MilestoneRunService.run_async(..., max_limit_wait_hours, checks, harness_override, slots)`.

- [ ] **Step 1: Write the failing rows**

`tests/modules/runs/application/services/test_card_run_service.py`: change line 43 to

```python
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, StoryRun, SubtaskRun
```

add below `FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"` (line 55):

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

and in the `@pytest.mark.parametrize("overrides, config", [...])` table of
`test_the_driver_is_built_once_from_the_recorded_started_run`, after the `max-limit-wait` row add:

```python
    pytest.param({"checks": CHECK}, RunConfig(check=CHECK), id="checker"),
```

`tests/modules/runs/application/services/test_story_run_service.py`: change line 25 to

```python
from unlit.modules.runs.domain.models import CheckConfig, RunConfig
```

add below `FALLBACK_WARNING = ...` (line 28):

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

and in the table of `test_the_supervisor_is_built_once_from_the_recorded_started_run_row`, after the `max-limit-wait` row
add:

```python
    pytest.param({"checks": CHECK}, RunConfig(max_concurrent_stories=1, story_id=A, check=CHECK), id="checker"),
```

`tests/modules/runs/application/services/test_milestone_run_service.py`: between line 39
(`from unlit.modules.runs.domain.errors import BoardLockError`) and line 40 (`from unlit.modules.runs.domain.steps import ...`)
insert

```python
from unlit.modules.runs.domain.models import CheckConfig
```

add below `C, C1 = a_plan_id(3), a_plan_id(31)` (line 42 before the insert):

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

and in the table of `test_every_run_input_reaches_the_recorded_run`, after the `max-limit-wait-omitted` row add:

```python
    pytest.param({"checks": CHECK}, {"check": CHECK.model_dump()}, ((), False), id="checker"),
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_card_run_service.py tests/modules/runs/application/services/test_story_run_service.py tests/modules/runs/application/services/test_milestone_run_service.py -q -k checker`
Expected: 3 FAIL with `TypeError: ... got an unexpected keyword argument 'checks'`.

- [ ] **Step 3: Thread `checks` through the three services**

`card_run_service.py`: line 15 becomes

```python
from unlit.modules.runs.domain.models import CheckConfig, Launcher, Run
```

In `CardRunService.run` add the parameter after `max_limit_wait_hours: float = 0.0,`:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
    ) -> dict[str, Any]:
```

and in the `self._preflight.preflight(...)` call, after `max_limit_wait_hours=max_limit_wait_hours,`:

```python
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
        )
```

`story_run_service.py`: line 7 becomes

```python
from unlit.modules.runs.domain.models import CheckConfig, Launcher
```

In `StoryRunService.run` add `checks: CheckConfig | None = None,` after `max_limit_wait_hours: float = 0.0,`, add
`checks=checks,` after `max_limit_wait_hours=max_limit_wait_hours,` in the preflight call, and in the docstring replace

```
    `milestone` run of the story's milestone, one lane at a time, its `story_id` the story, recorded with the given
    suite, opt-out, launcher, warning, harness timeouts and limit wait; the engine's refusals and exceptions propagate
```

with

```
    `milestone` run of the story's milestone, one lane at a time, its `story_id` the story, recorded with the given
    suite, opt-out, launcher, warning, harness timeouts, limit wait and checker; the engine's refusals and exceptions
    propagate
```

then re-wrap the docstring's remaining lines of that paragraph so no line passes 120 characters of text, keeping the
wording exactly: the paragraph reads in full

```python
        """Run every remaining subtask of the story `story` of the repository at `root`, and answer the report.

        The story preflight's refusals propagate unchanged, nothing held, recorded, built or driven. The run is a
        `milestone` run of the story's milestone, one lane at a time, its `story_id` the story, recorded with the given
        suite, opt-out, launcher, warning, harness timeouts, limit wait and checker; the engine's refusals and
        exceptions propagate unchanged. A clean run is recorded `done` and reports `done_payload`'s shape with no
        `integrated` key; a story with nothing left to run reports the same with no level and nothing driven. A pause,
        a cancel and an escalation report as a milestone run's do.
        """
```

`milestone_run_service.py`: line 12 becomes

```python
from unlit.modules.runs.domain.models import CheckConfig, Launcher
```

In both `run` and `run_async` signatures insert after `max_limit_wait_hours: float = 0.0,`:

```python
        checks: CheckConfig | None = None,
```

In `run`'s `self.run_async(...)` call insert after `max_limit_wait_hours=max_limit_wait_hours,`:

```python
            checks=checks,
```

In `run_async`'s `partial(self._preflight.preflight, ...)` insert after `max_limit_wait_hours=max_limit_wait_hours,`:

```python
            checks=checks,
```

(`run_async`'s docstring already says every argument but `slots` reaches the preflight unchanged.)

- [ ] **Step 4: Run them to see them pass**

Run: `timeout 600 uv run pytest tests/modules/runs/application/services/test_card_run_service.py tests/modules/runs/application/services/test_story_run_service.py tests/modules/runs/application/services/test_milestone_run_service.py -q && uv run ruff check && uv run xarch check --strict`
Expected: all PASS, both checks clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/card_run_service.py unlit/modules/runs/application/services/story_run_service.py unlit/modules/runs/application/services/milestone_run_service.py tests/modules/runs/application/services/test_card_run_service.py tests/modules/runs/application/services/test_story_run_service.py tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "runs: the card, story and milestone run services hand the checker to their preflights

Plan-Hash: <copy from the branch's plan commit>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: the board run service and the detached board hand `checks` to every milestone

**Files:**
- Modify: `unlit/modules/runs/application/services/board_run_service.py:7,155-232`
- Modify: `unlit/modules/runs/application/services/detach_board_service.py:12,218-264`
- Test: `tests/modules/runs/application/services/test_board_run_service.py:13-16,122-146`
- Test: `tests/modules/runs/application/services/test_detach_board_service.py:16-22,32-40`

**Interfaces:**
- Consumes: `MilestoneRunService.run_async(..., checks=...)` (Task 2).
- Produces: `BoardRunService.run(..., max_limit_wait_hours, checks)`, `BoardRunService.engine(pre, ..., max_limit_wait_hours, checks)`
  whose `given` mapping holds `"checks"`; `DetachBoardService.run(..., max_limit_wait_hours, checks)`.

- [ ] **Step 1: Extend the failing pins**

`tests/modules/runs/application/services/test_board_run_service.py`: after line 14
(`from unlit.modules.runs.domain.errors import ClaimedError`) insert

```python
from unlit.modules.runs.domain.models import CheckConfig
```

add below `ESCALATED = SubtaskDrive(...)` (line 22):

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

and replace `test_every_run_argument_reaches_each_milestone` with:

```python
def test_every_run_argument_reaches_each_milestone():
    rig = a_board((901, ()), (902, (901,)))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    payload = run_board(
        rig, milestones, max_concurrent=3, commands=["uv run pytest"], allow_no_verification=True, launcher="bwrap",
        isolation_warning="bwrap is old", harness_timeout=600.0, harness_timeouts={"review": 900.0},
        max_limit_wait_hours=6.0, checks=CHECK,
    )

    common = {
        "root": ROOT, "commands": ["uv run pytest"], "allow_no_verification": True, "launcher": "bwrap",
        "isolation_warning": "bwrap is old", "max_concurrent": 3, "harness_timeout": 600.0,
        "harness_timeouts": {"review": 900.0}, "max_limit_wait_hours": 6.0, "checks": CHECK,
    }
    called = {milestone: {key: value for key, value in given.items() if key != "slots"}
              for milestone, given in milestones.calls.items()}
    assert (statuses(payload), called) == (
        [(M1, "done"), (M2, "done")],
        {
            M1: {**common, "base_branch": "main", "branch_prefix": board_prefix(901)},
            M2: {**common, "base_branch": f"{board_prefix(901)}-integrate", "branch_prefix": board_prefix(902)},
        },
    )
    assert [(run.config.launcher, run.config.isolation_warning) for run in rig.runs()] == [("bwrap", "bwrap is old")] * 4
    assert [run.config.check for run in rig.runs()] == [CHECK] * 4
```

`tests/modules/runs/application/services/test_detach_board_service.py`: after the
`from unlit.modules.runs.domain.errors import (...)` block (ends line 22) insert

```python
from unlit.modules.runs.domain.models import CheckConfig
```

add above `EVERY_ARGUMENT`:

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

and replace `EVERY_ARGUMENT` with:

```python
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "bwrap is old",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 6.0,
    "checks": CHECK,
}
```

(`test_the_board_child_forwards_every_run_argument_to_each_milestone` then proves each milestone receives `checks`.)

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 600 uv run pytest tests/modules/runs/application/services/test_board_run_service.py::test_every_run_argument_reaches_each_milestone tests/modules/runs/application/services/test_detach_board_service.py::test_the_board_child_forwards_every_run_argument_to_each_milestone -q`
Expected: 2 FAIL with `TypeError: ... unexpected keyword argument 'checks'`.

- [ ] **Step 3: Thread `checks` through both board services**

`board_run_service.py`: line 7 (`from unlit.modules.runs.domain.models import Launcher`) becomes

```python
from unlit.modules.runs.domain.models import CheckConfig, Launcher
```

In `run`'s signature and in `engine`'s signature add after `max_limit_wait_hours: float = 0.0,`:

```python
        checks: CheckConfig | None = None,
```

In `run`'s `self.engine(...)` call add after `max_limit_wait_hours=max_limit_wait_hours,`:

```python
            checks=checks,
```

In `engine`, the `given` mapping becomes:

```python
        given: dict[str, Any] = {
            "commands": commands,
            "allow_no_verification": allow_no_verification,
            "launcher": launcher,
            "isolation_warning": isolation_warning,
            "max_concurrent": pre.max_concurrent,
            "harness_timeout": harness_timeout,
            "harness_timeouts": harness_timeouts,
            "max_limit_wait_hours": max_limit_wait_hours,
            "checks": checks,
        }
```

`detach_board_service.py`: line 12 (`from unlit.modules.runs.domain.models import Launcher`) becomes

```python
from unlit.modules.runs.domain.models import CheckConfig, Launcher
```

In `run`'s signature add after `max_limit_wait_hours: float = 0.0,`:

```python
        checks: CheckConfig | None = None,
```

and in `body()`'s `self._boards.engine(...)` call add after `max_limit_wait_hours=max_limit_wait_hours,`:

```python
                    checks=checks,
```

(Both docstrings say "the run arguments" / "every run argument given"; no wording change.)

- [ ] **Step 4: Run them to see them pass**

Run: `timeout 600 uv run pytest tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py -q && uv run ruff check && uv run xarch check --strict`
Expected: all PASS, both checks clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/board_run_service.py unlit/modules/runs/application/services/detach_board_service.py tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_board_service.py
git commit -m "runs: a board run, foreground or detached, hands the checker to every milestone

Plan-Hash: <copy from the branch's plan commit>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: the detach run service hands `checks` to the card, story and milestone preflights

**Files:**
- Modify: `unlit/modules/runs/application/services/detach_run_service.py:15,44-81,94-127,130-173`
- Test: `tests/modules/runs/application/services/test_detach_run_service.py:30-38,46-54,188-211`

**Interfaces:**
- Consumes: the preflights' `checks` argument; `CardRunService.run(..., checks=...)` (Task 2, used by the test's
  foreground comparison).
- Produces: `DetachRunService.card/story/milestone(..., max_limit_wait_hours, checks)`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_detach_run_service.py`, after the
`from unlit.modules.runs.domain.errors import (...)` block (ends line 38) insert

```python
from unlit.modules.runs.domain.models import CheckConfig
```

add above `EVERY_ARGUMENT`:

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

replace `EVERY_ARGUMENT` with:

```python
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "isolation unavailable: bwrap not found; running direct",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 6.0,
    "checks": CHECK,
}
```

replace `test_every_run_argument_reaches_the_card_preflight` with:

```python
def test_every_run_argument_reaches_the_card_preflight():
    rig, foreground = a_rig(), a_rig()

    detach_card(rig, **EVERY_ARGUMENT)
    run_card(foreground, **EVERY_ARGUMENT)

    recorded = rig.runs()[0]
    assert (
        recorded, recorded.config.launcher, recorded.config.verify, recorded.config.harness_timeouts,
        recorded.config.max_limit_wait_hours, recorded.config.check,
    ) == (foreground.runs()[0], "bwrap", ["uv run pytest"], {"review": 900.0}, 6.0, CHECK)
```

and after `test_a_detached_run_records_its_limit_wait_in_the_parent` add:

```python
@pytest.mark.parametrize("detach", [
    pytest.param(lambda rig: detach_card(rig, checks=CHECK), id="card"),
    pytest.param(lambda rig: detach_story(rig, checks=CHECK), id="story"),
    pytest.param(lambda rig: detach_milestone(rig, checks=CHECK), id="milestone"),
])
def test_a_detached_run_records_its_checker_in_the_parent(detach):
    rig = a_milestone_rig()

    detach(rig)

    assert rig.runs()[0].config.check == CHECK
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 600 uv run pytest tests/modules/runs/application/services/test_detach_run_service.py -q -k "every_run_argument or checker"`
Expected: 4 FAIL with `TypeError: ... unexpected keyword argument 'checks'`.

- [ ] **Step 3: Thread `checks` through the three methods**

`detach_run_service.py`: line 15 becomes

```python
from unlit.modules.runs.domain.models import CheckConfig, Launcher
```

In each of `card`, `story` and `milestone` add to the signature after `max_limit_wait_hours: float = 0.0,`:

```python
        checks: CheckConfig | None = None,
```

and to the preflight call (`self._card_preflight.preflight(...)`, `self._story_preflight.preflight(...)`,
`self._milestone_preflight.preflight(...)`) after `max_limit_wait_hours=max_limit_wait_hours,`:

```python
            checks=checks,
```

(Each docstring already says the preflight runs "with every argument"; no wording change.)

- [ ] **Step 4: Run them to see them pass**

Run: `timeout 600 uv run pytest tests/modules/runs/application/services/test_detach_run_service.py -q && uv run ruff check && uv run xarch check --strict`
Expected: all PASS, both checks clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/services/detach_run_service.py tests/modules/runs/application/services/test_detach_run_service.py
git commit -m "runs: a detached card, story or milestone run records its checker in the parent

Plan-Hash: <copy from the branch's plan commit>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 5: the controller hands `cmd.checks` to every run service

**Files:**
- Modify: `unlit/modules/runs/application/controller.py` (`_arguments`, end of file)
- Test: `tests/modules/runs/application/test_run.py:53-79,~590-641`

**Interfaces:**
- Consumes: `StartRun.checks` (Task 1); every run / detach service's `checks` keyword (Tasks 2-4).
- Produces: `_arguments(cmd)["checks"] == cmd.checks`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/test_run.py` add `CheckConfig,` to the `from unlit.modules.runs.contract import (...)`
block, between `CardNode,` and `CheckpointMismatched,`:

```python
    CardNode,
    CheckConfig,
    CheckpointMismatched,
```

Add next to `MILESTONE_RUN = RunMilestone(MILESTONE, PREFIX)`:

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

After `test_the_limit_wait_reaches_a_detached_run_s_record` add:

```python
@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_the_checker_reaches_the_recorded_run(given, target):
    rig = given()

    controller(rig).run(start(target, checks=CHECK))

    assert rig.runs()[0].config.check == CHECK


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
])
def test_the_checker_reaches_a_detached_run_s_record(given, target):
    rig = given()

    controller(rig).run(start(target, checks=CHECK, detach=True))

    assert rig.runs()[0].config.check == CHECK


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_a_run_without_a_checker_records_no_check_key(given, target):
    rig = given()

    controller(rig).run(start(target))

    config = rig.runs()[0].config
    assert (config.check, "check" in config.model_dump(mode="json")) == (None, False)
```

Replace `RUN_ONLY` with:

```python
RUN_ONLY = {
    "commands": ("pytest",),
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "weak",
    "harness_timeout": 60.0,
    "harness_timeouts": {"review": 90.0},
    "checks": CHECK,
}
```

- [ ] **Step 2: Run them to see the right ones fail**

Run: `timeout 600 uv run pytest tests/modules/runs/application/test_run.py -q -k "checker or run_only"`
Expected: the 7 rows of `test_the_checker_reaches_the_recorded_run` and `test_the_checker_reaches_a_detached_run_s_record`
FAIL (`assert None == CheckConfig(...)`); `test_a_run_without_a_checker_records_no_check_key` (4 rows) and
`test_a_dry_run_reads_no_run_only_value` (3 rows) PASS — they pin behavior that must not change.

- [ ] **Step 3: Carry `checks` in `_arguments`**

In `unlit/modules/runs/application/controller.py` replace `_arguments` with:

```python
def _arguments(cmd: StartRun) -> dict[str, Any]:
    return {
        "root": cmd.root,
        "base_branch": cmd.base_branch,
        "commands": cmd.commands,
        "allow_no_verification": cmd.allow_no_verification,
        "launcher": cmd.launcher,
        "isolation_warning": cmd.isolation_warning,
        "harness_timeout": cmd.harness_timeout,
        "harness_timeouts": cmd.harness_timeouts,
        "max_limit_wait_hours": cmd.max_limit_wait_hours,
        "checks": cmd.checks,
    }
```

`_previewed` is not touched: it never reads `cmd.checks`.

- [ ] **Step 4: Run them to see them pass**

Run: `timeout 900 uv run pytest tests/modules/runs/application/test_run.py -q && uv run ruff check && uv run xarch check --strict`
Expected: all PASS, both checks clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/controller.py tests/modules/runs/application/test_run.py
git commit -m "runs: the controller hands the start's checker to every run service

Plan-Hash: <copy from the branch's plan commit>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 6: `unlit run` sends the settled checker, then the full gates and the replay check

**Files:**
- Modify: `unlit/cli/commands/run.py:207-220`
- Test: `tests/cli/commands/test_run.py:11-41,52-56,166-183`

**Interfaces:**
- Consumes: `RunSettled.settings.check` (`RecordedSettings.check`, 06.2.2); `StartRun.checks` (Task 1).
- Produces: the `StartRun` sent by `unlit run` carries `checks=settled.settings.check`.

- [ ] **Step 1: Write the failing rows**

In `tests/cli/commands/test_run.py` add `CheckConfig,` to the `from unlit.modules.runs.contract import (...)` block,
between `BoardFailed,` and `CheckpointMismatched,`:

```python
    BoardFailed,
    CheckConfig,
    CheckpointMismatched,
```

Add below `ROOT = Path("/w/repo")`:

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

Replace `FULL` with:

```python
FULL = RunSettled(
    ROOT,
    RecordedSettings(base_branch="trunk", max_concurrent=3, isolation="bwrap", verify=("uv run pytest",),
                     harness_timeout=900.0, harness_timeouts={"implement": 3600.0}, max_limit_wait_hours=1.5,
                     check=CHECK),
    "trunk", "bwrap", WARNING,
)
```

In the table of `test_the_settled_values_reach_run` replace the `every-settled-value` row with:

```python
    pytest.param(MILESTONE_ARGS, FULL,
                 StartRun(RunMilestone("M9", "m9", 3), ROOT, "trunk", commands=("uv run pytest",), launcher="bwrap",
                          isolation_warning=WARNING, harness_timeout=900.0, harness_timeouts={"implement": 3600.0},
                          max_limit_wait_hours=1.5, checks=CHECK),
                 id="every-settled-value"),
```

and after the `detach` row add:

```python
    pytest.param([*CARD_ARGS, "--detach"], RunSettled(ROOT, RecordedSettings(check=CHECK), "main"),
                 StartRun(RunCard("c1", "m9"), ROOT, "main", detach=True, checks=CHECK), id="checker-with-detach"),
```

`FULL` is used only by the `every-settled-value` row (line 173), so no other test changes.

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/cli/commands/test_run.py -q -k "every-settled-value or checker-with-detach"`
Expected: 2 FAIL (the sent `StartRun` has `checks=None`).

- [ ] **Step 3: Send the checker**

In `unlit/cli/commands/run.py` the `StartRun(...)` built under `case RunSettled():` becomes:

```python
            start = StartRun(
                target,
                settled.root,
                settled.base_branch,
                commands=settled.settings.verify,
                allow_no_verification=allow_no_verification,
                launcher=settled.launcher,
                isolation_warning=settled.isolation_warning,
                harness_timeout=settled.settings.harness_timeout,
                harness_timeouts=settled.settings.harness_timeouts,
                max_limit_wait_hours=settled.settings.max_limit_wait_hours,
                checks=settled.settings.check,
                detach=detach,
                dry_run=dry_run,
            )
```

- [ ] **Step 4: Run them to see them pass**

Run: `timeout 300 uv run pytest tests/cli/commands/test_run.py -q`
Expected: all PASS.

- [ ] **Step 5: Run the full gates**

Run: `timeout 1800 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. Any red test other than ones this plan changed stops the work (spec §4).

Then: `grep -n xarch unlit/modules/runs/contract/commands.py unlit/modules/runs/application/controller.py unlit/modules/runs/application/services/*_run_service.py unlit/modules/runs/application/services/detach_*_service.py unlit/cli/commands/run.py`
— expected: prints nothing (exit code 1).

- [ ] **Step 6: Run the replay check and record its output**

Run: `timeout 900 uv run pytest tests/scenario/test_replay_runs.py -q -k "one_card_run or wiring_card_run"`
Expected: PASS, with no edit under `tests/scenario/` (`git status --short tests/scenario` prints nothing). Copy the
summary line it printed into the card's report. A replay that differs stops the work.

- [ ] **Step 7: Commit**

```bash
git add unlit/cli/commands/run.py tests/cli/commands/test_run.py
git commit -m "cli: unlit run sends the settled checker to the run

Plan-Hash: <copy from the branch's plan commit>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- §3.1 `StartRun.checks` last, imported from `domain.published`, docstring names it and lists it as run-only → Task 1.
- §3.2 `_arguments` holds `checks`; `_previewed` untouched; dry-run pin → Task 5 (`RUN_ONLY`).
- §3.3 table: card / story / milestone `run` + `run_async` → Task 2; board `run`/`engine` + `DetachBoardService.run` →
  Task 3; `DetachRunService.card/story/milestone` → Task 4. Story docstring gains "and checker" → Task 2.
- §3.4 `unlit run` passes `checks=settled.settings.check` for every target, with `--detach` and `--dry-run` alike
  (one `StartRun` construction) → Task 6.
- §3.5 / M06 §9 no-checker pin → Task 5 `test_a_run_without_a_checker_records_no_check_key`.
- §4 two red pins extended (Task 1, Task 3); `EVERY_ARGUMENT` in both detach files (Tasks 3, 4).
- §5 tests 1-9 → Tasks 5, 5, 5, 5, 6, 1, 2, 3+4, 3. Replay check → Task 6 Step 6.
- §7 out of scope respected: no change to resume, preflights, `RunConfig`, `bootstrap`, `runstore`, `workflow`,
  `tests/scenario/`, `engine-deviations.md`.
<!-- task-pipeline: validated -->
