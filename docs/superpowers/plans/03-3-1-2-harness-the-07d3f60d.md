# 03.3.1.2 harness: the adapter interface, the `claude` command line and the registry — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s harness adapter interface (`HarnessAdapter`, `LimitReporting`, `Outcome`), its `claude` adapter (the `claude -p` argv and the usage-limit check) and its adapter registry into the `harness` module, pure and unit-tested, with their test maps.

**Architecture:** The three Protocols (`HarnessDispatch`, `HarnessAdapter`, `LimitReporting`) live in `harness/domain/adapter.py` and `Outcome` in `harness/domain/outcome.py`. The `claude` adapter is the module `harness/application/logic/claude.py` itself: its top-level `name`, `capabilities`, `build_command(d)` and `limit_hit(text, now)` satisfy both Protocols by shape. **This differs from the spec's `class ClaudeAdapter`**: a probe showed that a class with methods in `application/logic/` fails `uv run xarch check --strict` with the `weak` finding `ClaudeAdapter is a class, but logic/ of modules/harness holds functions, records and exceptions (parts.logic.holds)` (a frozen dataclass with methods fails the same way: a record has no methods of its own); `domain/` may hold classes but may not import `parse_limit` from `application/logic/`. A module is an adapter by shape just as a class is, behaviour is `am`'s byte for byte, and the probe of this shape left `--strict` clean. The registry `harness/application/logic/registry.py` maps `"claude"` to that module, in a new dict per call. No port, controller method or wiring is added.

**Tech Stack:** Python 3.13 (`typing.get_protocol_members`, `typing.get_type_hints`, `dataclasses`), pytest, ruff, `xarch` (profile `architecture/unlit/unlit.yaml`).

**Spec:** `docs/superpowers/specs/03-3-1-2-harness-the-07d3f60d.md` (reproduced in full below, before the tasks).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on): no "Design §", card ids, `am` history or D-numbers in docstrings. The "D4" text inside the relative-path `ValueError` message is data and stays.
- Absolute imports only (`ruff.toml`, `TID252`).
- Every `datetime` is aware (ruff `DTZ`).
- Public functions are annotated with a return type (`ANN201`; tests are exempt).
- No `from __future__ import annotations` in `unlit/modules/harness/domain/adapter.py` (or anywhere in this card): tests read annotations with `typing.get_type_hints`.
- `pydantic` is not used: `application/logic/` allows no library; `Outcome` is a plain frozen dataclass.
- Run `uv run xarch where <path>` before creating each new file.
- This card adds no port, no controller method, no command or result, no wiring in `unlit/bootstrap/app.py`. `HarnessController`, `LimitService`, `LogTail` and their tests are not changed.
- `tests/scenario/` is frozen; `unlit/kernel/limits.py` and `docs/project/engine-deviations.md` are not changed (B6: no deviation).
- The pinned `am` checkout `/home/mtts/Code/agent-manager-pin` is read, never edited, imported or installed.
- Never loosen the profile, a guard, a gate or an existing test. If `no-twins`, `dead-code` or `holds` fires once the real files land, stop and say so; do not rename `am`'s fields or loosen the guard.
- Unit tier only: no test touches a file, a clock, a process or a fake; no test imports a private name (`_PATH_FIELDS` stays untested by name); nothing is skipped or marked xfail; every parametrize row has an `id`.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- The full `uv run pytest -q` takes about 3 minutes; run it as `timeout 600 uv run pytest -q`.

## Review Focus

1. **The order of the checks in `build_command`** — a dispatch that is both routed to another harness and carries a relative path must be refused for the harness; among relative paths, `cwd` is named before `prompt_path`, which is named before `result_path`. A person reading the error fixes the first problem first. Pinned by Task 2's `test_the_first_failed_check_is_the_one_reported`.
2. **A harness name that is almost `claude`** (`"Claude"`, `"claude "`) — a typo in a harness assignment must be refused, not silently run as `claude`: the check is exact string equality. Pinned by the `another-case` and `trailing-space` rows of Task 2's `test_build_command_refuses_a_dispatch_for_another_harness`.
3. **An absolute path holding `..`** (`/runs/run-1/../run-2/prompt.md`) — it is absolute, so it is accepted and passed through as written, never resolved (resolving would touch the disk). Pinned by Task 2's `test_an_absolute_path_with_dot_dot_is_accepted_as_it_is`.
4. **A byte drift in `PROMPT_INSTRUCTION` or in an error message** — the brief of this very phase uses the instruction text, and milestone 5's replay compares messages: the whole argv and the whole messages are compared exactly. Pinned by Task 2's `test_build_command_returns_the_whole_expected_argv`, `test_build_command_refuses_a_dispatch_for_another_harness` and `test_build_command_refuses_a_relative_path` (each with `re.escape` of the whole message).
5. **An empty model** — `runs`' `Dispatch` refuses one, but the adapter does not check: it must pass through as its own (empty) argv element, never merge with or drop a neighbour. Pinned by the `empty` row of Task 2's `test_the_model_is_passed_through_verbatim`.

---

# The spec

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

---

# The plan

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/harness/domain/adapter.py` (create) | 1 | `HarnessDispatch`, `HarnessAdapter`, `LimitReporting` (three `typing.Protocol`s, none `runtime_checkable`) |
| `unlit/modules/harness/domain/outcome.py` (create) | 1 | `Outcome`, a frozen dataclass |
| `tests/modules/harness/stub_dispatch.py` (create) | 1 | `StubDispatch`, a frozen dataclass satisfying `HarnessDispatch` (test helper) |
| `tests/modules/harness/domain/test_adapter.py` (create) | 1 | unit tests T1-T5 |
| `tests/modules/harness/domain/test_outcome.py` (create) | 1 | unit tests T6-T9 |
| `unlit/modules/harness/application/logic/claude.py` (create) | 2 | `COMMAND`, `PROMPT_INSTRUCTION`, `name`, `capabilities`, `build_command(d)`, `limit_hit(text, now)`; the module is the `claude` adapter |
| `unlit/modules/harness/application/logic/registry.py` (create) | 2 | `DEFAULT_HARNESS`, `default_adapters()` |
| `tests/modules/harness/application/logic/test_claude.py` (create) | 2 | unit tests T10-T18, plus the `..` path test |
| `tests/modules/harness/application/logic/test_registry.py` (create) | 2 | unit tests T19-T21 |
| `docs/project/engine-test-map/test_base.md` (create) | 3 | map of `am`'s `tests/harness/test_base.py` |
| `docs/project/engine-test-map/test_claude.md` (create) | 3 | map of `am`'s `tests/harness/test_claude.py` |
| `docs/project/engine-test-map/test_registry.md` (create) | 3 | map of `am`'s `tests/harness/test_registry.py` |
| `docs/project/engine-test-map/test_claude_limits.md` (modify) | 3 | Finding 1 closed; row `...:130` reshaped; alias `C` |
| `docs/project/engine-test-map/README.md` (modify) | 3 | milestone 3 table, findings, "Not yet brought over" |

Every test package folder already exists with its `__init__.py` (`tests/modules/harness/`, `tests/modules/harness/domain/`,
`tests/modules/harness/application/`, `tests/modules/harness/application/logic/`); create none.

Name mapping from the spec to this plan (the one change; see **Architecture**):

| Spec | This plan |
|---|---|
| `class ClaudeAdapter` with class attributes `name`, `capabilities` and methods `build_command`, `limit_hit` | the module `unlit.modules.harness.application.logic.claude` with top-level `name`, `capabilities`, `build_command(d)`, `limit_hit(text, now)` |
| `ClaudeAdapter()` (an instance) | `claude` (the module object, `from unlit.modules.harness.application.logic import claude`) |
| `ClaudeAdapter.__bases__ == (object,)` | `isinstance(claude, types.ModuleType)`: a module inherits from no adapter class |
| `default_adapters() == {"claude": ClaudeAdapter()}` | `default_adapters() == {"claude": claude}` |

---

### Task 1: The interface — `HarnessDispatch`, `HarnessAdapter`, `LimitReporting`, `Outcome`

**Files:**
- Create: `unlit/modules/harness/domain/adapter.py`
- Create: `unlit/modules/harness/domain/outcome.py`
- Create: `tests/modules/harness/stub_dispatch.py`
- Test: `tests/modules/harness/domain/test_adapter.py`
- Test: `tests/modules/harness/domain/test_outcome.py`

**Interfaces:**
- Consumes: `unlit.kernel.limits.LimitHit` (existing frozen dataclass `LimitHit(kind, resets_at, raw)`); do not redefine.
- Produces:
  - `unlit.modules.harness.domain.adapter.HarnessDispatch` — Protocol with read-only properties `harness: str`, `model: str`, `cwd: Path`, `prompt_path: Path`, `result_path: Path`.
  - `unlit.modules.harness.domain.adapter.HarnessAdapter` — Protocol with `name: str`, `capabilities: frozenset[str]`, `def build_command(self, d: HarnessDispatch) -> list[str]`.
  - `unlit.modules.harness.domain.adapter.LimitReporting` — Protocol with `def limit_hit(self, text: str, now: datetime) -> LimitHit | None`.
  - `unlit.modules.harness.domain.outcome.Outcome` — frozen dataclass `Outcome(argv: list[str], exit_code: int | None, timed_out: bool, duration: float, stdout_path: Path)`.
  - `tests.modules.harness.stub_dispatch.StubDispatch` — frozen dataclass `StubDispatch(harness="claude", model="sonnet", cwd=Path("/repo/wt/9a2524a8"), prompt_path=Path("/runs/run-1/9a2524a8/implement.1/prompt.md"), result_path=Path("/runs/run-1/9a2524a8/implement.1/result.json"))`; Task 2's tests use it.

- [ ] **Step 1: Check the placements**

Run each and read the output:

```bash
uv run xarch where unlit/modules/harness/domain/adapter.py
uv run xarch where unlit/modules/harness/domain/outcome.py
uv run xarch where tests/modules/harness/stub_dispatch.py
uv run xarch where tests/modules/harness/domain/test_adapter.py
uv run xarch where tests/modules/harness/domain/test_outcome.py
```

Expected: the two source files are `part: domain/ in module 'harness'`, `may import: its own module's domain/, kernel/, kernel/logic/`; `stub_dispatch.py` is `kind: support`; the two tests are `kind: test, unit tier` with `test code: from tests/modules/harness/ only`.

- [ ] **Step 2: Write the test helper `StubDispatch`**

Create `tests/modules/harness/stub_dispatch.py`:

```python
"""A dispatch for harness tests: the five fields an adapter reads, set to one representative `claude` attempt."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class StubDispatch:
    """Satisfies `HarnessDispatch`; `dataclasses.replace` or keyword arguments give the overrides."""

    harness: str = "claude"
    model: str = "sonnet"
    cwd: Path = Path("/repo/wt/9a2524a8")
    prompt_path: Path = Path("/runs/run-1/9a2524a8/implement.1/prompt.md")
    result_path: Path = Path("/runs/run-1/9a2524a8/implement.1/result.json")
```

- [ ] **Step 3: Write the failing tests for the Protocols**

Create `tests/modules/harness/domain/test_adapter.py`:

```python
import inspect
import typing
from datetime import datetime

import pytest

from tests.modules.harness.stub_dispatch import StubDispatch
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.domain.adapter import HarnessAdapter, HarnessDispatch, LimitReporting


class StubAdapter:
    """The smallest thing that is a `HarnessAdapter`, by shape alone: it inherits from nothing."""

    name = "stub"
    capabilities = frozenset({"browser"})

    def build_command(self, d: HarnessDispatch) -> list[str]:
        return [self.name, "--model", d.model, "--result", str(d.result_path)]


def test_the_adapter_protocol_declares_exactly_three_members():
    assert typing.get_protocol_members(HarnessAdapter) == {"name", "capabilities", "build_command"}


def test_build_command_takes_a_harness_dispatch_and_returns_a_list_of_strings():
    assert list(inspect.signature(HarnessAdapter.build_command).parameters) == ["self", "d"]
    assert typing.get_type_hints(HarnessAdapter.build_command) == {"d": HarnessDispatch, "return": list[str]}


def test_a_structural_stub_satisfies_the_adapter_interface():
    adapter = StubAdapter()

    for member in typing.get_protocol_members(HarnessAdapter):
        assert hasattr(adapter, member), member
    assert StubAdapter.__bases__ == (object,)
    assert adapter.name == "stub"
    assert adapter.capabilities == frozenset({"browser"})
    argv = adapter.build_command(StubDispatch(model="opus"))
    assert argv == ["stub", "--model", "opus", "--result", "/runs/run-1/9a2524a8/implement.1/result.json"]
    assert all(type(word) is str for word in argv)


@pytest.mark.parametrize("protocol", [
    pytest.param(HarnessAdapter, id="harness-adapter"),
    pytest.param(LimitReporting, id="limit-reporting"),
    pytest.param(HarnessDispatch, id="harness-dispatch"),
])
def test_the_protocols_are_not_runtime_checkable(protocol):
    with pytest.raises(TypeError):
        isinstance(StubAdapter(), protocol)


def test_limit_reporting_and_the_dispatch_declare_exactly_their_members():
    assert typing.get_protocol_members(LimitReporting) == {"limit_hit"}
    assert list(inspect.signature(LimitReporting.limit_hit).parameters) == ["self", "text", "now"]
    assert typing.get_type_hints(LimitReporting.limit_hit) == {"text": str, "now": datetime, "return": LimitHit | None}
    assert typing.get_protocol_members(HarnessDispatch) == {"harness", "model", "cwd", "prompt_path", "result_path"}
```

- [ ] **Step 4: Write the failing tests for `Outcome`**

Create `tests/modules/harness/domain/test_outcome.py`:

```python
import dataclasses
import typing
from pathlib import Path

import pytest

from unlit.modules.harness.domain.outcome import Outcome

LOG = Path("/runs/run-1/9a2524a8/implement.1/stdout.log")


def test_outcome_carries_what_the_engine_classifies_on():
    outcome = Outcome(argv=["claude", "-p"], exit_code=0, timed_out=False, duration=12.5, stdout_path=LOG)

    assert outcome.argv == ["claude", "-p"]
    assert outcome.exit_code == 0
    assert outcome.timed_out is False
    assert outcome.duration == 12.5
    assert outcome.stdout_path == LOG


def test_a_timed_out_outcome_has_no_exit_code():
    outcome = Outcome(argv=["claude", "-p"], exit_code=None, timed_out=True, duration=1800.0, stdout_path=LOG)

    assert outcome.timed_out is True
    assert outcome.exit_code is None


def test_outcome_is_frozen():
    outcome = Outcome(argv=["claude"], exit_code=1, timed_out=False, duration=0.5, stdout_path=LOG)

    assert dataclasses.is_dataclass(outcome)
    with pytest.raises(dataclasses.FrozenInstanceError):
        outcome.exit_code = 0


def test_outcome_carries_no_result_payload_and_no_log_contents():
    assert [field.name for field in dataclasses.fields(Outcome)] == ["argv", "exit_code", "timed_out", "duration", "stdout_path"]
    assert typing.get_type_hints(Outcome) == {
        "argv": list[str], "exit_code": int | None, "timed_out": bool, "duration": float, "stdout_path": Path,
    }
```

- [ ] **Step 5: Run the tests to see them fail**

Run: `uv run pytest -q tests/modules/harness/domain/test_adapter.py tests/modules/harness/domain/test_outcome.py`
Expected: FAIL, both files at collection: `ModuleNotFoundError: No module named 'unlit.modules.harness.domain.adapter'` and `... 'unlit.modules.harness.domain.outcome'`.

- [ ] **Step 6: Write the Protocols**

Create `unlit/modules/harness/domain/adapter.py`:

```python
"""The interface every harness adapter has, the optional limit-reporting capability, and the dispatch fields they read."""

from datetime import datetime
from pathlib import Path
from typing import Protocol

from unlit.kernel.limits import LimitHit


class HarnessDispatch(Protocol):
    """The five fields of one dispatch an adapter reads; any object with them, read-only, is one."""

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


class HarnessAdapter(Protocol):
    """What every harness adapter provides. An adapter is one by shape alone; `isinstance` cannot check it.

    `name` is the harness name a dispatch is routed by; `capabilities` is what the harness can do; `build_command`
    returns the argv for one attempt, a list of strings and never a shell string.
    """

    name: str
    capabilities: frozenset[str]

    def build_command(self, d: HarnessDispatch) -> list[str]: ...


class LimitReporting(Protocol):
    """The optional capability of an adapter that can tell a usage-limit hit; an adapter that cannot has no `limit_hit`."""

    def limit_hit(self, text: str, now: datetime) -> LimitHit | None:
        """The hit `text`, the end of a harness log, reports; `None` when it reports none.

        `now` anchors a reset time stated without a date.
        """
        ...
```

- [ ] **Step 7: Write `Outcome`**

Create `unlit/modules/harness/domain/outcome.py`:

```python
"""What one finished harness process is reported as."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Outcome:
    """One finished harness process, before anything classifies it.

    `argv` is what ran; `duration` is in seconds; `stdout_path` is the log the process wrote. The launcher that builds
    an `Outcome` sets `exit_code` to `None` exactly when `timed_out` is true. It holds no result payload and no log
    contents.
    """

    argv: list[str]
    exit_code: int | None
    timed_out: bool
    duration: float
    stdout_path: Path
```

- [ ] **Step 8: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/harness/domain/test_adapter.py tests/modules/harness/domain/test_outcome.py`
Expected: PASS, 11 passed (5 test functions in `test_adapter.py`, one of them with 3 rows; 4 in `test_outcome.py`).

- [ ] **Step 9: Run the three gates**

```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green; `xarch` prints `OK: no violations` and no `strict:` line. If `no-twins` (against `runs`' `Dispatch` or `Attempt`), `dead-code` or `holds` fires, stop and report it; do not rename a field or loosen a guard.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/harness/domain/adapter.py unlit/modules/harness/domain/outcome.py \
  tests/modules/harness/stub_dispatch.py tests/modules/harness/domain/test_adapter.py \
  tests/modules/harness/domain/test_outcome.py
git commit -m "harness: the adapter interface and Outcome (card 07d3f60d)"
```

---

### Task 2: The `claude` adapter and the registry

**Files:**
- Create: `unlit/modules/harness/application/logic/claude.py`
- Create: `unlit/modules/harness/application/logic/registry.py`
- Test: `tests/modules/harness/application/logic/test_claude.py`
- Test: `tests/modules/harness/application/logic/test_registry.py`

**Interfaces:**
- Consumes:
  - `unlit.modules.harness.domain.adapter.HarnessDispatch`, `HarnessAdapter`, `LimitReporting` (Task 1).
  - `tests.modules.harness.stub_dispatch.StubDispatch` (Task 1).
  - `unlit.modules.harness.application.logic.claude_limits.parse_limit(text: str, now: datetime) -> LimitHit | None` (existing).
  - `unlit.kernel.limits.LimitHit` (existing).
- Produces (milestone 4 will call these):
  - module `unlit.modules.harness.application.logic.claude`, which satisfies `HarnessAdapter` and `LimitReporting`: `COMMAND = "claude"`, `PROMPT_INSTRUCTION: str`, `name = "claude"`, `capabilities = frozenset({"bash", "edit"})`, `build_command(d: HarnessDispatch) -> list[str]`, `limit_hit(text: str, now: datetime) -> LimitHit | None`.
  - `unlit.modules.harness.application.logic.registry.DEFAULT_HARNESS = "claude"` and `default_adapters() -> dict[str, HarnessAdapter]`.

- [ ] **Step 1: Check the placements**

```bash
uv run xarch where unlit/modules/harness/application/logic/claude.py
uv run xarch where unlit/modules/harness/application/logic/registry.py
uv run xarch where tests/modules/harness/application/logic/test_claude.py
uv run xarch where tests/modules/harness/application/logic/test_registry.py
```

Expected: the two source files are `part: application/logic/ in module 'harness'`, `libraries: none`, `may import: its own module's application/logic/ and domain/, kernel/, kernel/logic/`; the two tests are unit tier.

Know before writing: the profile's `parts.logic.holds` lets `application/logic/` hold functions, immutable records (classes with no methods of their own) and exceptions, but not a class with methods. That is why the adapter is the module itself and not a `class ClaudeAdapter`. Do not write a class here.

- [ ] **Step 2: Write the failing tests for the `claude` adapter**

Create `tests/modules/harness/application/logic/test_claude.py`:

```python
import dataclasses
import re
import types
import typing
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from tests.modules.harness.stub_dispatch import StubDispatch
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.application.logic import claude
from unlit.modules.harness.domain.adapter import HarnessAdapter, LimitReporting

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))

EXPECTED_PROMPT_ARGUMENT = (
    "Read /runs/run-1/9a2524a8/implement.1/prompt.md and follow the instructions in it exactly."
    " It is your complete brief for this task."
)


def _wrong_harness(harness: str) -> str:
    return (f"dispatch is routed to harness {harness!r}, not 'claude': building a 'claude' argv for it would run the wrong"
            " program against a real worktree")


def _relative(field: str, path: Path) -> str:
    return (f"Dispatch.{field} must be absolute, got {str(path)!r}: the harness starts in the worktree, so a relative path"
            " would resolve inside it -- and a result file written there gets committed (D4 keeps it outside)")


def test_the_adapter_satisfies_both_protocols_structurally():
    members = typing.get_protocol_members(HarnessAdapter) | typing.get_protocol_members(LimitReporting)

    for member in members:
        assert hasattr(claude, member), member
    assert isinstance(claude, types.ModuleType)
    assert callable(claude.build_command)
    assert callable(claude.limit_hit)


def test_the_name_is_the_one_key_routing_and_policy_both_use():
    assert claude.name == "claude"
    assert claude.build_command(StubDispatch(harness=claude.name))[0] == "claude"


def test_capabilities_is_a_frozenset_of_non_empty_strings():
    assert isinstance(claude.capabilities, frozenset)
    assert claude.capabilities
    for capability in claude.capabilities:
        assert isinstance(capability, str) and capability.strip()
    assert claude.capabilities == frozenset({"bash", "edit"})


def test_build_command_returns_the_whole_expected_argv():
    assert claude.build_command(StubDispatch()) == [
        "claude",
        "--model",
        "sonnet",
        "--dangerously-skip-permissions",
        "-p",
        EXPECTED_PROMPT_ARGUMENT,
    ]


def test_the_argv_is_a_list_of_plain_strings():
    argv = claude.build_command(StubDispatch())

    assert type(argv) is list
    for word in argv:
        assert type(word) is str


@pytest.mark.parametrize("model", [
    pytest.param("a-model-that-ships-in-2030", id="unknown-alias"),
    pytest.param("", id="empty"),
])
def test_the_model_is_passed_through_verbatim(model):
    argv = claude.build_command(StubDispatch(model=model))

    assert argv[argv.index("--model") + 1] == model
    assert len(argv) == 6


def test_the_prompt_is_referenced_by_path_and_never_opened():
    prompt = Path("/nonexistent/prompt.md")

    argv = claude.build_command(StubDispatch(prompt_path=prompt))

    assert str(prompt) in argv[-1]
    assert argv[-1] == claude.PROMPT_INSTRUCTION.format(path=prompt)


def test_the_argv_carries_no_cwd_and_no_timeout():
    d = StubDispatch()

    argv = claude.build_command(d)

    joined = " ".join(argv)
    for forbidden in ("--cwd", "--add-dir", "--directory", "-C", "--timeout"):
        assert forbidden not in argv
    assert str(d.cwd) not in joined
    assert str(d.result_path) not in joined


def test_build_command_is_pure():
    d = StubDispatch()
    before = dataclasses.replace(d)

    first = claude.build_command(d)
    second = claude.build_command(d)

    assert first == second
    assert first is not second
    assert d == before


@pytest.mark.parametrize("harness", [
    pytest.param("codex", id="another-harness"),
    pytest.param("Claude", id="another-case"),
    pytest.param("claude ", id="trailing-space"),
])
def test_build_command_refuses_a_dispatch_for_another_harness(harness):
    with pytest.raises(ValueError, match=re.escape(_wrong_harness(harness))):
        claude.build_command(StubDispatch(harness=harness))


@pytest.mark.parametrize("field, value", [
    pytest.param("cwd", Path("wt/9a2524a8"), id="cwd"),
    pytest.param("prompt_path", Path("prompt.md"), id="prompt-path"),
    pytest.param("result_path", Path("result.json"), id="result-path"),
])
def test_build_command_refuses_a_relative_path(field, value):
    with pytest.raises(ValueError, match=re.escape(_relative(field, value))):
        claude.build_command(StubDispatch(**{field: value}))


@pytest.mark.parametrize("overrides, message", [
    pytest.param({"harness": "codex", "cwd": Path("wt")}, _wrong_harness("codex"), id="wrong-harness-before-relative-cwd"),
    pytest.param({"cwd": Path("wt"), "prompt_path": Path("prompt.md"), "result_path": Path("result.json")},
                 _relative("cwd", Path("wt")), id="cwd-before-prompt-path-and-result-path"),
    pytest.param({"prompt_path": Path("prompt.md"), "result_path": Path("result.json")},
                 _relative("prompt_path", Path("prompt.md")), id="prompt-path-before-result-path"),
])
def test_the_first_failed_check_is_the_one_reported(overrides, message):
    with pytest.raises(ValueError, match=re.escape(message)):
        claude.build_command(StubDispatch(**overrides))


def test_an_absolute_path_with_dot_dot_is_accepted_as_it_is():
    prompt = Path("/runs/run-1/../run-2/prompt.md")

    argv = claude.build_command(StubDispatch(cwd=Path("/repo/wt/../wt-2"), prompt_path=prompt))

    assert argv[-1] == claude.PROMPT_INSTRUCTION.format(path="/runs/run-1/../run-2/prompt.md")


def test_a_prompt_path_with_spaces_and_quotes_is_not_escaped():
    weird = Path("/runs/run 1/o'brien's plan/prompt.md")

    argv = claude.build_command(StubDispatch(prompt_path=weird))

    assert str(weird) in argv[-1]
    assert "\\" not in argv[-1]
    assert '"' not in argv[-1]


def test_a_model_that_looks_like_a_flag_stays_its_own_argv_element():
    argv = claude.build_command(StubDispatch(model="--help"))

    assert argv[:3] == ["claude", "--model", "--help"]
    assert len(argv) == 6


def test_limit_hit_reports_a_hit_from_a_log_and_nothing_from_a_clean_one():
    line = "You've hit your session limit · resets 10pm (UTC)"

    assert claude.limit_hit(line + "\n", NOON_ISH) == LimitHit("session", datetime(2026, 10, 7, 22, 0, tzinfo=UTC), line)
    assert claude.limit_hit("all fine\n", NOON_ISH) is None
    assert claude.limit_hit("", NOON_ISH) is None
```

- [ ] **Step 3: Write the failing tests for the registry**

Create `tests/modules/harness/application/logic/test_registry.py`:

```python
from unlit.modules.harness.application.logic import claude, registry


def test_the_default_table_holds_the_claude_adapter_under_its_own_name():
    adapters = registry.default_adapters()

    assert set(adapters) == {"claude"}
    assert adapters["claude"] is claude
    assert adapters["claude"].name == "claude"


def test_the_default_harness_is_the_one_adapter_that_ships():
    assert registry.DEFAULT_HARNESS == "claude"
    assert registry.DEFAULT_HARNESS in registry.default_adapters()


def test_each_call_returns_a_fresh_table_nobody_else_can_poison():
    first = registry.default_adapters()
    first["claude"] = "not an adapter"

    second = registry.default_adapters()

    assert second is not first
    assert second["claude"] is claude
```

- [ ] **Step 4: Run the tests to see them fail**

Run: `uv run pytest -q tests/modules/harness/application/logic/test_claude.py tests/modules/harness/application/logic/test_registry.py`
Expected: FAIL, both files at collection: `ImportError: cannot import name 'claude' from 'unlit.modules.harness.application.logic'`.

- [ ] **Step 5: Write the `claude` adapter**

Create `unlit/modules/harness/application/logic/claude.py`:

```python
"""The `claude` harness adapter: one dispatch in, one `claude -p` argv out.

The module itself is the adapter: its `name`, `capabilities`, `build_command` and `limit_hit` satisfy `HarnessAdapter`
and `LimitReporting`.
"""

from datetime import datetime

from unlit.kernel.limits import LimitHit
from unlit.modules.harness.application.logic.claude_limits import parse_limit
from unlit.modules.harness.domain.adapter import HarnessDispatch

COMMAND = "claude"
"""The executable, a bare name resolved on `PATH` by whoever runs the argv."""

PROMPT_INSTRUCTION = "Read {path} and follow the instructions in it exactly. It is your complete brief for this task."
"""The `-p` argument, formatted with the prompt file's `path`: the prompt is referenced, never inlined."""

name = "claude"
"""The harness name a dispatch is routed by, and this adapter's key in the registry."""

capabilities = frozenset({"bash", "edit"})
"""What the harness can do: run commands and edit files. It does not claim `browser`."""

_PATH_FIELDS = ("cwd", "prompt_path", "result_path")


def build_command(d: HarnessDispatch) -> list[str]:
    """The argv for one attempt at `d`: a new list of plain strings. Reads no file, clock or process.

    Raises `ValueError` when `d.harness` is not exactly `name`; else when `d.cwd`, `d.prompt_path` or `d.result_path`,
    checked in that order, is not absolute, naming the first such field and its path. An absolute path is passed as
    written, never resolved.
    """
    if d.harness != name:
        raise ValueError(
            f"dispatch is routed to harness {d.harness!r}, not {name!r}: building a {name!r} argv for it would run the"
            " wrong program against a real worktree"
        )
    for field in _PATH_FIELDS:
        path = getattr(d, field)
        if not path.is_absolute():
            raise ValueError(
                f"Dispatch.{field} must be absolute, got {str(path)!r}: the harness starts in the worktree, so a relative"
                " path would resolve inside it -- and a result file written there gets committed (D4 keeps it outside)"
            )
    return [COMMAND, "--model", d.model, "--dangerously-skip-permissions", "-p", PROMPT_INSTRUCTION.format(path=d.prompt_path)]


def limit_hit(text: str, now: datetime) -> LimitHit | None:
    """The usage-limit hit `text`, the end of a `claude` log, reports; `None` when it reports none.

    `now` must be aware; it anchors a reset time stated without a date.
    """
    return parse_limit(text, now)
```

- [ ] **Step 6: Write the registry**

Create `unlit/modules/harness/application/logic/registry.py`:

```python
"""Which adapter each harness name resolves to."""

from unlit.modules.harness.application.logic import claude
from unlit.modules.harness.domain.adapter import HarnessAdapter

DEFAULT_HARNESS = "claude"
"""The harness a role with no harness assignment is sent to."""


def default_adapters() -> dict[str, HarnessAdapter]:
    """Every adapter that ships, keyed by its own `name`: a new dict on every call."""
    return {claude.name: claude}
```

- [ ] **Step 7: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/harness/application/logic/test_claude.py tests/modules/harness/application/logic/test_registry.py`
Expected: PASS, 26 passed (`test_claude.py`: 16 test functions, 23 cases; `test_registry.py`: 3).

- [ ] **Step 8: Run the three gates**

```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green; `xarch` prints `OK: no violations` and no `strict:` line. In particular no `weak ... holds` finding for `claude.py`. If any guard fires, stop and report it; do not loosen it and do not move the code into a folder no part covers.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/harness/application/logic/claude.py unlit/modules/harness/application/logic/registry.py \
  tests/modules/harness/application/logic/test_claude.py tests/modules/harness/application/logic/test_registry.py
git commit -m "harness: the claude adapter's argv and limit check, and the adapter registry (card 07d3f60d)"
```

---

### Task 3: The test maps

**Files:**
- Create: `docs/project/engine-test-map/test_base.md`
- Create: `docs/project/engine-test-map/test_claude.md`
- Create: `docs/project/engine-test-map/test_registry.md`
- Modify: `docs/project/engine-test-map/test_claude_limits.md` (Finding 1, the abbreviations line, the row `...:130`)
- Modify: `docs/project/engine-test-map/README.md` (sections `## Milestone 3: the files mapped`, `## Milestone 3: findings`, `## Not yet brought over`)
- Test (existing, unchanged): `tests/architecture/test_map_rows_name_real_tests.py`, `tests/architecture/test_findings_name_their_closing.py`

**Interfaces:**
- Consumes: the test names of Tasks 1 and 2, exactly as written there, and the existing
  `tests/modules/harness/application/test_read_limit.py::test_read_limit` (row id `unreadable-log`) and
  `tests/modules/workflow/adapters/test_packaged_role_files.py::test_every_shipped_bundle_pins_its_claude_model`.
- Produces: nothing code reads; the two meta-tests check it.

The `am` line numbers in the row names are the `def` lines in the pin (`/home/mtts/Code/agent-manager-pin`, `74cc2a0`); they were read from it and are given below.

- [ ] **Step 1: Write `test_base.md`**

Create `docs/project/engine-test-map/test_base.md`:

````markdown
# Test map: `am` `tests/harness/test_base.py`

Source: `am` at `74cc2a0`, `tests/harness/test_base.py`. Card `07d3f60d`.

## Findings

None. Every `am` test of this file has an `unlit` test that proves the same thing, but the one that proves the absence of
a type `unlit` never had.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `harness/base.py`: `HarnessAdapter`, `LimitReporting` | `unlit/modules/harness/domain/adapter.py`; `LimitReporting.limit_hit` takes the log's end as text, not the log's path: the read is the port `LogTail` and `LimitService.read_limit` |
| `harness/base.py`: `Outcome` | `unlit/modules/harness/domain/outcome.py` |
| `models.py`: `Dispatch`, as `build_command` reads it | `HarnessDispatch` in `unlit/modules/harness/domain/adapter.py`: a read-only `Protocol` of the five fields an adapter reads (`harness`, `model`, `cwd`, `prompt_path`, `result_path`), which `runs`' `Dispatch` satisfies as it is |
| `tests/harness/test_base.py`: `StubAdapter` | `StubAdapter` in `tests/modules/harness/domain/test_adapter.py` |
| `tests/harness/test_base.py`: `_dispatch` | `StubDispatch` in `tests/modules/harness/stub_dispatch.py`, a frozen dataclass without `role` and `timeout` |

## Tests

Abbreviations: `D` is `tests/modules/harness/domain/test_adapter.py`; `O` is
`tests/modules/harness/domain/test_outcome.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_protocol_declares_exactly_the_three_members_the_spec_prints:46` | reshaped | `D::test_the_adapter_protocol_declares_exactly_three_members` | `typing.get_protocol_members` instead of the private `__protocol_attrs__` |
| `test_the_protocol_methods_have_the_signatures_the_spec_prints:58` | reshaped | `D::test_build_command_takes_a_harness_dispatch_and_returns_a_list_of_strings` | parameter names `["self", "d"]` by `inspect.signature`; `d` is `HarnessDispatch` and the return `list[str]` by `typing.get_type_hints` |
| `test_a_structural_stub_satisfies_the_adapter_interface:68` | moved | `D::test_a_structural_stub_satisfies_the_adapter_interface` | a test-local `StubAdapter` built from a `StubDispatch`; members by `typing.get_protocol_members` |
| `test_the_protocol_is_not_runtime_checkable:89` | moved | `D::test_the_protocols_are_not_runtime_checkable` | one row per Protocol, each with an id |
| `test_usage_is_gone_from_the_adapter_layer:97` | left | — | `Usage` was removed from `am` before the pin and never existed in `unlit`; nothing to prove |
| `test_outcome_carries_what_the_engine_classifies_on:104` | moved | `O::test_outcome_carries_what_the_engine_classifies_on` | |
| `test_a_timed_out_outcome_has_no_exit_code:119` | moved | `O::test_a_timed_out_outcome_has_no_exit_code` | |
| `test_outcome_is_frozen:133` | moved | `O::test_outcome_is_frozen` | |
| `test_outcome_carries_no_result_payload_and_no_log_contents:146` | moved | `O::test_outcome_carries_no_result_payload_and_no_log_contents` | field names in order by `dataclasses.fields`, and their types |

## Added

- `D::test_limit_reporting_and_the_dispatch_declare_exactly_their_members`: `LimitReporting`'s one member `limit_hit`,
  its parameters and types, and `HarnessDispatch`'s five fields; untested in `am`.
````

- [ ] **Step 2: Write `test_claude.md`**

Create `docs/project/engine-test-map/test_claude.md`:

````markdown
# Test map: `am` `tests/harness/test_claude.py`

Source: `am` at `74cc2a0`, `tests/harness/test_claude.py`. Card `07d3f60d`.

## Findings

None. Every behaviour of `ClaudeAdapter` has an `unlit` test; the four tests left test `am`'s own import guard, which the
profile's rules for `application/logic/` replace.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `harness/claude.py`: `COMMAND`, `PROMPT_INSTRUCTION` | `unlit/modules/harness/application/logic/claude.py` |
| `harness/claude.py`: `ClaudeAdapter` | the module `unlit/modules/harness/application/logic/claude.py` itself: `ClaudeAdapter.name`, `.capabilities`, `.build_command` and `.limit_hit` are its top-level `name`, `capabilities`, `build_command` and `limit_hit`. The profile lets `application/logic/` hold functions, records and exceptions, not a class with methods (`parts.logic.holds`), and `domain/` may not import `parse_limit`; a module satisfies `HarnessAdapter` and `LimitReporting` by shape as a class does. A layout change: the answers are `am`'s |
| `harness/claude.py`: `ClaudeAdapter.limit_hit(stdout_path, now)` | `limit_hit(text, now)` in the same module: it takes the log's end as text; the file read is the port `LogTail` and `LimitService.read_limit`, and a missing or unreadable log never reaches the adapter (`HarnessController.read_limit` answers `NoLimitReached()`) |
| `models.py`: `Dispatch`, as `build_command` reads it | `HarnessDispatch` in `unlit/modules/harness/domain/adapter.py`, which `runs`' `Dispatch` satisfies |
| `tests/harness/test_claude.py`: `_dispatch` | `StubDispatch` in `tests/modules/harness/stub_dispatch.py`, without `role` and `timeout` |
| `tests/harness/test_claude.py`: `_imported_names`, `_launch_imports` | none: the tests that used them are left |

## Tests

Abbreviations: `C` is `tests/modules/harness/application/logic/test_claude.py`; `R` is
`tests/modules/harness/application/logic/test_registry.py`; `W` is
`tests/modules/workflow/adapters/test_packaged_role_files.py`.

`C::test_limit_hit_reports_a_hit_from_a_log_and_nothing_from_a_clean_one` is mapped in
[test_claude_limits.md](test_claude_limits.md#tests), against the `am` test of that file it proves.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_adapter_satisfies_the_protocol_structurally:42` | reshaped | `C::test_the_adapter_satisfies_both_protocols_structurally` | the adapter is the module `claude`: it has every member of `HarnessAdapter` and of `LimitReporting` (`typing.get_protocol_members`), and as a module it inherits from no class |
| `test_the_name_is_the_one_key_routing_and_policy_both_use:54` | reshaped | `C::test_the_name_is_the_one_key_routing_and_policy_both_use`, `R::test_the_default_table_holds_the_claude_adapter_under_its_own_name`, `W::test_every_shipped_bundle_pins_its_claude_model` | the name is `"claude"` and is the registry's key; that the `coder` bundle pins `default_model.claude == "sonnet"` is `workflow`'s test, since `harness` cannot read `workflow`'s role files |
| `test_capabilities_is_a_frozenset_of_non_empty_strings:65` | moved | `C::test_capabilities_is_a_frozenset_of_non_empty_strings` | |
| `test_build_command_returns_the_whole_expected_argv:87` | moved | `C::test_build_command_returns_the_whole_expected_argv` | |
| `test_the_argv_is_a_list_of_plain_strings:101` | moved | `C::test_the_argv_is_a_list_of_plain_strings` | |
| `test_the_model_is_passed_through_verbatim:111` | moved | `C::test_the_model_is_passed_through_verbatim` | a second row, an empty model; each row with an id |
| `test_the_prompt_is_referenced_by_absolute_path_and_never_inlined:118` | reshaped | `C::test_the_prompt_is_referenced_by_path_and_never_opened` | the unit tier writes no file: a prompt path that does not exist still builds, and the last word is the instruction formatted with that path |
| `test_the_argv_carries_no_cwd_and_no_timeout:132` | reshaped | `C::test_the_argv_carries_no_cwd_and_no_timeout` | `HarnessDispatch` has no timeout, so "`60` is not in the argv" becomes "no `--timeout` flag"; cwd and result path are absent as in `am` |
| `test_build_command_is_pure:146` | moved | `C::test_build_command_is_pure` | `StubDispatch` is frozen: equality with a copy taken before replaces `model_dump()`; the two argvs are also distinct lists |
| `test_build_command_refuses_a_dispatch_for_another_harness:157` | moved | `C::test_build_command_refuses_a_dispatch_for_another_harness` | matches the whole message; two more rows, the name in another case and with a trailing space; each row with an id |
| `test_build_command_refuses_a_relative_path:170` | moved | `C::test_build_command_refuses_a_relative_path` | the same 3 rows, each with an id; matches the whole message |
| `test_a_prompt_path_with_spaces_and_quotes_is_not_escaped:177` | moved | `C::test_a_prompt_path_with_spaces_and_quotes_is_not_escaped` | |
| `test_a_model_that_looks_like_a_flag_stays_its_own_argv_element:187` | moved | `C::test_a_model_that_looks_like_a_flag_stays_its_own_argv_element` | |
| `test_the_import_guard_catches_every_spelling_of_launching:244` | left | — | it tests `am`'s own AST helper; in `unlit` the profile's `uses.never` and `imports.libraries: none` for `application/logic/`, run by `uv run xarch check --strict`, forbid launching from the adapter |
| `test_the_import_guard_clears_imports_that_cannot_launch_anything:254` | left | — | the same reason |
| `test_the_adapter_launches_nothing_itself:261` | left | — | the same reason; reading the module's source is file I/O, which the unit tier forbids |
| `test_the_adapter_imports_neither_re_nor_math_nor_pydantic:275` | left | — | the same reason: `imports.libraries: none` forbids `pydantic`; `re` and `math` are not banned by the profile, and banning them was `am`'s history (the removed log scanner), not a behaviour |

## Added

- `C::test_the_first_failed_check_is_the_one_reported`: the wrong-harness check wins over a relative path, and among
  relative paths the first in the order `cwd`, `prompt_path`, `result_path` is named; untested in `am`.
- `C::test_an_absolute_path_with_dot_dot_is_accepted_as_it_is`: an absolute path holding `..` is accepted and passed as
  written, never resolved; untested in `am`.
````

- [ ] **Step 3: Write `test_registry.md`**

Create `docs/project/engine-test-map/test_registry.md`:

````markdown
# Test map: `am` `tests/harness/test_registry.py`

Source: `am` at `74cc2a0`, `tests/harness/test_registry.py`. Card `07d3f60d`.

## Findings

None. Every `am` test of this file has an `unlit` test that proves the same thing.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `harness/registry.py`: `DEFAULT_HARNESS`, `default_adapters` | `unlit/modules/harness/application/logic/registry.py`; the table maps `"claude"` to the module `unlit/modules/harness/application/logic/claude.py`, the `claude` adapter (see [test_claude.md](test_claude.md#where-each-name-went)) |

## Tests

Abbreviations: `R` is `tests/modules/harness/application/logic/test_registry.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_default_table_holds_the_claude_adapter_under_its_own_name:11` | moved | `R::test_the_default_table_holds_the_claude_adapter_under_its_own_name` | `adapters["claude"] is claude` replaces `isinstance(..., ClaudeAdapter)` |
| `test_the_default_harness_is_the_one_adapter_that_ships:19` | moved | `R::test_the_default_harness_is_the_one_adapter_that_ships` | |
| `test_each_call_returns_a_fresh_table_nobody_else_can_poison:23` | moved | `R::test_each_call_returns_a_fresh_table_nobody_else_can_poison` | |
````

- [ ] **Step 4: Update `test_claude_limits.md`**

In `docs/project/engine-test-map/test_claude_limits.md`, make three edits.

Replace Finding 1:

```markdown
1. That `ClaudeAdapter.limit_hit` reports a hit from a log and nothing from a clean or missing one has no `unlit` test
   until the adapter comes over. Milestone 3 (card 03.3.1.2, `07d3f60d`).
```

with:

```markdown
1. `ClaudeAdapter.limit_hit` is the `claude` adapter's `limit_hit(text, now)`, which takes the log's end as text: a hit
   and a clean log are proved by `C::test_limit_hit_reports_a_hit_from_a_log_and_nothing_from_a_clean_one`, and a
   missing log, which never reaches the adapter, by the `unreadable-log` row of `I::test_read_limit`. Closed by card
   `07d3f60d`.
```

Replace the abbreviations line:

```markdown
Abbreviations: `L` is `tests/modules/harness/application/logic/test_claude_limits.py`; `A` is
`tests/modules/harness/adapters/test_local_log_tail.py`; `I` is `tests/modules/harness/application/test_read_limit.py`.
```

with:

```markdown
Abbreviations: `L` is `tests/modules/harness/application/logic/test_claude_limits.py`; `A` is
`tests/modules/harness/adapters/test_local_log_tail.py`; `I` is `tests/modules/harness/application/test_read_limit.py`;
`C` is `tests/modules/harness/application/logic/test_claude.py`.
```

Replace the row:

```markdown
| `test_the_adapter_reports_a_hit_from_a_log_and_nothing_from_a_clean_one:130` | left | — | card 03.3.1.2 (`07d3f60d`): `ClaudeAdapter` comes over there (Finding 1) |
```

with:

```markdown
| `test_the_adapter_reports_a_hit_from_a_log_and_nothing_from_a_clean_one:130` | reshaped | `C::test_limit_hit_reports_a_hit_from_a_log_and_nothing_from_a_clean_one`, `I::test_read_limit` | the adapter takes the log's end as text (a hit, a clean log, an empty one); a missing log is the `unreadable-log` row of the use case's table, answered `NoLimitReached()` before the adapter is asked; card `07d3f60d` (Finding 1) |
```

`## Where each name went` and `## Added` of this map are not changed.

- [ ] **Step 5: Update `README.md`, the milestone 3 table**

In `docs/project/engine-test-map/README.md`, replace:

```markdown
| [test_claude_limits.md](test_claude_limits.md) | `tests/harness/test_claude_limits.py` | `54029bf4` | 10 | 9 | 1 | 5 |
| **Total** | | | 10 | 9 | 1 | 5 |
```

with:

```markdown
| [test_claude_limits.md](test_claude_limits.md) | `tests/harness/test_claude_limits.py` | `54029bf4`, `07d3f60d` | 10 | 10 | 0 | 5 |
| [test_base.md](test_base.md) | `tests/harness/test_base.py` | `07d3f60d` | 9 | 8 | 1 | 1 |
| [test_claude.md](test_claude.md) | `tests/harness/test_claude.py` | `07d3f60d` | 17 | 13 | 4 | 2 |
| [test_registry.md](test_registry.md) | `tests/harness/test_registry.py` | `07d3f60d` | 3 | 3 | 0 | 0 |
| **Total** | | | 39 | 34 | 5 | 8 |
```

(Counts: `test_base.md` 8 mapped + 1 left, 1 `## Added` bullet; `test_claude.md` 13 mapped + 4 left, 2 bullets;
`test_registry.md` 3 mapped; `test_claude_limits.md` keeps its 5 bullets.)

- [ ] **Step 6: Update `README.md`, the milestone 3 findings**

Replace:

```markdown
1. `ClaudeAdapter.limit_hit` has no `unlit` test until the adapter comes over. Milestone 3 (card 03.3.1.2,
   `07d3f60d`). [test_claude_limits.md, Finding 1](test_claude_limits.md#findings)
```

with:

```markdown
1. `ClaudeAdapter.limit_hit` is the `claude` adapter's `limit_hit(text, now)`, proved by
   `tests/modules/harness/application/logic/test_claude.py`, and a missing log by `test_read_limit`'s `unreadable-log`
   row. Closed by card `07d3f60d`. [test_claude_limits.md, Finding 1](test_claude_limits.md#findings)
```

- [ ] **Step 7: Update `README.md`, "Not yet brought over"**

Replace the source row:

```markdown
| 3, `harness` | `harness/{base,claude,launcher,registry}.py`, `argv_guard.py`, `detach.py`, `locks.py`, `paths.py`'s `project_lock_path` |
```

with:

```markdown
| 3, `harness` | `harness/launcher.py`, `argv_guard.py`, `detach.py`, `locks.py`, `paths.py`'s `project_lock_path` |
```

Replace:

```markdown
Milestone 3 brought over: `harness/claude_limits.py` in full, and `harness/limits.py`'s `read_tail` and `TAIL_BYTES`
(so `harness/limits.py` is now brought over in full).
```

with:

```markdown
Milestone 3 brought over: `harness/claude_limits.py`, `harness/base.py`, `harness/claude.py` and `harness/registry.py`
in full, and `harness/limits.py`'s `read_tail` and `TAIL_BYTES` (so `harness/limits.py` is now brought over in full).
```

Replace the test row:

```markdown
| 3 | `tests/harness/test_{base,claude,launcher,registry}.py`, `tests/test_argv_guard.py`, `tests/test_detach.py`, `tests/test_locks.py`, `tests/lockhelpers.py` (helper) |
```

with:

```markdown
| 3 | `tests/harness/test_launcher.py`, `tests/test_argv_guard.py`, `tests/test_detach.py`, `tests/test_locks.py`, `tests/lockhelpers.py` (helper) |
```

Leave `test_loader.md` Finding 5 and the README's milestone 1 findings that name `harness/claude.py` as they are: the
`claude` adapter does not load role files, and that finding's other half is milestone 4's.

- [ ] **Step 8: Run the two map meta-tests**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: PASS. If `test_every_map_row_names_a_test_that_exists` fails, the message names the map, the line and the
reference; fix the reference to the exact test name from Task 1 or 2 (do not edit the meta-test). If
`test_every_finding_names_what_closes_it` fails, the finding's last sentence must be exactly
``Closed by card `07d3f60d`.`` (in the README, followed only by the link).

- [ ] **Step 9: Check the counts by hand**

```bash
for f in test_base test_claude test_registry test_claude_limits; do
  printf '%s: ' "$f"
  awk -F'|' '/^\| `test_/ {gsub(/ /,"",$3); print $3}' docs/project/engine-test-map/$f.md | sort | uniq -c | tr '\n' ' '
  printf ' added bullets: %s\n' "$(sed -n '/^## Added/,$p' docs/project/engine-test-map/$f.md | grep -c '^- ')"
done
```

Expected: `test_base`: 1 left, 6 moved, 2 reshaped, added bullets 1; `test_claude`: 4 left, 9 moved, 4 reshaped, added
bullets 2; `test_registry`: 3 moved, added bullets 0; `test_claude_limits`: 8 moved, 2 reshaped, added bullets 5. These
match the README rows of Step 5.

- [ ] **Step 10: Run the three gates**

```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green.

- [ ] **Step 11: Commit**

```bash
git add docs/project/engine-test-map/test_base.md docs/project/engine-test-map/test_claude.md \
  docs/project/engine-test-map/test_registry.md docs/project/engine-test-map/test_claude_limits.md \
  docs/project/engine-test-map/README.md
git commit -m "docs: test maps of am's test_base.py, test_claude.py, test_registry.py; limit_hit finding closed (card 07d3f60d)"
```

---

## Self-review against the spec

**Spec coverage.**

| Spec | Where |
|---|---|
| B1 `HarnessDispatch` (five read-only properties, no `role`/`timeout`), `StubDispatch` with `am`'s `_dispatch()` values | Task 1 Steps 2, 6; T5 in `test_limit_reporting_and_the_dispatch_declare_exactly_their_members` |
| B2 `HarnessAdapter` (three members, not runtime-checkable), `LimitReporting` (one member), `Outcome` (five fields in order, frozen, no `Usage`), no `from __future__` | Task 1 Steps 3-7; T1-T9 |
| B3 `COMMAND`, `PROMPT_INSTRUCTION` byte for byte, `name`, `capabilities`, check order, verbatim messages, argv shape and its properties, purity | Task 2 Steps 2, 5; T10-T15, T17, T18, plus the `..` test |
| B3 "inherits from nothing" | `isinstance(claude, types.ModuleType)`: the adapter is a module (see **Architecture**) |
| B4 `limit_hit(text, now) = parse_limit(text, now)`; `LimitService`, `HarnessController` unchanged | Task 2 Step 5; T16 |
| B5 `DEFAULT_HARNESS`, `default_adapters()` fresh per call, keyed by `name` | Task 2 Steps 3, 6; T19-T21 |
| B6 no deviation; `engine-deviations.md` unchanged | Global Constraints; the module shape is a layout change recorded in `test_claude.md`'s "Where each name went" |
| B7 three new maps, `test_claude_limits.md` and `README.md` updates, meta-tests green | Task 3 |
| Placement table | Task 1 and 2 Step 1 (`xarch where`); one change: no `class ClaudeAdapter` (see **Architecture**) |
| Gates every task | Task 1 Step 9, Task 2 Step 8, Task 3 Step 10 |

**The one change from the spec, flagged for the maintainer.** The spec places `class ClaudeAdapter` in
`application/logic/claude.py`. A probe of that shape (a class with `build_command` and `limit_hit`, then a frozen
dataclass with the same methods) failed `uv run xarch check --strict` on the `weak` finding `parts.logic.holds`
("logic/ ... holds functions, records and exceptions"); a record, by `xarch profile explain parts.holds.records`, has no
method of its own. `domain/` holds classes but may not import `parse_limit`, and `services/`, `adapters/` and the
controller hold only classes `bootstrap` builds. The spec says not to loosen a guard. So the adapter is the module, whose
top-level names satisfy both Protocols by shape; a dry run of this plan's exact code (applied, then removed) left `uv run pytest`
on `tests/modules/harness` and the map meta-tests, `uv run ruff check` and `uv run xarch check --strict` green. Behaviour, messages and argv are `am`'s unchanged. `test_claude.md`'s "Where each name went" records it.

**Placeholder scan.** No "TBD", "TODO", "similar to", or step without its code or command.

**Type consistency.** `HarnessDispatch`, `HarnessAdapter`, `LimitReporting`, `Outcome`, `StubDispatch` (Task 1) are the
names Task 2 and Task 3 use; `build_command(d: HarnessDispatch) -> list[str]` and
`limit_hit(text: str, now: datetime) -> LimitHit | None` match between the Protocols and the module; every test name in
Task 3's maps is a function defined in Task 1 or 2, letter for letter.

**Review Focus.** Five lines, each with its test in Task 2: check order (`test_the_first_failed_check_is_the_one_reported`),
an almost-`claude` harness name (rows `another-case`, `trailing-space`), `..` in an absolute path
(`test_an_absolute_path_with_dot_dot_is_accepted_as_it_is`), byte drift (whole argv and whole messages), an empty model
(row `empty`).
<!-- task-pipeline: validated -->
