# 06.2.3 runs: the run row holds its checker

Card `14b02d77-c2dc-4345-b4ea-5a636a12af3b`, subtask of story S2 (`ed6f3b7a`), blocked by 06.2.2 (present in this
checkout: `CheckConfig` in `unlit/modules/runs/domain/models.py`, published in `runs/domain/published.py` and
`runs/contract/__init__.py`).

Parent spec: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (called "M06"
below). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part "06.2.3"
(lines 208-227); this card takes only its `RunConfig` and preflight lines, card 06.2.4 the rest.

## 1. What this card delivers

- `RunConfig` gains `check: CheckConfig | None = None`. A dump of a config whose `check` is `None` has no `check` key,
  in every dump mode; a stored config without the key loads as `None`; one with it round-trips.
- The three preflights (card, story, milestone) take `checks: CheckConfig | None = None` and write it into the
  `RunConfig` of the run they record. A resume through the milestone preflight keeps the run row's own `check`.

Nothing passes `checks` to a preflight after this card (every caller keeps its default), and nothing reads
`RunConfig.check`.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `StartRun.checks` ... "written by the three preflights into `RunConfig.check`" | M06 §7.2, third point (lines 276-277) |
| `RunConfig.check` is `None` by default and a dump of a `RunConfig` whose `check` is `None` has no `check` key. A stored config without the key loads as `None`. This keeps the `run_upsert` event and the stored row of a run with no checker identical to today's | M06 §7.2, fourth point (lines 278-280) |
| A resume keeps the run's recorded checker and reads no profile | M06 §7.2, second point (lines 274-275) |
| A run with no checker configured behaves exactly as today: same phases, digests, events, stored run row, binding table | M06 §1 (lines 30-31) |
| No checker, no difference: "a `RunConfig` dump has no new key; no event is added"; each pinned against a value computed before the change | M06 §9, first point (lines 320-322) |
| The envelope, exit codes, event line and its ten kinds are untouched | M06 §9, second point (line 323) |
| The recordings stay as they are; nothing under `tests/scenario/` is edited; no replay expectation is added | M06 §9, third point (line 325) |
| The tests this milestone turns are the exact pins of a table that grows; any other red test means something is wrong | M06 §9, fourth point (lines 326-331) |
| `runs` tests: "`RunConfig`'s dump with and without `check`" | M06 §10, `tests/modules/runs/` row (line 347) |
| The engine names no checker: no `xarch` under `unlit/` | M06 §1 (lines 27-28) |
| No `--check` flag; phases 07-09 out of scope | M06 §13 (lines 398-404) |

## 3. Observable behavior

### 3.1 `RunConfig.check` (`unlit/modules/runs/domain/models.py`)

- `RunConfig` gains one field, last: `check: CheckConfig | None = None`. Its field docstring states the contract: the
  checker the run runs with; `None` means the run has no checker, and a config without a checker dumps without the
  `check` key.
- `RunConfig().check is None`. `RunConfig.model_validate({})` gives `check is None`.
- **No checker, no key.** For a `RunConfig` whose `check` is `None`, `model_dump()`, `model_dump(mode="json")` and
  `model_dump_json()` hold no `check` key, and hold exactly the eleven keys they hold today, with today's values. The
  same holds where the config is nested: `Run.model_dump(...)`, `Run.model_dump(mode="json", exclude={"stories"})`
  (the `run_upsert` payload) and `Run.model_dump_json()` hold a `config` with no `check` key.
- **A checker, a key.** For a `RunConfig` whose `check` is a `CheckConfig`, every dump holds `check` as an object with
  the three keys `commands`, `max_fixes`, `protected`, and `RunConfig.model_validate(c.model_dump(mode="json")) == c`
  and `RunConfig.model_validate_json(c.model_dump_json()) == c`. The same round trip holds for a `Run` whose config
  has a checker.
- **Stored payloads.** A payload without the `check` key loads with `check is None`; a payload with `"check": null`
  loads with `check is None`; a payload whose `check` breaks a `CheckConfig` rule (for example `{"commands": []}`) or
  carries an unknown key raises `ValidationError`.
- Every other field, default, bound and refusal of `RunConfig` is unchanged; `extra="forbid"` still holds.
- The rule is the model's own, so every site that dumps or stores a config goes through it without change: the
  `run_upsert` payload (`runstore/adapters/db_run_store.py:327`), the stored row
  (`runstore/adapters/db_run_rows.py:52`), the python-mode reads (`db_run_reads.py:50,59`, `db_status_reader.py:83`,
  `db_logs_reader.py:35`), and the load (`run_queries.py:205`). No file under `unlit/modules/runstore/` changes.
- `model_copy` sites (`harness_override.py:16`, `resumed_run.py:22`, `milestone_preflight_service.py:146`) keep the
  config's `check` as it is.

### 3.2 The three preflights (`unlit/modules/runs/application/services/`)

Each of `CardPreflightService.preflight`, `StoryPreflightService.preflight` and `MilestonePreflightService.preflight`
gains a keyword-only parameter `checks: CheckConfig | None = None`, placed right after `max_limit_wait_hours`.

- **Fresh run.** The `RunConfig` of the recorded run (`run_record.config`) has `check == checks`: the given
  `CheckConfig` when one is given, `None` when the argument is omitted. Every other config value is what it is today.
- **Refusals.** Every refusal, its order and its text are unchanged; `checks` is not validated beyond its type and is
  never read before the record is built.
- **Milestone resume.** When `resume_run_id` is given, `run_record.config.check` is the loaded run's own `check`,
  whatever `checks` is (given or omitted): a recorded checker stays, a recorded `None` stays `None`. `checks` is not
  read on a resume, as `max_limit_wait_hours` is not.
- The card and story preflights have no resume path; a card run's resume goes through `resumed_run`
  (`application/logic/resumed_run.py`), whose `model_copy` already keeps the recorded `check` (§3.1).
- `BoardPreflightService` builds no `RunConfig` and is unchanged.
- Each preflight's docstring lists the checker among what the fresh config holds ("... harness timeouts, limit wait
  and checker"); the milestone one also says `checks` is not read on a resume and the loaded run's checker is kept.

### 3.3 No checker, no difference

With no caller passing `checks`, every run's config has `check is None`, so the stored row, the `run_upsert` event,
`unlit status`, `unlit logs`, every envelope and every replay are byte for byte what they are today.

## 4. Where the card, the plan and the code differ

- **The plan's part "06.2.3" also lists `StartRun.checks`, `_arguments`, the run and detach services and
  `unlit/cli/commands/run.py`.** The card assigns those to 06.2.4; this spec follows the card. M06 does not split
  the part, so the two do not conflict.
- **The card says "A resume's preflight keeps the run row's own value"**: only the milestone preflight has a resume
  path (code wins); §3.2 says how a card run's resume keeps it.
- **The existing parametrized test `test_a_run_config_payload_without_a_key_loads_its_default`** deletes a key from
  `RunConfig().model_dump(mode="json")`; that dump has no `check` key, so the test gets no `check` row. Its case is
  `test_a_stored_config_without_the_key_loads` (§5, test 3). No existing test is expected to turn red; any red test
  stops the work.
- **Pydantic version.** `pyproject.toml` allows `pydantic>=2.9`; `Field(exclude_if=...)` exists only from 2.12. The
  "no key when `None`" rule must hold on every allowed version (a model-level wrap serializer does; the plan picks the
  mechanism). It must not change the `RunConfig` dump of any other field.

## 5. Tests (written first; each fails for the right reason, then passes)

All in existing files; `uv run xarch where` gives `tests/modules/runs/domain/` the unit tier and
`tests/modules/runs/application/services/` the integration tier.

| # | File | Tier | Why that tier | Test |
|---|---|---|---|---|
| 1 | `tests/modules/runs/domain/test_models.py` | unit | mirrors `domain/models.py`; builds the record and asks it | `test_a_config_without_a_checker_dumps_without_the_key`: `RunConfig().model_dump(mode="json")` equals the literal `{"max_concurrent_stories": 4, "dry_run": False, "launcher": "direct", "harness_map": {}, "story_id": None, "verify": [], "allow_no_verification": False, "isolation_warning": None, "harness_timeout": None, "harness_timeouts": {}, "max_limit_wait_hours": 0.0}`, and so does `RunConfig().model_dump()`. **Written before any code change and passes before and after**: it is the pin of today's dump (M06 §9). |
| 2 | same | unit | same | `test_a_config_with_a_checker_round_trips`: a `RunConfig(check=CheckConfig(commands=["c1", "c2"], max_fixes=3, protected=["a/"]))`: its json dump holds `"check": {"commands": ["c1", "c2"], "max_fixes": 3, "protected": ["a/"]}`, and loads back equal through `model_validate` of the json dump and `model_validate_json` of `model_dump_json()`. Fails before the code (unknown field). |
| 3 | same | unit | same | `test_a_stored_config_without_the_key_loads`: the literal of test 1 loads through `model_validate` and through `model_validate_json(json.dumps(...))` with `check is None`. Fails before the code (`check` attribute missing). |
| 4 | same | unit | same | `test_a_run_without_a_checker_dumps_its_config_without_the_key`: a minimal `Run`'s `model_dump(mode="json", exclude={"stories"})["config"]`, `model_dump()["config"]` and `json.loads(model_dump_json())["config"]` have no `check` key; a `Run` whose config has a checker holds it and round-trips through `model_validate_json`. Pins the nested dump the `run_upsert` event and the stored row use. |
| 5 | same | unit | same | `test_a_stored_config_with_a_broken_checker_is_refused`: `RunConfig.model_validate({"check": {"commands": []}})` and `{"check": {"commands": ["c"], "x": 1}}` raise `ValidationError`; `{"check": None}` loads `None`. |
| 6 | `tests/modules/runs/application/services/test_card_preflight_service.py` | integration | a service over fakes, the folder's tier | `test_a_card_run_records_its_checker`: `a_rig().run(checks=CHECK).run_record.config.check == CHECK` and `a_rig().run().run_record.config.check is None` (the file's `test_a_card_run_records_its_limit_wait` pattern). |
| 7 | `tests/modules/runs/application/services/test_story_preflight_service.py` | integration | same | `test_a_story_run_records_its_checker`: the same two cases through `rig.run(...)`. |
| 8 | `tests/modules/runs/application/services/test_milestone_preflight_service.py` | integration | same | `test_a_fresh_run_records_its_checker` (given and default, through `rig.fresh(...)`); `test_a_resume_keeps_the_recorded_checker`: a recorded run `a_recorded_run(check=CHECK)` resumed with `checks=OTHER` keeps `CHECK`; `test_a_resume_of_a_run_without_a_checker_stays_without_one`: a recorded run without a checker resumed with `checks=CHECK` gives `None`. |

`CHECK` and `OTHER` are distinct `CheckConfig` values built in each test file. Tests reach no private name, assert
nothing on the wall clock, skip nothing.

After the gates, run `uv run pytest tests/scenario/test_replay_runs.py -q -k "one_card_run or wiring_card_run"` and
report what it printed; it must stay green with no edit under `tests/scenario/`. A replay that differs because of this
card stops the work: M06 §9 expects none.

## 6. Error paths

- A `CheckConfig` that breaks its own rules never reaches a preflight: it cannot be built.
- A stored row whose `check` is malformed fails to load with `ValidationError` from `run_queries.run_config`, as any
  other malformed config does today (its docstring already says so); no new refusal text.
- No preflight gains a refusal.

## 7. Out of scope

- `StartRun.checks`, the controller's `_arguments`, the card/story/milestone/board run services, the detach services,
  `run_flags_service`, `unlit/cli/commands/run.py` (card 06.2.4).
- Anything that reads `RunConfig.check`: the walker, the digests by cap, the check after Integrate (story S3).
- Any change under `unlit/modules/runstore/`, `unlit/bootstrap/`, `tests/scenario/`, the workflow module.
- `docs/project/engine-deviations.md`: this card adds no deviation (M06 §9 names the single one, owned elsewhere).
- A `--check` flag; a `[check]` table in this repository's `unlit.toml`.

## 8. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. No `#` comments; docstrings state
the contract only; `xarch` written nowhere under `unlit/`.

---

# 06.2.3 runs: the run row holds its checker — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `RunConfig` gains `check: CheckConfig | None = None` (absent from every dump when `None`), and the card, story
and milestone preflights take `checks` and record it in the fresh run's config; a milestone resume keeps the loaded run's.

**Architecture:** One field and one model-level wrap serializer on `RunConfig` in `unlit/modules/runs/domain/models.py`
drop the `check` key when it is `None`, so every dump site (runstore included) inherits the rule unchanged. The three
preflight services in `unlit/modules/runs/application/services/` gain a keyword-only `checks` parameter written into
the fresh `RunConfig`; the milestone resume branch never reads it.

**Tech Stack:** Python 3.13, pydantic 2 (`>=2.9` allowed, 2.14.4 locked; `model_serializer(mode="wrap")` exists on
every allowed version, `Field(exclude_if=...)` does not), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/06-2-3-runs-the-run-row-14b02d77.md` (prepended above).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green after every task.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); docstrings state the contract only.
- `xarch` is written nowhere under `unlit/`.
- Nothing under `tests/scenario/`, `unlit/modules/runstore/`, `unlit/bootstrap/` or the workflow module changes.
- No existing test is edited or loosened; any existing test turning red stops the work.
- `RunConfig` with `check is None` dumps exactly the eleven keys it dumps today, in `model_dump()`,
  `model_dump(mode="json")` and `model_dump_json()`, nested or not.
- `checks` is keyword-only, placed right after `max_limit_wait_hours`, default `None`; no caller passes it in this card.
- Line length 140 (`ruff.toml`).

## Review Focus

1. **A milestone resume given a new launcher or a harness override** — `run_record.config.check` is still the recorded
   checker (the resume `model_copy` updates must not drop it). Pinned in Task 2, Step 5
   (`test_a_resume_with_a_launcher_and_a_harness_override_keeps_the_recorded_checker`).
2. **A card run's resume through `resumed_run`** — the recorded checker stays, whatever flags the resume gives.
   Pinned in Task 1, Step 1 (`test_a_resumed_card_run_keeps_its_checker` in `tests/modules/runs/application/logic/test_resumed_run.py`).
3. **A dump with `exclude_none=True` or `exclude={"check"}` of a config that has a checker** — `exclude_none` keeps the
   checker object, `exclude={"check"}` drops it; the serializer must not interfere with pydantic's own include/exclude.
   Pinned in Task 1, Step 1 (`test_a_config_with_a_checker_honours_the_dump_filters`).
4. **A `RunConfig` copied with `model_copy(update={"check": None})`** — its dumps hold no `check` key again (the rule
   reads the value at dump time, not at construction). Pinned in Task 1, Step 1 (same test as 3).
5. **The `run_upsert` payload of a run with a checker** (`Run.model_dump(mode="json", exclude={"stories"})`) — holds the
   checker as a plain JSON object and loads back equal. Pinned in Task 1 test 4.

---

### Task 1: `RunConfig.check` and its dump rule

**Files:**
- Modify: `unlit/modules/runs/domain/models.py` (import line 5; `RunConfig`, after `max_limit_wait_hours` ~line 177)
- Test: `tests/modules/runs/domain/test_models.py` (append at end of file)
- Test: `tests/modules/runs/application/logic/test_resumed_run.py` (append at end of file)

**Interfaces:**
- Consumes: `CheckConfig` (already in `unlit/modules/runs/domain/models.py`, frozen, `extra="forbid"`, fields
  `commands: list[str]` (min 1), `max_fixes: int = 2` (1..5), `protected: list[str] = []`).
- Produces: `RunConfig.check: CheckConfig | None = None`. Every dump of a `RunConfig` whose `check is None` has no
  `check` key.

- [ ] **Step 1: Write the tests (test 1 is the pin of today's dump and passes before the change)**

Append to `tests/modules/runs/domain/test_models.py` (it already imports `json`, `pytest`, `ValidationError`,
`CheckConfig`, `Run`, `RunConfig`, and defines `a_bare_run(**overrides) -> Run` near line 825):

```python
TODAYS_CONFIG_DUMP = {
    "max_concurrent_stories": 4,
    "dry_run": False,
    "launcher": "direct",
    "harness_map": {},
    "story_id": None,
    "verify": [],
    "allow_no_verification": False,
    "isolation_warning": None,
    "harness_timeout": None,
    "harness_timeouts": {},
    "max_limit_wait_hours": 0.0,
}
A_CHECKER = CheckConfig(commands=["c1", "c2"], max_fixes=3, protected=["a/"])
A_CHECKER_DUMP = {"commands": ["c1", "c2"], "max_fixes": 3, "protected": ["a/"]}


def test_a_config_without_a_checker_dumps_without_the_key():
    config = RunConfig()

    assert (config.model_dump(mode="json"), config.model_dump(), json.loads(config.model_dump_json())) == (
        TODAYS_CONFIG_DUMP, TODAYS_CONFIG_DUMP, TODAYS_CONFIG_DUMP,
    )


def test_a_config_with_a_checker_round_trips():
    config = RunConfig(check=A_CHECKER)
    dumped = config.model_dump(mode="json")

    assert dumped == {**TODAYS_CONFIG_DUMP, "check": A_CHECKER_DUMP}
    assert config.model_dump()["check"] == A_CHECKER_DUMP
    assert json.loads(config.model_dump_json())["check"] == A_CHECKER_DUMP
    assert (RunConfig.model_validate(dumped), RunConfig.model_validate_json(config.model_dump_json())) == (config, config)


def test_a_stored_config_without_the_key_loads():
    assert RunConfig().check is None
    assert RunConfig.model_validate({}).check is None
    assert RunConfig.model_validate(TODAYS_CONFIG_DUMP).check is None
    assert RunConfig.model_validate_json(json.dumps(TODAYS_CONFIG_DUMP)).check is None


def test_a_run_without_a_checker_dumps_its_config_without_the_key():
    run = a_bare_run()

    assert "check" not in run.model_dump(mode="json", exclude={"stories"})["config"]
    assert "check" not in run.model_dump()["config"]
    assert "check" not in json.loads(run.model_dump_json())["config"]

    checked = a_bare_run(config=RunConfig(check=A_CHECKER))
    upsert = checked.model_dump(mode="json", exclude={"stories"})

    assert upsert["config"]["check"] == A_CHECKER_DUMP
    assert json.loads(checked.model_dump_json())["config"]["check"] == A_CHECKER_DUMP
    assert Run.model_validate_json(checked.model_dump_json()) == checked
    assert Run.model_validate({**upsert, "stories": []}) == checked


@pytest.mark.parametrize("payload", [
    pytest.param({"check": {"commands": []}}, id="no-command"),
    pytest.param({"check": {"commands": ["c"], "x": 1}}, id="an-unknown-key"),
    pytest.param({"check": {"commands": ["c"], "max_fixes": 6}}, id="max-fixes-six"),
    pytest.param({"check": "uv run pytest -q"}, id="not-an-object"),
])
def test_a_stored_config_with_a_broken_checker_is_refused(payload):
    with pytest.raises(ValidationError):
        RunConfig.model_validate(payload)


def test_a_stored_config_with_a_null_checker_loads_none():
    assert RunConfig.model_validate({"check": None}).check is None
    assert "check" not in RunConfig.model_validate({"check": None}).model_dump(mode="json")


def test_a_config_with_a_checker_honours_the_dump_filters():
    config = RunConfig(check=A_CHECKER)
    cleared = config.model_copy(update={"check": None})

    assert config.model_dump(mode="json", exclude_none=True)["check"] == A_CHECKER_DUMP
    assert "check" not in config.model_dump(mode="json", exclude={"check"})
    assert cleared.model_dump(mode="json") == TODAYS_CONFIG_DUMP
    assert config.model_copy(update={"verify": ["v"]}).check == A_CHECKER
```

Append to `tests/modules/runs/application/logic/test_resumed_run.py` (it already imports `Run`, `RunConfig` from
`unlit.modules.runs.domain.models` and defines `RECORDED`, `recorded_with`, `resumed`); add `CheckConfig` to that import
so it reads `from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig`:

```python
def test_a_resumed_card_run_keeps_its_checker():
    checker = CheckConfig(commands=["c"], max_fixes=4)
    run = recorded_with(check=checker)

    answer = resumed(
        run, commands=("new",), allow_no_verification=True, launcher="direct", isolation_warning="w",
        harness_override=(None, {"review": 60.0}),
    )

    assert answer.config.check == checker
```

- [ ] **Step 2: Run the tests; see the right ones fail**

Run: `timeout 300 uv run pytest tests/modules/runs/domain/test_models.py tests/modules/runs/application/logic/test_resumed_run.py -q`
Expected: `test_a_config_without_a_checker_dumps_without_the_key` PASSES (pin of today). Every other new test FAILS:
`ValidationError ... check  Extra inputs are not permitted` (constructing or loading with `check`) or
`AttributeError: 'RunConfig' object has no attribute 'check'`. The `not-an-object` case of
`test_a_stored_config_with_a_broken_checker_is_refused` and the other parametrized refusals pass already (an extra key
is refused today) — that is expected; they keep the refusal after the change. No pre-existing test fails.

- [ ] **Step 3: Implement the field and the dump rule**

In `unlit/modules/runs/domain/models.py`, change the pydantic import (line 5) to:

```python
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer
```

In `class RunConfig(_Model)`, after the `max_limit_wait_hours` field and its docstring, add:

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

`CheckConfig` is defined above `RunConfig` in the same file, so no forward reference is needed. Do not touch any other
field, `_Model`, or `Run`.

- [ ] **Step 4: Run the tests; see them pass**

Run: `timeout 300 uv run pytest tests/modules/runs/domain/test_models.py tests/modules/runs/application/logic/test_resumed_run.py -q`
Expected: all PASS.

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. In particular `test_a_run_config_payload_without_a_key_loads_its_default` and every runstore test
stay green unchanged. If `xarch check --strict` objects to the private method name or the decorator, read its message
and satisfy the rule without a comment and without loosening it; do not move the rule out of the model.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/models.py tests/modules/runs/domain/test_models.py tests/modules/runs/application/logic/test_resumed_run.py
git commit -m "runs: RunConfig holds the run's checker, and a config without one dumps without the key"
```

---

### Task 2: The three preflights record the checker

**Files:**
- Modify: `unlit/modules/runs/application/services/card_preflight_service.py` (import line 14; signature ~line 42; docstring; `RunConfig(...)` ~line 95)
- Modify: `unlit/modules/runs/application/services/story_preflight_service.py` (import line 12; signature ~line 47; docstring; `RunConfig(...)` ~line 84)
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py` (import line 20; signature ~line 64; docstring; `RunConfig(...)` ~line 128)
- Test: `tests/modules/runs/application/services/test_card_preflight_service.py`
- Test: `tests/modules/runs/application/services/test_story_preflight_service.py`
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py`

**Interfaces:**
- Consumes: `RunConfig.check: CheckConfig | None` (Task 1); `CheckConfig` from `unlit.modules.runs.domain.models`.
- Produces: `CardPreflightService.preflight(..., max_limit_wait_hours: float = 0.0, checks: CheckConfig | None = None)`;
  `StoryPreflightService.preflight(..., max_limit_wait_hours: float = 0.0, checks: CheckConfig | None = None)`;
  `MilestonePreflightService.preflight(..., max_limit_wait_hours: float = 0.0, checks: CheckConfig | None = None, harness_override: HarnessOverride | None = None)`.
  Card 06.2.4 passes `checks=` by keyword.

- [ ] **Step 1: Write the card preflight test**

In `tests/modules/runs/application/services/test_card_preflight_service.py`, change the import
`from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun` to
`from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, StoryRun, SubtaskRun`, add below the
`SUBTASK = a_plan_id(11)` constant:

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

and add right after `test_a_card_run_records_its_limit_wait`:

```python
def test_a_card_run_records_its_checker():
    rig = a_rig()

    pre = rig.run(checks=CHECK)
    default = rig.run()

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)
```

- [ ] **Step 2: Write the story preflight test**

In `tests/modules/runs/application/services/test_story_preflight_service.py`, change
`from unlit.modules.runs.domain.models import Run, RunConfig` to
`from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig`, add below `STORY = a_plan_id(1)`:

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
```

and add right after `test_a_story_run_records_its_limit_wait`:

```python
def test_a_story_run_records_its_checker():
    rig = a_seeded_rig()

    pre = rig.run(checks=CHECK)
    default = rig.run()

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)
```

- [ ] **Step 3: Write the milestone preflight tests**

In `tests/modules/runs/application/services/test_milestone_preflight_service.py`, change
`from unlit.modules.runs.domain.models import Run, RunConfig` to
`from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig`, add below the `REFRESHED = ...` constant:

```python
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
OTHER = CheckConfig(commands=["uv run ruff check"])
```

and add right after `test_a_resume_keeps_the_recorded_limit_wait`:

```python
def test_a_fresh_run_records_its_checker():
    rig = a_seeded_rig()

    pre = rig.fresh(checks=CHECK)
    default = rig.fresh()

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)


def test_a_resume_keeps_the_recorded_checker():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(check=CHECK))

    given = rig.resume(checks=OTHER)
    omitted = rig.resume()

    assert (given.run_record.config.check, omitted.run_record.config.check) == (CHECK, CHECK)


def test_a_resume_of_a_run_without_a_checker_stays_without_one():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run())

    pre = rig.resume(checks=CHECK)

    assert pre.run_record.config.check is None
    assert "check" not in pre.run_record.model_dump(mode="json", exclude={"stories"})["config"]
```

- [ ] **Step 4: Run the three tests; see them fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_card_preflight_service.py tests/modules/runs/application/services/test_story_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py -q -k checker`
Expected: FAIL with `TypeError: ...preflight() got an unexpected keyword argument 'checks'` for the card, story,
fresh-milestone and both resume tests (each passes `checks=`). No other test is selected.

- [ ] **Step 5: Add the Review Focus pin for a resume that changes launcher and timeouts**

In the same milestone test file, right after `test_a_resume_of_a_run_without_a_checker_stays_without_one`:

```python
def test_a_resume_with_a_launcher_and_a_harness_override_keeps_the_recorded_checker():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(check=CHECK))

    pre = rig.resume(
        checks=OTHER, launcher="bwrap", isolation_warning=FALLBACK_WARNING, commands=["uv run pytest -q"],
        harness_override=(None, {"implement": 1200.0}),
    )

    assert (pre.run_record.config.check, pre.run_record.config.launcher, pre.run_record.config.harness_timeouts) == (
        CHECK, "bwrap", {"implement": 1200.0},
    )
```

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_milestone_preflight_service.py -q -k checker`
Expected: FAIL with `TypeError: ... unexpected keyword argument 'checks'`.

- [ ] **Step 6: Implement the card preflight**

In `unlit/modules/runs/application/services/card_preflight_service.py`:

Import line becomes:

```python
from unlit.modules.runs.domain.models import CheckConfig, Launcher, Run, RunConfig, StoryRun, SubtaskRun
```

Signature: after `max_limit_wait_hours: float = 0.0,` add

```python
        checks: CheckConfig | None = None,
```

Docstring: replace the fragment

```
records: the run (`workflow` `task`, no milestone, its config the given suite, opt-out, launcher (`direct`
        when `None`), warning, harness timeouts and limit wait, every other knob its default), the parent's story row at level 0
```

with

```
records: the run (`workflow` `task`, no milestone, its config the given suite, opt-out, launcher (`direct`
        when `None`), warning, harness timeouts, limit wait and checker (`None` when `checks` is not given), every other
        knob its default), the parent's story row at level 0
```

In the `RunConfig(...)` call, after `max_limit_wait_hours=max_limit_wait_hours,` add

```python
                    check=checks,
```

- [ ] **Step 7: Implement the story preflight**

In `unlit/modules/runs/application/services/story_preflight_service.py`:

Import line becomes:

```python
from unlit.modules.runs.domain.models import CheckConfig, Launcher, Run, RunConfig
```

Signature: after `max_limit_wait_hours: float = 0.0,` add

```python
        checks: CheckConfig | None = None,
```

Docstring: replace

```
        with the given suite, opt-out, launcher (`direct` when `None`), warning, harness timeouts and limit wait. The plan holds the
```

with

```
        with the given suite, opt-out, launcher (`direct` when `None`), warning, harness timeouts, limit wait and checker
        (`None` when `checks` is not given). The plan holds the
```

In the `RunConfig(...)` call, after `max_limit_wait_hours=max_limit_wait_hours,` add

```python
                check=checks,
```

- [ ] **Step 8: Implement the milestone preflight**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`:

Import line becomes:

```python
from unlit.modules.runs.domain.models import CheckConfig, Launcher, Run, RunConfig
```

Signature: between `max_limit_wait_hours: float = 0.0,` and `harness_override: HarnessOverride | None = None,` add

```python
        checks: CheckConfig | None = None,
```

Docstring: replace

```
        `started`, with the given suite, opt-out, launcher (`direct` when `None`), warning, harness timeouts and limit
        wait; `harness_override` is not read. A resume runs no git and reads no clock: its record is the loaded run with
```

with

```
        `started`, with the given suite, opt-out, launcher (`direct` when `None`), warning, harness timeouts, limit
        wait and checker (`None` when `checks` is not given); `harness_override` is not read. A resume runs no git and
        reads no clock: its record is the loaded run with
```

and replace

```
        given launcher and warning only when `launcher` is not `None`; `max_limit_wait_hours` is not read on a resume,
        the loaded run's is kept. `resumed` is the loaded run, unchanged.
```

with

```
        given launcher and warning only when `launcher` is not `None`; `max_limit_wait_hours` and `checks` are not read
        on a resume, the loaded run's limit wait and checker are kept. `resumed` is the loaded run, unchanged.
```

In the fresh-run `RunConfig(...)` call, after `max_limit_wait_hours=max_limit_wait_hours,` add

```python
                    check=checks,
```

Do not change the resume branch: its `config` update dict holds only `verify`, `allow_no_verification` and, when a
launcher is given, `launcher` and `isolation_warning`, so the loaded run's `check` is kept by `model_copy`.

- [ ] **Step 9: Run the tests; see them pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_card_preflight_service.py tests/modules/runs/application/services/test_story_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py -q`
Expected: all PASS, including every pre-existing test in the three files.

- [ ] **Step 10: Run the gates and the two replays**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

Run: `timeout 900 uv run pytest tests/scenario/test_replay_runs.py -q -k "one_card_run or wiring_card_run"`
Expected: green, with `git status --short tests/scenario/` empty. Report what it printed. A red replay stops the work.

Run: `grep -rn xarch unlit/ | grep -v "^unlit/.*\.pyc"` and confirm nothing this card added names `xarch`
(`git diff dev -- unlit/ | grep -i xarch` prints nothing).

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runs/application/services/card_preflight_service.py \
  unlit/modules/runs/application/services/story_preflight_service.py \
  unlit/modules/runs/application/services/milestone_preflight_service.py \
  tests/modules/runs/application/services/test_card_preflight_service.py \
  tests/modules/runs/application/services/test_story_preflight_service.py \
  tests/modules/runs/application/services/test_milestone_preflight_service.py
git commit -m "runs: the three preflights record the run's checker, and a resume keeps the recorded one"
```

---

## Self-review against the spec

- §3.1 field, docstring, default, load of `{}` → Task 1 Steps 1/3 (tests 1–3). No-key rule in `model_dump()`,
  `mode="json"`, `model_dump_json()` → test 1 and `test_a_config_with_a_checker_honours_the_dump_filters`. Nested `Run`
  dumps (python, json, `run_upsert` payload) → test 4. Checker round trip, three keys → test 2 and test 4. `null`,
  broken, unknown key → test 5 and `test_a_stored_config_with_a_null_checker_loads_none`. `extra="forbid"` and other
  fields unchanged → test 1 literal plus existing tests. `model_copy` sites → `test_a_resumed_card_run_keeps_its_checker`
  (resumed_run, harness_override), the milestone resume tests (milestone preflight's `model_copy`).
- §3.2 signature placement → Task 2 Steps 6–8. Fresh run given/omitted → tests 6–8. Refusals unchanged → no refusal
  code touched; existing refusal tests stay green. Milestone resume keeps the recorded value or `None` → Step 3 and
  Step 5. Docstrings → Steps 6–8. Board preflight untouched.
- §3.3 / §5 replay check → Task 2 Step 10.
- §4 pydantic version → model-level wrap serializer, available on 2.9+.
- §7 out of scope → no task touches `StartRun`, run services, CLI, runstore, scenario.
- Deviation from §5 numbering: test 5's `{"check": None}` case is its own test
  (`test_a_stored_config_with_a_null_checker_loads_none`) so the parametrized refusal holds only refusals.
<!-- task-pipeline: validated -->
