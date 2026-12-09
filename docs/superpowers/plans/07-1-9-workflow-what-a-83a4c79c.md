# The spec (prepended)

> Verbatim copy of `docs/superpowers/specs/07-1-9-workflow-what-a-83a4c79c.md`; the plan follows the line below.

# 07.1.9 workflow: what a phase carries of a repository, and an own step's answer

**Card:** `83a4c79c` (story S1 `0a652892`). Sits after 07.1.4, before 07.1.10; a follow-up of the built 07.1.1 and of
07.1.2.

**Parent spec** (the revised design, called **the spec** below):
`git show 2820681f:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`. **Parent plan**:
`git show 2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`, card 07.1.9 (plan lines 97-131).

## 1. Goal

Give the engine's records and its grammar reader the words a repository's flow will later need, without any of them
being used yet:

- an `AgentPhase` that can carry a repository's prompt text, an instruction, a model, a time limit, whether it blocks,
  and the names of its engine notes, all covered by the workflow digest;
- the answer record of an own step, `StepResult`, and the gate that judges it, `step_ok`;
- `read_phase` reading those six keys of an agent table, and a list-of-strings argument of a step table.

Nothing in the engine sets any of these yet. With no declaration, nothing observable changes (section 5 below).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `AgentPhase` gains `prompt`, `instructions`, `model`, `limit`, `blocks`, `notes`; `digest()` appends them only when one is not its default, the two texts as SHA-256; a workflow with no such phase keeps today's digest | spec §5 point 4 (lines 177-179); §9 (lines 323-325) |
| `StepResult` with `ok: bool` and `feedback: str` and the two field descriptions, verbatim | spec §4 (lines 145-149) |
| `step_ok` reads `result`, never a phase by name | spec §4 (lines 163-164) |
| `StepEntry.texts: tuple[str, ...] = ()`: the arguments that take a list of non-empty strings | spec §9 (lines 326-327) |
| `read_phase` gains `prompt`, `instructions`, `model`, `limit_minutes`, `blocks`, `notes`, and an `args` value checked against `StepEntry.texts` | spec §9 (lines 331-332) |
| The registry gains the result `step` and the gate `step_ok` (the gate `review_commits`, the steps `commit_plan` and `run_commands` are other cards') | spec §9 (lines 342-343) |
| No declaration, no difference: digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate` `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` and 06's checked ones unchanged; no file under `unlit/modules/workflow/adapters/bundles/` changes | spec §11 (lines 374-378); plan Global Constraints (lines 48-51) |
| The built cards are changed only by their follow-ups, which name the pins they turn | spec §11 (lines 379-380); plan line 48 |
| Tests by tier: the phase fields and the digest, `StepResult` in `tests/modules/workflow/domain/`; `read_phase`'s new keys and the gate in `tests/modules/workflow/application/logic/` | spec §13 (lines 418-419) |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; no `#` comments; docstrings state the contract only; nothing in `bootstrap/`; nothing under `tests/scenario/` | plan Global Constraints (lines 40-46); `CLAUDE.md` |

**Where the code differs from the card.** None found. The landed names the card uses (`AgentPhase.on_fail`,
`Workflow.digest`, `_Result`, `StepEntry`, `GATES`, `RESULTS`, `read_phase`) exist as the card names them. The card's
"the registry's name test of 07.1.1" is two tests in the code (section 6).

## 3. Observable behavior

### 3.1 `AgentPhase` (`unlit/modules/workflow/domain/phases.py`)

Six fields, after `on_fail`, in this order, each with this default:

| Field | Type | Default | Means |
|---|---|---|---|
| `prompt` | `str \| None` | `None` | the text of a repository's prompt that replaces the role's |
| `instructions` | `str \| None` | `None` | a text added to the role's prompt |
| `model` | `str \| None` | `None` | the model the step runs on |
| `limit` | `timedelta \| None` | `None` | the step's launcher time limit |
| `blocks` | `bool` | `True` | whether a failed answer stops the card |
| `notes` | `tuple[str, ...]` | `()` | the names of the engine notes the step's brief gets |

- Every existing construction of `AgentPhase` (positional or keyword) keeps working and gives a phase whose six
  fields hold their defaults.
- Nothing else of `AgentPhase` reads them in this card: `turn_timeout`, `loop_back` and `Workflow`'s validation are
  unchanged. Using `limit`, `blocks`, `model`, the texts and the notes is later cards' work (section 7).
- The class docstring names the six as what a phase carries of a repository, contract only.

### 3.2 `Workflow.digest()`

- An agent phase whose six fields all hold their defaults has exactly today's record, so a workflow made only of such
  phases has exactly today's digest, byte for byte.
- An agent phase where at least one of the six is not its default has today's record followed by **all six** fields,
  each its own `\x1f`-separated field, in this order:
  1. `prompt=<sha256 hex of the UTF-8 text>`, or `prompt=-` when `None`;
  2. `instructions=<sha256 hex of the UTF-8 text>`, or `instructions=-`;
  3. `model=<model>`, or `model=-`;
  4. `limit=<str(limit.total_seconds())>` (for example `limit=1800.0`), or `limit=-`;
  5. `blocks=True` or `blocks=False`;
  6. `notes=<names joined by ,>` (`notes=` when empty).
- Each of the six, changed alone from its default, gives a digest different from the phase without it, and different
  from each other one.
- A step's record is unchanged.
- The prompt and instruction texts never appear in the hashed bytes, only their SHA-256.
- The `digest()` docstring states when the six are appended and how each is written.

### 3.3 `StepResult` (`unlit/modules/workflow/domain/results.py`)

A subclass of `_Result` (so `extra="forbid"`, `strict=True`), exactly as the spec's §4 writes it:

```python
class StepResult(_Result):
    """An own step's answer: whether the card may go on, and what must change."""

    ok: bool = Field(description="false when something must change before this card can go on; true otherwise")
    feedback: str = Field(description="what must change, written for whoever will change it; with ok true, "
                                      "advice or an empty string")
```

- Both fields are required; an unknown key is refused; `ok` given as `"true"` or `1` is refused (strict).
- `StepResult.model_json_schema()` holds both descriptions, verbatim, under `properties.ok.description` and
  `properties.feedback.description`, and lists `ok` and `feedback` as required.

### 3.4 `step_ok_gate` (`unlit/modules/workflow/application/logic/gates.py`)

`step_ok_gate(result: object) -> dict[str, str] | None`:

| `result` | Returns |
|---|---|
| a mapping whose `ok` is `True` (the `bool`; any `feedback`) | `None` |
| a mapping whose `ok` is anything else (`False`, missing, `1`, `"true"`, `None`) and whose `feedback`, as `str` and stripped, is not empty | `{"blocked": "step", "detail": <that stripped feedback>}` |
| the same, with `feedback` missing, `None`, `""` or whitespace only | `{"blocked": "step", "detail": "the step answered ok: false and gave no feedback"}` |
| not a mapping (`None`, a list, a string) | `{"blocked": "step", "detail": "the step returned nothing"}` |

- It never raises; it reads no phase by name and nothing but `result`.
- Its docstring states this table's contract.

### 3.5 The registry (`unlit/modules/workflow/application/logic/registry_names.py`)

- `GATES` gains `"step_ok": step_ok_gate`; every existing entry stays as it is.
- `RESULTS` gains `"step": StepResult`; every existing entry stays as it is.
- Because `DeclaredWorkflowsService.registry()` copies both, the service's registry names the two as well; the
  service's source does not change.

### 3.6 `StepEntry.texts` (`unlit/modules/workflow/domain/declaration.py`)

- `StepEntry` gains `texts: tuple[str, ...] = ()`, after `args`: the names of the arguments a declaration may set to
  a list of 1 or more non-blank strings.
- Every existing `StepEntry` keeps `texts == ()`. No registered step gains a `texts` name in this card
  (`run_commands` is card 07.1.10's).
- The docstring states it.

### 3.7 `read_phase` (`unlit/modules/workflow/application/logic/read_phase.py`)

**On an agent table**, six more keys are accepted (and so are no longer `is not a key of an agent phase`):

| Key | Accepted | Becomes | Problem, at `<key>.<name>` |
|---|---|---|---|
| `prompt` | a table with exactly the keys `path` and `text`, both strings that are not blank once stripped | `AgentPhase.prompt` = the `text` value, as given (the path is not kept) | `must be a table with path and text` at `prompt` for any other value: not a table, a key missing, a key more, either value not a string or blank |
| `instructions` | a string that is not blank once stripped | `instructions`, as given | `must be a non-empty string` |
| `model` | a string that is not blank once stripped | `model`, as given | `must be a non-empty string` |
| `limit_minutes` | an `int`, not a `bool`, from 1 to 1440 | `limit = timedelta(minutes=n)` | `must be an integer from 1 to 1440` |
| `blocks` | a `bool` | `blocks` | `must be true or false` |
| `notes` | a list (possibly empty) of non-empty strings (`!= ""`; the card asks "non-empty" here, not "non-blank") | `notes` as a tuple, in order | `must be a list of non-empty strings` at `notes` (one problem for the whole list) |

- An absent key leaves the field at its default, so every agent table that reads today reads into an equal phase.
- `limit_minutes` and `timeout_minutes` are independent: one sets `limit`, the other `timeout`, and neither reads the
  other.
- Each key gives at most one problem.
- The problems keep today's order and these six follow, in the order `prompt`, `instructions`, `model`,
  `limit_minutes`, `blocks`, `notes`, after `on_fail` and before the keys the kind does not have. A step table does
  not judge them; on a step table they stay `is not a key of a step`.
- The existing messages stay byte for byte, including `best_effort`'s `must be a boolean` and the unchanged acceptance
  of a whitespace-only string by the keys that accept one today (`role`, `inputs[i]`, `skip_to`, `on_fail.phase`).

**On a step table**, an `args` key named in the step's `StepEntry.texts`:

| `args.<k>` | Result |
|---|---|
| a list of 1 or more strings, each not blank once stripped | read as a `tuple[str, ...]` of those strings, in order, into `Step.args[k]` |
| anything else (not a list, an empty list, an entry not a string or blank) | `must be a list of non-empty strings` at `args.<k>` |

- A key in neither `entry.args` nor `entry.texts` is still refused with `is not an argument a declaration may set for
  this step (it may set: <names>)`; `<names>` lists `entry.args` then `entry.texts`, joined by `, `, or `nothing`. For
  a step with no `texts` the message is byte for byte today's.
- A key in `entry.args` is judged as today.
- The `read_phase` docstring's key order gains the six agent keys after `on_fail` and states the `texts` rule.

## 4. Error paths

All errors are `read_phase` problems as tabled in 3.7; `step_ok_gate` returns blocked verdicts, never raises;
`StepResult` raises pydantic's `ValidationError` like every other result model. No new exception type.

## 5. What must not change

- The digests pinned in `tests/modules/workflow/application/services/test_declared_workflows_service.py` and
  `tests/modules/workflow/application/services/test_task_declared.py`.
- Every file under `unlit/modules/workflow/adapters/bundles/`, everything in `unlit/bootstrap/`, and every brief.
- Every existing `read_phase` message and its order.
- Every existing gate's and result's behavior.

## 6. Tests

All unit tier: the code under test is pure (`domain/` records and `application/logic/` rules), so each is tested in
its mirroring folder without fakes or I/O (spec §13, line 418-419; `AGENTS.md`). Placement is confirmed with
`uv run xarch where` before any file is created; no new test file is expected.

| Test | File | Proves |
|---|---|---|
| `test_a_phase_with_none_of_the_six_keeps_its_digest` | `tests/modules/workflow/domain/test_phases.py` | a workflow of an agent phase with only today's fields has a literal digest, **computed on the untouched code and pasted** before `phases.py` is edited; it passes before and after |
| `test_each_of_the_six_changes_the_digest` (`pytest.param` with `id` `prompt`, `instructions`, `model`, `limit`, `blocks`, `notes`) | same | each field, set alone, changes the digest from the default phase's |
| `test_the_six_give_six_different_digests` | same | the six single-field digests are pairwise different (no two fields collide) |
| `test_the_prompt_text_is_hashed_not_written` | same | two phases with different prompt texts give different digests, and a phase whose prompt is `"a"` digests as one whose record carries `prompt=<sha256("a")>` (by rebuilding the expected bytes) |
| `test_an_agent_phase_defaults_the_six` | same | `AgentPhase(...)` built as today has `prompt=None, instructions=None, model=None, limit=None, blocks=True, notes=()` |
| `test_step_result_describes_both_fields` | `tests/modules/workflow/domain/test_results.py` | the JSON schema holds both descriptions verbatim and requires both fields |
| `test_step_result_refuses_what_it_does_not_hold` (rows: an unknown key, `ok` as `"true"`, `ok` as `1`, `feedback` missing) | same | `ValidationError` for each |
| `test_step_ok_gate` (a `pytest.param` per row of 3.4, with ids) | `tests/modules/workflow/application/logic/test_gates.py` | the table of 3.4 |
| `test_step_entry_has_no_texts_by_default` | `tests/modules/workflow/domain/test_declaration.py` | `StepEntry(run).texts == ()` |
| `test_read_phase_reads_what_a_repository_gave_a_step` | `tests/modules/workflow/application/logic/test_read_phase.py` | an agent table with all six keys reads into a phase with the prompt's text, the instruction, the model, `timedelta(minutes=n)`, `blocks=False`, the notes as a tuple; `timeout` stays today's default |
| the refusals: `test_read_phase_refuses_a_bad_repository_key`, a `pytest.param` with an `id` per case: prompt not a table, prompt missing `text`, prompt with a third key, prompt with a blank `path`, instructions blank, model not a string, `limit_minutes` 0, 1441, `True`, `blocks` `"yes"`, notes not a list, notes with an empty-string entry | same | each gives exactly the one problem of 3.7 at `<key>.<name>`, written before the code (it fails first because the key is `is not a key of an agent phase`) |
| `test_the_six_keys_are_not_keys_of_a_step` | same | on a step table each is still `is not a key of a step` |
| `test_the_six_keys_come_after_on_fail` | same | a table with a bad `on_fail`, a bad `prompt`, a bad `notes` and an unknown key gives the problems in that order |
| `test_a_texts_argument_takes_a_list_of_strings` (rows with ids: a good list, not a list, an empty list, a blank entry, a non-string entry) | same | with a local `StepEntry` whose `texts` names `commands`, the good list reads into `Step.args` as a tuple; each bad one gives `must be a list of non-empty strings` at `args.commands` |
| `test_an_unknown_argument_lists_the_texts_too` | same | the `may set` list of that step names its `args` then its `texts` |

The local `REGISTRY` of `test_read_phase.py` gains a step whose `StepEntry` has `texts`; no existing expectation of
that file changes.

**Turns** (the only existing tests that change; both are "the registry's name test of 07.1.1", added by its commit
`0b98c921`):

- `tests/modules/workflow/application/logic/test_registry_names.py`: `NAMED_GATES` gains `"step_ok": step_ok_gate`
  (its name passes the `name + "_gate"` check) and the `RESULTS` dict of `test_the_predicates_and_results_are_these`
  gains `"step": StepResult`.
- `tests/modules/workflow/application/services/test_declared_workflows_service.py::test_the_registry_names_exactly_these`:
  the sorted gate list gains `"step_ok"`, the sorted result list gains `"step"`. Nothing else in it changes.

Any other red test is a defect of this card's code: stop and say so. The commit message and the report name the two
turned tests.

## 7. Out of scope

- What uses the six fields: the brief's instructions and notes, the role and the limit at the launcher (07.1.12),
  an agent phase that does not block in `workflow_compiler.py` (07.1.7 and later), the notes' names and texts
  (`engine_notes.py`, 07.1.12).
- `run_commands`, `commit_plan`, `review_commits` and any registered step with `texts` (07.1.10).
- `FlowStep`, `Flow`, `LeftOut`, `FlowPlan` and `read_flow` (07.1.5); the flow's own limits (2000 characters of
  `instructions`, 8 commands), which `read_flow` judges; reading a prompt file and its path rules (07.2.5);
  `compose_flow` (07.1.6, 07.1.11).
- Any change to the bundled declarations, the digests, `bootstrap/`, `profile`, `runs`, the CLI, docs and
  `docs/project/engine-deviations.md` (07.3.5).
- Everything in the spec's §14 and §16.

## 8. Handoff to the planner

One task is enough to review, or at most three (domain records and digest; gate and registry with the two turns;
`read_phase`), each with its own red-then-green cycle and all three gates at the end. Before editing `phases.py`, run
the pin test with a placeholder literal, read the actual digest from the failure, paste it, and see it pass on the
untouched code. `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run. One commit:
`workflow: what a phase carries of a repository, and an own step's answer`.

---

# 07.1.9 workflow: what a phase carries of a repository, and an own step's answer — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give `AgentPhase` six repository fields covered by the digest, add the `StepResult` record and the `step_ok` gate to the registry, add `StepEntry.texts`, and teach `read_phase` the six agent keys and list-of-strings step arguments, with nothing observable changing for any workflow that does not use them.

**Architecture:** Three pure layers, each changed in place: the domain records (`phases.py`, `results.py`, `declaration.py`), the application logic (`gates.py`, `registry_names.py`, `read_phase.py`), and two existing registry name tests turned. `Workflow.digest()` appends the six fields to an agent record only when one is not its default, so today's digests stay byte for byte. Nothing in the engine sets or reads the new fields yet.

**Tech Stack:** Python 3.13, frozen dataclasses, pydantic v2 (strict), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/07-1-9-workflow-what-a-83a4c79c.md` (prepended above).

## Global Constraints

- No declaration, no difference: digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate` `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` and 06's checked ones unchanged.
- No file under `unlit/modules/workflow/adapters/bundles/` changes; nothing in `unlit/bootstrap/`; nothing under `tests/scenario/`; no brief changes; `declared_workflows_service.py` source does not change.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Never loosen a guard, gate or existing test. The only existing tests that change are the two registry name tests of 07.1.1 (`test_registry_names.py`, and `test_the_registry_names_exactly_these` in `test_declared_workflows_service.py`). Any other red test is a defect of this card's code: stop and say so.
- Every existing `read_phase` message and its order stays byte for byte.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before every test run.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. Ruff line length is 140.
- One commit: `workflow: what a phase carries of a repository, and an own step's answer`, with the `Plan-Hash` trailer of this plan's docs commit (read it with `git log -1 --format=%B -- docs/superpowers/plans/07-1-9-workflow-what-a-83a4c79c.md`, the line `Plan-Hash: <hash>`).

## Deviation from the spec's text

Spec section 6 says "The local `REGISTRY` of `test_read_phase.py` gains a step whose `StepEntry` has `texts`; no existing expectation of that file changes." Both cannot hold: three existing expectations (lines 108, 128, 131) read `names no step; the steps are: find, mark, plain`, which would gain the new step's name. This plan keeps the second promise (no existing expectation changes) and builds a second local registry, `TEXTS_REGISTRY`, which is `REGISTRY` plus a step `run` whose entry has `texts=("commands",)`.

## Review Focus

1. A phase whose six fields hold their defaults digesting differently from today (for example because the six are always appended): pinned by `test_a_phase_with_none_of_the_six_keeps_its_digest` (literal digest taken on the untouched code) and the existing `test_the_digest_of_a_step_without_on_fail_is_what_it_was`, plus the service digest pins.
2. The exact record format of the six (`limit=1800.0`, `notes=a,b`, `blocks=False`, `-` for `None`), which a later card's recorded digests will depend on: pinned by `test_the_six_are_written_after_todays_record`, which rebuilds the bytes by hand.
3. `step_ok_gate` passing a truthy but non-`True` `ok` (`1`, `"true"`) or raising on a non-mapping result: pinned by the `test_step_ok_gate` rows `ok is 1`, `ok is "true"`, `None`, a list, a string, and a read-only mapping.
4. A whitespace-only `instructions`, `model`, prompt `path` or prompt `text` being accepted, or a `bool` taken as `limit_minutes`: pinned by rows of `test_read_phase_refuses_a_bad_repository_key`; and the converse, the accepted edges (`limit_minutes` 1 and 1440, `notes = []`, padded instruction text kept as given, `timeout_minutes` and `limit_minutes` read independently): pinned by `test_read_phase_accepts_the_edges_of_the_six`.
5. A `texts` argument read as the original list (mutable, aliasing the declaration) or a `texts` name refused as unknown: pinned by `test_a_texts_argument_takes_a_list_of_strings` (expects a `tuple`) and `test_an_unknown_argument_lists_the_texts_too`.

---

### Task 1: the six phase fields and their digest, `StepResult`, `step_ok`, `StepEntry.texts`, and `read_phase`'s new keys

One task with three red-then-green cycles and one commit, as the spec's handoff asks.

**Files:**
- Modify: `tests/modules/workflow/domain/test_phases.py` (append tests at the end)
- Modify: `unlit/modules/workflow/domain/phases.py` (`AgentPhase` lines 62-87; new helpers after `_qual` at line 93; `Workflow.digest` lines 194-214)
- Modify: `tests/modules/workflow/domain/test_results.py` (import block lines 6-16; append tests at the end)
- Modify: `unlit/modules/workflow/domain/results.py` (append `StepResult` at the end)
- Modify: `tests/modules/workflow/domain/test_declaration.py` (insert one test after `test_a_step_entry_defaults_to_no_arguments`, line 59)
- Modify: `unlit/modules/workflow/domain/declaration.py` (`StepEntry` lines 41-47)
- Modify: `tests/modules/workflow/application/logic/test_gates.py` (import block lines 5-21; append test at the end)
- Modify: `unlit/modules/workflow/application/logic/gates.py` (append `step_ok_gate` at the end)
- Modify: `tests/modules/workflow/application/logic/test_registry_names.py` (imports; `NAMED_GATES`; `test_the_predicates_and_results_are_these`)
- Modify: `tests/modules/workflow/application/services/test_declared_workflows_service.py` (`test_the_registry_names_exactly_these`, lines 198-202)
- Modify: `unlit/modules/workflow/application/logic/registry_names.py` (imports, `GATES`, `RESULTS`)
- Modify: `tests/modules/workflow/application/logic/test_read_phase.py` (imports lines 1-10; new registry after `REGISTRY`; append tests at the end)
- Modify: `unlit/modules/workflow/application/logic/read_phase.py` (constants lines 17-34; docstring of `read_phase`; `_read_args` lines 152-170; `_read_agent` lines 227-241; new helpers at the end)

**Interfaces:**
- Consumes: `AgentPhase`, `Workflow`, `Goto`, `Retry`, `Step`, `DEFAULT_AGENT_TIMEOUT` (`unlit/modules/workflow/domain/phases.py`); `_Result` (`results.py`); `StepEntry`, `Registry` (`declaration.py`); `read_phase(table, registry, *, key, bundled=False)`.
- Produces:
  - `AgentPhase` gains, after `on_fail`: `prompt: str | None = None`, `instructions: str | None = None`, `model: str | None = None`, `limit: timedelta | None = None`, `blocks: bool = True`, `notes: tuple[str, ...] = ()`.
  - `class StepResult(_Result)` with `ok: bool`, `feedback: str` in `unlit/modules/workflow/domain/results.py`.
  - `step_ok_gate(result: object) -> dict[str, str] | None` in `unlit/modules/workflow/application/logic/gates.py`.
  - `GATES["step_ok"] is step_ok_gate`, `RESULTS["step"] is StepResult`.
  - `StepEntry.texts: tuple[str, ...] = ()`.

#### Cycle A: the domain records

- [ ] **Step 1: Pin today's digest of an agent phase before touching `phases.py`**

Append to `tests/modules/workflow/domain/test_phases.py`:

```python
def test_a_phase_with_none_of_the_six_keeps_its_digest():
    workflow = wf(
        agent("a"),
        agent("b", retry=Retry(2, ("gate_failed",)), writes="docs/{stem}.md", timeout=timedelta(minutes=50),
              on_fail=Goto("a")),
    )
    assert workflow.digest() == "16822632fff2c1f97906151a1019bf57143fc2479c390d73fb196224d47f3b49"
```

The literal was computed on the untouched code (`Workflow.digest()` of exactly this workflow). The phases carry no gate and no result, so the digest does not depend on the test module's import name.

- [ ] **Step 2: Run it on the untouched code and see it pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/workflow/domain/test_phases.py::test_a_phase_with_none_of_the_six_keeps_its_digest`
Expected: PASS. If it fails, the literal is wrong: copy the actual digest from the failure message into the test, rerun, and see it pass, all before Step 3 edits anything in `unlit/`.

- [ ] **Step 3: Write the failing tests of the six fields**

Append to `tests/modules/workflow/domain/test_phases.py`:

```python
SIX = {
    "prompt": "Review the change.",
    "instructions": "Keep it short.",
    "model": "claude-sonnet-5-5",
    "limit": timedelta(minutes=30),
    "blocks": False,
    "notes": ("suite",),
}


def test_an_agent_phase_defaults_the_six():
    phase = AgentPhase("b", "explorer", ("card",), None)
    assert (phase.prompt, phase.instructions, phase.model, phase.limit, phase.blocks, phase.notes) == (
        None, None, None, None, True, ())
    assert agent("b", on_fail=Goto("a")).notes == ()


@pytest.mark.parametrize("field_name", [pytest.param(name, id=name) for name in SIX])
def test_each_of_the_six_changes_the_digest(field_name):
    assert wf(agent("a", **{field_name: SIX[field_name]})).digest() != wf(agent("a")).digest()


def test_the_six_give_six_different_digests():
    digests = {wf(agent("a", **{name: value})).digest() for name, value in SIX.items()}
    assert len(digests) == 6


def todays_record(name):
    return ["agent", name, "explorer", "card", "-", "None", "-", str(timedelta(seconds=DEFAULT_TIMEOUT) + LAUNCHER_MARGIN),
            "None"]


def digest_of(*records):
    expected = hashlib.sha256(b"t")
    for record in records:
        expected.update("\x1f".join(record).encode() + b"\x1e")
    return expected.hexdigest()


def test_the_prompt_text_is_hashed_not_written():
    assert wf(agent("a", prompt="a")).digest() != wf(agent("a", prompt="b")).digest()
    record = [*todays_record("a"), f"prompt={hashlib.sha256(b'a').hexdigest()}", "instructions=-", "model=-", "limit=-",
              "blocks=True", "notes="]
    assert wf(agent("a", prompt="a")).digest() == digest_of(record)


def test_the_six_are_written_after_todays_record():
    phase = agent("a", prompt="p", instructions="i", model="claude-sonnet-5-5", limit=timedelta(minutes=30),
                  blocks=False, notes=("suite", "diff"))
    record = [*todays_record("a"), f"prompt={hashlib.sha256(b'p').hexdigest()}",
              f"instructions={hashlib.sha256(b'i').hexdigest()}", "model=claude-sonnet-5-5", "limit=1800.0",
              "blocks=False", "notes=suite,diff"]
    assert wf(phase).digest() == digest_of(record)


def test_a_phase_with_its_defaults_spelled_out_keeps_todays_record():
    phase = agent("a", prompt=None, instructions=None, model=None, limit=None, blocks=True, notes=())
    assert wf(phase).digest() == digest_of(todays_record("a"))
```

- [ ] **Step 4: Write the failing tests of `StepResult`**

In `tests/modules/workflow/domain/test_results.py`, add `StepResult,` to the import block from `unlit.modules.workflow.domain.results` (after `SpecResult,`, before `Verification,`), then append:

```python
OK_DESCRIPTION = "false when something must change before this card can go on; true otherwise"
FEEDBACK_DESCRIPTION = "what must change, written for whoever will change it; with ok true, advice or an empty string"


def test_step_result_describes_both_fields():
    schema = StepResult.model_json_schema()
    assert (schema["properties"]["ok"]["description"], schema["properties"]["feedback"]["description"]) == (
        OK_DESCRIPTION, FEEDBACK_DESCRIPTION)
    assert (set(schema["required"]), set(schema["properties"]), schema["additionalProperties"]) == (
        {"ok", "feedback"}, {"ok", "feedback"}, False)


def test_step_result_holds_an_answer():
    assert StepResult.model_validate({"ok": False, "feedback": "add a test"}) == StepResult(ok=False, feedback="add a test")
    assert StepResult.model_validate_json('{"ok": true, "feedback": ""}') == StepResult(ok=True, feedback="")


@pytest.mark.parametrize("payload", [
    pytest.param({"ok": True, "feedback": "", "extra": 1}, id="an unknown key"),
    pytest.param({"ok": "true", "feedback": ""}, id="ok as a string"),
    pytest.param({"ok": 1, "feedback": ""}, id="ok as an integer"),
    pytest.param({"ok": False}, id="feedback missing"),
    pytest.param({"feedback": "x"}, id="ok missing"),
])
def test_step_result_refuses_what_it_does_not_hold(payload):
    with pytest.raises(ValidationError):
        StepResult.model_validate(payload)
```

- [ ] **Step 5: Write the failing test of `StepEntry.texts`**

In `tests/modules/workflow/domain/test_declaration.py`, insert after `test_a_step_entry_defaults_to_no_arguments` (ends at line 59):

```python
def test_step_entry_has_no_texts_by_default():
    assert StepEntry(run_a).texts == ()
    assert StepEntry(run_a, {"shell": ("bash",)}).texts == ()
    assert StepEntry(run_a, texts=("commands",)).texts == ("commands",)
```

- [ ] **Step 6: Run the domain tests and see the new ones fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/workflow/domain/test_phases.py tests/modules/workflow/domain/test_results.py tests/modules/workflow/domain/test_declaration.py`
Expected: collection error in `test_results.py` (`ImportError: cannot import name 'StepResult'`); the phase tests fail with `TypeError: AgentPhase.__init__() got an unexpected keyword argument 'prompt'` (and `'instructions'`, ...); `test_step_entry_has_no_texts_by_default` fails with `AttributeError: 'StepEntry' object has no attribute 'texts'`. `test_a_phase_with_none_of_the_six_keeps_its_digest` still passes.

- [ ] **Step 7: Add the six fields to `AgentPhase` and to the digest**

In `unlit/modules/workflow/domain/phases.py`, replace the `AgentPhase` class header, docstring and fields (lines 62-75) with:

```python
@dataclass(frozen=True)
class AgentPhase:
    """A phase an agent of `role` carries out, from the named `inputs`, answering with a `result` record or nothing.

    What a phase carries of a repository: `prompt`, the text of a repository's prompt that replaces the role's;
    `instructions`, a text added to the role's prompt; `model`, the model the step runs on; `limit`, the step's launcher
    time limit; `blocks`, whether a failed answer stops the card; `notes`, the names of the engine notes the step's
    brief gets.
    """

    name: str
    role: str
    inputs: tuple[str, ...]
    result: type[BaseModel] | None
    gates: tuple[Callable[..., Any], ...] = ()
    retry: Retry | None = None
    writes: str | None = None
    timeout: timedelta = DEFAULT_AGENT_TIMEOUT
    on_fail: Goto | None = None
    prompt: str | None = None
    instructions: str | None = None
    model: str | None = None
    limit: timedelta | None = None
    blocks: bool = True
    notes: tuple[str, ...] = ()
```

(`turn_timeout` and `loop_back` stay exactly as they are.)

After `_qual` (ends at line 93), add:

```python
def _sha256(text: str | None) -> str:
    """The sha256 hex digest of `text` as UTF-8, or `-` for `None`."""
    return "-" if text is None else hashlib.sha256(text.encode()).hexdigest()


def _repository_fields(phase: AgentPhase) -> list[str]:
    """The six fields of what `phase` carries of a repository, as digest fields; none when all six hold their
    defaults."""
    carried = (phase.prompt, phase.instructions, phase.model, phase.limit, phase.blocks, phase.notes)
    if carried == (None, None, None, None, True, ()):
        return []
    return [
        f"prompt={_sha256(phase.prompt)}",
        f"instructions={_sha256(phase.instructions)}",
        f"model={'-' if phase.model is None else phase.model}",
        f"limit={'-' if phase.limit is None else str(phase.limit.total_seconds())}",
        f"blocks={phase.blocks}",
        f"notes={','.join(phase.notes)}",
    ]
```

In `Workflow.digest`, replace the docstring and the agent branch so the method reads:

```python
    def digest(self) -> str:
        """The sha256 hex digest of the name and one record per phase, in declared order.

        Fields are joined by `\\x1f` and each record ends with `\\x1e`, so no two different workflows can concatenate to
        the same bytes by shifting a value across a field boundary. A step's record ends with its `on_fail` only when it
        has one. An agent phase's record ends with six more fields only when one of `prompt`, `instructions`, `model`,
        `limit`, `blocks`, `notes` is not its default, then all six, in that order: `prompt=` and `instructions=` with
        the sha256 hex digest of the UTF-8 text, `model=` with the model, `limit=` with the limit's total seconds as a
        float (`1800.0`), each of these three `-` when `None`; `blocks=True` or `blocks=False`; `notes=` with the names
        joined by `,`. The prompt and instruction texts themselves are never hashed.
        """
        h = hashlib.sha256(self.name.encode())
        for p in self.phases:
            if isinstance(p, Step):
                parts = ["step", p.name, _qual(p.run), repr(sorted(p.args.items())),
                         *map(_qual, p.gates), str(p.best_effort),
                         _qual(p.when) if p.when else "-", p.skip_to or "-"]
                if p.on_fail is not None:
                    parts.append(repr(p.on_fail))
            else:
                parts = ["agent", p.name, p.role, ",".join(p.inputs),
                         _qual(p.result) if p.result else "-", *map(_qual, p.gates),
                         repr(p.retry), p.writes or "-", str(p.timeout), repr(p.on_fail),
                         *_repository_fields(p)]
            h.update("\x1f".join(parts).encode() + b"\x1e")
        return h.hexdigest()
```

Note: `str(None)` is not used for `model`; `-` stands for `None` only, so a model named `-` would collide with `None`. `read_phase` never accepts a blank model, and `-` as a model name is not a real case; leave it.

- [ ] **Step 8: Add `StepResult`**

Append to `unlit/modules/workflow/domain/results.py`:

```python


class StepResult(_Result):
    """An own step's answer: whether the card may go on, and what must change."""

    ok: bool = Field(description="false when something must change before this card can go on; true otherwise")
    feedback: str = Field(description="what must change, written for whoever will change it; with ok true, "
                                      "advice or an empty string")
```

- [ ] **Step 9: Add `StepEntry.texts`**

In `unlit/modules/workflow/domain/declaration.py`, replace `StepEntry` (lines 41-47) with:

```python
@dataclass(frozen=True)
class StepEntry:
    """The code of a named step, and for each argument a declaration may set, the values it may take; with no `args`, a
    fresh empty mapping. `texts` names the arguments a declaration may set to a list of one or more strings, none blank;
    `()` when none."""

    run: Callable[..., Any]
    args: Mapping[str, tuple[object, ...]] = field(default_factory=dict)
    texts: tuple[str, ...] = ()
```

- [ ] **Step 10: Run the domain tests and see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/workflow/domain/`
Expected: all PASS, including `test_a_phase_with_none_of_the_six_keeps_its_digest` and the existing `test_the_digest_of_a_step_without_on_fail_is_what_it_was`.

#### Cycle B: the gate and the registry

- [ ] **Step 11: Write the failing gate test**

In `tests/modules/workflow/application/logic/test_gates.py`, add `step_ok_gate,` to the import block from `gates` (after `stale_branch_gate,`, before `verification_gate,`), add `from types import MappingProxyType` to the stdlib imports at the top (after `import math`, with a blank line before `import pytest` kept as is), then append:

```python
NO_FEEDBACK = {"blocked": "step", "detail": "the step answered ok: false and gave no feedback"}
NOTHING = {"blocked": "step", "detail": "the step returned nothing"}


@pytest.mark.parametrize("result, verdict", [
    pytest.param({"ok": True, "feedback": "consider a smaller diff"}, None, id="ok with advice passes"),
    pytest.param({"ok": True, "feedback": ""}, None, id="ok with no advice passes"),
    pytest.param({"ok": True}, None, id="ok with feedback missing passes"),
    pytest.param(MappingProxyType({"ok": True, "feedback": ""}), None, id="a read-only mapping passes"),
    pytest.param({"ok": False, "feedback": "  add a test for the empty list\n"},
                 {"blocked": "step", "detail": "add a test for the empty list"}, id="not ok gives the stripped feedback"),
    pytest.param({"feedback": "x"}, {"blocked": "step", "detail": "x"}, id="ok missing"),
    pytest.param({"ok": 1, "feedback": "x"}, {"blocked": "step", "detail": "x"}, id="ok is 1"),
    pytest.param({"ok": "true", "feedback": "x"}, {"blocked": "step", "detail": "x"}, id="ok is the string true"),
    pytest.param({"ok": None, "feedback": "x"}, {"blocked": "step", "detail": "x"}, id="ok is None"),
    pytest.param({"ok": False, "feedback": 0}, {"blocked": "step", "detail": "0"}, id="feedback a falsy non-string"),
    pytest.param({"ok": False}, NO_FEEDBACK, id="feedback missing"),
    pytest.param({"ok": False, "feedback": None}, NO_FEEDBACK, id="feedback None"),
    pytest.param({"ok": False, "feedback": ""}, NO_FEEDBACK, id="feedback empty"),
    pytest.param({"ok": False, "feedback": " \n\t"}, NO_FEEDBACK, id="feedback whitespace only"),
    pytest.param(None, NOTHING, id="None"),
    pytest.param([{"ok": True}], NOTHING, id="a list"),
    pytest.param("ok", NOTHING, id="a string"),
])
def test_step_ok_gate(result, verdict):
    assert step_ok_gate(result) == verdict
```

- [ ] **Step 12: Turn the two registry name tests**

In `tests/modules/workflow/application/logic/test_registry_names.py`:
- add `step_ok_gate,` to the import from `gates` (after `stale_branch_gate,`);
- add `StepResult,` to the import from `results` (after `SpecResult,`);
- in `NAMED_GATES`, add the entry `"step_ok": step_ok_gate,` after `"verification_passed": verification_passed_gate,`;
- in `test_the_predicates_and_results_are_these`, add `"step": StepResult,` after `"resolve": ResolveResult,`.

In `tests/modules/workflow/application/services/test_declared_workflows_service.py`, `test_the_registry_names_exactly_these`, replace the gates and results assertions (lines 198-202) with:

```python
    assert sorted(registry.gates) == [
        "critic_blockers", "exploration_output", "implement_blocked", "merge_completed", "plan_hash", "review",
        "review_blockers", "stale_branch", "step_ok", "verification", "verification_passed"]
    assert sorted(registry.predicates) == ["has_validated_plan"]
    assert sorted(registry.results) == ["critic", "explore", "implement", "plan", "resolve", "review", "spec", "step"]
```

Nothing else in either file changes.

- [ ] **Step 13: Run them and see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/workflow/application/logic/test_gates.py tests/modules/workflow/application/logic/test_registry_names.py tests/modules/workflow/application/services/test_declared_workflows_service.py`
Expected: `ImportError: cannot import name 'step_ok_gate'` for `test_gates.py` and `test_registry_names.py`; `test_the_registry_names_exactly_these` FAILS (no `step_ok`, no `step`).

- [ ] **Step 14: Add `step_ok_gate`**

Append to `unlit/modules/workflow/application/logic/gates.py`:

```python


def step_ok_gate(result: object) -> dict[str, str] | None:
    """``None`` when ``result`` is a mapping whose ``ok`` is exactly ``True``, whatever its ``feedback``; else a blocked
    verdict at ``step``.

    A mapping whose ``ok`` is anything else is blocked with its ``feedback`` as text, stripped, as the detail, or with
    "the step answered ok: false and gave no feedback" when that is empty or the feedback is missing or ``None``. A
    ``result`` that is not a mapping is blocked with "the step returned nothing". It reads nothing but ``result`` and
    never raises.
    """
    if not isinstance(result, Mapping):
        return {"blocked": "step", "detail": "the step returned nothing"}
    if result.get("ok") is True:
        return None
    feedback = result.get("feedback")
    detail = "" if feedback is None else str(feedback).strip()
    return {"blocked": "step", "detail": detail or "the step answered ok: false and gave no feedback"}
```

- [ ] **Step 15: Register the gate and the result**

In `unlit/modules/workflow/application/logic/registry_names.py`:
- add `step_ok_gate,` to the import from `gates` (after `stale_branch_gate,`);
- add `StepResult,` to the import from `results` (after `SpecResult,`);
- in `GATES`, add `"step_ok": step_ok_gate,` after `"plan_hash": plan_hash_gate_adapter,`;
- in `RESULTS`, add `"step": StepResult,` after `"resolve": ResolveResult,`.

Leave both module docstrings and `PREDICATES` as they are.

- [ ] **Step 16: Run them and see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/workflow/application/logic/test_gates.py tests/modules/workflow/application/logic/test_registry_names.py tests/modules/workflow/application/services/`
Expected: all PASS, including the digest pins in `test_declared_workflows_service.py` and `test_task_declared.py`.

#### Cycle C: `read_phase`

- [ ] **Step 17: Write the failing `read_phase` tests**

In `tests/modules/workflow/application/logic/test_read_phase.py`:
- add `import dataclasses` as the first line, and change `from datetime import date` to `from datetime import date, timedelta`;
- after the `REGISTRY = Registry(...)` block (ends at line 45), add:

```python


def run(*args, **kwargs):
    return None


TEXTS_REGISTRY = dataclasses.replace(
    REGISTRY, steps={**REGISTRY.steps, "run": StepEntry(run, {"shell": ("bash", "sh")}, texts=("commands",))})
RUN = {"name": "lint", "step": "run"}
```

- after the constant `NO_GATE = ...` (line 60), add:

```python
PROMPT = "must be a table with path and text"
BOOLEAN = "must be true or false"
```

Then append at the end of the file:

```python
SIX = {
    "prompt": {"path": ".unlit/prompts/review.md", "text": "Review the change.\n"},
    "instructions": "Keep it short.",
    "model": "claude-sonnet-5-5",
    "limit_minutes": 45,
    "blocks": False,
    "notes": ["suite", "diff"],
}


def test_read_phase_reads_what_a_repository_gave_a_step():
    phase, problems = read_phase({**AGENT, **SIX}, REGISTRY, key="")
    assert problems == ()
    assert phase == AgentPhase("explore", "explorer", ("card",), None, prompt="Review the change.\n",
                               instructions="Keep it short.", model="claude-sonnet-5-5", limit=timedelta(minutes=45),
                               blocks=False, notes=("suite", "diff"))
    assert phase.timeout == DEFAULT_AGENT_TIMEOUT


def test_read_phase_accepts_the_edges_of_the_six():
    shortest, _ = read_phase({**AGENT, "limit_minutes": 1, "notes": [], "blocks": True}, REGISTRY, key="")
    longest, _ = read_phase({**AGENT, "limit_minutes": 1440, "timeout_minutes": 50,
                             "instructions": "  padded  "}, REGISTRY, key="")
    assert (shortest.limit, shortest.notes, shortest.blocks, shortest.timeout) == (
        timedelta(minutes=1), (), True, DEFAULT_AGENT_TIMEOUT)
    assert (longest.limit, longest.timeout, longest.instructions) == (
        timedelta(minutes=1440), agent_timeout(50), "  padded  ")


@pytest.mark.parametrize("key, value, message", [
    pytest.param("prompt", ".unlit/prompts/review.md", PROMPT, id="prompt not a table"),
    pytest.param("prompt", {"path": "p.md"}, PROMPT, id="prompt missing text"),
    pytest.param("prompt", {"text": "t"}, PROMPT, id="prompt missing path"),
    pytest.param("prompt", {"path": "p.md", "text": "t", "role": "x"}, PROMPT, id="prompt with a third key"),
    pytest.param("prompt", {"path": "  ", "text": "t"}, PROMPT, id="prompt with a blank path"),
    pytest.param("prompt", {"path": "p.md", "text": "\n"}, PROMPT, id="prompt with a blank text"),
    pytest.param("prompt", {"path": "p.md", "text": 3}, PROMPT, id="prompt text not a string"),
    pytest.param("instructions", "   ", TEXT, id="instructions blank"),
    pytest.param("instructions", ["a"], TEXT, id="instructions not a string"),
    pytest.param("model", 3, TEXT, id="model not a string"),
    pytest.param("model", "", TEXT, id="model empty"),
    pytest.param("limit_minutes", 0, MINUTES, id="limit_minutes 0"),
    pytest.param("limit_minutes", 1441, MINUTES, id="limit_minutes 1441"),
    pytest.param("limit_minutes", True, MINUTES, id="limit_minutes True"),
    pytest.param("limit_minutes", 1.5, MINUTES, id="limit_minutes a float"),
    pytest.param("blocks", "yes", BOOLEAN, id="blocks yes"),
    pytest.param("blocks", 1, BOOLEAN, id="blocks 1"),
    pytest.param("notes", "suite", TEXTS, id="notes not a list"),
    pytest.param("notes", ["suite", ""], TEXTS, id="notes with an empty-string entry"),
    pytest.param("notes", ["suite", 3, ""], TEXTS, id="notes with two bad entries is one problem"),
])
def test_read_phase_refuses_a_bad_repository_key(key, value, message):
    phase, problems = read_phase({**AGENT, key: value}, REGISTRY, key="add[0]")
    assert (phase, pairs(problems)) == (None, ((f"add[0].{key}", message),))


@pytest.mark.parametrize("key", [pytest.param(key, id=key) for key in SIX])
def test_the_six_keys_are_not_keys_of_a_step(key):
    phase, problems = read_phase({**STEP, key: SIX[key]}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, ((key, "is not a key of a step"),))


def test_the_six_keys_come_after_on_fail():
    phase, problems = read_phase(
        {**AGENT, "colour": "red", "notes": "suite", "prompt": 3, "on_fail": "spec"}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (
        ("on_fail", "must be a table"),
        ("prompt", PROMPT),
        ("notes", TEXTS),
        ("colour", "is not a key of an agent phase"),
    ))


def test_a_texts_argument_takes_a_list_of_strings():
    phase, problems = read_phase(
        {**RUN, "args": {"shell": "bash", "commands": ["uv run ruff check", "uv run pytest -q"]}}, TEXTS_REGISTRY, key="")
    assert problems == ()
    assert phase == Step("lint", run, args={"shell": "bash", "commands": ("uv run ruff check", "uv run pytest -q")})
    assert type(phase.args["commands"]) is tuple


@pytest.mark.parametrize("value", [
    pytest.param("uv run pytest -q", id="not a list"),
    pytest.param([], id="an empty list"),
    pytest.param(["uv run pytest -q", "  "], id="a blank entry"),
    pytest.param(["uv run pytest -q", 3], id="an entry not a string"),
])
def test_a_bad_texts_argument_is_one_problem(value):
    phase, problems = read_phase({**RUN, "args": {"commands": value}}, TEXTS_REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (("args.commands", TEXTS),))


def test_an_unknown_argument_lists_the_texts_too():
    phase, problems = read_phase({**RUN, "args": {"speed": 1}}, TEXTS_REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (
        ("args.speed", "is not an argument a declaration may set for this step (it may set: shell, commands)"),))


def test_an_args_argument_beside_texts_is_judged_as_today():
    phase, problems = read_phase({**RUN, "args": {"shell": ["bash"]}}, TEXTS_REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (("args.shell", 'must be one of "bash", "sh"'),))
```

- [ ] **Step 18: Run them and see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py`
Expected: the new tests FAIL (the six keys give `is not a key of an agent phase`; `commands` gives `is not an argument a declaration may set for this step (it may set: shell)`); `test_the_six_keys_are_not_keys_of_a_step` and `test_an_args_argument_beside_texts_is_judged_as_today` already PASS; every existing test still PASSES.

- [ ] **Step 19: Teach `read_phase` the six keys and the `texts` arguments**

In `unlit/modules/workflow/application/logic/read_phase.py`:

Replace the `_AGENT_KEYS` line (line 19) with:

```python
_AGENT_KEYS = ("name", "role", "inputs", "result", "retry", "writes", "timeout_minutes", "gates", "on_fail", "prompt",
               "instructions", "model", "limit_minutes", "blocks", "notes")
```

After `_ON_FAIL_KEYS = ("phase", "max_loops")` (line 23), add:

```python
_PROMPT_KEYS = frozenset({"path", "text"})
```

After `_WRITES = ...` (line 33), add:

```python
_PROMPT = "must be a table with path and text"
_BOOLEAN = "must be true or false"
```

Replace the third paragraph of the `read_phase` docstring (the one beginning `A table with \`step\` is a step`) with:

```python
    A table with `step` is a step, one with `role` an agent phase; neither or both is one problem. Every problem's key is
    `key` joined by `.` to the path inside the table (`add[0].gates[1]`), the path alone when `key` is empty, and `key`
    itself for a problem about the table as a whole. A boolean is never an integer, and an `args` value matches an
    allowed value only with its exact type; an `args` key the step's entry names in `texts` takes a list of one or more
    strings, none blank, read as a tuple. The problems come key by key in the order `name`, `step`, `args`,
    `best_effort`, `when`, `skip_to`, `role`, `inputs`, `result`, `retry`, `writes`, `timeout_minutes`, `gates`,
    `on_fail`, `prompt`, `instructions`, `model`, `limit_minutes`, `blocks`, `notes` (a kind judges only its own keys,
    each at most once), then one per key the kind does not have, in the table's order. A problem about a name the
    registry lacks lists the names it holds, sorted.
```

Replace the loop of `_read_args` (from `may_set = ...` to `return read`, lines 162-170) with:

```python
    may_set = ", ".join((*entry.args, *entry.texts)) or "nothing"
    read: dict[str, Any] = {}
    for k, value in args.items():
        path = _join("args", str(k))
        if k in entry.args:
            if any(type(value) is type(allowed) and value == allowed for allowed in entry.args[k]):
                read[k] = value
            else:
                found.append((path, f"must be one of {', '.join(json.dumps(allowed) for allowed in entry.args[k])}"))
        elif k in entry.texts:
            if _is_filled_list(value):
                read[k] = tuple(value)
            else:
                found.append((path, _TEXTS))
        else:
            found.append((path, f"is not an argument a declaration may set for this step (it may set: {may_set})"))
    return read
```

Also update `_read_args`'s docstring to:

```python
    """The step's `args` as a new dict, a `texts` argument as a tuple; its keys are judged only against a known step's
    entry."""
```

After `_is_text` (lines 82-84), add:

```python
def _is_filled(value: object) -> bool:
    """Whether `value` is a `str` that is not blank once stripped."""
    return isinstance(value, str) and value.strip() != ""


def _is_filled_list(value: object) -> bool:
    """Whether `value` is a list of at least one string, none blank once stripped."""
    return isinstance(value, list) and len(value) > 0 and all(_is_filled(entry) for entry in value)
```

Replace `_read_agent` (lines 227-241) with:

```python
def _read_agent(table: Mapping[Any, Any], name: str, registry: Registry, found: _Found) -> AgentPhase | None:
    """The agent phase `table` describes, or `None` when `found` holds a problem."""
    role = table["role"]
    if not _is_text(role):
        found.append(("role", _TEXT))
    inputs = _read_inputs(table, found)
    result = _lookup(table["result"], registry.results, "result", "result", found) if "result" in table else None
    retry = _read_retry(table, found)
    writes = _read_writes(table, found)
    timeout = _read_timeout(table, found)
    gates = _read_names(table, "gates", registry.gates, "gate", found)
    on_fail = _read_on_fail(table, found)
    prompt = _read_prompt(table, found)
    instructions = _read_filled(table, "instructions", found)
    model = _read_filled(table, "model", found)
    limit = _read_limit(table, found)
    blocks = _read_blocks(table, found)
    notes = _read_notes(table, found)
    if found:
        return None
    return AgentPhase(name, role, inputs, result, gates=gates, retry=retry, writes=writes, timeout=timeout,
                      on_fail=on_fail, prompt=prompt, instructions=instructions, model=model, limit=limit,
                      blocks=blocks, notes=notes)
```

Append at the end of the file:

```python


def _read_prompt(table: Mapping[Any, Any], found: _Found) -> str | None:
    """The text of the agent phase's `prompt` table, as given; `None` when absent or at fault. The table must hold
    exactly `path` and `text`, both strings not blank once stripped."""
    if "prompt" not in table:
        return None
    prompt = table["prompt"]
    if not isinstance(prompt, Mapping) or set(prompt) != _PROMPT_KEYS or not all(_is_filled(v) for v in prompt.values()):
        found.append(("prompt", _PROMPT))
        return None
    return prompt["text"]


def _read_filled(table: Mapping[Any, Any], key: str, found: _Found) -> str | None:
    """The string under `key`, as given, when it is not blank once stripped; `None` when absent or at fault."""
    if key not in table:
        return None
    value = table[key]
    if not _is_filled(value):
        found.append((key, _TEXT))
        return None
    return value


def _read_limit(table: Mapping[Any, Any], found: _Found) -> timedelta | None:
    """The agent phase's launcher time limit from `limit_minutes`; `None` when absent or at fault."""
    if "limit_minutes" not in table:
        return None
    minutes = table["limit_minutes"]
    if not _is_count(minutes, _MINUTES):
        found.append(("limit_minutes", _count_message(_MINUTES)))
        return None
    return timedelta(minutes=minutes)


def _read_blocks(table: Mapping[Any, Any], found: _Found) -> bool:
    """The agent phase's `blocks`; `True` when absent or at fault."""
    blocks = table.get("blocks", True)
    if not isinstance(blocks, bool):
        found.append(("blocks", _BOOLEAN))
        return True
    return blocks


def _read_notes(table: Mapping[Any, Any], found: _Found) -> tuple[str, ...]:
    """The agent phase's `notes` as a tuple, in order, possibly empty; one problem for the whole list at fault."""
    if "notes" not in table:
        return ()
    notes = table["notes"]
    if not isinstance(notes, list) or not all(_is_text(entry) for entry in notes):
        found.append(("notes", _TEXTS))
        return ()
    return tuple(notes)
```

- [ ] **Step 20: Run the `read_phase` tests and see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py tests/modules/workflow/application/logic/test_bundled_workflows.py`
Expected: all PASS, every existing expectation unchanged.

#### Gates and commit

- [ ] **Step 21: Run all three gates**

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green. Then `git status --short` must list only the thirteen files of this task (plus the spec and plan if not yet committed): nothing under `unlit/modules/workflow/adapters/bundles/`, `unlit/bootstrap/` or `tests/scenario/`, and `declared_workflows_service.py` unchanged. A red test other than the ones this task added or turned is a defect of this task's code: stop and report it.

- [ ] **Step 22: Commit**

```bash
git add unlit/modules/workflow/domain/phases.py unlit/modules/workflow/domain/results.py \
        unlit/modules/workflow/domain/declaration.py \
        unlit/modules/workflow/application/logic/gates.py \
        unlit/modules/workflow/application/logic/registry_names.py \
        unlit/modules/workflow/application/logic/read_phase.py \
        tests/modules/workflow/domain/test_phases.py tests/modules/workflow/domain/test_results.py \
        tests/modules/workflow/domain/test_declaration.py \
        tests/modules/workflow/application/logic/test_gates.py \
        tests/modules/workflow/application/logic/test_registry_names.py \
        tests/modules/workflow/application/logic/test_read_phase.py \
        tests/modules/workflow/application/services/test_declared_workflows_service.py
git commit -m "$(cat <<'EOF'
workflow: what a phase carries of a repository, and an own step's answer

AgentPhase carries prompt, instructions, model, limit, blocks and notes, in the
digest only when one is set; StepResult and the step_ok gate join the registry;
StepEntry.texts and read_phase's six agent keys and list arguments.

Turned: test_registry_names.py (NAMED_GATES and RESULTS) and
test_declared_workflows_service.py::test_the_registry_names_exactly_these.

Plan-Hash: <the hash from the docs commit of this plan>
EOF
)"
```

---

## Self-review against the spec

- 3.1 `AgentPhase` six fields, order and defaults, docstring: Step 7; `test_an_agent_phase_defaults_the_six`. `turn_timeout`, `loop_back`, `validate` untouched.
- 3.2 digest: Step 7 (`_repository_fields`); default record unchanged (`test_a_phase_with_none_of_the_six_keeps_its_digest`, `test_a_phase_with_its_defaults_spelled_out_keeps_todays_record`), each field changes it (`test_each_of_the_six_changes_the_digest`), pairwise distinct (`test_the_six_give_six_different_digests`), texts hashed (`test_the_prompt_text_is_hashed_not_written`), exact format (`test_the_six_are_written_after_todays_record`); step record untouched; docstring updated.
- 3.3 `StepResult`: Step 8, verbatim; schema, strictness and required fields in Step 4.
- 3.4 `step_ok_gate`: Step 14; every table row in Step 11; reads only `result`, never raises.
- 3.5 registry: Step 15; the two turns in Step 12; service source unchanged.
- 3.6 `StepEntry.texts`: Step 9; Step 5; no registered step gains `texts`.
- 3.7 `read_phase`: six keys (Step 19, `_read_prompt`, `_read_filled`, `_read_limit`, `_read_blocks`, `_read_notes`), order after `on_fail` (`_AGENT_KEYS` and `_read_agent` order; `test_the_six_keys_come_after_on_fail`), not keys of a step (`test_the_six_keys_are_not_keys_of_a_step`), independent `limit_minutes`/`timeout_minutes` (`test_read_phase_accepts_the_edges_of_the_six`), one problem per key (the multi-bad-entry notes row), `texts` arguments and the `may set` list (`_read_args`), existing messages unchanged (`role`, `inputs[i]`, `skip_to`, `on_fail.phase` still use `_is_text`; `best_effort` still `must be a boolean`); docstring updated.
- 4 error paths: no new exception type.
- 5 must not change: Steps 16 and 21 run the digest pins; Step 21 checks `git status`.
- 6 tests: every listed test is present under the listed name, plus edge tests for Review Focus; the one deviation (a second registry instead of extending `REGISTRY`) is stated above.
- Placeholder scan: the only unfilled value is the `Plan-Hash`, which the docs commit determines after this plan is written.
- Types: `step_ok_gate`, `StepResult`, `StepEntry.texts`, `AgentPhase.limit: timedelta | None`, `_is_filled`, `_is_filled_list` are named the same everywhere they appear.
<!-- task-pipeline: validated -->
