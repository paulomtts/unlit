# RC.61b tests(runs): run_flags_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/services/test_run_flags_service.py` runs the real code over `wired(...)`
(real `unlit.toml` in a sandbox repository, real `git`, the real profile, workflow and run store, `FakeProbeRunner` for
the isolation probes), 58 of its 59 ids kept and one dropped as `fake-only`; `a_settle_rig` and the names only it used
leave `story_rig.py`.

**Architecture:** `Wired` gains one builder, `flags()`, the `RunFlagsService` exactly as `bootstrap/` builds it over
`app.ports.runs`. The test file stops scripting `FakeRunSettings`, `FakeIsolationProbe`, `FakeRunRecords.located` and
`FakeWorkflowSteps` (answers and `digests`) and instead writes the state those fakes stood for: the profile text in
`REPO/unlit.toml`, the branches `main` and `trunk` (with one checked out), a missing `--repo-dir` (`SANDBOX/nowhere`),
a flow the real workflow refuses. Every assertion on a fake's journal becomes the `RunSettled`/exception the real code
gives, the probes `FakeProbeRunner.calls` recorded, or an ordering proof (a state that would raise a later refusal
does not win over the earlier one).

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`3a0583c0`, quoted below) is the spec; it binds the parent spec
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`,
read with `git show docs/real-code-tests-spec:<path>` or `git show f649c345:<path>` (they are not in this tree).

---

## The card (the spec of this plan)

Card RC.61b, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 61 (second
card of its split; RC.61a migrated `services/test_detach_run_service.py`); "The migration recipe".

**Deliverable:** the file below runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a
fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.

**Files (`tests/modules/runs/application/`), this card only:** `services/test_run_flags_service.py` (400 lines).

**Story G rules for each batch:**
- An assertion on `rig.records.calls` or a journal of the walker, the driver, the steps or the detacher becomes an
  assertion on what the store recorded, what the board holds, what the repository holds, or what an edge recorded
  (`agent.launches`, `fakes.detacher.spawns`, `fakes.commands.calls`).
- A scripted exception of a fake of own code (`InvalidWorkflowError` of `FakeWorkflowSteps` among them) becomes the
  condition that makes the real code raise it; where no edge reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe (whole):**
1. Record the ids: `uv run pytest --collect-only -q <files> > /tmp/before.txt`.
2. Read each file: the fakes it reaches, what each row's `given` means as real state, which assertions read a fake.
   `uv run xarch where <file>` says what the file may import.
3. Swap the wiring: `wired` from `tests.modules.runs.application.wired`; paths under `SANDBOX` (`REPO`, `DATA`). A
   missing `wired` keyword or builder is added to `wired.py` in this task, writing through the real code.
4. See each test fail for the right reason: flip the expected outcome of one row per `Result` variant (or one
   assertion per standalone test), run it, read the failure; put the expectation back. A row that passes flipped does
   not reach its path: fix its `given`.
5. Move the assertions onto the `Result`, a real read, or an edge fake's record.
6. Failures and cases that do not survive: injected at the edge; else a real condition in the sandbox; a case only a
   fake of own code could produce is deleted, listed as `Dropped: <id>: fake-only` or `Dropped: <id>: moved to <id>`.
7. Delete what nothing names: `grep -rlw <Fake> tests` per fake; a fake with no user left goes with its port test and
   its `LEGACY_RUNS` entry; a helper with no user left goes.
8. Check: `uv run pytest -q --durations=10 <files>`; diff the collected ids; `uv run pytest -q tests/architecture`.
9. Gates and commit: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`, then
   `git add -A tests docs/project/engine-test-map` and `git commit -m "tests(<module>): <files> run the real code" -m "Dropped: ..."`.

**Out of scope:** the other Story G batches (they stay on `story_rig`); other modules' tests; `tests/fakes/edges.py`
and `tests/fakes/scripted_agent.py` (no knob is needed here); `tests/fakes/fake_board_port.py`; `tests/scenario/`,
`tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited;
  no guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- Run `uv run xarch where <path>` before creating any file. A card starts no run and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. A refusal row that passes for the wrong reason (an earlier real refusal than the one its id names): each refusal
   test asserts the exception type and its exact fields (`option`, `message`, `problems`, `reason`, `kind`), so a
   different refusal fails the row. The flag-refusal rows run at `SANDBOX/nowhere` over an unreadable profile: a
   locate or a profile read reached would raise `RecordsRefusedError`/`UnreadableProfileError` instead.
2. "Runs no git" / "probes nothing", once read off fake journals, now hold only if the order is real: the rows that
   claim it pass `base_branch="nope"` (git would raise `BaseBranchError`) and assert `probed(w) == []` (the probe
   runner's own record).
3. The isolation probe is cached per `App` (`IsolationService` remembers each mode's answer): a test that settles twice
   on one `Wired` sees the probe run once. Every test builds its own `wired_over(...)`; only
   `test_workflow_task_is_the_run_without_the_flag` settles twice on one, and it compares the two results, not probes.
4. A flow the profile reads but the workflow refuses must reach `workflow_digests`, not be refused by the profile read:
   `refused_flow(name)` writes `steps = ["nope", "implement", "lint"]` with a `lint` step whose `on_fail` names a later
   step, which the `profile` module accepts (it judges only step prompts) and the workflow refuses with two problems,
   so the key rewriting under `workflow.<name>.` is seen on two keys in order.
5. The suite growing slow: the file runs in about 1 s for 58 tests (each test copies the template repository once);
   nothing to report.

## Map of the old assertions to real reads

| Old (fake) | New (real) |
|---|---|
| `a_settle_rig(profile=ProfileValues(...))` | `wired_over(<toml text>)`: `REPO/unlit.toml` committed on `main` |
| `a_settle_rig(InvalidProfileError(...))` / `UnreadableProfileError` | `INVALID_PROFILE` (`max_concurrent = 0`) / `UNREADABLE_PROFILE` (`[run`) |
| `located=RecordsRefusedError("RepoDirError", ...)` | `SettleRun(NOWHERE, ...)`: the real store refuses a missing folder |
| `FOLDER` → `ROOT` (`located`) | `RELATIVE = Path(REPO.name)` typed from `REPO.parent` (`contextlib.chdir`), located to `REPO` |
| `rig.records.located_from == []`, `rig.profiles.calls == []` | the row's `repo_dir` is `NOWHERE` and the profile unreadable; the flag refusal still wins |
| `rig.profiles.calls == [ROOT]` | the settled settings are the profile's (`FROM_PROFILE`) / the profile refusal wins over a later `ValueError` |
| `rig.isolation.asked` | `(settled.settings.isolation, settled.launcher, probed(w))` — `probed` reads `FakeProbeRunner.calls` |
| `isolation={"bwrap": UNAVAILABLE}` | `probes={"bwrap": 1}`: `IsolationUnavailableError("bwrap", "<bwrap probe argv> exited 1")` |
| `rig.steps.calls` (git argvs, `SETTLE_GIT`) | `settled.base_branch` over real branches: `derived` is the checked-out `trunk`, `profile` is `trunk` with `main` checked out |
| `rig.steps.calls == []` ("runs no git") | `base_branch="nope"` given: the earlier refusal still wins over `BaseBranchError` |
| `rig.steps.digests = InvalidWorkflowError([...])` | `refused_flow("task")` / `refused_flow("fast")` in the profile: the real workflow refuses |
| `digests_asked(rig)` with a valid flow | `settled.settings.task_edits`; "only the named flow is asked" is shown by a broken `task` flow beside a named valid `fast` (`BROKEN_TASK`), and "no flag asks no other flow" by a broken `fast` flow alone (`BROKEN_FAST`) |
| `digests_asked(rig) == []` after a profile refusal | the profile refuses with only its own problem and no `__cause__`, though the file also holds a refused flow |
| `rig.steps.digests = RuntimeError(...)` | none: no edge makes the real workflow raise anything but `InvalidWorkflowError` here — `fake-only` |

**Not observable over real code (kept tests, named in the commit body):**
- that the flow is asked with the checker's `max_fixes` as the cap
  (`test_accepted_edits_settle_as_before_and_are_asked_once_with_the_cap`): `RunSettled` carries no digest, so the test
  asserts the settled run (checker and flow) instead;
- that a profile with no flow asks the workflow nothing (`test_a_profile_with_no_edits_asks_the_workflow_nothing`): the
  test asserts the whole `RunSettled`;
- a workflow problem with the key `""` (the refusal mapped to `workflow.<name>` alone): only a role bundle that fails
  to load or a whole-workflow `WorkflowError` gives it, and no profile written in the sandbox reaches either; the two
  refusal tests assert two real keyed problems instead.

**Dropped:** `test_any_other_failure_of_the_flow_check_propagates`: fake-only (no edge makes `workflow_digests` raise
anything other than `InvalidWorkflowError` for a flow the profile accepts).

**Step 7:** `a_settle_rig` and `SETTLE_GIT`/`SHA` of `story_rig.py` lose their last user and go, with the imports only
they used (`CHECKED_OUT, LOCAL_BRANCHES, ORIGIN_HEAD, branch_probes`, `Answer`, `RecordsRefusedError`). No fake loses
its last user: `Rig.flags()` stays (`tests/modules/runs/application/helpers.py` uses it), so `FakeRunSettings`,
`FakeIsolationProbe`, `FakeRunRecords` and `FakeWorkflowSteps` keep users; `LEGACY_RUNS` does not change.
`docs/project/engine-test-map/` names `test_a_refused_locate_reads_no_profile_probes_nothing_and_runs_no_git`,
`test_the_base_asked_is_the_settled_one_at_the_located_root` (`test_runs.md`) and the file (`test_cli.md`); all keep
their ids, so no row changes.

---

### Task 1: `test_run_flags_service.py` runs the real code

**Files:**
- Modify: `tests/modules/runs/application/wired.py` (three imports; one builder `Wired.flags()` before `detach_boards`)
- Modify (rewrite whole): `tests/modules/runs/application/services/test_run_flags_service.py`
- Modify: `tests/modules/runs/application/services/story_rig.py` (delete `a_settle_rig`, `SETTLE_GIT`, `SHA` and the
  imports only they used)
- Read only: `unlit/modules/runs/application/services/run_flags_service.py` (the contract under test),
  `unlit/bootstrap/app.py:753-756` (how `bootstrap/` builds it), `tests/modules/runs/application/test_settle.py` (the
  precedent for profile and probe givens), `tests/fakes/fake_probe_runner.py`

**Interfaces:**
- Consumes (all exist): `wired(probes=)`, `a_repository(branches, profile)`, `git`, `SILENT_PROFILE`, `TASK_PHASES`,
  `PHASES`, `Wired` from `tests.modules.runs.application.wired`; `REPO`, `SANDBOX` from `tests.fakes.edges`;
  `Wired.fakes.probes.calls` (`list[list[str]]`); `RunFlagsService.settle(SettleRun) -> RunSettled` and
  `.resume_flags(verify, *, from_env, verify_json, harness_timeouts) -> tuple[tuple[str, ...], HarnessOverride | None]`.
- Produces: `Wired.flags() -> RunFlagsService` in `tests/modules/runs/application/wired.py`, for later Story G cards.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_run_flags_service.py | grep :: > /tmp/before.txt; wc -l /tmp/before.txt`
Expected: `59 /tmp/before.txt`.

- [ ] **Step 2: Check what the files may import**

Run: `uv run xarch where tests/modules/runs/application/services/test_run_flags_service.py`
Expected: integration tier; may import the runs module's `application/services/`, `application/logic/`, `domain/`,
`application/ports/`, `contract/`, `bootstrap/` and `tests/fakes/`; test code from `tests/modules/runs/` only.

- [ ] **Step 3: Add the builder `Wired.flags()` to `tests/modules/runs/application/wired.py`**

Add these three imports, each in its sorted place among the `unlit.modules.runs.application.services` imports:

```python
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
```

(directly above `from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService`), and

```python
from unlit.modules.runs.application.services.run_flags_service import RunFlagsService
from unlit.modules.runs.application.services.run_settings_service import RunSettingsService
```

(directly below `from unlit.modules.runs.application.services.run_comment_service import RunCommentService`).

Then, in `class Wired`, directly above `def detach_boards(self) -> DetachBoardService:`, add:

```python
    def flags(self) -> RunFlagsService:
        """A flags service over `app.ports.runs` and the agent phases of the built-in workflows (`PHASES`), as
        `bootstrap/` builds it."""
        ports = self.app.ports.runs
        return RunFlagsService(
            ports.records, RunSettingsService(ports.settings), PHASES, isolation=ports.isolation,
            base=BaseBranchService(ports.steps), workflows=ports.steps,
        )
```

Run: `uv run ruff check tests/modules/runs/application/wired.py`
Expected: `All checks passed!`

- [ ] **Step 4: Replace the whole test file with this content**

`tests/modules/runs/application/services/test_run_flags_service.py`:

```python
import contextlib
from collections.abc import Mapping
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import SILENT_PROFILE, TASK_PHASES, Wired, a_repository, git, wired
from unlit.modules.runs.contract import RunSettled, SettleRun
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    InvalidProfileError,
    InvalidWorkflowError,
    IsolationUnavailableError,
    RecordsRefusedError,
    RunFlagError,
    UnknownFlowError,
    UnreadableProfileError,
)
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.settings import RecordedSettings

NOWHERE = SANDBOX / "nowhere"
RELATIVE = Path(REPO.name)
"""`REPO` as typed from its parent folder."""
REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
PROFILE_FILE = REPO / "unlit.toml"
TASK_TEXT = ", ".join(TASK_PHASES)
TRUNK = {"trunk": ["t"]}
BWRAP_PROBE = "bwrap --bind / / --dev-bind /dev /dev --proc /proc --unshare-pid --die-with-parent --new-session true"
PROFILE = (
    '[run]\nbase_branch = "trunk"\nmax_concurrent = 3\nisolation = "bwrap"\n\n'
    '[verify]\ncommands = ["profile suite"]\n\n'
    "[harness]\ntimeout = 900\n\n[harness.timeouts]\nreview = 1200\n"
)
FROM_PROFILE = RecordedSettings(
    base_branch="trunk", max_concurrent=3, isolation="bwrap", verify=("profile suite",), harness_timeout=900.0,
    harness_timeouts={"review": 1200.0},
)
INVALID_PROFILE = "[run]\nmax_concurrent = 0\n"
INVALID_PROBLEMS = (("run.max_concurrent", "must be 1 or more"),)
UNREADABLE_PROFILE = "[run\n"
UNREADABLE_REASON = "Expected ']' at the end of a table declaration (at line 1, column 5)"
CHECKER_PROFILE = '[check]\ncommands = ["chk"]\nmax_fixes = 3\n'
CHECKER = CheckConfig(commands=["chk"], max_fixes=3)
NO_STEP = f"names no built-in step and has no [step.nope] table; the built-in steps are: {TASK_TEXT}"
LATE_GOTO = "must name a step that comes before 'lint'"
TASK_FLOW = {"name": "task", "remove": ["validate_plan"]}
FAST_FLOW = {"name": "fast", "remove": ["spec"]}
TASK_TABLE = '[workflow.task]\nremove = ["validate_plan"]\n'
FAST_TABLE = '[workflow.fast]\nremove = ["spec"]\n'
FLOWED = f"{TASK_TABLE}\n{FAST_TABLE}"
FAST_ONLY = FAST_TABLE
BROKEN_TASK = '[workflow.task]\nremove = ["nope"]\n'
BROKEN_FAST = '[workflow.fast]\nremove = ["nope"]\n'


def refused_flow(name: str) -> str:
    """A profile whose flow `name` the workflow refuses with two problems: `steps[0]` names no step, and the step
    `lint`'s `on_fail` names a later step."""
    return (
        f'[workflow.{name}]\nsteps = ["nope", "implement", "lint"]\n\n'
        f'[workflow.{name}.step.lint]\nrun = ["true"]\non_fail = "review"\n'
    )


def wired_over(
    profile: str | None = SILENT_PROFILE,
    probes: Mapping[str, int | BaseException] | None = None,
    checked_out: str = "main",
) -> Wired:
    """The program over a new `REPO` holding `profile` (no `unlit.toml` when `None`) and the branches `main` and
    `trunk`, with `checked_out` checked out, its probe runner answering `probes` (`bwrap` passes when `None`)."""
    a_repository(TRUNK, profile)
    git(REPO, "checkout", "-q", checked_out)
    return wired(probes={"bwrap": 0} if probes is None else probes)


def probed(w: Wired) -> list[str]:
    """The first word of each isolation probe `w`'s probe runner ran, in order."""
    return [argv[0] for argv in w.fakes.probes.calls]


@pytest.mark.parametrize("harness_timeouts, override", [
    pytest.param((), None, id="none-given"),
    pytest.param(("900", "implement=3600"), (900.0, {"implement": 3600.0}), id="default-and-phase"),
    pytest.param(("resolve=600",), (None, {"resolve": 600.0}), id="resolve-accepted"),
])
def test_resume_flags_parse_the_timeouts_against_the_milestone_phases_and_read_nothing(harness_timeouts, override):
    w = wired_over()

    answer = w.flags().resume_flags(("uv run pytest",), from_env=False, verify_json=None, harness_timeouts=harness_timeouts)

    assert (answer, probed(w)) == ((("uv run pytest",), override), [])


def test_resume_flags_take_the_suite_from_the_environment():
    assert wired_over().flags().resume_flags((), from_env=True, verify_json='["a", "b"]', harness_timeouts=()) == (
        ("a", "b"), None,
    )


@pytest.mark.parametrize("verify, from_env, verify_json, harness_timeouts, option", [
    pytest.param(("x",), True, "[]", (), "--verify-from-env", id="from-env-with-verify"),
    pytest.param((), False, None, ("59",), "'--harness-timeout'", id="timeout"),
    pytest.param((), True, None, ("59",), "--verify-from-env", id="suite-before-timeout"),
])
def test_resume_flags_refuse_a_bad_flag(verify, from_env, verify_json, harness_timeouts, option):
    w = wired_over()

    with pytest.raises(RunFlagError) as caught:
        w.flags().resume_flags(verify, from_env=from_env, verify_json=verify_json, harness_timeouts=harness_timeouts)

    assert (caught.value.option, probed(w)) == (option, [])


@pytest.mark.parametrize("when, option", [
    pytest.param(SettleRun(NOWHERE, milestone="m", branch_prefix="p", verify_from_env=True), "--verify-from-env",
                 id="from-env"),
    pytest.param(SettleRun(NOWHERE, card="c1", milestone="m", branch_prefix="p"), "'--card' / '--milestone'",
                 id="target"),
    pytest.param(SettleRun(NOWHERE, milestone="m", branch_prefix="p", harness_timeouts=("59",)), "'--harness-timeout'",
                 id="timeout"),
    pytest.param(SettleRun(NOWHERE, card="c1", milestone="m", verify_from_env=True), "--verify-from-env",
                 id="from-env-before-target"),
    pytest.param(SettleRun(NOWHERE, card="c1", milestone="m", branch_prefix="p", harness_timeouts=("abc",)),
                 "'--card' / '--milestone'", id="target-before-timeout"),
])
def test_a_flag_refusal_locates_nothing_and_reads_no_profile(when, option):
    w = wired_over(UNREADABLE_PROFILE)

    with pytest.raises(RunFlagError) as caught:
        w.flags().settle(when)

    assert (caught.value.option, probed(w)) == (option, [])


def test_a_refused_locate_reads_no_profile_probes_nothing_and_runs_no_git():
    w = wired_over()

    with pytest.raises(RecordsRefusedError) as caught:
        w.flags().settle(SettleRun(NOWHERE, milestone="m", branch_prefix="p", base_branch="nope"))

    assert (caught.value.kind, caught.value.message, probed(w)) == ("RepoDirError", REPO_DIR, [])


def test_the_profile_is_read_once_at_the_located_root():
    w = wired_over(PROFILE)

    with contextlib.chdir(REPO.parent):
        settled = w.flags().settle(SettleRun(RELATIVE, milestone="m", branch_prefix="p"))

    assert (settled.root, settled.settings) == (REPO, FROM_PROFILE)


@pytest.mark.parametrize("when, listed", [
    pytest.param(SettleRun(REPO, card="c1", branch_prefix="p", harness_timeouts=("bogus=600",)), TASK_TEXT, id="card"),
    pytest.param(SettleRun(REPO, story="s", branch_prefix="p", harness_timeouts=("bogus=600",)), TASK_TEXT, id="story"),
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p", harness_timeouts=("bogus=600",)),
                 f"{TASK_TEXT}, resolve", id="milestone"),
    pytest.param(SettleRun(REPO, board=True, harness_timeouts=("bogus=600",)), f"{TASK_TEXT}, resolve", id="board"),
])
def test_the_timeouts_are_checked_against_the_target_s_agent_phases(when, listed):
    with pytest.raises(RunFlagError) as caught:
        wired_over().flags().settle(when)

    assert caught.value.message == f"'bogus=600': unknown phase 'bogus'; the agent phases are: {listed}"


@pytest.mark.parametrize("when, settled", [
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p"), FROM_PROFILE, id="profile"),
    pytest.param(
        SettleRun(REPO, milestone="m", branch_prefix="p", base_branch="main", max_concurrent=2, isolation="none",
                  verify=("flag suite",), harness_timeouts=("600",), max_limit_wait_hours=1.5),
        RecordedSettings(base_branch="main", max_concurrent=2, isolation="none", verify=("flag suite",),
                         harness_timeout=600.0, max_limit_wait_hours=1.5),
        id="flags",
    ),
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p", verify_from_env=True, verify_json='["env suite"]'),
                 FROM_PROFILE.model_copy(update={"verify": ("env suite",)}), id="suite-from-env"),
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p", verify_from_env=True, verify_json="[]"),
                 FROM_PROFILE, id="an-empty-suite-from-env-is-not-given"),
    pytest.param(SettleRun(REPO, milestone="m", branch_prefix="p", harness_timeouts=("resolve=600",)),
                 FROM_PROFILE.model_copy(update={"harness_timeout": None, "harness_timeouts": {"resolve": 600.0}}),
                 id="a-per-phase-flag-replaces-both-timeouts"),
])
def test_a_flag_beats_the_profile_and_the_profile_beats_the_default(when, settled):
    assert wired_over(PROFILE).flags().settle(when).settings == settled


def test_with_a_silent_profile_the_defaults_apply():
    assert wired_over().flags().settle(SettleRun(REPO, board=True)) == RunSettled(
        REPO, RecordedSettings(), "main", "bwrap",
    )


@pytest.mark.parametrize("profile, refusal, field, value", [
    pytest.param(INVALID_PROFILE, InvalidProfileError, "problems", INVALID_PROBLEMS, id="invalid"),
    pytest.param(UNREADABLE_PROFILE, UnreadableProfileError, "reason", UNREADABLE_REASON, id="unreadable"),
])
def test_a_profile_refusal_propagates(profile, refusal, field, value):
    with pytest.raises(refusal) as caught:
        wired_over(profile).flags().settle(SettleRun(REPO, milestone="m", branch_prefix="p"))

    assert (caught.value.path, getattr(caught.value, field)) == (PROFILE_FILE, value)


def test_a_flag_that_breaks_a_settings_rule_is_a_value_error_after_the_read():
    w = wired_over()
    when = SettleRun(REPO, milestone="m", branch_prefix="p", max_limit_wait_hours=-1.0)

    with pytest.raises(ValueError, match="max_limit_wait_hours"):
        w.flags().settle(when)
    PROFILE_FILE.write_text(INVALID_PROFILE, encoding="utf-8")
    with pytest.raises(InvalidProfileError) as caught:
        w.flags().settle(when)

    assert caught.value.problems == INVALID_PROBLEMS


def test_an_unavailable_isolation_runs_no_git():
    w = wired_over(probes={"bwrap": 1})

    with pytest.raises(IsolationUnavailableError) as caught:
        w.flags().settle(SettleRun(REPO, milestone="m", branch_prefix="p", isolation="bwrap", base_branch="nope"))

    assert (caught.value.mode, caught.value.detail, probed(w)) == ("bwrap", f"{BWRAP_PROBE} exited 1", ["bwrap"])


@pytest.mark.parametrize("profile, when, asked", [
    pytest.param(SILENT_PROFILE, SettleRun(REPO, milestone="m", branch_prefix="p"), ("auto", "bwrap", ["bwrap"]),
                 id="default-auto"),
    pytest.param(PROFILE, SettleRun(REPO, milestone="m", branch_prefix="p"), ("bwrap", "bwrap", ["bwrap"]),
                 id="profile"),
    pytest.param(PROFILE, SettleRun(REPO, milestone="m", branch_prefix="p", isolation="none"), ("none", "direct", []),
                 id="flag"),
    pytest.param(PROFILE, SettleRun(REPO, milestone="m", branch_prefix="p", dry_run=True), ("bwrap", None, []),
                 id="dry-run-probes-nothing"),
])
def test_the_isolation_asked_is_the_settled_one(profile, when, asked):
    w = wired_over(profile)

    settled = w.flags().settle(when)

    assert (settled.settings.isolation, settled.launcher, probed(w)) == asked


@pytest.mark.parametrize("profile, checked_out, when, base", [
    pytest.param(SILENT_PROFILE, "trunk", SettleRun(RELATIVE, milestone="m", branch_prefix="p"), "trunk", id="derived"),
    pytest.param(PROFILE, "main", SettleRun(RELATIVE, milestone="m", branch_prefix="p"), "trunk", id="profile"),
    pytest.param(PROFILE, "trunk", SettleRun(RELATIVE, milestone="m", branch_prefix="p", base_branch="main"), "main",
                 id="flag"),
    pytest.param(SILENT_PROFILE, "trunk", SettleRun(RELATIVE, milestone="m", branch_prefix="p", dry_run=True), "trunk",
                 id="dry-run-still-resolves"),
])
def test_the_base_asked_is_the_settled_one_at_the_located_root(profile, checked_out, when, base):
    w = wired_over(profile, checked_out=checked_out)

    with contextlib.chdir(REPO.parent):
        settled = w.flags().settle(when)

    assert (settled.root, settled.base_branch) == (REPO, base)


def test_a_missing_base_branch_is_refused_after_the_probe():
    w = wired_over()

    with pytest.raises(BaseBranchError) as caught:
        w.flags().settle(SettleRun(REPO, milestone="m", branch_prefix="p", base_branch="nope"))

    assert (caught.value.branches, probed(w)) == (("main", "trunk"), ["bwrap"])


@pytest.mark.parametrize("dry_run", [pytest.param(False, id="run"), pytest.param(True, id="dry-run")])
def test_a_refused_declaration_is_an_invalid_profile_before_the_probe_and_git(dry_run):
    w = wired_over(refused_flow("task"))

    with pytest.raises(InvalidProfileError) as caught:
        w.flags().settle(SettleRun(REPO, milestone="m", branch_prefix="p", dry_run=dry_run, base_branch="nope"))

    cause = caught.value.__cause__
    assert (caught.value.path, caught.value.problems, type(cause), getattr(cause, "problems", None), probed(w)) == (
        PROFILE_FILE,
        (("workflow.task.steps[0]", NO_STEP), ("workflow.task.step.lint.on_fail", LATE_GOTO)),
        InvalidWorkflowError,
        (("steps[0]", NO_STEP), ("step.lint.on_fail", LATE_GOTO)),
        [],
    )


@pytest.mark.parametrize("profile, settings", [
    pytest.param(SILENT_PROFILE, RecordedSettings(), id="silent"),
    pytest.param(CHECKER_PROFILE, RecordedSettings(check=CHECKER), id="checker"),
])
def test_a_profile_with_no_edits_asks_the_workflow_nothing(profile, settings):
    assert wired_over(profile).flags().settle(SettleRun(REPO, board=True)) == RunSettled(REPO, settings, "main", "bwrap")


@pytest.mark.parametrize("profile, settings", [
    pytest.param(f"{CHECKER_PROFILE}\n{TASK_TABLE}", RecordedSettings(check=CHECKER, task_edits=TASK_FLOW),
                 id="checker-caps"),
    pytest.param(TASK_TABLE, RecordedSettings(task_edits=TASK_FLOW), id="no-checker"),
])
def test_accepted_edits_settle_as_before_and_are_asked_once_with_the_cap(profile, settings):
    settled = wired_over(profile).flags().settle(SettleRun(REPO, board=True))

    assert settled == RunSettled(REPO, settings, "main", "bwrap")


def test_a_profile_refusal_asks_the_workflow_nothing():
    with pytest.raises(InvalidProfileError) as caught:
        wired_over(f"{INVALID_PROFILE}\n{refused_flow('task')}").flags().settle(
            SettleRun(REPO, milestone="m", branch_prefix="p"),
        )

    assert (caught.value.problems, caught.value.__cause__) == (INVALID_PROBLEMS, None)


def test_a_named_flow_is_the_runs_task_edits():
    settled = wired_over(f"{BROKEN_TASK}\n{FAST_TABLE}").flags().settle(SettleRun(REPO, board=True, workflow="fast"))

    assert settled.settings.task_edits == FAST_FLOW


@pytest.mark.parametrize("profile, when, names", [
    pytest.param(FLOWED, SettleRun(REPO, board=True, workflow="quick"), "fast, task", id="names-there-are"),
    pytest.param(SILENT_PROFILE, SettleRun(REPO, board=True, workflow="quick"), "none", id="silent-profile"),
    pytest.param(FLOWED, SettleRun(REPO, board=True, workflow=""), "fast, task", id="empty-name"),
    pytest.param(FLOWED, SettleRun(REPO, milestone="m", branch_prefix="p", dry_run=True, workflow="quick"),
                 "fast, task", id="dry-run"),
    pytest.param(FLOWED, SettleRun(REPO, card="c1", branch_prefix="p", workflow="quick"), "fast, task", id="card"),
])
def test_an_unknown_workflow_is_refused_with_the_names_there_are(profile, when, names):
    w = wired_over(profile)

    with pytest.raises(RunFlagError) as caught:
        w.flags().settle(when)

    assert (caught.value.option, caught.value.message, type(caught.value.__cause__), probed(w)) == (
        "'--workflow'", f"names no workflow of {PROFILE_FILE}; it has: {names}", UnknownFlowError, [],
    )


def test_a_profile_refusal_wins_over_an_unknown_workflow():
    with pytest.raises(InvalidProfileError) as caught:
        wired_over(INVALID_PROFILE).flags().settle(SettleRun(REPO, board=True, workflow="quick"))

    assert caught.value.problems == INVALID_PROBLEMS


def test_a_flag_refusal_wins_over_an_unknown_workflow():
    w = wired_over(FLOWED)

    with pytest.raises(RunFlagError) as caught:
        w.flags().settle(SettleRun(NOWHERE, card="c1", milestone="m", branch_prefix="p", workflow="quick"))

    assert (caught.value.option, probed(w)) == ("'--card' / '--milestone'", [])


@pytest.mark.parametrize("profile, edits", [
    pytest.param(FLOWED, TASK_FLOW, id="the-flow-task"),
    pytest.param(BROKEN_FAST, None, id="no-task-flow-asks-nothing"),
])
def test_no_flag_is_the_flow_named_task(profile, edits):
    settled = wired_over(profile).flags().settle(SettleRun(REPO, board=True))

    assert settled.settings.task_edits == edits


def test_a_refused_named_flow_is_keyed_by_its_name():
    with pytest.raises(InvalidProfileError) as caught:
        wired_over(refused_flow("fast")).flags().settle(SettleRun(REPO, board=True, workflow="fast"))

    assert (caught.value.path, caught.value.problems) == (
        PROFILE_FILE, (("workflow.fast.steps[0]", NO_STEP), ("workflow.fast.step.lint.on_fail", LATE_GOTO)),
    )


@pytest.mark.parametrize("profile", [
    pytest.param(FLOWED, id="with-a-task-flow"),
    pytest.param(FAST_ONLY, id="without-a-task-flow"),
    pytest.param(SILENT_PROFILE, id="silent-profile"),
])
def test_workflow_task_is_the_run_without_the_flag(profile):
    flags = wired_over(profile).flags()

    with_flag = flags.settle(SettleRun(REPO, board=True, workflow="task"))
    without = flags.settle(SettleRun(REPO, board=True))

    assert with_flag == without

```

- [ ] **Step 5: Run the file**

Run: `timeout 600 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_run_flags_service.py`
Expected: `58 passed`, in about 1 s; no test over 1 s.

- [ ] **Step 6: See each test fail for the right reason (flip, run, read, put back)**

Make each flip below, one at a time, run
`uv run pytest -q tests/modules/runs/application/services/test_run_flags_service.py -k "<test name>"`, read the
failure, and put the expectation back. Every flip must FAIL, and its failure must show the real outcome named.

| Test (row) | Flip | The failure must show |
|---|---|---|
| `test_resume_flags_parse_..._read_nothing[resolve-accepted]` | expect `(None, {"resolve": 601.0})` | `{'resolve': 600.0}` |
| `test_resume_flags_refuse_a_bad_flag[timeout]` | expect option `"--verify-from-env"` | `"'--harness-timeout'"` |
| `test_a_flag_refusal_locates_nothing_and_reads_no_profile[target]` | expect option `"x"` | `'--card' / '--milestone'` |
| `test_a_refused_locate_reads_no_profile_probes_nothing_and_runs_no_git` | `REPO` instead of `NOWHERE` | `BaseBranchError` raised, not `RecordsRefusedError` (git ran) |
| `test_the_profile_is_read_once_at_the_located_root` | expect `RecordedSettings()` | the `FROM_PROFILE` values |
| `test_a_flag_beats_the_profile_and_the_profile_beats_the_default[profile]` | expect `RecordedSettings()` | `base_branch='trunk'`, `max_concurrent=3` |
| `test_a_profile_refusal_propagates[unreadable]` | expect reason `"x"` | the TOML reason `Expected ']' at the end ...` |
| `test_a_flag_that_breaks_a_settings_rule_is_a_value_error_after_the_read` | delete the `PROFILE_FILE.write_text(...)` line | a `ValidationError` on `max_limit_wait_hours` escapes `pytest.raises(InvalidProfileError)` (with the invalid profile in place, the read refuses first) |
| `test_an_unavailable_isolation_runs_no_git` | `probes={"bwrap": 0}` | `BaseBranchError` (git ran after a passing probe) |
| `test_the_isolation_asked_is_the_settled_one[default-auto]` | expect `("auto", "bwrap", [])` | `['bwrap']` |
| `test_the_base_asked_is_the_settled_one_at_the_located_root[derived]` | `checked_out` `"main"` | `'main'` != `'trunk'` |
| `test_a_missing_base_branch_is_refused_after_the_probe` | expect `[]` probes | `['bwrap']` |
| `test_a_refused_declaration_is_..._before_the_probe_and_git[run]` | `wired_over(TASK_TABLE)` | `BaseBranchError` raised (the accepted flow lets git run) |
| `test_a_profile_with_no_edits_asks_the_workflow_nothing[checker]` | expect `RecordedSettings()` | `check=CheckConfig(commands=['chk'], max_fixes=3, ...)` |
| `test_accepted_edits_settle_as_before_..._with_the_cap[no-checker]` | expect `task_edits=FAST_FLOW` | `{'name': 'task', 'remove': ['validate_plan']}` |
| `test_a_profile_refusal_asks_the_workflow_nothing` | expect `__cause__` `0` | `None` |
| `test_a_named_flow_is_the_runs_task_edits` | `workflow="task"` | `InvalidProfileError` on `workflow.task.remove[0]` (the broken `task` flow is asked only when named) |
| `test_an_unknown_workflow_is_refused_with_the_names_there_are[silent-profile]` | expect `"fast"` | `it has: none` |
| `test_a_profile_refusal_wins_over_an_unknown_workflow` | `wired_over(FLOWED)` | `RunFlagError` raised (`'--workflow'`) |
| `test_a_flag_refusal_wins_over_an_unknown_workflow` | drop `card="c1"` from the command | `RecordsRefusedError` `RepoDirError` |
| `test_no_flag_is_the_flow_named_task[no-task-flow-asks-nothing]` | expect `FAST_FLOW` | `None` |
| `test_a_refused_named_flow_is_keyed_by_its_name` | expect the `workflow.task.` keys | the `workflow.fast.` keys |
| `test_workflow_task_is_the_run_without_the_flag[with-a-task-flow]` | `workflow="fast"` in `with_flag` | `task_edits` `fast` != `task` |
| `test_the_timeouts_are_checked_against_the_target_s_agent_phases[card]` | expect `f"{TASK_TEXT}, resolve"` | the list without `resolve` |
| `test_with_a_silent_profile_the_defaults_apply` | expect launcher `"direct"` | `'bwrap'` |
| `test_resume_flags_take_the_suite_from_the_environment` | `verify_json='["a"]'` | `('a',)` != `('a', 'b')` |

Put every expectation back; rerun Step 5: `58 passed`.

- [ ] **Step 7: Delete what nothing names in `story_rig.py`**

Run: `grep -rn "a_settle_rig\|SETTLE_GIT" tests --include=*.py`
Expected: only `tests/modules/runs/application/services/story_rig.py` lines.

In `tests/modules/runs/application/services/story_rig.py`:

1. Delete the line
   `from unlit.modules.runs.application.logic.base_branch import CHECKED_OUT, LOCAL_BRANCHES, ORIGIN_HEAD, branch_probes`.
2. Replace `from tests.fakes.fake_isolation_probe import Answer, FakeIsolationProbe` with
   `from tests.fakes.fake_isolation_probe import FakeIsolationProbe`.
3. Replace `from unlit.modules.runs.domain.errors import InvalidWorkflowError, RecordsRefusedError` with
   `from unlit.modules.runs.domain.errors import InvalidWorkflowError`.
4. Delete these lines (directly under `PHASES = AgentPhases(...)`):

```python
SHA = "a" * 40 + "\n"
SETTLE_GIT: dict[tuple[str, ...], str | None] = {
    ORIGIN_HEAD: None,
    CHECKED_OUT: "main\n",
    branch_probes("main")[0]: SHA,
    branch_probes("trunk")[0]: SHA,
    branch_probes("nope")[0]: None,
    branch_probes("nope")[1]: None,
    LOCAL_BRANCHES: "main\ntrunk\n",
}
```

5. Delete the whole function at the end of the file, with the two blank lines above it, so the file ends with
   `run_end`'s closing `    )` and one newline:

```python
def a_settle_rig(
    profile: ProfileValues | Exception | None = None,
    located: Path | RecordsRefusedError = ROOT,
    isolation: Mapping[str, Answer] | None = None,
    git: Mapping[tuple[str, ...], str | None] | None = None,
) -> Rig:
    rig = a_bare_rig()
    rig.records.located = located
    rig.steps.answers.update({**SETTLE_GIT, **(git or {})})
    rig.isolation.answers.update(isolation or {})
    if profile is not None:
        rig.profiles.answers[ROOT] = profile
    return rig
```

Run: `uv run ruff check tests && grep -rlw "FakeRunSettings\|FakeIsolationProbe\|FakeWorkflowSteps\|FakeRunRecords" tests | grep -v "tests/fakes/" | head`
Expected: `All checks passed!`, and the grep still lists `story_rig.py` and port tests (every fake keeps a user; nothing
else is deleted, `LEGACY_RUNS` unchanged).

- [ ] **Step 8: Check the ids and the architecture tests**

Run:

```bash
uv run pytest --collect-only -q tests/modules/runs/application/services/test_run_flags_service.py | grep :: > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
uv run pytest -q tests/architecture
```

Expected: the diff shows exactly one line,
`< tests/modules/runs/application/services/test_run_flags_service.py::test_any_other_failure_of_the_flow_check_propagates`;
the architecture tests pass.

- [ ] **Step 9: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (`xarch`: `OK: no violations`).

- [ ] **Step 10: Commit**

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(runs): run_flags_service runs the real code" -m "$(cat <<'MSG'
services/test_run_flags_service.py runs over wired(...): the profile is REPO/unlit.toml, the
branches are real, a missing --repo-dir is SANDBOX/nowhere, a refused flow is one the real
workflow refuses, and the isolation probes are FakeProbeRunner's. Wired gains flags(), the
RunFlagsService as bootstrap/ builds it. a_settle_rig, SETTLE_GIT and SHA leave story_rig.py
with the imports only they used; no fake loses its last user (Rig.flags() keeps helpers.py's).

Not observable over real code, so asserted through the settled run instead: the checker's cap
handed to workflow_digests (test_accepted_edits_settle_as_before_and_are_asked_once_with_the_cap),
that a profile with no flow asks the workflow nothing
(test_a_profile_with_no_edits_asks_the_workflow_nothing), and a workflow problem keyed "" (no
profile in the sandbox reaches a whole-workflow or role-load refusal; the refusal tests assert two
keyed problems).

Time: 58 tests in about 1 s.

Dropped: test_any_other_failure_of_the_flow_check_propagates: fake-only
MSG
)"
```
