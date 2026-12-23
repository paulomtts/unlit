STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# B1b planning: the check use case, wired — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `App.planning.check(CheckProposal(path))` reads a proposal file through a port and answers `Checked`, `Invalid`, `Malformed` or `Unreadable`, wired into the app by `bootstrap/`.

**Architecture:** A read port `ProposalFiles` with the adapter `LocalProposalFiles` over `infra/files.py` (`LocalFiles`); a service `CheckService` that reads the text, runs the existing `read_proposal` and `judge_proposal`, and raises `ProposalUnreadable`, `ProposalMalformed` or `ProposalRejected`; a controller `PlanningController` that turns each error into one `Result` variant of `contract/`; `bootstrap/` builds them (`_planning`) and exposes `App.planning` and `Ports.planning`.

**Tech Stack:** Python 3.13, frozen dataclasses, pytest (+ `tests/fakes/edges.py` sandbox), ruff, xarch.

**Spec:** `docs/superpowers/specs/b1b-planning-the-check-1ccc93b8.md` (copied in full in the next section).

## The spec

The spec this plan implements, verbatim:

````markdown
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
````

## Global Constraints

- STEP LIMIT (first line of this plan) wins over any text that says to run the whole suite: run only
  `uv run pytest -q tests/modules/planning/application/test_check_proposal.py tests/modules/planning/adapters/test_local_proposal_files.py`,
  `uv run ruff check` and `uv run xarch check --strict`. Never `uv run pytest -q -n 4`, never `tests/` or `tests/modules/`.
- Frozen dataclasses and pure functions; no Pydantic in `unlit/modules/planning/`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
- `stand-ins`: no `FakeProposalFiles`, no mock, no new `Fake*` class; tests use real files.
- Temporary files only through the sandbox of `tests/fakes/edges.py` or pytest's `tmp_path`; never `/tmp` or `/dev/shm` by name. No test asserts on the wall clock.
- Before creating a file run `uv run xarch where <path>` (one path per call). Fix what `xarch check --strict` reports by its `fix:` line; when its `fix:` line asks for a change outside this card (another module, `architecture/unlit/unlit.yaml`, `tests/architecture/`), stop and escalate. If `pass-through` lists `PlanningController.check` or `CheckService.check` and its `fix:` would remove the service or the controller, stop and escalate. If `no-twins` or `no-duplicates` reports a copy, do not rename to pass: stop and escalate. Never loosen a profile, guard, gate or existing test.
- The SIZE limit is named from `unlit/modules/planning/domain/limits.py` (`MAX_LINES = 300`); the SIZE row uses `MAX_LINES + 100` (400).
- No change to the rules, `read_proposal`, the metrics or `Verdict`; no change to `runs`, `runstore`, `workflow`, `kernel`, `architecture/unlit/unlit.yaml`, `tests/architecture/`, `tests/recordings/`.
- About 280 changed lines of code and tests; if the count clearly passes 300, stop and escalate.
- Final commit line: `planning: the check use case, wired into the app`; every hand commit carries the `Plan-Hash` trailer of this plan (copy it from the spec-and-plan commit the workflow made: `git log -1 --format=%B -- docs/superpowers/plans/b1b-planning-the-check-1ccc93b8.md`) and `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. A path that names a folder: `ProposalUnreadable` / `Unreadable`, not an `IsADirectoryError` crash — pinned by `test_a_folder_is_unreadable` (Task 1).
2. An empty file: `Malformed` with one problem at `$`, not `Unreadable` — pinned by `test_an_empty_file_is_malformed_at_the_root` (Task 2).
3. A file that starts with a UTF-8 BOM: the check answers `Malformed` at `$` (the `json` module refuses the BOM), it does not crash — pinned by `test_a_file_with_a_byte_order_mark_is_malformed_not_a_crash` (Task 2).
4. Checking one file twice gives equal results (the service keeps no state) — pinned by `test_checking_twice_gives_equal_results` (Task 2).
5. The check creates, changes and removes no file in the sandbox — pinned by `test_the_check_writes_no_file` (Task 2).

## File structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/planning/domain/errors.py` (modify) | 1, 2 | gains `ProposalUnreadable` (Task 1) and `ProposalRejected` (Task 2) |
| `unlit/modules/planning/application/ports/proposal_files.py` (create) | 1 | the port `ProposalFiles` |
| `unlit/modules/planning/adapters/local_proposal_files.py` (create) | 1 | `LocalProposalFiles` over `LocalFiles` |
| `tests/modules/planning/adapters/test_local_proposal_files.py` (create) | 1 | unit tests of the adapter |
| `unlit/modules/planning/application/services/check_service.py` (create) | 2 | `CheckService.accepted`, `CheckService.check` |
| `unlit/modules/planning/contract/commands.py` (create) | 2 | `CheckProposal` |
| `unlit/modules/planning/contract/results.py` (create) | 2 | the four results and `CheckProposalResult` |
| `unlit/modules/planning/contract/__init__.py` (modify, now empty) | 2 | re-exports |
| `unlit/modules/planning/application/controller.py` (modify, now empty) | 2 | `PlanningController.check` |
| `unlit/bootstrap/ports.py` (modify) | 2 | `PlanningPorts`, `Ports.planning` |
| `unlit/bootstrap/app.py` (modify) | 2 | `_planning`, `App.planning` |
| `tests/modules/planning/application/conftest.py` (create) | 2 | fresh sandbox per test |
| `tests/modules/planning/application/wired.py` (create) | 2 | `controller(files)` |
| `tests/modules/planning/application/test_check_proposal.py` (create) | 2 | the scenario table and the Review Focus tests |

Two tasks: the adapter side (a reviewer can judge the reading of a file alone) and the use case wired end to end.
After Task 1 alone, `xarch check --strict` may report the port `ProposalFiles` as dead code (the service that names it
comes in Task 2); Task 1 therefore runs only its unit test and ruff, and Task 2 runs xarch on the whole card.

---

### Task 1: The proposal file port and its local adapter

**Files:**
- Modify: `unlit/modules/planning/domain/errors.py` (append after `ProposalMalformed`, currently lines 1-9)
- Create: `unlit/modules/planning/application/ports/proposal_files.py`
- Create: `unlit/modules/planning/adapters/local_proposal_files.py`
- Test: `tests/modules/planning/adapters/test_local_proposal_files.py`

**Interfaces:**
- Consumes: `unlit.infra.files.LocalFiles.read_text(path: Path) -> str | None` (returns `None` only on
  `FileNotFoundError`; any other `OSError` and `UnicodeDecodeError` raise as they are).
- Produces:
  - `unlit.modules.planning.domain.errors.ProposalUnreadable(reason: str)`, attribute `reason: str`.
  - `unlit.modules.planning.application.ports.proposal_files.ProposalFiles` (a `Protocol`) with
    `read(self, path: Path) -> str`.
  - `unlit.modules.planning.adapters.local_proposal_files.LocalProposalFiles(files: LocalFiles)`, subclass of
    `ProposalFiles`, `read(path: Path) -> str`.

- [ ] **Step 1: Check where the new files go**

Run, one at a time:
```
uv run xarch where unlit/modules/planning/application/ports/proposal_files.py
uv run xarch where unlit/modules/planning/adapters/local_proposal_files.py
uv run xarch where tests/modules/planning/adapters/test_local_proposal_files.py
```
Expected: the port is in `application/ports/` (a `Protocol`, no I/O), the adapter in `adapters/` (may import
`infra/`, its own `application/ports/` and `domain/`), the test in the unit tier.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/planning/adapters/test_local_proposal_files.py`:

```python
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.planning.adapters.local_proposal_files import LocalProposalFiles
from unlit.modules.planning.domain.errors import ProposalUnreadable


def adapter() -> LocalProposalFiles:
    return LocalProposalFiles(LocalFiles())


def test_the_text_of_a_file_is_read(tmp_path: Path):
    path = tmp_path / "proposal.json"
    path.write_bytes('{"slug": "café-ü"}\n'.encode())

    assert adapter().read(path) == '{"slug": "café-ü"}\n'


def test_a_missing_file_is_unreadable(tmp_path: Path):
    path = tmp_path / "proposal.json"

    with pytest.raises(ProposalUnreadable) as caught:
        adapter().read(path)

    assert str(path) in caught.value.reason


def test_bytes_that_are_not_utf8_are_unreadable(tmp_path: Path):
    path = tmp_path / "proposal.json"
    path.write_bytes(b"\xff\xfe\x00")

    with pytest.raises(ProposalUnreadable) as caught:
        adapter().read(path)

    assert caught.value.reason


def test_a_folder_is_unreadable(tmp_path: Path):
    with pytest.raises(ProposalUnreadable) as caught:
        adapter().read(tmp_path)

    assert caught.value.reason
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/planning/adapters/test_local_proposal_files.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.planning.adapters.local_proposal_files'`.

- [ ] **Step 4: Add the error**

Append to `unlit/modules/planning/domain/errors.py` (after the class `ProposalMalformed`, keeping its existing import):

```python


class ProposalUnreadable(Exception):
    """A proposal file cannot be read as text; `reason` names the cause and is never empty."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason
```

- [ ] **Step 5: Write the port**

Create `unlit/modules/planning/application/ports/proposal_files.py`:

```python
from pathlib import Path
from typing import Protocol


class ProposalFiles(Protocol):
    def read(self, path: Path) -> str:
        """The full text of the file at `path`, its bytes decoded as UTF-8. Raises `ProposalUnreadable`, its reason
        naming the cause, when there is no such file, it cannot be read (a folder, no permission) or its bytes are not
        UTF-8. Reads only."""
        ...
```

- [ ] **Step 6: Write the adapter**

Create `unlit/modules/planning/adapters/local_proposal_files.py`:

```python
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.planning.application.ports.proposal_files import ProposalFiles
from unlit.modules.planning.domain.errors import ProposalUnreadable


class LocalProposalFiles(ProposalFiles):
    """Proposal files on the local disk, read through `LocalFiles`; a missing file's reason names its path."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def read(self, path: Path) -> str:
        try:
            text = self._files.read_text(path)
        except (OSError, UnicodeDecodeError) as error:
            raise ProposalUnreadable(str(error)) from error
        if text is None:
            raise ProposalUnreadable(f"no such file: {path}")
        return text
```

- [ ] **Step 7: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/planning/adapters/test_local_proposal_files.py`
Expected: `4 passed`.

- [ ] **Step 8: Lint**

Run: `uv run ruff check`
Expected: `All checks passed!`. (Do not run xarch yet; see the note under "File structure".)

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/planning/domain/errors.py unlit/modules/planning/application/ports/proposal_files.py \
  unlit/modules/planning/adapters/local_proposal_files.py tests/modules/planning/adapters/test_local_proposal_files.py
git commit -m "planning: the proposal file port and its local adapter" \
  -m "Plan-Hash: <the hash from the spec-and-plan commit>" \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Get the `Plan-Hash` value with `git log -1 --format=%B -- docs/superpowers/plans/b1b-planning-the-check-1ccc93b8.md`
and put it in place of the angle-bracket text.

---

### Task 2: The check use case, wired into the app

**Files:**
- Modify: `unlit/modules/planning/domain/errors.py` (append `ProposalRejected`; add an import)
- Create: `unlit/modules/planning/application/services/check_service.py`
- Create: `unlit/modules/planning/contract/commands.py`
- Create: `unlit/modules/planning/contract/results.py`
- Modify: `unlit/modules/planning/contract/__init__.py` (empty today)
- Modify: `unlit/modules/planning/application/controller.py` (empty today)
- Modify: `unlit/bootstrap/ports.py` (imports at lines 1-66; `ProfilePorts` at 69-73; `Ports` at 181-191)
- Modify: `unlit/bootstrap/app.py` (imports 13-23 and 92-94; `App` 231-249; `build_app` 256-308; `_board` ends at 461)
- Create: `tests/modules/planning/application/conftest.py`
- Create: `tests/modules/planning/application/wired.py`
- Test: `tests/modules/planning/application/test_check_proposal.py`

**Interfaces:**
- Consumes (from Task 1): `ProposalFiles.read(path: Path) -> str`; `LocalProposalFiles(files: LocalFiles)`;
  `ProposalUnreadable(reason: str)`.
- Consumes (existing): `read_proposal(text: str) -> Proposal` (raises `ProposalMalformed(problems)`),
  `judge_proposal(proposal: Proposal) -> Verdict`, `Verdict(findings: tuple[Finding, ...], metrics: PlanMetrics | None)`,
  `Finding(rule, path, message)`, `ProposalProblem(path, message)`, `PlanMetrics(critical_path, lanes)`;
  `tests.fakes.edges`: `REPO`, `SANDBOX`, `fresh_sandbox()`, `wired_app()`; `tests.modules.planning.builders`:
  `milestone`, `story`, `subtask`, `proposal`, `text`.
- Produces:
  - `ProposalRejected(verdict: Verdict)`, attribute `verdict`.
  - `CheckService(files: ProposalFiles)` with `accepted(path: Path) -> tuple[Proposal, PlanMetrics]` and
    `check(path: Path) -> PlanMetrics`.
  - `unlit.modules.planning.contract`: `CheckProposal(path: Path)`, `Checked(metrics: PlanMetrics)`,
    `Invalid(findings: tuple[Finding, ...], metrics: PlanMetrics | None)`, `Malformed(problems: tuple[ProposalProblem, ...])`,
    `Unreadable(reason: str)`, `CheckProposalResult`, and re-exported `Finding`, `ProposalProblem`, `PlanMetrics`.
  - `PlanningController(checks: CheckService)` with `check(cmd: CheckProposal) -> CheckProposalResult`.
  - `unlit.bootstrap.ports.PlanningPorts(files: ProposalFiles)`; `Ports.planning: PlanningPorts`;
    `App.planning: PlanningController`.
  - `tests.modules.planning.application.wired.controller(files: Mapping[Path, str] | None = None) -> PlanningController`.

- [ ] **Step 1: Check where the new files go**

Run, one at a time:
```
uv run xarch where unlit/modules/planning/application/services/check_service.py
uv run xarch where unlit/modules/planning/contract/commands.py
uv run xarch where unlit/modules/planning/contract/results.py
uv run xarch where tests/modules/planning/application/test_check_proposal.py
uv run xarch where tests/modules/planning/application/wired.py
uv run xarch where tests/modules/planning/application/conftest.py
```
Expected: the service in `application/services/`, the two contract files in `contract/`, the test in the integration
tier mirroring `application/controller.py` (may import `tests/fakes/` and `bootstrap/`).

- [ ] **Step 2: Write the test helpers**

Create `tests/modules/planning/application/conftest.py`:

```python
"""Every test of `planning`'s integration tier starts in an empty sandbox."""
import pytest

from tests.fakes.edges import fresh_sandbox


@pytest.fixture(autouse=True)
def _empty_sandbox() -> None:
    fresh_sandbox()
```

Create `tests/modules/planning/application/wired.py`:

```python
"""The planning use cases over the real program, with the test's proposal files on disk in the sandbox."""
import os
from collections.abc import Mapping
from pathlib import Path

from tests.fakes.edges import REPO, SANDBOX, wired_app
from unlit.modules.planning.application.controller import PlanningController


def controller(files: Mapping[Path, str] | None = None) -> PlanningController:
    """The planning controller of `wired_app()`, after `REPO` is made and each text of `files` is written as its UTF-8
    bytes with its parent folders. A path not under `SANDBOX` raises `ValueError` before that path is written."""
    REPO.mkdir(parents=True, exist_ok=True)
    for path, text in (files or {}).items():
        _write(path, text)
    return wired_app().planning


def _write(path: Path, text: str) -> None:
    if not path.is_absolute() or not Path(os.path.normpath(path)).is_relative_to(SANDBOX):
        raise ValueError(f"controller() writes only under the sandbox, not {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
```

- [ ] **Step 3: Write the failing tests**

Create `tests/modules/planning/application/test_check_proposal.py`:

```python
"""Use case: check a proposal file."""
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.planning.application.wired import controller
from tests.modules.planning.builders import milestone, proposal, story, subtask, text
from unlit.modules.planning.contract import (
    Checked,
    CheckProposal,
    Finding,
    Invalid,
    Malformed,
    PlanMetrics,
    ProposalProblem,
    Unreadable,
)
from unlit.modules.planning.domain.limits import MAX_LINES

P = REPO / "proposal.json"


class _Text:
    """Equal to any non-empty `str` that starts with `start`."""

    def __init__(self, start: str = "") -> None:
        self._start = start

    def __eq__(self, other: object) -> bool:
        return isinstance(other, str) and bool(other) and other.startswith(self._start)

    __hash__ = None

    def __repr__(self) -> str:
        return f"<a non-empty text starting {self._start!r}>"


def _shaped(*subtasks):
    return proposal(milestone(), story("s"), *subtasks, requirements=("V1",))


_CLEAN = _shaped(subtask("s1", "s", spec_refs=("V1",)))
_TOO_BIG = _shaped(subtask("s1", "s", spec_refs=("V1",), est_lines=MAX_LINES + 100))
_UNCHAINED = _shaped(subtask("s1", "s", spec_refs=("V1",)), subtask("s2", "s", spec_refs=("V1",)))
_METRICS = PlanMetrics(critical_path=("s1",), lanes=("s",))


@pytest.mark.parametrize("given, when, then", [
    pytest.param({P: text(_CLEAN)}, CheckProposal(P), Checked(_METRICS), id="checked"),
    pytest.param({P: text(_TOO_BIG)}, CheckProposal(P),
                 Invalid((Finding("SIZE", "cards[2].est_lines", f"est_lines is {MAX_LINES + 100}; at most {MAX_LINES}"),),
                         _METRICS),
                 id="invalid"),
    pytest.param({P: text(_UNCHAINED)}, CheckProposal(P),
                 Invalid((Finding("STRUCTURE", "cards[3].blocked_by",
                                  '"s1" is already the subtask of "s" with no blocker; subtasks are one chain'),), None),
                 id="invalid-structure"),
    pytest.param({P: "{,"}, CheckProposal(P), Malformed((ProposalProblem("$", _Text()),)), id="malformed"),
    pytest.param({}, CheckProposal(P), Unreadable(_Text()), id="unreadable"),
])
def test_check(given, when, then):
    assert controller(given).check(when) == then


def test_text_that_is_not_json_is_malformed_at_the_root():
    result = controller({P: "{,"}).check(CheckProposal(P))

    assert result == Malformed((ProposalProblem("$", _Text("not JSON")),))


def test_an_empty_file_is_malformed_at_the_root():
    result = controller({P: ""}).check(CheckProposal(P))

    assert result == Malformed((ProposalProblem("$", _Text("not JSON")),))


def test_a_file_with_a_byte_order_mark_is_malformed_not_a_crash():
    result = controller({P: "﻿" + text(_CLEAN)}).check(CheckProposal(P))

    assert result == Malformed((ProposalProblem("$", _Text("not JSON")),))


def test_every_problem_of_a_malformed_file_is_reported_in_order():
    result = controller({P: '{"slug": 1, "colour": "red"}'}).check(CheckProposal(P))

    assert result == Malformed((
        ProposalProblem("colour", "unknown key"),
        ProposalProblem("spec", "missing"),
        ProposalProblem("requirements", "missing"),
        ProposalProblem("cards", "missing"),
        ProposalProblem("slug", "must be a string"),
    ))


def test_checking_twice_gives_equal_results():
    checker = controller({P: text(_TOO_BIG)})

    assert checker.check(CheckProposal(P)) == checker.check(CheckProposal(P))


def test_the_check_writes_no_file():
    checker = controller({P: text(_CLEAN)})
    before = sorted((path, path.stat().st_mtime_ns) for path in SANDBOX.rglob("*"))

    checker.check(CheckProposal(P))

    assert sorted((path, path.stat().st_mtime_ns) for path in SANDBOX.rglob("*")) == before
```

Notes for the engineer:
- `_Text` makes the `then` column compare the stable part of a message only: the text after `not JSON: ` is the
  `json` module's own error and may change between Python versions. Dataclass equality compares fields as tuples, so
  `"actual message" == _Text(...)` falls back to `_Text.__eq__`.
- The order in `test_every_problem_of_a_malformed_file_is_reported_in_order` is `read_proposal`'s: unknown keys
  first, then missing keys, then each present key's own check in the order `slug, spec, requirements, cards`
  (`unlit/modules/planning/application/logic/read_proposal.py`, `_object_problems`); the planner confirmed this exact
  tuple against the current reader. The empty file gives `not JSON: Expecting value: ...` and the BOM gives
  `not JSON: Unexpected UTF-8 BOM ...`, both at `$`.
- `test_the_check_writes_no_file` compares paths and modification times: no file created, removed or written. The
  SQLite file of the app is opened lazily and the check never touches it.

- [ ] **Step 4: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/planning/application/test_check_proposal.py`
Expected: FAIL at collection with `ImportError: cannot import name 'Checked' from 'unlit.modules.planning.contract'`
(the contract is empty).

- [ ] **Step 5: Add `ProposalRejected`**

In `unlit/modules/planning/domain/errors.py`, add below the existing import line
`from unlit.modules.planning.domain.published import ProposalProblem`:

```python
from unlit.modules.planning.domain.verdict import Verdict
```

and append at the end of the file:

```python


class ProposalRejected(Exception):
    """A read proposal breaks at least one rule; `verdict` is its judgement and holds at least one finding."""

    def __init__(self, verdict: Verdict) -> None:
        super().__init__(verdict)
        self.verdict = verdict
```

- [ ] **Step 6: Write the service**

Create `unlit/modules/planning/application/services/check_service.py`:

```python
from pathlib import Path

from unlit.modules.planning.application.logic.judge_proposal import judge_proposal
from unlit.modules.planning.application.logic.read_proposal import read_proposal
from unlit.modules.planning.application.ports.proposal_files import ProposalFiles
from unlit.modules.planning.domain.errors import ProposalRejected
from unlit.modules.planning.domain.proposal import Proposal
from unlit.modules.planning.domain.published import PlanMetrics


class CheckService:
    """Reads one proposal file through `ProposalFiles` and judges it; it reads no other file and writes nothing."""

    def __init__(self, files: ProposalFiles) -> None:
        self._files = files

    def accepted(self, path: Path) -> tuple[Proposal, PlanMetrics]:
        """The proposal in the file at `path` and its metrics, when it breaks no rule. Raises `ProposalUnreadable` when
        the file cannot be read as text, `ProposalMalformed` with every problem when the text is not a proposal, and
        `ProposalRejected` with the verdict when the proposal has at least one finding."""
        proposal = read_proposal(self._files.read(path))
        verdict = judge_proposal(proposal)
        if verdict.findings or verdict.metrics is None:
            raise ProposalRejected(verdict)
        return proposal, verdict.metrics

    def check(self, path: Path) -> PlanMetrics:
        """The metrics of the proposal in the file at `path`; raises as `accepted` does."""
        _, metrics = self.accepted(path)
        return metrics
```

(`verdict.metrics is None` happens only together with a STRUCTURE finding, so `ProposalRejected` is still raised only
with findings; the second condition narrows the type.)

- [ ] **Step 7: Write the contract**

Create `unlit/modules/planning/contract/commands.py`:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CheckProposal:
    path: Path
```

Create `unlit/modules/planning/contract/results.py`:

```python
from dataclasses import dataclass

from unlit.modules.planning.domain.published import Finding, PlanMetrics, ProposalProblem


@dataclass(frozen=True)
class Checked:
    """The proposal breaks no rule; `metrics` are its metrics."""

    metrics: PlanMetrics


@dataclass(frozen=True)
class Invalid:
    """The proposal breaks at least one rule: `findings` in rule order; `metrics` is `None` exactly when the findings
    are STRUCTURE findings."""

    findings: tuple[Finding, ...]
    metrics: PlanMetrics | None


@dataclass(frozen=True)
class Malformed:
    """The file's text is not a proposal: every problem found, in the order found."""

    problems: tuple[ProposalProblem, ...]


@dataclass(frozen=True)
class Unreadable:
    """The file cannot be read as UTF-8 text; `reason` names the cause."""

    reason: str


CheckProposalResult = Checked | Invalid | Malformed | Unreadable
```

Replace the empty `unlit/modules/planning/contract/__init__.py` with:

```python
from unlit.modules.planning.contract.commands import CheckProposal
from unlit.modules.planning.contract.results import Checked, CheckProposalResult, Invalid, Malformed, Unreadable
from unlit.modules.planning.domain.published import Finding, PlanMetrics, ProposalProblem

__all__ = [
    "CheckProposal",
    "Checked",
    "Invalid",
    "Malformed",
    "Unreadable",
    "CheckProposalResult",
    "Finding",
    "ProposalProblem",
    "PlanMetrics",
]
```

- [ ] **Step 8: Write the controller**

Replace the empty `unlit/modules/planning/application/controller.py` with:

```python
from unlit.modules.planning.application.services.check_service import CheckService
from unlit.modules.planning.contract import (
    Checked,
    CheckProposal,
    CheckProposalResult,
    Invalid,
    Malformed,
    Unreadable,
)
from unlit.modules.planning.domain.errors import ProposalMalformed, ProposalRejected, ProposalUnreadable


class PlanningController:
    def __init__(self, checks: CheckService) -> None:
        self._checks = checks

    def check(self, cmd: CheckProposal) -> CheckProposalResult:
        try:
            metrics = self._checks.check(cmd.path)
        except ProposalUnreadable as e:
            return Unreadable(e.reason)
        except ProposalMalformed as e:
            return Malformed(e.problems)
        except ProposalRejected as e:
            return Invalid(e.verdict.findings, e.verdict.metrics)
        return Checked(metrics)
```

- [ ] **Step 9: Wire the ports**

In `unlit/bootstrap/ports.py`, add the import in sorted place (after the `harness` port imports, before
`from unlit.modules.profile.application.ports.profile_file import ProfileFile`):

```python
from unlit.modules.planning.application.ports.proposal_files import ProposalFiles
```

Add after the class `ProfilePorts` (after line 73):

```python


@dataclass(frozen=True)
class PlanningPorts:
    """The adapter the planning module's services run on: the very object they hold."""

    files: ProposalFiles
```

In the class `Ports`, add a last field after `resources: ResourcesPorts`:

```python
    planning: PlanningPorts
```

- [ ] **Step 10: Wire the app**

In `unlit/bootstrap/app.py`:

1. In the `from unlit.bootstrap.ports import (...)` block, add `PlanningPorts,` between `Ports,` and `ProfilePorts,`.
2. After the line `from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService`
   (line 91), add:

```python
from unlit.modules.planning.adapters.local_proposal_files import LocalProposalFiles
from unlit.modules.planning.application.controller import PlanningController
from unlit.modules.planning.application.services.check_service import CheckService as PlanningCheckService
```

   (The alias is needed: `app.py` already imports the workflow module's `CheckService`.)
3. In the dataclass `App`, add after `resources: ResourcesController`:

```python
    planning: PlanningController
```

4. In `build_app`, after the line
   `board_ports, board = _board(settings=settings, files=files, clock=clock, ids=ids, store=store, projects=projects)`
   add:

```python
    planning_ports, planning = _planning(files=files)
```

5. In the `return App(...)` call, add `planning=planning,` after `resources=resources,`, and inside `ports=Ports(...)`
   add `planning=planning_ports,` after `resources=resources_ports,`.
6. After the function `_board` (it ends with the `return ports, BoardController(...)` call closing at line 461), add:

```python


def _planning(*, files: LocalFiles) -> tuple[PlanningPorts, PlanningController]:
    ports = PlanningPorts(files=LocalProposalFiles(files))

    checks = PlanningCheckService(ports.files)

    return ports, PlanningController(checks)
```

- [ ] **Step 11: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/planning/application/test_check_proposal.py tests/modules/planning/adapters/test_local_proposal_files.py`
Expected: `15 passed` (5 table rows, 6 standalone tests, 4 adapter tests).

- [ ] **Step 12: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no finding. If it reports one, fix it by its `fix:` line within this card's files; stop and escalate under
the conditions in Global Constraints (a fix outside the card, a `pass-through` fix that removes the service or
controller, a `no-twins`/`no-duplicates` copy).

- [ ] **Step 13: Check the size**

Run: `git diff --stat HEAD~1 -- unlit tests; git diff --stat -- unlit tests; git status --short unlit tests`
Expected: Tasks 1 and 2 together change about 300 lines or fewer (new files count in full). If the total clearly
passes 300, stop and escalate.

- [ ] **Step 14: Commit**

```bash
git add unlit/modules/planning unlit/bootstrap/ports.py unlit/bootstrap/app.py tests/modules/planning/application
git commit -m "planning: the check use case, wired into the app" \
  -m "Plan-Hash: <the hash from the spec-and-plan commit>" \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

Get the `Plan-Hash` value with `git log -1 --format=%B -- docs/superpowers/plans/b1b-planning-the-check-1ccc93b8.md`
and put it in place of the angle-bracket text.
<!-- task-pipeline: validated -->
