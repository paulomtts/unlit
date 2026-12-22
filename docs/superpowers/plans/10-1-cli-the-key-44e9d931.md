STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# 10.1 cli: the key `resources` of a live run in `unlit status`: design

Card `44e9d931`, milestone M08 (`a618a4ad`), plan task 10.1.
Parent design: `docs/m08-recut-spec:docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` (below
"design"). Parent plan: `docs/m08-recut-spec:docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` (below
"parent plan").

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) never run the whole suite (no `uv run pytest -q -n 4`) and
never a whole folder such as `tests/` or `tests/modules`: a step has a 30-minute limit, and the whole suite with the
run's temp folder on disk does not fit in it. Run only the test files this card names
(`tests/cli/commands/test_status.py`, `tests/acceptance/test_status.py`), plus `uv run ruff check` and
`uv run xarch check --strict`. The run's own verify step runs the full gate after review. The reviewer does not run the
suite either.

The plan must open with this exact first line:

`STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.`

## 1. What it delivers

For a run whose lease is live, the JSON envelope of `unlit status` gains `data["resources"]`: the resource governor's
view of the machine, or `{"error": "<kind>: <message>"}` when the governor refuses to answer. A run that is not live gets
no such key, and the governor is not asked. Every other envelope is byte-for-byte unchanged.

Inherited constraints:

- Design §9.4 (l. 444-460): "For a run whose lease is live, the envelope gains the key `resources`"; "The key is absent
  for a run that is not live, so every other status envelope is unchanged"; "the command writes no sample and takes no
  slot"; "The command line composes it: `runstore` answers the run, `resources` answers the machine."
- Design §9.4 (l. 457-458): the view's `state` is `live`, `stale`, `empty`, `damaged` or `fixed`; with the governor off
  the view is `{"mode": "off"}`. This card passes the view through as the controller gives it; it does not shape it.
- Design §13, question 15 (l. 565): "May `unlit status` gain the key `resources` for a live run? Yes; absent otherwise,
  so no other envelope changes."
- Parent plan, Task 10.1 (l. 1111-1131): files, interfaces, the four test rows, "Fails with: `KeyError: 'resources'`",
  and the commit message.
- Parent plan, Global Constraints (l. 20-42), restated in §7.

## 2. Observable behavior

Let `answer` be what `RunstoreController.status(ShowStatus(run_id, repo_dir))` returns.

| `answer` | What `unlit status` prints | Exit | Resources controller |
|---|---|---|---|
| `StatusShown(data)`, `data["control"]["lease"]["live"] is True` | `data` plus `"resources": view` | 0 | `show(ShowResources())` called once |
| same, and `show` answers `ResourcesRefused(kind, message)` | `data` plus `"resources": {"error": f"{kind}: {message}"}`, `ok` stays `true` | 0 | called once |
| `StatusShown(data)`, lease is `None` | `data` unchanged, no `resources` key | 0 | never called |
| `StatusShown(data)`, lease present with `live` `False` | `data` unchanged, no `resources` key | 0 | never called |
| `StatusShown(data)` with no `control` key, or `control` with no `lease` | `data` unchanged, no `resources` key | 0 | never called |
| `StatusRefused(kind, message)` | the refusal envelope as today | 3 | never called |

Rules:

1. "Live" means exactly: `data` has a `control` mapping, it has a `lease` that is a mapping, and that mapping's `live`
   is `True`. Anything else is "not live". A missing key never raises (the CLI tests' controller doubles answer data
   with no `control` key, and those rows must keep passing unchanged).
2. The `resources` key holds the view exactly as `ResourcesShown.view` carries it (rendered by the existing
   `engine_show`, so datetimes and paths render as everywhere else).
3. A refusal of the view does not turn the status into a refusal: the run was found, so the envelope stays `ok: true`
   and exit 0; only `data["resources"]` carries the error text, formatted `"<kind>: <message>"` (one colon and one
   space between them). Kinds the controller gives today: `MachineConfigError`, `SlotLocksUnavailable`.
4. The command writes no sample and takes no slot: it only calls `ResourcesController.show`, never `claim` or
   `release`. (`show` already reads only; design §9.4 l. 459.)
5. The `--pretty` flag indents the whole envelope, the `resources` key included, as it does today.
6. The `status` help keeps every phrase it has today (the `HELP` tuple of `tests/acceptance/test_status.py` checks
   substrings of the first docstring paragraph, the RUN_ID paragraph and the option help). The docstring gains one
   sentence after the existing paragraphs stating the new contract: for a run whose lease is live the envelope also
   carries `resources`, the governor's view of the machine, or its refusal as `{"error": "<kind>: <message>"}`.

## 3. Interfaces

Consumed (task 7.4, already on the branch, `unlit/modules/resources/contract/__init__.py`):

- `ShowResources()`: a command with no fields.
- `ResourcesShown(view: dict[str, object])`, `ResourcesRefused(kind: str, message: str)`.
- `ResourcesController.show(cmd: ShowResources) -> ResourcesShown | ResourcesRefused`
  (`unlit/modules/resources/application/controller.py:23`).
- `App.resources: ResourcesController` (`unlit/bootstrap/app.py:242`); the real CLI passes the `App` as `ctx.obj`
  (`unlit/bootstrap/main.py:17`), so no wiring changes.

Produced:

- `resources_controller(ctx: typer.Context) -> ResourcesController` in `unlit/cli/dependencies.py`, returning
  `ctx.obj.resources`, beside `runstore_controller`.
- The `status` command's `StatusShown` branch composes as in §2.

## 4. Files

- Modify `unlit/cli/dependencies.py`: add `resources_controller` and its import (from
  `unlit.modules.resources.application.controller`, as the sibling accessors import theirs).
- Modify `unlit/cli/commands/status.py`: the `StatusShown` branch and the docstring (§2 rule 6). A small private helper
  that answers whether `data` is live is acceptable; it must not mutate `data` in place in a way visible to the
  controller double (build a new dict `{**data, "resources": ...}`).
- Modify `tests/cli/conftest.py`: `_Obj` and the `client` fixture's `build` gain `resources: ResourcesController | None
  = None` (keyword, last), stored as `self.resources`. Not named in the card's file list but needed: the fixture has no
  `resources` slot today. It is neither a guard nor under `tests/architecture/`.
- Modify `tests/cli/commands/test_status.py`: the rendering rows (§5).
- Modify `tests/acceptance/test_status.py`: the acceptance row (§5), with a trimmed copy of the holder subprocess of
  `tests/acceptance/test_engine_commands.py:20-55` (test modules do not import from one another in this repository).

No new file, so no `xarch where` is needed. No existing test is renamed or removed, so no row of
`docs/project/engine-test-map/` changes.

## 5. Tests

All use real code and fake only the edges. No new `Fake*` class; the CLI tier uses `unittest.mock.Mock` controller
doubles, as `tests/cli/commands/test_status.py` already does.

### 5.1 Rendering tier: `tests/cli/commands/test_status.py`

Tier: CLI rendering, because the behavior under test is how the command composes two controllers' answers into one
envelope and whether it asks the second at all; both controllers are doubles at the module boundary, so every branch
(live, not live, refused) is pinned exactly, including "not asked".

New test functions (the existing parametrized test and its ids stay untouched):

1. **a live run shows the governor's view.** Runstore double answers
   `StatusShown({"control": {"lease": {"live": True}}})`; resources double `Mock(show=Mock(return_value=
   ResourcesShown({"mode": "fixed", "limits": {"agent": 3, "gate": 2}, "running": {"agent": 0, "gate": 0}})))`.
   Expect exit 0 and exact stdout
   `{"data":{"control":{"lease":{"live":true}},"resources":{"limits":{"agent":3,"gate":2},"mode":"fixed","running":{"agent":0,"gate":0}}},"ok":true}\n`,
   and `show` called once with `ShowResources()`.
2. **a run that is not live has no resources key and asks nothing.** Parametrized over three `data` values:
   lease `None`; lease `{"live": False}`; no `control` key at all (`{"run_id": "run-a"}`). Resources double is a bare
   `Mock()`. Expect exit 0, the printed `data` equal to the input `data` (no `resources` key), and
   `resources.show.assert_not_called()`.
3. **a refused view is shown as its error.** Live lease as in 1; resources double answers
   `ResourcesRefused("MachineConfigError", "x.toml: resources.gates_max must be an integer")`. Expect exit 0,
   `ok` `true`, and `data["resources"] == {"error": "MachineConfigError: x.toml: resources.gates_max must be an integer"}`.

Before the change, rows 1 and 3 fail with `KeyError: 'resources'` (the test reads
`json.loads(result.stdout)["data"]["resources"]`; for row 1 assert via that key before the exact-stdout comparison, so
the failure is the stated one). Row 2 passes before and after; it pins the "asks nothing" half.

### 5.2 Acceptance tier: `tests/acceptance/test_status.py`

Tier: acceptance, because it proves the whole composition through the real `build_app` wiring: a real lease held by
another process makes `runstore` report the run live, and the real `ResourcesController` answers from a machine file
and a host root in the test's sandbox.

4. **the status of a live run names limits and running for both classes.**
   - Settings: `dataclasses.replace(Settings.from_env({"XDG_DATA_HOME": str(tmp_path / "data")}), resources=True,
     config_dir=tmp_path / "config", host_root=tmp_path / "host")`. The host root is a sandbox folder (card rule:
     `/proc` and `/sys` are files under `Settings.host_root` written by the test), so the real machine is never read.
     The test writes `tmp_path / "config" / "config.toml"` with
     `version = 1\n[resources]\nmode = "fixed"\nagents_max = 3\ngates_max = 2\n`, so the view is deterministic.
   - A holder subprocess (trimmed copy of `_HOLDER` / `holder` from `tests/acceptance/test_engine_commands.py`: build
     an app over the same `XDG_DATA_HOME`, `HoldRun(repo, run_id)`, `RecordRun` with the same minimal fields, print
     `held`, block on stdin, release). `repo` is `tmp_path / "repo"`, a plain folder (verified while writing this spec:
     a minimal held run answers `StatusShown` with `lease.live` `True`). The child is always ended with
     `communicate(timeout=HANG_GUARD)` in a `finally`, `HANG_GUARD = 30.0` never compared with a duration.
   - Run `unlit status <run_id> --repo-dir <repo>` through `CliRunner().invoke(app.cli, args, obj=app)`.
   - Expect exit 0, `data["control"]["lease"]["live"] is True`, and
     `(resources["mode"], resources["limits"], resources["running"]) == ("fixed", {"agent": 3, "gate": 2}, {"agent": 0, "gate": 0})`.
   - Before the change it fails with `KeyError: 'resources'`.

Optional fifth test, if the line budget allows (it pins Review Focus 1 end to end): **a released run's status has no
resources key**: same setup, holder in mode `released` (record, then release before exit); `"resources" not in data`.

## 6. Out of scope

- Every other status envelope stays unchanged (design §9.4 l. 459-460); no change to `runstore`'s status payload.
- The view's shape and content belong to task 7.4 (`resources_view`, `GovernorService.view`); this card neither adds nor
  checks keys such as `gate_nice` or `pressure`.
- `unlit runs`, `unlit watch` and every other command: no resources key.
- The README and the docs of the governor: card 12.2.
- Wiring in `unlit/bootstrap/`: already done (`App.resources`).
- No new event kind, no schema change (`SCHEMA_VERSION` stays 1), no workflow digest change.

## 7. Global constraints (parent plan l. 20-42, card)

- At most about 300 changed lines of code and tests; the card is green on its own.
- Gates before the commit: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`, but the implement
  and review steps run only the named tests, ruff and xarch (§0); the verify step runs the full gate.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; every touched
  docstring is updated to the new contract.
- Tests fake only the edges; `/proc` and `/sys` are files under `Settings.host_root` in the test's sandbox. No `Fake*`
  class is added; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`; never `/tmp` or
  `/dev/shm` by name.
- No test asserts on the wall clock.
- Commit message: `feat(cli): unlit status shows the governor's limits, counts and pressure for a live run`.

## 8. Review focus for the planner

1. A status answer whose `data` has no `control` key or whose `lease` is `None` must not raise (`KeyError`/`TypeError`):
   the existing CLI rows feed exactly such data. Covered by test 2.
2. A lease with `live: False` (a dead holder) must not ask the governor. Covered by test 2; end to end by the optional
   test 5.
3. A broken machine file must not fail `unlit status` of a live run: exit 0, `ok: true`, the error in
   `data["resources"]`. Covered by test 3.
4. `--pretty` with a live run indents the nested `resources` view like the rest; follows from `engine_show`, no extra
   test needed unless the implementation bypasses `engine_show`.
5. The status of a live run reads the machine only through `Settings.host_root`; the acceptance test sets it to the
   sandbox, never `/`.

---

# 10.1 cli: the key `resources` of a live run in `unlit status` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** For a run whose lease is live, `unlit status` adds `data["resources"]` (the governor's view, or
`{"error": "<kind>: <message>"}`); every other envelope stays byte-for-byte the same.

**Architecture:** The `status` command in `unlit/cli/commands/status.py` asks `runstore` for the run as today. When the
answer is `StatusShown(data)` and `data["control"]["lease"]["live"] is True`, it also asks the resources controller
(`ResourcesController.show(ShowResources())`, fetched by a new accessor `resources_controller` in
`unlit/cli/dependencies.py`) and prints a new dict `{**data, "resources": ...}` through the existing `engine_show`.
Nothing in `bootstrap/`, `runstore` or `resources` changes.

**Tech Stack:** Python 3.13, typer, pytest (`CliRunner`, `unittest.mock.Mock`), `uv`.

**Spec:** `docs/superpowers/specs/10-1-cli-the-key-44e9d931.md` (prepended above, in full).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, never a whole folder (`tests/`, `tests/cli`, ...). Run only
  `tests/cli/commands/test_status.py`, `tests/acceptance/test_status.py`, `uv run ruff check`,
  `uv run xarch check --strict`. The run's verify step runs the full gate.
- At most about 300 changed lines of code and tests; the card is green on its own.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only; every touched docstring is updated to the new contract.
- Tests fake only the edges; `/proc` and `/sys` are files under `Settings.host_root` in the test's sandbox. No `Fake*`
  class is added; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` or `tests/recordings/` is edited. No workflow digest changes. `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile` or `tmp_path`; never `/tmp` or `/dev/shm` by name.
- No test asserts on the wall clock (`HANG_GUARD` is a timeout only, never compared with a duration).
- Test modules do not import from one another.
- Commit message: `feat(cli): unlit status shows the governor's limits, counts and pressure for a live run`.

## Review Focus

1. Status data with no `control` key, `control` that is `None`, or `lease` `None`: no `KeyError`/`TypeError`/
   `AttributeError`; the envelope is unchanged and the governor is not asked. Pinned by Task 1 test
   `test_status_of_a_run_that_is_not_live_has_no_resources_and_asks_nothing` (ids `lease-none`, `no-control`,
   `control-none`, `lease-not-a-mapping`).
2. A lease whose `live` is `False`, or truthy but not `True` (`"yes"`, `1`): not live, governor not asked. Pinned by the
   same test (ids `lease-dead`, `live-truthy-text`, `live-one`), and end to end by the acceptance test
   `test_status_of_a_released_run_has_no_resources`.
3. A broken machine file (or locked slot files) for a live run: exit 0, `ok: true`, the refusal text in
   `data["resources"]["error"]`. Pinned by `test_status_of_a_live_run_shows_a_refused_view_as_its_error`.
4. `--pretty` with a live run indents the nested `resources` view like the rest of the envelope. Pinned by
   `test_status_of_a_live_run_is_indented_whole_with_pretty`.
5. The acceptance test reads the machine only under the sandbox: `host_root=tmp_path / "host"` and
   `config_dir=tmp_path / "config"`, never `/`. Pinned by the settings in `test_status_of_a_live_run_names_limits_and_running`
   (a `fixed` machine file with explicit maxima makes the view independent of the real machine).

---

## File Structure

- Modify `unlit/cli/dependencies.py`: new accessor `resources_controller(ctx) -> ResourcesController`.
- Modify `unlit/cli/commands/status.py`: compose the resources view for a live run; docstring gains one sentence.
- Modify `tests/cli/conftest.py`: `_Obj` and `client`'s `build` gain `resources: ResourcesController | None = None`.
- Modify `tests/cli/commands/test_status.py`: four new rendering tests.
- Modify `tests/acceptance/test_status.py`: two new acceptance tests and a trimmed holder subprocess.

No new file, so no `xarch where` is needed. No test is renamed or removed, so `docs/project/engine-test-map/` does not
change.

The whole card is one task: the two tiers test the same small change, and the acceptance test only fails before the
implementation exists, so it must be written in the same RED step.

### Task 1: `unlit status` adds `resources` for a live run

**Files:**
- Modify: `tests/cli/conftest.py` (class `_Obj`, fixture `client`)
- Modify: `tests/cli/commands/test_status.py` (append tests; imports at the top)
- Modify: `tests/acceptance/test_status.py` (append tests; imports at the top)
- Modify: `unlit/cli/dependencies.py`
- Modify: `unlit/cli/commands/status.py`

**Interfaces:**
- Consumes (already on the branch):
  - `unlit.modules.resources.contract`: `ShowResources()` (no fields), `ResourcesShown(view: dict[str, object])`,
    `ResourcesRefused(kind: str, message: str)`.
  - `unlit.modules.resources.application.controller.ResourcesController.show(cmd: ShowResources) -> ResourcesShown | ResourcesRefused`.
  - `App.resources: ResourcesController` (`unlit/bootstrap/app.py:242`); the real CLI passes the `App` as `ctx.obj`.
  - `unlit.modules.runstore.contract.StatusShown(data: dict[str, object])`; a real live run's `data["control"]["lease"]`
    is a dict with `"live": True`.
- Produces:
  - `unlit.cli.dependencies.resources_controller(ctx: typer.Context) -> ResourcesController`, returning `ctx.obj.resources`.
  - In tests: `client(..., resources: ResourcesController | None = None)` in `tests/cli/conftest.py`.

- [ ] **Step 1: Give the CLI test fixture a `resources` slot**

In `tests/cli/conftest.py`, add the import beside the other controller imports (keep them sorted; it goes after the
`projects` import):

```python
from unlit.modules.resources.application.controller import ResourcesController
```

Replace class `_Obj` with:

```python
class _Obj:
    def __init__(self, version: str, profile: ProfileController | None, projects: ProjectsController | None,
                 board: BoardController | None, runstore: RunstoreController | None, runs: RunsController | None,
                 verify_json: str | None = None, argv_warnings: tuple[str, ...] = (),
                 workflow: WorkflowController | None = None, resources: ResourcesController | None = None) -> None:
        self.version = version
        self.profile = profile
        self.projects = projects
        self.board = board
        self.runstore = runstore
        self.runs = runs
        self.verify_json = verify_json
        self.argv_warnings = argv_warnings
        self.workflow = workflow
        self.resources = resources
```

In the `client` fixture, change the `build` signature to:

```python
    def build(profile: ProfileController | None = None, version: str = "0.0.0", projects: ProjectsController | None = None,
              board: BoardController | None = None, runstore: RunstoreController | None = None,
              runs: RunsController | None = None, verify_json: str | None = None,
              argv_warnings: tuple[str, ...] = (), workflow: WorkflowController | None = None,
              resources: ResourcesController | None = None):
```

and its `return partial(...)` to:

```python
        return partial(
            CliRunner().invoke, cli,
            obj=_Obj(version, profile, projects, board, runstore, runs, verify_json, argv_warnings, workflow, resources),
        )
```

Nothing else in the file changes.

- [ ] **Step 2: Write the failing rendering tests**

In `tests/cli/commands/test_status.py`, change the imports at the top to:

```python
import json
from datetime import UTC, datetime
from unittest.mock import Mock

import pytest

from unlit.modules.resources.contract import ResourcesRefused, ResourcesShown, ShowResources
from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusShown
```

Append at the end of the file (the existing tests stay untouched):

```python
LIVE = {"control": {"lease": {"live": True}}}

FIXED_VIEW = {"mode": "fixed", "limits": {"agent": 3, "gate": 2}, "running": {"agent": 0, "gate": 0}}


def test_status_of_a_live_run_shows_the_governors_view(client):
    resources = Mock(show=Mock(return_value=ResourcesShown(FIXED_VIEW)))
    result = client(runstore=Mock(status=lambda cmd: StatusShown(LIVE)), resources=resources)(["status"])
    assert json.loads(result.stdout)["data"]["resources"] == FIXED_VIEW
    assert (result.exit_code, result.stdout) == (
        0,
        '{"data":{"control":{"lease":{"live":true}},"resources":{"limits":{"agent":3,"gate":2},"mode":"fixed",'
        '"running":{"agent":0,"gate":0}}},"ok":true}\n',
    )
    resources.show.assert_called_once_with(ShowResources())


@pytest.mark.parametrize("data", [
    pytest.param({"control": {"lease": None}}, id="lease-none"),
    pytest.param({"control": {"lease": {"live": False}}}, id="lease-dead"),
    pytest.param({"control": {"lease": {"live": "yes"}}}, id="live-truthy-text"),
    pytest.param({"control": {"lease": {"live": 1}}}, id="live-one"),
    pytest.param({"control": {"lease": "held"}}, id="lease-not-a-mapping"),
    pytest.param({"control": None}, id="control-none"),
    pytest.param({"control": {}}, id="control-without-lease"),
    pytest.param({"run_id": "run-a"}, id="no-control"),
])
def test_status_of_a_run_that_is_not_live_has_no_resources_and_asks_nothing(client, data):
    resources = Mock()
    result = client(runstore=Mock(status=lambda cmd: StatusShown(data)), resources=resources)(["status"])
    assert (result.exit_code, json.loads(result.stdout)) == (0, {"ok": True, "data": data})
    resources.show.assert_not_called()


def test_status_of_a_live_run_shows_a_refused_view_as_its_error(client):
    refused = ResourcesRefused("MachineConfigError", "x.toml: resources.gates_max must be an integer")
    resources = Mock(show=Mock(return_value=refused))
    result = client(runstore=Mock(status=lambda cmd: StatusShown(LIVE)), resources=resources)(["status"])
    envelope = json.loads(result.stdout)
    assert (result.exit_code, envelope["ok"], envelope["data"]["resources"]) == (
        0, True, {"error": "MachineConfigError: x.toml: resources.gates_max must be an integer"},
    )


def test_status_of_a_live_run_is_indented_whole_with_pretty(client):
    resources = Mock(show=Mock(return_value=ResourcesShown({"mode": "off"})))
    result = client(runstore=Mock(status=lambda cmd: StatusShown(LIVE)), resources=resources)(["status", "--pretty"])
    assert json.loads(result.stdout)["data"]["resources"] == {"mode": "off"}
    assert (result.exit_code, result.stdout) == (
        0,
        '{\n  "data": {\n    "control": {\n      "lease": {\n        "live": true\n      }\n    },\n'
        '    "resources": {\n      "mode": "off"\n    }\n  },\n  "ok": true\n}\n',
    )
```

Note for the engineer: `engine_show` prints keys sorted (`"control"` before `"resources"`, `"limits"` before `"mode"`
before `"running"`); the expected strings above already follow that order.

- [ ] **Step 3: Write the failing acceptance tests**

In `tests/acceptance/test_status.py`, change the imports at the top to:

```python
import dataclasses
import json
import re
import sqlite3
import subprocess
import sys
import textwrap
from contextlib import closing
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings
```

Append at the end of the file (a trimmed copy of the holder of `tests/acceptance/test_engine_commands.py`; test modules
do not import from one another):

```python
RUN_ID = "20261222T090000Z-00000000"
HANG_GUARD = 30.0
"""How long a test waits on a pipe or a child before it calls the test broken; never compared with a duration."""

_HOLDER = textwrap.dedent(
    """
    import sys
    from pathlib import Path
    from unlit.bootstrap.app import build_app
    from unlit.bootstrap.settings import Settings
    from unlit.modules.runstore.contract import HoldRun, RecordRun, ReleaseRun, RunHeld
    app = build_app(Settings.from_env({"XDG_DATA_HOME": sys.argv[1]}))
    repo, run_id, stays = Path(sys.argv[2]), sys.argv[3], sys.argv[4] == "live"
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    app.runstore.record_run(RecordRun({
        "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m8",
        "status": "started", "started_at": "2026-12-22T09:00:00Z",
    }))
    if not stays:
        app.runstore.release_run(ReleaseRun(held.token))
    print("held", flush=True)
    sys.stdin.read()
    if stays:
        app.runstore.release_run(ReleaseRun(held.token))
    """
)

FIXED_MACHINE = 'version = 1\n[resources]\nmode = "fixed"\nagents_max = 3\ngates_max = 2\n'


def _governed(tmp: Path) -> Settings:
    """Settings over `tmp` with the governor on, its machine file in `tmp / "config"` and its host root `tmp / "host"`."""
    (tmp / "config").mkdir()
    (tmp / "config" / "config.toml").write_text(FIXED_MACHINE, encoding="utf-8")
    (tmp / "host").mkdir()
    (tmp / "repo").mkdir()
    return dataclasses.replace(
        Settings.from_env({"XDG_DATA_HOME": str(tmp / "data")}),
        resources=True, config_dir=tmp / "config", host_root=tmp / "host",
    )


def _status_while_held(tmp: Path, mode: str) -> tuple[int, dict]:
    """The exit code and envelope of `status RUN_ID --repo-dir tmp/repo` while a child process holds (`live`) or has
    held and released (`released`) the run's lease."""
    app = build_app(_governed(tmp))
    child = subprocess.Popen(
        [sys.executable, "-c", _HOLDER, str(tmp / "data"), str(tmp / "repo"), RUN_ID, mode],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )
    try:
        assert child.stdout is not None
        assert child.stdout.readline() == "held\n"
        result = CliRunner().invoke(app.cli, ["status", RUN_ID, "--repo-dir", str(tmp / "repo")], obj=app)
    finally:
        child.communicate(timeout=HANG_GUARD)
    return result.exit_code, json.loads(result.stdout)


def test_status_of_a_live_run_names_limits_and_running(tmp_path):
    code, envelope = _status_while_held(tmp_path, "live")
    data = envelope["data"]
    resources = data["resources"]
    assert (code, data["control"]["lease"]["live"]) == (0, True)
    assert (resources["mode"], resources["limits"], resources["running"]) == (
        "fixed", {"agent": 3, "gate": 2}, {"agent": 0, "gate": 0},
    )


def test_status_of_a_released_run_has_no_resources(tmp_path):
    code, envelope = _status_while_held(tmp_path, "released")
    assert (code, envelope["ok"], "resources" in envelope["data"]) == (0, True, False)
```

Notes for the engineer:
- `child.communicate(timeout=HANG_GUARD)` closes the child's stdin, which ends its `sys.stdin.read()`, so the child
  always exits; it is in a `finally` so a failed assertion never leaves the child running.
- In `released` mode the child releases the lease before printing `held`, so the run is recorded but not live.
- If the released row unexpectedly shows `StatusRefused` (exit 3) instead of exit 0, read the child's stderr from
  `child.communicate(...)` and the envelope before changing anything; do not loosen the test.

- [ ] **Step 4: Run the new tests to verify they fail**

Run:

```bash
timeout 600 uv run pytest -q tests/cli/commands/test_status.py tests/acceptance/test_status.py
```

Expected: FAIL for
`test_status_of_a_live_run_shows_the_governors_view`, `test_status_of_a_live_run_shows_a_refused_view_as_its_error`,
`test_status_of_a_live_run_is_indented_whole_with_pretty` and `test_status_of_a_live_run_names_limits_and_running`,
each with `KeyError: 'resources'`. `test_status_of_a_run_that_is_not_live_has_no_resources_and_asks_nothing` (all ids)
and `test_status_of_a_released_run_has_no_resources` PASS (they pin the "asks nothing" half). Every pre-existing test in
both files PASSES.

- [ ] **Step 5: Add the `resources_controller` accessor**

In `unlit/cli/dependencies.py`, add the import (sorted, after the `projects` import):

```python
from unlit.modules.resources.application.controller import ResourcesController
```

and add after `runstore_controller`:

```python
def resources_controller(ctx: typer.Context) -> ResourcesController:
    return ctx.obj.resources
```

- [ ] **Step 6: Compose the view in the `status` command**

Replace the whole of `unlit/cli/commands/status.py` with:

```python
from collections.abc import Mapping
from pathlib import Path

import typer

from unlit.cli.dependencies import resources_controller, runstore_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.resources.contract import ResourcesRefused, ResourcesShown, ShowResources
from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusShown


def status(
    ctx: typer.Context,
    run_id: str | None = typer.Argument(None, metavar="RUN_ID", help="The run to report on. Defaults to the most recent."),
    repo_dir: Path | None = typer.Option(
        None,
        "--repo-dir",
        help="The repository whose projection is read (default: the current"
        " directory). Without it, a RUN_ID is looked up across every project.",
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Report one run as story / subtask / phase / attempt / state.

    With RUN_ID and no --repo-dir the run is found by id alone, whichever
    repository recorded it; with --repo-dir it must be that repository's.
    With no RUN_ID it is the most recent run of --repo-dir (default `.`).

    For a run whose lease is live the envelope also carries `resources`, the
    governor's view of the machine, or its refusal as
    `{"error": "<kind>: <message>"}`.
    """
    match runstore_controller(ctx).status(ShowStatus(run_id, repo_dir)):
        case StatusShown(data) if _live(data):
            engine_show({**data, "resources": _machine(ctx)}, pretty=pretty)
        case StatusShown(data):
            engine_show(data, pretty=pretty)
        case StatusRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def _live(data: Mapping[str, object]) -> bool:
    control = data.get("control")
    lease = control.get("lease") if isinstance(control, Mapping) else None
    return isinstance(lease, Mapping) and lease.get("live") is True


def _machine(ctx: typer.Context) -> dict[str, object]:
    match resources_controller(ctx).show(ShowResources()):
        case ResourcesShown(view):
            return view
        case ResourcesRefused(kind, message):
            return {"error": f"{kind}: {message}"}


def register(cli: typer.Typer) -> None:
    """Add `status` to `cli` as a top-level command."""
    cli.command()(status)
```

The first three docstring paragraphs are unchanged word for word (the `HELP` tuple of
`tests/acceptance/test_status.py` checks them); only the last paragraph is new. `{**data, ...}` builds a new dict, so
the controller's `data` is never changed in place.

- [ ] **Step 7: Run the named tests to verify they pass**

Run:

```bash
timeout 600 uv run pytest -q tests/cli/commands/test_status.py tests/acceptance/test_status.py
```

Expected: all PASS, including `test_status_help_is_am_s_with_unlit` and every pre-existing parametrized row.

- [ ] **Step 8: Run ruff and xarch**

Run:

```bash
uv run ruff check
uv run xarch check --strict
```

Expected: both clean. If `xarch check --strict` reports a finding, follow its `fix:` and `hint:` lines; never edit the
profile, a guard or `tests/architecture/`. Do not run the whole suite (STEP LIMIT).

- [ ] **Step 9: Commit**

```bash
git add unlit/cli/dependencies.py unlit/cli/commands/status.py tests/cli/conftest.py \
  tests/cli/commands/test_status.py tests/acceptance/test_status.py
git commit -m "feat(cli): unlit status shows the governor's limits, counts and pressure for a live run"
```

If the run's hooks require a `Plan-Hash` trailer on hand commits, keep the trailer the run gives.

## Spec check

- §1 / §2 row "live": Step 6 `_live` + `_machine`; tests `..._shows_the_governors_view`, `..._names_limits_and_running`.
- §2 row "refused": `_machine` refusal branch; test `..._shows_a_refused_view_as_its_error`.
- §2 rows "lease None", "live False", "no control/lease": `_live`; parametrized not-live test; `..._released_run_...`.
- §2 row `StatusRefused`: unchanged branch; existing rows `refused`, `refused-pretty` and the acceptance `test_status`.
- Rule 1 (exactly `True`, never raises): ids `live-truthy-text`, `live-one`, `lease-not-a-mapping`, `control-none`.
- Rule 2 (view as given, via `engine_show`): Step 6 passes `view` unchanged into `engine_show`.
- Rule 3 (`ok` stays true, `"<kind>: <message>"`): refused test.
- Rule 4 (only `show`, never `claim`/`release`): Step 6 calls only `show`; the live test asserts the one call.
- Rule 5 (`--pretty`): `..._is_indented_whole_with_pretty`.
- Rule 6 (help keeps phrases, gains one sentence): Step 6 docstring; `test_status_help_is_am_s_with_unlit`.
- §3 produced `resources_controller`: Step 5. §4 files: all five touched, no new file.
- §5 tests 1-4 and optional 5: Steps 2-3. §7 constraints: Global Constraints and Steps 8-9.
<!-- task-pipeline: validated -->
