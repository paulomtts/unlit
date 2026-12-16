# RC.49 tests(workflow): test_agent_runner.py (first half) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the first 13 test functions of `tests/modules/workflow/application/services/test_agent_runner.py` (from the
top of the file through `test_a_retryable_gate_failure_feeds_its_message_back`) build `AgentRunnerService` as
`bootstrap/` does, over a `wired(...)` program: the real role files, the real `HarnessLauncher` over `FakeProcessLauncher`
and the `ScriptedAgent`, the real run journal of a run held in the sandbox, and the real attempt folders on disk. Every id
is kept. The second half of the file (Task 50) stays on the old `a_rig` untouched.

**Architecture:** A new builder `a_wired_rig(stack, plays, *, folders, settings)` sits beside the old `a_rig`. It
calls `wired(now=NOW, plays={"explore": plays})`, holds the run `run-1` through `running(w, RUN_ID)` (closed by an
`ExitStack` fixture), and builds the runner over `w.app.ports.workflow` exactly as `wired.walk_service` does. What the
old rig read from own-code fakes is read from the real program: phase and attempt records from the run's events
(`w.app.ports.runstore.events_reader`), the briefs from the prompt files `ScriptedAgent.launches` names, the launches
from the `FakeProcessLauncher.calls` edge fake, the dispatch-file calls from `Touched`, a pass-through over the real
dispatch files (the pattern of `Seen` in `services/test_check_service.py` and `Loads` in
`services/test_declared_workflows_service.py`). A scripted result becomes a `Garbles(text)` play; a clean exit with no
result `Exits(0, "")`; a non-zero exit `Exits(code, "")`; a usage-limit hit `Exits(1, "You've hit your session limit\n")`;
a timeout a new `TimesOut(1.25)` play (Task 1).

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card is the brief; the milestone spec and plan live on the local branch
`docs/real-code-tests-spec` (commit `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 49, "The
migration recipe"). If that branch moved: `git show f649c345:<same path>`.

### The card's work (prepended as the spec of this plan)

- Files (`tests/modules/workflow/application/`): `services/test_agent_runner.py`, its first half by test functions in
  file order: every test function from the top of the file through `test_a_retryable_gate_failure_feeds_its_message_back`.
  Task 50 migrates from `test_a_gate_failure_keeps_the_dispatchs_own_result` to the end. Module-level builders both
  halves use: this card adds the wired version beside the old one under a new name; the next card removes the old one
  when its last user moves.
- Deliverable: these tests run the real code over `wired(...)`, with their ids kept or named under `Dropped:`; a fake or
  helper with no user left is deleted with its port test and its `LEGACY_WORKFLOW` entry.
- Story F keeps `FakeGitPort`, `FakeCommandRunner`, `FakeSleeper` and `FakeClock`. What goes (when nothing names it):
  `FakeDispatchFiles`, `FakeRoleFiles`, `FakeAgentLauncher`, `FakeRecordedRuns`, `FakeStopCheck`, and the mock of
  `PhaseJournal`.
- Recipe, per the plan: a scripted `FakeAgentLauncher` result becomes a play of the `ScriptedAgent`; a scripted end
  becomes `Ends(outcome)`; an assertion on `launcher.calls` or `.prompts` becomes one on `agent.launches` and the brief
  file. An assertion on a mocked journal becomes a read of the recorded run (`app.runstore`). Steps: record the ids;
  read; swap the wiring; see each test fail for the right reason with its outcome flipped; move the assertions; inject
  failures at the edge or drop by name; delete what nothing names; check ids and durations; gates; commit.
- Out of scope: the second half of the file; every other file of Story F; `tests/fakes/edges.py` and
  `tests/fakes/scripted_agent.py` except a needed knob as its own small commit with a test; `tests/fakes/fake_board_port.py`;
  `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change in `unlit/`.

### What the code says (code wins over the card)

- `uv run xarch where tests/modules/workflow/application/services/test_agent_runner.py`: integration tier; may import
  its module's `application/services/`, `application/logic/`, `domain/`, `application/ports/`, `contract/`, `kernel/`,
  `bootstrap/`, `tests/fakes/`, and test code from `tests/modules/workflow/`. It may **not** import
  `unlit.modules.harness.contract` (checked: `xarch check --strict` reports "a test of services/ (integration tier) may
  not import contract/ of modules/harness"). So the test cannot build the harness `Outcome` that `Ends(outcome)` takes,
  nor script `FakeProcessLauncher.answers`. The plan's `Ends(outcome)` for a scripted end is replaced by `Exits(code, "")`
  for an exit and by a new edge knob `TimesOut(duration)` for a timeout (Task 1).
- `ScriptedAgent.play` reads the brief's result contract before any play and raises `LookupError` when there is none.
  A phase with no result (`spec_phase()`, `result=None`) gets a brief with no result contract, so three rows
  (`a result-less phase returns None`, `a result-less phase redispatches a bad exit`,
  `a result-less phase runs its gates against None`) could not be played at all. The knob of Task 1 reads the contract
  only for a play that writes a result (`Passes`, `Answers`, `Garbles`, or an `Acts` whose `then` is one).
- The card names `tests/acceptance/test_edges.py` for a knob's test; the `ScriptedAgent`'s own tests live in
  `tests/modules/harness/application/test_scripted_agent.py` (`tests/acceptance/test_edges.py` tests the wiring of the
  edges, not the agent), so the knob's tests go there.
- `RENDERED.text` is `# phase: explore\n# role: explorer\n`, and the `ScriptedAgent` keys its plays by the brief's
  `# phase:` head, so every launch of these tests, whatever `AgentPhase.name` is, plays from the `"explore"` list, in
  launch order: one `plays` sequence per rig reproduces the old single `results` sequence.
- The real role files have the shipped `explorer` bundle (no methodology, `default_model = {claude = "sonnet"}`); the
  real harness module's default harness is `claude`. The dispatch is therefore `Target("claude", "sonnet")` on the
  shipped bundle, not the old `Target("fake", "fake-model")` on `EXPLORER`. The tests derive both from
  `w.app.ports.workflow.roles.load("explorer")`.
- The run folder of the run `run-1` held through `running(w, "run-1")` is `DATA / "unlit" / "runs" / "run-1"` (checked
  in a spike: `place.folder.relative_to(SANDBOX) == data/unlit/runs/run-1`); the builder asserts it.
- A launch the `ScriptedAgent` plays with `Garbles` or `Exits` answers `duration` `0.0`, so a clean attempt's terminal
  record carries `0.0`, not the old fake's `1.25`. `TimesOut(1.25)` keeps the timeout row's `1.25`.
- The real journal records the phase and attempt rows as `phase_upsert` and `attempt_upsert` events of the held run,
  each with `story_id`, `card_id`, `phase`, and the payload as `RunstoreJournal` writes it (checked in a spike: an
  attempt payload has `n`, `dispatch` (a `Dispatch` dump), `status`, `exit_code`, `duration`, `prompt_path`,
  `result_path`, `stdout_path`).
- After this card the old module-level names `TIMEOUT`, `LIMITED`, `no_file`, `LOG_1`, `DISPATCH_1`,
  `SPEC_WITHOUT_PATH_DETAIL` and `folders_of` have no user left in the second half (checked with `grep -cw` over lines
  530 to the end): they are deleted. Every other old name (`a_rig`, `Rig`, `ran`, `phases_of`, `attempts_of`,
  `last_detail`, `reads_of`, `attempt_folder`, `result_path`, `not_json`, `brief`, `INVALID_DETAIL`, `PROMPT_1`, `CLEAN`,
  `EXIT_2`, `EXIT_3`, `CONTEXT`, `SETTINGS`, ...) still has a user in the second half and stays.
- No fake loses its last user in this card: the second half still uses `FakeAgentLauncher`, `FakeDispatchFiles`,
  `FakeRecordedRuns`, `FakeRoleFiles`, `FakeStopCheck` and the `PhaseJournal` mock. `LEGACY_WORKFLOW` and `LEGACY_MOCKS`
  do not change.
- `docs/project/engine-test-map/` names `R::test_gates_through_the_runner[...]` rows (in `test_dispatch.md`); every id
  is kept, so no row changes.

## Global Constraints

- Tests run real code and fake only the edges (the ten of spec section 4.1 plus `Mock(spec=Reexec)`); disk and SQLite
  are real, in the sandbox. A fake is never added for `unlit`'s own code, disk or SQLite.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under
  `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- Run `uv run xarch where <path>` before creating any file, source or test.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/` and `tests/soak/` are not edited; nothing imports from `tests/scenario/`.
- The profile `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` and `guards.dead-code.known` are not
  edited; no profile, guard, gate or existing test is loosened.
- A row of `docs/project/engine-test-map/` that names a test this card renames or removes is updated in this card.
- No test outside `tests/scenario/` reads or asserts on the wall clock.
- The pinned `am` checkout is read, never edited. A card starts no run and pushes nothing.
- The repository is public: no private project name, personal path or personal detail in code, tests or docs.
- Every step fits well inside 30 minutes; a card that turns out larger stops and reports the split it needs.
- Gates, all green at the end of each task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Each commit carries the `Plan-Hash:` trailer the implement brief names (its `## plan_hash` section), when it names one.

## Review Focus

1. A row whose new play no longer reaches the path its id names (for instance `Exits(0, "")` for "no result file" now
   also writes an empty log; `Exits(3, "")` writes no result where the old fake wrote `VALID`): Task 2 Step 4 flips one
   row per outcome and reads the failure; `test_the_runner_never_opens_the_log` pins the log on disk for every end.
2. A result-less phase on the scripted agent: a brief with no result contract must be playable by a play that writes no
   result and still be refused for one that writes a result. Task 1 pins both
   (`test_a_play_that_writes_no_result_plays_a_brief_without_a_result_contract`), with the existing
   `test_a_brief_without_a_result_contract_is_a_bug_of_the_test` kept as it is.
3. A duration lost between the launcher and the record: the terminal attempt record must carry the end's own duration
   (`0.0` for a played exit, `1.25` for `TimesOut(1.25)`), and the timeout's `exit_code` `None`. Owned by
   `test_the_terminal_attempt_record` (Task 2).
4. State leaking between two runner calls of one rig, or between tests: two calls write `explore.N` and `spec.N` folders
   under one card folder and must number from 1 each (`test_each_call_gets_its_own_redispatch`); the sandbox is emptied
   before every test by the module's `conftest.py`, and the held run is released by the `stack` fixture.
5. The second half breaking while the first moves: the old `a_rig` and every helper it uses stay; Task 2 Step 8 runs
   the whole file and checks the second half's ids are unchanged.

---

### Task 1: The scripted agent times out, and plays a brief with no result contract when it writes no result

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (classes after `Exits`, `Acts.then`, `Play`, `ScriptedAgent` docstring,
  `ScriptedAgent.play`, a new `_ended` function)
- Test: `tests/modules/harness/application/test_scripted_agent.py`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: `tests.fakes.scripted_agent.TimesOut(duration: float = 0.0, output: str = "")`, a frozen dataclass and a
  member of `Play` and of `Acts.then`'s type. A `TimesOut` launch writes no result file, appends `output` to
  `stdout_path` (its folders made, so the file exists even for `""`), and answers
  `Outcome(argv, None, True, duration, stdout_path)`. `Ends`, `Exits` and `TimesOut` (directly or as an `Acts`'s
  `then`) never read the brief's result contract, so they play a brief that has none.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/harness/application/test_scripted_agent.py`, add `TimesOut` to the import from
`tests.fakes.scripted_agent` (keep the names sorted):

```python
from tests.fakes.scripted_agent import (
    EXPLORE_SUMMARY,
    Acts,
    AgentLaunch,
    Answers,
    Ends,
    Exits,
    Garbles,
    Passes,
    ScriptedAgent,
    TimesOut,
    both_sides,
)
```

Then add these two tests right after `test_an_exiting_launch_prints_its_output_and_writes_no_result`:

```python
def test_a_timing_out_launch_prints_its_output_writes_no_result_and_answers_a_timeout() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent({"review": [TimesOut(1.25, "partial output\n")]}).play(argv, CWD, LOG)

    assert (outcome, result.exists(), LOG.read_text(encoding="utf-8")) == (
        Outcome(argv, None, True, 1.25, LOG), False, "partial output\n")


def test_a_play_that_writes_no_result_plays_a_brief_without_a_result_contract() -> None:
    argv, brief, result = _brief(contract=False)
    ended = Outcome(argv, 0, False, 2.0, LOG)
    seen: list[str] = []
    agent = ScriptedAgent({"review": [Exits(2, ""), TimesOut(), Acts(lambda: seen.append("acted"), Ends(ended))]})

    outcomes = [agent.play(argv, CWD, LOG) for _ in range(3)]

    assert outcomes == [Outcome(argv, 2, False, 0.0, LOG), Outcome(argv, None, True, 0.0, LOG), ended]
    assert (agent.launches, seen, result.exists(), LOG.read_text(encoding="utf-8")) == (
        [AgentLaunch("review", "reviewer", CWD, brief)] * 3, ["acted"], False, "")
    refusing = ScriptedAgent({"review": [Acts(lambda: seen.append("refused"), Garbles("{}"))]})
    with pytest.raises(LookupError, match="Result contract"):
        refusing.play(argv, CWD, LOG)
    assert (refusing.launches, seen) == ([], ["acted"])
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: collection error, `ImportError: cannot import name 'TimesOut' from 'tests.fakes.scripted_agent'`.

- [ ] **Step 3: Write the knob**

In `tests/fakes/scripted_agent.py`:

(a) Right after the `Exits` class, add:

```python
@dataclass(frozen=True)
class TimesOut:
    """Write no result file, append `output` to `stdout_path` (its folders made), and answer a timed-out outcome: no
    exit code, `timed_out` true, `duration` seconds."""

    duration: float = 0.0
    output: str = ""
```

(b) In `Acts`, change the `then` field to:

```python
    then: Passes | Answers | Garbles | Ends | Exits | TimesOut = Passes()
```

(c) Change `Play` to:

```python
Play = Passes | Answers | Garbles | Ends | Acts | Exits | TimesOut
"""What the agent does on one launch."""
```

(d) In the `ScriptedAgent` class docstring, replace

```
    phase's own values (see `play`). An `Acts` launch calls its effect, then plays its `then` (see `Acts`); an `Exits`
    launch prints its output and exits its code (see `Exits`).
```

with

```
    phase's own values (see `play`). An `Acts` launch calls its effect, then plays its `then` (see `Acts`); an `Exits`
    launch prints its output and exits its code (see `Exits`); a `TimesOut` launch prints its output and times out (see
    `TimesOut`).
```

(e) In the `play` docstring, replace

```
        `Ends` writes nothing and answers its outcome. `Exits` writes no result file, appends its `output` to
        `stdout_path` (its folders made) and answers `Outcome(argv, code, False, 0.0, stdout_path)`. `Acts` calls its
        `effect` once the launch is recorded, then acts out its `then` as this launch's play; what `effect` raises
        propagates, and nothing is written. A brief with no `-p` sentence in `argv`, no `# phase:`/`# role:` head, or no
        result contract with a path and a `json` fence raises `LookupError` before anything is recorded; a missing brief
        file raises `FileNotFoundError`; a schema property the agent cannot fill raises `ValueError`.
```

with

```
        `Ends` writes nothing and answers its outcome. `Exits` writes no result file, appends its `output` to
        `stdout_path` (its folders made) and answers `Outcome(argv, code, False, 0.0, stdout_path)`. `TimesOut` writes no
        result file, appends its `output` to `stdout_path` (its folders made) and answers
        `Outcome(argv, None, True, duration, stdout_path)`. `Acts` calls its `effect` once the launch is recorded, then
        acts out its `then` as this launch's play; what `effect` raises propagates, and nothing is written. A brief with
        no `-p` sentence in `argv` or no `# phase:`/`# role:` head raises `LookupError` before anything is recorded; so
        does a brief with no result contract with a path and a `json` fence when the play (or an `Acts`'s `then`) is
        `Passes`, `Answers` or `Garbles`. `Ends`, `Exits` and `TimesOut` never read the result contract. A missing brief
        file raises `FileNotFoundError`; a schema property the agent cannot fill raises `ValueError`.
```

(f) Replace the body of `play` (everything after the docstring) with:

```python
        brief = _brief_path(argv)
        text = brief.read_text(encoding="utf-8")
        phase, role = _head(text, brief)
        launch = len([earlier for earlier in self.launches if earlier.phase == phase])
        chosen = _chosen(self.plays.get(phase, ()), launch)
        played = chosen.then if isinstance(chosen, Acts) else chosen
        if isinstance(played, Ends | Exits | TimesOut):
            self.launches.append(AgentLaunch(phase, role, cwd, brief))
            if isinstance(chosen, Acts):
                chosen.effect()
            return _ended(played, argv, stdout_path)
        result_path, schema = _contract(text, brief)
        self.launches.append(AgentLaunch(phase, role, cwd, brief))
        if isinstance(chosen, Acts):
            chosen.effect()
        if isinstance(played, Garbles):
            content, verb = played.text, "garbles"
        else:
            fields = played.fields if isinstance(played, Answers) else {}
            payload = _answered(passing_payload(schema), fields, phase)
            _work(phase, text, cwd, launch + 1)
            computed = _computed(phase, text, cwd, payload)
            content = json.dumps({**payload, **{key: value for key, value in computed.items() if key not in fields}})
            verb = "answers" if isinstance(played, Answers) else "passes"
        result_path.parent.mkdir(parents=True, exist_ok=True)
        result_path.write_text(content, encoding="utf-8")
        stdout_path.parent.mkdir(parents=True, exist_ok=True)
        with stdout_path.open("a", encoding="utf-8") as log:
            log.write(f"scripted agent: {phase} {verb}\n")
        return Outcome(argv, 0, False, 0.0, stdout_path)
```

(g) Right after `passing_payload`, add:

```python
def _ended(played: Ends | Exits | TimesOut, argv: list[str], stdout_path: Path) -> Outcome:
    """The outcome of a play that writes no result: an `Ends`'s own; an `Exits` or a `TimesOut` first appends its
    `output` to `stdout_path`, its folders made."""
    if isinstance(played, Ends):
        return played.outcome
    stdout_path.parent.mkdir(parents=True, exist_ok=True)
    with stdout_path.open("a", encoding="utf-8") as log:
        log.write(played.output)
    if isinstance(played, TimesOut):
        return Outcome(argv, None, True, played.duration, stdout_path)
    return Outcome(argv, played.code, False, 0.0, stdout_path)
```

- [ ] **Step 4: Run the agent's tests and every user of the agent**

Run: `uv run pytest -q tests/modules/harness/application/test_scripted_agent.py tests/modules/workflow/application tests/modules/runs/application/test_wired_card.py`
Expected: all pass (the two new tests included; `test_a_brief_without_a_result_contract_is_a_bug_of_the_test` and
`test_a_contract_without_a_path_or_a_fence_or_a_fillable_schema_is_a_bug_of_the_test` unchanged and green).

- [ ] **Step 5: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

```bash
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -F - <<'MSG'
tests(fakes): the scripted agent times out, and plays a brief with no result contract

TimesOut(duration, output) writes no result, appends its output to the log and answers a timed-out outcome. Ends, Exits and TimesOut never read the brief's result contract, so a result-less agent phase can be played; Passes, Answers and Garbles still refuse a brief without one. The workflow integration tier may not import the harness Outcome that Ends takes, so TimesOut is how its tests script a timeout.

Code wins: the knob's tests live with the agent's own tests in tests/modules/harness/application/test_scripted_agent.py, not in tests/acceptance/test_edges.py.

Plan-Hash: <the ## plan_hash of the implement brief>
MSG
```

---

### Task 2: The first half of `test_agent_runner.py` runs the real code

**Files:**
- Modify: `tests/modules/workflow/application/services/test_agent_runner.py` (imports; delete `TIMEOUT`, `LIMITED`,
  `no_file`, `LOG_1`, `DISPATCH_1`, `SPEC_WITHOUT_PATH_DETAIL`, `folders_of`; replace everything from the line
  `S, OK, SI, GF, HE = "started", "ok", "schema_invalid", "gate_failed", "harness_error"` through the end of
  `test_a_retryable_gate_failure_feeds_its_message_back`, currently lines 267 to 527)

**Interfaces:**
- Consumes: `TimesOut(duration, output="")` and `Exits`, `Garbles`, `Play` from `tests/fakes/scripted_agent.py`
  (Task 1); `wired`, `running`, `Wired`, `WT`, `REPO` from `tests/modules/workflow/application/wired.py`; `DATA` from
  `tests/fakes/edges.py`.
- Produces (for Task 50, same module): `RUN_ID`, `RUN_AT`, `CARD_AT`, `CONTEXT_AT`, `SETTINGS_AT`, `NOTHING`,
  `EXITS_2`, `EXITS_3`, `TIMES_OUT`, `LIMIT_HIT`, `INVALID_AT`, `SPEC_WITHOUT_PATH_AT`, `PROMPT_AT_1`, `LOG_AT_1`;
  `attempt_at(n, phase="explore") -> Path`, `result_at(n, phase="explore") -> Path`,
  `no_result_at(n, phase="explore") -> str`, `not_json_at(n) -> str`; `class Touched(files: DispatchFiles)` with
  `calls: list[tuple[str, Path]]`; the `stack` fixture; `@dataclass class WiredRig(agent: AgentRunnerService, w: Wired,
  touched: Touched, role: RoleBundle)`; `a_wired_rig(stack, plays=(Garbles(VALID),), *, folders=(),
  settings=SETTINGS_AT) -> WiredRig`; `ran_in(rig, phase, context=CONTEXT_AT)`; `phase_records_in(rig) ->
  list[PhaseRecord]`; `attempt_records_in(rig) -> list[tuple[str, AttemptRecord]]`; `phases_in`, `attempts_in`,
  `last_detail_in`, `folders_launched`, `reads_in`, `briefs_in`, `brief_at(rig, n)`, `dispatch_at_1(rig) -> Dispatch`.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_agent_runner.py > /tmp/before.txt`
Expected: 125 ids collected (check the count with `grep -c '::' /tmp/before.txt`).

- [ ] **Step 2: Read**

Read lines 1 to 530 of the file (the first half and every builder it uses), `tests/modules/workflow/application/wired.py`
(`wired`, `running`, `walk_service`), `tests/fakes/scripted_agent.py` (`Garbles`, `Exits`, `TimesOut`, plays keyed by
the brief's `# phase:` head), `tests/fakes/fake_process_launcher.py` (`calls` = `(mode, argv, cwd, timeout,
stdout_path, handle)`), and `tests/modules/workflow/application/services/test_step_runner.py` lines 60 to 105 (the
`stack` fixture and `_events` reading a held run's events). The old rows script `results` and `ends` separately; the
new rows script one `plays` sequence, mapped as follows (the last play repeats, as the old last result and end did):

| old `results` + `ends` | new play |
|---|---|
| `VALID`, `TODO`, `INVALID`, `NOT_JSON`, `SPEC_VALID`, `SPEC_WITHOUT_PATH`, `EXPLORE_VALID` with `CLEAN` | `Garbles(<the same text>)` |
| `None` with `CLEAN` | `NOTHING` = `Exits(0, "")` |
| anything with `EXIT_2` / `EXIT_3` | `EXITS_2` / `EXITS_3` = `Exits(2, "")` / `Exits(3, "")` |
| `None` with `TIMEOUT` | `TIMES_OUT` = `TimesOut(1.25)` |
| `None` with `LIMITED` | `LIMIT_HIT` = `Exits(1, "You've hit your session limit\n")` |

- [ ] **Step 3: Swap the wiring**

(a) Imports. Add these lines to the import block (keep `ruff`'s isort order; `ruff check --fix` may sort them):

```python
from collections.abc import Iterable, Iterator, Sequence
from contextlib import ExitStack
from typing import Any

from tests.fakes.edges import DATA
from tests.fakes.scripted_agent import Exits, Garbles, Play, TimesOut
from tests.modules.workflow.application.wired import REPO, WT, Wired, running, wired
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles
```

and add `Dispatch` to the existing `from unlit.modules.workflow.domain.dispatch import (...)` list.

(b) Delete the module-level names that lose their last user in this card:

```python
TIMEOUT = ProcessEnd(None, True, 1.25, None)
```
```python
LIMITED = ProcessEnd(1, False, 1.25, LimitHit("session", None, "You've hit your session limit"))
```
```python
def no_file(n: int, phase: str = "explore") -> str:
    return f"the harness wrote no result file at {result_path(n, phase)}"
```
```python
SPEC_WITHOUT_PATH_DETAIL = Verdict.of_result_text(result_path(1, "spec"), SPEC_WITHOUT_PATH, SpecResult).detail
```
```python
LOG_1 = attempt_folder(1) / "stdout.log"
DISPATCH_1 = build_dispatch(target=Target("fake", "fake-model"), role=EXPLORER, cwd=WORKTREE, prompt_path=PROMPT_1,
                            attempt_dir=attempt_folder(1), timeout=45.0)
```
```python
def folders_of(launcher: FakeAgentLauncher) -> list[Path]:
    return [dispatch.result_path.parent for dispatch, _mode, _log in launcher.calls]
```

(c) Replace everything from the line `S, OK, SI, GF, HE = "started", "ok", "schema_invalid", "gate_failed",
"harness_error"` through the last line of `test_a_retryable_gate_failure_feeds_its_message_back` (the line
`    assert rig.launcher.prompts[1] == append_feedback(brief(2), (PLACEHOLDER,))`) with this block. The next line of
the file must stay the blank lines and `def test_a_gate_failure_keeps_the_dispatchs_own_result():`.

```python
S, OK, SI, GF, HE = "started", "ok", "schema_invalid", "gate_failed", "harness_error"

RUN_ID = "run-1"
RUN_AT = DATA / "unlit" / "runs" / RUN_ID
CARD_AT = RUN_AT / CARD_ID
CONTEXT_AT = {"card": CARD_ID, "worktree": WT, "repo_dir": REPO}
SETTINGS_AT = replace(SETTINGS, run_folder=RUN_AT)
NOTHING = Exits(0, "")
EXITS_2 = Exits(2, "")
EXITS_3 = Exits(3, "")
TIMES_OUT = TimesOut(1.25)
LIMIT_HIT = Exits(1, "You've hit your session limit\n")


def attempt_at(n: int, phase: str = "explore") -> Path:
    return CARD_AT / f"{phase}.{n}"


def result_at(n: int, phase: str = "explore") -> Path:
    return attempt_at(n, phase) / "result.json"


def no_result_at(n: int, phase: str = "explore") -> str:
    return f"the harness wrote no result file at {result_at(n, phase)}"


def not_json_at(n: int) -> str:
    return Verdict.of_result_text(result_at(n), NOT_JSON, CriticResult).detail


INVALID_AT = Verdict.of_result_text(result_at(1), INVALID, CriticResult).detail
SPEC_WITHOUT_PATH_AT = Verdict.of_result_text(result_at(1, "spec"), SPEC_WITHOUT_PATH, SpecResult).detail
PROMPT_AT_1 = attempt_at(1) / "prompt.txt"
LOG_AT_1 = attempt_at(1) / STDOUT_NAME


class Touched:
    """The real dispatch files of the wired program as the runner sees them: `calls` holds `(name, path)` of each call,
    in order, noted before the real call. It answers what the real dispatch files answer."""

    def __init__(self, files: DispatchFiles) -> None:
        self.files = files
        self.calls: list[tuple[str, Path]] = []

    def is_folder(self, path: Path) -> bool:
        self.calls.append(("is_folder", path))
        return self.files.is_folder(path)

    def is_file(self, path: Path) -> bool:
        self.calls.append(("is_file", path))
        return self.files.is_file(path)

    def read_text(self, path: Path) -> str:
        self.calls.append(("read_text", path))
        return self.files.read_text(path)

    def write_text(self, path: Path, text: str) -> None:
        self.calls.append(("write_text", path))
        self.files.write_text(path, text)

    def make_folder(self, path: Path) -> None:
        self.calls.append(("make_folder", path))
        self.files.make_folder(path)


@pytest.fixture
def stack() -> Iterator[ExitStack]:
    with ExitStack() as held:
        yield held


@dataclass
class WiredRig:
    agent: AgentRunnerService
    w: Wired
    touched: Touched
    role: RoleBundle


def a_wired_rig(stack: ExitStack, plays: Sequence[Play] = (Garbles(VALID),), *, folders: Iterable[Path] = (),
                settings: RunnerSettings = SETTINGS_AT) -> WiredRig:
    w = wired(now=NOW, plays={"explore": plays})
    place = stack.enter_context(running(w, RUN_ID))
    assert place.folder == RUN_AT
    for folder in folders:
        folder.mkdir(parents=True)
    ports = w.app.ports.workflow
    touched = Touched(ports.dispatch_files)
    agent = AgentRunnerService(roles=ports.roles, launcher=ports.launcher, journal=ports.journal,
                               attempts=AttemptService(touched), gates=GateEvaluationService(), clock=w.fakes.clock,
                               settings=settings, sleeper=w.fakes.sleeper, stop=StopSignal(), recorded=ports.recorded)
    return WiredRig(agent, w, touched, ports.roles.load("explorer"))


def ran_in(rig: WiredRig, phase: AgentPhase, context=CONTEXT_AT):
    try:
        return ("returned", rig.agent.run(phase, context, RENDERED))
    except AgentPhaseFailed as failure:
        return (failure.outcome, failure.detail)


def _events(rig: WiredRig, kind: str) -> list[Any]:
    rows = rig.w.app.ports.runstore.events_reader.read_run(RUN_ID, None, None, None, None).rows
    picked = [row for row in rows if row.kind == kind]
    assert all((row.story_id, row.card_id) == (STORY, CARD_ID) for row in picked)
    return picked


def _time(text: str | None) -> datetime | None:
    return None if text is None else datetime.fromisoformat(text)


def phase_records_in(rig: WiredRig) -> list[PhaseRecord]:
    return [PhaseRecord(p["name"], p["kind"], p["status"], _time(p["started_at"]), _time(p["ended_at"]), p["detail"])
            for p in (row.payload for row in _events(rig, "phase_upsert"))]


def attempt_records_in(rig: WiredRig) -> list[tuple[str, AttemptRecord]]:
    return [(row.phase, AttemptRecord(row.payload["n"], Dispatch.model_validate(row.payload["dispatch"]),
                                      row.payload["status"], row.payload["exit_code"], row.payload["duration"],
                                      Path(row.payload["prompt_path"]), Path(row.payload["result_path"]),
                                      Path(row.payload["stdout_path"])))
            for row in _events(rig, "attempt_upsert")]


def phases_in(rig: WiredRig) -> list[tuple[str, str]]:
    return [(record.name, record.status) for record in phase_records_in(rig)]


def attempts_in(rig: WiredRig) -> list[tuple[int, str]]:
    return [(attempt.n, attempt.status) for _phase, attempt in attempt_records_in(rig)]


def last_detail_in(rig: WiredRig) -> str | None:
    return phase_records_in(rig)[-1].detail


def folders_launched(rig: WiredRig) -> list[Path]:
    return [log.parent for _mode, _argv, _cwd, _timeout, log, _handle in rig.w.fakes.launcher.calls]


def reads_in(rig: WiredRig) -> list[Path]:
    return [path for name, path in rig.touched.calls if name == "read_text"]


def briefs_in(rig: WiredRig) -> list[str]:
    return [launch.brief.read_text(encoding="utf-8") for launch in rig.w.agent.launches]


def brief_at(rig: WiredRig, n: int) -> str:
    return compose_brief(rig.role, RENDERED, result_path=result_at(n), result_model=CriticResult)


def dispatch_at_1(rig: WiredRig) -> Dispatch:
    return build_dispatch(target=Target("claude", rig.role.policy.default_model["claude"]), role=rig.role, cwd=WT,
                          prompt_path=PROMPT_AT_1, attempt_dir=attempt_at(1), timeout=45.0)


@pytest.mark.parametrize("phase, plays, then, attempts, folders, reads", [
    pytest.param(explore(passing), (Garbles(VALID),), PRODUCED, [(1, S), (1, OK)], [attempt_at(1)], [result_at(1)],
                 id="a valid result with passing gates is the phase result"),
    pytest.param(spec_phase(result=SpecResult), (Garbles(SPEC_VALID),),
                 {"path": "docs/superpowers/specs/task-x.md", "note": None}, [(1, S), (1, OK)],
                 [attempt_at(1, "spec")], [result_at(1, "spec")], id="a spec phase returns its json dump"),
    pytest.param(spec_phase(), (NOTHING,), None, [(1, S), (1, OK)], [attempt_at(1, "spec")], [],
                 id="a result-less phase returns None"),
    pytest.param(explore(passing, result=ExploreResult), (Garbles(EXPLORE_VALID),), EXPLORED, [(1, S), (1, OK)],
                 [attempt_at(1)], [result_at(1)], id="a result class is used directly"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), (Garbles(INVALID), Garbles(VALID)), PRODUCED,
                 [(1, S), (1, SI), (2, S), (2, OK)], [attempt_at(1), attempt_at(2)], [result_at(1), result_at(2)],
                 id="a schema retry then ok"),
    pytest.param(explore(passing), (Garbles(NOT_JSON), Garbles(VALID)), PRODUCED, [(1, S), (1, SI), (2, S), (2, OK)],
                 [attempt_at(1), attempt_at(2)], [result_at(1), result_at(2)],
                 id="a non-json result is schema invalid and retried"),
])
def test_run_returns(stack, phase, plays, then, attempts, folders, reads):
    rig = a_wired_rig(stack, plays)

    result = rig.agent.run(phase, CONTEXT_AT, RENDERED)

    assert (result, phases_in(rig), attempts_in(rig), folders_launched(rig), reads_in(rig)) == (
        then, [(phase.name, S), (phase.name, "done")], attempts, folders, reads)


@pytest.mark.parametrize("phase, plays, then", [
    pytest.param(explore(passing), (Garbles(VALID),),
                 [PhaseRecord("explore", "agent", "started", NOW, None, None),
                  PhaseRecord("explore", "agent", "done", NOW, NOW, None)], id="a done phase is started then done"),
    pytest.param(explore(passing, retry=None), (Garbles(INVALID),),
                 [PhaseRecord("explore", "agent", "started", NOW, None, None),
                  PhaseRecord("explore", "agent", "failed", NOW, NOW, INVALID_AT)],
                 id="a failed phase is started then failed with its detail"),
])
def test_the_phase_records(stack, phase, plays, then):
    rig = a_wired_rig(stack, plays)

    ran_in(rig, phase)

    assert phase_records_in(rig) == then


@pytest.mark.parametrize("phase, plays, then, attempts", [
    pytest.param(explore(passing), (Garbles(INVALID),), (SI, INVALID_AT), [(1, S), (1, SI), (2, S), (2, SI)],
                 id="a persistently invalid result retries to max attempts then fails"),
    pytest.param(spec_phase(result=SpecResult), (Garbles(SPEC_WITHOUT_PATH),), (SI, SPEC_WITHOUT_PATH_AT),
                 [(1, S), (1, SI)], id="a spec result missing path is schema invalid"),
    pytest.param(spec_phase(result=SpecResult), (NOTHING,), (HE, no_result_at(2, "spec")),
                 [(1, S), (1, HE), (2, S), (2, HE)], id="a spec attempt with no result file is a harness error"),
    pytest.param(explore(blocked, retry=Retry(2, ("schema_invalid",))), (Garbles(VALID),), (GF, BLOCKED),
                 [(1, S), (1, GF)], id="a gate failure outside retry on is dispatched once"),
    pytest.param(explore(passing, retry=None), (Garbles(INVALID),), (SI, INVALID_AT), [(1, S), (1, SI)],
                 id="a phase with no retry block dispatches exactly once"),
    pytest.param(explore(blocked, retry=Retry(3, ("schema_invalid",))), (Garbles(VALID),), (GF, BLOCKED),
                 [(1, S), (1, GF)], id="a gate failure not in on with attempts left is dispatched once"),
    pytest.param(explore(passing), (EXITS_3,), (HE, "the harness exited 3"), [(1, S), (1, HE), (2, S), (2, HE)],
                 id="a non-zero exit is a harness error"),
    pytest.param(explore(passing), (TIMES_OUT,), (HE, TIMED_OUT), [(1, S), (1, HE)],
                 id="a timeout is a harness error"),
])
def test_run_fails(stack, phase, plays, then, attempts):
    rig = a_wired_rig(stack, plays)

    outcome = ran_in(rig, phase)

    assert (outcome, attempts_in(rig), phases_in(rig), last_detail_in(rig)) == (
        then, attempts, [(phase.name, S), (phase.name, "failed")], then[1])


@pytest.mark.parametrize("phase, plays, then", [
    pytest.param(explore(passing, retry=None), (Garbles(VALID),), ("returned", OK), id="ok"),
    pytest.param(explore(passing, retry=None), (Garbles(INVALID),), (SI, SI), id="schema_invalid"),
    pytest.param(explore(blocked, retry=None), (Garbles(VALID),), (GF, GF), id="gate_failed"),
    pytest.param(explore(passing, retry=None), (NOTHING,), (HE, HE), id="harness_error"),
])
def test_the_four_outcomes_are_recorded_as_themselves(stack, phase, plays, then):
    rig = a_wired_rig(stack, plays)

    outcome = ran_in(rig, phase)

    assert (outcome[0], attempts_in(rig)[-1][1]) == then


def test_the_launcher_gets_the_attempts_dispatch(stack):
    rig = a_wired_rig(stack)

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)

    launched = [(mode, cwd, timeout, log) for mode, _argv, cwd, timeout, log, _handle in rig.w.fakes.launcher.calls]
    assert ([attempt.dispatch for _phase, attempt in attempt_records_in(rig)], launched,
            [launch.brief for launch in rig.w.agent.launches]) == (
        [dispatch_at_1(rig), dispatch_at_1(rig)], [("direct", WT, 45.0, LOG_AT_1)], [PROMPT_AT_1])


@pytest.mark.parametrize("plays, then", [
    pytest.param((Garbles(VALID),), (OK, 0, 0.0), id="a clean exit"),
    pytest.param((TIMES_OUT,), (HE, None, 1.25), id="a timeout"),
])
def test_the_terminal_attempt_record(stack, plays, then):
    rig = a_wired_rig(stack, plays)
    status, exit_code, duration = then

    ran_in(rig, explore(passing))

    assert attempt_records_in(rig) == [
        ("explore", AttemptRecord(1, dispatch_at_1(rig), S, None, None, PROMPT_AT_1, result_at(1), LOG_AT_1)),
        ("explore",
         AttemptRecord(1, dispatch_at_1(rig), status, exit_code, duration, PROMPT_AT_1, result_at(1), LOG_AT_1)),
    ]


@pytest.mark.parametrize("plays", [
    pytest.param((Garbles(VALID),), id="after a clean exit"),
    pytest.param((EXITS_3,), id="after a non-zero exit"),
    pytest.param((TIMES_OUT,), id="after a timeout"),
])
def test_the_runner_never_opens_the_log(stack, plays):
    rig = a_wired_rig(stack, plays)

    ran_in(rig, explore(passing))

    assert ([c for c in rig.touched.calls if c[1].name == STDOUT_NAME], LOG_AT_1.is_file()) == ([], True)


@pytest.mark.parametrize("phase, given, then", [
    pytest.param(explore(passing), {"plays": (NOTHING, Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)], [redispatched(1, no_result_at(1))]),
                 id="a harness error is redispatched once and the second attempt can succeed"),
    pytest.param(explore(passing), {"plays": (Garbles(VALID),)}, (("returned", PRODUCED), [(1, S), (1, OK)], []),
                 id="an ok first attempt dispatches once"),
    pytest.param(explore(passing), {"plays": (NOTHING, Garbles(VALID)), "folders": (attempt_at(1), attempt_at(2))},
                 (("returned", PRODUCED), [(3, S), (3, HE), (4, S), (4, OK)], [redispatched(3, no_result_at(3))]),
                 id="the warning names the recorded attempt number"),
    pytest.param(explore(passing), {"plays": (NOTHING, Garbles(NOT_JSON), Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, SI), (3, S), (3, OK)],
                  [redispatched(1, no_result_at(1))]),
                 id="a redispatch does not spend the budget"),
    pytest.param(explore(passing), {"plays": (NOTHING, Garbles(NOT_JSON))},
                 ((SI, not_json_at(3)), [(1, S), (1, HE), (2, S), (2, SI), (3, S), (3, SI)],
                  [redispatched(1, no_result_at(1))]),
                 id="a redispatch plus a spent budget stops at budget plus one"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))),
                 {"plays": (Garbles(NOT_JSON), NOTHING, Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, SI), (2, S), (2, HE), (3, S), (3, OK)],
                  [redispatched(2, no_result_at(2))]),
                 id="a harness error after a schema retry is still redispatched"),
    pytest.param(explore(passing, retry=Retry(2, ("schema_invalid",))), {"plays": (Garbles(NOT_JSON), NOTHING)},
                 ((HE, no_result_at(3)), [(1, S), (1, SI), (2, S), (2, HE), (3, S), (3, HE)],
                  [redispatched(2, no_result_at(2))]),
                 id="a second harness error after a schema retry fails the phase"),
    pytest.param(explore(passing), {"plays": (NOTHING,)},
                 ((HE, no_result_at(2)), [(1, S), (1, HE), (2, S), (2, HE)], [redispatched(1, no_result_at(1))]),
                 id="two harness errors fail the phase"),
    pytest.param(explore(passing, retry=None), {"plays": (NOTHING, Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)], [redispatched(1, no_result_at(1))]),
                 id="a phase with no retry block still gets the redispatch"),
    pytest.param(explore(passing), {"plays": (EXITS_3, Garbles(VALID))},
                 (("returned", PRODUCED), [(1, S), (1, HE), (2, S), (2, OK)],
                  [redispatched(1, "the harness exited 3")]),
                 id="a non-zero exit is redispatched"),
    pytest.param(spec_phase(), {"plays": (EXITS_2, NOTHING)},
                 (("returned", None), [(1, S), (1, HE), (2, S), (2, OK)],
                  [redispatched(1, "the harness exited 2", "spec")]),
                 id="a result-less phase redispatches a bad exit"),
    pytest.param(explore(raising), {"plays": (NOTHING, Garbles(VALID))},
                 ((GF, RAISED), [(1, S), (1, HE), (2, S), (2, GF)], [redispatched(1, no_result_at(1))]),
                 id="a broken gate on the redispatch fails at once"),
    pytest.param(explore(passing), {"plays": (TIMES_OUT,)}, ((HE, TIMED_OUT), [(1, S), (1, HE)], []),
                 id="a timeout is never redispatched"),
    pytest.param(explore(passing), {"plays": (LIMIT_HIT,)},
                 ((HE, "usage limit hit (session, reset time unknown): You've hit your session limit; waiting is disabled"
                       " (--max-limit-wait 0)"), [(1, S), (1, HE)], []),
                 id="a usage-limit hit is never redispatched"),
])
def test_the_redispatch(stack, phase, given, then):
    rig = a_wired_rig(stack, **given)

    outcome = ran_in(rig, phase)

    assert (outcome, attempts_in(rig), rig.agent.warnings) == then


def test_the_redispatch_brief_carries_no_feedback(stack):
    rig = a_wired_rig(stack, (NOTHING, Garbles(VALID)))

    rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)
    first, second = briefs_in(rig)

    assert (FEEDBACK_HEADING in second, second) == (
        False, first.replace(str(attempt_at(1)), str(attempt_at(2))))


def test_each_call_gets_its_own_redispatch(stack):
    rig = a_wired_rig(stack, (NOTHING, Garbles(VALID), NOTHING, Garbles(VALID)))

    first = rig.agent.run(explore(passing), CONTEXT_AT, RENDERED)
    second = rig.agent.run(explore(passing, name="spec"), CONTEXT_AT, RENDERED)

    assert (first, second, rig.agent.warnings) == (
        PRODUCED, PRODUCED, [redispatched(1, no_result_at(1)), redispatched(1, no_result_at(1, "spec"), "spec")])


@pytest.mark.parametrize("phases, plays, run_default, then", [
    pytest.param((explore(passing), explore(passing, name="spec")), (Garbles(VALID),), 600.0,
                 ([("returned", PRODUCED), ("returned", PRODUCED)],
                  [("explore", 1, S, 120.0), ("explore", 1, OK, 120.0), ("spec", 1, S, 600.0), ("spec", 1, OK, 600.0)],
                  [120.0, 600.0]),
                 id="each attempt records the timeout resolved for its phase"),
    pytest.param((explore(passing),), (EXITS_3, Garbles(VALID)), 45.0,
                 ([("returned", PRODUCED)],
                  [("explore", 1, S, 120.0), ("explore", 1, HE, 120.0), ("explore", 2, S, 120.0), ("explore", 2, OK, 120.0)],
                  [120.0, 120.0]),
                 id="a redispatch keeps the phase timeout"),
    pytest.param((explore(passing),), (TIMES_OUT,), 45.0,
                 ([(HE, TIMED_OUT)], [("explore", 1, S, 120.0), ("explore", 1, HE, 120.0)], [120.0]),
                 id="a timed-out attempt under an override is dispatched once with it"),
])
def test_timeouts(stack, phases, plays, run_default, then):
    rig = a_wired_rig(stack, plays,
                      settings=replace(SETTINGS_AT, harness_timeouts={"explore": 120.0}, harness_timeout=run_default))

    outcomes = [ran_in(rig, phase) for phase in phases]

    recorded = [(name, attempt.n, attempt.status, attempt.dispatch.timeout) for name, attempt in attempt_records_in(rig)]
    launched = [timeout for _mode, _argv, _cwd, timeout, _log, _handle in rig.w.fakes.launcher.calls]
    assert (outcomes, recorded, launched) == then


@pytest.mark.parametrize("phase, plays, then", [
    pytest.param(explore(placeholder_summary), (Garbles(TODO), Garbles(VALID)),
                 (("returned", PRODUCED), [(1, S), (1, GF), (2, S), (2, OK)], [], None),
                 id="a retryable gate failure is retried"),
    pytest.param(explore(raising, retry=Retry(3, RETRY.on)), (Garbles(VALID),),
                 ((GF, RAISED), [(1, S), (1, GF)], [], RAISED), id="a raising gate stops after one dispatch"),
    pytest.param(explore(chatty, retry=Retry(3, RETRY.on)), (Garbles(VALID),),
                 ((GF, returned("chatty", "str")), [(1, S), (1, GF)], [], returned("chatty", "str")),
                 id="a str gate stops after one dispatch"),
    pytest.param(explore(empty_list, retry=Retry(3, RETRY.on)), (Garbles(VALID),),
                 ((GF, returned("empty_list", "list")), [(1, S), (1, GF)], [], returned("empty_list", "list")),
                 id="an empty-list gate stops after one dispatch"),
    pytest.param(explore(warning), (Garbles(VALID),), (("returned", PRODUCED), [(1, S), (1, OK)], [WARNED], None),
                 id="a warning gate passes and warns once"),
    pytest.param(explore(warning, blocked, retry=None), (Garbles(VALID),),
                 ((GF, BLOCKED), [(1, S), (1, GF)], [WARNED], BLOCKED), id="a warning before a failing gate is kept once"),
    pytest.param(explore(blocked_with_detail), (Garbles(VALID),),
                 ((GF, BLOCKED_DETAIL), [(1, S), (1, GF), (2, S), (2, GF)], [], BLOCKED_DETAIL),
                 id="a failing gate records the rendered message as the phase detail"),
    pytest.param(spec_phase(expects_nothing), (NOTHING,), (("returned", None), [(1, S), (1, OK)], [], None),
                 id="a result-less phase runs its gates against None"),
])
def test_gates_through_the_runner(stack, phase, plays, then):
    rig = a_wired_rig(stack, plays)

    outcome = ran_in(rig, phase)

    assert (outcome, attempts_in(rig), rig.agent.warnings, last_detail_in(rig)) == then


def test_a_retryable_gate_failure_feeds_its_message_back(stack):
    rig = a_wired_rig(stack, (Garbles(TODO), Garbles(VALID)))

    rig.agent.run(explore(placeholder_summary), CONTEXT_AT, RENDERED)

    assert briefs_in(rig)[1] == append_feedback(brief_at(rig, 2), (PLACEHOLDER,))
```

Then run `uv run ruff check --fix tests/modules/workflow/application/services/test_agent_runner.py` to sort the
imports, and `uv run ruff check tests/modules/workflow/application/services/test_agent_runner.py` until it is clean
(a line over the limit is wrapped by hand; `ruff` must report no unused import: if `LimitHit` or `ProcessEnd` is
reported unused, the second half no longer needs it and it is removed).

- [ ] **Step 4: See each test fail for the right reason**

Run the file: `uv run pytest -q tests/modules/workflow/application/services/test_agent_runner.py`. Expected: all pass.
Then flip one expectation at a time, run only that test with `-k`, read the failure, and put it back:

| test | flip | the failure must show |
|---|---|---|
| `test_run_returns[a result-less phase returns None]` | `None` → `{}` | the real result `None` |
| `test_run_returns[a schema retry then ok]` | `(2, OK)` → `(2, SI)` | the attempt events `(2, 'ok')` |
| `test_the_phase_records[a failed phase is started then failed with its detail]` | `INVALID_AT` → `None` | the recorded detail naming `RUN_AT/.../explore.1/result.json` |
| `test_run_fails[a timeout is a harness error]` | `TIMED_OUT` → `"x"` | `the harness timed out and was killed after 1.2s` |
| `test_run_fails[a non-zero exit is a harness error]` | `3` → `4` in the detail | `the harness exited 3` |
| `test_the_four_outcomes_are_recorded_as_themselves[harness_error]` | `(HE, HE)` → `(HE, OK)` | the last attempt event `harness_error` |
| `test_the_launcher_gets_the_attempts_dispatch` | `45.0` → `46.0` in the launched tuple | the real launch timeout `45.0` |
| `test_the_terminal_attempt_record[a timeout]` | `1.25` → `0.0` | the recorded duration `1.25` and exit code `None` |
| `test_the_runner_never_opens_the_log[after a timeout]` | `True` → `False` | the log file exists |
| `test_the_redispatch[a usage-limit hit is never redispatched]` | `[]` → `["x"]` warnings | no warning (the limit is read from the real log) |
| `test_the_redispatch[the warning names the recorded attempt number]` | `3` → `1` in `redispatched` | attempt `3` |
| `test_the_redispatch_brief_carries_no_feedback` | `False` → `True` | `FEEDBACK_HEADING` is not in the second brief |
| `test_each_call_gets_its_own_redispatch` | `no_result_at(1, "spec")` → `no_result_at(2, "spec")` | `spec.1` |
| `test_timeouts[a redispatch keeps the phase timeout]` | last `120.0` → `45.0` | the launch timeouts `[120.0, 120.0]` |
| `test_gates_through_the_runner[a result-less phase runs its gates against None]` | `("returned", None)` → `(GF, None)` | `('returned', None)` |
| `test_a_retryable_gate_failure_feeds_its_message_back` | `(PLACEHOLDER,)` → `()` | the brief's `## Feedback` section holding the placeholder message |

A row that still passes with its expectation flipped does not reach its path: fix its `plays` (Step 2's table) before
going on.

- [ ] **Step 5: Move the assertions**

Done in Step 3: no new-half assertion reads `FakeAgentLauncher.calls`/`.prompts`, `FakeDispatchFiles.calls`/`.files`
or the `PhaseJournal` mock. Check with:

Run: `sed -n '/^S, OK, SI, GF, HE/,/^def test_a_gate_failure_keeps_the_dispatchs_own_result/p' tests/modules/workflow/application/services/test_agent_runner.py | grep -nE 'a_rig\(|rig\.launcher|rig\.disk|rig\.journal|journal\.record_|FakeAgentLauncher|FakeDispatchFiles'`
Expected: no output.

- [ ] **Step 6: Failures and cases that do not survive**

No id is dropped: every failure of these tests is injected at the edge (the `ScriptedAgent`'s play: an exit code, a
timeout, a limit line in the real log, a missing or garbled result file) or as a real condition (attempt folders that
already exist on disk). If a row cannot be made to pass for the reason its id names, stop and report it; do not drop it
silently.

- [ ] **Step 7: Delete what nothing names**

Run: `for f in FakeAgentLauncher FakeDispatchFiles FakeRecordedRuns FakeRoleFiles FakeStopCheck FakeClock FakeSleeper; do echo "$f $(grep -rlw $f tests | wc -l)"; done; grep -rlw PhaseJournal tests | head`
Expected: every count is at least 1, and `tests/modules/workflow/application/services/test_agent_runner.py` still names
each (its second half). Nothing is deleted; `LEGACY_WORKFLOW` and `LEGACY_MOCKS` stay as they are. Then check the old
module-level names the second half still needs are all there and the deleted ones are gone:

Run: `for n in TIMEOUT LIMITED no_file LOG_1 DISPATCH_1 SPEC_WITHOUT_PATH_DETAIL folders_of; do echo "$n $(grep -cw $n tests/modules/workflow/application/services/test_agent_runner.py)"; done`
Expected: every count `0`.

- [ ] **Step 8: Check**

Run: `uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_agent_runner.py`
Expected: all pass; no test over 1 s (name any in the report).

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_agent_runner.py > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt`
Expected: no difference in ids (the summary line may differ only in the timing).

Run: `grep -rn "test_agent_runner" docs/project/engine-test-map docs/project/engine-deviations.md`
Expected: every test name it gives still exists in the file (no renames in this card), so no row changes.

Run: `uv run pytest -q tests/architecture`
Expected: all pass.

- [ ] **Step 9: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

```bash
git add -A tests docs/project/engine-test-map
git commit -F - <<'MSG'
tests(workflow): test_agent_runner.py (first half) runs the real code

The first half of test_agent_runner.py, from the top through test_a_retryable_gate_failure_feeds_its_message_back, builds AgentRunnerService over a wired program as bootstrap/ does: the real role files, the real HarnessLauncher over FakeProcessLauncher and the ScriptedAgent, the real run journal of a run held in the sandbox, and the real attempt folders. A scripted result is a Garbles play, a clean exit with no result Exits(0, ""), a non-zero exit Exits(code, ""), a usage-limit hit a limit line the real harness reads from the log, and a timeout TimesOut(1.25). Phase and attempt records are read back from the run's events, the briefs from the prompt files the agent was launched on, the launches from FakeProcessLauncher.calls, and the dispatch-file calls through Touched, a pass-through over the real dispatch files. a_wired_rig and its helpers sit beside the old a_rig, which the second half (Task 50) still uses; TIMEOUT, LIMITED, no_file, LOG_1, DISPATCH_1, SPEC_WITHOUT_PATH_DETAIL and folders_of, no user left, are deleted.

Code wins: the dispatch is the shipped explorer bundle's, Target("claude", "sonnet"), not Target("fake", "fake-model"); a played launch lasts 0.0 s, so a clean attempt's terminal record carries duration 0.0; the split is at the boundary the card names.

No id dropped. No fake loses its last user (the second half still uses them), so nothing is deleted from tests/fakes or LEGACY_WORKFLOW.

Plan-Hash: <the ## plan_hash of the implement brief>
MSG
```

---

## Self-review

- **Card coverage:** the 13 first-half functions are all in Task 2 (`test_run_returns`, `test_the_phase_records`,
  `test_run_fails`, `test_the_four_outcomes_are_recorded_as_themselves`, `test_the_launcher_gets_the_attempts_dispatch`,
  `test_the_terminal_attempt_record`, `test_the_runner_never_opens_the_log`, `test_the_redispatch`,
  `test_the_redispatch_brief_carries_no_feedback`, `test_each_call_gets_its_own_redispatch`, `test_timeouts`,
  `test_gates_through_the_runner`, `test_a_retryable_gate_failure_feeds_its_message_back`), every row id copied as it
  was. Recipe steps 1 to 9 are Task 2's steps. The needed edge knob is Task 1, its own commit with a test. Deleting a
  fake: none loses its last user (Step 7 checks). Test map: no row names a renamed test (Step 8 checks).
- **Placeholders:** none; the only angle-bracket text is the `Plan-Hash` value the implement brief supplies.
- **Type consistency:** `TimesOut(duration, output)` is defined in Task 1 and used as `TimesOut(1.25)` in Task 2;
  `a_wired_rig(stack, plays, *, folders, settings)` matches every call (`**given` passes `plays` and `folders`);
  `attempt_records_in` answers `(phase, AttemptRecord)` pairs, unpacked as such in `attempts_in`,
  `test_the_launcher_gets_the_attempts_dispatch`, `test_the_terminal_attempt_record` and `test_timeouts`;
  `FakeProcessLauncher.calls` is unpacked as six fields everywhere.
- **Review Focus:** each of the five lines has its owning test or step named above.
