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
