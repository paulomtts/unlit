# B1b planning: the check use case, wired — design spec

Card `1ccc93b8`, part b of Task 7 (B1) of the plan
`docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` (branch `docs/unlit-plan-v2-spec`, lines 340-416). Parent design
spec: `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` on the same branch (cited below as "design").
Part a (`Verdict`, `judge_proposal`, commit `70d6cc05`) is in place.

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`: a step has a 30-minute limit and the whole suite with
the run's temp folder on disk does not fit in it. Run only the test files this spec names, plus `uv run ruff check`
and `uv run xarch check --strict`. The run's own verify step runs the full gate after review. The reviewer does not
run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where a methodology text or the plan's Global Constraints says to run the project's whole suite, that line wins.

## 1. Goal

A caller of the app can ask `planning` to check a proposal file through the real controller and gets one of four
results: checked (with the metrics), invalid (with the findings), malformed (with the problems) or unreadable (with a
reason). The module is wired into the app by `bootstrap/`, so `build_app()` (and `wired_app()` in tests) exposes
`App.planning`.

This is the use case behind V1 (design line 41: judge the file, every finding with rule, path and message, and the
metrics; a file that cannot be read and a file that is not a proposal are failures; it reads no board and writes
nothing) and V2 (design line 44: strict reading, all problems at once). The CLI rendering of V1 is Task 8.

## 2. Observable behavior

### 2.1 `PlanningController.check(CheckProposal(path)) -> CheckProposalResult`

Exactly one of, decided in this order:

| Condition on the file at `path` | Result |
|---|---|
| no such file, cannot be read (`OSError`, e.g. a folder or no permission), or its bytes are not UTF-8 | `Unreadable(reason)`; `reason` is a non-empty text naming the cause |
| text that is not a proposal (not JSON, unknown key, missing key, wrong type) | `Malformed(problems)`: every problem `read_proposal` finds, in its order, each with `path` and `message` |
| a proposal with at least one STRUCTURE finding | `Invalid(findings, None)`: the STRUCTURE findings only |
| a proposal with findings of the other rules only | `Invalid(findings, metrics)`: every finding in rule order, and the metrics |
| a proposal with no finding | `Checked(metrics)` |

The ordering and the `metrics is None` rule come from `Verdict` (part a, `unlit/modules/planning/domain/verdict.py`);
this card does not re-judge them, it carries them. The four results map one-to-one to the four outcomes of `plan
check` (design section 8, lines 201-207: accepted, findings with metrics or null, `ProposalMalformed`,
`ProposalUnreadable`).

- The check writes no file and reads no board (design line 41-43; plan Review Focus 4). It needs no project folder:
  any readable path works.
- The controller never raises for any of the four conditions above; every other exception propagates unchanged.

### 2.2 The port `ProposalFiles` and the adapter `LocalProposalFiles`

Design section 4, line 91: port `ProposalFiles` (the text of a proposal file), adapter `LocalProposalFiles` over
`infra/files.py` (`LocalFiles`).

- `ProposalFiles.read(path: Path) -> str`: the full text of the file, decoded as UTF-8. Raises
  `ProposalUnreadable(reason)` when there is no such file, it cannot be read, or it is not UTF-8.
- `LocalProposalFiles(files: LocalFiles)` implements it with `LocalFiles.read_text`: a `None` answer (missing file)
  becomes `ProposalUnreadable` with a reason that names the path; `OSError` and `UnicodeDecodeError` become
  `ProposalUnreadable(str(error))`. No other exception is caught.

### 2.3 Errors (`domain/errors.py`)

- `ProposalUnreadable(reason: str)`: attribute `reason`.
- `ProposalRejected(verdict: Verdict)`: attribute `verdict`; raised only when `verdict.findings` is non-empty.
- `ProposalMalformed` stays as part a made it.

### 2.4 The service `CheckService(files: ProposalFiles)`

- `accepted(path) -> tuple[Proposal, PlanMetrics]`: reads the text through the port, `read_proposal`, then
  `judge_proposal`; raises `ProposalUnreadable`, `ProposalMalformed` or `ProposalRejected(verdict)`; on no finding
  answers the proposal and its metrics. (The apply of Tasks 9-10 reuses `accepted`.)
- `check(path) -> PlanMetrics`: the metrics of `accepted(path)`.

### 2.5 The contract (`contract/`)

- `commands.py`: frozen `CheckProposal(path: Path)`.
- `results.py`: frozen `Checked(metrics: PlanMetrics)`, `Invalid(findings: tuple[Finding, ...], metrics: PlanMetrics
  | None)`, `Malformed(problems: tuple[ProposalProblem, ...])`, `Unreadable(reason: str)`; `CheckProposalResult =
  Checked | Invalid | Malformed | Unreadable`.
- `__init__.py` re-exports the command, the four results, the union, and `Finding`, `ProposalProblem`, `PlanMetrics`
  (which stay defined in `domain/published.py`), with `__all__`, in the pattern of `unlit/modules/profile/contract/`.
- `domain/published.py` keeps its three types; it changes only if a docstring needs to state the contract.

### 2.6 Wiring (`bootstrap/`)

- `bootstrap/ports.py`: frozen `PlanningPorts(files: ProposalFiles)` (pattern: `ProfilePorts`), and `Ports` gains
  `planning: PlanningPorts`.
- `bootstrap/app.py`: `_planning(*, files: LocalFiles) -> tuple[PlanningPorts, PlanningController]` builds
  `PlanningPorts(files=LocalProposalFiles(files))`, `CheckService(ports.files)`, `PlanningController(checks)`;
  `build_app` calls it right after `_board`. `App` gains `planning: PlanningController`, placed before its defaulted
  field `argv_warnings`.
- `planning` depends on nothing but `infra` and its own code here (design line 94: on `board` only, from Task 9); no
  module depends on `planning`.

## 3. Constraints inherited

- Frozen dataclasses and pure functions; no Pydantic in `unlit/modules/planning/` (design line 99; plan Global
  Constraints).
- Guards (design section 10, lines 244-258):
  - `dead-code` (port): `ProposalFiles` is named by `check_service.py` (the type of `CheckService`'s argument) and by
    `local_proposal_files.py` (`class LocalProposalFiles(ProposalFiles)`), both in this card.
  - `dead-code` (strict, untested): the port, the service, the controller and `contract/` are reached by the
    integration table through the real controller; the adapter by its unit test.
  - `scenario-coverage`: `CheckProposalResult` has the table test
    `tests/modules/planning/application/test_check_proposal.py`, columns `given, when, then`, one row with an `id`
    per variant.
  - `stand-ins`: `ProposalFiles` is a read port and no edge: no `FakeProposalFiles`, no mock, no new `Fake*` class.
  - `pass-through`: `CheckService.check` reads, judges and raises; if the guard lists `PlanningController.check` or
    `CheckService.check`, follow its `fix:` line; if that would remove the service or the controller, stop and
    escalate.
  - `no-twins`, `no-duplicates`: a reported copy is not renamed to pass; stop and escalate.
- If `tests/acceptance/test_composition.py` or `tests/acceptance/test_app.py` lists the modules of `App` or `Ports`,
  add `planning` to that list (adds a case, loosens nothing). Exploration found neither lists them today.
- Before creating a file run `uv run xarch where <path>`. Fix what `xarch check --strict` reports by its `fix:` line;
  when its `fix:` line asks for a change outside this card (another module, the profile
  `architecture/unlit/unlit.yaml`, `tests/architecture/`) stop and escalate. Never loosen a profile, guard, gate or
  existing test.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- The limits are named from `planning/domain/limits.py` (`MAX_LINES = 300`); the SIZE row uses an estimate of 400,
  which is over it.
- Temporary files only through the sandbox of `tests/fakes/edges.py` or `tmp_path`; never `/tmp` or `/dev/shm` by
  name. No test asserts on the wall clock.
- Size: about 280 changed lines of code and tests; the SIZE count is 10 app files, the limit. If the count clearly
  passes 300, stop and escalate; do not move work into another card.
- Commit line: `planning: the check use case, wired into the app` (with the `Plan-Hash` and `Co-Authored-By`
  trailers the workflow adds).

## 4. Tests that prove it

### 4.1 Integration tier: `tests/modules/planning/application/test_check_proposal.py`

Tier: integration, because the port, the service, the controller and `contract/` must be reached through the real
controller as `bootstrap/` wires it (design line 246-248), and `scenario-coverage` asks for this exact file (design
line 249-251). Real files in the sandbox, the real `LocalProposalFiles`; no fake.

Helpers:
- `tests/modules/planning/application/conftest.py`: autouse fixture calling `fresh_sandbox()`, as
  `tests/modules/profile/application/conftest.py`.
- `tests/modules/planning/application/wired.py`: `controller(files: Mapping[Path, str] | None = None) ->
  PlanningController`: makes `REPO`, writes each text as UTF-8 under the sandbox (a path outside `SANDBOX` raises
  `ValueError` before writing), and answers `wired_app().planning`.
- Proposal texts come from `tests/modules/planning/builders.py` (`milestone`, `story`, `subtask`, `proposal`, `text`).

One table, `@pytest.mark.parametrize("given, when, then", [...])`, each row a `pytest.param` with an `id`, a body
without `if`/`match`/`try`/`for`/`while`:

| id | given (files on disk) | when | then |
|---|---|---|---|
| `checked` | a clean proposal: one milestone, one story, one subtask | `CheckProposal(path)` | `Checked(metrics)` equal to the metrics `judge_proposal` gives the same proposal |
| `invalid` | the same shape, the subtask with `est_lines=400` | `CheckProposal(path)` | `Invalid` with exactly one finding whose `rule == "SIZE"`, and the proposal's metrics (not `None`) |
| `invalid-structure` | one story with two subtasks, neither blocked by the other | `CheckProposal(path)` | `Invalid` with STRUCTURE findings only, `metrics is None` |
| `malformed` | the text `{,` | `CheckProposal(path)` | `Malformed` with one problem, `path == "$"` |
| `unreadable` | no file | `CheckProposal(path)` | `Unreadable` with a non-empty reason |

Because the message after `not JSON: ` is the `json` module's error text and not stable, the `then` column compares
the result's type and stable fields, and a standalone test pins the message start:
`test_text_that_is_not_json_is_malformed_at_the_root` — `{,` gives `Malformed` whose one problem has `path == "$"`
and a message starting `not JSON`.

### 4.2 Unit tier: `tests/modules/planning/adapters/test_local_proposal_files.py`

Tier: unit, because `adapters/` is tested in the unit tier (design line 247), with a real `LocalFiles()` over
`tmp_path` (pattern: `tests/modules/profile/adapters/test_toml_profile_file.py`).

- `test_the_text_of_a_file_is_read`: a UTF-8 file with non-ASCII text reads back equal.
- `test_a_missing_file_is_unreadable`: `ProposalUnreadable`, reason non-empty.
- `test_bytes_that_are_not_utf8_are_unreadable`: bytes `b"\xff\xfe\x00"` raise `ProposalUnreadable`.

### 4.3 Review focus for the planner

Likely inputs no row above covers; the planner adds a test for each to the owning task where it is cheap:
1. A path that is a folder: `Unreadable`, not a crash (`IsADirectoryError` is an `OSError`) — unit test in the
   adapter file.
2. An empty file: `Malformed` at `$`, not `Unreadable`.
3. A UTF-8 BOM or a byte-order surprise: whatever `read_text` decodes; the check must not crash.
4. Calling the check twice on the same file gives equal results (no state kept in the service).
5. The check creates no file in the sandbox (Review Focus 4 of the plan): the folder's entries are the same before
   and after.

### 4.4 Commands for implement and review

```
uv run pytest -q tests/modules/planning/application/test_check_proposal.py tests/modules/planning/adapters/test_local_proposal_files.py
uv run ruff check
uv run xarch check --strict
```

Nothing else; never the whole suite or a whole folder (section 0).

## 5. Out of scope

- The CLI command `unlit plan check` and its JSON envelope (Task 8, B2).
- The `PlanBoard` port, `BoardPlanBoard`, the plan key, the preview and the apply (Tasks 9 and 10), and their unions
  `PreviewApplyResult`, `ApplyProposalResult`.
- `tests/cli/conftest.py` and any CLI stand-in (Task 8).
- Any change to the rules, the reader, the metrics or `Verdict` (Tasks 1-6 and part a).
- Any change to the modules `runs`, `runstore`, `workflow`, `kernel`, the profile `architecture/unlit/unlit.yaml`,
  `tests/architecture/`, the recordings in `tests/recordings/`, or `/home/mtts/Code/agent-manager-pin`.
- Project documentation of the module (Task 13, F1).
