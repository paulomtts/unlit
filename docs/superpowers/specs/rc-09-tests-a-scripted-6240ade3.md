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
