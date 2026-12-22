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
