<!-- The spec this plan implements, prepended in full; the plan follows the line after it. -->

# 07.2.2 runs: the settings resolve the task edits and the run config records them

Card `5fc544de-53f1-4ae3-a8d5-e3f5c4a9e22b`, a subtask of story S2 (`faa91e53`) of milestone M07.

## Sources

- **First design** (`git show m07-spec:docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md`):
  section 8, point 1 (line 292) and point 2 (line 296); the closing paragraph of section 8 (line 309); section 9.2,
  first bullet (line 338); section 12, row f (line 424).
- **First plan** (`git show m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`): Task 8
  (line 569), the settings part only.
- **Revised design** (`git show 2820681f:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`): section 8,
  "A run has one flow" (line 307); section 9, "`profile`" and "`runs`" (lines 350 and 352: these cards stand and carry
  a flow as an opaque mapping); section 11, "No declaration, no difference" (line 374).
- **Revised plan** (`git show 2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`): "Global Constraints"
  (line 40, in particular line 52: a `None` value is left out of `RunConfig`'s dump); card 07.2.2 (line 515):
  *"`profile.task_edits` is now the document of the flow `task`; the card carries it as it is."*
- **The path to mirror** (first design section 12 row f): phase 06's commits `98ee70cb` (`ProfileValues.check`,
  `RecordedSettings.check`) and `a79f51d7` (`RunConfig.check` and its omitting serializer).

## What exists

- `Profile.task_edits` (`unlit/modules/profile/domain/published.py`, a property) answers a new dict
  `{"name": "task", <the keys the file wrote>}`, a loaded prompt inside `step` being `{"path", "text"}`; `None` when
  the profile has no flow `task` or it wrote no key.
- `RunConfig` (`unlit/modules/runs/domain/models.py`) ends with `check: CheckConfig | None = None` and one wrap
  serializer, `_without_an_absent_checker`, that pops `check` when it is `None`.
- `ProfileValues` and `RecordedSettings` (`unlit/modules/runs/domain/settings.py`) each end with `check`.
  `RecordedSettings` has no omitting serializer: its dump lists `check: None`.
- `profile_run_settings._values`, `new_run_settings` and `resumed_run_settings` each carry `check` with no flag.

Nothing named `task_edits` exists under `unlit/modules/runs/` today.

## Behavior

### 1. `RunConfig.task_edits` (first design 8.1, line 292; revised plan line 52)

1. `RunConfig` has a field `task_edits: dict[str, Any] | None = None`: the document of the flow the run walks, as the
   profile handed it, or `None` for a run with no declaration.
2. When `task_edits` is `None`, the key `task_edits` is absent from every dump of the config: `model_dump()`,
   `model_dump(mode="json")`, `model_dump_json()`, and the config nested inside a `Run`'s dump (the `run_upsert`
   event's payload and the stored row). The mechanism is the one that leaves out `check`: the same wrap serializer,
   extended to pop both keys (renamed to fit both, e.g. `_without_absent_values`). A config with neither field set
   dumps exactly `TODAYS_CONFIG_DUMP`.
3. When `task_edits` is a document, it is dumped under `task_edits` as given (nested dicts and lists, strings kept),
   and the dump loads back equal: `RunConfig.model_validate(c.model_dump(mode="json")) == c` and the same through
   `model_dump_json` / `model_validate_json`; the same holds for a `Run` holding that config.
4. A stored payload without the key, or with `"task_edits": null`, loads as `task_edits is None`. A stored row written
   before this card loads unchanged (first design, line 309).
5. `check` and `task_edits` are left out independently: each `None` is popped, each set value kept.
6. `task_edits` is not judged here: any JSON object is accepted. A value that is not an object (a list, a string) is a
   validation error, as pydantic's `dict` type gives it.

### 2. `ProfileValues.task_edits` and `RecordedSettings.task_edits` (first design 9.2, line 338)

1. `ProfileValues.task_edits: Mapping[str, object] | None = None`, after `check`. The class docstring says it is the
   document of the profile's flow `task`, `None` when the profile declares none.
2. `RecordedSettings.task_edits: dict[str, Any] | None = None`, after `check`, with a field docstring: the document of
   the flow the run walks; `None` means the bundled workflow. Its dump lists `task_edits` (as it lists `check: None`):
   `RecordedSettings` gains no serializer. A payload without the key loads as `None`; a dump loads back equal.
3. `SettingFlags` gains nothing: there is no flag and no CLI option.

### 3. The adapter (`unlit/modules/runs/adapters/profile_run_settings.py`)

1. A found profile reports `task_edits=profile.task_edits`: the document when the profile has a flow `task` that
   wrote a key, `None` otherwise. The value is passed on as the property answers it, not rebuilt.
2. A repository with no `unlit.toml` reports `ProfileValues()`, so `task_edits is None`.
3. The class docstring names the task edits among what is reported.

### 4. A new run takes the profile's (`application/logic/new_run_settings.py`)

1. `new_run_settings(flags, profile).task_edits` equals `profile.task_edits` (as a `dict`), whatever the flags: no
   flag, or every flag given.
2. A silent profile gives `None`.
3. The docstring's sentence on what has no flag names the task edits beside the docs folders and the checker.

### 5. A resume keeps the recorded one (`application/logic/resumed_run_settings.py`; first design 8.2, line 296)

1. `resumed_run_settings(recorded, flags).task_edits == recorded.task_edits`, whatever the flags: no flag, or every
   flag given. No profile is read, as today.
2. A recorded `None` stays `None`.
3. The docstring's sentence on what has no flag names the task edits.
4. `application/logic/resumed_run.py` keeps a run's whole `RunConfig` by `model_copy`; a resumed card run keeps its
   `task_edits` with no change to that file (a pin, mirroring `test_a_resumed_card_run_keeps_its_checker`).

### Error paths

- A stored `task_edits` that is not an object: `ValidationError` on load (section 1.6).
- An unknown key beside `task_edits` in `RunConfig` or `RecordedSettings` is still refused (`extra="forbid"`
  unchanged).
- No new refusal, message or exit code.

## Contracts that hold (revised design section 11, line 374)

- With no `[workflow]` table every field this card adds is `None`, so the `RunConfig` dump, the `run_upsert` event and
  the stored run row are byte-for-byte today's. No digest, brief, workflow or bundle file changes.
- Every scenario test the gates run passes unchanged; nothing under `tests/scenario/` is touched.
- Nothing in `unlit/bootstrap/`, `workflow`, `profile` or any `contract/` changes.

## Tests

Tests first. Each new test is written before its code and fails for the right reason (missing attribute or a key
present in the dump), except the pins marked *passes on untouched code*.

| # | Test | File | Tier, and why |
|---|---|---|---|
| 1 | `test_a_config_with_no_edits_dumps_as_it_did`: `RunConfig()` in all three dump modes equals `TODAYS_CONFIG_DUMP` with no `task_edits` key; `RunConfig.model_validate({})`, `model_validate(TODAYS_CONFIG_DUMP)` and `model_validate({"task_edits": None})` give `task_edits is None` | `tests/modules/runs/domain/test_models.py` | unit: a domain record's serialization, no I/O |
| 2 | `test_a_config_with_edits_round_trips`: `RunConfig(task_edits={"name": "task", "remove": ["validate_plan"]})` dumps the document under `task_edits` and loads back equal through `mode="json"` and through JSON | same | unit |
| 3 | `test_a_run_without_edits_dumps_its_config_without_the_key`: the nested config of a `Run`'s dump (upsert shape, `model_dump()`, JSON) has no `task_edits`; a `Run` with edits keeps them and loads back equal | same | unit: the `run_upsert` payload and stored row are this dump |
| 4 | `test_the_checker_and_the_edits_are_left_out_apart`: parametrized over the four combinations of `check`/`task_edits` set or `None`; exactly the set ones appear | same | unit |
| 5 | `test_a_stored_edits_value_that_is_not_an_object_is_refused`: `["x"]` and `"x"` raise `ValidationError` | same | unit |
| 6 | `EVERY_FIELD` gains `task_edits={"name": "task", "remove": ["validate_plan"]}` (round-trip test then covers it); new `test_a_payload_without_edits_loads_with_none` | `tests/modules/runs/domain/test_settings.py` | unit |
| 7 | **Turns:** `test_an_empty_payload_loads_as_the_built_in_defaults` gains `"task_edits": None`; `test_no_flag_and_a_silent_profile_are_all_none` gains `"task_edits"` in the `ProfileValues` keys (the `SettingFlags` tuple is unchanged). Both only add a key, as `98ee70cb` did for `check` | same | unit: these two pins list every field, so a new field must turn them |
| 8 | `test_a_profile_with_a_task_flow_reports_its_edits`: a `Profile` built by `replace(FULL, flows=(("task", {"name": "task", "remove": ["validate_plan"]}),))` reports that document; `test_a_profile_with_no_task_flow_reports_no_edits` (no flows, and a flow named other than `task`); `test_a_missing_profile_has_no_edits` (`found=False` gives `ProfileValues()`) | `tests/modules/runs/adapters/test_profile_run_settings.py` | integration of the adapter over the fake `profile` answer, as the existing rows are |
| 9 | `PROFILE` gains `task_edits`; `test_a_new_run_takes_the_profile_edits` parametrized over no flag and `EVERY_FLAG`; `test_a_silent_profile_gives_no_edits` | `tests/modules/runs/application/logic/test_new_run_settings.py` | unit: pure rule in `application/logic/` |
| 10 | `RECORDED` gains `task_edits`; `test_a_resume_keeps_the_recorded_edits_whatever_the_flags` (no flag, `EVERY_FLAG`); `test_a_run_recorded_without_edits_resumes_without_them` | `tests/modules/runs/application/logic/test_resumed_run_settings.py` | unit: pure rule |
| 11 | `test_a_resumed_card_run_keeps_its_edits` (*passes on untouched code*, a pin) | `tests/modules/runs/application/logic/test_resumed_run.py` | unit: pure rule, mirrors `a79f51d7` |

Existing tests that must keep passing unedited, among them: `test_a_config_without_a_checker_dumps_without_the_key`,
`test_a_config_with_a_checker_round_trips` (its expected dump is `TODAYS_CONFIG_DUMP` plus `check` only),
`test_a_run_without_a_checker_dumps_its_config_without_the_key`, and every existing row of the four settings test
files. Any red test other than the two pins of row 7 means something is wrong: stop and say so.

Neither the card nor the revised plan lists a **Turns** entry for this card. The two pins of row 7 turn all the same,
because each lists every field of its record and the card requires the new field; the only change allowed is adding
that key. The commit message and the report say so.

## Plan handoff

One task suffices (one commit, `runs: the task edits a run starts with and records`, with the card branch's
`Plan-Hash` trailer). Files: modify `unlit/modules/runs/domain/models.py` (import `Any`; field and serializer),
`unlit/modules/runs/domain/settings.py`, `unlit/modules/runs/adapters/profile_run_settings.py`,
`unlit/modules/runs/application/logic/new_run_settings.py`,
`unlit/modules/runs/application/logic/resumed_run_settings.py`; tests in the five files above. No new file.

Global constraints for the planner, verbatim from the card and the revised plan:
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all green.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume` on the real board.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- "A value that is `None`, empty or its default is left out of `RunConfig`'s dump" (revised plan line 52); for this
  card that means `None` only: an empty document is never produced, since `Profile.task_edits` answers `None` for a
  flow that wrote no key.
- Where the code and the plan disagree, the code wins and the commit says so.

Review focus the plan should pin:
1. A config with a checker and no edits still dumps exactly today's checker dump (row 4).
2. The nested config inside the `run_upsert` payload has no `task_edits` key with no declaration (row 3).
3. A document holding a loaded prompt (`{"step": {"x": {"prompt": {"path": "p.md", "text": "…\n"}}}}`) round-trips
   byte for byte, trailing newline kept (extend row 2 with it).
4. Flags never touch the edits, on a new run or a resume (rows 9, 10).
5. A row stored before this card resumes with `task_edits is None` (row 1, `model_validate(TODAYS_CONFIG_DUMP)`).

## Out of scope

- Card 07.2.3: `StartRun.task_edits`, the controller's `_arguments`, the run services and the three preflights that
  write `RunConfig.task_edits`, `unlit/cli/commands/run.py`. After this card nothing writes `RunConfig.task_edits`;
  that is expected.
- Cards 07.3.1 to 07.3.3: the port method `workflow_digests`, `InvalidWorkflowError`, `settle`'s refusal, digests, the
  walk, anything in `workflow` or `bootstrap/`.
- Card 07.3.6: `ProfileValues.flows`, `--workflow`, `flow_name`, the relaunch commands.
- Any change to `profile`, to a digest, to a brief, or under `tests/scenario/`; phases 08 and 09; the revised design's
  sections 14 and 16.

---

# 07.2.2 runs: the settings resolve the task edits and the run config records them Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `RunConfig`, `ProfileValues` and `RecordedSettings` gain `task_edits` (the document of the profile's flow
`task`); the profile adapter reports it, a new run takes the profile's, a resume keeps the recorded one, and a config
without it dumps exactly as today.

**Architecture:** One field on each of three records in `unlit/modules/runs/domain/`; `RunConfig`'s existing wrap
serializer is generalised to pop both `check` and `task_edits` when `None`. The adapter
`profile_run_settings._values` passes `profile.task_edits` on; the two pure rules `new_run_settings` and
`resumed_run_settings` copy it from the profile and from the record respectively. No flag, no CLI option, nothing
writes `RunConfig.task_edits` yet (card 07.2.3).

**Tech Stack:** Python 3.13, pydantic v2, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/07-2-2-runs-the-5fc544de.md` (prepended in full above this line).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all green.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume` on the real board.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- "A value that is `None`, empty or its default is left out of `RunConfig`'s dump" (revised plan line 52); for this
  card that means `None` only: an empty document is never produced, since `Profile.task_edits` answers `None` for a
  flow that wrote no key.
- Where the code and the plan disagree, the code wins and the commit says so.
- Nothing under `tests/scenario/`, `unlit/bootstrap/`, `unlit/modules/workflow/`, `unlit/modules/profile/` or any
  `contract/` changes.
- Never loosen a guard, the profile, a gate or an existing test; the only existing tests that change are the two pins
  of spec row 7, and only by adding the `task_edits` key.

## Review Focus

1. A config with a checker and no edits still dumps exactly today's checker dump (`{**TODAYS_CONFIG_DUMP, "check":
   A_CHECKER_DUMP}`, no `task_edits` key) — pinned by the `checker-only` row of
   `test_the_checker_and_the_edits_are_left_out_apart` (Step 1).
2. The nested config inside the `run_upsert` payload (`run.model_dump(mode="json", exclude={"stories"})["config"]`)
   has no `task_edits` key when the run has no declaration — pinned by
   `test_a_run_without_edits_dumps_its_config_without_the_key` (Step 1).
3. A document holding a loaded prompt (`{"step": {"x": {"prompt": {"path": "p.md", "text": "…\n"}}}}`) round-trips
   byte for byte, trailing newline kept — pinned by the `a-loaded-prompt` row of `test_a_config_with_edits_round_trips`
   (Step 1).
4. Flags never touch the edits, on a new run or a resume — pinned by `test_a_new_run_takes_the_profile_edits` (Step 13)
   and `test_a_resume_keeps_the_recorded_edits_whatever_the_flags` (Step 17), each over no flag and every flag.
5. A row stored before this card resumes with `task_edits is None` — pinned by
   `test_a_config_with_no_edits_dumps_as_it_did` (`RunConfig.model_validate(TODAYS_CONFIG_DUMP).task_edits is None`)
   and `test_a_payload_without_edits_loads_with_none` (Step 5).

## File Structure

No new file. Modified:

| File | Responsibility in this card |
|---|---|
| `unlit/modules/runs/domain/models.py` | `RunConfig.task_edits`; the serializer `_without_absent_values` pops `check` and `task_edits` when `None` |
| `unlit/modules/runs/domain/settings.py` | `ProfileValues.task_edits`, `RecordedSettings.task_edits` |
| `unlit/modules/runs/adapters/profile_run_settings.py` | `_values` reports `profile.task_edits`; class docstring |
| `unlit/modules/runs/application/logic/new_run_settings.py` | the new run takes the profile's edits; docstring |
| `unlit/modules/runs/application/logic/resumed_run_settings.py` | a resume keeps the recorded edits; docstring |
| `tests/modules/runs/domain/test_models.py` | spec rows 1-5 |
| `tests/modules/runs/domain/test_settings.py` | spec rows 6-7 |
| `tests/modules/runs/adapters/test_profile_run_settings.py` | spec row 8 |
| `tests/modules/runs/application/logic/test_new_run_settings.py` | spec row 9 |
| `tests/modules/runs/application/logic/test_resumed_run_settings.py` | spec row 10 |
| `tests/modules/runs/application/logic/test_resumed_run.py` | spec row 11 (a pin) |

One task, one commit (the spec's plan handoff).

---

### Task 1: runs: the task edits a run starts with and records

**Files:**
- Modify: `unlit/modules/runs/domain/models.py:1-3` (imports), `:174-183` (`check` field and serializer)
- Modify: `unlit/modules/runs/domain/settings.py:1-3` (imports), `:22-39` (`ProfileValues`), `:96-97` (after
  `RecordedSettings.check`)
- Modify: `unlit/modules/runs/adapters/profile_run_settings.py:25-36` (`_values`), `:39-45` (class docstring)
- Modify: `unlit/modules/runs/application/logic/new_run_settings.py:34-57`
- Modify: `unlit/modules/runs/application/logic/resumed_run_settings.py:5-28`
- Test: `tests/modules/runs/domain/test_models.py` (append after line 1092, the end of the file)
- Test: `tests/modules/runs/domain/test_settings.py`
- Test: `tests/modules/runs/adapters/test_profile_run_settings.py`
- Test: `tests/modules/runs/application/logic/test_new_run_settings.py`
- Test: `tests/modules/runs/application/logic/test_resumed_run_settings.py`
- Test: `tests/modules/runs/application/logic/test_resumed_run.py`

**Interfaces:**
- Consumes: `Profile.task_edits -> dict[str, object] | None` (a property of
  `unlit.modules.profile.contract.Profile`, from 07.2.4/07.2.5): `{"name": "task", <the keys the file wrote>}` when
  `Profile.flows` holds a flow named `task` that wrote a key other than `name`, else `None`.
- Produces (card 07.2.3 relies on these names and types):
  - `RunConfig.task_edits: dict[str, Any] | None = None`
  - `ProfileValues.task_edits: Mapping[str, object] | None = None` (last field)
  - `RecordedSettings.task_edits: dict[str, Any] | None = None` (last field)
  - `new_run_settings(flags, profile).task_edits` is a `dict` copy of `profile.task_edits`, or `None`
  - `resumed_run_settings(recorded, flags).task_edits == recorded.task_edits`

Before every test run in this task:

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
mkdir -p "$TMPDIR"
```

#### Part A: `RunConfig.task_edits` (spec section 1, rows 1-5)

- [ ] **Step 1: Write the failing tests for `RunConfig`**

Append to the end of `tests/modules/runs/domain/test_models.py` (after
`test_a_config_with_a_checker_honours_the_dump_filters`; `json`, `pytest`, `ValidationError`, `Run`, `RunConfig`,
`TODAYS_CONFIG_DUMP`, `A_CHECKER`, `A_CHECKER_DUMP` and `a_bare_run` are already defined or imported in that file):

```python
AN_EDITS = {"name": "task", "remove": ["validate_plan"]}
A_LOADED_PROMPT_EDITS = {
    "name": "task",
    "steps": ["plan", "changelog"],
    "step": {"changelog": {"after": "plan", "prompt": {"path": "p.md", "text": "Write the changelog.\n"}}},
}


def test_a_config_with_no_edits_dumps_as_it_did():
    config = RunConfig()

    assert (config.model_dump(mode="json"), config.model_dump(), json.loads(config.model_dump_json())) == (
        TODAYS_CONFIG_DUMP, TODAYS_CONFIG_DUMP, TODAYS_CONFIG_DUMP,
    )
    assert "task_edits" not in config.model_dump_json()
    assert (
        RunConfig.model_validate({}).task_edits,
        RunConfig.model_validate(TODAYS_CONFIG_DUMP).task_edits,
        RunConfig.model_validate_json(json.dumps(TODAYS_CONFIG_DUMP)).task_edits,
        RunConfig.model_validate({"task_edits": None}).task_edits,
    ) == (None, None, None, None)
    assert RunConfig.model_validate({"task_edits": None}).model_dump(mode="json") == TODAYS_CONFIG_DUMP


@pytest.mark.parametrize("edits", [
    pytest.param(AN_EDITS, id="a-removal"),
    pytest.param(A_LOADED_PROMPT_EDITS, id="a-loaded-prompt"),
])
def test_a_config_with_edits_round_trips(edits):
    config = RunConfig(task_edits=edits)
    dumped = config.model_dump(mode="json")
    through_json = RunConfig.model_validate_json(config.model_dump_json())

    assert dumped == {**TODAYS_CONFIG_DUMP, "task_edits": edits}
    assert config.model_dump()["task_edits"] == edits
    assert json.loads(config.model_dump_json())["task_edits"] == edits
    assert (RunConfig.model_validate(dumped), through_json) == (config, config)
    assert through_json.task_edits == edits


def test_a_loaded_prompt_keeps_its_text_byte_for_byte():
    config = RunConfig(task_edits=A_LOADED_PROMPT_EDITS)

    loaded = RunConfig.model_validate_json(config.model_dump_json())

    assert loaded.task_edits["step"]["changelog"]["prompt"]["text"] == "Write the changelog.\n"


def test_a_run_without_edits_dumps_its_config_without_the_key():
    run = a_bare_run()

    assert "task_edits" not in run.model_dump(mode="json", exclude={"stories"})["config"]
    assert "task_edits" not in run.model_dump()["config"]
    assert "task_edits" not in json.loads(run.model_dump_json())["config"]

    edited = a_bare_run(config=RunConfig(task_edits=AN_EDITS))
    upsert = edited.model_dump(mode="json", exclude={"stories"})

    assert upsert["config"]["task_edits"] == AN_EDITS
    assert json.loads(edited.model_dump_json())["config"]["task_edits"] == AN_EDITS
    assert Run.model_validate_json(edited.model_dump_json()) == edited
    assert Run.model_validate({**upsert, "stories": []}) == edited


@pytest.mark.parametrize("check, task_edits, expected", [
    pytest.param(None, None, TODAYS_CONFIG_DUMP, id="neither"),
    pytest.param(A_CHECKER, None, {**TODAYS_CONFIG_DUMP, "check": A_CHECKER_DUMP}, id="checker-only"),
    pytest.param(None, AN_EDITS, {**TODAYS_CONFIG_DUMP, "task_edits": AN_EDITS}, id="edits-only"),
    pytest.param(A_CHECKER, AN_EDITS, {**TODAYS_CONFIG_DUMP, "check": A_CHECKER_DUMP, "task_edits": AN_EDITS},
                 id="both"),
])
def test_the_checker_and_the_edits_are_left_out_apart(check, task_edits, expected):
    config = RunConfig(check=check, task_edits=task_edits)

    assert (config.model_dump(mode="json"), config.model_dump(), json.loads(config.model_dump_json())) == (
        expected, expected, expected,
    )


@pytest.mark.parametrize("value", [
    pytest.param(["x"], id="a-list"),
    pytest.param("x", id="a-string"),
])
def test_a_stored_edits_value_that_is_not_an_object_is_refused(value):
    with pytest.raises(ValidationError) as raised:
        RunConfig.model_validate({"task_edits": value})

    assert [error["type"] for error in raised.value.errors()] == ["dict_type"]
```

`test_a_stored_edits_value_that_is_not_an_object_is_refused` checks the error *type*: on untouched code the payload is
refused too, but as `extra_forbidden`, so the test still goes red for the right reason.

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py -k "edits or loaded_prompt"`
Expected: FAIL — `test_a_config_with_no_edits_dumps_as_it_did` with `ValidationError` (`task_edits` extra forbidden)
on `RunConfig.model_validate({"task_edits": None})`; the round-trip, loaded-prompt, run and all four left-out-apart
rows with `ValidationError` `extra_forbidden` (the constructor is given a `task_edits` keyword, `None` included); the
not-an-object rows with `['extra_forbidden'] != ['dict_type']`. Every test of the file not selected by that `-k` is
untouched.

- [ ] **Step 3: Implement `RunConfig.task_edits` and the serializer**

In `unlit/modules/runs/domain/models.py`, change line 3:

```python
from typing import Annotated, Literal
```

to:

```python
from typing import Annotated, Any, Literal
```

Then replace the end of `RunConfig` (currently lines 174-183):

```python
    check: CheckConfig | None = None
    """The checker the run runs with; `None` means the run has no checker. A config without a checker dumps without the
    `check` key in every dump mode, nested or not; a payload without the key, or with `null`, loads as `None`."""

    @model_serializer(mode="wrap")
    def _without_an_absent_checker(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        dumped = handler(self)
        if self.check is None:
            dumped.pop("check", None)
        return dumped
```

with:

```python
    check: CheckConfig | None = None
    """The checker the run runs with; `None` means the run has no checker. A config without a checker dumps without the
    `check` key in every dump mode, nested or not; a payload without the key, or with `null`, loads as `None`."""

    task_edits: dict[str, Any] | None = None
    """The document of the flow the run walks, as the profile handed it; `None` means the run has no declaration. Any
    JSON object is accepted and dumped as given; a value that is not an object is a validation error. A config without
    it dumps without the `task_edits` key in every dump mode, nested or not; a payload without the key, or with `null`,
    loads as `None`."""

    @model_serializer(mode="wrap")
    def _without_absent_values(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        dumped = handler(self)
        for key in ("check", "task_edits"):
            if getattr(self, key) is None:
                dumped.pop(key, None)
        return dumped
```

- [ ] **Step 4: Run the model tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py`
Expected: PASS, every test of the file, the existing checker tests
(`test_a_config_without_a_checker_dumps_without_the_key`, `test_a_config_with_a_checker_round_trips`,
`test_a_run_without_a_checker_dumps_its_config_without_the_key`,
`test_a_config_with_a_checker_honours_the_dump_filters`) included and unedited.

#### Part B: `ProfileValues.task_edits` and `RecordedSettings.task_edits` (spec section 2, rows 6-7)

- [ ] **Step 5: Write the failing settings tests and turn the two pins**

In `tests/modules/runs/domain/test_settings.py`:

(a) Add the edits to `EVERY_FIELD` — replace:

```python
    max_limit_wait_hours=2.5,
    check=CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/architecture/test_rules.py"]),
)
```

with:

```python
    max_limit_wait_hours=2.5,
    check=CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/architecture/test_rules.py"]),
    task_edits={"name": "task", "remove": ["validate_plan"]},
)
```

(b) **Turn** `test_an_empty_payload_loads_as_the_built_in_defaults` by adding one key — replace:

```python
        "max_limit_wait_hours": 0.0,
        "check": None,
    }
```

with:

```python
        "max_limit_wait_hours": 0.0,
        "check": None,
        "task_edits": None,
    }
```

(c) **Turn** `test_no_flag_and_a_silent_profile_are_all_none` by adding one key to the `ProfileValues` tuple only —
replace:

```python
            "specs_dir", "plans_dir", "check",
        )),
```

with:

```python
            "specs_dir", "plans_dir", "check", "task_edits",
        )),
```

The `SettingFlags` tuple of that test is not changed.

(d) Append after `test_a_recorded_check_out_of_bounds_is_refused`:

```python
def test_a_payload_without_edits_loads_with_none():
    stored = EVERY_FIELD.model_dump(mode="json")
    del stored["task_edits"]

    assert (RecordedSettings.model_validate(stored).task_edits, RecordedSettings.model_validate({}).task_edits) == (
        None, None,
    )


def test_recorded_edits_load_back_as_given():
    stored = EVERY_FIELD.model_dump(mode="json")

    assert (stored["task_edits"], RecordedSettings.model_validate(stored).task_edits) == (
        {"name": "task", "remove": ["validate_plan"]}, {"name": "task", "remove": ["validate_plan"]},
    )


@pytest.mark.parametrize("value", [
    pytest.param(["x"], id="a-list"),
    pytest.param("x", id="a-string"),
])
def test_recorded_edits_that_are_not_an_object_are_refused(value):
    with pytest.raises(ValidationError) as raised:
        RecordedSettings.model_validate({"task_edits": value})

    assert [error["type"] for error in raised.value.errors()] == ["dict_type"]
```

- [ ] **Step 6: Run the settings tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/domain/test_settings.py`
Expected: FAIL — collection error: building `EVERY_FIELD` raises `ValidationError` (`task_edits` extra forbidden).

- [ ] **Step 7: Implement the two fields**

In `unlit/modules/runs/domain/settings.py`, change line 3:

```python
from typing import Annotated, Literal
```

to:

```python
from typing import Annotated, Any, Literal
```

Replace the `ProfileValues` docstring and its last field:

```python
    """What a repository's profile sets for a run; a field is `None` when the profile is silent about it.

    `harness_timeout` and `harness_timeouts` are in seconds; `harness_timeouts` is keyed by phase name. `check` is the
    profile's checker, `None` when the profile names no checker command.
    """
```

with:

```python
    """What a repository's profile sets for a run; a field is `None` when the profile is silent about it.

    `harness_timeout` and `harness_timeouts` are in seconds; `harness_timeouts` is keyed by phase name. `check` is the
    profile's checker, `None` when the profile names no checker command. `task_edits` is the document of the
    profile's flow `task`, `None` when the profile declares none.
    """
```

and, in the same class, replace:

```python
    plans_dir: str | None = None
    check: CheckConfig | None = None


@dataclass(frozen=True)
class SettingFlags:
```

with:

```python
    plans_dir: str | None = None
    check: CheckConfig | None = None
    task_edits: Mapping[str, object] | None = None


@dataclass(frozen=True)
class SettingFlags:
```

At the end of `RecordedSettings`, replace:

```python
    check: CheckConfig | None = None
    """The checker the run runs with; `None` means the run has no checker."""
```

with:

```python
    check: CheckConfig | None = None
    """The checker the run runs with; `None` means the run has no checker."""

    task_edits: dict[str, Any] | None = None
    """The document of the flow the run walks; `None` means the bundled workflow."""
```

`SettingFlags` gains nothing.

- [ ] **Step 8: Run the settings and model tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/domain/`
Expected: PASS. The only existing tests whose text changed are the two turned pins of Step 5 (b) and (c).

#### Part C: the adapter (spec section 3, row 8)

- [ ] **Step 9: Write the failing adapter tests**

Append to the end of `tests/modules/runs/adapters/test_profile_run_settings.py` (`replace`, `pytest`, `Checked`,
`FULL`, `REPO`, `StubProfile`, `ProfileRunSettings` and `ProfileValues` are already imported or defined there):

```python
TASK_EDITS = {"name": "task", "remove": ["validate_plan"]}


def test_a_profile_with_a_task_flow_reports_its_edits():
    profile = replace(FULL, flows=(("task", TASK_EDITS),))

    values = ProfileRunSettings(StubProfile(Checked(profile, found=True))).profile_values(REPO)

    assert values.task_edits == {"name": "task", "remove": ["validate_plan"]}


@pytest.mark.parametrize("flows", [
    pytest.param((), id="no-flow"),
    pytest.param((("milestone", {"name": "milestone", "remove": ["validate_plan"]}),), id="a-flow-other-than-task"),
    pytest.param((("task", {"name": "task"}),), id="a-task-flow-that-wrote-no-key"),
])
def test_a_profile_with_no_task_flow_reports_no_edits(flows):
    profile = replace(FULL, flows=flows)

    values = ProfileRunSettings(StubProfile(Checked(profile, found=True))).profile_values(REPO)

    assert values.task_edits is None


def test_a_missing_profile_has_no_edits():
    profile = replace(FULL, flows=(("task", TASK_EDITS),))

    values = ProfileRunSettings(StubProfile(Checked(profile, found=False))).profile_values(REPO)

    assert (values, values.task_edits) == (ProfileValues(), None)
```

- [ ] **Step 10: Run the adapter tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/adapters/test_profile_run_settings.py -k edits`
Expected: FAIL — `test_a_profile_with_a_task_flow_reports_its_edits` with `assert None == {'name': 'task', ...}`
(the field exists since Step 7, the adapter does not fill it). The two `no edits` tests pass already (the field
defaults to `None`); that is expected, they pin the `None` paths.

- [ ] **Step 11: Implement the adapter**

In `unlit/modules/runs/adapters/profile_run_settings.py`, replace in `_values`:

```python
        plans_dir=profile.plans_dir,
        check=_check(profile),
    )
```

with:

```python
        plans_dir=profile.plans_dir,
        check=_check(profile),
        task_edits=profile.task_edits,
    )
```

and replace the class docstring of `ProfileRunSettings`:

```python
    """A repository's profile, read by the `profile` module from `unlit.toml` at the repository's root.

    A found profile reports every value the `profile` module answers for it, its own defaults included; an empty
    `verify.commands` and an empty `harness.timeouts` are reported as silent (`None`), and an empty `check.commands`
    as no checker (`None`), whatever `check.max_fixes` and `check.protected` say. Timeouts are reported as float
    seconds. A repository with no `unlit.toml` reports nothing (`ProfileValues()`).
    """
```

with:

```python
    """A repository's profile, read by the `profile` module from `unlit.toml` at the repository's root.

    A found profile reports every value the `profile` module answers for it, its own defaults included; an empty
    `verify.commands` and an empty `harness.timeouts` are reported as silent (`None`), and an empty `check.commands`
    as no checker (`None`), whatever `check.max_fixes` and `check.protected` say. Timeouts are reported as float
    seconds. The task edits are the document of the profile's flow `task` as the `profile` module answers it, `None`
    when the profile has no flow `task` or it wrote no key. A repository with no `unlit.toml` reports nothing
    (`ProfileValues()`).
    """
```

- [ ] **Step 12: Run the adapter tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/adapters/test_profile_run_settings.py`
Expected: PASS, every test of the file (the existing `every-key` row still expects `ProfileValues(...)` with no
`task_edits`, since `FULL` has no flow).

#### Part D: a new run takes the profile's (spec section 4, row 9)

- [ ] **Step 13: Write the failing new-run tests**

In `tests/modules/runs/application/logic/test_new_run_settings.py`:

(a) Add `from types import MappingProxyType` as the first import line, above `import pytest`, followed by a blank
line:

```python
from types import MappingProxyType

import pytest
```

(b) Add the edits to `PROFILE` — replace:

```python
    check=CheckConfig(commands=["make lint"], max_fixes=3, protected=["tests/a.py"]),
)
"""A profile that sets every value it can, each differently from the flags and the built-in defaults."""
```

with:

```python
    check=CheckConfig(commands=["make lint"], max_fixes=3, protected=["tests/a.py"]),
    task_edits={"name": "task", "remove": ["validate_plan"]},
)
"""A profile that sets every value it can, each differently from the flags and the built-in defaults."""
```

(c) Append at the end of the file:

```python
@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_new_run_takes_the_profile_edits(flags):
    edits = new_run_settings(flags, PROFILE).task_edits

    assert (edits, type(edits)) == ({"name": "task", "remove": ["validate_plan"]}, dict)


def test_edits_given_as_a_read_only_mapping_are_recorded_as_a_dict():
    profile = ProfileValues(task_edits=MappingProxyType({"name": "task", "remove": ["validate_plan"]}))

    edits = new_run_settings(SettingFlags(), profile).task_edits

    assert (edits, type(edits)) == ({"name": "task", "remove": ["validate_plan"]}, dict)


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_silent_profile_gives_no_edits(flags):
    assert new_run_settings(flags, ProfileValues()).task_edits is None
```

- [ ] **Step 14: Run the new-run tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_new_run_settings.py -k edits`
Expected: FAIL — `test_a_new_run_takes_the_profile_edits` (both rows) and
`test_edits_given_as_a_read_only_mapping_are_recorded_as_a_dict` with `None != {...}`. `test_a_silent_profile_gives_no_edits`
passes already; it pins the `None` path.

- [ ] **Step 15: Implement the new-run rule**

In `unlit/modules/runs/application/logic/new_run_settings.py`, in `new_run_settings`, replace the docstring sentence:

```python
    half is and taken whole from one source, never merged. The docs folders and the checker have no flag; the limit
    wait has no profile key. The per-phase map is copied. Raises `ValueError` when a chosen value breaks a
    `RecordedSettings` rule.
```

with:

```python
    half is and taken whole from one source, never merged. The docs folders, the checker and the task edits have no
    flag; the limit wait has no profile key. The per-phase map and the task edits are copied, the edits as a `dict`.
    Raises `ValueError` when a chosen value breaks a `RecordedSettings` rule.
```

and replace the end of the `RecordedSettings(...)` call:

```python
        max_limit_wait_hours=first_given(flags.max_limit_wait_hours, DEFAULT_MAX_LIMIT_WAIT_HOURS),
        check=profile.check,
    )
```

with:

```python
        max_limit_wait_hours=first_given(flags.max_limit_wait_hours, DEFAULT_MAX_LIMIT_WAIT_HOURS),
        check=profile.check,
        task_edits=None if profile.task_edits is None else dict(profile.task_edits),
    )
```

- [ ] **Step 16: Run the new-run tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_new_run_settings.py`
Expected: PASS, every test of the file
(`test_each_value_falls_to_the_built_in_default_when_neither_sets_it` included: `ProfileValues()` gives `None`, the
`RecordedSettings()` default).

#### Part E: a resume keeps the recorded one (spec section 5, rows 10-11)

- [ ] **Step 17: Write the failing resume tests**

In `tests/modules/runs/application/logic/test_resumed_run_settings.py`:

(a) Add the edits to `RECORDED` — replace:

```python
    check=CheckConfig(commands=["make lint"], max_fixes=4, protected=["tests/a.py"]),
)
"""A recorded run whose every value differs from the built-in defaults."""
```

with:

```python
    check=CheckConfig(commands=["make lint"], max_fixes=4, protected=["tests/a.py"]),
    task_edits={"name": "task", "remove": ["validate_plan"]},
)
"""A recorded run whose every value differs from the built-in defaults."""
```

(b) Append at the end of the file:

```python
@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(SettingFlags(verify=("x",)), id="a-verify-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_resume_keeps_the_recorded_edits_whatever_the_flags(flags):
    assert resumed_run_settings(RECORDED, flags).task_edits == {"name": "task", "remove": ["validate_plan"]}


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_run_recorded_without_edits_resumes_without_them(flags):
    recorded = RECORDED.model_copy(update={"task_edits": None})

    assert resumed_run_settings(recorded, flags).task_edits is None
```

- [ ] **Step 18: Run the resume tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_resumed_run_settings.py`
Expected: FAIL — `test_a_resume_keeps_the_recorded_edits_whatever_the_flags` (three rows) with `None != {...}`, and
`test_no_flag_keeps_every_recorded_value` (the resumed settings lose the recorded edits). The rows of
`test_each_given_flag_replaces_its_recorded_value` fail the same way, since `RECORDED.model_copy(...)` keeps the edits
the resume drops; they go green in Step 20 with no edit.

- [ ] **Step 19: Implement the resume rule**

In `unlit/modules/runs/application/logic/resumed_run_settings.py`, replace the docstring sentence:

```python
    half is and then replacing both recorded ones, never merged; the per-phase map is copied. The docs folders and the
    checker have no flag and are always the recorded ones. No profile is read. `recorded` is not changed. Raises
    `ValueError` when a flag breaks a `RecordedSettings` rule.
```

with:

```python
    half is and then replacing both recorded ones, never merged; the per-phase map is copied. The docs folders, the
    checker and the task edits have no flag and are always the recorded ones. No profile is read. `recorded` is not
    changed. Raises `ValueError` when a flag breaks a `RecordedSettings` rule.
```

and replace the end of the `RecordedSettings(...)` call:

```python
        max_limit_wait_hours=first_given(flags.max_limit_wait_hours, recorded.max_limit_wait_hours),
        check=recorded.check,
    )
```

with:

```python
        max_limit_wait_hours=first_given(flags.max_limit_wait_hours, recorded.max_limit_wait_hours),
        check=recorded.check,
        task_edits=recorded.task_edits,
    )
```

- [ ] **Step 20: Run the resume tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_resumed_run_settings.py`
Expected: PASS, every test of the file.

- [ ] **Step 21: Write the pin that a resumed card run keeps its edits**

In `tests/modules/runs/application/logic/test_resumed_run.py`, append after `test_a_resumed_card_run_keeps_its_checker`
(line 78):

```python


def test_a_resumed_card_run_keeps_its_edits():
    edits = {"name": "task", "remove": ["validate_plan"]}
    run = recorded_with(task_edits=edits)

    answer = resumed(
        run, commands=("new",), allow_no_verification=True, launcher="direct", isolation_warning="w",
        harness_override=(None, {"review": 60.0}),
    )

    assert answer.config.task_edits == edits
```

`unlit/modules/runs/application/logic/resumed_run.py` is not changed: it keeps the whole `RunConfig` by `model_copy`.

- [ ] **Step 22: Run the pin**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_resumed_run.py`
Expected: PASS on its first run (a pin; `resumed_run.py` is untouched). If it fails, stop and report: the spec says it
holds with no change to that file.

#### Part F: gates and commit

- [ ] **Step 23: Run the three gates**

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
mkdir -p "$TMPDIR"
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all three green. Any red test other than ones this task added or the two turned pins means something is
wrong: stop and say so. `git status --short` lists only the eleven files of this task (plus the spec and plan files the
workflow commits); nothing under `tests/scenario/`, `unlit/bootstrap/`, `unlit/modules/workflow/`,
`unlit/modules/profile/` or any `contract/`.

Also confirm no `#` comment slipped in:

```bash
git diff -U0 -- unlit tests | grep -E '^\+.*#' | grep -vE '# (noqa|type: ignore|pragma:)' || true
```

Expected: no output.

- [ ] **Step 24: Commit**

The card branch's `Plan-Hash` is the trailer of the docs commit that added this plan; reuse it:

```bash
PLAN_HASH=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/07-2-2-runs-the-5fc544de.md)
test -n "$PLAN_HASH"
git add unlit/modules/runs/domain/models.py unlit/modules/runs/domain/settings.py \
  unlit/modules/runs/adapters/profile_run_settings.py \
  unlit/modules/runs/application/logic/new_run_settings.py \
  unlit/modules/runs/application/logic/resumed_run_settings.py \
  tests/modules/runs/domain/test_models.py tests/modules/runs/domain/test_settings.py \
  tests/modules/runs/adapters/test_profile_run_settings.py \
  tests/modules/runs/application/logic/test_new_run_settings.py \
  tests/modules/runs/application/logic/test_resumed_run_settings.py \
  tests/modules/runs/application/logic/test_resumed_run.py
git commit -F - <<EOF
runs: the task edits a run starts with and records

Two pins turned, each only by adding the new key, as 98ee70cb did for check:
test_an_empty_payload_loads_as_the_built_in_defaults gains "task_edits": None, and
test_no_flag_and_a_silent_profile_are_all_none gains "task_edits" among the ProfileValues keys. Neither the card nor
the revised plan lists them; each lists every field of its record, so the new field turns it.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: $PLAN_HASH
EOF
```

In the report, say the same about the two turned pins.

---

## Self-review against the spec

| Spec item | Where |
|---|---|
| 1.1 `RunConfig.task_edits: dict[str, Any] \| None = None` | Step 3 |
| 1.2 absent from every dump when `None`, nested too; same serializer renamed `_without_absent_values` | Step 3; tests Step 1 (`no_edits_dumps_as_it_did`, `run_without_edits...`) |
| 1.3 dumped as given, loads back equal (config and `Run`) | Step 1 (`round_trips`, `loaded_prompt...`, `run_without_edits...`) |
| 1.4 missing key / `null` / pre-card row loads as `None` | Step 1 (`no_edits_dumps_as_it_did`) |
| 1.5 `check` and `task_edits` left out independently | Step 1 (`left_out_apart`, four rows) |
| 1.6 not an object is a validation error | Step 1 (`not_an_object_is_refused`, `dict_type`) |
| 2.1 `ProfileValues.task_edits`, docstring | Step 7 |
| 2.2 `RecordedSettings.task_edits`, field docstring, dump lists it, no serializer, missing key loads `None`, round-trip | Steps 5, 7 |
| 2.3 `SettingFlags` unchanged | Step 7 (nothing added); Step 5 (c) leaves its tuple |
| 3.1-3.3 adapter passes `profile.task_edits`; missing profile `ProfileValues()`; docstring | Steps 9, 11 |
| 4.1-4.3 new run takes the profile's as a `dict`, any flags; silent gives `None`; docstring | Steps 13, 15 |
| 5.1-5.3 resume keeps recorded, any flags; `None` stays; docstring | Steps 17, 19 |
| 5.4 `resumed_run.py` unchanged, pin | Step 21 |
| Error paths: unknown key still refused | existing `test_an_unknown_key_is_refused` and `extra="forbid"` untouched |
| Contracts: no-declaration dumps byte-for-byte today's; no scenario change | Step 1, Step 23 |
| Tests table rows 1-11 | Steps 1, 5, 9, 13, 17, 21 |
| Turns, said in commit and report | Step 24 |

Placeholder scan: none. Names checked: `AN_EDITS`, `A_LOADED_PROMPT_EDITS`, `TASK_EDITS` are each defined in the file
that uses them; `_without_absent_values` is referenced nowhere else in the code (the old name appears only in the
spec and an old plan under `docs/`).
<!-- task-pipeline: validated -->
