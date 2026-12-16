# RC.50 tests(workflow): test_agent_runner.py (the rest) run the real code Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every test function of `tests/modules/workflow/application/services/test_agent_runner.py` from
`test_a_gate_failure_keeps_the_dispatchs_own_result` to the end of the file runs `AgentRunnerService` over a `wired(...)`
program, and the old builder `a_rig`, the mock of `PhaseJournal` and `FakeStopCheck` go.

**Architecture:** the builder `a_wired_rig`, which RC.49 put beside the old one, gains the keywords the second half
needs (`files`, `role`, `clock`, `sleeper`, `stop`, `cancelled`, `source`). What the old tests scripted on own-code fakes
becomes real state: a limit line in the agent's log, a second connection that holds the run database's write lock, a
recorded source run `r0`, a file or a folder in the way. What they read from fakes is read from the run's events, the
brief files and `FakeProcessLauncher.calls`.

**Tech Stack:** Python 3.13, pytest, SQLite, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file; the card is the spec, and its work is prepended below. The milestone's spec and plan
are on the local branch `docs/real-code-tests-spec` (or `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 50).

## The card's work (the spec of this plan)

- File: `tests/modules/workflow/application/services/test_agent_runner.py`, every test function from
  `test_a_gate_failure_keeps_the_dispatchs_own_result` to the end. RC.49 moved everything above it.
- The tests run the real code over `wired(...)`. Each keeps its path, function name and row ids; an id that goes is named
  under `Dropped:` in the commit body, as `<id>: fake-only` or `<id>: moved to <test id>`.
- A scripted launcher result becomes a play of the `ScriptedAgent`; an assertion on `launcher.calls` or `.prompts` becomes
  one on the launches and the brief files; an assertion on a mocked journal becomes a read of the recorded run.
- A failure of the outside world is injected at the edge, or is a real condition in the sandbox.
- The old builder goes with its last user. A fake with no user left goes with its port test and its `LEGACY_WORKFLOW` entry.
- A row of `docs/project/engine-test-map/` that names a removed test is updated.
- Each test is first seen failing with its outcome flipped. A test over 1 s is fixed or named in the report.
- Out of scope: every other test file, `unlit/`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`.

## Global Constraints

- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only: no history, no
  implementation, no comparison with `am`.
- Fakes only for the edges; never a new fake for `unlit`'s own code, disk or SQLite.
- Never loosen the profile, a guard, a gate or an existing test; `tests/architecture/test_rules.py` and
  `architecture/unlit/unlit.yaml` are not edited.
- No test reads or asserts on the wall clock.
- The repository is public: no private project name, personal path or personal detail.
- Push nothing; never call `unlit run` or `unlit resume`.
- Every commit message ends with the trailer `Plan-Hash: <hash>`, with the value the brief's `## plan_hash` gives.

## What the code says (the code wins over the card)

Every block below was run in this worktree before it was written here: 125 tests of the file pass, the whole suite passes,
and `ruff` and `xarch check --strict` are clean.

- **The shipped bundles.** `explorer` and `reviewer` have no methodology; `coder` has `test-driven-development.md`. The two
  brief rows that need a methodology, and the test of the parts' order, run on `coder`. `claude` is the only harness, so the
  refusal reads `(adapters: claude)`.
- **`a launcher raising OSError`.** The real harness answers any `OSError` of a launch as a refusal, so the runner sees
  `LaunchFailed` with the detail `LaunchFailed: OSError: <text>`. The id stays; the raised type in the row changes.
- **`a failing record_attempt`.** A trigger in the real run database aborts the insert. `sqlite3.IntegrityError` crosses the
  store unchanged. The event and the row are one transaction, so no attempt is on record: `[]`, not `[(1, "started")]`.
- **A busy journal.** A second connection holds the write lock. The store's budget is 5 tries with real pauses, about 2.4 s;
  the `one_try` fixture builds the real `BusyRetry` with `attempts=1`, so a busy write costs 0.25 s. The old rows listed the
  phase status whose write failed; a refused write leaves nothing, so the phases read `[("explore", "started")]`. The hook in
  `test_a_busy_journal_propagates_without_a_failed_record` frees the lock if the runner asks to write again, so a wrong
  `failed` record would land and be seen.
- **`a prompt that cannot be written`.** The runner writes only into a folder it just made. `Touched.made` puts a folder at
  `prompt.txt` right after the real `make_folder`, and the real write raises `IsADirectoryError`.
- **Limits.** The real parser reads `You've hit your session limit · resets 3:37am (UTC)` from the log. It always answers a
  reset after the harness's clock, so the two rows with a reset already past give the runner a clock two hours on, as when
  the machine slept between the two reads.
- **An unreadable source run.** Its journal has no head: `journal line 2 is a phase_upsert but no run_upsert preceded it`.
  A run with no events reads `JournalError: run 'r0' has no events`.
- **`rig.recorded.calls == [SOURCE_RUN]`** read what a fake recorded and has no real counterpart; the adopted result and the
  warning name the source run.
- **One id goes:** `test_an_own_step_without_a_reviewer_bundle_records_nothing`. The shipped bundles always hold `reviewer`.
  The choice of that bundle is covered by `tests/modules/workflow/application/logic/test_phase_role.py::test_base_role`, and
  a role that does not load by `test_a_role_that_does_not_load_records_nothing`.
- **One id comes:** `test_an_own_prompt_leaves_out_the_bundles_methodology`. The old test of an own prompt used a reviewer
  with a methodology; the shipped one has none, so that check moves to a step on `coder`.
- **What stays.** `helpers.py` still names `FakeAgentLauncher`, `FakeDispatchFiles`, `FakeRecordedRuns` and
  `Mock(spec=PhaseJournal)`, and `services/declared_workflows.py` still names `FakeRoleFiles`. Only `FakeStopCheck` loses its
  last user. `LEGACY_MOCKS` keeps `PhaseJournal`.

## File Structure

| File | Change |
|---|---|
| `tests/modules/workflow/application/services/test_agent_runner.py` | Tasks 1 to 3: second half onto `a_wired_rig`; old builder deleted |
| `tests/fakes/fake_stop_check.py` | Task 3: deleted |
| `tests/modules/workflow/application/ports/test_stop_check.py` | Task 3: deleted |
| `tests/architecture/test_fakes_are_edges.py` | Task 3: `FakeStopCheck` leaves `LEGACY_WORKFLOW` |
| `docs/project/engine-test-map/test_dispatch.md` | Task 3: two mentions of the deleted fake and test go |

## Review Focus

1. A runner that records a phase `failed` after a busy write: the next resume would read a failure that never was. Pinned by
   `test_a_busy_journal_propagates_without_a_failed_record` (Task 1).
2. A machine that sleeps past the reset: the runner must dispatch at once, not wait for tomorrow's reset. Pinned by
   `test_limit_waits[a reset already past dispatches again without sleeping]` (Task 2).
3. A stop during a long limit wait: the wait ends at the next slice and the phase is not failed. Pinned by
   `test_a_stop_interrupts_the_wait` (Task 2).
4. A source run whose journal lost its head: the phase is dispatched again with a warning, not crashed. Pinned by
   `test_adopt_declines[an unreadable source run declines]` (Task 3).
5. A repository's own prompt on a role that ships a methodology: the methodology must not leak into the brief. Pinned by
   `test_an_own_prompt_leaves_out_the_bundles_methodology` (Task 3).

---

### Task 1: The rig's new keywords; gates, failures and briefs on the real code

**Files:**
- Modify: `tests/modules/workflow/application/services/test_agent_runner.py` (imports; `Touched`; `WiredRig`; `a_wired_rig`; the tests from
  `test_a_gate_failure_keeps_the_dispatchs_own_result` through `test_the_harness_names_come_from_the_launcher`)

**Interfaces:**
- Consumes (RC.49, in the file): `explore(*gates, **fields)`, `spec_phase(*gates, result=None)`, `ran_in`, `phases_in`,
  `attempts_in`, `phase_records_in`, `attempt_records_in`, `last_detail_in`, `reads_in`, `briefs_in`, `brief_at(rig, n)`,
  `attempt_at`, `result_at`, `not_json_at`, `CONTEXT_AT`, `SETTINGS_AT`, `INVALID_AT`, `PROMPT_AT_1`, `EXITS_0/2/3`.
- Produces: `a_wired_rig(stack, plays, *, folders, files, settings, role, clock, sleeper, stop, cancelled, source) -> WiredRig`;
  `WiredRig.clock: FakeClock` (the runner's clock); `Source(attempts, story, card, phase, headed)`; `SOURCE_RUN`,
  `SOURCE_AT`, `RECORDED_START`, `RUNS_DB`; `launches_in(rig) -> int`; `store_held_elsewhere()`; the fixture `one_try`;
  `Touched.made`.

- [ ] **Step 1: Record the ids**

```bash
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_agent_runner.py > /tmp/rc50-before.txt
tail -1 /tmp/rc50-before.txt
```

Expected: `125 tests collected`.

- [ ] **Step 2: Write the migrated tests**

In `tests/modules/workflow/application/services/test_agent_runner.py`, replace everything from the line
`def test_a_gate_failure_keeps_the_dispatchs_own_result():` up to, and not including, the line
`WAITING = replace(SETTINGS, max_limit_wait_hours=8)` with:

```python
def test_a_gate_failure_keeps_the_dispatchs_own_result(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(AgentPhaseFailed) as caught:
        rig.agent.run(explore(blocked, retry=None), CONTEXT_AT, RENDERED)

    assert (caught.value.outcome, caught.value.result) == (GF, PRODUCED)


def test_an_unbindable_gate_propagates_and_fails_the_phase(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(output_gate), CONTEXT_AT, RENDERED)

    assert ((caught.value.phase, caught.value.function, caught.value.parameter), launches_in(rig), attempts_in(rig),
            phases_in(rig), last_detail_in(rig)) == (
        ("explore", "output_gate", "provided_verification"), 1, [(1, S)], [("explore", S), ("explore", "failed")],
        "EngineError: phase 'explore', function 'output_gate', parameter 'provided_verification': no value for a"
        " required parameter (available: card, explore, repo_dir, result, worktree)")


def test_a_control_flow_signal_from_a_gate_propagates_unrecorded(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(ControlSignal):
        rig.agent.run(explore(signalling), CONTEXT_AT, RENDERED)

    assert (launches_in(rig), phases_in(rig)) == (1, [("explore", S)])


def cannot_start(error: OSError) -> Acts:
    """A launch whose process does not start: the launcher raises `error`."""

    def refuse() -> None:
        raise error

    return Acts(refuse)


def a_folder_at_the_prompt(rig: WiredRig) -> None:
    """Each attempt folder the runner makes holds a folder where its prompt file goes."""
    rig.touched.made = lambda folder: (folder / "prompt.txt").mkdir()


def a_file_at_the_attempt(rig: WiredRig) -> None:
    attempt_at(1).parent.mkdir(parents=True)
    attempt_at(1).write_text("in the way", encoding="utf-8")


def a_store_that_refuses_attempts(rig: WiredRig) -> None:
    """The run database aborts every insert of an attempt, as a failing constraint of it does."""
    with closing(sqlite3.connect(RUNS_DB)) as connection:
        connection.execute("CREATE TRIGGER on_fire BEFORE INSERT ON attempts"
                           " BEGIN SELECT RAISE(ABORT, 'the projection is on fire'); END")


def nothing_more(rig: WiredRig) -> None:
    return None


@pytest.mark.parametrize("plays, arrange, raised, then", [
    pytest.param((cannot_start(FileNotFoundError(2, "No such file or directory", "claude")),), nothing_more, LaunchFailed,
                 (1, [(1, S)], "LaunchFailed: FileNotFoundError: [Errno 2] No such file or directory: 'claude'"),
                 id="a launcher raising LaunchFailed"),
    pytest.param((cannot_start(OSError("the run directory went away")),), nothing_more, LaunchFailed,
                 (1, [(1, S)], "LaunchFailed: OSError: the run directory went away"), id="a launcher raising OSError"),
    pytest.param((Garbles(VALID),), a_folder_at_the_prompt, EngineError,
                 (0, [], f"EngineError: phase 'explore': cannot write the prompt to {PROMPT_AT_1}: IsADirectoryError:"
                         f" [Errno 21] Is a directory: '{PROMPT_AT_1}'"),
                 id="a prompt that cannot be written"),
    pytest.param((Garbles(VALID),), a_file_at_the_attempt, EngineError,
                 (0, [], f"EngineError: phase 'explore': cannot make the attempt folder {attempt_at(1)}: FileExistsError:"
                         f" [Errno 17] File exists: '{attempt_at(1)}'"),
                 id="an attempt folder that cannot be made"),
    pytest.param((Garbles(VALID),), a_store_that_refuses_attempts, sqlite3.IntegrityError,
                 (0, [], "IntegrityError: the projection is on fire"), id="a failing record_attempt"),
])
def test_run_raises(stack, plays, arrange, raised, then):
    rig = a_wired_rig(stack, plays)
    arrange(rig)

    with pytest.raises(raised):
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (launches_in(rig), attempts_in(rig), last_detail_in(rig)) == then
    assert (phases_in(rig), rig.agent.warnings) == ([("explore", S), ("explore", "failed")], [])


@pytest.mark.parametrize("context, settings, reason", [
    pytest.param({"card": CARD_ID}, SETTINGS_AT, WORKTREE_REASON, id="no worktree"),
    pytest.param({"card": CARD_ID, "worktree": None}, SETTINGS_AT, WORKTREE_REASON, id="a worktree of None"),
    pytest.param(CONTEXT_AT, replace(SETTINGS_AT, harness_map={"explorer": HarnessAssignment(harness="codex", model="o")}),
                 "role 'explorer' is routed to harness 'codex', which has no adapter (adapters: claude)",
                 id="an unknown harness from the map"),
])
def test_run_refuses_before_recording(stack, context, settings, reason):
    rig = a_wired_rig(stack, settings=settings)

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(passing), context, RENDERED)

    assert (caught.value.phase, caught.value.reason, phases_in(rig), attempts_in(rig), launches_in(rig),
            rig.touched.calls) == ("explore", reason, [], [], 0, [])


def test_a_role_that_does_not_load_records_nothing(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(RoleBundleError) as caught:
        rig.agent.run(explore(passing, role="nobody"), CONTEXT_AT, RENDERED)

    assert (caught.value.role, "no such role bundle" in str(caught.value), phases_in(rig), attempts_in(rig),
            launches_in(rig)) == ("nobody", True, [], [], 0)


@pytest.mark.parametrize("recorded", [
    pytest.param([(1, S), (1, OK)], id="from record_phase done"),
    pytest.param([(1, S)], id="from record_attempt"),
])
def test_a_busy_journal_propagates_without_a_failed_record(stack, one_try, recorded):
    held = ExitStack()
    locked = []

    def cancelled() -> bool:
        if locked:
            held.close()
        elif attempts_in(rig) == recorded:
            locked.append(True)
            held.enter_context(store_held_elsewhere())
        return False

    rig = a_wired_rig(stack, cancelled=cancelled)

    with held, pytest.raises(JournalBusy):
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (phases_in(rig), attempts_in(rig), launches_in(rig)) == ([("explore", S)], recorded, 1)


@pytest.mark.parametrize("role, phase, plays, contract", [
    pytest.param("coder", explore(passing, role="coder"), (Garbles(VALID),),
                 {"result_path": result_at(1), "result_model": CriticResult},
                 id="the prompt is the whole brief with its result contract"),
    pytest.param("coder", explore(role="coder", name="spec", result=None, retry=None), (EXITS_0,), {},
                 id="a result-less phase gets no result contract"),
    pytest.param("explorer", explore(passing), (Garbles(VALID),),
                 {"result_path": result_at(1), "result_model": CriticResult},
                 id="a role with no methodology still composes"),
])
def test_the_brief(stack, role, phase, plays, contract):
    rig = a_wired_rig(stack, plays, role=role)

    rig.agent.run(phase, CONTEXT_AT, RENDERED)

    assert (bool(rig.role.methodology), briefs_in(rig)) == (
        role == "coder", [append_feedback(compose_brief(rig.role, RENDERED, **contract), ())])


def test_the_brief_holds_its_parts_in_order(stack):
    rig = a_wired_rig(stack, role="coder")

    rig.agent.run(explore(passing, role="coder"), CONTEXT_AT, RENDERED)
    [prompt] = briefs_in(rig)
    marks = ["# Coder\n", f"\n{METHODOLOGY_HEADING_PREFIX}test-driven-development.md\n", "\n## The Iron Law\n",
             "\n## Red-Green-Refactor\n", "\n# phase: explore\n", f"\n{RESULT_HEADING}\n", f"\n{result_at(1)}\n"]

    assert [prompt.index(mark) for mark in marks] == sorted(prompt.index(mark) for mark in marks)


@pytest.mark.parametrize("phase, plays, keys", [
    pytest.param(explore(passing), (Garbles(VALID),),
                 ('"summary"', '"blockers"', '"required"', '"additionalProperties": false'),
                 id="an explore phase's CriticResult"),
    pytest.param(spec_phase(result=SpecResult), (Garbles(SPEC_VALID),), ('"path"', '"note"', '"additionalProperties": false'),
                 id="a spec phase's SpecResult"),
])
def test_the_result_contract_embeds_the_result_schema(stack, phase, plays, keys):
    rig = a_wired_rig(stack, plays)

    rig.agent.run(phase, CONTEXT_AT, RENDERED)
    contract = briefs_in(rig)[0].split(RESULT_HEADING, 1)[1]

    assert [key for key in keys if key not in contract] == []


def test_the_recorded_prompt_path_is_the_launchers(stack):
    rig = a_wired_rig(stack)

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)
    _phase, recorded = attempt_records_in(rig)[-1]
    [launch] = rig.w.agent.launches

    assert (recorded.prompt_path, launch.brief, launch.brief.read_text(encoding="utf-8")) == (
        PROMPT_AT_1, PROMPT_AT_1, append_feedback(brief_at(rig, 1), ()))


@pytest.mark.parametrize("phase, plays, index, feedback", [
    pytest.param(explore(passing), (Garbles(INVALID),), 0, (),
                 id="the first prompt carries no feedback and its own result path"),
    pytest.param(explore(passing), (Garbles(INVALID),), 1, (INVALID_AT,),
                 id="a retry carries the feedback after exactly one contract"),
    pytest.param(explore(passing, retry=Retry(3, RETRY.on)), (Garbles(NOT_JSON), Garbles(INVALID)), 2,
                 (not_json_at(1), Verdict.of_result_text(result_at(2), INVALID, CriticResult).detail),
                 id="a third attempt carries both blocks oldest first with one contract"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), (Garbles(NOT_JSON), EXITS_0, Garbles(VALID)), 2,
                 (not_json_at(1),), id="a redispatch after a schema retry keeps the one feedback block"),
])
def test_feedback_through_the_runner(stack, phase, plays, index, feedback):
    rig = a_wired_rig(stack, plays)

    ran_in(rig, phase)

    assert briefs_in(rig)[index] == append_feedback(brief_at(rig, index + 1), feedback)


def test_the_harness_names_come_from_the_launcher(stack):
    rig = a_wired_rig(stack)
    default = rig.w.app.ports.workflow.launcher.harnesses().default

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)
    _phase, recorded = attempt_records_in(rig)[0]
    [(_mode, argv, *_rest)] = rig.w.fakes.launcher.calls

    assert (recorded.dispatch.harness, recorded.dispatch.model, argv[0]) == (
        default, rig.role.policy.default_model[default], default)
```

Leave two blank lines before `WAITING = ...`.

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`
Expected: FAIL at collection with `NameError: name 'sqlite3' is not defined` (the `test_run_raises` table names it).

- [ ] **Step 4: Give the rig what they need**

Apply this patch to the top of the file (save it to a file outside the repository and `git apply --recount` it, or make the
same edits by hand):

```diff
--- a/tests/modules/workflow/application/services/test_agent_runner.py
+++ b/tests/modules/workflow/application/services/test_agent_runner.py
@@ -1,7 +1,9 @@
-from collections.abc import Iterable, Iterator, Sequence
-from contextlib import ExitStack
+import sqlite3
+from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
+from contextlib import ExitStack, closing, contextmanager
 from dataclasses import dataclass, replace
 from datetime import UTC, datetime, timedelta
+from functools import partial
 from pathlib import Path
 from typing import Any
 from unittest.mock import Mock, call
@@ -17,7 +19,9 @@
 from tests.fakes.fake_sleeper import FakeSleeper
 from tests.fakes.fake_stop_check import FakeStopCheck
 from tests.fakes.scripted_agent import Acts, Exits, Garbles, Play, TimesOut
-from tests.modules.workflow.application.wired import REPO, WT, Wired, running, wired
+from tests.modules.workflow.application.wired import BASE, BRANCH, REPO, WT, Wired, running, wired
+from unlit.bootstrap import app as bootstrap
+from unlit.bootstrap.runstore_run_records import Run, StoryRun, SubtaskRun
 from unlit.kernel.limits import LimitHit
 from unlit.kernel.stop import StopSignal
 from unlit.modules.workflow.application.logic.adoption import declined_warning, reused_warning
@@ -42,7 +46,6 @@
     Adopted,
     Dispatch,
     HarnessAssignment,
-    HarnessNames,
     ProcessEnd,
     RunnerSettings,
     Target,
@@ -58,7 +61,14 @@
     RoleBundleError,
     WalkCancelled,
 )
-from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask
+from unlit.modules.workflow.domain.journal import (
+    AttemptRecord,
+    AttemptStatus,
+    PhaseRecord,
+    RecordedPhase,
+    RecordedRun,
+    RecordedSubtask,
+)
 from unlit.modules.workflow.domain.phases import AgentPhase, Retry
 from unlit.modules.workflow.domain.prompt import RenderedPrompt
 from unlit.modules.workflow.domain.results import CriticResult, ExploreResult, SpecResult
@@ -264,8 +274,13 @@
 RUN_ID = "run-1"
 RUN_AT = DATA / "unlit" / "runs" / RUN_ID
 CARD_AT = RUN_AT / CARD_ID
+SOURCE_RUN = "r0"
+SOURCE_AT = DATA / "unlit" / "runs" / SOURCE_RUN / CARD_ID
+RECORDED_START = NOW - timedelta(days=1)
+RUNS_DB = DATA / "unlit" / "runs.db"
 CONTEXT_AT = {"card": CARD_ID, "worktree": WT, "repo_dir": REPO}
-SETTINGS_AT = replace(SETTINGS, run_folder=RUN_AT)
+SETTINGS_AT = RunnerSettings(story_id=STORY, card_id=CARD_ID, run_folder=RUN_AT, launcher_mode="direct",
+                             harness_timeout=45.0)
 EXITS_0 = Exits(0, "")
 EXITS_2 = Exits(2, "")
 EXITS_3 = Exits(3, "")
@@ -306,10 +321,12 @@
 
 class Touched:
     """The real dispatch files of the wired program as the runner sees them: `calls` holds `(name, path)` of each call,
-    in order, noted before the real call. It answers what the real dispatch files answer."""
+    in order, noted before the real call. It answers what the real dispatch files answer. `made`, when set, is called with
+    each folder once the real call made it."""
 
     def __init__(self, files: DispatchFiles) -> None:
         self.files = files
+        self.made: Callable[[Path], None] | None = None
         self.calls: list[tuple[str, Path]] = []
 
     def is_folder(self, path: Path) -> bool:
@@ -331,12 +348,40 @@
     def make_folder(self, path: Path) -> None:
         self.calls.append(("make_folder", path))
         self.files.make_folder(path)
+        if self.made is not None:
+            self.made(path)
 
 
 @pytest.fixture
 def stack() -> Iterator[ExitStack]:
     with ExitStack() as held:
         yield held
+
+
+@pytest.fixture
+def one_try(monkeypatch: pytest.MonkeyPatch) -> None:
+    """The run store of every program built in the test gives up a busy write after one try."""
+    monkeypatch.setattr(bootstrap, "BusyRetry", partial(bootstrap.BusyRetry, attempts=1))
+
+
+@contextmanager
+def store_held_elsewhere() -> Iterator[None]:
+    """For the block, a second connection holds the write lock of the run database, as another process holds it."""
+    with closing(sqlite3.connect(RUNS_DB, isolation_level=None)) as connection:
+        connection.execute("BEGIN IMMEDIATE")
+        yield
+
+
+@dataclass(frozen=True)
+class Source:
+    """What the run `SOURCE_RUN` has on record: the phase `phase` of the card `card` of the story `story`, done, with
+    `attempts` as `(number, status)`; without `headed`, no run, story or subtask is on record above it."""
+
+    attempts: tuple[tuple[int, AttemptStatus], ...] = ((1, "ok"),)
+    story: str = STORY
+    card: str = CARD_ID
+    phase: str = "explore"
+    headed: bool = True
 
 
 @dataclass
@@ -345,21 +390,54 @@
     w: Wired
     touched: Touched
     role: RoleBundle
+    clock: FakeClock
 
 
 def a_wired_rig(stack: ExitStack, plays: Sequence[Play] = (Garbles(VALID),), *, folders: Iterable[Path] = (),
-                settings: RunnerSettings = SETTINGS_AT) -> WiredRig:
-    w = wired(now=NOW, plays={"explore": plays})
+                files: Mapping[Path, str] | None = None, settings: RunnerSettings = SETTINGS_AT, role: str = "explorer",
+                clock: FakeClock | None = None, sleeper: FakeSleeper | None = None, stop: StopSignal | None = None,
+                cancelled: Callable[[], bool] | None = None, source: Source | None = None) -> WiredRig:
+    w = wired(now=NOW, plays={"explore": plays}, sleeper=sleeper)
+    ports = w.app.ports.workflow
+    if source is not None:
+        _recorded(w, source)
     place = stack.enter_context(running(w, RUN_ID))
     assert place.folder == RUN_AT
     for folder in folders:
         folder.mkdir(parents=True)
-    ports = w.app.ports.workflow
+    for path, text in (files or {}).items():
+        path.parent.mkdir(parents=True, exist_ok=True)
+        path.write_text(text, encoding="utf-8")
+    clock = w.fakes.clock if clock is None else clock
+    w.fakes.sleeper.clock = clock
     touched = Touched(ports.dispatch_files)
     agent = AgentRunnerService(roles=ports.roles, launcher=ports.launcher, journal=ports.journal,
-                               attempts=AttemptService(touched), gates=GateEvaluationService(), clock=w.fakes.clock,
-                               settings=settings, sleeper=w.fakes.sleeper, stop=StopSignal(), recorded=ports.recorded)
-    return WiredRig(agent, w, touched, ports.roles.load("explorer"))
+                               attempts=AttemptService(touched), gates=GateEvaluationService(), clock=clock,
+                               settings=settings, sleeper=w.fakes.sleeper, stop=StopSignal() if stop is None else stop,
+                               recorded=ports.recorded, cancelled=cancelled)
+    return WiredRig(agent, w, touched, ports.roles.load(role), clock)
+
+
+def _recorded(w: Wired, source: Source) -> None:
+    """Record `source` as the run `SOURCE_RUN`, through the real run records and the real journal, in a hold of it."""
+    records, ports = w.app.ports.runs.records, w.app.ports.workflow
+    role = ports.roles.load("explorer")
+    with running(w, SOURCE_RUN):
+        if source.headed:
+            records.record_run(Run(id=SOURCE_RUN, workflow="task", repo_dir=REPO, base_branch=BASE, branch_prefix="m1"))
+            records.record_story(StoryRun(card_id=source.story, title="A story", level=0))
+            records.record_subtask(source.story, SubtaskRun(card_id=source.card, branch=BRANCH, base_branch=BASE,
+                                                            worktree_path=WT))
+        ports.journal.record_phase(source.story, source.card, PhaseRecord(source.phase, "agent", "done", RECORDED_START,
+                                                                          RECORDED_START, None))
+        for n, status in source.attempts:
+            folder = SOURCE_AT / f"explore.{n}"
+            dispatch = build_dispatch(target=Target("claude", role.policy.default_model["claude"]), role=role, cwd=WT,
+                                      prompt_path=folder / "prompt.txt", attempt_dir=folder, timeout=45.0)
+            ended = status != S
+            ports.journal.record_attempt(source.story, source.card, source.phase, AttemptRecord(
+                n, dispatch, status, 0 if ended else None, 1.25 if ended else None, folder / "prompt.txt",
+                dispatch.result_path, folder / STDOUT_NAME))
 
 
 def ran_in(rig: WiredRig, phase: AgentPhase, context=CONTEXT_AT):
@@ -411,6 +489,10 @@
 
 def reads_in(rig: WiredRig) -> list[Path]:
     return [path for name, path in rig.touched.calls if name == "read_text"]
+
+
+def launches_in(rig: WiredRig) -> int:
+    return len(rig.w.fakes.launcher.calls)
 
 
 def briefs_in(rig: WiredRig) -> list[str]:
```

- [ ] **Step 5: Run the file**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py && uv run ruff check tests/modules/workflow/application/services/test_agent_runner.py`
Expected: `125 passed`, `All checks passed!`.

- [ ] **Step 6: See the rows fail for the right reason**

Make each flip on its own, run `timeout 120 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py -k "<k>"`, read the failure, put the line back.

| `-k` | Flip | The failure shows |
|---|---|---|
| `run_raises` | `"LaunchFailed: OSError: the run directory went away"` to `"X"` | `'LaunchFailed: OSError: the run directory went away' != 'X'`, one row |
| `run_raises` | `f" [Errno 21] Is a directory: '{PROMPT_AT_1}'"` to `"X"` | `cannot write the prompt to ...: IsADirectoryError: [Errno 21]`, one row |
| `run_raises` | `f" [Errno 17] File exists: '{attempt_at(1)}'"` to `"X"` | `cannot make the attempt folder ...: FileExistsError: [Errno 17]`, one row |
| `run_raises` | `(0, [], "IntegrityError: the projection is on fire")` to `(0, [], "X")` | `'IntegrityError: the projection is on fire' != 'X'`, one row |
| `run_refuses` | `which has no adapter (adapters: claude)"` to `X"` | the codex refusal with `(adapters: claude)`, one row |
| `role_that_does_not_load` | `("nobody", True, [], [], 0)` to `("nobody", False, [], [], 0)` | `True != False` |

Then check the busy rows against the runner itself: in `unlit/modules/workflow/application/services/agent_runner.py` change
`except (JournalBusy, LimitWaitInterrupted):` to `except LimitWaitInterrupted:`, and run `-k "busy_journal_propagates_without"`.
Expected: both rows fail with `[('explore', 'started'), ('explore', 'failed')] != [('explore', 'started')]`. Undo it with
`git checkout unlit/modules/workflow/application/services/agent_runner.py`.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "tests(workflow): the agent runner's gates, failures and briefs run the real code" -m "Code wins: a launcher's OSError reaches the runner as LaunchFailed, as the real harness answers it; a refused attempt row leaves nothing on record; the brief rows that need a methodology run on the shipped coder bundle." -m "Plan-Hash: <the value of the brief's plan_hash section>"
```

---

### Task 2: The usage-limit waits on the real code

**Files:**
- Modify: `tests/modules/workflow/application/services/test_agent_runner.py` (from `WAITING = ...` through `test_a_stop_interrupts_the_wait`)

**Interfaces:**
- Consumes (Task 1): `a_wired_rig(..., settings=, clock=, sleeper=, stop=)`, `WiredRig.clock`, `launches_in`.
- Produces: nothing a later task uses.

- [ ] **Step 1: Write the migrated tests**

Replace everything from the line `WAITING = replace(SETTINGS, max_limit_wait_hours=8)` up to, and not including, the line
`SOURCE_RUN = "r0"` that stands below `test_a_stop_interrupts_the_wait` (not the one near the top of the file) with:

```python
WAITING = replace(SETTINGS_AT, max_limit_wait_hours=8)
SESSION_RESET = NOW + timedelta(hours=1, minutes=30)
LATER_RESET = NOW + timedelta(hours=4)
WEEKLY_RESET = NOW + timedelta(days=2)
UNTIL = SESSION_RESET + timedelta(seconds=60)
SESSION_LINE = "You've hit your session limit · resets 3:37am (UTC)"
LATER_LINE = "You've hit your session limit · resets 6:07am (UTC)"
WEEKLY_LINE = "You've hit your weekly limit · resets Dec 5 at 2:07am (UTC)"
UNKNOWN_LINE = "You've hit your session limit"


def limited(line: str) -> Exits:
    """A launch the usage limit ends: the agent prints `line` and exits 1."""
    return Exits(1, f"{line}\n")


def past_the_reset() -> FakeClock:
    """The runner's clock two hours on, past `SESSION_RESET`, while the limit was read at `NOW`: the machine slept between
    the two."""
    return FakeClock(NOW + timedelta(hours=2))


class StoppingSleeper(FakeSleeper):
    """A sleeper that triggers `stop` for the story on its `at`-th sleep."""

    def __init__(self, stop: StopSignal, at: int) -> None:
        super().__init__()
        self.stop = stop
        self.at = at

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        if len(self.sleeps) == self.at:
            self.stop.trigger(STORY)


def test_a_limit_hit_waits_for_the_reset_then_dispatches_again(stack):
    rig = a_wired_rig(stack, (limited(SESSION_LINE), Garbles(VALID)), settings=WAITING)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    sleeps = rig.w.fakes.sleeper.sleeps
    assert (result, launches_in(rig), rig.clock.now(), max(sleeps) <= LIMIT_POLL, sum(sleeps), attempts_in(rig),
            rig.agent.warnings) == (
        PRODUCED, 2, UNTIL, True, 5460.0, [(1, S), (1, HE), (2, S), (2, OK)],
        [waited_warning("explore", 1, "session", UNTIL)])


def test_the_limit_wait_is_recorded_on_the_phase(stack):
    rig = a_wired_rig(stack, (limited(SESSION_LINE), Garbles(VALID)), settings=WAITING)

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert phase_records_in(rig) == [
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "started", NOW, None, waiting_detail(UNTIL, "session")),
        PhaseRecord("explore", "agent", "started", NOW, None, None),
        PhaseRecord("explore", "agent", "done", NOW, UNTIL, None),
    ]


@pytest.mark.parametrize("phase, plays, given, then", [
    pytest.param(explore(passing, retry=None),
                 (limited(SESSION_LINE), EXITS_3, limited(LATER_LINE), Garbles(VALID)), {"settings": WAITING},
                 (PRODUCED, 4, 14460.0, LATER_RESET + timedelta(seconds=60)),
                 id="a limit hit spends neither the retry budget nor the free redispatch"),
    pytest.param(explore(passing), (limited(SESSION_LINE), Garbles(VALID)),
                 {"settings": replace(SETTINGS_AT, max_limit_wait_hours=1.6)},
                 (PRODUCED, 2, 5460.0, UNTIL), id="a cap above the wait still waits"),
    pytest.param(explore(passing), (limited(UNKNOWN_LINE), Garbles(VALID)), {"settings": WAITING},
                 (PRODUCED, 2, 900.0, NOW + timedelta(seconds=900)), id="an unknown reset backs off a fixed time"),
    pytest.param(explore(passing), (limited(SESSION_LINE), Garbles(VALID)), {"settings": WAITING, "late": True},
                 (PRODUCED, 2, 0, NOW + timedelta(hours=2)),
                 id="a reset already past dispatches again without sleeping"),
])
def test_limit_waits(stack, phase, plays, given, then):
    rig = a_wired_rig(stack, plays, settings=given["settings"], clock=past_the_reset() if given.get("late") else None)

    result = rig.agent.run(phase, CONTEXT_AT, RENDERED)

    assert (result, launches_in(rig), sum(rig.w.fakes.sleeper.sleeps), rig.clock.now()) == then


@pytest.mark.parametrize("plays, given, then", [
    pytest.param((limited(WEEKLY_LINE),), {"settings": WAITING},
                 (f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): {WEEKLY_LINE}; that is 48.0h away, over"
                  " --max-limit-wait 8h", 1, 0),
                 id="a reset beyond the cap escalates naming the reset time"),
    pytest.param((limited(WEEKLY_LINE), Garbles(VALID)), {"settings": replace(WAITING, max_limit_wait_hours=0)},
                 (f"usage limit hit (weekly, resets at {WEEKLY_RESET.isoformat()}): {WEEKLY_LINE}; waiting is disabled"
                  " (--max-limit-wait 0)", 1, 0),
                 id="a cap of zero never waits"),
    pytest.param((limited(SESSION_LINE), Garbles(VALID)), {"settings": SETTINGS_AT},
                 (f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): {SESSION_LINE}; waiting is disabled"
                  " (--max-limit-wait 0)", 1, 0),
                 id="by default a limit hit escalates at once"),
    pytest.param((limited(UNKNOWN_LINE),), {"settings": WAITING},
                 (f"usage limit hit (session, reset time unknown): {UNKNOWN_LINE}; the limit was still hit after 4 waits",
                  5, 3600.0),
                 id="an unknown reset that keeps coming back escalates"),
    pytest.param((limited(SESSION_LINE),), {"settings": WAITING, "late": True},
                 (f"usage limit hit (session, resets at {SESSION_RESET.isoformat()}): {SESSION_LINE}; the limit was still"
                  " hit after 6 waits", 7, 0),
                 id="a limit hit after six waits escalates"),
])
def test_a_limit_hit_escalates(stack, plays, given, then):
    rig = a_wired_rig(stack, plays, settings=given["settings"], clock=past_the_reset() if given.get("late") else None)

    with pytest.raises(AgentPhaseFailed) as caught:
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    detail, launches, slept = then
    last = phase_records_in(rig)[-1]
    assert (caught.value.outcome, caught.value.detail, caught.value.result, launches_in(rig),
            sum(rig.w.fakes.sleeper.sleeps), last.status, last.detail) == (
        HE, detail, None, launches, slept, "failed", detail)


def test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path(stack):
    rig = a_wired_rig(stack, (Exits(3, "the harness crashed\n"), Garbles(VALID)), settings=WAITING)

    result = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    assert (result, rig.agent.warnings, rig.w.fakes.sleeper.sleeps) == (
        PRODUCED, [redispatched(1, "the harness exited 3")], [])


@pytest.mark.parametrize("stopped_at", [
    pytest.param(3, id="a stop during the wait interrupts it without failing the phase"),
    pytest.param(0, id="a stop already requested interrupts before any sleep"),
])
def test_a_stop_interrupts_the_wait(stack, stopped_at):
    stop = StopSignal()
    if stopped_at == 0:
        stop.trigger(STORY)
    rig = a_wired_rig(stack, (limited(SESSION_LINE), Garbles(VALID)), settings=WAITING, stop=stop,
                      sleeper=StoppingSleeper(stop, stopped_at))

    with pytest.raises(LimitWaitInterrupted) as caught:
        rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    last = phase_records_in(rig)[-1]
    assert (caught.value.phase, launches_in(rig), len(rig.w.fakes.sleeper.sleeps), (last.status, last.detail),
            [status for _name, status in phases_in(rig) if status == "failed"], attempts_in(rig)) == (
        "explore", 1, stopped_at, (S, INTERRUPTED_DETAIL), [], [(1, S), (1, HE)])
```

Leave two blank lines before `SOURCE_RUN = "r0"`. Delete the import `from unlit.kernel.limits import LimitHit`, which
nothing names now.

- [ ] **Step 2: Run the file**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py && uv run ruff check tests/modules/workflow/application/services/test_agent_runner.py`
Expected: `125 passed`, `All checks passed!`.

- [ ] **Step 3: See the rows fail for the right reason**

One flip at a time, as in Task 1:

| `-k` | Flip | The failure shows |
|---|---|---|
| `limit_waits` | `(PRODUCED, 2, 0, NOW + timedelta(hours=2))` to `(PRODUCED, 3, 0, NOW + timedelta(hours=2))` | `2 != 3`, one row |
| `limit_waits` | `(PRODUCED, 4, 14460.0,` to `(PRODUCED, 4, 1.0,` | `14460.0 != 1.0`, one row |
| `limit_hit_escalates` | `" hit after 6 waits", 7, 0)` to `" hit after 6 waits", 6, 0)` | `7 != 6`, one row |
| `stop_interrupts` | `(S, INTERRUPTED_DETAIL), []` to `(S, None), []` | `'usage-limit wait interrupted by a stop request'`, both rows |

- [ ] **Step 4: Commit**

```bash
git add tests/modules/workflow/application/services/test_agent_runner.py
git commit -m "tests(workflow): the agent runner's usage-limit waits run the real code" -m "Each limit is a line the real harness reads from the agent's log. The real parser never answers a reset already past, so those two rows give the runner a clock two hours on." -m "Plan-Hash: <the value of the brief's plan_hash section>"
```

---

### Task 3: Adoption, cancellation and own steps on the real code; the old builder goes

**Files:**
- Modify: `tests/modules/workflow/application/services/test_agent_runner.py` (from the lower `SOURCE_RUN = "r0"` to the end; the old
  builder and its constants)
- Delete: `tests/fakes/fake_stop_check.py`, `tests/modules/workflow/application/ports/test_stop_check.py`
- Modify: `tests/architecture/test_fakes_are_edges.py:41-53`
- Modify: `docs/project/engine-test-map/test_dispatch.md:74` and `:272-273`

**Interfaces:**
- Consumes (Task 1): `Source`, `SOURCE_RUN`, `SOURCE_AT`, `RECORDED_START`, `store_held_elsewhere`, `one_try`,
  `a_wired_rig(..., files=, source=, cancelled=, role=)`, `launches_in`.
- Produces: nothing.

- [ ] **Step 1: Write the migrated tests**

Replace everything from the lower `SOURCE_RUN = "r0"` (the line below `test_a_stop_interrupts_the_wait`) to the end of the
file with:

```python
OTHER_STORY = "5e6f7a8b"
OTHER_CARD = "0c1d2e3f"


def source_result(n: int) -> Path:
    return SOURCE_AT / f"explore.{n}" / "result.json"


def on_disk(*numbers: int, text: str = VALID) -> dict[Path, str]:
    return {source_result(n): text for n in numbers}


def adopted_record(name: str = "explore") -> PhaseRecord:
    return PhaseRecord(name, "agent", "done", RECORDED_START, NOW, None)


def reused(n: int, phase: str = "explore") -> str:
    return reused_warning(phase, n, SOURCE_RUN)


def declined(n: int | None, why: str) -> str:
    return declined_warning("explore", n, SOURCE_RUN, why)


OK_OK_HE = Source(((1, OK), (2, OK), (3, HE)))
NOTHING = (None, [], [], [])


@pytest.mark.parametrize("phase, source, files, floor, then", [
    pytest.param(explore(passing), Source(), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [reused(1)], [source_result(1)]),
                 id="the recorded result is returned without dispatching"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 0,
                 (Adopted(PRODUCED, 2, SOURCE_RUN), [adopted_record()], [reused(2)], [source_result(2)]),
                 id="the highest ok attempt above floor 0"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 1,
                 (Adopted(PRODUCED, 2, SOURCE_RUN), [adopted_record()], [reused(2)], [source_result(2)]),
                 id="the highest ok attempt above floor 1"),
    pytest.param(explore(passing), OK_OK_HE, on_disk(1, 2, 3), 2, NOTHING, id="nothing above floor 2"),
    pytest.param(explore(passing), Source(), on_disk(1), 1, NOTHING,
                 id="an attempt at or below the floor is not adopted"),
    pytest.param(explore(passing), Source(((1, S),)), on_disk(1), 0, NOTHING,
                 id="an orphaned started attempt is never adopted"),
    pytest.param(explore(passing), Source(((1, HE),)), on_disk(1), 0, NOTHING,
                 id="a harness_error attempt is never adopted"),
    pytest.param(explore(passing), Source(phase="spec"), on_disk(1), 0, NOTHING,
                 id="a phase the source run never recorded adopts nothing"),
    pytest.param(explore(passing), Source(card=OTHER_CARD), on_disk(1), 0, NOTHING,
                 id="a card the source run never recorded adopts nothing"),
    pytest.param(explore(passing), Source(story=OTHER_STORY), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [reused(1)], [source_result(1)]),
                 id="the card under another story is adopted"),
    pytest.param(spec_phase(), Source(phase="spec"), {}, 0,
                 (Adopted(None, 1, SOURCE_RUN), [adopted_record("spec")], [reused(1, "spec")], []),
                 id="a phase without a result model adopts None"),
    pytest.param(explore(warning), Source(), on_disk(1), 0,
                 (Adopted(PRODUCED, 1, SOURCE_RUN), [adopted_record()], [WARNED, reused(1)], [source_result(1)]),
                 id="a gate warning does not stop the adoption"),
])
def test_adopt(stack, phase, source, files, floor, then):
    rig = a_wired_rig(stack, files=files, source=source)

    adopted = rig.agent.adopt(phase, CONTEXT_AT, source_run=SOURCE_RUN, floor=floor)

    assert (adopted, phase_records_in(rig), rig.agent.warnings, reads_in(rig), attempts_in(rig), launches_in(rig)) == (
        *then, [], 0)


@pytest.mark.parametrize("phase, source, files, then", [
    pytest.param(explore(passing), Source(), {},
                 declined(1, f"the harness wrote no result file at {source_result(1)}"), id="a deleted result declines"),
    pytest.param(explore(passing), Source(), on_disk(1, text=NOT_JSON),
                 declined(1, Verdict.of_result_text(source_result(1), NOT_JSON, CriticResult).detail),
                 id="a result that is not JSON declines"),
    pytest.param(explore(passing), Source(), on_disk(1, text=INVALID),
                 declined(1, Verdict.of_result_text(source_result(1), INVALID, CriticResult).detail),
                 id="a result the model refuses declines"),
    pytest.param(explore(blocked), Source(), on_disk(1), declined(1, BLOCKED), id="a gate that fails now declines"),
    pytest.param(explore(raising), Source(), on_disk(1), declined(1, RAISED), id="a gate that raises now declines"),
    pytest.param(explore(passing), Source(headed=False), on_disk(1),
                 declined(None, "its events cannot be read: JournalError: journal line 2 is a phase_upsert but no run_upsert"
                                " preceded it: the head of the journal is missing"),
                 id="an unreadable source run declines"),
    pytest.param(explore(passing), None, {}, declined(None, "its events cannot be read: JournalError: run 'r0' has no events"),
                 id="a source run with no events declines"),
])
def test_adopt_declines(stack, phase, source, files, then):
    rig = a_wired_rig(stack, files=files, source=source)

    adopted = rig.agent.adopt(phase, CONTEXT_AT, source_run=SOURCE_RUN, floor=0)

    assert (adopted, rig.agent.warnings, phases_in(rig), attempts_in(rig), launches_in(rig)) == (None, [then], [], [], 0)


@pytest.mark.parametrize("phase, busy, raised", [
    pytest.param(explore(output_gate), False, EngineError, id="an unbindable gate raises and records nothing"),
    pytest.param(explore(passing), True, JournalBusy, id="a busy journal on the done record propagates and warns nothing"),
])
def test_adopt_propagates(stack, one_try, phase, busy, raised):
    rig = a_wired_rig(stack, files=on_disk(1), source=Source())
    if busy:
        stack.enter_context(store_held_elsewhere())

    with pytest.raises(raised):
        rig.agent.adopt(phase, CONTEXT_AT, source_run=SOURCE_RUN, floor=0)

    assert (phases_in(rig), attempts_in(rig), rig.agent.warnings, launches_in(rig), reads_in(rig)) == (
        [], [], [], 0, [source_result(1)])


@pytest.mark.parametrize("cancel_at, phases, attempts, launches", [
    pytest.param("launch", [("explore", S)], [(1, S)], 1,
                 id="a launch that ends after the call was cancelled records nothing and is not redispatched"),
    pytest.param("start", [], [], 0, id="a call cancelled before it started records and launches nothing"),
])
def test_a_cancelled_call_stops_the_runner(stack, cancel_at, phases, attempts, launches):
    cancelled = {"now": cancel_at == "start"}
    rig = a_wired_rig(stack, (Acts(lambda: cancelled.update(now=True), EXITS_2),), cancelled=lambda: cancelled["now"])

    with pytest.raises(WalkCancelled):
        rig.agent.run(explore(passing, retry=None), CONTEXT_AT, RENDERED)

    assert (phases_in(rig), attempts_in(rig), launches_in(rig), rig.agent.warnings) == (phases, attempts, launches, [])


OWN_PROMPT = "# Security\n\nLook for secrets in the diff.\n"
INSTRUCTIONS = "Report every finding, however small."


def security(**fields) -> AgentPhase:
    return AgentPhase(**{"name": "security", "role": "security", "inputs": (), "result": CriticResult,
                         "prompt": OWN_PROMPT, **fields})


def test_an_own_prompt_is_the_briefs_first_part_and_its_notes_follow(stack):
    rig = a_wired_rig(stack, role="reviewer")
    notes = engine_notes(("one_shot", "trailer"))

    rig.agent.run(security(instructions=INSTRUCTIONS, notes=("one_shot", "trailer")), CONTEXT_AT, RENDERED)

    own = RoleBundle(name="security", system=OWN_PROMPT, policy=rig.role.policy)
    [prompt] = briefs_in(rig)
    assert prompt == append_feedback(compose_brief(own, RENDERED, result_path=result_at(1, "security"),
                                                   result_model=CriticResult, instructions=INSTRUCTIONS, notes=notes), ())
    assert (prompt.startswith(OWN_PROMPT), INSTRUCTIONS_HEADING + "\n" + INSTRUCTIONS in prompt) == (True, True)
    assert prompt.index(RENDERED.text.strip("\n")) < prompt.index(notes) < prompt.index(RESULT_HEADING)
    _phase, recorded = attempt_records_in(rig)[0]
    assert (recorded.dispatch.role, recorded.dispatch.model) == ("security", rig.role.policy.default_model["claude"])


def test_an_own_prompt_leaves_out_the_bundles_methodology(stack):
    rig = a_wired_rig(stack, role="coder")

    rig.agent.run(security(role="coder"), CONTEXT_AT, RENDERED)

    [prompt] = briefs_in(rig)
    assert (bool(rig.role.methodology), prompt.startswith(OWN_PROMPT), METHODOLOGY_HEADING_PREFIX in prompt) == (
        True, True, False)


@pytest.mark.parametrize("settings, model", [
    pytest.param(SETTINGS_AT, "claude-opus-5-5", id="the step's model on the default harness"),
    pytest.param(replace(SETTINGS_AT, harness_map={"security": HarnessAssignment(harness="claude", model="mapped-model")}),
                 "mapped-model", id="a harness_map entry for the role still wins"),
])
def test_an_own_step_with_a_model_is_dispatched_on_it(stack, settings, model):
    rig = a_wired_rig(stack, settings=settings)

    rig.agent.run(security(model="claude-opus-5-5"), CONTEXT_AT, RENDERED)

    [(_mode, argv, *_rest)] = rig.w.fakes.launcher.calls
    assert argv[:3] == ["claude", "--model", model]


@pytest.mark.parametrize("limit, overrides, timeout", [
    pytest.param(timedelta(minutes=90), {}, 5400.0, id="the step's limit is its launcher timeout"),
    pytest.param(timedelta(minutes=90), {"explore": 300.0}, 300.0, id="the run's entry for the phase wins"),
    pytest.param(None, {}, 45.0, id="with neither, the run default"),
])
def test_a_steps_limit_is_its_launcher_timeout_unless_the_run_names_the_phase(stack, limit, overrides, timeout):
    rig = a_wired_rig(stack, settings=replace(SETTINGS_AT, harness_timeouts=overrides))

    rig.agent.run(explore(passing, limit=limit), CONTEXT_AT, RENDERED)

    assert [launched for _mode, _argv, _cwd, launched, _log, _handle in rig.w.fakes.launcher.calls] == [timeout]


def test_an_unknown_note_fails_the_phase(stack):
    rig = a_wired_rig(stack)

    with pytest.raises(EngineError) as caught:
        rig.agent.run(explore(passing, notes=("nonsense",)), CONTEXT_AT, RENDERED)

    assert caught.value.reason.startswith("names no engine note: 'nonsense'; the notes are: one_shot, ")
    assert (phases_in(rig), last_detail_in(rig), launches_in(rig)) == (
        [("explore", S), ("explore", "failed")], f"EngineError: {caught.value}", 0)
```

- [ ] **Step 2: Delete the old builder**

Nothing names it now. Apply this patch as in Task 1:

```diff
--- a/tests/modules/workflow/application/services/test_agent_runner.py
+++ b/tests/modules/workflow/application/services/test_agent_runner.py
@@ -6,18 +6,12 @@
 from functools import partial
 from pathlib import Path
 from typing import Any
-from unittest.mock import Mock, call
 
 import pytest
 
 from tests.fakes.edges import DATA
-from tests.fakes.fake_agent_launcher import FakeAgentLauncher
 from tests.fakes.fake_clock import FakeClock
-from tests.fakes.fake_dispatch_files import FakeDispatchFiles
-from tests.fakes.fake_recorded_runs import FakeRecordedRuns
-from tests.fakes.fake_role_files import FakeRoleFiles
 from tests.fakes.fake_sleeper import FakeSleeper
-from tests.fakes.fake_stop_check import FakeStopCheck
 from tests.fakes.scripted_agent import Acts, Exits, Garbles, Play, TimesOut
 from tests.modules.workflow.application.wired import BASE, BRANCH, REPO, WT, Wired, running, wired
 from unlit.bootstrap import app as bootstrap
@@ -35,7 +29,6 @@
 from unlit.modules.workflow.application.logic.engine_notes import engine_notes
 from unlit.modules.workflow.application.logic.limit_wait import INTERRUPTED_DETAIL, waited_warning, waiting_detail
 from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles
-from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
 from unlit.modules.workflow.application.services.agent_runner import AgentRunnerService
 from unlit.modules.workflow.application.services.attempt_service import AttemptService
 from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
@@ -45,7 +38,6 @@
     Adopted,
     Dispatch,
     HarnessAssignment,
-    ProcessEnd,
     RunnerSettings,
     Target,
     Verdict,
@@ -56,38 +48,19 @@
     JournalBusy,
     LaunchFailed,
     LimitWaitInterrupted,
-    RecordedRunUnreadable,
     RoleBundleError,
     WalkCancelled,
 )
-from unlit.modules.workflow.domain.journal import (
-    AttemptRecord,
-    AttemptStatus,
-    PhaseRecord,
-    RecordedPhase,
-    RecordedRun,
-    RecordedSubtask,
-)
+from unlit.modules.workflow.domain.journal import AttemptRecord, AttemptStatus, PhaseRecord
 from unlit.modules.workflow.domain.phases import AgentPhase, Retry
 from unlit.modules.workflow.domain.prompt import RenderedPrompt
 from unlit.modules.workflow.domain.results import CriticResult, ExploreResult, SpecResult
-from unlit.modules.workflow.domain.roles import Policy, RoleBundle
+from unlit.modules.workflow.domain.roles import RoleBundle
 
 NOW = datetime(2026, 12, 3, 2, 7, tzinfo=UTC)
 STORY = "2143808b"
 CARD_ID = "bf8e415b"
-RUN = Path("/data/unlit/runs/r1")
-CARD = RUN / CARD_ID
-WORKTREE = Path("/work/tree")
-CONTEXT = {"card": CARD_ID, "worktree": WORKTREE, "repo_dir": Path("/work")}
 RENDERED = RenderedPrompt(phase="explore", text="# phase: explore\n# role: explorer\n", sections=(("card", "{}"),))
-METHODOLOGY = "# Test-driven development\n\n## the loop\n\nRed, green, refactor.\n"
-POLICY = Policy(allowed_tools=["Read"], default_model={"fake": "fake-model", "codex": "codex-model"}, max_attempts=2)
-EXPLORER = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY,
-                      methodology={"test-driven-development.md": METHODOLOGY})
-BARE = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY)
-BROKEN_ROLE = RoleBundleError("system.md is empty", role="explorer", path=Path("/roles/explorer/system.md"))
-SETTINGS = RunnerSettings(story_id=STORY, card_id=CARD_ID, run_folder=RUN, launcher_mode="direct", harness_timeout=45.0)
 RETRY = Retry(2, ("schema_invalid", "gate_failed"))
 
 VALID = '{"blockers": false, "reason": null, "summary": "explored the tree"}'
@@ -102,38 +75,13 @@
 EXPLORED = {"refused": False, "reason": None, "summary": "explored the tree",
             "verification": {"full_suite": ["uv run pytest -q"], "typecheck": "", "lint": []}}
 
-CLEAN = ProcessEnd(0, False, 1.25, None)
-EXIT_2 = ProcessEnd(2, False, 1.25, None)
-EXIT_3 = ProcessEnd(3, False, 1.25, None)
 TIMED_OUT = "the harness timed out and was killed after 1.2s"
-LAUNCH_FAILED = LaunchFailed("FileNotFoundError", "[Errno 2] No such file or directory: 'claude'")
-BUSY = JournalBusy("the journal gave up after 5 attempt(s)")
 WORKTREE_REASON = ("cannot dispatch: the context has no worktree to run the harness in (the worktree phase runs before"
                    " any agent phase that writes)")
 
 
-def attempt_folder(n: int, phase: str = "explore") -> Path:
-    return CARD / f"{phase}.{n}"
-
-
-def result_path(n: int, phase: str = "explore") -> Path:
-    return attempt_folder(n, phase) / "result.json"
-
-
-def not_json(n: int) -> str:
-    return Verdict.of_result_text(result_path(n), NOT_JSON, CriticResult).detail
-
-
 def redispatched(n: int, detail: str, phase: str = "explore") -> str:
     return f"phase {phase!r}: attempt {n} ended harness_error ({detail}); dispatching once more"
-
-
-def brief(n: int, role: RoleBundle = EXPLORER) -> str:
-    return compose_brief(role, RENDERED, result_path=result_path(n), result_model=CriticResult)
-
-
-INVALID_DETAIL = Verdict.of_result_text(result_path(1), INVALID, CriticResult).detail
-PROMPT_1 = attempt_folder(1) / "prompt.txt"
 
 
 def passing(result):
@@ -186,11 +134,6 @@
 
 def signalling(result):
     raise ControlSignal()
-
-
-def busy_on_done(story_id, card_id, phase):
-    if phase.status == "done":
-        raise BUSY
 
 
 PLACEHOLDER = "phase 'explore' gate 'placeholder_summary' failed: blocked=exploration, detail=summary is a placeholder"
@@ -213,59 +156,6 @@
 
 def spec_phase(*gates, result=None) -> AgentPhase:
     return explore(*gates, name="spec", result=result, retry=None, writes="docs/superpowers/specs/{stem}.md")
-
-
-@dataclass
-class Rig:
-    agent: AgentRunnerService
-    launcher: FakeAgentLauncher
-    journal: Mock
-    disk: FakeDispatchFiles
-    clock: FakeClock
-    sleeper: FakeSleeper
-    stop: FakeStopCheck
-    recorded: FakeRecordedRuns
-
-
-def a_rig(results=(VALID,), ends=(CLEAN,), *, role=EXPLORER, folders=(), files=None, names=None, settings=SETTINGS,
-          phase_error=None, attempt_error=None, clock=None, sleeper=None, stop=None, recorded=None,
-          cancelled=None, roles=None) -> Rig:
-    disk = FakeDispatchFiles(folders, files)
-    launcher = FakeAgentLauncher(disk, results, ends, names)
-    journal = Mock(spec=PhaseJournal)
-    journal.record_phase.side_effect = phase_error
-    journal.record_attempt.side_effect = attempt_error
-    clock = FakeClock(NOW) if clock is None else clock
-    sleeper = FakeSleeper(clock) if sleeper is None else sleeper
-    stop = FakeStopCheck() if stop is None else stop
-    recorded = FakeRecordedRuns({}) if recorded is None else recorded
-    agent = AgentRunnerService(roles=FakeRoleFiles({"explorer": role} if roles is None else roles), launcher=launcher, journal=journal,
-                               attempts=AttemptService(disk), gates=GateEvaluationService(), clock=clock,
-                               settings=settings, sleeper=sleeper, stop=stop, recorded=recorded, cancelled=cancelled)
-    return Rig(agent, launcher, journal, disk, clock, sleeper, stop, recorded)
-
-
-def ran(rig: Rig, phase: AgentPhase, context=CONTEXT):
-    try:
-        return ("returned", rig.agent.run(phase, context, RENDERED))
-    except AgentPhaseFailed as failure:
-        return (failure.outcome, failure.detail)
-
-
-def phases_of(journal: Mock) -> list[tuple[str, str]]:
-    return [(c.args[2].name, c.args[2].status) for c in journal.record_phase.call_args_list]
-
-
-def attempts_of(journal: Mock) -> list[tuple[int, str]]:
-    return [(c.args[3].n, c.args[3].status) for c in journal.record_attempt.call_args_list]
-
-
-def last_detail(journal: Mock) -> str | None:
-    return journal.record_phase.call_args_list[-1].args[2].detail
-
-
-def reads_of(disk: FakeDispatchFiles) -> list[Path]:
-    return [path for name, path in disk.calls if name == "read_text"]
 
 
 S, OK, SI, GF, HE = "started", "ok", "schema_invalid", "gate_failed", "harness_error"
```

- [ ] **Step 3: Run the file**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_agent_runner.py && uv run ruff check tests/modules/workflow/application/services/test_agent_runner.py`
Expected: `125 passed`, `All checks passed!`, no test over 1 s (the slowest took 0.8 s).

- [ ] **Step 4: See the rows fail for the right reason**

One flip at a time, as in Task 1:

| `-k` | Flip | The failure shows |
|---|---|---|
| `adopt_declines` | `" preceded it: the head of the journal is missing"` to `"X"` | `journal line 2 is a phase_upsert but no run_upsert preceded it`, one row |
| `adopt_declines` | `JournalError: run 'r0' has no events")` to `X")` | `JournalError: run 'r0' has no events`, one row |
| `cancelled_call` | `== (phases, attempts, launches, [])` to `== (phases, attempts, launches + 1, [])` | `1 != 2` and `0 != 1` |

Then in `unlit/modules/workflow/application/services/agent_runner.py`, in `adopt`, change `if verdict.status != "ok":` to
`if False:` and run `-k adopt`. Expected: the three rows `a deleted result declines`, `a result that is not JSON declines`
and `a result the model refuses declines` fail. Undo it with
`git checkout unlit/modules/workflow/application/services/agent_runner.py`.

- [ ] **Step 5: Delete `FakeStopCheck`**

```bash
grep -rlw FakeStopCheck tests
git rm tests/fakes/fake_stop_check.py tests/modules/workflow/application/ports/test_stop_check.py
grep -rlwE "FakeAgentLauncher|FakeDispatchFiles|FakeRecordedRuns|FakeRoleFiles" tests/modules/workflow/application/helpers.py tests/modules/workflow/application/services/declared_workflows.py
```

Expected: the first `grep` names only the fake, its port test and `tests/architecture/test_fakes_are_edges.py`; the last
names both files, so those four fakes stay. Then apply:

```diff
diff --git a/docs/project/engine-test-map/test_dispatch.md b/docs/project/engine-test-map/test_dispatch.md
index a06bab47..aa51391b 100644
--- a/docs/project/engine-test-map/test_dispatch.md
+++ b/docs/project/engine-test-map/test_dispatch.md
@@ -71,7 +71,7 @@ so there is no `steps_seam_*.md` for it.
 | `_recorded_phase` | `recorded_phase` in `unlit/modules/workflow/application/logic/adoption.py`, over the `RecordedRuns` port (Finding 6) |
 | `_limit_deadline` | `limit_deadline` in `unlit/modules/workflow/application/logic/limit_wait.py` |
 | `sleeper` | the `Sleeper` port, `unlit/modules/workflow/application/ports/sleeper.py` (`SystemSleeper`, `FakeSleeper`) |
-| `stop_requested` | the `StopCheck` port, `unlit/modules/workflow/application/ports/stop_check.py` (`StopSignal.stop_requested`, `FakeStopCheck`; a stop during a usage-limit wait end to end: `tests/modules/workflow/application/test_walk_task.py::test_walk_task_stops`) |
+| `stop_requested` | the `StopCheck` port, `unlit/modules/workflow/application/ports/stop_check.py` (`StopSignal.stop_requested`; a stop during a usage-limit wait end to end: `tests/modules/workflow/application/test_walk_task.py::test_walk_task_stops`) |
 | `_wait_out`, `_stopped`, `adopt`, `_decline` | `AgentRunnerService` in `unlit/modules/workflow/application/services/agent_runner.py` |
 | `Clock`, `_utcnow` | `kernel/time.py` `Clock`, injected |
 | `store.replay_events` (as `adopt` uses it) | `RecordedRuns.read`, `unlit/modules/workflow/application/ports/recorded_runs.py` (Finding 6) |
@@ -269,8 +269,8 @@ so there is no `steps_seam_*.md` for it.
 - `D::test_the_recorded_values_are_frozen`,
   `tests/modules/workflow/domain/test_errors.py::test_an_unreadable_recorded_run_carries_its_reason`: the recorded run's
   values.
-- `tests/modules/workflow/application/ports/test_sleeper.py`, `tests/modules/workflow/application/ports/test_stop_check.py`,
-  `tests/modules/workflow/application/ports/test_recorded_runs.py`: the three ports' fakes;
+- `tests/modules/workflow/application/ports/test_sleeper.py`,
+  `tests/modules/workflow/application/ports/test_recorded_runs.py`: the two ports' fakes;
   `tests/modules/workflow/adapters/test_system_sleeper.py`: the sleeper's adapter.
 - `R::test_a_limit_hit_escalates[a limit hit after six waits escalates]`, `R::test_limit_waits[a reset already past
   dispatches again without sleeping]`, `R::test_adopt[a gate warning does not stop the adoption]`,
diff --git a/tests/architecture/test_fakes_are_edges.py b/tests/architecture/test_fakes_are_edges.py
index 82b6ea3a..b8e87b16 100644
--- a/tests/architecture/test_fakes_are_edges.py
+++ b/tests/architecture/test_fakes_are_edges.py
@@ -43,7 +43,6 @@ LEGACY_WORKFLOW = (
     "FakeRecordedRuns",
     "FakeRepositoryLock",
     "FakeSubtaskEngine",
-    "FakeStopCheck",
     "FakeFiles",
     "FakeDispatchFiles",
     "FakeSuiteLogs",
```

- [ ] **Step 6: Compare the ids**

```bash
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_agent_runner.py > /tmp/rc50-after.txt
diff /tmp/rc50-before.txt /tmp/rc50-after.txt
```

Expected: one id added, `test_an_own_prompt_leaves_out_the_bundles_methodology`; one removed,
`test_an_own_step_without_a_reviewer_bundle_records_nothing`; the line with the collection time may differ.

- [ ] **Step 7: Run the gates**

```bash
timeout 1500 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all pass, `All checks passed!`, `OK: no violations`. The suite can take 8 minutes on a busy machine: run it in the
foreground with a tool timeout that allows it, or in the parts `tests/architecture`, `tests/modules/workflow` and the rest.

- [ ] **Step 8: Commit**

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(workflow): test_agent_runner.py (the rest) runs the real code" -m "Adoption reads a source run recorded through the real journal; a busy done record is the run database held by a second connection. The old builder a_rig goes, and FakeStopCheck, its last user moved, goes with its port test. FakeAgentLauncher, FakeDispatchFiles, FakeRecordedRuns, FakeRoleFiles and the PhaseJournal mock stay: helpers.py and services/declared_workflows.py still name them." -m "Dropped: tests/modules/workflow/application/services/test_agent_runner.py::test_an_own_step_without_a_reviewer_bundle_records_nothing: fake-only
Dropped: tests/modules/workflow/application/ports/test_stop_check.py::test_answers_are_scripted[by default no stop is requested]: fake-only
Dropped: tests/modules/workflow/application/ports/test_stop_check.py::test_answers_are_scripted[the answers come in turn and the last repeats]: fake-only" -m "Plan-Hash: <the value of the brief's plan_hash section>"
```
