# RC.64 tests(runs): integration_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/services/test_integration_service.py` runs `IntegrationService` over the
real program (`wired(...)`: real `git` in a sandbox repository, the real run store, the real `integrate` and `repair`
workflows walked by a `ScriptedAgent`, `FakeCommandRunner` for the suite and the checker), 44 of its 46 ids kept and
two dropped by name.

**Architecture:** `Wired.integrations(run)` already builds `IntegrationService(ports.steps, ports.walker(run),
ports.records)` as `bootstrap/` does; `wired.py` does not change. The test file stops scripting `FakeWorkflowSteps`,
`FakeSubtaskWalker` and `FakeRunRecords` and writes the state they stood for: the story tips are real branches made by
`a_repository` (`SEPARATE`: each tip adds its own file; `CONFLICTING`: `TIP_B` conflicts with `TIP_A`, `TIP_C` with
`TIP_A`); a merge already held, a merge left in progress, a person's finished merge and an untracked file in the way
are made by hand with `git` in the integration worktree; a resolver that gives up garbles its result; a stop is a
`StopSignal` triggered before the call or by a `Stops` play; a findings check is the checker printing a findings
document; a resume continues the checkpoint a stopped repair parked. Every assertion on the old journal becomes an
assertion on `Seen`: what `git` holds (the worktree, `MERGE_HEAD`, the merge commits), the agent phases launched, the
integrate story and its subtasks as the store holds them, how many times this call recorded the story (the store's
`story_upsert` events), and the commands run, in order. One edge knob is needed and lands first as its own commit:
a `FakeCommandRunner` answer given as a `list` is played one element per call (the suite must pass inside the
resolver's walk and fail at the final verification; the checker must report findings, then a clean recheck).

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`a0be11a4`, quoted below) is the spec; it binds the parent spec
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`,
read with `git show docs/real-code-tests-spec:<path>` or `git show f649c345:<path>` (they are not in this tree).

---

## The card (the spec of this plan)

Card RC.64, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 64; "The
migration recipe".

**Deliverable:** the file below runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a
fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.

**Files (`tests/modules/runs/application/`), this card only:** `services/test_integration_service.py` (438 lines on
the card; the code wins: 438 lines, 46 ids).

**Story G rules for each batch:**
- An assertion on `rig.records.calls` or a journal of the walker, the driver, the steps or the detacher becomes an
  assertion on what the store recorded, what the board holds, what the repository holds (a ref, a merge commit), or
  what an edge recorded (`agent.launches`, `fakes.detacher.spawns`, `fakes.commands.calls`).
- A scripted exception of `FakeSubtaskWalker` or `FakeWorkflowSteps` (`SubtaskWalkError`, `RecordsRefusedError`,
  `CheckpointMismatchError`, `InvalidWorkflowError`) becomes the condition that makes the real code raise it; where no
  edge reaches it, the case is `fake-only`.
- How a test steers a walk to an end: `done` is the default; `escalated` at `verify` is a `FakeCommandRunner` answer
  with a non-zero exit; `escalated` at an agent phase is an answer the gate refuses, or `Ends(...)`; a merge conflict
  is two branches of `a_repository` that change one line; a stop is `StopSignal.trigger` from a play.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe (whole):**
1. Record the ids: `uv run pytest --collect-only -q <files> > /tmp/before.txt`.
2. Read each file: the fakes it reaches, what each row's `given` means as real state, which assertions read a fake.
   `uv run xarch where <file>` says what the file may import.
3. Swap the wiring: `wired` from `tests.modules.runs.application.wired`; paths under `SANDBOX` (`REPO`, `DATA`). A
   missing `wired` keyword is added to `wired.py` in this task, writing through the real code.
4. See each test fail for the right reason: flip the expected outcome of one row per `Result` variant (or one
   assertion per standalone test), run it, read the failure; put the expectation back. A row that passes flipped does
   not reach its path: fix its `given`.
5. Move the assertions onto the `Result`, a real read, or an edge fake's record.
6. Failures and cases that do not survive: injected at the edge; else a real condition in the sandbox; a case only a
   fake of own code could produce is deleted, listed as `Dropped: <id>: fake-only` or `Dropped: <id>: moved to <test id>`.
7. Delete what nothing names: `grep -rlw <Fake> tests` per fake; a fake with no user left goes with its port test and
   its `LEGACY_RUNS` entry; a helper with no user left goes.
8. Check: `uv run pytest -q --durations=10 <files>`; diff the collected ids; `uv run pytest -q tests/architecture`.
9. Gates and commit: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`, then
   `git add -A tests docs/project/engine-test-map` and `git commit -m "tests(<module>): <files> run the real code" -m "Dropped: ..."`.

**Out of scope:** the other Story G batches (they stay on `story_rig`); other modules' tests; `tests/fakes/edges.py`
and `tests/fakes/scripted_agent.py`; `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`,
`tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour. The card allows one needed edge knob as its own
small commit (Task 1).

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
- Run `uv run xarch where <path>` before creating any file (this plan creates none). A card starts no run and pushes
  nothing.
- A needed edge knob lands as its own small commit with a test. The card names `tests/acceptance/test_edges.py` for
  that test; the code wins: `FakeCommandRunner`'s own tests live in
  `tests/modules/workflow/application/ports/test_command_runner.py` (`tests/acceptance/test_edges.py` tests
  `build_app` over real edges and never imports a fake), so the knob's test goes there.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. **A row that passes for the wrong reason.** Every row asserts the whole outcome and the whole `Seen` (worktree,
   `MERGE_HEAD`, merge commits, launches, stored story and subtasks, story records, commands in order), so a given that
   no longer reaches its path fails. The rows that need set-up to reach their path: `held` (the merges already in
   `BRANCH`: no new merge commit, nothing walked), `unfinished` (the escalation names `C_ID`, the first tip in order,
   and `MERGE_HEAD` stays), `finished` (no `resolve` launched), `overwritten` (the merge of `TIP_C` lands, `TIP_A`'s
   fails), `mismatched` (the checker must report findings in the parked call, else no checkpoint exists and the hook's
   `assert checkpoint is not None` fails: probed).
2. **The suite and the checker answer per call.** The resolver's `verify` and the final verification run the same
   argv in the same worktree, and the integration's check and the repair's `recheck` run the same checker: a row that
   needs them to answer differently gives a `list` (Task 1's knob). A list too short repeats its last element, so
   `[FOUND, CLEAN_CHECK]` is findings once, then clean.
3. **State leaking between tests or between two integrations of one test.** `integrated` calls `fresh_sandbox()`
   first, so `test_without_a_checker_integrate_makes_the_calls_it_made` builds two sandboxes in one test; the
   `before` hooks clear `w.agent.launches` and `w.fakes.commands.calls` and `Seen.recorded` counts only the events of
   the call under test.
4. **A stop that lands at another phase.** A stop triggered before the call parks a repair walk before `fix`; a
   `Stops` play on `resolve` parks the resolver before `verify`, on `fix` the repair before `recheck`. Probed: the
   walk reports `failed_phase` `None` for a stopped walk, so the details read `phase None ended stopped (...)` (the
   code wins over the old `phase 'verify'`).
5. **The suite growing slow.** The file takes 16 to 23 s for 44 tests (0.3 to 1.5 s each: a sandbox repository with
   up to three branches, the store's SQLite, real merges, and for a resolver or a fixer one or two agent launches;
   the slowest is the kept `test_a_repair_resumed_from_a_checkpoint_of_another_digest_is_refused` at about 1.5 s,
   which walks a whole card run). It averages over 150 ms: named in the commit body; nothing to fix in this card.

## Map of the old fakes to real state

| Old (fake) | New (real) |
|---|---|
| `FakeWorkflowSteps(refs=...)`, `Given.missing` | the tips `a_repository(given.branches)` makes; a missing tip is a branch not made |
| `merges={...: CLEAN}` | `SEPARATE`: each tip adds its own file |
| `merges={TIP_B: CONFLICT}`, `CONFLICT_C` | `CONFLICTING`: `TIP_B` and `TIP_A` both write `README.md` and `src/app.py`, `TIP_C` and `TIP_A` both write `docs/c.md`; the files are in git's order (`README.md`, `src/app.py`) |
| `merges={...: HELD}` (all) | `held`: `BRANCH` made in `WT` from `main` with a merge of each tip, before the call |
| `merges={TIP_A: CLEAN, TIP_B: HELD}` | `finished`: `TIP_A` merged, `TIP_B`'s conflicting merge finished by a person (`checkout --ours`, `commit`) |
| `UnfinishedMergeError` from `merge_tip` | `unfinished`: `WT` made from `TIP_A`, a conflicting merge of `TIP_B` started by hand and left |
| `WorkflowStepError(NO_TIP)` from `merge_tip` | `overwritten`: an untracked `a.txt` in `WT` that the merge of `TIP_A` would overwrite; git's own message |
| `ends=[DONE]` | the default resolver: the `ScriptedAgent` keeps both sides, commits; the `integrate` workflow's `verify` runs the suite |
| `WalkEnd("escalated", "resolve", ...)` | `plays={"resolve": [Garbles("not json")]}`: the resolver escalates at `resolve` after two launches, `MERGE_HEAD` left |
| `WalkEnd("stopped", "verify", ...)` | `stopping="resolve"`: a `Stops` play triggers the integration's stop; parked before `verify` |
| `verdict=SuiteVerdict("failed", RED)` | the suite answers `RED`; after a resolver, `[GREEN, RED]` |
| `verdict=ValueError(...)` | `known=False`: the command runner does not know `WT` as a folder |
| `checked=FINDINGS` / `CLEAN_CHECK` | the checker prints `FOUND` (one finding, exit 1) / `CLEAN_CHECK`; a findings-then-clean repair is `[FOUND, CLEAN_CHECK]` |
| `checked=CheckVerdict("broken", ...)` | the checker raises `FileNotFoundError` (`NOT_FOUND`): `could not run checker: ... (argv=['checker'])` |
| `checked=ValueError(...)` | `CheckConfig(commands=[" "])`: no command left once blanks are dropped |
| `repairs=[WalkEnd("escalated", "recheck", ...)]` | the checker always prints `FOUND`: two fixes, then `recheck` escalates (`max_fixes` 2) |
| `repairs=[WalkEnd("stopped", "fix", ...)]` | `stopped=True`: the stop triggered before the call; the repair parks before `fix` |
| `repairs=[SubtaskWalkError(...)]` | `config=RunConfig()`: the run has no checker, so the workflow refuses the `repair` walk |
| `repair_from=SAVED_REPAIR` (resumed) | `before=parked`: an earlier integration of the same run whose repair parked before `fix`; `repair_from` is the checkpoint it saved |
| `CheckpointMismatchError` from the walker | `before=mismatched`: that checkpoint with another digest, given as `repair_from` |
| `stop` object passed to the walk | `stopping="fix"`: the integration's stop triggered by the fixer, the repair parks before `recheck` |
| the journal | `Seen` (see Task 2) |

**The code wins (said in the commit body):** the conflict files are in git's order; a stopped walk's detail names
`phase None`; the escalated resolver's detail is the workflow's (`... resolve.2/result.json is not valid JSON ...`);
the capped repair's detail is the `no_findings_gate`'s; a broken checker's message ends with its argv; the blank
checker's refusal shows the commands as a tuple; `IntegrateEscalation` carries `phase="integrate"` by default.

**Not observable over real code (kept tests, said in the commit body):** that `ref_exists` is asked for every tip
before any merge (the tests assert that nothing is cut or merged instead); the exact binding keys handed to a resolver
walk (the repair's are read back from its parked checkpoint in `test_the_repair_is_given_the_callers_suite_and_opt_out`).

**Dropped:**
- `tests/modules/runs/application/services/test_integration_service.py::test_integrate[a merge in progress after a resolved conflict re-records the integrate story escalated]`:
  fake-only (a resolver walk ends `done` only once the held merge gate sees no `MERGE_HEAD`, so the next tip's merge
  never meets a merge in progress; the re-record on escalation is pinned by the rows `a failing final verification
  after a resolved conflict re-records the integrate story escalated` and
  `test_a_broken_checker_after_a_resolved_conflict_re_records_the_story_escalated`).
- `tests/modules/runs/application/services/test_integration_service.py::test_integrate[a subtask walk error propagates and leaves the story started]`:
  fake-only (`SubtaskWalkError` is the workflow's `WalkRefused`, a wiring fault; an `integrate` walk carries no flow
  and no checker, and `IntegrationService` builds its context itself, so no edge makes the real walker refuse it; the
  same contract for a `repair` walk is kept, over a run with no checker, in
  `test_a_repair_walk_error_propagates_and_leaves_the_story_started`).

**Step 7:** no fake or helper loses its last user. `FakeWorkflowSteps` (and its `CLEAN_CHECK`), `FakeSubtaskWalker`
and `FakeRunRecords` keep users in `story_rig.py`, `test_lane_service.py`, `test_supervise_service.py` and others
(deleted by Task 76). `LEGACY_RUNS` does not change. `docs/project/engine-test-map/test_integration.md` loses the two
dropped rows of `## Added` and two notes that named the journal; the README's `Added` for it goes from 12 to 10.

---

### Task 1: `FakeCommandRunner` plays a list answer one element per call

**Files:**
- Modify (rewrite whole): `tests/fakes/fake_command_runner.py`
- Test: `tests/modules/workflow/application/ports/test_command_runner.py` (append one test)

**Interfaces:**
- Consumes: nothing new.
- Produces: `FakeCommandRunner(answers: Iterable[tuple[Sequence[str], Answer | list[Answer]]] = (), *, passing=(),
  directories=(), unresolvable=())`, where `Answer = CommandResult | BaseException` (a new module-level alias in
  `tests/fakes/fake_command_runner.py`). An answer that is a `list` is played one element per call that pair answers,
  in order, its last element repeating once they run out. Every other behaviour is unchanged. `wired(commands=...)`
  passes its pairs through as they are, so Task 2 writes `commands=[(["pytest"], [GREEN, RED])]`.

- [ ] **Step 1: Write the failing test**

Append to `tests/modules/workflow/application/ports/test_command_runner.py` (after the last test; `GREEN`, `RED`,
`FakeCommandRunner`, `CommandRunner` and `pytest` are already imported there):

```python


def test_a_list_answer_is_played_one_element_per_call_its_last_repeating():
    missing = FileNotFoundError(2, "No such file or directory", "suite")
    port: CommandRunner = FakeCommandRunner([(["suite"], [GREEN, missing, RED]), (["other"], GREEN)])
    first = port.run(["uv", "suite"], "/wt", None)
    other = port.run(["other"], "/wt", None)
    with pytest.raises(FileNotFoundError) as raised:
        port.run(["suite"], "/wt", None)
    rest = [port.run(["suite"], "/wt", None) for _ in range(2)]
    assert (first, other, raised.value, rest) == (GREEN, GREEN, missing, [RED, RED])
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_command_runner.py::test_a_list_answer_is_played_one_element_per_call_its_last_repeating`
Expected: FAIL: `first` is the whole list `[CommandResult(...), FileNotFoundError(...), CommandResult(...)]`, not
`GREEN`.

- [ ] **Step 3: Implement the knob**

Replace the whole of `tests/fakes/fake_command_runner.py` with:

```python
from collections.abc import Iterable, Mapping, Sequence

from unlit.modules.workflow.domain.command_result import CommandResult

Answer = CommandResult | BaseException
"""What one call of a scripted command answers: its result, or the exception it raises."""


class FakeCommandRunner:
    """`CommandRunner` over scripted `answers`, each a `(when, answer)` pair, then `passing`, each a `when`: `run`
    appends `(argv copy, cwd, env copy or None)` to `calls`, then answers with the first pair of `answers` whose every
    `when` token is an element of `argv`, raising the answer when it is an exception; an answer that is a `list` is
    played one element per call that pair answers, in order, its last element repeating once they run out. Else, by
    the same rule, the first `when` of `passing` answers `CommandResult(0, "", "")`; no match raises `AssertionError`
    naming the argv. `is_directory(path)` is `path in directories`; `resolves(program, cwd)` appends `(program, cwd)`
    to `resolved` and is `program not in unresolvable`."""

    def __init__(
        self,
        answers: Iterable[tuple[Sequence[str], Answer | list[Answer]]] = (),
        *,
        passing: Iterable[Sequence[str]] = (),
        directories: Iterable[str] = (),
        unresolvable: Iterable[str] = (),
    ) -> None:
        self.answers = [(list(when), answer) for when, answer in answers]
        self.passing = [list(when) for when in passing]
        self.directories = set(directories)
        self.unresolvable = set(unresolvable)
        self.calls: list[tuple[list[str], str, dict[str, str] | None]] = []
        self.resolved: list[tuple[str, str]] = []
        self._played: dict[int, int] = {}

    def is_directory(self, path: str) -> bool:
        return path in self.directories

    def resolves(self, program: str, cwd: str) -> bool:
        self.resolved.append((program, cwd))
        return program not in self.unresolvable

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        self.calls.append((list(argv), cwd, None if env is None else dict(env)))
        for index, (when, answer) in enumerate(self.answers):
            if all(token in argv for token in when):
                chosen = self._turn(index, answer) if isinstance(answer, list) else answer
                if isinstance(chosen, BaseException):
                    raise chosen
                return chosen
        for when in self.passing:
            if all(token in argv for token in when):
                return CommandResult(0, "", "")
        raise AssertionError(f"no scripted answer for {argv!r}")

    def _turn(self, index: int, answers: list[Answer]) -> Answer:
        turn = self._played.get(index, 0)
        self._played[index] = turn + 1
        return answers[min(turn, len(answers) - 1)]


def a_result(stdout: str = "", returncode: int = 0) -> CommandResult:
    """The `CommandResult` of a command that exited `returncode` having printed `stdout`, and nothing on stderr."""
    return CommandResult(returncode, stdout, "")
```

- [ ] **Step 4: Run the fake's tests and every user of the fake**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_command_runner.py tests/modules/workflow tests/modules/runs tests/modules/projects/application/test_wired_edges.py`
Expected: all pass (12 in `test_command_runner.py`).

- [ ] **Step 5: Lint and commit**

Run: `uv run ruff check tests/fakes/fake_command_runner.py tests/modules/workflow/application/ports/test_command_runner.py`
Expected: `All checks passed!`

```bash
git add tests/fakes/fake_command_runner.py tests/modules/workflow/application/ports/test_command_runner.py
git commit -m "tests(fakes): FakeCommandRunner plays a list answer one element per call" -m "A command a test needs to answer differently on its second run (the suite inside a resolver's walk, then at the final verification; the checker of an integration, then the repair's recheck) is scripted as a list: one element per call that pair answers, the last repeating. Its test sits with the fake's other tests in tests/modules/workflow/application/ports/test_command_runner.py; the card named tests/acceptance/test_edges.py, which tests build_app over real edges and imports no fake (the code wins)."
```

(Add the attribution trailer the session asks for to every commit message.)

---

### Task 2: `test_integration_service.py` runs the real code

**Files:**
- Modify (rewrite whole): `tests/modules/runs/application/services/test_integration_service.py`
- Modify: `docs/project/engine-test-map/test_integration.md` (Finding 2, one row of `## Tests`, two rows of `## Added`)
- Modify: `docs/project/engine-test-map/README.md` (line 1406, the `Added` column of `test_integration.md`)
- Read only: `unlit/modules/runs/application/services/integration_service.py` (the contract under test),
  `tests/modules/runs/application/wired.py` (`wired`, `Wired.integrations`, `a_repository`, `events`, `git`),
  `tests/fakes/edges.py` (`REPO`, `DATA`, `fresh_sandbox`), `tests/fakes/scripted_agent.py` (`Garbles`, `Stops`,
  `Play`), `tests/modules/runs/application/services/test_bases_service.py` (the model: `Seen`, `merges()`, the
  `unfinished`/`parked` hooks)

**Interfaces:**
- Consumes (all exist, plus Task 1's knob): `a_repository(branches) -> Path`; `wired(plays=, commands=, directories=,
  repository=) -> Wired`; `Wired.integrations(run) -> IntegrationService` (`integrate(stories, *, repo_dir,
  base_branch, branch_prefix, commands, allow_no_verification, stop=None, checks=None, repair_from=None) ->
  IntegrateSuccess | IntegrateEscalation`); `Wired.app.ports.runs.records` (`locate`, `hold`, `record_run`,
  `load_run`, `latest_checkpoint`); `Wired.app.ports.runs.steps.workflow_digests(max_fixes, task_edits)`;
  `Wired.agent.launches` (`.phase`); `Wired.fakes.commands.calls: list[(argv, cwd, env)]`; `events(w) ->
  list[(run_id, kind)]`; `git(repository, *args) -> str`; `fresh_sandbox()`; `FakeCommandRunner` list answers
  (Task 1).
- Produces: nothing other cards use (every helper is private to the test file).

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_integration_service.py | grep :: > /tmp/before.txt; wc -l /tmp/before.txt`
Expected: `46 /tmp/before.txt`.

- [ ] **Step 2: Check what the file may import**

Run: `uv run xarch where tests/modules/runs/application/services/test_integration_service.py`
Expected: integration tier; may import `runs`' own `application/services/`, `application/logic/`, `domain/`,
`application/ports/`, `contract/`, `kernel/`, `bootstrap/`, `tests/fakes/` and test code from `tests/modules/runs/`.
The file below imports only those (`CommandResult` is never named: answers are built with `a_result`).

- [ ] **Step 3: Rewrite the test file over `wired(...)`**

Replace the whole of `tests/modules/runs/application/services/test_integration_service.py` with the file below. The
last three tests (from `CHECKED_RUN = RunConfig(...)` on) are the file's existing wired tests, unchanged.

```python
import dataclasses
import json
import subprocess
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from tests.fakes.edges import DATA, REPO, fresh_sandbox
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Garbles, Play, Stops
from tests.modules.runs.application.wired import (
    VERIFIED_PROFILE,
    CardSeed,
    Wired,
    a_repository,
    events,
    git,
    wired,
)
from tests.modules.runs.builders import a_card_uuid, a_run, a_story_plan, a_subtask_plan, a_subtask_run
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.contract import RunCard, RunReported, RunSettled, SettleRun, StartRun
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError, WorkflowStepError
from unlit.modules.runs.domain.integration import IntegrateEscalation, IntegrateSuccess
from unlit.modules.runs.domain.models import CheckConfig, RunConfig
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint

BRANCH = "m7-integrate"
WT = worktree_for(REPO, BRANCH)
SUITE = ("uv run pytest",)
INTEGRATE = "integrate"
A_ID, B_ID, C_ID, E_ID = (a_card_uuid(hex8) for hex8 in ("0000000a", "0000000b", "0000000c", "0000000e"))
TIP_A = "m7/task-task-aaaa0001-aaaa0001"
TIP_B = "m7/task-task-bbbb0001-bbbb0001"
TIP_C = "m7/task-task-cccc0001-cccc0001"


def a_task(hex8: str) -> SubtaskPlan:
    return a_subtask_plan(a_card_uuid(hex8), title=f"task {hex8}")


A = a_story_plan(A_ID, subtasks=[a_task("aaaa0001")])
B = a_story_plan(B_ID, [A_ID], subtasks=[a_task("bbbb0001")])
B_FREE = a_story_plan(B_ID, subtasks=[a_task("bbbb0001")])
C = a_story_plan(C_ID, subtasks=[a_task("cccc0001")])
EMPTY = a_story_plan(E_ID, subtasks=[])
CENSUS = (B, C, EMPTY, A)
PAIR = (B, A)
ORDER = (C_ID, A_ID, B_ID)
SEPARATE = {TIP_A: ["a.txt=a\n"], TIP_B: ["b.txt=b\n"], TIP_C: ["c.txt=c\n"]}
"""Three story tips that each add a file of their own, so every merge is clean."""
CONFLICTING = {
    TIP_A: ["src/app.py=a\n", "README.md=a\n", "docs/c.md=a\n"],
    TIP_B: ["src/app.py=b\n", "README.md=b\n"],
    TIP_C: ["docs/c.md=c\n"],
}
"""Three story tips where `TIP_B` conflicts with `TIP_A` on `README.md` and `src/app.py`, and `TIP_C` with `TIP_A` on
`docs/c.md`."""
FILES = ("README.md", "src/app.py")
FILES_C = ("docs/c.md",)
GREEN = a_result()
RED = a_result("1 failed", 1)
RED_DETAIL = "verification failed: uv run pytest — exit 1 — 1 failed"
FAILED = f"the integrated branch failed its final verification in {WT}: {RED_DETAIL}"
MISSING = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask — Ship would run"
    " zero commands and still report success. The caller passed an empty verification.fullSuite; the orchestrator"
    " discovers these from origin/<baseBranch>, so check that the base branch actually documents its test commands."
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed"
    " unverified on purpose."
)
UNFINISHED = (
    f"a merge is already in progress in {WT}: an earlier conflict was never resolved. A human must finish it "
    f"-- resolve the conflict and commit in {WT} -- then relaunch."
)
OVERWRITTEN = (
    "error: The following untracked working tree files would be overwritten by merge:\n\ta.txt\nPlease move or remove"
    " them before you merge.\nAborting\nMerge with strategy ort failed."
    f" (argv=['-C', '{WT}', 'merge', '--no-ff', '--no-edit', '{TIP_A}'], exit_code=2)"
)
RUN_ID = a_run().id
LEFT = f"The branch and worktree are left as they are in {WT}; a human must finish the merge there, then relaunch."
GARBLED = DATA / "unlit" / "runs" / RUN_ID / B_ID / "resolve.2" / "result.json"
GAVE_UP = (
    f"the resolver did not finish merging {TIP_B} into m7-integrate: phase 'resolve' ended escalated ({GARBLED} is not"
    f" valid JSON: Expecting value: line 1 column 1 (char 0)). {LEFT}"
)
PARKED = (
    f"the resolver did not finish merging {TIP_B} into m7-integrate: phase None ended stopped (stopped before verify)."
    f" {LEFT}"
)
CHECKS = CheckConfig(commands=["checker"])
CHECKED = RunConfig(check=CHECKS)
FOUND = a_result(json.dumps({"findings": [{"file": "src/app.py", "line": 3, "message": "unused import"}]}), 1)
CLEAN_CHECK = a_result('{"findings": []}')
NOT_FOUND = FileNotFoundError(2, "No such file or directory", "checker")
BROKEN = f"the check of the integrated branch could not run in {WT}: could not run checker: {NOT_FOUND} (argv=['checker'])"
CHECK_LEFT = (
    f"The branch and worktree are left as they are in {WT}; a human must fix what the check reports there and commit the"
    " fix, then resume the run."
)
CAPPED = DATA / "unlit" / "runs" / RUN_ID / "check" / "recheck.2" / "findings.json"
NOT_CLEARED = (
    "the fixer did not clear the check of m7-integrate: phase 'recheck' ended escalated (phase 'recheck' gate"
    " 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:\n- src/app.py:3: unused import\nAll"
    f" of them: {CAPPED}). {CHECK_LEFT}"
)
FIX_STOPPED = f"the fixer did not clear the check of m7-integrate: phase None ended stopped (stopped before fix). {CHECK_LEFT}"
RECHECK_STOPPED = (
    f"the fixer did not clear the check of m7-integrate: phase None ended stopped (stopped before recheck). {CHECK_LEFT}"
)
OTHER_DIGEST = "0" * 64
SAVED_REPAIR = RunCheckpoint(
    run_id=RUN_ID, card_id="check", seq=3, workflow="repair", digest="d-repair", reason="turn",
    agent={"queue": [{"kwargs": {"phase": "fix", "loop": 0}}]},
)
"""A checkpoint of a repair walk that no store holds: read only when a checker is given."""
RESUME = "the repair walk the run parked"
"""In place of `repair_from`: the checkpoint `Given.before` answers."""


@dataclass(frozen=True)
class Seen:
    """What the integration left: whether the integration worktree exists and holds a merge in progress, the tips the
    integration branch holds a merge commit of (oldest first), the agent phases launched in order, the integrate
    story's stored status (`None` when not recorded) and its subtasks with their stored statuses, how many times this
    call recorded the integrate story, and the commands run, in order: `suite` for the suite, `check` for the checker."""

    cut: bool = True
    merging: bool = False
    merges: tuple[str, ...] = ()
    phases: tuple[str, ...] = ()
    story: str | None = None
    subtasks: tuple[tuple[str, str], ...] = ()
    recorded: int = 0
    ran: tuple[str, ...] = ()


NOTHING = Seen(cut=False)
ALL = Seen(merges=(TIP_C, TIP_A, TIP_B), ran=("suite",))
BOTH = Seen(merges=(TIP_A, TIP_B), ran=("suite",))
RESOLVED_B = Seen(
    merges=(TIP_A, TIP_B), phases=("resolve",), story="done", subtasks=((B_ID, "done"),), recorded=2, ran=("suite", "suite"),
)


@dataclass(frozen=True)
class Given:
    """The real state an integration starts from: the story tips `a_repository` makes, the suite's and the checker's
    answers (a list is one answer per run), the agent's plays, the phase whose launch triggers the integration's stop,
    whether the stop is triggered before the call, the run's settings, whether the command runner knows the worktree as
    a folder, and what `before` does to the repository and the store first (it answers the checkpoint a `RESUME`
    continues)."""

    branches: Mapping[str, Sequence[str]] = field(default_factory=lambda: SEPARATE)
    suite: object = GREEN
    checker: object = CLEAN_CHECK
    plays: Mapping[str, Sequence[Play]] = field(default_factory=dict)
    stopping: str | None = None
    stopped: bool = False
    config: RunConfig = field(default_factory=lambda: CHECKED)
    known: bool = True
    before: Callable[[Wired, IntegrationService], RunCheckpoint | None] | None = None


def when(**changes: object) -> dict[str, object]:
    """The arguments of `integrate`: `CENSUS` in `REPO` on `main` under prefix `m7`, `SUITE` as a list, no opt-out;
    `changes` applied."""
    arguments: dict[str, object] = {
        "stories": CENSUS, "repo_dir": REPO, "base_branch": "main", "branch_prefix": "m7", "commands": list(SUITE),
        "allow_no_verification": False,
    }
    return arguments | changes


def raised(error: type[Exception], message: str) -> tuple:
    return (error.__name__, message)


def a_stop(triggered: bool = False) -> StopSignal:
    stop = StopSignal()
    if triggered:
        stop.trigger(INTEGRATE)
    return stop


def merges() -> tuple[str, ...]:
    """The tips merged into `BRANCH`, oldest first, read from its merge commits; empty when `BRANCH` does not exist."""
    if not git(REPO, "branch", "--list", BRANCH).strip():
        return ()
    subjects = git(REPO, "log", "--merges", "--reverse", "--format=%s", BRANCH).splitlines()
    return tuple(subject.split("'")[1] for subject in subjects)


def merging() -> bool:
    """Whether a merge is in progress in `WT`."""
    if not WT.is_dir():
        return False
    return subprocess.run(["git", "-C", str(WT), "rev-parse", "-q", "--verify", "MERGE_HEAD"], capture_output=True).returncode == 0


def seen(w: Wired, kinds: Sequence[str]) -> Seen:
    loaded = w.app.ports.runs.records.load_run(RUN_ID)
    assert loaded is not None
    stories = [story for story in loaded.stories if story.card_id == INTEGRATE]
    ran = [argv for argv, _cwd, _env in w.fakes.commands.calls]
    return Seen(
        WT.is_dir(),
        merging(),
        merges(),
        tuple(launch.phase for launch in w.agent.launches),
        stories[0].status if stories else None,
        tuple((subtask.card_id, subtask.status) for story in stories for subtask in story.subtasks),
        kinds.count("story_upsert"),
        tuple("check" if "checker" in argv else "suite" for argv in ran),
    )


def service_of(w: Wired) -> IntegrationService:
    return w.integrations(w.app.ports.runs.records.load_run(RUN_ID))


def integrated(given: Given, arguments: dict[str, object]) -> tuple[object, Seen]:
    """The outcome of one `integrate` over the real program in a fresh sandbox, with the run `RUN_ID` recorded and
    held, and what it left."""
    fresh_sandbox()
    a_repository(given.branches)
    stop = a_stop(given.stopped)
    plays = dict(given.plays) | ({given.stopping: [Stops(stop, INTEGRATE)]} if given.stopping is not None else {})
    w = wired(
        plays=plays, commands=[(["pytest"], given.suite), (["checker"], given.checker)],
        directories=[str(WT)] if given.known else [],
    )
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(RUN_ID, ()):
        records.record_run(a_run(config=given.config).model_copy(update={"repo_dir": REPO}))
        service = service_of(w)
        checkpoint = given.before(w, service) if given.before is not None else None
        if arguments.get("repair_from") == RESUME:
            arguments = arguments | {"repair_from": checkpoint}
        start = len(events(w))
        try:
            outcome: object = service.integrate(**(arguments | {"stop": stop}))
        except (ValueError, WorkflowStepError, SubtaskWalkError, CheckpointMismatchError) as error:
            outcome = raised(type(error), str(error))
        return outcome, seen(w, [kind for _run, kind in events(w)[start:]])


def held(w: Wired, service: IntegrationService) -> None:
    """`BRANCH` already holds a merge of every tip, in `WT`, as an earlier integration left it."""
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), "main")
    for tip in (TIP_C, TIP_A, TIP_B):
        git(WT, "merge", "-q", "--no-ff", "--no-edit", tip)


def overwritten(w: Wired, service: IntegrationService) -> None:
    """`WT` made on `main`, holding an untracked `a.txt` the merge of `TIP_A` would overwrite."""
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), "main")
    (WT / "a.txt").write_text("in the way\n", encoding="utf-8")


def unfinished(w: Wired, service: IntegrationService) -> None:
    """`WT` made from `TIP_A`, with a conflicting merge of `TIP_B` started by hand and left in progress."""
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), TIP_A)
    with pytest.raises(subprocess.CalledProcessError):
        git(WT, "merge", "--no-edit", TIP_B)


def finished(w: Wired, service: IntegrationService) -> None:
    """`BRANCH` in `WT` holds `TIP_A`, and a person finished the conflicting merge of `TIP_B` keeping `TIP_A`'s side."""
    git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), "main")
    git(WT, "merge", "-q", "--no-ff", "--no-edit", TIP_A)
    with pytest.raises(subprocess.CalledProcessError):
        git(WT, "merge", "--no-edit", TIP_B)
    git(WT, "checkout", "--ours", "--", ".")
    git(WT, "commit", "-q", "-a", "--no-edit")


def parked(w: Wired, service: IntegrationService) -> RunCheckpoint | None:
    """An earlier integration of `PAIR` with `CHECKS` whose repair walk was stopped before `fix`; answers the checkpoint
    it parked, and forgets the launches and commands it made."""
    service.integrate(**when(stories=PAIR, checks=CHECKS), stop=a_stop(True))
    w.agent.launches.clear()
    w.fakes.commands.calls.clear()
    return w.app.ports.runs.records.latest_checkpoint("check")


def mismatched(w: Wired, service: IntegrationService) -> RunCheckpoint | None:
    checkpoint = parked(w, service)
    assert checkpoint is not None
    return dataclasses.replace(checkpoint, digest=OTHER_DIGEST)


def repair_digest() -> str:
    return wired(repository=REPO).app.ports.runs.steps.workflow_digests(2, None)["repair"]


ROWS = [
    pytest.param(Given(), when(), IntegrateSuccess(BRANCH, WT, ORDER, ()), ALL,
                 id="clean tips merge in level then census order and walk nothing"),
    pytest.param(Given(suite=RED), when(), IntegrateEscalation(None, (), FAILED), ALL,
                 id="a failing final verification escalates after the merges"),
    pytest.param(Given(), when(commands=[]), IntegrateEscalation(None, (), MISSING), dataclasses.replace(ALL, ran=()),
                 id="empty commands without the opt-out escalate after merging"),
    pytest.param(Given(), when(commands=[], allow_no_verification=True), IntegrateSuccess(BRANCH, WT, ORDER, ()),
                 dataclasses.replace(ALL, ran=()), id="empty commands with the opt-out skip the final check"),
    pytest.param(Given(before=held), when(), IntegrateSuccess(BRANCH, WT, ORDER, ()), ALL,
                 id="an already integrated milestone is a no-op"),
    pytest.param(Given(before=overwritten), when(), raised(WorkflowStepError, OVERWRITTEN), Seen(merges=(TIP_C,)),
                 id="a failing merge propagates the workflow's error"),
    pytest.param(Given(branches={TIP_C: ["c.txt=c\n"]}), when(),
                 IntegrateEscalation(A_ID, (), f"cannot integrate into m7-integrate: story tip {TIP_A}, {TIP_B} does not exist in {REPO}"),
                 NOTHING, id="a missing story tip escalates before anything is merged"),
    pytest.param(Given(branches=CONFLICTING, before=unfinished), when(), IntegrateEscalation(C_ID, (), UNFINISHED),
                 Seen(merging=True), id="a merge already in progress escalates without walking"),
    pytest.param(Given(branches=CONFLICTING), when(stories=PAIR), IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)),
                 RESOLVED_B, id="a conflict is resolved under the integrate story"),
    pytest.param(Given(branches=CONFLICTING, plays={"resolve": [Garbles("not json")]}), when(stories=PAIR),
                 IntegrateEscalation(B_ID, FILES, GAVE_UP),
                 Seen(merging=True, merges=(TIP_A,), phases=("resolve", "resolve"), story="escalated",
                      subtasks=((B_ID, "escalated"),), recorded=2),
                 id="a resolver that does not finish escalates and leaves the merge for a person"),
    pytest.param(Given(branches=CONFLICTING, stopping="resolve"), when(stories=PAIR),
                 IntegrateEscalation(B_ID, FILES, PARKED),
                 Seen(merges=(TIP_A, TIP_B), phases=("resolve",), story="escalated", subtasks=((B_ID, "stopped"),),
                      recorded=2),
                 id="a stopped resolver walk escalates the same way"),
    pytest.param(Given(branches=CONFLICTING), when(stories=(A, B_FREE, C)),
                 IntegrateSuccess(BRANCH, WT, (A_ID, B_ID, C_ID), (B_ID, C_ID)),
                 Seen(merges=(TIP_A, TIP_B, TIP_C), phases=("resolve", "resolve"), story="done",
                      subtasks=((B_ID, "done"), (C_ID, "done")), recorded=2, ran=("suite",) * 3),
                 id="two conflicting tips walk once each under one integrate story"),
    pytest.param(Given(branches=CONFLICTING, before=finished), when(stories=PAIR),
                 IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), BOTH,
                 id="a relaunch after a person finished the merge succeeds without walking"),
    pytest.param(Given(branches=CONFLICTING, suite=[GREEN, RED]), when(stories=PAIR), IntegrateEscalation(None, (), FAILED),
                 dataclasses.replace(RESOLVED_B, story="escalated"),
                 id="a failing final verification after a resolved conflict re-records the integrate story escalated"),
    pytest.param(Given(), when(repo_dir=Path("repo")),
                 raised(ValueError, "worktree_for needs an absolute repo_dir, got PosixPath('repo')"), NOTHING,
                 id="a relative repository is refused before any port"),
    pytest.param(Given(), when(stories=(EMPTY,)), IntegrateSuccess(BRANCH, WT, (), ()), Seen(cut=False, ran=("suite",)),
                 id="no story with a tip still verifies once and succeeds"),
    pytest.param(Given(checker=FOUND, before=mismatched), when(stories=PAIR, checks=CHECKS, repair_from=RESUME),
                 lambda digest: raised(CheckpointMismatchError, f"checkpoint check#0 was saved under digest {OTHER_DIGEST},"
                                       f" but workflow 'repair' has digest {digest}"),
                 Seen(merges=(TIP_A, TIP_B), story="started", subtasks=(("check", "started"),), recorded=1),
                 id="a checkpoint mismatch propagates"),
    pytest.param(Given(), when(stories=iter(CENSUS)), IntegrateSuccess(BRANCH, WT, ORDER, ()), ALL,
                 id="a one-shot iterator of stories is read once"),
    pytest.param(Given(known=False), when(),
                 raised(ValueError, f"verify.run_suite needs an existing absolute worktree directory, got {WT!r}"),
                 dataclasses.replace(ALL, ran=()), id="a refused final verification propagates after the merges"),
]


@pytest.mark.parametrize("given, when, then, left", ROWS)
def test_integrate(given, when, then, left):
    outcome, after = integrated(given, when)
    assert (outcome, after) == (then(repair_digest()) if callable(then) else then, left)


def test_a_second_integrate_on_the_same_service_records_the_integrate_story_again():
    a_repository(CONFLICTING)
    w = wired(commands=[(["pytest"], GREEN)], directories=[str(WT)])
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(RUN_ID, ()):
        records.record_run(a_run(config=CHECKED).model_copy(update={"repo_dir": REPO}))
        service = service_of(w)
        first = service.integrate(**when(stories=PAIR))
        git(REPO, "checkout", "-q", TIP_B)
        (REPO / "src" / "app.py").write_text("b again\n", encoding="utf-8")
        git(REPO, "commit", "-q", "-a", "-m", "b again")
        git(REPO, "checkout", "-q", "main")
        second = service.integrate(**when(stories=PAIR))
        after = seen(w, [kind for _run, kind in events(w)])

    resolved = IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,))
    assert (first, second, after) == (
        resolved, resolved,
        Seen(merges=(TIP_A, TIP_B, TIP_B), phases=("resolve", "resolve"), story="done", subtasks=((B_ID, "done"),),
             recorded=4, ran=("suite",) * 4),
    )


def test_without_a_checker_integrate_makes_the_calls_it_made():
    clean = integrated(Given(), when(stories=PAIR))
    resolved = integrated(Given(branches=CONFLICTING), when(stories=PAIR))

    assert (clean, resolved) == (
        (IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), BOTH),
        (IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)), RESOLVED_B),
    )


def test_a_clean_check_records_nothing_and_verifies():
    assert integrated(Given(), when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), dataclasses.replace(BOTH, ran=("check", "suite")),
    )


def test_findings_walk_the_repair_then_verify():
    given = Given(checker=[FOUND, CLEAN_CHECK])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
        Seen(merges=(TIP_A, TIP_B), phases=("fix",), story="done", subtasks=(("check", "done"),), recorded=2,
             ran=("check", "check", "suite")),
    )


@pytest.mark.parametrize("given, detail, left", [
    pytest.param(Given(checker=FOUND), NOT_CLEARED,
                 Seen(merges=(TIP_A, TIP_B), phases=("fix", "fix"), story="escalated", subtasks=(("check", "escalated"),),
                      recorded=2, ran=("check",) * 3),
                 id="the fixer gave up"),
    pytest.param(Given(checker=FOUND, stopped=True), FIX_STOPPED,
                 Seen(merges=(TIP_A, TIP_B), story="escalated", subtasks=(("check", "stopped"),), recorded=2, ran=("check",)),
                 id="the repair walk was stopped"),
])
def test_a_repair_that_does_not_finish_escalates_naming_no_story(given, detail, left):
    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (IntegrateEscalation(None, (), detail), left)


def test_a_broken_checker_escalates():
    assert integrated(Given(checker=NOT_FOUND), when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), BROKEN), Seen(merges=(TIP_A, TIP_B), ran=("check",)),
    )


def test_the_check_runs_after_the_last_merge_and_before_the_verification():
    assert integrated(Given(), when(checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, ORDER, ()), dataclasses.replace(ALL, ran=("check", "suite")),
    )


@pytest.mark.parametrize("given, arguments, then, left", [
    pytest.param(Given(branches={TIP_B: ["b.txt=b\n"], TIP_C: ["c.txt=c\n"]}), when(checks=CHECKS),
                 IntegrateEscalation(A_ID, (), f"cannot integrate into m7-integrate: story tip {TIP_A} does not exist in {REPO}"),
                 NOTHING, id="a missing tip"),
    pytest.param(Given(branches=CONFLICTING, before=unfinished), when(checks=CHECKS),
                 IntegrateEscalation(C_ID, (), UNFINISHED), Seen(merging=True), id="an unfinished merge"),
    pytest.param(Given(branches=CONFLICTING, plays={"resolve": [Garbles("not json")]}), when(stories=PAIR, checks=CHECKS),
                 IntegrateEscalation(B_ID, FILES, GAVE_UP),
                 Seen(merging=True, merges=(TIP_A,), phases=("resolve", "resolve"), story="escalated",
                      subtasks=((B_ID, "escalated"),), recorded=2),
                 id="a resolver that did not finish"),
])
def test_an_escalation_before_the_merges_end_makes_no_check(given, arguments, then, left):
    assert integrated(given, arguments) == (then, left)


def test_a_repair_after_a_conflict_records_the_integrate_story_once():
    given = Given(branches=CONFLICTING, checker=[FOUND, CLEAN_CHECK])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)),
        Seen(merges=(TIP_A, TIP_B), phases=("resolve", "fix"), story="done", subtasks=((B_ID, "done"), ("check", "done")),
             recorded=2, ran=("suite", "check", "check", "suite")),
    )


def test_a_refused_check_propagates_before_anything_is_walked_or_verified():
    blank = CheckConfig(commands=[" "])
    refusal = f"check.run needs at least one checker command, got {(' ',)!r}"

    assert integrated(Given(), when(stories=PAIR, checks=blank)) == (
        raised(ValueError, refusal), Seen(merges=(TIP_A, TIP_B)),
    )


def test_a_failing_verification_after_a_done_repair_re_records_the_story_escalated():
    given = Given(checker=[FOUND, CLEAN_CHECK], suite=RED)

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), FAILED),
        Seen(merges=(TIP_A, TIP_B), phases=("fix",), story="escalated", subtasks=(("check", "done"),), recorded=2,
             ran=("check", "check", "suite")),
    )


def test_the_repair_is_given_the_callers_suite_and_opt_out():
    fresh_sandbox()
    a_repository(SEPARATE)
    w = wired(commands=[(["checker"], FOUND)], directories=[str(WT)])
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(RUN_ID, ()):
        records.record_run(a_run(config=CHECKED).model_copy(update={"repo_dir": REPO}))
        outcome = service_of(w).integrate(
            **when(stories=PAIR, checks=CHECKS, commands=[], allow_no_verification=True), stop=a_stop(True),
        )
        checkpoint = records.latest_checkpoint("check")

    assert checkpoint is not None
    [item] = checkpoint.agent["context_pool"]["items"]
    bound = {key: item["content"][key] for key in ("suite_cmds", "allow_no_verification", "caller_provided",
                                                    "provided_verification")}
    assert (outcome, bound) == (
        IntegrateEscalation(None, (), FIX_STOPPED),
        {"suite_cmds": [], "allow_no_verification": True, "caller_provided": False, "provided_verification": None},
    )


def test_a_repair_walk_error_propagates_and_leaves_the_story_started():
    given = Given(checker=FOUND, config=RunConfig())

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        raised(SubtaskWalkError, "the repair workflow needs a checker, and the walk was given none"),
        Seen(merges=(TIP_A, TIP_B), story="started", subtasks=(("check", "started"),), recorded=1, ran=("check",)),
    )


def test_the_repair_walk_is_given_the_integrations_stop():
    given = Given(checker=FOUND, stopping="fix")

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), RECHECK_STOPPED),
        Seen(merges=(TIP_A, TIP_B), phases=("fix",), story="escalated", subtasks=(("check", "stopped"),), recorded=2,
             ran=("check",)),
    )


def test_a_broken_checker_after_a_resolved_conflict_re_records_the_story_escalated():
    given = Given(branches=CONFLICTING, checker=NOT_FOUND)

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), BROKEN),
        Seen(merges=(TIP_A, TIP_B), phases=("resolve",), story="escalated", subtasks=((B_ID, "done"),), recorded=2,
             ran=("suite", "check")),
    )


def test_a_saved_repair_walk_is_resumed_and_no_new_check_is_made():
    given = Given(checker=[FOUND, CLEAN_CHECK], before=parked)

    assert integrated(given, when(stories=PAIR, checks=CHECKS, repair_from=RESUME)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
        Seen(merges=(TIP_A, TIP_B), phases=("fix",), story="done", subtasks=(("check", "done"),), recorded=2,
             ran=("check", "suite")),
    )


def test_a_resumed_repair_that_does_not_finish_escalates_as_a_fresh_one_does():
    given = Given(checker=FOUND, before=parked)

    assert integrated(given, when(stories=PAIR, checks=CHECKS, repair_from=RESUME)) == (
        IntegrateEscalation(None, (), NOT_CLEARED),
        Seen(merges=(TIP_A, TIP_B), phases=("fix", "fix"), story="escalated", subtasks=(("check", "escalated"),),
             recorded=2, ran=("check", "check")),
    )


def test_a_saved_repair_walk_is_ignored_without_a_checker():
    assert integrated(Given(checker=FOUND), when(stories=PAIR, repair_from=SAVED_REPAIR)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), BOTH,
    )


CHECKED_RUN = RunConfig(check=CheckConfig(commands=["true"]))


def test_a_repair_resumed_from_a_checkpoint_of_another_digest_is_refused():
    repository = a_repository(profile=VERIFIED_PROFILE)
    w = wired(
        cards=[CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")],
        repository=repository,
        directories=[str(repository / ".claude/worktrees/t/task-c-00000000")],
    )
    settled = w.runs.settle(
        SettleRun(w.repository, card=w.ids["C"], branch_prefix="t", base_branch="main", isolation="none"),
    )
    assert isinstance(settled, RunSettled), settled
    result = w.runs.run(StartRun(
        RunCard(w.ids["C"], "t"), settled.root, settled.base_branch, commands=settled.settings.verify,
        launcher=settled.launcher,
    ))
    assert isinstance(result, RunReported), result
    records = w.app.ports.runs.records
    records.locate(w.repository)
    saved = records.run_checkpoint(result.report["run_id"], w.ids["C"])
    assert saved is not None and saved.workflow == "task", saved
    launched = list(w.agent.launches)

    walker = w.app.ports.runs.walker(a_run(config=CHECKED_RUN))
    with pytest.raises(CheckpointMismatchError, match=r"was saved under digest .*, but workflow 'repair' has digest"):
        walker.walk_repair(
            story_id=w.ids["S"], subtask=a_subtask_run(w.ids["C"]), repo_dir=w.repository, commands=("true",),
            extra_context={}, stop=None, resume_from=saved,
        )

    assert w.agent.launches == launched


UNSAVED = RunCheckpoint(
    run_id="20261006T120000Z-eee43099", card_id=a_card_uuid("cccc0001"), seq=3, workflow="task", digest="d",
    reason="turn", agent={},
)


@pytest.mark.parametrize("method", [
    pytest.param("walk_task", id="task"),
    pytest.param("walk_repair", id="repair"),
    pytest.param("walk_integrate", id="integrate"),
])
def test_a_walk_resumed_from_a_checkpoint_with_no_saved_time_is_refused(method):
    w = wired(repository=a_repository())
    walker = w.app.ports.runs.walker(a_run(config=CHECKED_RUN))
    arguments: dict[str, object] = {
        "story_id": a_card_uuid("cccc0000"), "subtask": a_subtask_run(UNSAVED.card_id), "repo_dir": w.repository,
        "commands": ("true",), "extra_context": {}, "stop": None, "resume_from": UNSAVED,
    }
    if method == "walk_task":
        arguments |= {
            "card": Card(id=UNSAVED.card_id, title="task", status="todo"),
            "parent_story": Card(id=a_card_uuid("cccc0000"), title="story", status="todo"),
            "stop": StopSignal(),
        }

    with pytest.raises(ValueError, match="carries no saved time") as raised:
        getattr(walker, method)(**arguments)

    assert (str(raised.value), w.agent.launches) == (
        f"checkpoint {UNSAVED.card_id}#3 carries no saved time to continue from", [],
    )
```

- [ ] **Step 4: Run it**

Run: `uv run pytest -q --durations=10 tests/modules/runs/application/services/test_integration_service.py`
Expected: `44 passed` in about 16 to 25 s; the slowest about 1.5 s
(`test_a_repair_resumed_from_a_checkpoint_of_another_digest_is_refused`, unchanged by this card).

- [ ] **Step 5: See each test fail for the right reason**

Flip one expectation at a time, run the one test, read the failure, put it back:
- `ROWS`, `id="a conflict is resolved under the integrate story"`: expected `IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ())`.
  Expected failure: the real result's `resolved` is `(B_ID,)`.
- `ROWS`, `id="a stopped resolver walk escalates the same way"`: change `subtasks=((B_ID, "stopped"),)` to
  `((B_ID, "done"),)`. Expected failure: the store holds the subtask `stopped`.
- `ROWS`, `id="a merge already in progress escalates without walking"`: change `Seen(merging=True)` to `Seen()`.
  Expected failure: `MERGE_HEAD` exists in `WT`.
- `ROWS`, `id="a checkpoint mismatch propagates"`: change `OTHER_DIGEST` in the expected message to `"x"`. Expected
  failure: the real message names `0000...0000`.
- `test_findings_walk_the_repair_then_verify`: change `ran=("check", "check", "suite")` to `("check", "suite")`.
  Expected failure: the recheck ran the checker a second time.
- `test_a_saved_repair_walk_is_resumed_and_no_new_check_is_made`: change `ran=("check", "suite")` to
  `("check", "check", "suite")`. Expected failure: only the recheck ran the checker.
- `test_the_repair_is_given_the_callers_suite_and_opt_out`: change `"allow_no_verification": True` to `False`.
  Expected failure: the checkpoint's context holds `True`.

Run each with: `uv run pytest -q "tests/modules/runs/application/services/test_integration_service.py::<id>"`.

- [ ] **Step 6: Diff the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_integration_service.py | grep :: > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt`
Expected: exactly these two lines gone, nothing added:

```
< tests/modules/runs/application/services/test_integration_service.py::test_integrate[a merge in progress after a resolved conflict re-records the integrate story escalated]
< tests/modules/runs/application/services/test_integration_service.py::test_integrate[a subtask walk error propagates and leaves the story started]
```

- [ ] **Step 7: Update the test map**

In `docs/project/engine-test-map/test_integration.md`:

1. Finding 2: replace

```
   place, a person's commit kept on relaunch, the suite run in the integration worktree) is proved here as the calls
   integrate makes and the answers it reads. That git answers as scripted is proved by `workflow`'s `test_merge_tip`
   table and the `git`-tier `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`. End to
```

with

```
   place, a person's commit kept on relaunch, the suite run in the integration worktree) is proved here over real `git`
   in a sandbox repository: `IS::test_integrate` reads the merge commits and the `MERGE_HEAD` git holds. That git
   answers as scripted is proved by `workflow`'s `test_merge_tip` table and the `git`-tier
   `test_git_cli_integrate.py::test_what_each_integrate_command_does_to_a_repository`. End to
```

2. In `## Tests`, the row `test_resolve_conflict_walks_integrate_with_the_same_arguments:633`: replace its note
   ``row `a conflict is resolved under the integrate story`'s journal`` with
   ``row `a conflict is resolved under the integrate story` (the subtask and the story the store holds)``.

3. In `## Added`, delete these two rows:

```
| `IS::test_integrate` | row `a merge in progress after a resolved conflict re-records the integrate story escalated` |
| `IS::test_integrate` | row `a subtask walk error propagates and leaves the story started` |
```

In `docs/project/engine-test-map/README.md`, line 1406, change the last column from `12` to `10`:

```
| [test_integration.md](test_integration.md) | `tests/test_integration.py` | `da5cbc72` | 13 | 12 | 1 | 10 |
```

Run: `uv run pytest -q tests/architecture`
Expected: all pass (`test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py`,
`test_no_wall_clock.py`, `test_fakes_are_edges.py` among them).

- [ ] **Step 8: Delete what nothing names**

Run: `for f in FakeWorkflowSteps FakeSubtaskWalker FakeRunRecords CLEAN_CHECK; do echo "$f: $(grep -rlw $f tests | grep -v '^tests/fakes/' | wc -l)"; done`
Expected: every count above 0 (the fakes keep users in `story_rig.py` and other batches); nothing is deleted and
`LEGACY_RUNS` does not change.

- [ ] **Step 9: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 10: Commit**

```bash
git add -A tests docs/project/engine-test-map
git commit -F - <<'MSG'
tests(runs): integration_service runs the real code

Each integration runs IntegrationService over the wired program's real workflow steps, walker and records: a sandbox
repository with real git (SEPARATE: each story tip adds its own file; CONFLICTING: the tips of B and A both write
README.md and src/app.py, those of C and A docs/c.md), the run recorded and held in the real store, the ScriptedAgent
as the resolver and the fixer, and FakeCommandRunner answering the suite and the checker. A test asserts the outcome
or the error, and what the integration left: the worktree, MERGE_HEAD, the tips the integration branch holds a merge
commit of, the agent phases launched, the integrate story and its subtasks as the store holds them, how many times the
call recorded the story, and the commands run, in order.

Real conditions in place of the fakes' scripts: a held milestone is a branch that already merged every tip; a merge
in progress is a conflicting merge started by hand; a person's finished merge is a commit on the branch; a failing
merge is an untracked file the merge would overwrite; a resolver that gives up garbles its result; a stop is the
integration's stop triggered before the call or by the resolver or the fixer; findings are the checker's findings
document; a broken checker is one that cannot start; a refused check is a blank checker command; a repair walk error
is a run with no checker; a resumed repair continues the checkpoint a stopped repair of the same run parked; a
checkpoint mismatch is that checkpoint under another digest.

The code wins: the conflict files are in git's order (README.md, src/app.py); a stopped walk's detail names phase
None; the escalated resolver's and the capped fixer's details are the workflow's own; a broken checker's message ends
with its argv; the blank checker's refusal shows the commands as a tuple. Not observable over real code: that every
tip is looked up before any merge (the tests assert nothing is cut or merged) and the resolver's binding keys (the
repair's are read from its parked checkpoint).

Map: test_integration.md drops the two rows below from Added and no longer names a journal; README's Added for it is 10.

Time: the file takes about 16-25 s for 44 tests (0.3-1.5 s each: the sandbox repository, the store's SQLite, real
merges and, for a resolver or a fixer, one or two agent launches); it averages over 150 ms. The slowest (about 1.5 s)
is the unchanged test_a_repair_resumed_from_a_checkpoint_of_another_digest_is_refused, which walks a whole card run.

Dropped: tests/modules/runs/application/services/test_integration_service.py::test_integrate[a merge in progress after a resolved conflict re-records the integrate story escalated]: fake-only (a resolver walk ends done only once the held merge gate sees no MERGE_HEAD, so the next merge never meets one in progress; the re-record on escalation is kept by the row "a failing final verification after a resolved conflict re-records the integrate story escalated" and test_a_broken_checker_after_a_resolved_conflict_re_records_the_story_escalated)
Dropped: tests/modules/runs/application/services/test_integration_service.py::test_integrate[a subtask walk error propagates and leaves the story started]: fake-only (SubtaskWalkError comes from the workflow's WalkRefused, a wiring fault; an integrate walk carries no flow and no checker and IntegrationService builds its context itself, so no edge makes the real walker refuse it; the repair walk's error is kept in test_a_repair_walk_error_propagates_and_leaves_the_story_started)
MSG
```

(Add the attribution trailer the session asks for before `MSG`.)

---

## Self-review (against the card)

- **Deliverable:** the one file runs the real code over `wired(...)` (Task 2); ids kept except two, both named under
  `Dropped:` with their reason (Task 2, Steps 6 and 10). No fake or helper loses its last user (Step 8).
- **Recipe steps 1 to 9:** Task 2 Steps 1 (ids), 2 (`xarch where`), 3 (wiring and assertions moved: recipe 3 and 5),
  5 (flips: recipe 4), 3's map table and the Dropped list (recipe 6), 8 (recipe 7), 4 and 6 (recipe 8), 9 and 10
  (recipe 9). `wired.py` needs no new keyword.
- **Edge knob:** Task 1, its own commit, with a test; out-of-scope files untouched.
- **Story G rules:** journal assertions moved to the store (stories, subtasks, `story_upsert` events), the repository
  (merge commits, `MERGE_HEAD`, the worktree) and the edges (`agent.launches`, `fakes.commands.calls`); the scripted
  `SubtaskWalkError` and `CheckpointMismatchError` became real conditions or were dropped as fake-only.
- **Map rows:** the two dropped ids' rows go from `## Added`; no other row names a renamed or removed test.
- **Timing:** reported in Review Focus 5 and the commit body.
- **Probed:** the whole file of Task 2 and the knob of Task 1 were run by the planner over this checkout: 44 passed
  (three runs, 16 to 23 s), `ruff check` clean, `xarch check --strict` clean, `tests/architecture` 147 passed with the
  map edits, and the whole `uv run pytest -q` 16049 passed with both tasks applied. The tree was then put back:
  the engineer applies both tasks from this plan.
