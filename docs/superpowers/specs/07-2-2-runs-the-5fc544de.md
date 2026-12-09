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
