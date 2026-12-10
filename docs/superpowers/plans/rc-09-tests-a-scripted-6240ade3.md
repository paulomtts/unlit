# RC.09 tests: a scripted agent reads a brief and writes a result: design

Card `6240ade3` (milestone M09 Real-code tests, story SA Foundations). Plan: Story A, Task 9 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 401-444). Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), referred to below as **RCT**.
Neither file is in this checkout's tree; read them with `git show f649c345:<path>`. RC.08 (`tests/fakes/edges.py`:
`SANDBOX`, `fresh_sandbox`, `fake_edges`, `wired_app`) has landed on this branch.

## 1. Goal

Above the harness there is no `AgentLauncher` fake any more, so the agent is played where the process would start
(RCT 5.4, lines 403-430). This card writes that agent: `ScriptedAgent` in `tests/fakes/scripted_agent.py`, run in the
test's own process. It reads the brief a launch's `argv` names, writes a result that fits the brief's schema (or what
the test scripted instead), records the launch, and answers the `Outcome` of a process that exited 0.
`FakeProcessLauncher` gains a keyword `agent` that plays every launch it has no scripted answer left for.

This card proves the agent against briefs the test writes by hand, in the harness module's integration folder. No
existing test moves; nothing in `unlit/` changes.

## 2. Inherited constraints

- RCT 5.4 (lines 403-430): the names `ScriptedAgent`, `AgentLaunch(phase, role, cwd, brief)`, `Play = Passes | Answers
  | Garbles | Ends`, `ScriptedAgent(plays: Mapping[str, Sequence[Play]] | None = None)`, `launches`,
  `play(argv, cwd, stdout_path) -> Outcome`; the phase comes from the brief's `# phase:` head, the result path and JSON
  schema from its `## Result contract`; `plays` maps a phase to one play per launch of that phase, the last repeating;
  a phase with no entry passes.
- RCT 4.1 (line 225): `FakeProcessLauncher` gains `agent`, a `ScriptedAgent` it plays when it holds no scripted answer.
- RCT 3.3 (lines 147-150): `tests/fakes/` holds the edge fakes, `scripted_agent.py` and `edges.py`, nothing else; an
  edge fake is scripted, not modelled: it holds none of `unlit`'s rules.
- RCT 8 (line 485): the agent runs in the test's process, no child `python`.
- RCT 11, question 13 (lines 549-550): `ScriptedAgent` is written new and imports nothing from
  `tests/scenario/fake_claude.py`. Settled; not reopened.
- RCT 10 (lines 508-517): no change of behaviour of `unlit`.
- Plan Task 9 Interfaces (plan lines 409-415): `FakeProcessLauncher(answers=None, *, agent: ScriptedAgent | None =
  None)`; with neither an answer left nor an agent it raises `IndexError` as today.
- Plan "Global Constraints" (plan lines 20-36) and the card's rules: no `#` comments in `unlit/` or `tests/`;
  docstrings state the contract only; `uv run xarch where <path>` before creating a file; no test reads or asserts on
  the wall clock (`tests/architecture/test_no_wall_clock.py`), so `Outcome.duration` is a constant, never measured;
  the profile `architecture/unlit/unlit.yaml` is not edited; no guard, gate or existing test is loosened;
  `tests/architecture/test_fakes_are_edges.py` is not edited (its equality covers only top-level `Fake*` classes, and
  no new class here is named `Fake*`); the repository is public; gates `uv run pytest -q`, `uv run ruff check`,
  `uv run xarch check --strict` all green.

## 3. The brief format the agent reads (from the code, which wins)

- `argv` is `["claude", "--model", <m>, "--dangerously-skip-permissions", "-p", <sentence>]`
  (`unlit/modules/harness/application/logic/claude.py:47`), where `<sentence>` is
  `PROMPT_INSTRUCTION.format(path=...)` (`claude.py:11`): `"Read {path} and follow the instructions in it exactly. It
  is your complete brief for this task."`. The brief's path is taken from the element of `argv` that matches that
  sentence; `PROMPT_INSTRUCTION` may be imported from the harness logic (a fake may import `unlit`).
- The head `# phase: <name>\n# role: <role>\n` (`unlit/modules/workflow/application/logic/prompt.py:220`) is **not at
  the top of the file**: `compose_brief` (`unlit/modules/workflow/application/logic/brief.py:65-91`) puts the role's
  system text, the process-safety block and the methodology before it. The agent finds the head anywhere in the file,
  as two consecutive lines.
- The result contract (`brief.py:94-128`) starts at a line `## Result contract`; the result path is the first
  non-empty line after the line `When you are done, write your result as valid JSON to exactly this path:`; the schema
  is the body of the first ```` ```json ```` fence after the heading: a pydantic `model_json_schema()`, which may use
  `$defs`/`$ref` and `anyOf` with `{"type": "null"}`.

## 4. Observable behaviour

### 4.1 `ScriptedAgent.play(argv, cwd, stdout_path)`

For every launch, in this order:

1. The brief is found and read (section 3). Each of these is a bug of the test, raised as `LookupError` with a message
   naming what is missing, before anything is written or recorded:
   - no element of `argv` is the `-p` sentence;
   - the brief has no `# phase:` / `# role:` head;
   - the brief has no `## Result contract`, or the contract has no result path or no `json` fence.
   A brief file that does not exist raises the `FileNotFoundError` of the read, unchanged.
2. `AgentLaunch(phase, role, cwd, brief)` is appended to `launches`, `brief` the `Path` named by `argv`. Every play
   is recorded, `Ends` included.
3. The play is chosen: `plays[phase][k]` for the `k`-th launch of that phase on this agent (counted from 0, per phase),
   the last play of the sequence repeating once they run out; a phase not in `plays`, or `plays=None`, plays
   `Passes()`. An empty sequence for a phase also plays `Passes()`.
4. The play acts:

| Play | Result file | `stdout_path` | Returns |
|---|---|---|---|
| `Passes()` | the passing payload (4.2), as JSON | one line appended | `Outcome(argv, 0, False, 0.0, stdout_path)` |
| `Answers(fields)` | the passing payload with each key of `fields` set to its value, as JSON | one line appended | as `Passes` |
| `Garbles(text)` | `text`, written as it is (no JSON encoding) | one line appended | as `Passes` |
| `Ends(outcome)` | nothing; no file is created | nothing written | `outcome`, the very object given |

- The result file's parent folders are created when missing; an existing result file is overwritten.
- The line written to `stdout_path` names the phase and the play (for example `scripted agent: review passes`). It
  must not match the `claude` usage-limit line (`unlit/modules/harness/application/logic/claude_limits.py:7`, `You've
  hit your ... limit`), so a played launch never reads as a limit. The parent folder of `stdout_path` is created when
  missing.
- `Answers` naming a key that is not a property of the schema raises `KeyError` naming the key, before the result is
  written: a misspelt field must not pass silently. A value is written as given, without checking its type against the
  schema (a test may script a wrong type on purpose).
- `argv` in the returned `Outcome` is the list handed in.

### 4.2 The passing payload

A JSON object with every property of the schema's top-level `properties` (required and optional alike), each filled by
its schema:

- `boolean`: `true` for the fields whose passing answer is true in the result models
  (`unlit/modules/workflow/domain/results.py:30-115`): `ok`, `self_reviewed`, `resolved`, `fixed`; `false` for every
  other boolean (`refused`, `blockers`, `blocked`, `resumed`, ...).
- `string`: `""`; `integer` and `number`: `0`; `array`: `[]`.
- `anyOf` holding `{"type": "null"}`: `null`.
- `$ref` to `#/$defs/<Name>`: that definition, filled by these same rules; an `object` with `properties`: filled by
  these same rules.
- Any other shape raises `ValueError` naming the property: the agent does not guess.

For the plan's test schema (required boolean `ok`, required string `feedback`) the payload is
`{"ok": true, "feedback": ""}`. This name table is the one rule the agent holds; it is what "passes" means for a result
file, not a rule of `unlit`, and it carries no `git` work (that is Task 10).

### 4.3 `FakeProcessLauncher(answers=None, *, agent=None)`

- `launch(...)` records the call and refuses `container` and unknown modes exactly as today (both before any answer
  or play).
- With a scripted answer left it takes the first, as today; `agent` is not consulted.
- With no answer left and an `agent`, it returns `agent.play(argv, cwd, stdout_path)`; whatever the agent raises
  propagates.
- With no answer left and no `agent`, it raises `IndexError`, as today.
- Its docstring states the new contract. Every current caller passes no `agent` and is unchanged. `tests/fakes/edges.py`
  is not changed in this card (its default launcher gets an agent in Task 11).

## 5. Tests

All in `tests/modules/harness/application/test_scripted_agent.py`, **integration tier** (`xarch where` places
`tests/modules/harness/application/` there; it may import `tests/fakes/` and `unlit`): the subject is a fake the
integration tier of every module will run on, it touches real disk in `SANDBOX`, and it sits beside the harness
`launch` tests whose port it plays. A new `tests/modules/harness/application/conftest.py` calls `fresh_sandbox()` in an
autouse fixture, shaped as `tests/modules/projects/application/conftest.py`, so every test starts in an empty sandbox.

Each test writes a brief into `SANDBOX` through one local helper: some text before the head (so the head is not at the
top, as `compose_brief` writes it), the `# phase:`/`# role:` head, and a `## Result contract` with an absolute result
path under `SANDBOX` and a ```` ```json ```` fence holding a schema with a required boolean `ok` and a required string
`feedback`. The `argv` is built with `PROMPT_INSTRUCTION.format(path=brief)`.

| Test | Proves |
|---|---|
| `test_a_launch_writes_a_result_that_fits_the_briefs_schema` | `Passes` by default: result `{"ok": true, "feedback": ""}`; `Outcome(argv, 0, False, 0.0, stdout_path)`; one line in `stdout_path` |
| `test_an_answer_replaces_the_fields_it_names` | `plays={"review": [Answers({"ok": False, "feedback": "red"})]}` writes `{"ok": false, "feedback": "red"}` |
| `test_the_last_play_of_a_phase_repeats_and_another_phase_passes` | three `review` launches over `[Answers(red), Passes()]` write red, pass, pass; a `spec` launch passes |
| `test_a_garbled_play_writes_the_text_as_it_is` | `Garbles("not json {")` leaves exactly that text in the result file; exit 0 |
| `test_an_ended_play_writes_nothing_and_answers_its_outcome` | `Ends(o)` returns `o` itself; no result file; `stdout_path` not written |
| `test_every_launch_is_recorded_with_its_phase_role_folder_and_brief` | `launches == [AgentLaunch("review", "reviewer", cwd, brief), ...]`, an `Ends` launch included, in order |
| `test_a_brief_without_a_result_contract_is_a_bug_of_the_test` | `LookupError`; no launch recorded |
| `test_a_launcher_with_no_answer_left_plays_its_agent` | `FakeProcessLauncher([o], agent=a)`: first launch answers `o` and `a.launches` stays empty; second is played by `a` and writes the result; the call is recorded in `calls` both times |
| `test_a_brief_whose_head_is_not_on_top_is_still_read` | the head found after leading text (section 3); a brief with no head raises `LookupError` |
| `test_an_answer_naming_a_field_the_schema_lacks_is_a_bug_of_the_test` | `Answers({"okk": True})` raises `KeyError`; no result file |
| `test_a_schema_with_refs_and_nullables_is_filled` | a schema with a `$ref` to a `$defs` object `Verification` (an array `full_suite`, a string `typecheck`), an `anyOf` with null, an array, an integer and a false-passing boolean (`refused`): payload `{"refused": false, "reason": null, "items": [], "n": 0, "verification": {"full_suite": [], "typecheck": ""}}` |
| `test_a_launcher_with_neither_answer_nor_agent_raises_index_error` | the old contract held: `IndexError` |
| `test_a_launcher_refuses_a_container_launch_before_its_agent_plays` | `container` mode raises `UnsupportedLauncherError`; `agent.launches` stays empty |

The first eight are the plan's (plan lines 421-433); the last five pin the Review Focus of this card (section 7).
Each is first seen failing (Step 3: `tests.fakes.scripted_agent` does not exist). No test reads the clock.

## 6. Out of scope

- `git` work by the agent: a passing `implement` writing and committing a file with the `Plan-Hash` trailer, a passing
  `resolve` keeping both sides (plan Task 10).
- Wiring the agent into `fake_edges`/`wired_app` and moving workflow tests onto it (Task 11 and the batch tasks).
- Anything in `tests/scenario/` (read only for reference; nothing imported) and `tests/soak/`.
- Any change in `unlit/`, the profile, or `tests/architecture/`.
- `Outcome` values other than exit 0 for `Passes`/`Answers`/`Garbles`: a non-zero exit, a timeout or a limit is
  `Ends(outcome)` with the outcome the test builds.

## 7. Review Focus of this card

1. The `# phase:` head not on the first line of a real brief: an agent that reads only the top would fail every real
   launch. Pinned by `test_a_brief_whose_head_is_not_on_top_is_still_read`.
2. A misspelt `Answers` key passing silently with the default value. Pinned by
   `test_an_answer_naming_a_field_the_schema_lacks_is_a_bug_of_the_test`.
3. The real result schemas (`$defs`, nullable fields, booleans that pass at false) filled wrongly, so a "passing"
   explore result reads as refused. Pinned by `test_a_schema_with_refs_and_nullables_is_filled`.
4. The launcher's old contract broken for its current callers (no agent: `IndexError`; mode refused before anything).
   Pinned by the last two tests.
5. A played launch's log line read as a usage limit by the harness. Held by section 4.1 (the line's wording); the
   first test asserts the exact line written.

# RC.09 tests: a scripted agent reads a brief and writes a result Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `ScriptedAgent` in `tests/fakes/scripted_agent.py` plays the `claude` process in the test's own process: it reads the brief a launch's `argv` names, writes a result that fits the brief's schema (or what the test scripted), records the launch and answers an exit-0 `Outcome`; `FakeProcessLauncher` gains a keyword `agent` it plays once its scripted answers run out.

**Architecture:** One new test-support file, `tests/fakes/scripted_agent.py` (kind `fake`): the plays (`Passes`, `Answers`, `Garbles`, `Ends`), `AgentLaunch`, `passing_payload(schema)` and `ScriptedAgent`. It parses the brief exactly as `compose_brief` writes it (head anywhere, `## Result contract`, path line, `json` fence), importing `PROMPT_INSTRUCTION` and `RESULT_HEADING` from `unlit` so the format cannot drift. `tests/fakes/fake_process_launcher.py` gains `agent`. The proof is `tests/modules/harness/application/test_scripted_agent.py` (integration tier) with a new autouse `fresh_sandbox()` conftest. Nothing in `unlit/` changes.

**Tech Stack:** Python 3.13, dataclasses, `json`, `re`, pytest, `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/rc-09-tests-a-scripted-6240ade3.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay). The `xarch` guard `no-comments` enforces it. (A Markdown `# phase:` inside a Python string is not a comment.)
- Docstrings state the contract only: no history, implementation or comparison with `am`.
- Nothing in `unlit/` changes (RCT 10). `tests/fakes/edges.py` is not changed in this card.
- `uv run xarch where <path>` before creating a file. Already run while planning: `tests/fakes/scripted_agent.py` is kind `fake` (lives in `tests/fakes/`); `tests/modules/harness/application/test_scripted_agent.py` is a test, integration tier, mirroring `harness`' `application/controller.py`, may import `tests/fakes/`. Re-run them; the answers must match.
- No test reads or asserts on the wall clock (`tests/architecture/test_no_wall_clock.py`): `Outcome.duration` is the constant `0.0`, never measured; no `time`/`datetime` import in the new files.
- `ScriptedAgent` is written new and imports nothing from `tests/scenario/` (RCT 11, question 13). The agent runs in the test's process: no child `python` (RCT 8).
- Never edit `architecture/unlit/unlit.yaml`, `tests/architecture/` (including `test_fakes_are_edges.py` and `test_rules.py`), `tests/scenario/`, `tests/soak/`. Never loosen a guard, a gate or an existing assertion. No new class in `tests/fakes/` is named `Fake*`.
- Names and signatures fixed by RCT 5.4 and plan Task 9: `ScriptedAgent(plays: Mapping[str, Sequence[Play]] | None = None)`, `launches`, `play(argv, cwd, stdout_path) -> Outcome`, `AgentLaunch(phase, role, cwd, brief)`, `Play = Passes | Answers | Garbles | Ends`, `FakeProcessLauncher(answers=None, *, agent: ScriptedAgent | None = None)`.
- The repository is public: no personal names or paths in code, tests or commit messages.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Fix the code, never the profile.

## Review Focus

1. A real brief puts the `# phase:`/`# role:` head after the role text, process safety and methodology. Expected: found anywhere as two consecutive lines. Pinned by `test_a_brief_whose_head_is_not_on_top_is_still_read` (Task 1).
2. A misspelt `Answers` key (`okk`) passing silently with the default value. Expected: `KeyError` naming the key, no result file. Pinned by `test_an_answer_naming_a_field_the_schema_lacks_is_a_bug_of_the_test` (Task 1).
3. Real pydantic schemas (`$defs`/`$ref`, `anyOf` with null, booleans that pass at `false` such as `refused`) filled wrongly, so a passing explore result reads as refused. Expected: the payload of spec 4.2. Pinned by `test_a_schema_with_refs_and_nullables_is_filled` (Task 1). While planning, `passing_payload(M.model_json_schema())` was also checked to validate against every result model of `unlit/modules/workflow/domain/results.py` (`CriticResult`, `ExploreResult`, `FixResult`, `ImplementResult`, `PlanResult`, `ResolveResult`, `ReviewResult`, `SpecResult`, `StepResult`): all validated.
4. The launcher's old contract broken for its current callers: no agent and no answer must still raise `IndexError`; `container` must be refused before the agent plays. Pinned by `test_a_launcher_with_neither_answer_nor_agent_raises_index_error` and `test_a_launcher_refuses_a_container_launch_before_its_agent_plays` (Task 2).
5. A played launch's log line read as a usage limit (`You've hit your ... limit`). Expected: the line is `scripted agent: <phase> <play>`. Pinned by the exact-line assertions of `test_a_launch_writes_a_result_that_fits_the_briefs_schema` and `test_an_answer_replaces_the_fields_it_names` (Task 1).

---

### Task 1: `ScriptedAgent` reads a brief and writes a result

**Files:**
- Create: `tests/fakes/scripted_agent.py`
- Create: `tests/modules/harness/application/conftest.py`
- Create: `tests/modules/harness/application/test_scripted_agent.py`

**Interfaces:**
- Consumes: `SANDBOX` and `fresh_sandbox()` from `tests/fakes/edges.py` (RC.08); `PROMPT_INSTRUCTION` from `unlit/modules/harness/application/logic/claude.py:11` (`"Read {path} and follow the instructions in it exactly. It is your complete brief for this task."`); `RESULT_HEADING` (`"## Result contract"`) from `unlit/modules/workflow/application/logic/brief.py:18`; `Outcome(argv, exit_code, timed_out, duration, stdout_path)` from `unlit/modules/harness/domain/outcome.py`.
- Produces (Task 2 and later cards rely on these exact names): `AgentLaunch(phase: str, role: str, cwd: Path, brief: Path)` (frozen dataclass); `Passes()`, `Answers(fields: Mapping[str, Any])`, `Garbles(text: str)`, `Ends(outcome: Outcome)` (frozen dataclasses); `Play = Passes | Answers | Garbles | Ends`; `PASSING_TRUE: frozenset[str]`; `PATH_LINE: str`; `passing_payload(schema: Mapping[str, Any]) -> dict[str, Any]`; `ScriptedAgent(plays: Mapping[str, Sequence[Play]] | None = None)` with `.plays: dict`, `.launches: list[AgentLaunch]`, `.play(argv: list[str], cwd: Path, stdout_path: Path) -> Outcome`.

- [ ] **Step 1: Check placement**

Run: `uv run xarch where tests/fakes/scripted_agent.py && uv run xarch where tests/modules/harness/application/test_scripted_agent.py`
Expected: the first says `kind: fake`; the second says `kind: test, integration tier` and `fakes: may import tests/fakes/`.

- [ ] **Step 2: Write the sandbox conftest**

Create `tests/modules/harness/application/conftest.py` (same shape as `tests/modules/projects/application/conftest.py`):

```python
"""Every test of `harness`' integration tier starts in an empty sandbox."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox() -> None:
    fresh_sandbox()
```

- [ ] **Step 3: Write the failing tests**

Create `tests/modules/harness/application/test_scripted_agent.py`. `_brief` writes a brief the way `compose_brief` does: text before the head, the head, and a `## Result contract` whose path line is followed by a blank line, the absolute result path, and later a ```` ```json ```` fence.

```python
"""The scripted agent: a launch reads the brief its argv names and writes a result that fits the brief's schema."""
import json
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import SANDBOX
from tests.fakes.scripted_agent import AgentLaunch, Answers, Ends, Garbles, Passes, ScriptedAgent
from unlit.modules.harness.application.logic.claude import PROMPT_INSTRUCTION
from unlit.modules.harness.contract import Outcome

CWD = SANDBOX / "worktree"
LOG = SANDBOX / "logs" / "stdout.log"
PASSING = {"ok": True, "feedback": ""}
RED = {"ok": False, "feedback": "red"}
SCHEMA = {
    "properties": {"ok": {"title": "Ok", "type": "boolean"}, "feedback": {"title": "Feedback", "type": "string"}},
    "required": ["ok", "feedback"],
    "title": "StepResult",
    "type": "object",
}
REFS_SCHEMA = {
    "$defs": {
        "Verification": {
            "properties": {
                "full_suite": {"items": {"type": "string"}, "title": "Full Suite", "type": "array"},
                "typecheck": {"title": "Typecheck", "type": "string"},
            },
            "required": ["full_suite", "typecheck"],
            "title": "Verification",
            "type": "object",
        }
    },
    "properties": {
        "refused": {"title": "Refused", "type": "boolean"},
        "reason": {"anyOf": [{"type": "string"}, {"type": "null"}], "title": "Reason"},
        "items": {"items": {"type": "string"}, "title": "Items", "type": "array"},
        "n": {"title": "N", "type": "integer"},
        "verification": {"$ref": "#/$defs/Verification"},
    },
    "required": ["refused", "reason", "items", "n", "verification"],
    "title": "ExploreLike",
    "type": "object",
}


def _brief(phase: str = "review", role: str = "reviewer", *, name: str = "review", schema: dict[str, Any] = SCHEMA,
           head: bool = True, contract: bool = True) -> tuple[list[str], Path, Path]:
    brief = SANDBOX / "briefs" / f"{name}.txt"
    result = SANDBOX / "results" / name / "result.json"
    parts = ["# Reviewer\n\nYou review one change.", "## Process safety\n\nSignal only a process you started."]
    if head:
        parts.append(f"# phase: {phase}\n# role: {role}\n\n## spec_path\ndocs/spec.md")
    if contract:
        parts.append(
            "## Result contract\n"
            "When you are done, write your result as valid JSON to exactly this path:\n\n"
            f"{result}\n\n"
            "That path is deliberately outside the worktree you are working in.\n\n"
            "The JSON must validate against this schema:\n\n"
            f"```json\n{json.dumps(schema, indent=2)}\n```"
        )
    brief.parent.mkdir(parents=True, exist_ok=True)
    brief.write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    argv = ["claude", "--model", "opus", "--dangerously-skip-permissions", "-p", PROMPT_INSTRUCTION.format(path=brief)]
    return argv, brief, result


def _read(result: Path) -> Any:
    return json.loads(result.read_text(encoding="utf-8"))


def test_a_launch_writes_a_result_that_fits_the_briefs_schema() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent().play(argv, CWD, LOG)

    assert _read(result) == PASSING
    assert outcome == Outcome(argv, 0, False, 0.0, LOG)
    assert LOG.read_text(encoding="utf-8") == "scripted agent: review passes\n"


def test_an_answer_replaces_the_fields_it_names() -> None:
    argv, _, result = _brief()

    ScriptedAgent({"review": [Answers(RED)]}).play(argv, CWD, LOG)

    assert _read(result) == RED
    assert LOG.read_text(encoding="utf-8") == "scripted agent: review answers\n"


def test_the_last_play_of_a_phase_repeats_and_another_phase_passes() -> None:
    argv, _, result = _brief()
    spec_argv, _, spec_result = _brief("spec", "author", name="spec")
    agent = ScriptedAgent({"review": [Answers(RED), Passes()]})

    written = []
    for _ in range(3):
        agent.play(argv, CWD, LOG)
        written.append(_read(result))
    agent.play(spec_argv, CWD, LOG)

    assert written == [RED, PASSING, PASSING]
    assert _read(spec_result) == PASSING


def test_a_garbled_play_writes_the_text_as_it_is() -> None:
    argv, _, result = _brief()

    outcome = ScriptedAgent({"review": [Garbles("not json {")]}).play(argv, CWD, LOG)

    assert result.read_text(encoding="utf-8") == "not json {"
    assert outcome == Outcome(argv, 0, False, 0.0, LOG)


def test_an_ended_play_writes_nothing_and_answers_its_outcome() -> None:
    argv, _, result = _brief()
    ended = Outcome(argv, 3, False, 4.0, LOG)

    outcome = ScriptedAgent({"review": [Ends(ended)]}).play(argv, CWD, LOG)

    assert outcome is ended
    assert not result.exists()
    assert not LOG.exists()


def test_every_launch_is_recorded_with_its_phase_role_folder_and_brief() -> None:
    argv, brief, _ = _brief()
    spec_argv, spec_brief, _ = _brief("spec", "author", name="spec")
    agent = ScriptedAgent({"review": [Passes(), Ends(Outcome(argv, 1, False, 0.0, LOG))]})

    agent.play(argv, CWD, LOG)
    agent.play(argv, CWD, LOG)
    agent.play(spec_argv, SANDBOX, LOG)

    assert agent.launches == [
        AgentLaunch("review", "reviewer", CWD, brief),
        AgentLaunch("review", "reviewer", CWD, brief),
        AgentLaunch("spec", "author", SANDBOX, spec_brief),
    ]


def test_a_brief_without_a_result_contract_is_a_bug_of_the_test() -> None:
    argv, _, _ = _brief(contract=False)
    agent = ScriptedAgent()

    with pytest.raises(LookupError, match="Result contract"):
        agent.play(argv, CWD, LOG)
    with pytest.raises(LookupError, match="-p sentence"):
        agent.play(["claude", "-p", "hello"], CWD, LOG)

    assert agent.launches == []
    assert not LOG.exists()


def test_a_brief_whose_head_is_not_on_top_is_still_read() -> None:
    argv, brief, _ = _brief()
    headless_argv, _, _ = _brief(name="headless", head=False)
    agent = ScriptedAgent()

    agent.play(argv, CWD, LOG)

    assert not brief.read_text(encoding="utf-8").startswith("# phase:")
    assert agent.launches == [AgentLaunch("review", "reviewer", CWD, brief)]
    with pytest.raises(LookupError, match="# phase:"):
        agent.play(headless_argv, CWD, LOG)


def test_an_answer_naming_a_field_the_schema_lacks_is_a_bug_of_the_test() -> None:
    argv, _, result = _brief()

    with pytest.raises(KeyError, match="okk"):
        ScriptedAgent({"review": [Answers({"okk": True})]}).play(argv, CWD, LOG)

    assert not result.exists()


def test_a_schema_with_refs_and_nullables_is_filled() -> None:
    argv, _, result = _brief("explore", "explorer", schema=REFS_SCHEMA)

    ScriptedAgent().play(argv, CWD, LOG)

    assert _read(result) == {
        "refused": False,
        "reason": None,
        "items": [],
        "n": 0,
        "verification": {"full_suite": [], "typecheck": ""},
    }
```

- [ ] **Step 4: Run the tests to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.fakes.scripted_agent'`.

- [ ] **Step 5: Write `ScriptedAgent`**

Create `tests/fakes/scripted_agent.py`:

```python
"""The agent a launch plays in the test's own process: it reads the brief its `argv` names and writes a result."""
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from unlit.modules.harness.application.logic.claude import PROMPT_INSTRUCTION
from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.workflow.application.logic.brief import RESULT_HEADING

PASSING_TRUE = frozenset({"ok", "self_reviewed", "resolved", "fixed"})
"""The boolean fields whose passing answer is `true`; every other boolean passes at `false`."""

PATH_LINE = "When you are done, write your result as valid JSON to exactly this path:"
"""The line of a result contract after which the first non-empty line is the result path."""

_HEAD = re.compile(r"^# phase: (?P<phase>\S+)\n# role: (?P<role>\S+)$", re.MULTILINE)
_BEFORE, _AFTER = PROMPT_INSTRUCTION.split("{path}")


@dataclass(frozen=True)
class AgentLaunch:
    """One launch the agent played: the brief's `phase` and `role`, the folder it ran in, and the brief's path."""

    phase: str
    role: str
    cwd: Path
    brief: Path


@dataclass(frozen=True)
class Passes:
    """Write the passing payload of the brief's schema and exit 0."""


@dataclass(frozen=True)
class Answers:
    """Write the passing payload with each key of `fields` set to its value, and exit 0; a key the schema lacks raises
    `KeyError`."""

    fields: Mapping[str, Any]


@dataclass(frozen=True)
class Garbles:
    """Write `text` as the result file, as it is, and exit 0."""

    text: str


@dataclass(frozen=True)
class Ends:
    """Write nothing and answer `outcome` itself."""

    outcome: Outcome


Play = Passes | Answers | Garbles | Ends
"""What the agent does on one launch."""


class ScriptedAgent:
    """The `claude` process, played in the test's own process.

    `plays` maps a phase to one play per launch of that phase, counted per phase from the first; the last play repeats
    once they run out, and a phase with no plays passes. `launches` lists every launch played, in order.
    """

    def __init__(self, plays: Mapping[str, Sequence[Play]] | None = None) -> None:
        self.plays = dict(plays or {})
        self.launches: list[AgentLaunch] = []

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Outcome:
        """Read the brief the `-p` sentence of `argv` names, record the launch, and act out its play.

        `Passes`, `Answers` and `Garbles` write the result file (its folders made, an old file replaced), append one
        line naming the phase and the play to `stdout_path`, and answer `Outcome(argv, 0, False, 0.0, stdout_path)`.
        `Ends` writes nothing and answers its outcome. A brief with no `-p` sentence in `argv`, no `# phase:`/`# role:`
        head, or no result contract with a path and a `json` fence raises `LookupError` before anything is recorded; a
        missing brief file raises `FileNotFoundError`; a schema property the agent cannot fill raises `ValueError`.
        """
        brief = _brief_path(argv)
        text = brief.read_text(encoding="utf-8")
        phase, role = _head(text, brief)
        result_path, schema = _contract(text, brief)
        launch = len([earlier for earlier in self.launches if earlier.phase == phase])
        self.launches.append(AgentLaunch(phase, role, cwd, brief))
        chosen = _chosen(self.plays.get(phase, ()), launch)
        if isinstance(chosen, Ends):
            return chosen.outcome
        if isinstance(chosen, Garbles):
            content, verb = chosen.text, "garbles"
        elif isinstance(chosen, Answers):
            content, verb = json.dumps(_answered(passing_payload(schema), chosen.fields, phase)), "answers"
        else:
            content, verb = json.dumps(passing_payload(schema)), "passes"
        result_path.parent.mkdir(parents=True, exist_ok=True)
        result_path.write_text(content, encoding="utf-8")
        stdout_path.parent.mkdir(parents=True, exist_ok=True)
        with stdout_path.open("a", encoding="utf-8") as log:
            log.write(f"scripted agent: {phase} {verb}\n")
        return Outcome(argv, 0, False, 0.0, stdout_path)


def passing_payload(schema: Mapping[str, Any]) -> dict[str, Any]:
    """Every top-level property of `schema`, each filled with its passing value.

    A boolean is `true` when its name is in `PASSING_TRUE`, else `false`; a string is `""`, a number `0`, an array `[]`;
    an `anyOf` holding `{"type": "null"}` is `None`; a `$ref` to `#/$defs/<Name>` and an object with `properties` are
    filled by the same rules. Any other shape raises `ValueError` naming the property.
    """
    return _filled(schema, schema)


def _brief_path(argv: Sequence[str]) -> Path:
    """The path the `-p` sentence of `argv` names."""
    for element in argv:
        if element.startswith(_BEFORE) and element.endswith(_AFTER) and len(element) > len(_BEFORE) + len(_AFTER):
            return Path(element[len(_BEFORE):len(element) - len(_AFTER)])
    raise LookupError(f"no element of argv is the -p sentence {PROMPT_INSTRUCTION!r}: {list(argv)!r}")


def _head(text: str, brief: Path) -> tuple[str, str]:
    """The phase and role of the brief's `# phase:`/`# role:` head, found anywhere in `text`."""
    match = _HEAD.search(text)
    if match is None:
        raise LookupError(f"the brief {brief} has no '# phase:' / '# role:' head")
    return match["phase"], match["role"]


def _index(lines: Sequence[str], wanted: str, start: int = 0) -> int | None:
    """The index of the first line from `start` that is `wanted` once stripped, or `None`."""
    return next((i for i in range(start, len(lines)) if lines[i].strip() == wanted), None)


def _contract(text: str, brief: Path) -> tuple[Path, dict[str, Any]]:
    """The result path and the JSON schema of the brief's result contract."""
    lines = text.splitlines()
    heading = _index(lines, RESULT_HEADING)
    if heading is None:
        raise LookupError(f"the brief {brief} has no {RESULT_HEADING!r}")
    path_line = _index(lines, PATH_LINE, heading)
    after = [] if path_line is None else [line.strip() for line in lines[path_line + 1:] if line.strip()]
    if not after:
        raise LookupError(f"the result contract of {brief} names no result path")
    fence = _index(lines, "```json", heading)
    end = None if fence is None else _index(lines, "```", fence + 1)
    if fence is None or end is None:
        raise LookupError(f"the result contract of {brief} has no closed json fence")
    return Path(after[0]), json.loads("\n".join(lines[fence + 1:end]))


def _chosen(plays: Sequence[Play], launch: int) -> Play:
    """The play of the `launch`-th launch of a phase: its own, the last once they run out, `Passes()` when none."""
    if not plays:
        return Passes()
    return plays[min(launch, len(plays) - 1)]


def _answered(payload: dict[str, Any], fields: Mapping[str, Any], phase: str) -> dict[str, Any]:
    """`payload` with each key of `fields` set to its value; a key the payload lacks raises `KeyError`."""
    for key in fields:
        if key not in payload:
            raise KeyError(f"{key!r} is not a property of the {phase} result schema")
    return {**payload, **fields}


def _filled(node: Mapping[str, Any], root: Mapping[str, Any]) -> dict[str, Any]:
    """Every property of the object schema `node`, filled; `$ref`s resolve against `root`."""
    return {name: _value(name, prop, root) for name, prop in node.get("properties", {}).items()}


def _value(name: str, prop: Mapping[str, Any], root: Mapping[str, Any]) -> Any:
    """The passing value of the property `name` whose schema is `prop`."""
    if "$ref" in prop:
        return _value(name, _resolved(name, prop["$ref"], root), root)
    if "anyOf" in prop and {"type": "null"} in prop["anyOf"]:
        return None
    kind = prop.get("type")
    if kind == "boolean":
        return name in PASSING_TRUE
    if kind == "string":
        return ""
    if kind in ("integer", "number"):
        return 0
    if kind == "array":
        return []
    if kind == "object" and "properties" in prop:
        return _filled(prop, root)
    raise ValueError(f"property {name!r} has a schema the scripted agent does not fill: {dict(prop)!r}")


def _resolved(name: str, ref: str, root: Mapping[str, Any]) -> Mapping[str, Any]:
    """The definition `ref` points to under `root["$defs"]`."""
    prefix = "#/$defs/"
    definitions = root.get("$defs", {})
    if not ref.startswith(prefix) or ref[len(prefix):] not in definitions:
        raise ValueError(f"property {name!r} refers to {ref!r}, which is not a definition of the schema")
    return definitions[ref[len(prefix):]]
```

Notes for the implementer:
- `_BEFORE, _AFTER = PROMPT_INSTRUCTION.split("{path}")` splits the sentence around its one placeholder; the brief path is whatever sits between them.
- The play counter is per phase: the number of earlier `launches` with the same phase, read *before* this launch is appended.
- Every `LookupError` is raised before `self.launches.append(...)`, so a broken brief records nothing. A `KeyError` from `Answers` or a `ValueError` from the schema is raised after the launch is recorded but before any file is written.
- `Outcome(argv, ...)` passes the very list handed in.

- [ ] **Step 6: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: `10 passed`.

- [ ] **Step 7: Run the gates on the touched area**

Run: `uv run ruff check tests/ && timeout 300 uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`. If `xarch` reports a finding, fix the code by its `fix:` line; never the profile.

- [ ] **Step 8: Commit**

```bash
git add tests/fakes/scripted_agent.py tests/modules/harness/application/conftest.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "tests: a scripted agent reads a brief and writes a result"
```

The commit message body says: `ScriptedAgent` (tests/fakes/scripted_agent.py) plays the claude process in the test's own process; it finds the brief from the -p sentence, the head anywhere in it, and the result path and schema from its result contract; Passes, Answers, Garbles and Ends; the harness integration tier starts every test in an empty sandbox. End it with the `Plan-Hash` trailer of this plan (the card branch's hand commits carry it).

---

### Task 2: `FakeProcessLauncher` plays its agent once its answers run out

**Files:**
- Modify: `tests/fakes/fake_process_launcher.py` (whole file, 26 lines)
- Modify: `tests/modules/harness/application/test_scripted_agent.py` (imports, and three tests appended)

**Interfaces:**
- Consumes: `ScriptedAgent` and its `play(argv, cwd, stdout_path) -> Outcome` from Task 1; `LauncherForm.of(mode)` (raises `UnsupportedLauncherError` for `container` and unknown modes); `LaunchHandle` from `unlit.modules.harness.contract`; `UnsupportedLauncherError` from `unlit.modules.harness.domain.errors`.
- Produces: `FakeProcessLauncher(answers: list[Outcome | BaseException] | None = None, *, agent: ScriptedAgent | None = None)` with `.answers`, `.agent`, `.calls`; `launch(mode, argv, *, cwd, timeout, stdout_path, handle) -> Outcome`. Every current caller passes no `agent` and behaves as before.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/harness/application/test_scripted_agent.py`, replace the import line

```python
from unlit.modules.harness.contract import Outcome
```

with

```python
from unlit.modules.harness.contract import LaunchHandle, Outcome
from unlit.modules.harness.domain.errors import UnsupportedLauncherError
```

and add, right after the line `from tests.fakes.edges import SANDBOX`, the line

```python
from tests.fakes.fake_process_launcher import FakeProcessLauncher
```

Then append these three tests at the end of the file:

```python
def test_a_launcher_with_no_answer_left_plays_its_agent() -> None:
    argv, _, result = _brief()
    answered = Outcome(argv, 0, False, 1.0, LOG)
    agent = ScriptedAgent()
    launcher = FakeProcessLauncher([answered], agent=agent)
    handle = LaunchHandle()

    first = launcher.launch("direct", argv, cwd=CWD, timeout=30.0, stdout_path=LOG, handle=handle)
    assert (first, agent.launches, result.exists()) == (answered, [], False)

    second = launcher.launch("direct", argv, cwd=CWD, timeout=30.0, stdout_path=LOG, handle=handle)

    assert second == Outcome(argv, 0, False, 0.0, LOG)
    assert _read(result) == PASSING
    assert launcher.calls == [("direct", argv, CWD, 30.0, LOG, handle)] * 2


def test_a_launcher_with_neither_answer_nor_agent_raises_index_error() -> None:
    argv, _, _ = _brief()

    with pytest.raises(IndexError):
        FakeProcessLauncher().launch("direct", argv, cwd=CWD, timeout=30.0, stdout_path=LOG, handle=LaunchHandle())


def test_a_launcher_refuses_a_container_launch_before_its_agent_plays() -> None:
    argv, _, result = _brief()
    agent = ScriptedAgent()

    with pytest.raises(UnsupportedLauncherError):
        FakeProcessLauncher(agent=agent).launch(
            "container", argv, cwd=CWD, timeout=30.0, stdout_path=LOG, handle=LaunchHandle()
        )

    assert agent.launches == []
    assert not result.exists()
```

- [ ] **Step 2: Run them to see the right ones fail**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: 2 failed, 11 passed. `test_a_launcher_with_no_answer_left_plays_its_agent` and `test_a_launcher_refuses_a_container_launch_before_its_agent_plays` fail with `TypeError: FakeProcessLauncher.__init__() got an unexpected keyword argument 'agent'`. `test_a_launcher_with_neither_answer_nor_agent_raises_index_error` already passes: it pins the old contract, which must stay.

- [ ] **Step 3: Give the launcher its agent**

Replace the whole of `tests/fakes/fake_process_launcher.py` with:

```python
from pathlib import Path

from tests.fakes.scripted_agent import ScriptedAgent
from unlit.modules.harness.domain.launcher_form import LauncherForm
from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.harness.domain.published import LaunchHandle


class FakeProcessLauncher:
    """`ProcessLauncher` over `answers`, then `agent`: `launch(...)` appends `(mode, argv, cwd, timeout, stdout_path,
    handle)` to `calls`, `argv` as it was handed; then raises `UnsupportedLauncherError` for `container` or a name that
    is not a launcher mode, with the real reasons; else takes the first of `answers`, raising it when it is an
    exception. With no answer left, `agent.play(argv, cwd, stdout_path)` answers, and what it raises propagates; with no
    answer left and no `agent`, `launch` raises `IndexError`. Nothing is started, and `handle` is never touched."""

    def __init__(self, answers: list[Outcome | BaseException] | None = None, *, agent: ScriptedAgent | None = None) -> None:
        self.answers = list(answers or [])
        self.agent = agent
        self.calls: list[tuple[str, list[str], Path, float, Path, LaunchHandle]] = []

    def launch(
        self, mode: str, argv: list[str], *, cwd: Path, timeout: float, stdout_path: Path, handle: LaunchHandle
    ) -> Outcome:
        self.calls.append((mode, argv, cwd, timeout, stdout_path, handle))
        LauncherForm.of(mode)
        if not self.answers and self.agent is not None:
            return self.agent.play(argv, cwd, stdout_path)
        answer = self.answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer
```

The order inside `launch` is the contract: record the call, refuse the mode, then an answer if one is left, then the agent, then `IndexError` from `pop(0)` on an empty list.

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: `13 passed`.

- [ ] **Step 5: Run every gate**

Run: `timeout 900 uv run pytest -q && uv run ruff check && timeout 300 uv run xarch check --strict`
Expected: all tests pass (every existing caller of `FakeProcessLauncher` passes no `agent` and is unchanged), `All checks passed!`, `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add tests/fakes/fake_process_launcher.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "tests: a launcher with no answer left plays its scripted agent"
```

The commit message body says: `FakeProcessLauncher` gains the keyword `agent`, played once no scripted answer is left; with neither it raises `IndexError` as before, and `container` or an unknown mode is refused before the agent plays. End it with the `Plan-Hash` trailer of this plan.

---

## Self-review against the spec

0. **Dry run.** Every code block of this plan was applied to this branch while planning and then reverted: the 13 tests passed, `uv run ruff check` and `uv run xarch check --strict` were clean, the full `uv run pytest -q` passed (16030), and the step order was replayed: Task 1 Step 4 failed with `ModuleNotFoundError`, Step 6 gave 10 passed; Task 2 Step 2 gave 2 failed, 11 passed; Step 4 gave 13 passed.
1. **Spec coverage.** §3 brief format → `_brief_path` (the `-p` sentence via `PROMPT_INSTRUCTION`), `_head` (regex, `MULTILINE`, anywhere), `_contract` (heading, `PATH_LINE`, first non-empty line, first `json` fence after the heading), Task 1 Step 5. §4.1 steps 1-4 → `play`: `LookupError`s before recording (tests `..._without_a_result_contract_...` incl. the missing `-p` sentence, `..._head_is_not_on_top_...`), `FileNotFoundError` left to `read_text`; record every launch incl. `Ends` (`test_every_launch_is_recorded_...`); per-phase counter, last repeats, absent or empty phase passes (`_chosen`, `test_the_last_play_...`); the play table (`test_a_launch_writes_...`, `test_an_answer_...`, `test_a_garbled_...`, `test_an_ended_...`); folders made and overwrite (the repeat test re-reads the same file after each launch); log line wording; `KeyError` for an unknown key (`test_an_answer_naming_...`); `argv` passed through. §4.2 → `passing_payload`/`_value`/`_resolved`, `PASSING_TRUE`, `ValueError` for any other shape (`test_a_schema_with_refs_and_nullables_is_filled`). §4.3 → Task 2. §5 all 13 tests, by name → Task 1 Step 3 (ten) and Task 2 Step 1 (three); conftest → Task 1 Step 2. §6 out of scope → nothing in `unlit/`, `edges.py`, `tests/architecture/`, no git work. §7 → Review Focus 1-5.
2. **Placeholder scan.** Every code step shows its full code; no TBD or "similar to".
3. **Type consistency.** `ScriptedAgent`, `AgentLaunch`, `Passes`, `Answers`, `Garbles`, `Ends`, `play(argv, cwd, stdout_path)` are spelled identically in Task 1's module and tests and in Task 2's launcher and tests; `FakeProcessLauncher(..., agent=...)` matches the spec and plan Task 9.
4. **Review Focus.** Item 1 → `test_a_brief_whose_head_is_not_on_top_is_still_read`; item 2 → `test_an_answer_naming_a_field_the_schema_lacks_is_a_bug_of_the_test`; item 3 → `test_a_schema_with_refs_and_nullables_is_filled`; item 4 → the last two tests of Task 2; item 5 → the exact log-line assertions in the first two tests of Task 1.
<!-- task-pipeline: validated -->
