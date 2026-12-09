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
