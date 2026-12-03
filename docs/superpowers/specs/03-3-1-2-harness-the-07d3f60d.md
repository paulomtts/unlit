# 03.3.1.2 harness: the adapter interface, the `claude` command line and the registry — spec

Card `07d3f60d`, milestone 3 (`harness`) of phase 03, story S1 (`6e4cca92`, "The harness's inputs and outputs"). Its
sibling in the story is card 03.3.1.1 (`54029bf4`: recognising a usage-limit failure in a log), which is done and is
this card's `blocked_by`.

- Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design*, by line.
- Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`:
  `src/agent_manager/harness/base.py` (91 lines), `src/agent_manager/harness/claude.py` (99),
  `src/agent_manager/harness/registry.py` (27), and `tests/harness/test_base.py` (9 test functions),
  `tests/harness/test_claude.py` (17), `tests/harness/test_registry.py` (3). It is read, never edited, imported or
  installed.

## Intent

The engine launches an agent by asking a **harness adapter** for an argv, handing that argv to a launcher (a later card),
and getting back an **outcome**. This card brings over the three pieces that hold no I/O at all:

1. the interface every adapter has (`HarnessAdapter`), the optional "I can tell a usage-limit hit" capability
   (`LimitReporting`), and the value a finished harness process is reported as (`Outcome`);
2. the one adapter that ships, `ClaudeAdapter`: a dispatch in, the `claude -p` argv out, refusing a dispatch routed to
   another harness or carrying a relative path;
3. the registry: `DEFAULT_HARNESS = "claude"` and `default_adapters()`, a fresh `{name: adapter}` table per call.

Behaviour is `am`'s, unchanged; only the layout changes (design l. 161-162). Two layout changes are forced by this
repository's rules and are the substance of this spec: the dispatch an adapter reads is named inside `harness` (B1),
and `limit_hit` reads the log's text, not the log's path (B4).

## Inherited constraints

| Constraint | Source |
|---|---|
| `harness` is the only place a harness process is started; it owns usage limits | design §6 l. 128-129, l. 145 |
| A module calls another only through an adapter of its own over the other's controller | design §6 l. 135-136 |
| Pure code goes to `domain/` or `application/logic/`; code that touches the outside goes to `adapters/` behind a port; sequences to `application/services/`; failures become results in the controller | design §6 l. 138-140 |
| `harness/limits` (`LimitHit`, `LimitKind`) is a kernel type already; reuse it | design §6 l. 148; card |
| A split may move code, never change what it does | design §6 l. 161-162; card |
| The engine speaks as `unlit` where a person sees text (this source has no `am`, `brd` or `AM_` text: nothing renames) | design §5 l. 112-116; card |
| Tests reshaped into this repository's tiers, in each tier's shape; no private names; nothing exempt; no new tier | design §7 l. 177-181; card |
| The test map: every `am` test against the `unlit` test that proves it, or `left` with the reason; an unproved behaviour is a finding | design §7 l. 186-191; card |
| Recordings of milestone 0 are frozen; nothing under `tests/scenario/` is edited | design §7 l. 192; card; `CLAUDE.md` |
| A port lands in the card whose own code first uses it; this card adds **no** port | card |
| `pydantic` only where the profile allows (`application/logic/` allows no library) | card; `xarch where` |
| No `#` comments in `unlit/` or `tests/`; contract-only docstrings; nothing loosened | card; `CLAUDE.md` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, green at the end of every task | card; `CLAUDE.md` |

## Placement

Every path was checked with `uv run xarch where`; run it again before creating each file. A probe of the planned
shapes (an unused domain `Protocol`, a frozen `Outcome` with `am`'s five fields, a logic file reached only by its unit
test) left `uv run xarch check --strict` clean, including `no-twins` against `runs`' `Attempt` and `Dispatch`.

| File | Part / tier | Holds |
|---|---|---|
| `unlit/modules/harness/domain/adapter.py` | `domain/` | `HarnessDispatch` (Protocol), `HarnessAdapter` (Protocol), `LimitReporting` (Protocol) |
| `unlit/modules/harness/domain/outcome.py` | `domain/` | `Outcome`, a frozen dataclass |
| `unlit/modules/harness/application/logic/claude.py` | `application/logic/` | `COMMAND`, `PROMPT_INSTRUCTION`, `class ClaudeAdapter` |
| `unlit/modules/harness/application/logic/registry.py` | `application/logic/` | `DEFAULT_HARNESS`, `default_adapters()` |
| `tests/modules/harness/domain/test_adapter.py` | unit | the three Protocols |
| `tests/modules/harness/domain/test_outcome.py` | unit | `Outcome` |
| `tests/modules/harness/application/logic/test_claude.py` | unit | `ClaudeAdapter` |
| `tests/modules/harness/application/logic/test_registry.py` | unit | the registry |
| a test helper holding `StubDispatch` (B1), at a path the plan checks with `xarch where` (for example `tests/modules/harness/stub_dispatch.py`; `tests/modules/harness/application/helpers.py` is the precedent for a helper module) | test helper | a frozen dataclass satisfying `HarnessDispatch` |
| `docs/project/engine-test-map/test_base.md`, `test_claude.md`, `test_registry.md` | doc | new maps (B7) |
| `docs/project/engine-test-map/test_claude_limits.md`, `README.md` | doc | updated (B7) |

Why these places:

- `Outcome` and the Protocols are values and interfaces of the module's own things with no I/O: `domain/`. They are
  **not** ports: a Protocol in `application/ports/` needs an application file that names it in the same card (the
  `dead-code` guard) and a `Fake<Port>` (the `stand-ins` guard); nothing in this card calls an adapter. Moving
  `HarnessAdapter` to a port, if ever, is the card that first uses it (the launcher or milestone 4).
- `ClaudeAdapter` is pure (B3) and must call `parse_limit` (B4), which lives in `application/logic/`; `domain/` may
  not import `application/logic/`, so the adapter is logic. The registry builds `ClaudeAdapter` instances, so it sits
  beside it in `application/logic/`. One file per rule: `claude.py`, `registry.py`.
- No `contract/` or `domain/published.py` entry: nothing outside `harness` names these yet. Publishing `Outcome`,
  `DEFAULT_HARNESS` or a build-command use case is the card that gives them an outside caller (milestone 4).

## Behaviour

### B1. `HarnessDispatch` — the dispatch fields an adapter reads (layout change)

`am`'s adapter reads `agent_manager.models.Dispatch`. In `unlit` that record is `runs`' `Dispatch`
(`unlit/modules/runs/domain/models.py:45`, published through `runs/contract`), and `harness` may not import another
module (design l. 135-136). So `harness` names the five fields it reads as a read-only `Protocol` in its own `domain/`,
following the precedent `unlit/modules/workflow/domain/prompt.py`'s `PromptPhase`:

```python
class HarnessDispatch(Protocol):
    @property
    def harness(self) -> str: ...
    @property
    def model(self) -> str: ...
    @property
    def cwd(self) -> Path: ...
    @property
    def prompt_path(self) -> Path: ...
    @property
    def result_path(self) -> Path: ...
```

- `role` and `timeout` are not in it: no adapter reads them (the timeout is the launcher's deadline, B3's "no cwd and
  no timeout" rule).
- `runs`' pydantic `Dispatch` satisfies it structurally, so milestone 4's adapter can hand one over as it is; no
  mapping, no copy, no import of `runs` here. Validation of non-empty `harness`/`model` stays with `runs`' `Dispatch`
  (it is not `harness`'s to repeat).
- Tests build dispatches with a test-side frozen dataclass `StubDispatch(harness, model, cwd, prompt_path,
  result_path)`, defaults `"claude"`, `"sonnet"`, `/repo/wt/9a2524a8`, `/runs/run-1/9a2524a8/implement.1/prompt.md`,
  `/runs/run-1/9a2524a8/implement.1/result.json` (`am`'s `_dispatch()` values, minus `role` and `timeout`);
  `dataclasses.replace` gives the overrides.

### B2. `HarnessAdapter`, `LimitReporting`, `Outcome` (unchanged from `am` `base.py` l. 31-91)

- `HarnessAdapter` is a `typing.Protocol`, **not** `runtime_checkable`, with exactly three members: `name: str`,
  `capabilities: frozenset[str]`, `build_command(self, d: HarnessDispatch) -> list[str]`. An adapter is one by shape;
  nothing inherits from it. `isinstance(x, HarnessAdapter)` raises `TypeError`.
- `LimitReporting` is a `Protocol`, not `runtime_checkable`, with exactly one member, `limit_hit` (signature in B4).
  An adapter that cannot tell a limit hit has no `limit_hit`.
- `Outcome` is a frozen dataclass with exactly the fields, in order, `argv: list[str]`, `exit_code: int | None`,
  `timed_out: bool`, `duration: float`, `stdout_path: Path`; no result payload and no log contents. Its contract: a
  launcher sets `exit_code` to `None` exactly when `timed_out` is true. `Outcome` itself does not check that (as in
  `am`); the launcher card that builds it proves it.
- No `Usage` type exists (there is nothing to bring over; see B7's `left` row).
- No `from __future__ import annotations`: annotations stay objects, so tests read them with
  `typing.get_type_hints`.

### B3. `ClaudeAdapter.build_command(d)` (unchanged from `am` `claude.py` l. 67-99)

Class attributes: `name = "claude"`; `capabilities = frozenset({"bash", "edit"})` (no `browser`). Module constants:
`COMMAND = "claude"`; `PROMPT_INSTRUCTION = "Read {path} and follow the instructions in it exactly. It is your complete
brief for this task."` (byte for byte; the brief of this very phase uses it). `ClaudeAdapter` inherits from nothing
(`ClaudeAdapter.__bases__ == (object,)`).

`build_command(d: HarnessDispatch) -> list[str]`, checks in this order:

1. `d.harness != "claude"` → `ValueError` with the message, verbatim from `am`:
   `dispatch is routed to harness {d.harness!r}, not 'claude': building a 'claude' argv for it would run the wrong
   program against a real worktree`.
2. For each field in the order `cwd`, `prompt_path`, `result_path`: not `Path.is_absolute()` → `ValueError`, verbatim:
   `Dispatch.{field} must be absolute, got {str(path)!r}: the harness starts in the worktree, so a relative path would
   resolve inside it -- and a result file written there gets committed (D4 keeps it outside)`. The first offending
   field wins. (`is_absolute` is a pure check; nothing resolves or touches the disk.)
3. Otherwise returns a new list of plain `str`:
   `["claude", "--model", d.model, "--dangerously-skip-permissions", "-p", PROMPT_INSTRUCTION.format(path=d.prompt_path)]`.

Properties that follow and are tested:

- the model is passed verbatim, even an unknown alias or one that looks like a flag (`--help` stays its own element);
- the prompt is referenced by its path, never opened (a path to a file that does not exist builds the same argv);
- a path with spaces and quotes is not escaped or quoted;
- the argv carries neither `cwd`, `result_path` nor the timeout, nor any of `--cwd`, `--add-dir`, `--directory`, `-C`,
  `--timeout`;
- pure: the same dispatch gives equal argvs, and the dispatch is left unchanged.

The module imports nothing that can start a process: the profile's `uses.never` for `application/logic/` (no
`subprocess`, `shutil`, `os.environ`, ...) and `imports.libraries: none` are what enforce it, under
`uv run xarch check --strict`.

### B4. `ClaudeAdapter.limit_hit(text, now)` (layout change; same answers as `am` `claude.py` l. 63-65)

`am`: `limit_hit(stdout_path, now)` = `read_limit(stdout_path, lambda: now)` = read the log's last 16384 bytes (I/O),
then `parse_limit(text, now)`. In `unlit` the read is already the port `LogTail` and `LimitService.read_limit`
(card `54029bf4`), and `application/logic/` may do no I/O. So:

- `LimitReporting.limit_hit(self, text: str, now: datetime) -> LimitHit | None`: the hit that `text`, the end of a
  harness log, reports; `None` when it reports none. `now` anchors a reset time stated without a date.
- `ClaudeAdapter.limit_hit(text, now)` returns `parse_limit(text, now)`
  (`unlit/modules/harness/application/logic/claude_limits.py`).
- A missing or unreadable log is answered before the adapter is asked: `LogTail.tail` → `None` →
  `HarnessController.read_limit` → `NoLimitReached()` (proved by `test_read_limit.py`'s `unreadable-log` row).
- `LimitService` and `HarnessController` are **not** changed by this card. Routing `LimitService` through the adapter
  registry (choosing the parser by harness name) is milestone 4's call, when a dispatch's harness name reaches it.

This is a layout change, not a deviation: for every log `am`'s `limit_hit(path, now)` and `unlit`'s
`read_limit` → `limit_hit(tail, now)` answer the same. It goes in the map's "Where each name went" and is flagged for
the maintainer; `docs/project/engine-deviations.md` is not changed.

### B5. The registry (unchanged from `am` `registry.py`)

- `DEFAULT_HARNESS = "claude"`: the harness a role with no harness assignment is sent to.
- `default_adapters() -> dict[str, HarnessAdapter]` returns a new dict `{"claude": ClaudeAdapter()}` on every call,
  keyed by each adapter's own `name`; mutating one returned dict changes no later one.
- The registry routes no roles (that is milestone 4's `resolve_target`).

### B6. Deviations

None. The exploration and this spec weighed: the unchecked `Outcome` invariant (left to its producer, as `am` does);
the internal design reference "D4" in the relative-path message (kept verbatim, so milestone 5's replay and any
recorded message match); plain `ValueError` rather than a named domain error (kept: `am`'s callers and messages rely on
`ValueError`, and `unlit/modules/runs/application/logic/short_id.py` is the precedent for a plain `ValueError` from
logic). If the implementer finds an obvious, fixable defect, it is fixed and gets a section in
`docs/project/engine-deviations.md` (the `am` behaviour, the `unlit` behaviour, the `am` test or recording it differs
from, the commit, a line that milestone 5's replay must expect it).

### B7. The test maps

Three new files, laid out as `docs/project/engine-test-map/README.md` and `test_claude_limits.md` are: a `Source:` line
(`am` at `74cc2a0`, `tests/harness/<file>`. Card `07d3f60d`.), `## Findings` (write "None." when there are none),
`## Where each name went`, `## Tests` (columns `am test | verdict | unlit test | note`, rows named
`<am test name>:<line>`, one per `am` test function), and `## Added` with one bullet per added `unlit` test. Abbreviate
test files as the existing maps do (`D`, `O`, `C`, `R`, ...) and every non-`left` row must name a test that exists
(`tests/architecture/test_map_rows_name_real_tests.py`). Test names below are the expected shapes; the plan fixes them.

Where each name went (one table per map, each listing its own source file):

| `am` name | `unlit` place |
|---|---|
| `harness/base.py`: `HarnessAdapter`, `LimitReporting` | `unlit/modules/harness/domain/adapter.py`; `LimitReporting.limit_hit` takes the log's end as text (B4) |
| `harness/base.py`: `Outcome` | `unlit/modules/harness/domain/outcome.py` |
| `models.py`: `Dispatch`, as `build_command` reads it | `HarnessDispatch` in `unlit/modules/harness/domain/adapter.py`, which `runs`' `Dispatch` satisfies (B1) |
| `harness/claude.py`: `COMMAND`, `PROMPT_INSTRUCTION`, `ClaudeAdapter` | `unlit/modules/harness/application/logic/claude.py`; `limit_hit`'s file read is `LogTail`/`LimitService` (B4) |
| `harness/registry.py`: `DEFAULT_HARNESS`, `default_adapters` | `unlit/modules/harness/application/logic/registry.py` |

`test_base.md` (9 rows):

| `am` test | verdict | proved by |
|---|---|---|
| `test_the_protocol_declares_exactly_the_three_members_the_spec_prints` | reshaped | `typing.get_protocol_members(HarnessAdapter)` (public since 3.13) instead of the private `__protocol_attrs__` |
| `test_the_protocol_methods_have_the_signatures_the_spec_prints` | reshaped | `inspect.signature` parameter names `["self", "d"]` plus `typing.get_type_hints`: `d` is `HarnessDispatch`, return `list[str]` |
| `test_a_structural_stub_satisfies_the_adapter_interface` | moved | a test-local stub adapter, `StubDispatch` |
| `test_the_protocol_is_not_runtime_checkable` | moved | |
| `test_usage_is_gone_from_the_adapter_layer` | left | "`Usage` was removed from `am` before the pin and never existed in `unlit`; nothing to prove" |
| `test_outcome_carries_what_the_engine_classifies_on` | moved | |
| `test_a_timed_out_outcome_has_no_exit_code` | moved | |
| `test_outcome_is_frozen` | moved | |
| `test_outcome_carries_no_result_payload_and_no_log_contents` | moved | field names and order via `dataclasses.fields` |

`test_claude.md` (17 rows):

| `am` test | verdict | proved by |
|---|---|---|
| `test_the_adapter_satisfies_the_protocol_structurally` | reshaped | members of `HarnessAdapter` **and** `LimitReporting` via `get_protocol_members`; `__bases__ == (object,)` |
| `test_the_name_is_the_one_key_routing_and_policy_both_use` | reshaped | `C::` name is `"claude"` and is the registry's key, plus `tests/modules/workflow/adapters/test_packaged_role_files.py::test_every_shipped_bundle_pins_its_claude_model` (the `coder` bundle's `default_model.claude == "sonnet"`); `harness` cannot read `workflow`'s role files |
| `test_capabilities_is_a_frozenset_of_non_empty_strings` | moved | |
| `test_build_command_returns_the_whole_expected_argv` | moved | |
| `test_the_argv_is_a_list_of_plain_strings` | moved | |
| `test_the_model_is_passed_through_verbatim` | moved | |
| `test_the_prompt_is_referenced_by_absolute_path_and_never_inlined` | reshaped | unit tier writes no file: a prompt path that does not exist (`/nonexistent/...`) still builds, the argv holds the path, and building never reads it |
| `test_the_argv_carries_no_cwd_and_no_timeout` | reshaped | the dispatch stub has no timeout field, so "`60` not in the argv" becomes "no `--timeout` and no timeout-like flag"; cwd and result path absent as in `am` |
| `test_build_command_is_pure` | moved | `StubDispatch` is frozen; equality before and after replaces `model_dump()` |
| `test_build_command_refuses_a_dispatch_for_another_harness` | moved | `match="codex"` |
| `test_build_command_refuses_a_relative_path` | moved | the same 3 parametrized rows, with ids |
| `test_a_prompt_path_with_spaces_and_quotes_is_not_escaped` | moved | |
| `test_a_model_that_looks_like_a_flag_stays_its_own_argv_element` | moved | |
| `test_the_import_guard_catches_every_spelling_of_launching` | left | "tests `am`'s own AST helper; in `unlit` the profile's `uses.never` and `imports.libraries: none` for `application/logic/`, run by `uv run xarch check --strict`, forbid launching from the adapter" |
| `test_the_import_guard_clears_imports_that_cannot_launch_anything` | left | same reason |
| `test_the_adapter_launches_nothing_itself` | left | same reason; reading the module's source is file I/O, which the unit tier forbids |
| `test_the_adapter_imports_neither_re_nor_math_nor_pydantic` | left | same reason (`imports.libraries: none` forbids `pydantic`); `re` and `math` are not banned by the profile, and banning them was `am`'s history (the removed log scanner), not a behaviour |

`test_registry.md` (3 rows, all `moved`): `test_the_default_table_holds_the_claude_adapter_under_its_own_name`,
`test_the_default_harness_is_the_one_adapter_that_ships`, `test_each_call_returns_a_fresh_table_nobody_else_can_poison`.

Findings: the three new maps have none, unless the implementer finds one. Each entry, if any, ends with what closes it
(`tests/architecture/test_findings_name_their_closing.py`).

`test_claude_limits.md`:

- Finding 1 is closed: rewrite it to say `ClaudeAdapter.limit_hit` takes the log's end as text and is proved by
  `C::test_limit_hit_reports_a_hit_from_a_log_and_nothing_from_a_clean_one` (T16), and a missing log by
  `I::test_read_limit`'s `unreadable-log` row; it ends `Closed by card `07d3f60d`.`
- The row `test_the_adapter_reports_a_hit_from_a_log_and_nothing_from_a_clean_one:130` becomes `reshaped`, naming
  both tests (add `C` to the abbreviations).
- "Where each name went" gains nothing; the `harness/claude.py` row belongs to `test_claude.md`.

`README.md`:

- `## Milestone 3: the files mapped`: three rows (`test_base.md` 9 tests; `test_claude.md` 17; `test_registry.md` 3;
  card `07d3f60d`; `Mapped`, `Left`, `Added` as counted from the maps), and the `test_claude_limits.md` row becomes
  Mapped 10, Left 0, Added as counted; the total row follows.
- `## Milestone 3: findings`: entry 1 ends `Closed by card `07d3f60d`.` instead of the milestone pointer; new
  findings, if any, follow.
- `## Not yet brought over`: owner 3's source row drops `base`, `claude`, `registry` from `harness/{...}.py` (leaving
  `harness/launcher.py`); owner 3's test row `tests/harness/test_{base,claude,launcher,registry}.py` becomes `tests/harness/test_launcher.py`; the
  "Milestone 3 brought over" line adds `harness/base.py`, `harness/claude.py`, `harness/registry.py` in full.
- `test_loader.md` Finding 5 names `harness/claude.py` as milestone 3's caller of the loader. It is not edited: `unlit`'s
  `ClaudeAdapter` does not load role files (see the `test_the_name_is_the_one_key...` row), and the finding's other half
  is milestone 4's.

## Tests

All unit tier: every subject is pure and is proved "by building the object and asking it, or by calling a pure
function from `logic/`" (the unit tier's litmus, `xarch where`). No test touches a file, a clock, a process or a fake;
no test imports a private name; nothing is skipped or marked xfail; `am`'s parametrize rows are kept, each with an id.

| # | Test | File | Proves |
|---|---|---|---|
| T1 | `HarnessAdapter`'s members are exactly `{"name", "capabilities", "build_command"}` (`typing.get_protocol_members`) | `domain/test_adapter.py` | B2 |
| T2 | `build_command`'s parameters are `["self", "d"]`; type hints: `d` is `HarnessDispatch`, return `list[str]` | same | B2, B1 |
| T3 | a structural stub adapter (inherits from nothing) has every member and builds `[name, "--model", d.model, "--result", str(d.result_path)]` from a `StubDispatch`; every word a `str` | same | B2 |
| T4 | `isinstance(stub, HarnessAdapter)` and `isinstance(stub, LimitReporting)` raise `TypeError` | same | B2 |
| T5 | added: `LimitReporting`'s members are exactly `{"limit_hit"}`; `HarnessDispatch`'s are exactly `{"harness", "model", "cwd", "prompt_path", "result_path"}` | same | B1, B2 |
| T6 | `Outcome` carries `argv`, `exit_code`, `timed_out`, `duration`, `stdout_path` as given | `domain/test_outcome.py` | B2 |
| T7 | a timed-out `Outcome` has `exit_code is None` | same | B2 |
| T8 | `Outcome` is a frozen dataclass: assigning raises `dataclasses.FrozenInstanceError` | same | B2 |
| T9 | `Outcome`'s fields are exactly, in order, `argv, exit_code, timed_out, duration, stdout_path` | same | B2 |
| T10 | `ClaudeAdapter` has every member of `HarnessAdapter` and `LimitReporting`; `__bases__ == (object,)`; `build_command` and `limit_hit` callable | `application/logic/test_claude.py` | B3, B4 |
| T11 | `ClaudeAdapter.name == "claude"`; `capabilities == frozenset({"bash", "edit"})`, a frozenset of non-empty strings | same | B3 |
| T12 | the whole argv equals `["claude", "--model", "sonnet", "--dangerously-skip-permissions", "-p", "Read /runs/run-1/9a2524a8/implement.1/prompt.md and follow the instructions in it exactly. It is your complete brief for this task."]`; it is a `list` of `type(word) is str` | same | B3 |
| T13 | the model passes verbatim (`"a-model-that-ships-in-2030"`); `"--help"` gives `argv[:3] == ["claude", "--model", "--help"]` | same | B3 |
| T14 | the prompt is a reference: a non-existent `/nonexistent/prompt.md` builds, `str(path) in argv[-1]`; a path `/runs/run 1/o'brien's plan/prompt.md` appears unescaped (no `\\`, no `"`); no `--cwd`, `--add-dir`, `--directory`, `-C`, `--timeout`; neither `str(d.cwd)` nor `str(d.result_path)` in the joined argv | same | B3 |
| T15 | purity: two calls give equal argvs and the dispatch equals a copy taken before | same | B3 |
| T16 | `limit_hit` reports a hit from a log and nothing from a clean one: `limit_hit("You've hit your session limit · resets 10pm (UTC)\n", NOON_ISH).kind == "session"`; `limit_hit("all fine\n", NOON_ISH) is None`; `limit_hit("", NOON_ISH) is None` (`NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))`, built in the test file: a unit test may not import the integration helpers) | same | B4; closes `test_claude_limits.md` Finding 1 |
| T17 | refusals, one table, `pytest.raises(ValueError, match=...)`: `harness="codex"` → match `codex`; relative `cwd` (`wt/9a2524a8`), `prompt_path` (`prompt.md`), `result_path` (`result.json`) → match the field name | same | B3 checks 1-2 |
| T18 | added: the wrong-harness check wins over a relative path (`harness="codex"`, `cwd=Path("wt")` → match `codex`), and among relative paths the first in order `cwd`, `prompt_path`, `result_path` is named | same | B3 check order |
| T19 | the default table is `{"claude"}`, holding a `ClaudeAdapter` whose `name == "claude"` | `application/logic/test_registry.py` | B5 |
| T20 | `DEFAULT_HARNESS in default_adapters()` | same | B5 |
| T21 | mutating one returned table (`first["claude"] = "not an adapter"`) leaves the next call's `ClaudeAdapter` in place | same | B5 |

## Error paths, summarised

| Input | Answer |
|---|---|
| dispatch with `harness` other than `"claude"` | `ValueError`, message names both harnesses (B3.1) |
| relative `cwd`, `prompt_path` or `result_path` | `ValueError`, message names `Dispatch.<field>` and the path (B3.2); first field in order wins |
| both wrong harness and a relative path | the wrong-harness `ValueError` |
| prompt path that does not exist | not an error: the argv references it; nothing opens it |
| model that is empty or looks like a flag | not checked here; passed through as its own argv element (`runs`' `Dispatch` refuses an empty model) |
| log text with no limit line, or empty | `limit_hit` → `None` |
| missing or unreadable log | never reaches the adapter; `HarnessController.read_limit` → `NoLimitReached()` |

## Out of scope

- The launcher (`harness/launcher.py`) and who builds an `Outcome`, isolation, timeouts, locks, detach, the argv guard,
  the seam recordings: later cards of milestone 3.
- Any port, controller method, command or result for building a command or reading the registry; wiring into
  `unlit/bootstrap/app.py` or a CLI command: no caller exists yet. `HarnessController`, `LimitService`, `LogTail` and
  their tests are unchanged.
- `dispatch.py`'s use of the registry and `limit_hit` (`resolve_target`, the limit check after a failed exit), and
  handing `runs`' `Dispatch` to the adapter: milestone 4 (`workflow`).
- The role files and their `default_model` pins: `workflow`, already proved.
- `unlit/kernel/limits.py`, `docs/project/engine-deviations.md` (B6), anything under `tests/scenario/`.

## Calls flagged for the maintainer

1. **`HarnessDispatch`, a Protocol in `harness/domain/`**, not a copy of `runs`' `Dispatch` and not a dataclass: it
   names only the five fields an adapter reads and lets `runs`' record pass as it is (B1).
2. **`limit_hit(text, now)` instead of `limit_hit(stdout_path, now)`** (B4): the file read stays behind `LogTail`; the
   answers are the same.
3. **`ClaudeAdapter` and the registry in `application/logic/`**, the Protocols and `Outcome` in `domain/`, and no port
   yet (Placement).
4. **Four `am` import-guard tests are `left`** in favour of the profile's own rules for `application/logic/` (B7).

## Hand-off to the planner

Follow `writing-plans.md`. Suggested task cut (each leaves all three gates green):

1. **The interface**: `domain/adapter.py` (`HarnessDispatch`, `HarnessAdapter`, `LimitReporting`),
   `domain/outcome.py`, the `StubDispatch` helper, T1-T9.
2. **The `claude` adapter and the registry**: `application/logic/claude.py`, `application/logic/registry.py`,
   T10-T21.
3. **The maps**: `test_base.md`, `test_claude.md`, `test_registry.md`, the `test_claude_limits.md` and `README.md`
   updates (B7), with the three meta-tests of `tests/architecture/` green.

Global constraints for the plan's header: no `#` comments in `unlit/` or `tests/` (tool directives stay); contract-only
docstrings (no "Design §", card ids, `am` history or D-numbers in docstrings; the D4 text inside the `ValueError`
message is data and stays); absolute imports only (`ruff.toml`); every `datetime` aware (ruff `DTZ`); public functions
annotated; no `from __future__ import annotations` in `domain/adapter.py`; `uv run xarch where <path>` before each new
file; gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

Review focus candidates for the plan: the check order of B3 (T18); an absolute path containing `..` (`/a/../b` is
absolute and accepted, as in `am`); a `PROMPT_INSTRUCTION` byte drift (T12's exact string); `get_type_hints` failing if
an annotation is a string the module cannot resolve; `no-twins` or `dead-code` firing once the real files land (the
probe was clean; if a guard fires, stop and say so, do not rename `am`'s fields or loosen the guard).
