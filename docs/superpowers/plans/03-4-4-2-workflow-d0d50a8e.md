# 03.4.4.2 workflow: dispatch, the target, the dispatch record, classification and reading a result

Card `d0d50a8e`. Parent designs: `docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below
"M4") and `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below "P3"). Source: `am` at `74cc2a0`,
`/home/mtts/Code/agent-manager-pin/src/agent_manager/dispatch.py` lines 1-380 and `prompt.py` lines 86-104
(`RenderedPrompt.write`); tests `tests/test_dispatch.py` (138 test functions) and `tests/test_prompt.py` :552, :562,
:572.

## 1. Goal

`workflow` gains the parts of an agent phase's dispatch that decide things or read and write the attempt's files, with
no process started and no run engine:

- which harness and model a phase's role is dispatched to (`resolve_target`);
- the dispatch record of one attempt (`build_dispatch`);
- how one attempt ended, from how its process ended and its result file (`classify`, `read_result`);
- the next free attempt number of a phase (`next_attempt`), and the prompt written into an attempt folder
  (`RenderedPrompt.write` of `am`, here a service method);
- the feedback appended to a retried brief (`append_feedback`) and the text recorded for a broken gate
  (`broken_gate_message`).

The runner that calls them (`AgentRunner`, the retry loop, gates, limit waits, adoption) is sibling cards' work
(section 9). After this card, `uv run pytest -q` proves each part above on its own.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Pure rules go to `domain/` or `application/logic/`; what touches files goes behind a port in `application/ports/` with an adapter in `adapters/`; a sequence over ports is a service in `application/services/`. | M4 §3, lines 55-66; P3 §6, lines 138-140 |
| `dispatch`'s attempt folders and result files are read through a files port. | M4 §3, line 61 |
| A port lands in the card whose own code first uses it; the dead-code guard refuses an unused Protocol. | M4 §3, lines 74-75 |
| Another module is reached only through its `contract/`, by a port of this module with an adapter over that module's controller. `workflow` imports no other module's inner parts. | P3 §6, lines 135-136; M4 §5, lines 99-101 |
| A move may reshape layout, never behaviour; an obvious defect is fixed and recorded in `docs/project/engine-deviations.md`. | P3 §6, line 162; M4 §6, lines 123-124 |
| The engine speaks as `unlit` in any text a person, agent or repository sees. | P3 §5, lines 112-117 |
| Tests reshaped to this repository's tiers; no test reaches a private name; nothing skipped or `xfail`. | P3 §7, lines 177-181; M4 §7, lines 128-131 |
| One map file per `am` test file, with a `Findings` heading whose every entry ends with what closes it. | M4 §7, lines 129-131 |
| No test waits on or asserts the wall clock. | M4 §6, lines 120-122; `tests/architecture/test_no_wall_clock.py` |
| The findings milestone 1 left for milestone 4 about `RenderedPrompt.write` and `dispatch`'s reuse of `FEEDBACK_HEADING` close here. | M4 §2, lines 46-48 |
| `pygents` only in `workflow/adapters/`; this card uses none. `pydantic` only where `xarch where` allows it (`domain/`). | M4 §3, line 69; `xarch where` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. | `CLAUDE.md` |

## 3. What exists and is reused, not redone

- `unlit/modules/workflow/domain/prompt.py`: `RenderedPrompt(phase, text, sections)`, deliberately without `write`.
  It stays without `write`: a domain value may do no I/O. Writing it is `AttemptService.write_prompt` (5.6).
- `unlit/modules/workflow/application/logic/brief.py`: `FEEDBACK_HEADING = "## feedback on the previous attempt"`.
  `append_feedback` imports it; it is never redefined or re-exported.
- `unlit/modules/workflow/domain/errors.py`: `EngineError(reason, *, phase=...)`; its message is
  `phase '<p>': <reason>`.
- `unlit/modules/workflow/domain/roles.py`: `RoleBundle` (`.name`, `.policy.default_model: dict[str, str]`).
- `unlit/kernel/limits.py`: `LimitHit(kind, resets_at, raw)`. `workflow` may import `kernel/`.
- The `harness` module's `Launch` answers `Launched(outcome, limit)`; the usage-limit hit is already read from the log,
  with the harness's clock, after a non-zero exit, and is `None` after a clean exit or a timeout
  (`unlit/modules/harness/contract/results.py:108-115`). So `classify` needs neither `am`'s `clock` nor its `adapter`:
  the limit comes in already read, as part of how the process ended (5.4). This card uses no clock.
- Sibling lanes of this milestone (S1) add `application/ports/files.py` (`Files`), `adapters/disk_files.py` and
  `tests/fakes/fake_files.py` on their own branches, not merged here. To avoid a conflict at integration, this card
  creates none of those paths; its port is `DispatchFiles` (5.5). `tests/fakes/fake_attempt_files.py` is `runstore`'s
  and is not touched.

## 4. Two calls made here (the maintainer may overrule)

1. **`workflow` owns its dispatch vocabulary.** `am`'s `Target` holds a `HarnessAdapter`, and its `Dispatch`,
   `HarnessAssignment` and `AttemptStatus` are `models.py` records. In `unlit` the harness adapters and
   `DEFAULT_HARNESS` live in `harness/domain/` and `harness/application/logic/registry.py`, outside `harness`'s
   contract, and `runs`' contract does not export `AttemptStatus`. So `Target` names the harness by its name, and
   `Dispatch`, `HarnessAssignment`, the verdict statuses and how a process ended are `workflow`'s own values. The set of
   harness names and the default one are given to `resolve_target` by its caller. The runner card (03.4.4.3) supplies
   them from the `harness` module and turns `Launched` into `ProcessEnd`.
2. **`next_attempt` takes the card's folder.** `am` builds it from `paths.run_dir(run_id) / card`; in `unlit` the run
   tree's layout is `runstore`'s (`StoreLayout.attempt_path`), which its contract does not publish. The caller hands in
   the card's folder; the runner card decides where it comes from.

## 5. Observable behaviour

### 5.1 Values (`unlit/modules/workflow/domain/dispatch.py`)

- `RESULT_NAME = "result.json"`: the result file in every attempt folder.
- `DEFAULT_TIMEOUT = 1800.0`: seconds one attempt gets unless told otherwise.
- `VerdictStatus = Literal["ok", "schema_invalid", "gate_failed", "harness_error"]`.
- `HarnessAssignment`: frozen pydantic record, unknown keys refused, `harness: str` and `model: str`, each at least
  one character (as `am:models.py:175-179`).
- `Dispatch`: frozen pydantic record, unknown keys refused: `harness`, `model`, `role` (each at least one character),
  `cwd: Path`, `prompt_path: Path`, `result_path: Path`, `timeout: float = DEFAULT_TIMEOUT`, greater than 0 and finite
  (as `am:models.py:100-109`). An empty name, a timeout of `0`, a negative one, `inf` or `nan` is refused with a
  `ValidationError`.
- `Target`: frozen dataclass, `harness: str`, `model: str`.
- `ProcessEnd`: frozen dataclass, how one harness process ended: `exit_code: int | None`, `timed_out: bool`,
  `duration: float`, `limit: LimitHit | None`.
- `Verdict`: frozen dataclass: `status: VerdictStatus`, `result: Any = None`, `detail: str | None = None`,
  `fatal: bool = False`, `timed_out: bool = False`, `limit: LimitHit | None = None`. Two verdicts with the same fields
  are equal.
- `ResultModel`: a `Protocol` for what judging a result needs from a result model (`model_validate`, and the
  validated instance's `model_dump(mode="json")`), in the way `domain/prompt.py`'s `ResultSchema` stands in for a
  pydantic model in `logic/`. Every model of `domain/results.py` satisfies it.
- `Verdict.of_result_text(result_path, text, model) -> Verdict` (classmethod): judges the text of a result file
  that was read:
  - text that is not JSON: `schema_invalid`, detail `f"{result_path} is not valid JSON: {error}"`;
  - JSON the model refuses (`pydantic.ValidationError`): `schema_invalid`, detail `str(error)` (it names the failing
    field);
  - otherwise: `ok`, `result` the validated instance's `model_dump(mode="json")` (a plain dict, never the model).

`Adopted` is not brought here: nothing in this card uses it, and an unused value is dead code. It lands with adoption
(card 03.4.4.4).

### 5.2 `resolve_target(role, harness_map, harnesses, *, default_harness, phase) -> Target` (`application/logic/dispatch.py`)

`harness_map: Mapping[str, HarnessAssignment]` (keyed by role name), `harnesses: Collection[str]` (the harness names
that have an adapter).

1. An entry for `role.name` in `harness_map` picks its harness; with none, the harness is `default_harness`.
2. A harness not in `harnesses` raises `EngineError(phase=phase)`, reason
   `role '<role>' is routed to harness '<h>', which has no adapter (adapters: <sorted names, ", "-joined, or "none">)`.
3. With an entry, the target is `(entry.harness, entry.model)`, whatever the role's policy says.
4. With no entry, the model is `role.policy.default_model[harness]`; when the policy has none for that harness,
   `EngineError(phase=phase)`, reason `role '<role>' has no default model for harness '<h>' in its policy.toml (it
   has: <sorted keys or "nothing">) and the run's harness_map assigns none`.

Both texts are `am`'s, byte for byte.

### 5.3 `build_dispatch(*, target, role, cwd, prompt_path, attempt_dir, timeout) -> Dispatch` (`application/logic/dispatch.py`)

`Dispatch(harness=target.harness, model=target.model, role=role.name, cwd=cwd, prompt_path=prompt_path,
result_path=attempt_dir / RESULT_NAME, timeout=timeout)`. Nothing is read or created.

### 5.4 `exit_verdict(end: ProcessEnd) -> Verdict | None` (`application/logic/dispatch.py`)

The order is `am`'s and is load-bearing:

1. `end.timed_out`: `Verdict("harness_error", detail=f"the harness timed out and was killed after {end.duration:.1f}s",
   timed_out=True)`; `limit` stays `None`.
2. `end.exit_code != 0` (`None` included): `Verdict("harness_error", detail=f"the harness exited {end.exit_code}",
   limit=end.limit)`; `timed_out` is `False`.
3. Otherwise `None`: the result file decides (5.6). A `limit` on a clean exit is dropped: only a failing exit is a
   usage-limit hit.

### 5.5 The port `DispatchFiles` (`application/ports/dispatch_files.py`)

A `Protocol`, in the module's words; its first users are `AttemptService`'s methods (5.6), in this card:

- `is_folder(path) -> bool`: a folder exists at `path`, symlinks followed; a missing path or a file is `False`; never
  raises.
- `is_file(path) -> bool`: a regular file exists at `path`, symlinks followed; a missing path or a folder is `False`;
  never raises.
- `read_text(path) -> str`: the whole file decoded as strict UTF-8. Raises `UnicodeDecodeError` for bytes that are not
  UTF-8 and the `OSError` the file system gives for anything else (missing, a folder, refused).
- `write_text(path, text) -> None`: replaces the file at `path` with `text` encoded as UTF-8; a missing folder is not
  created and raises `FileNotFoundError`; any other failure raises its `OSError`.

The adapter `LocalDispatchFiles` (`adapters/local_dispatch_files.py`) implements it on the local disk (it may use
`unlit/infra/files.py`'s `LocalFiles` where a method there has the same contract, for example `is_folder`). The fake
`FakeDispatchFiles` (`tests/fakes/fake_dispatch_files.py`) implements it over in-memory folders and files (bytes, or an
`OSError` to raise on read or write) and records what was written.

### 5.6 `AttemptService(files: DispatchFiles)` (`application/services/attempt_service.py`)

- `next_attempt(card_folder, phase) -> int`: one more than the number of folders `card_folder / f"{phase}.1"`,
  `f"{phase}.2"`, ... that exist in a row. `1` when the first is missing. Numbers are per phase. Something at
  `<phase>.N` that is not a folder (a plain file) stops the count, as `runstore`'s `LocalRunTree.highest_attempt`
  does (deviation, 5.7). Creates nothing.
- `write_prompt(rendered, attempt_dir) -> Path`: writes `rendered.text` to `attempt_dir / "prompt.txt"` as UTF-8,
  replacing an earlier attempt's file, and returns that path. Any `OSError` becomes `EngineError(phase=rendered.phase)`,
  reason `cannot write the prompt to <path>: <ErrorClass>: <error>`, raised `from` the `OSError`; a missing
  `attempt_dir` is that case, and it is not created.
- `read_result(result_path, model) -> Verdict`, the file half of classification:
  1. `model is None`: `Verdict("ok")`. `result_path` (which may be `None`) is never touched: no port call.
  2. `result_path is None` or not `is_file`: `Verdict("harness_error", detail=f"the harness wrote no result file at
     {result_path}")`.
  3. `read_text` raises `UnicodeDecodeError`: `schema_invalid`, `f"{result_path} is not valid UTF-8 text: {error}"`.
  4. `read_text` raises another `OSError`: `schema_invalid`,
     `f"{result_path} cannot be read: {type(error).__name__}: {error}"`.
  5. Otherwise `Verdict.of_result_text(result_path, text, model)`.
- `classify(end, result_path, model) -> Verdict`: `exit_verdict(end)` when it is not `None`; then nothing is read, and
  a valid result file on disk does not rescue a timeout or a failing exit. Otherwise `read_result(result_path, model)`.
  A phase with no result model is judged on its exit alone. How the process ended carries no log, so its output is
  never read as a result.

A verdict of `ok` means "the result file is good"; gates run later (sibling card) and may still fail it.

### 5.7 Text helpers (`application/logic/dispatch.py`)

- `append_feedback(brief, feedback: Sequence[str]) -> str`: `brief` with its leading and trailing newlines stripped,
  then one section per feedback block in order, each `FEEDBACK_HEADING + "\n" + block.strip("\n")`, sections joined by
  one blank line (`"\n\n"`), and one `"\n"` at the end. Interior text is untouched. With no feedback it is the brief,
  stripped, plus `"\n"`. Appended to a brief that `compose_brief` built, it follows the process-safety block and
  leaves the brief as its prefix.
- `broken_gate_message(phase_name, detail: Mapping[str, Any]) -> str`, from the keys `gate`, `reason`, `error`,
  `returned_type`:
  - `reason == "raised"`: `phase '<p>' gate '<g>' raised <ErrorClass>: <error>; a gate returns None to pass or a
    mapping verdict to fail, so this is a broken gate rather than a failed attempt`;
  - any other reason: `phase '<p>' gate '<g>' returned <returned_type>; a gate returns None to pass or a mapping
    verdict to fail, and anything else would be read as a pass by accident`.

Both texts are `am`'s, byte for byte. Nothing in this card calls `broken_gate_message`; it is a public pure function
whose caller (the runner, card 03.4.4.3) records its text. If `xarch check --strict` reports it as unreached outside
tests, the plan stops and says so (the card's rule) rather than moving it.

### 5.8 Deviation

One section in `docs/project/engine-deviations.md`, in the file's style: **`next_attempt` counts attempt folders
only.**
- **`am`:** `next_attempt` is `paths.highest_attempt + 1`, which counts anything at `<phase>.N` (a plain file too)
  and creates the run's folder.
- **`unlit`:** `AttemptService.next_attempt` counts only folders in a row and creates nothing, as
  `LocalRunTree.highest_attempt` already does (section "`highest_attempt` reads like `recorded_attempts`").
- **Differs from:** `am`'s `test_next_attempt_equals_highest_attempt_plus_one_on_disk`, whose setup makes folders only,
  so no `am` test pins the plain-file case. No recording reaches it.
- **Commit:** the commit that adds `next_attempt`.
- **Milestone 5:** the replay need expect nothing.

No other deviation was found in lines 1-380; none is invented.

## 6. Placement (each path checked with `uv run xarch where`; the planner re-runs it before creating a file)

| Path | Part | Test (tier) |
|---|---|---|
| `unlit/modules/workflow/domain/dispatch.py` | `domain/` (pydantic allowed; no clock, no I/O) | `tests/modules/workflow/domain/test_dispatch.py` (unit) |
| `unlit/modules/workflow/application/logic/dispatch.py` | `application/logic/` (no library) | `tests/modules/workflow/application/logic/test_dispatch.py` (unit) |
| `unlit/modules/workflow/application/ports/dispatch_files.py` | `application/ports/` | `tests/modules/workflow/application/ports/test_dispatch_files.py` (integration: the fake honours the port, in the shape of `test_role_files.py`) |
| `unlit/modules/workflow/application/services/attempt_service.py` | `application/services/` (no library) | `tests/modules/workflow/application/services/test_attempt_service.py` (integration: the real service over `FakeDispatchFiles`, in the shape of `tests/modules/harness/application/services/test_launch_service.py`; the folder gets an `__init__.py`) |
| `unlit/modules/workflow/adapters/local_dispatch_files.py` | `adapters/` | `tests/modules/workflow/adapters/test_local_dispatch_files.py` (unit: the real disk under `tmp_path`) |
| `tests/fakes/fake_dispatch_files.py` | fake | proven by the port test above |

The service imports no pydantic: its `model` parameter is typed with `ResultModel` (5.1). No controller use case or
`contract/` change in this card (M4 §3, lines 76-80: use cases land with the last card of their story).

## 7. Tests

Each test is one Given/When/Then table where several cases share a shape (`pytest.param(..., id=...)`), and names no
private name. No test reads the wall clock.

### 7.1 Unit, `tests/modules/workflow/domain/test_dispatch.py` (domain values: nothing outside is touched)

- `test_of_result_text`: rows `valid json the model accepts is ok with its json dump` (result is a `dict`, not the
  model), `json the model refuses is schema_invalid naming the field`, `text that is not json is schema_invalid`
  (detail starts with `<path> is not valid JSON:`). Use a small `pydantic` model declared in the test, as `am`'s
  `FakeResult`.
- `test_the_dispatch_record_refuses`: rows for an empty `harness`, `model`, `role`, a timeout of `0`, `-1`, `inf`,
  `nan`, an unknown key: each raises `ValidationError`. Plus `test_the_dispatch_record_defaults_its_timeout`
  (`DEFAULT_TIMEOUT`).
- `test_a_harness_assignment_refuses_an_empty_name` (rows for `harness`, `model`).

### 7.2 Unit, `tests/modules/workflow/application/logic/test_dispatch.py` (pure functions)

Roles are built as `RoleBundle` values in the test (as `test_role_files.py` builds one), with
`default_model={"claude": "sonnet", "fake": "fake-model"}`.

- `test_resolve_target`: rows `an explicit harness assignment wins` (`fake`, `chosen-model`), `an unassigned role
  falls back to the default harness and its policy model` (`claude`, `sonnet`).
- `test_resolve_target_refuses`: rows `a harness with no adapter is a named engine error` (assigned `codex`; reason
  names `'codex'` and lists the adapters), `no adapters at all lists none`, `a role with no default model for the
  harness is a named engine error`. Each asserts `.phase == "explore"` and the whole reason.
- `test_build_dispatch_points_at_the_attempt_folders_result_file`: every field, `result_path == attempt_dir /
  "result.json"`, `timeout == 90.0`.
- `test_exit_verdict`: rows `a timeout is a harness error marked timed out` (the detail has `timed out` and `1.2s` for
  `duration=1.25`, `limit is None`), `a non-zero exit is a harness error not timed out`, `a non-zero exit carries its
  limit hit`, `a non-zero exit without a limit has none`, `a missing exit code that is not a timeout is a harness
  error`, `a clean exit leaves the verdict to the result file` (`None`), `a clean exit drops a limit` (`None`).
- `test_append_feedback`: rows `one block follows the brief under the heading`, `blocks keep their order, one heading
  each`, `surrounding newlines are stripped and interior text kept`, `no feedback is the brief with one newline`. One
  row asserts the heading is `brief.FEEDBACK_HEADING` (the reuse).
- `test_append_feedback_follows_the_process_safety_block`: a brief from `compose_brief` (as
  `test_brief.py::test_feedback_still_appends_after_the_process_safety_block` builds it) with two blocks: the result
  starts with the brief and the safety block comes before the first heading.
- `test_broken_gate_message`: rows `a gate that raised names the error class and message`, `a gate that returned
  something else names the type`. Each asserts the whole text.

### 7.3 Integration, `tests/modules/workflow/application/ports/test_dispatch_files.py`

`test_the_fake` and `test_the_fake_refuses` tables, typed as `DispatchFiles`: folder and file answers; `read_text`
decodes, raises `UnicodeDecodeError` on held non-UTF-8 bytes and raises a held `OSError`; `write_text` into a known
folder is read back and replaces; `write_text` into an unknown folder raises `FileNotFoundError` and adds no folder.

### 7.4 Integration, `tests/modules/workflow/application/services/test_attempt_service.py`

The real `AttemptService` over `FakeDispatchFiles`. The paths are plain `Path`s, nothing on disk.

- `test_next_attempt`: rows `the first attempt is numbered one`, `existing attempts are never reused` (folders 1, 2:
  `3`), `numbers are per phase` (`explore.1` exists: `implement` is `1`), `zero one and three existing` (three rows,
  `n + 1`), `a gap stops the count` (1 and 3: `2`), `a plain file is not an attempt` (file `explore.1`: `1`).
- `test_write_prompt`: rows `the prompt lands in the attempt folder as utf-8` (path `attempt_dir/prompt.txt`, bytes
  `text.encode("utf-8")`, with a non-ASCII character), `an earlier attempt's prompt is replaced`.
- `test_write_prompt_refuses`: rows `a missing folder is named and not created` (`EngineError`, `.phase` the rendered
  phase, the path in the message, the fake gained no folder), `a refused write names its error class`
  (`PermissionError` held: `PermissionError` in the reason). The `__cause__` is the `OSError`.
- `test_read_result`: rows `no model is ok without touching the path` (the fake records no call), `no model and no
  path is ok`, `a missing file is a harness error`, `a folder is not a result file`, `no path with a model is a
  harness error`, `bytes that are not utf-8 are schema invalid` (detail has `UTF-8`), `an unreadable file is schema
  invalid naming its error class`, `text that is not json is schema invalid`, `json the model refuses is schema
  invalid`, `a valid file is ok with its dump`. Each asserts the whole `Verdict`.
- `test_classify`: rows `a valid result after a clean exit is ok`, `a clean exit is read_result` (equal verdicts),
  `a timeout never reads the result` (valid file held: `harness_error`, `timed_out`, `result None`), `a non-zero exit
  never reads the result`, `a non-zero exit keeps its limit hit`, `a clean exit with a limit is judged on the file`,
  `a result-less phase is ok with no result at all`, `a result-less phase judges a bad exit on status alone` (two rows:
  timeout, exit 2), `a result-less phase never reads a result file that is there`, `a result-less phase with no file
  is ok`, `a missing result after exit zero is a harness error`, `a good log does not rescue a bad result file` (the
  fake holds a valid result at a `stdout.log` path and an invalid one at the result path: `schema_invalid`).

### 7.5 Unit, `tests/modules/workflow/adapters/test_local_dispatch_files.py` (real files under `tmp_path`)

`is_folder` and `is_file` for a folder, a file, a missing path and a symlink to each; `read_text` of UTF-8 text, of
non-UTF-8 bytes (`UnicodeDecodeError`), of a missing path (`FileNotFoundError`) and of a folder (`IsADirectoryError`);
`write_text` writes the exact UTF-8 bytes, replaces an existing file, and into a missing folder raises
`FileNotFoundError` with the folder still missing afterwards.

## 8. Test map

### 8.1 `docs/project/engine-test-map/test_dispatch.md` (new; this card creates it for the whole file)

Layout as `README.md` says: `Source:` line (`am` `tests/test_dispatch.py`, card `d0d50a8e`), `## Findings`,
`## Where each name went`, `## Tests` with columns `am test | verdict | unlit test | note`, one row for each of the 138
test functions (count with `grep -c '^def test_\|^async def test_'`; a parametrized test is one row with `[n]`, as
`test_prompt.md` writes them). A line says no seam case exists for this card: `steps.json` has no `dispatch`,
`classify` or `resolve_target` call, so there is no `steps_seam_*.md` for it.

Rows this card fills (not `left`), each naming the `unlit` test or table row by the abbreviations the map defines:

| `am` lines | Tests | Verdict and target |
|---|---|---|
| 60, 64, 73, 93 | `next_attempt` | reshaped, `test_next_attempt[...]` |
| 79 | `test_next_attempt_is_one_past_paths_highest_attempt` | reshaped, `test_next_attempt[zero one and three existing]`: it monkeypatched a private seam; the count itself is proved |
| 113 | the written prompt | reshaped, `test_write_prompt[the prompt lands ...]` |
| 204, 219, 229, 244 | `resolve_target` | reshaped, `test_resolve_target[...]` / `test_resolve_target_refuses[...]`; the adapter is named, not held (call 1) |
| 323 | `build_dispatch` | reshaped |
| 348-509 (16 tests) | `classify`, `read_result` | reshaped, rows of `test_classify`, `test_read_result`, `test_of_result_text` |
| 3070 | `test_only_a_failing_exit_can_be_a_limit_hit` | reshaped, `test_exit_verdict[...]` and `test_classify[a non-zero exit keeps its limit hit]`: the harness reads the log (Finding) |

`left` rows:

- 101 `test_the_attempt_directory_is_outside_the_worktree`: the attempt folder's place is `StoreLayout.attempt_path`'s
  (proven in `test_paths.md`); making it for an attempt is card 03.4.4.3.
- 1479, 1622, 1651 (broken gates through `AgentRunner`): card 03.4.4.3; the note says the text is proved by
  `test_broken_gate_message`.
- 2142-2226 (feedback through the runner): card 03.4.4.3; the note names `test_append_feedback`.
- Every other test from line ~513 on: `left` with `card 03.4.x.y` naming the sibling: the runner of an agent phase,
  gates, retries, timeouts, the prompt per attempt, `on_spawn` (03.4.4.3); usage-limit waits and `adopt` (03.4.4.4);
  anything that drives the engine or the bridge (the runtime card that brings it, 03.4.6.x). The planner reads each
  test to choose.

`## Findings`, each ending with its closing:

1. The harness names and the default harness are given to `resolve_target`; no test proves they are the `harness`
   module's real ones. Closed by card 03.4.4.3.
2. `next_attempt` takes the card's folder; no test proves the folder is the run tree's. Closed by card 03.4.4.3.
3. `classify` takes the limit hit already read by the `harness` module (`Launched.limit`), so `am`'s `clock` and
   `adapter.limit_hit` parameters are gone; the reading is proven by `test_launch_service.py`. None, by design.
4. `ProcessEnd` carries no log path, so `classify` cannot read the log as a result (`am`'s "stdout is never the
   channel" holds by construction as well as by the table row). None, by design.
5. `next_attempt` counts folders only (deviation, 5.8). None, by design.
6. `Adopted` is not brought (5.1). Closed by card 03.4.4.4.

### 8.2 `docs/project/engine-test-map/test_prompt.md` (edited)

- Rows :552, :562, :572 become `reshaped`, naming `test_write_prompt[...]`, `test_write_prompt_refuses[...]` and the
  adapter's write test.
- Row :584 (`..._dispatch_reuses_it`): the note says the reuse is proven by `test_append_feedback[...]` (the heading
  row); row :1087: the `_append_feedback` half is proven by `test_append_feedback_follows_the_process_safety_block`.
- Findings 3 and 5 are rewritten to end with `Closed by card \`d0d50a8e\` (03.4.4.2).`; the `Tests` line "Five rows are
  `left` (40, 41, 42, 72, 87)" becomes two (72, 87).

### 8.3 `docs/project/engine-test-map/README.md` (edited)

Findings 35 and 37 end with `Closed by card \`d0d50a8e\` (03.4.4.2).` (as finding 1 at line 101 does). The `Not yet
brought over` source row for milestone 4 drops `RenderedPrompt.write` and findings 3 and 5 from its list of what is left
of `prompt.py`. The milestone-4 section of the README is card S7's, not this card's.

## 9. Out of scope

- `AgentRunner`, the retry loop, gates on an agent phase, the one-shot redispatch, timeouts per phase, the brief per
  attempt, `STDOUT_NAME`, `_spawn_kwargs` and the launch through the `harness` module (card 03.4.4.3).
- `MAX_LIMIT_WAITS`, `LIMIT_MARGIN` and the other limit-wait constants, the limit wait loop, `adopt`, `Adopted` and
  `_recorded_phase` (card 03.4.4.4).
- Any port over the `harness` or `runs` modules, any controller use case or `contract/` change, any change to
  `harness`.
- The general `Files` port of the S1 cards; this card does not create or edit `ports/files.py`, `adapters/disk_files.py`
  or `tests/fakes/fake_files.py`.
- Everything under `tests/scenario/`, and the pinned `am` checkout: read, never edited.

## 10. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green, with the three meta-tests of
`tests/architecture/` (map rows name real tests, findings name their closing, no wall clock). If a guard blocks a
placement above (for example a service or a logic function that nothing in `unlit/` calls yet), the plan stops and says
so; it never loosens the profile, a guard, a gate or an existing test.


---

# 03.4.4.2 workflow: dispatch, the target, the dispatch record, classification and reading a result — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the `workflow` module the decision and file parts of an agent phase's dispatch (`resolve_target`,
`build_dispatch`, `exit_verdict`, `append_feedback`, `broken_gate_message`, and an `AttemptService` with
`next_attempt`, `write_prompt`, `read_result`, `classify` over a `DispatchFiles` port), with no process started and no
run engine, each proved on its own under `uv run pytest -q`.

**Architecture:** The values (`Dispatch`, `HarnessAssignment`, `Target`, `ProcessEnd`, `Verdict`, `ResultModel`) live
in `unlit/modules/workflow/domain/dispatch.py`; the pure rules in `application/logic/dispatch.py`; everything that
touches an attempt's files goes through the new `DispatchFiles` port (`application/ports/dispatch_files.py`), with the
disk adapter `LocalDispatchFiles` and the fake `FakeDispatchFiles`; `AttemptService` (`application/services/
attempt_service.py`) sequences the port calls. No controller use case and no `contract/` change.

**Tech Stack:** Python 3.13, pydantic 2 (domain only), pytest, ruff, xarch 0.4.0 (`uv run xarch where`,
`uv run xarch check --strict`).

**Spec:** `docs/superpowers/specs/03-4-4-2-workflow-d0d50a8e.md` (copied in full above).

## Global Constraints

- Gates, all green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted). Docstrings state the contract
  only: never history, implementation, or a comparison with `am`.
- `pygents` only in `workflow/adapters/`; this card uses none. `pydantic` only in `domain/` (and in the domain's unit
  test). `application/logic/` and `application/services/` import no library; their tests import no `pydantic`.
- No test reaches a private name (`_x`); nothing skipped or `xfail`; no test reads or waits on the wall clock.
- Every table test is one `@pytest.mark.parametrize("a, b, c", [pytest.param(..., id="...")])` whose body has no `if`,
  `match`, `try`, `for` or `while`; a case of another shape is a standalone test beside it.
- Error texts of `resolve_target`, `exit_verdict`, `read_result`, `Verdict.of_result_text`, `write_prompt` and
  `broken_gate_message` are `am`'s, byte for byte (copied below).
- Never touch `tests/scenario/`, `/home/mtts/Code/agent-manager-pin`, the profile `architecture/unlit/unlit.yaml`,
  `tests/architecture/test_rules.py`, `unlit/modules/harness/`, `ports/files.py`, `adapters/disk_files.py`,
  `tests/fakes/fake_files.py` or `tests/fakes/fake_attempt_files.py`.
- If `uv run xarch check --strict` reports something these steps cannot fix without loosening the profile, a guard or a
  test (for example a `no-twins` report of `workflow`'s `Dispatch` against `runs`' `Dispatch`, or a dead-code report of
  `broken_gate_message`), stop and report it; do not move code to escape the rule.
- Never `pkill`/`killall`; stop a stuck command with `timeout 300 ...`.

## Review Focus

1. **A result file holding bytes that are not UTF-8** (a harness writing Latin-1): `schema_invalid` naming UTF-8,
   never an uncaught `UnicodeDecodeError`. Pinned by Task 4's `test_read_result[bytes that are not utf-8 are schema
   invalid]` and Task 3's `test_read_text_refuses[bytes that are not utf-8]`.
2. **A result path that is a folder, or a dangling symlink**: no result file, so `harness_error`, never an
   `IsADirectoryError` from a read. Pinned by Task 4's `test_read_result[a folder is not a result file]` and Task 3's
   `test_is_folder_and_is_file[a dangling symlink is neither]`.
3. **A result file the engine may not read** (permissions): `schema_invalid` naming the error class. Pinned by Task 4's
   `test_read_result[an unreadable file is schema invalid naming its error class]`.
4. **`is_folder`/`is_file` on a path under a folder the process cannot enter**: `False`, never a `PermissionError`
   (the port says "never raises", and `Path.is_dir` on Python 3.13 re-raises `EACCES`). Pinned by Task 3's
   `test_a_path_under_a_folder_that_cannot_be_entered_is_neither`.
5. **A timeout that also carries a limit hit, and a dispatch timeout of `nan` or `inf`**: the timeout verdict keeps
   `limit=None` and `timed_out=True`; the record refuses a non-finite timeout. Pinned by Task 2's `test_exit_verdict[a
   timeout drops a limit]` and Task 1's `test_the_dispatch_record_refuses[a timeout of nan, a timeout of inf]`.

## File structure

| File | Responsibility |
|---|---|
| `unlit/modules/workflow/domain/dispatch.py` (create) | `RESULT_NAME`, `DEFAULT_TIMEOUT`, `VerdictStatus`, `HarnessAssignment`, `Dispatch`, `Target`, `ProcessEnd`, `ResultModel`, `Verdict` (+ `Verdict.of_result_text`) |
| `unlit/modules/workflow/application/logic/dispatch.py` (create) | `resolve_target`, `build_dispatch`, `exit_verdict`, `append_feedback`, `broken_gate_message` |
| `unlit/modules/workflow/application/ports/dispatch_files.py` (create) | the `DispatchFiles` Protocol |
| `unlit/modules/workflow/adapters/local_dispatch_files.py` (create) | `LocalDispatchFiles`, the port on the local disk |
| `unlit/modules/workflow/application/services/attempt_service.py` (create) | `AttemptService`: `next_attempt`, `write_prompt`, `read_result`, `classify` |
| `tests/fakes/fake_dispatch_files.py` (create) | `FakeDispatchFiles`, in-memory folders and files, records calls and writes |
| `tests/modules/workflow/domain/test_dispatch.py` (create) | unit: the values |
| `tests/modules/workflow/application/logic/test_dispatch.py` (create) | unit: the pure functions |
| `tests/modules/workflow/application/ports/test_dispatch_files.py` (create) | integration: the fake honours the port |
| `tests/modules/workflow/adapters/test_local_dispatch_files.py` (create) | unit: the adapter on real files under `tmp_path` |
| `tests/modules/workflow/application/services/__init__.py` (create, empty) | the test package |
| `tests/modules/workflow/application/services/test_attempt_service.py` (create) | integration: the real service over the fake |
| `docs/project/engine-deviations.md` (modify) | the section "`next_attempt` counts attempt folders only" |
| `docs/project/engine-test-map/test_dispatch.md` (create) | the map of `am`'s `tests/test_dispatch.py` (138 rows) |
| `docs/project/engine-test-map/test_prompt.md` (modify) | rows 552, 562, 572, 584, 1087; Findings 3 and 5; the `left` count |
| `docs/project/engine-test-map/README.md` (modify) | Findings 35 and 37 closed; the `Not yet brought over` row for milestone 4 |

Before creating each file, run `uv run xarch where <path>` and check it names the part in the table above (the planner
ran it for every path: each answer matched).

---

### Task 1: The dispatch values (`domain/dispatch.py`)

**Files:**
- Create: `unlit/modules/workflow/domain/dispatch.py`
- Test: `tests/modules/workflow/domain/test_dispatch.py`

**Interfaces:**
- Consumes: `unlit.kernel.limits.LimitHit(kind, resets_at, raw)`.
- Produces (every later task imports these from `unlit.modules.workflow.domain.dispatch`):
  - `RESULT_NAME: str = "result.json"`, `DEFAULT_TIMEOUT: float = 1800.0`
  - `VerdictStatus = Literal["ok", "schema_invalid", "gate_failed", "harness_error"]`
  - `HarnessAssignment(harness: str, model: str)` (frozen pydantic, extra keys refused)
  - `Dispatch(harness: str, model: str, role: str, cwd: Path, prompt_path: Path, result_path: Path, timeout: float = DEFAULT_TIMEOUT)` (frozen pydantic)
  - `Target(harness: str, model: str)` (frozen dataclass)
  - `ProcessEnd(exit_code: int | None, timed_out: bool, duration: float, limit: LimitHit | None)` (frozen dataclass)
  - `ResultModel` (Protocol: classmethod `model_validate(obj) -> Any`)
  - `Verdict(status, result=None, detail=None, fatal=False, timed_out=False, limit=None)` (frozen dataclass) and
    `Verdict.of_result_text(result_path: Path, text: str, model: type[ResultModel]) -> Verdict`

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/domain/test_dispatch.py`:

```python
import math
from pathlib import Path

import pytest
from pydantic import BaseModel, ConfigDict, ValidationError

from unlit.modules.workflow.domain.dispatch import DEFAULT_TIMEOUT, Dispatch, HarnessAssignment, Verdict

RESULT = Path("/data/unlit/runs/r1/bf8e415b/explore.1/result.json")
BASE = {
    "harness": "claude",
    "model": "sonnet",
    "role": "explorer",
    "cwd": Path("/w/task-bf8e415b"),
    "prompt_path": Path("/data/unlit/runs/r1/bf8e415b/explore.1/prompt.txt"),
    "result_path": RESULT,
}


class SummaryResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str
    ok: bool = True


@pytest.mark.parametrize("text, then", [
    pytest.param('{"summary": "explored the tree", "ok": true}',
                 Verdict("ok", result={"summary": "explored the tree", "ok": True}),
                 id="valid json the model accepts is ok with its json dump"),
    pytest.param("I could not produce JSON, sorry.",
                 Verdict("schema_invalid", detail=f"{RESULT} is not valid JSON: Expecting value: line 1 column 1 (char 0)"),
                 id="text that is not json is schema_invalid"),
])
def test_of_result_text(text, then):
    assert Verdict.of_result_text(RESULT, text, SummaryResult) == then


def test_json_the_model_refuses_is_schema_invalid_with_the_models_own_text():
    with pytest.raises(ValidationError) as refused:
        SummaryResult.model_validate({"ok": True})

    verdict = Verdict.of_result_text(RESULT, '{"ok": true}', SummaryResult)

    assert verdict == Verdict("schema_invalid", detail=str(refused.value))
    assert "summary" in verdict.detail


@pytest.mark.parametrize("fields", [
    pytest.param({**BASE, "harness": ""}, id="an empty harness"),
    pytest.param({**BASE, "model": ""}, id="an empty model"),
    pytest.param({**BASE, "role": ""}, id="an empty role"),
    pytest.param({**BASE, "timeout": 0}, id="a timeout of 0"),
    pytest.param({**BASE, "timeout": -1.0}, id="a negative timeout"),
    pytest.param({**BASE, "timeout": math.inf}, id="a timeout of inf"),
    pytest.param({**BASE, "timeout": math.nan}, id="a timeout of nan"),
    pytest.param({**BASE, "launcher": "direct"}, id="an unknown key"),
])
def test_the_dispatch_record_refuses(fields):
    with pytest.raises(ValidationError):
        Dispatch(**fields)


def test_the_dispatch_record_defaults_its_timeout():
    assert Dispatch(**BASE).timeout == DEFAULT_TIMEOUT == 1800.0


def test_the_dispatch_record_cannot_be_changed():
    record = Dispatch(**BASE)

    with pytest.raises(ValidationError):
        record.timeout = 90.0


@pytest.mark.parametrize("fields", [
    pytest.param({"harness": "", "model": "sonnet"}, id="an empty harness"),
    pytest.param({"harness": "claude", "model": ""}, id="an empty model"),
    pytest.param({"harness": "claude", "model": "sonnet", "role": "explorer"}, id="an unknown key"),
])
def test_a_harness_assignment_refuses_an_empty_name(fields):
    with pytest.raises(ValidationError):
        HarnessAssignment(**fields)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/workflow/domain/test_dispatch.py -q`
Expected: FAIL (collection error) with `ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.dispatch'`.

- [ ] **Step 3: Write the values**

Run `uv run xarch where unlit/modules/workflow/domain/dispatch.py` (expect `domain/ in module 'workflow'`), then
create `unlit/modules/workflow/domain/dispatch.py`:

```python
"""One attempt's dispatch record, how its harness process ended, and the verdict on how the attempt ended."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from unlit.kernel.limits import LimitHit

RESULT_NAME = "result.json"
"""The result file in every attempt folder."""

DEFAULT_TIMEOUT = 1800.0
"""Seconds one attempt gets unless told otherwise."""

VerdictStatus = Literal["ok", "schema_invalid", "gate_failed", "harness_error"]
"""The four ways one attempt ends."""


class _Record(BaseModel):
    """Every dispatch record: frozen, and unknown keys are refused."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class HarnessAssignment(_Record):
    """Which harness, by name, and which model a role is dispatched to."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)


class Dispatch(_Record):
    """Everything one harness process needs for one attempt. `timeout` is in seconds, finite and greater than 0."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)
    role: str = Field(min_length=1)
    cwd: Path
    prompt_path: Path
    result_path: Path
    timeout: float = Field(default=DEFAULT_TIMEOUT, gt=0, allow_inf_nan=False)


@dataclass(frozen=True)
class Target:
    """The harness, by name, and the model one phase's role is dispatched to."""

    harness: str
    model: str


@dataclass(frozen=True)
class ProcessEnd:
    """How one harness process ended.

    `exit_code` is `None` when the process reported none; `duration` is in seconds; `limit` is the usage-limit hit its
    log reported, already read, or `None`.
    """

    exit_code: int | None
    timed_out: bool
    duration: float
    limit: LimitHit | None


class ResultModel(Protocol):
    """A result model, as far as judging a result needs it.

    `model_validate` returns the validated instance or raises pydantic's `ValidationError`; the instance's
    `model_dump(mode="json")` is its plain JSON value. Every model of `domain/results.py` satisfies it.
    """

    @classmethod
    def model_validate(cls, obj: Any) -> Any: ...


@dataclass(frozen=True)
class Verdict:
    """How one attempt ended.

    `result` is the validated result's JSON dump on `ok`, else `None`; `detail` says why on a failure. `fatal` marks a
    failure no retry may fix; `timed_out` a `harness_error` whose process ran out its timeout; `limit` the usage-limit
    hit of a failing exit. Two verdicts with the same fields are equal.
    """

    status: VerdictStatus
    result: Any = None
    detail: str | None = None
    fatal: bool = False
    timed_out: bool = False
    limit: LimitHit | None = None

    @classmethod
    def of_result_text(cls, result_path: Path, text: str, model: type[ResultModel]) -> "Verdict":
        """The verdict on `text`, the content of the result file at `result_path`, judged by `model`.

        Text that is not JSON, or JSON the model refuses, is `schema_invalid` with the decoder's or the model's own
        message; otherwise `ok` with the validated instance's `model_dump(mode="json")`, a plain value, never the model.
        """
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            return cls("schema_invalid", detail=f"{result_path} is not valid JSON: {error}")
        try:
            validated = model.model_validate(data)
        except ValidationError as error:
            return cls("schema_invalid", detail=str(error))
        return cls("ok", result=validated.model_dump(mode="json"))
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/domain/test_dispatch.py -q`
Expected: PASS (16 tests).

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. (`no-twins` does not compare two `domain/` parts, so `runs`' `Dispatch` is not a twin; if it is
reported anyway, stop and report it, per Global Constraints.)

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/domain/dispatch.py tests/modules/workflow/domain/test_dispatch.py
git commit -m "feat(workflow): the dispatch record, the harness assignment, how a process ended and the verdict"
```

---

### Task 2: The pure rules (`application/logic/dispatch.py`)

**Files:**
- Create: `unlit/modules/workflow/application/logic/dispatch.py`
- Test: `tests/modules/workflow/application/logic/test_dispatch.py`

**Interfaces:**
- Consumes: from Task 1 `RESULT_NAME`, `Dispatch`, `HarnessAssignment`, `ProcessEnd`, `Target`, `Verdict`;
  `FEEDBACK_HEADING` and `compose_brief` from `unlit/modules/workflow/application/logic/brief.py`;
  `EngineError(reason, *, phase=...)` (`.reason`, `.phase`); `RoleBundle`, `Policy` from `domain/roles.py`.
- Produces (Task 4 imports `exit_verdict`; the runner card imports the rest):
  - `resolve_target(role: RoleBundle, harness_map: Mapping[str, HarnessAssignment], harnesses: Collection[str], *, default_harness: str, phase: str) -> Target`
  - `build_dispatch(*, target: Target, role: RoleBundle, cwd: Path, prompt_path: Path, attempt_dir: Path, timeout: float) -> Dispatch`
  - `exit_verdict(end: ProcessEnd) -> Verdict | None`
  - `append_feedback(brief: str, feedback: Sequence[str]) -> str`
  - `broken_gate_message(phase_name: str, detail: Mapping[str, Any]) -> str`

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_dispatch.py`:

```python
from pathlib import Path

import pytest

from unlit.kernel.limits import LimitHit
from unlit.modules.workflow.application.logic.brief import FEEDBACK_HEADING, PROCESS_SAFETY_BLOCK, compose_brief
from unlit.modules.workflow.application.logic.dispatch import (
    append_feedback,
    broken_gate_message,
    build_dispatch,
    exit_verdict,
    resolve_target,
)
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessAssignment, ProcessEnd, Target, Verdict
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

POLICY = Policy(allowed_tools=["Read"], default_model={"claude": "sonnet", "fake": "fake-model"}, max_attempts=2)
EXPLORER = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY)
FAKE_ONLY = RoleBundle(
    name="explorer",
    system="Standing instructions for explorer.\n",
    policy=Policy(allowed_tools=["Read"], default_model={"fake": "fake-model"}, max_attempts=2),
)
TDD = "# Test-driven development\n\n## Red\n\nWrite the failing test.\n"
ATTEMPT = Path("/data/unlit/runs/r1/bf8e415b/explore.1")
LIMIT = LimitHit("session", None, "You've hit your session limit")
TIMED_OUT = Verdict("harness_error", detail="the harness timed out and was killed after 1.2s", timed_out=True)
BROKEN_TAIL_RAISED = (
    "; a gate returns None to pass or a mapping verdict to fail, so this is a broken gate rather than a failed attempt"
)
BROKEN_TAIL_RETURNED = (
    "; a gate returns None to pass or a mapping verdict to fail, and anything else would be read as a pass by accident"
)


@pytest.mark.parametrize("harness_map, harnesses, then", [
    pytest.param({"explorer": HarnessAssignment(harness="fake", model="chosen-model")}, {"claude", "fake"},
                 Target("fake", "chosen-model"), id="an explicit harness assignment wins"),
    pytest.param({}, {"claude"}, Target("claude", "sonnet"),
                 id="an unassigned role falls back to the default harness and its policy model"),
])
def test_resolve_target(harness_map, harnesses, then):
    assert resolve_target(EXPLORER, harness_map, harnesses, default_harness="claude", phase="explore") == then


@pytest.mark.parametrize("role, harness_map, harnesses, reason", [
    pytest.param(EXPLORER, {"explorer": HarnessAssignment(harness="codex", model="o-whatever")}, {"fake", "claude"},
                 "role 'explorer' is routed to harness 'codex', which has no adapter (adapters: claude, fake)",
                 id="a harness with no adapter is a named engine error"),
    pytest.param(EXPLORER, {}, set(),
                 "role 'explorer' is routed to harness 'claude', which has no adapter (adapters: none)",
                 id="no adapters at all lists none"),
    pytest.param(FAKE_ONLY, {}, {"claude", "fake"},
                 "role 'explorer' has no default model for harness 'claude' in its policy.toml (it has: fake) and the "
                 "run's harness_map assigns none",
                 id="a role with no default model for the harness is a named engine error"),
])
def test_resolve_target_refuses(role, harness_map, harnesses, reason):
    with pytest.raises(EngineError) as caught:
        resolve_target(role, harness_map, harnesses, default_harness="claude", phase="explore")

    assert (caught.value.phase, caught.value.reason) == ("explore", reason)


def test_build_dispatch_points_at_the_attempt_folders_result_file():
    built = build_dispatch(
        target=Target("fake", "fake-model"),
        role=EXPLORER,
        cwd=Path("/w/task-bf8e415b"),
        prompt_path=ATTEMPT / "prompt.txt",
        attempt_dir=ATTEMPT,
        timeout=90.0,
    )

    assert built == Dispatch(
        harness="fake",
        model="fake-model",
        role="explorer",
        cwd=Path("/w/task-bf8e415b"),
        prompt_path=ATTEMPT / "prompt.txt",
        result_path=ATTEMPT / "result.json",
        timeout=90.0,
    )


@pytest.mark.parametrize("end, then", [
    pytest.param(ProcessEnd(None, True, 1.25, None), TIMED_OUT, id="a timeout is a harness error marked timed out"),
    pytest.param(ProcessEnd(None, True, 1.25, LIMIT), TIMED_OUT, id="a timeout drops a limit"),
    pytest.param(ProcessEnd(2, False, 1.25, None), Verdict("harness_error", detail="the harness exited 2"),
                 id="a non-zero exit is a harness error not timed out"),
    pytest.param(ProcessEnd(1, False, 1.25, LIMIT), Verdict("harness_error", detail="the harness exited 1", limit=LIMIT),
                 id="a non-zero exit carries its limit hit"),
    pytest.param(ProcessEnd(1, False, 1.25, None), Verdict("harness_error", detail="the harness exited 1"),
                 id="a non-zero exit without a limit has none"),
    pytest.param(ProcessEnd(None, False, 1.25, None), Verdict("harness_error", detail="the harness exited None"),
                 id="a missing exit code that is not a timeout is a harness error"),
    pytest.param(ProcessEnd(0, False, 1.25, None), None, id="a clean exit leaves the verdict to the result file"),
    pytest.param(ProcessEnd(0, False, 1.25, LIMIT), None, id="a clean exit drops a limit"),
])
def test_exit_verdict(end, then):
    assert exit_verdict(end) == then


@pytest.mark.parametrize("brief, feedback, then", [
    pytest.param("the brief\n", ["fix the tests"],
                 "the brief\n\n## feedback on the previous attempt\nfix the tests\n",
                 id="one block follows the brief under the heading"),
    pytest.param("the brief", ["first", "second"],
                 f"the brief\n\n{FEEDBACK_HEADING}\nfirst\n\n{FEEDBACK_HEADING}\nsecond\n",
                 id="blocks keep their order, one heading each"),
    pytest.param("\n\nthe brief\n\nmore\n\n", ["\nline one\n\nline two\n\n"],
                 "the brief\n\nmore\n\n## feedback on the previous attempt\nline one\n\nline two\n",
                 id="surrounding newlines are stripped and interior text kept"),
    pytest.param("the brief\n\n\n", [], "the brief\n", id="no feedback is the brief with one newline"),
])
def test_append_feedback(brief, feedback, then):
    assert append_feedback(brief, feedback) == then


def test_append_feedback_follows_the_process_safety_block():
    role = RoleBundle(name="explorer", system="Standing instructions for explorer.\n", policy=POLICY,
                      methodology={"test-driven-development.md": TDD})
    brief = compose_brief(role, RenderedPrompt(phase="explore", text="# phase: explore\n# role: explorer\n"))

    retry = append_feedback(brief, ["first complaint", "second complaint"])

    assert retry.startswith(brief)
    assert retry.count(PROCESS_SAFETY_BLOCK) == 1
    assert retry.index(PROCESS_SAFETY_BLOCK) < retry.index(FEEDBACK_HEADING)
    assert retry.count(FEEDBACK_HEADING) == 2


@pytest.mark.parametrize("detail, then", [
    pytest.param({"gate": "raising_gate", "reason": "raised", "error": RuntimeError("the gate itself is broken")},
                 "phase 'explore' gate 'raising_gate' raised RuntimeError: the gate itself is broken" + BROKEN_TAIL_RAISED,
                 id="a gate that raised names the error class and message"),
    pytest.param({"gate": "chatty_gate", "reason": "not_a_mapping", "returned_type": "str"},
                 "phase 'explore' gate 'chatty_gate' returned str" + BROKEN_TAIL_RETURNED,
                 id="a gate that returned something else names the type"),
])
def test_broken_gate_message(detail, then):
    assert broken_gate_message("explore", detail) == then
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/workflow/application/logic/test_dispatch.py -q`
Expected: FAIL (collection error) with `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.dispatch'`.

- [ ] **Step 3: Write the rules**

Run `uv run xarch where unlit/modules/workflow/application/logic/dispatch.py` (expect `application/logic/ in module
'workflow'`), then create `unlit/modules/workflow/application/logic/dispatch.py`:

```python
"""Where one phase's role is dispatched, the dispatch record of one attempt, the verdict a process's end decides on its
own, and the texts a retried brief and a broken gate carry."""

from collections.abc import Collection, Mapping, Sequence
from pathlib import Path
from typing import Any

from unlit.modules.workflow.application.logic.brief import FEEDBACK_HEADING
from unlit.modules.workflow.domain.dispatch import RESULT_NAME, Dispatch, HarnessAssignment, ProcessEnd, Target, Verdict
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.roles import RoleBundle


def resolve_target(
    role: RoleBundle,
    harness_map: Mapping[str, HarnessAssignment],
    harnesses: Collection[str],
    *,
    default_harness: str,
    phase: str,
) -> Target:
    """The harness and model `role` is dispatched to.

    An entry for the role in `harness_map` gives both; with none, the harness is `default_harness` and the model is the
    role's policy model for it. A harness not in `harnesses` (the names that have an adapter), or a policy with no
    model for the default harness, raises `EngineError` naming `phase`.
    """
    assignment = harness_map.get(role.name)
    harness = default_harness if assignment is None else assignment.harness
    if harness not in harnesses:
        raise EngineError(
            f"role {role.name!r} is routed to harness {harness!r}, which has no "
            f"adapter (adapters: {', '.join(sorted(harnesses)) or 'none'})",
            phase=phase,
        )
    if assignment is not None:
        return Target(harness=harness, model=assignment.model)
    model = role.policy.default_model.get(harness)
    if model is None:
        raise EngineError(
            f"role {role.name!r} has no default model for harness {harness!r} in its "
            f"policy.toml (it has: "
            f"{', '.join(sorted(role.policy.default_model)) or 'nothing'}) and the "
            "run's harness_map assigns none",
            phase=phase,
        )
    return Target(harness=harness, model=model)


def build_dispatch(
    *,
    target: Target,
    role: RoleBundle,
    cwd: Path,
    prompt_path: Path,
    attempt_dir: Path,
    timeout: float,
) -> Dispatch:
    """The dispatch record of one attempt: its result file is `RESULT_NAME` in `attempt_dir`. Nothing is read or made."""
    return Dispatch(
        harness=target.harness,
        model=target.model,
        role=role.name,
        cwd=cwd,
        prompt_path=prompt_path,
        result_path=attempt_dir / RESULT_NAME,
        timeout=timeout,
    )


def exit_verdict(end: ProcessEnd) -> Verdict | None:
    """The verdict how a process ended decides on its own, or `None` when the result file decides.

    A timeout is a `harness_error` marked `timed_out`, with no limit; then any exit code but `0` (`None` included) is a
    `harness_error` carrying `end.limit`; a clean exit is `None`, and its limit, if any, is dropped.
    """
    if end.timed_out:
        return Verdict(
            "harness_error",
            detail=f"the harness timed out and was killed after {end.duration:.1f}s",
            timed_out=True,
        )
    if end.exit_code != 0:
        return Verdict("harness_error", detail=f"the harness exited {end.exit_code}", limit=end.limit)
    return None


def append_feedback(brief: str, feedback: Sequence[str]) -> str:
    """`brief`, its surrounding newlines stripped, then one `FEEDBACK_HEADING` section per block of `feedback` in order.

    Each section is the heading, a newline and the block with its surrounding newlines stripped; parts are joined by one
    blank line, interior text is kept, and the whole ends in one newline.
    """
    parts = [brief.strip("\n")]
    for block in feedback:
        parts.append(FEEDBACK_HEADING + "\n" + block.strip("\n"))
    return "\n\n".join(parts) + "\n"


def broken_gate_message(phase_name: str, detail: Mapping[str, Any]) -> str:
    """The text recorded for a broken gate of the phase `phase_name`, from `detail`'s `gate` and `reason`, and its
    `error` when `reason` is `"raised"` or its `returned_type` otherwise."""
    gate = detail["gate"]
    if detail["reason"] == "raised":
        error = detail["error"]
        return (
            f"phase {phase_name!r} gate {gate!r} raised "
            f"{type(error).__name__}: {error}; a gate returns None to pass or "
            "a mapping verdict to fail, so this is a broken gate rather than a "
            "failed attempt"
        )
    return (
        f"phase {phase_name!r} gate {gate!r} returned "
        f"{detail['returned_type']}; a gate returns None to pass or a "
        "mapping verdict to fail, and anything else would be read as a "
        "pass by accident"
    )
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/application/logic/test_dispatch.py -q`
Expected: PASS (21 tests).

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` lists `broken_gate_message` (or any function here) as reached only by
tests, stop and report it (spec 5.7): do not move or delete it.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/dispatch.py tests/modules/workflow/application/logic/test_dispatch.py
git commit -m "feat(workflow): resolve_target, build_dispatch, exit_verdict, append_feedback and broken_gate_message"
```

---

### Task 3: The `DispatchFiles` port, its disk adapter and its fake

The port, the adapter and the fake land together: the dead-code guard refuses a port that no file of the app names,
and the adapter is the first app file to name it (the service of Task 4 is the second).

**Files:**
- Create: `unlit/modules/workflow/application/ports/dispatch_files.py`
- Create: `unlit/modules/workflow/adapters/local_dispatch_files.py`
- Create: `tests/fakes/fake_dispatch_files.py`
- Test: `tests/modules/workflow/application/ports/test_dispatch_files.py`
- Test: `tests/modules/workflow/adapters/test_local_dispatch_files.py`

**Interfaces:**
- Consumes: `unlit.infra.files.LocalFiles` (its `is_folder(path) -> bool`).
- Produces (Task 4 uses these):
  - `DispatchFiles` Protocol: `is_folder(path: Path) -> bool`, `is_file(path: Path) -> bool`,
    `read_text(path: Path) -> str`, `write_text(path: Path, text: str) -> None`
  - `LocalDispatchFiles(files: LocalFiles)`
  - `FakeDispatchFiles(folders: Iterable[Path] = (), files: Mapping[Path, bytes | OSError] | None = None)` with
    attributes `folders: set[Path]`, `files: dict[Path, bytes | OSError]`, `calls: list[tuple[str, Path]]` (every
    port call as `(method name, path)`, in order) and `writes: list[tuple[Path, str]]`

- [ ] **Step 1: Write the failing port test**

Create `tests/modules/workflow/application/ports/test_dispatch_files.py`:

```python
from operator import methodcaller
from pathlib import Path

import pytest

from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles

ATTEMPT = Path("/data/unlit/runs/r1/bf8e415b/explore.1")
RESULT = ATTEMPT / "result.json"
PROMPT = ATTEMPT / "prompt.txt"
REFUSED = PermissionError(13, "Permission denied")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"folders": {ATTEMPT}}, methodcaller("is_folder", ATTEMPT), True, id="a held folder is a folder"),
    pytest.param({}, methodcaller("is_folder", ATTEMPT), False, id="an unknown path is no folder"),
    pytest.param({"files": {RESULT: b"{}"}}, methodcaller("is_folder", RESULT), False, id="a held file is no folder"),
    pytest.param({"files": {RESULT: b"{}"}}, methodcaller("is_file", RESULT), True, id="a held file is a file"),
    pytest.param({"files": {RESULT: REFUSED}}, methodcaller("is_file", RESULT), True,
                 id="an unreadable held file is still a file"),
    pytest.param({"folders": {ATTEMPT}}, methodcaller("is_file", ATTEMPT), False, id="a held folder is no file"),
    pytest.param({}, methodcaller("is_file", RESULT), False, id="an unknown path is no file"),
    pytest.param({"files": {RESULT: "café ✓\n".encode()}}, methodcaller("read_text", RESULT), "café ✓\n",
                 id="held bytes are read as utf-8 text"),
])
def test_the_fake(given, when, then):
    port: DispatchFiles = FakeDispatchFiles(**given)
    assert when(port) == then


@pytest.mark.parametrize("given, text", [
    pytest.param({"folders": {ATTEMPT}}, "first prompt\n", id="a write into a known folder reads back"),
    pytest.param({"folders": {ATTEMPT}, "files": {PROMPT: b"from attempt 1\n"}}, "second prompt\n",
                 id="a write replaces the file there"),
])
def test_a_written_file_reads_back(given, text):
    port: DispatchFiles = FakeDispatchFiles(**given)

    port.write_text(PROMPT, text)

    assert port.read_text(PROMPT) == text


@pytest.mark.parametrize("given, when, error", [
    pytest.param({"files": {RESULT: b"\xff\xfe not utf-8"}}, methodcaller("read_text", RESULT), UnicodeDecodeError,
                 id="held bytes that are not utf-8 raise UnicodeDecodeError"),
    pytest.param({"files": {RESULT: REFUSED}}, methodcaller("read_text", RESULT), PermissionError,
                 id="a held error raises on read"),
    pytest.param({}, methodcaller("read_text", RESULT), FileNotFoundError, id="an unknown file raises on read"),
    pytest.param({"folders": {ATTEMPT}}, methodcaller("read_text", ATTEMPT), IsADirectoryError,
                 id="a folder raises on read"),
    pytest.param({}, methodcaller("write_text", PROMPT, "x"), FileNotFoundError,
                 id="a write into an unknown folder raises"),
    pytest.param({"folders": {ATTEMPT}, "files": {PROMPT: REFUSED}}, methodcaller("write_text", PROMPT, "x"),
                 PermissionError, id="a held error raises on write"),
])
def test_the_fake_refuses(given, when, error):
    port: DispatchFiles = FakeDispatchFiles(**given)
    with pytest.raises(error):
        when(port)


def test_a_write_into_an_unknown_folder_adds_no_folder_and_no_file():
    fake = FakeDispatchFiles()

    with pytest.raises(FileNotFoundError):
        fake.write_text(PROMPT, "x")

    assert (fake.folders, fake.files, fake.writes) == (set(), {}, [])
```

- [ ] **Step 2: Write the failing adapter test**

Create `tests/modules/workflow/adapters/test_local_dispatch_files.py`:

```python
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.local_dispatch_files import LocalDispatchFiles

TEXT = "# phase: explore\nrésumé — ✓\n"


def files() -> LocalDispatchFiles:
    return LocalDispatchFiles(LocalFiles())


def a_folder(root: Path) -> Path:
    (root / "explore.1").mkdir()
    return root / "explore.1"


def a_file(root: Path) -> Path:
    (root / "result.json").write_text("{}", encoding="utf-8")
    return root / "result.json"


def nothing(root: Path) -> Path:
    return root / "absent.json"


def a_link_to_a_folder(root: Path) -> Path:
    (root / "linked").symlink_to(a_folder(root), target_is_directory=True)
    return root / "linked"


def a_link_to_a_file(root: Path) -> Path:
    (root / "linked.json").symlink_to(a_file(root))
    return root / "linked.json"


def a_dangling_link(root: Path) -> Path:
    (root / "dangling.json").symlink_to(root / "gone.json")
    return root / "dangling.json"


def latin_1(root: Path) -> Path:
    (root / "result.json").write_bytes(b'{"path": "caf\xe9"}')
    return root / "result.json"


@pytest.mark.parametrize("make, then", [
    pytest.param(a_folder, (True, False), id="a folder is a folder"),
    pytest.param(a_file, (False, True), id="a file is a file"),
    pytest.param(nothing, (False, False), id="a missing path is neither"),
    pytest.param(a_link_to_a_folder, (True, False), id="a symlink to a folder is a folder"),
    pytest.param(a_link_to_a_file, (False, True), id="a symlink to a file is a file"),
    pytest.param(a_dangling_link, (False, False), id="a dangling symlink is neither"),
])
def test_is_folder_and_is_file(tmp_path, make, then):
    path = make(tmp_path)
    assert (files().is_folder(path), files().is_file(path)) == then


def test_a_path_under_a_folder_that_cannot_be_entered_is_neither(tmp_path):
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0o000)

    answer = (files().is_folder(locked / "explore.1"), files().is_file(locked / "result.json"))

    locked.chmod(0o700)
    assert answer == (False, False)


def test_read_text_decodes_utf8(tmp_path):
    (tmp_path / "result.json").write_bytes(TEXT.encode("utf-8"))

    assert files().read_text(tmp_path / "result.json") == TEXT


@pytest.mark.parametrize("make, error", [
    pytest.param(latin_1, UnicodeDecodeError, id="bytes that are not utf-8"),
    pytest.param(nothing, FileNotFoundError, id="a missing path"),
    pytest.param(a_folder, IsADirectoryError, id="a folder"),
])
def test_read_text_refuses(tmp_path, make, error):
    path = make(tmp_path)
    with pytest.raises(error):
        files().read_text(path)


def test_write_text_writes_the_exact_utf8_bytes(tmp_path):
    files().write_text(tmp_path / "prompt.txt", TEXT)

    assert (tmp_path / "prompt.txt").read_bytes() == TEXT.encode("utf-8")


def test_write_text_replaces_an_existing_file(tmp_path):
    (tmp_path / "prompt.txt").write_text("from attempt 1, which was longer\n", encoding="utf-8")

    files().write_text(tmp_path / "prompt.txt", TEXT)

    assert (tmp_path / "prompt.txt").read_bytes() == TEXT.encode("utf-8")


def test_write_text_into_a_missing_folder_raises_and_creates_nothing(tmp_path):
    missing = tmp_path / "runs" / "r1" / "explore.1"

    with pytest.raises(FileNotFoundError):
        files().write_text(missing / "prompt.txt", TEXT)

    assert not (tmp_path / "runs").exists()
```

- [ ] **Step 3: Run both tests to verify they fail**

Run: `uv run pytest tests/modules/workflow/application/ports/test_dispatch_files.py tests/modules/workflow/adapters/test_local_dispatch_files.py -q`
Expected: FAIL (collection errors) with `ModuleNotFoundError: No module named 'tests.fakes.fake_dispatch_files'` and
`No module named 'unlit.modules.workflow.adapters.local_dispatch_files'`.

- [ ] **Step 4: Write the port**

Run `uv run xarch where unlit/modules/workflow/application/ports/dispatch_files.py` (expect `application/ports/ in
module 'workflow'`), then create `unlit/modules/workflow/application/ports/dispatch_files.py`:

```python
from pathlib import Path
from typing import Protocol


class DispatchFiles(Protocol):
    """Where an attempt's folders, prompt and result file are looked up, read and written."""

    def is_folder(self, path: Path) -> bool:
        """Whether a folder exists at `path`, symlinks followed; `False` for a missing path or a file. Never raises."""
        ...

    def is_file(self, path: Path) -> bool:
        """Whether a regular file exists at `path`, symlinks followed; `False` for a missing path or a folder. Never
        raises."""
        ...

    def read_text(self, path: Path) -> str:
        """The whole file at `path` decoded as strict UTF-8; `UnicodeDecodeError` for bytes that are not UTF-8, and the
        file system's `OSError` for anything else (missing, a folder, refused)."""
        ...

    def write_text(self, path: Path, text: str) -> None:
        """Replace the file at `path` with `text` encoded as UTF-8. A missing folder is not created: it raises
        `FileNotFoundError`; any other failure raises its `OSError`."""
        ...
```

- [ ] **Step 5: Write the fake**

Run `uv run xarch where tests/fakes/fake_dispatch_files.py` (expect `kind: fake`), then create
`tests/fakes/fake_dispatch_files.py`:

```python
from collections.abc import Iterable, Mapping
from pathlib import Path


class FakeDispatchFiles:
    def __init__(self, folders: Iterable[Path] = (), files: Mapping[Path, bytes | OSError] | None = None) -> None:
        self.folders = set(folders)
        self.files: dict[Path, bytes | OSError] = dict(files or {})
        self.calls: list[tuple[str, Path]] = []
        self.writes: list[tuple[Path, str]] = []

    def is_folder(self, path: Path) -> bool:
        self.calls.append(("is_folder", path))
        return path in self.folders

    def is_file(self, path: Path) -> bool:
        self.calls.append(("is_file", path))
        return path in self.files

    def read_text(self, path: Path) -> str:
        self.calls.append(("read_text", path))
        if path in self.folders:
            raise IsADirectoryError(21, "Is a directory", str(path))
        if path not in self.files:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        held = self.files[path]
        if isinstance(held, OSError):
            raise held
        return held.decode("utf-8")

    def write_text(self, path: Path, text: str) -> None:
        self.calls.append(("write_text", path))
        if path.parent not in self.folders:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        held = self.files.get(path)
        if isinstance(held, OSError):
            raise held
        self.files[path] = text.encode("utf-8")
        self.writes.append((path, text))
```

- [ ] **Step 6: Write the adapter**

Run `uv run xarch where unlit/modules/workflow/adapters/local_dispatch_files.py` (expect `adapters/ in module
'workflow'`), then create `unlit/modules/workflow/adapters/local_dispatch_files.py`. Each method does more than
forward one call (the `pass-through` guard fails `--strict` on a method that only forwards):

```python
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles


class LocalDispatchFiles(DispatchFiles):
    """An attempt's folders and files on the local disk."""

    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def is_folder(self, path: Path) -> bool:
        """Whether a folder exists at `path`, symlinks followed; `False` for a missing path, a file, or a path the
        process may not look at. Never raises."""
        try:
            return self._files.is_folder(path)
        except (OSError, ValueError):
            return False

    def is_file(self, path: Path) -> bool:
        """Whether a regular file exists at `path`, symlinks followed; `False` for a missing path, a folder, or a path
        the process may not look at. Never raises."""
        try:
            return path.is_file()
        except (OSError, ValueError):
            return False

    def read_text(self, path: Path) -> str:
        """The whole file at `path` decoded as strict UTF-8; `UnicodeDecodeError` or the file system's `OSError`
        otherwise."""
        return path.read_bytes().decode("utf-8")

    def write_text(self, path: Path, text: str) -> None:
        """Replace the file at `path` with the UTF-8 bytes of `text`; a missing folder raises `FileNotFoundError` and is
        not created."""
        path.write_bytes(text.encode("utf-8"))
```

- [ ] **Step 7: Run both tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/application/ports/test_dispatch_files.py tests/modules/workflow/adapters/test_local_dispatch_files.py -q`
Expected: PASS (17 port tests, 14 adapter tests).

- [ ] **Step 8: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/application/ports/dispatch_files.py unlit/modules/workflow/adapters/local_dispatch_files.py \
  tests/fakes/fake_dispatch_files.py tests/modules/workflow/application/ports/test_dispatch_files.py \
  tests/modules/workflow/adapters/test_local_dispatch_files.py
git commit -m "feat(workflow): the DispatchFiles port, LocalDispatchFiles on the disk and its fake"
```

---

### Task 4: `AttemptService`, and the `next_attempt` deviation

**Files:**
- Create: `unlit/modules/workflow/application/services/attempt_service.py`
- Create: `tests/modules/workflow/application/services/__init__.py` (empty)
- Test: `tests/modules/workflow/application/services/test_attempt_service.py`
- Modify: `docs/project/engine-deviations.md` (append one section at the end)

**Interfaces:**
- Consumes: Task 1 `ProcessEnd`, `ResultModel`, `Verdict` (and `Verdict.of_result_text`); Task 2
  `exit_verdict(end) -> Verdict | None`; Task 3 `DispatchFiles`, `FakeDispatchFiles` (`.folders`, `.files`, `.calls`,
  `.writes`); `RenderedPrompt(phase, text, sections=())` from `domain/prompt.py`; `SpecResult` from
  `domain/results.py` (fields `path: str`, `note: str | None`, strict, extra keys refused).
- Produces (the runner card calls these):
  - `AttemptService(files: DispatchFiles)`
  - `.next_attempt(card_folder: Path, phase: str) -> int`
  - `.write_prompt(rendered: RenderedPrompt, attempt_dir: Path) -> Path`
  - `.read_result(result_path: Path | None, model: type[ResultModel] | None) -> Verdict`
  - `.classify(end: ProcessEnd, result_path: Path | None, model: type[ResultModel] | None) -> Verdict`

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/modules/workflow/application/services/test_attempt_service.py` (expect `integration
tier`), create the empty file `tests/modules/workflow/application/services/__init__.py`, then create
`tests/modules/workflow/application/services/test_attempt_service.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from unlit.kernel.limits import LimitHit
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.domain.dispatch import ProcessEnd, Verdict
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.results import SpecResult

CARD = Path("/data/unlit/runs/r1/bf8e415b")
ATTEMPT = CARD / "explore.1"
RESULT = ATTEMPT / "result.json"
PROMPT = ATTEMPT / "prompt.txt"
LOG = ATTEMPT / "stdout.log"
TEXT = "# phase: explore\nrésumé — ✓\n"
VALID = b'{"path": "docs/spec.md", "note": null}'
VALID_OK = Verdict("ok", result={"path": "docs/spec.md", "note": None})
REFUSED_TEXT = '{"note": null}'
REFUSED_VERDICT = Verdict.of_result_text(RESULT, REFUSED_TEXT, SpecResult)
NO_FILE = Verdict("harness_error", detail=f"the harness wrote no result file at {RESULT}")
LIMIT = LimitHit("session", None, "You've hit your session limit")
CLEAN = ProcessEnd(0, False, 1.25, None)
TIMEOUT = ProcessEnd(None, True, 1.25, None)
EXIT_2 = ProcessEnd(2, False, 1.25, None)
TIMED_OUT = Verdict("harness_error", detail="the harness timed out and was killed after 1.2s", timed_out=True)
EXITED_2 = Verdict("harness_error", detail="the harness exited 2")
READ = [("is_file", RESULT), ("read_text", RESULT)]
LOOKED = [("is_file", RESULT)]


@pytest.mark.parametrize("given, phase, then", [
    pytest.param({}, "explore", 1, id="the first attempt is numbered one"),
    pytest.param({"folders": {CARD / "explore.1", CARD / "explore.2"}}, "explore", 3,
                 id="existing attempts are never reused"),
    pytest.param({"folders": {CARD / "explore.1"}}, "implement", 1, id="numbers are per phase"),
    pytest.param({"folders": {CARD / "explore.1"}}, "explore", 2, id="one attempt existing is two"),
    pytest.param({"folders": {CARD / f"explore.{n}" for n in (1, 2, 3)}}, "explore", 4,
                 id="three attempts existing is four"),
    pytest.param({"folders": {CARD / "explore.1", CARD / "explore.3"}}, "explore", 2, id="a gap stops the count"),
    pytest.param({"files": {CARD / "explore.1": b""}}, "explore", 1, id="a plain file is not an attempt"),
])
def test_next_attempt(given, phase, then):
    files = FakeDispatchFiles(**given)
    assert (AttemptService(files).next_attempt(CARD, phase), files.writes) == (then, [])


@pytest.mark.parametrize("given", [
    pytest.param({"folders": {ATTEMPT}}, id="the prompt lands in the attempt folder as utf-8"),
    pytest.param({"folders": {ATTEMPT}, "files": {PROMPT: b"from attempt 1\n"}}, id="an earlier prompt is replaced"),
])
def test_write_prompt(given):
    files = FakeDispatchFiles(**given)

    written = AttemptService(files).write_prompt(RenderedPrompt(phase="explore", text=TEXT), ATTEMPT)

    assert (written, files.files[PROMPT]) == (PROMPT, TEXT.encode("utf-8"))


@pytest.mark.parametrize("given, reason, cause", [
    pytest.param({}, f"cannot write the prompt to {PROMPT}: FileNotFoundError: [Errno 2] No such file or directory: "
                     f"'{PROMPT}'", FileNotFoundError, id="a missing folder is named and not created"),
    pytest.param({"folders": {ATTEMPT}, "files": {PROMPT: PermissionError(13, "Permission denied")}},
                 f"cannot write the prompt to {PROMPT}: PermissionError: [Errno 13] Permission denied", PermissionError,
                 id="a refused write names its error class"),
])
def test_write_prompt_refuses(given, reason, cause):
    files = FakeDispatchFiles(**given)
    folders = set(files.folders)

    with pytest.raises(EngineError) as caught:
        AttemptService(files).write_prompt(RenderedPrompt(phase="explore", text=TEXT), ATTEMPT)

    assert (caught.value.phase, caught.value.reason, type(caught.value.__cause__), files.folders) == (
        "explore", reason, cause, folders)


@pytest.mark.parametrize("given, result_path, model, then, calls", [
    pytest.param({"files": {RESULT: VALID}}, RESULT, None, Verdict("ok"), [],
                 id="no model is ok without touching the path"),
    pytest.param({}, None, None, Verdict("ok"), [], id="no model and no path is ok"),
    pytest.param({"folders": {ATTEMPT}}, RESULT, SpecResult, NO_FILE, LOOKED, id="a missing file is a harness error"),
    pytest.param({"folders": {ATTEMPT, RESULT}}, RESULT, SpecResult, NO_FILE, LOOKED,
                 id="a folder is not a result file"),
    pytest.param({}, None, SpecResult, Verdict("harness_error", detail="the harness wrote no result file at None"), [],
                 id="no path with a model is a harness error"),
    pytest.param({"files": {RESULT: b'{"path": "caf\xe9"}'}}, RESULT, SpecResult,
                 Verdict("schema_invalid", detail=f"{RESULT} is not valid UTF-8 text: 'utf-8' codec can't decode byte "
                                                  "0xe9 in position 13: invalid continuation byte"),
                 READ, id="bytes that are not utf-8 are schema invalid"),
    pytest.param({"files": {RESULT: PermissionError(13, "Permission denied")}}, RESULT, SpecResult,
                 Verdict("schema_invalid", detail=f"{RESULT} cannot be read: PermissionError: [Errno 13] Permission denied"),
                 READ, id="an unreadable file is schema invalid naming its error class"),
    pytest.param({"files": {RESULT: b"I could not produce JSON, sorry."}}, RESULT, SpecResult,
                 Verdict("schema_invalid", detail=f"{RESULT} is not valid JSON: Expecting value: line 1 column 1 (char 0)"),
                 READ, id="text that is not json is schema invalid"),
    pytest.param({"files": {RESULT: REFUSED_TEXT.encode()}}, RESULT, SpecResult, REFUSED_VERDICT, READ,
                 id="json the model refuses is schema invalid"),
    pytest.param({"files": {RESULT: VALID}}, RESULT, SpecResult, VALID_OK, READ, id="a valid file is ok with its dump"),
])
def test_read_result(given, result_path, model, then, calls):
    files = FakeDispatchFiles(**given)
    assert (AttemptService(files).read_result(result_path, model), files.calls) == (then, calls)


@pytest.mark.parametrize("given, end, result_path, model, then, calls", [
    pytest.param({"files": {RESULT: VALID}}, CLEAN, RESULT, SpecResult, VALID_OK, READ,
                 id="a valid result after a clean exit is ok"),
    pytest.param({"files": {RESULT: VALID}}, TIMEOUT, RESULT, SpecResult, TIMED_OUT, [],
                 id="a timeout never reads the result"),
    pytest.param({"files": {RESULT: VALID}}, EXIT_2, RESULT, SpecResult, EXITED_2, [],
                 id="a non-zero exit never reads the result"),
    pytest.param({"files": {RESULT: VALID}}, ProcessEnd(1, False, 1.25, LIMIT), RESULT, SpecResult,
                 Verdict("harness_error", detail="the harness exited 1", limit=LIMIT), [],
                 id="a non-zero exit keeps its limit hit"),
    pytest.param({"files": {RESULT: VALID}}, ProcessEnd(0, False, 1.25, LIMIT), RESULT, SpecResult, VALID_OK, READ,
                 id="a clean exit with a limit is judged on the file"),
    pytest.param({}, CLEAN, None, None, Verdict("ok"), [], id="a result-less phase is ok with no result at all"),
    pytest.param({}, TIMEOUT, None, None, TIMED_OUT, [], id="a result-less phase judges a timeout on status alone"),
    pytest.param({}, EXIT_2, None, None, EXITED_2, [], id="a result-less phase judges exit 2 on status alone"),
    pytest.param({"files": {RESULT: b'{"wrote": "docs/spec.md"}'}}, CLEAN, RESULT, None, Verdict("ok"), [],
                 id="a result-less phase never reads a result file that is there"),
    pytest.param({}, CLEAN, RESULT, None, Verdict("ok"), [], id="a result-less phase with no file is ok"),
    pytest.param({"folders": {ATTEMPT}}, CLEAN, RESULT, SpecResult, NO_FILE, LOOKED,
                 id="a missing result after exit zero is a harness error"),
    pytest.param({"files": {RESULT: REFUSED_TEXT.encode(), LOG: VALID}}, CLEAN, RESULT, SpecResult, REFUSED_VERDICT, READ,
                 id="a good log does not rescue a bad result file"),
])
def test_classify(given, end, result_path, model, then, calls):
    files = FakeDispatchFiles(**given)
    assert (AttemptService(files).classify(end, result_path, model), files.calls) == (then, calls)


def test_classify_after_a_clean_exit_is_read_result():
    service = AttemptService(FakeDispatchFiles(files={RESULT: VALID}))

    assert service.classify(CLEAN, RESULT, SpecResult) == service.read_result(RESULT, SpecResult) == VALID_OK
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/workflow/application/services/test_attempt_service.py -q`
Expected: FAIL (collection error) with `ModuleNotFoundError: No module named
'unlit.modules.workflow.application.services.attempt_service'`.

- [ ] **Step 3: Write the service**

Run `uv run xarch where unlit/modules/workflow/application/services/attempt_service.py` (expect
`application/services/ in module 'workflow'`), then create
`unlit/modules/workflow/application/services/attempt_service.py`:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.dispatch import exit_verdict
from unlit.modules.workflow.application.ports.dispatch_files import DispatchFiles
from unlit.modules.workflow.domain.dispatch import ProcessEnd, ResultModel, Verdict
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.prompt import RenderedPrompt


class AttemptService:
    """One attempt's files: its number, its prompt, and the verdict on how it ended."""

    def __init__(self, files: DispatchFiles) -> None:
        self._files = files

    def next_attempt(self, card_folder: Path, phase: str) -> int:
        """One more than the number of folders `<phase>.1`, `<phase>.2`, ... that exist in a row in `card_folder`.

        A gap, or something at `<phase>.N` that is not a folder, stops the count. Numbers are per phase. Creates nothing.
        """
        count = 0
        while self._files.is_folder(card_folder / f"{phase}.{count + 1}"):
            count += 1
        return count + 1

    def write_prompt(self, rendered: RenderedPrompt, attempt_dir: Path) -> Path:
        """Write `rendered.text` as UTF-8 to `prompt.txt` in `attempt_dir`, replacing an earlier file, and return its path.

        Any `OSError`, a missing `attempt_dir` included (it is not created), raises `EngineError` naming the rendered
        phase, the path and the error, from that `OSError`.
        """
        path = attempt_dir / "prompt.txt"
        try:
            self._files.write_text(path, rendered.text)
        except OSError as error:
            raise EngineError(
                f"cannot write the prompt to {path}: {type(error).__name__}: {error}",
                phase=rendered.phase,
            ) from error
        return path

    def read_result(self, result_path: Path | None, model: type[ResultModel] | None) -> Verdict:
        """The verdict on the result file at `result_path`, judged by `model`.

        With no model it is `ok` and nothing is looked at. With no file there (`None`, missing, or not a regular file)
        it is `harness_error`. A file that is not UTF-8 or cannot be read is `schema_invalid` naming why; otherwise its
        text is judged by `Verdict.of_result_text`.
        """
        if model is None:
            return Verdict("ok")
        if result_path is None or not self._files.is_file(result_path):
            return Verdict("harness_error", detail=f"the harness wrote no result file at {result_path}")
        try:
            text = self._files.read_text(result_path)
        except UnicodeDecodeError as error:
            return Verdict("schema_invalid", detail=f"{result_path} is not valid UTF-8 text: {error}")
        except OSError as error:
            return Verdict("schema_invalid", detail=f"{result_path} cannot be read: {type(error).__name__}: {error}")
        return Verdict.of_result_text(result_path, text, model)

    def classify(self, end: ProcessEnd, result_path: Path | None, model: type[ResultModel] | None) -> Verdict:
        """How one attempt ended: `exit_verdict(end)` when the process's end decides, and then nothing is read;
        otherwise `read_result(result_path, model)`. A verdict of `ok` means the result file is good; gates may still
        fail it."""
        verdict = exit_verdict(end)
        if verdict is not None:
            return verdict
        return self.read_result(result_path, model)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/application/services/test_attempt_service.py -q`
Expected: PASS (34 tests).

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit the service**

```bash
git add unlit/modules/workflow/application/services/attempt_service.py \
  tests/modules/workflow/application/services/__init__.py \
  tests/modules/workflow/application/services/test_attempt_service.py
git commit -m "feat(workflow): AttemptService numbers an attempt, writes its prompt and classifies how it ended"
```

- [ ] **Step 7: Record the deviation**

Get the short hash of the commit of Step 6: `git log -1 --format=%h`. Append this section at the end of
`docs/project/engine-deviations.md` (one blank line before its heading), with that hash in place of `HASH` on the
`Commit.` line (a seven-character hash, in backticks, as every other section writes it):

```markdown
## `next_attempt` counts attempt folders only

- **`am`.** `next_attempt` is `paths.highest_attempt + 1`, which counts anything at `<phase>.N` (a plain file too) and
  creates the run's folder.
- **`unlit`.** `AttemptService.next_attempt` counts only the `<phase>.N` folders that exist in a row in the card's
  folder, and creates nothing, as `LocalRunTree.highest_attempt` already does (section "`highest_attempt` reads like
  `recorded_attempts`").
- **Differs from.** `am`'s `test_next_attempt_equals_highest_attempt_plus_one_on_disk`, whose setup makes folders only,
  so no `am` test pins the plain-file case. No recording reaches it. The `unlit` pin is
  `tests/modules/workflow/application/services/test_attempt_service.py::test_next_attempt` (row `a plain file is not an
  attempt`).
- **Commit.** `HASH`.
- **Milestone 5.** The replay need expect nothing.
```

Check that `HASH` no longer appears: `grep -c 'HASH' docs/project/engine-deviations.md` prints `0`.

- [ ] **Step 8: Run the gates and commit the deviation**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

```bash
git add docs/project/engine-deviations.md
git commit -m "docs: next_attempt counts attempt folders only"
```

---

### Task 5: The test maps

`uv run pytest -q` runs the two map meta-tests (`tests/architecture/test_map_rows_name_real_tests.py`,
`tests/architecture/test_findings_name_their_closing.py`); they are this task's red/green. A closing must read
``Closed by card `<8 hex>` `` (a dotted card number alone is refused), so the sibling cards are named by their ids:
03.4.4.3 is `bc8bb7ca`, 03.4.4.4 is `cc440b98`, this card is `d0d50a8e`.

**Files:**
- Create: `docs/project/engine-test-map/test_dispatch.md`
- Modify: `docs/project/engine-test-map/test_prompt.md:16-17,23-24,62-66,109-112,147`
- Modify: `docs/project/engine-test-map/README.md:182-183,186-187,880`

**Interfaces:**
- Consumes: the test names of Tasks 1-4 exactly as written there (the map meta-test fails on any name that does not
  exist).
- Produces: nothing code reads.

- [ ] **Step 1: Write the new map**

Create `docs/project/engine-test-map/test_dispatch.md` with exactly this content (the `## Tests` table has 138 rows,
one per `am` test function; check with `grep -c '^| `test_' docs/project/engine-test-map/test_dispatch.md`, which
must print `138`):

````markdown
# Test map: `am` `tests/test_dispatch.py`

Source: `am` at `74cc2a0`, `tests/test_dispatch.py`, which tests `src/agent_manager/dispatch.py`: `next_attempt`,
`resolve_target`, `build_dispatch`, `classify`, `read_result`, `_append_feedback`, `_broken_gate_message`, the runner of
an agent phase (`AgentRunner`), its usage-limit waits and `adopt`. Card `d0d50a8e` maps the whole file; it brings lines
1-380 of `dispatch.py`, and the rows it does not bring are `left` naming the card that does.

No seam case exists for this card: the launcher's `steps.json` has no `dispatch`, `classify` or `resolve_target` call,
so there is no `steps_seam_*.md` for it.

## Findings

1. **The harness names and the default harness are given to `resolve_target`** by its caller; no test proves they are
   the `harness` module's real adapters and its default. Closed by card `bc8bb7ca` (03.4.4.3).
2. **`next_attempt` takes the card's folder**; no test proves that folder is the run tree's (`StoreLayout`'s). Closed by
   card `bc8bb7ca` (03.4.4.3).
3. **`classify` takes the limit hit already read** by the `harness` module (`Launched.limit`), so `am`'s `clock` and
   `adapter.limit_hit` parameters are gone; the reading is proved by
   `tests/modules/harness/application/services/test_launch_service.py`. None, by design.
4. **`ProcessEnd` carries no log path**, so `classify` cannot read the log as a result: `am`'s "stdout is never the
   channel" holds by construction as well as by the row `a good log does not rescue a bad result file`. None, by
   design.
5. **`next_attempt` counts attempt folders only**, a deviation recorded in `docs/project/engine-deviations.md`. None,
   by design.
6. **`Adopted` is not brought**: nothing here uses it, and an unused value is dead code. Closed by card `cc440b98`
   (03.4.4.4).

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `RESULT_NAME`, `DEFAULT_TIMEOUT`, `Target` (the harness by name, Finding 1), `Verdict` | `unlit/modules/workflow/domain/dispatch.py` |
| `models.Dispatch`, `models.HarnessAssignment`, `models.AttemptStatus` (its four outcomes, as `VerdictStatus`) | `unlit/modules/workflow/domain/dispatch.py`, `workflow`'s own |
| the JSON and model half of `read_result` | `Verdict.of_result_text` in `unlit/modules/workflow/domain/dispatch.py` |
| new: `ProcessEnd`, `ResultModel` | `unlit/modules/workflow/domain/dispatch.py` |
| `resolve_target`, `build_dispatch`, the exit half of `classify` (`exit_verdict`), `_append_feedback` (`append_feedback`), `_broken_gate_message` (`broken_gate_message`) | `unlit/modules/workflow/application/logic/dispatch.py` |
| `next_attempt`, `read_result`, `classify`, `prompt.RenderedPrompt.write` (`write_prompt`) | `AttemptService` in `unlit/modules/workflow/application/services/attempt_service.py` |
| new: `DispatchFiles`, `LocalDispatchFiles`, `FakeDispatchFiles` | `unlit/modules/workflow/application/ports/dispatch_files.py`, `unlit/modules/workflow/adapters/local_dispatch_files.py`, `tests/fakes/fake_dispatch_files.py` |
| `FEEDBACK_HEADING` (the re-export) | not re-exported: `append_feedback` imports it from `unlit/modules/workflow/application/logic/brief.py` |
| `STDOUT_NAME`, `_spawn_kwargs`, `AgentRunner` and the rest of the runner | card `bc8bb7ca` (03.4.4.3) |
| `Adopted`, `_recorded_phase`, `MAX_LIMIT_WAITS`, `LIMIT_MARGIN`, `UNKNOWN_RESET_BACKOFF`, `UNKNOWN_RESET_RETRIES`, `LIMIT_POLL`, `Clock`, `_utcnow` | card `cc440b98` (03.4.4.4) |

## Tests

`D` is `tests/modules/workflow/domain/test_dispatch.py`, `L` `tests/modules/workflow/application/logic/test_dispatch.py`,
`S` `tests/modules/workflow/application/services/test_attempt_service.py`. 28 rows are mapped and 110 are `left`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_the_first_attempt_is_numbered_one:60` | reshaped | `S::test_next_attempt[the first attempt is numbered one]` | over `FakeDispatchFiles` |
| `test_an_existing_attempt_directory_is_never_reused:64` | reshaped | `S::test_next_attempt[existing attempts are never reused]` | |
| `test_attempt_numbers_are_per_phase:73` | reshaped | `S::test_next_attempt[numbers are per phase]` | |
| `test_next_attempt_is_one_past_paths_highest_attempt:79` | reshaped | `S::test_next_attempt[one attempt existing is two, three attempts existing is four]` | it monkeypatched a private seam; the count itself is proved |
| `test_next_attempt_equals_highest_attempt_plus_one_on_disk[3]:93` | reshaped | `S::test_next_attempt[the first attempt is numbered one, one attempt existing is two, three attempts existing is four]` | a plain file and a gap are rows of their own (Finding 5) |
| `test_the_attempt_directory_is_outside_the_worktree:101` | left | — | the attempt folder's place is `StoreLayout.attempt_path`'s ([test_paths.md](test_paths.md)); making it for an attempt is card `bc8bb7ca` (03.4.4.3) |
| `test_a_written_prompt_lands_in_the_attempt_directory:113` | reshaped | `S::test_write_prompt[the prompt lands in the attempt folder as utf-8]` | `RenderedPrompt.write` is `AttemptService.write_prompt` |
| `test_an_explicit_harness_assignment_wins:204` | reshaped | `L::test_resolve_target[an explicit harness assignment wins]` | the harness is named, not held (Finding 1) |
| `test_an_unassigned_role_falls_back_to_the_default_harness_and_its_policy_model:219` | reshaped | `L::test_resolve_target[an unassigned role falls back to the default harness and its policy model]` | |
| `test_a_harness_with_no_adapter_is_a_named_engine_error:229` | reshaped | `L::test_resolve_target_refuses[a harness with no adapter is a named engine error, no adapters at all lists none]` | the whole reason |
| `test_a_role_with_no_default_model_for_the_harness_is_a_named_engine_error:244` | reshaped | `L::test_resolve_target_refuses[a role with no default model for the harness is a named engine error]` | the whole reason |
| `test_a_dispatch_points_at_the_attempt_directorys_result_file:323` | reshaped | `L::test_build_dispatch_points_at_the_attempt_folders_result_file` | the whole record compared |
| `test_a_valid_result_file_classifies_ok:348` | reshaped | `S::test_classify[a valid result after a clean exit is ok]` | |
| `test_a_result_that_fails_the_model_classifies_schema_invalid:358` | reshaped | `S::test_read_result[json the model refuses is schema invalid]`, `D::test_json_the_model_refuses_is_schema_invalid_with_the_models_own_text` | |
| `test_a_non_json_result_classifies_schema_invalid:368` | reshaped | `S::test_read_result[text that is not json is schema invalid]`, `D::test_of_result_text[text that is not json is schema_invalid]` | the whole detail |
| `test_a_result_file_that_is_not_utf8_classifies_schema_invalid:378` | reshaped | `S::test_read_result[bytes that are not utf-8 are schema invalid]` | the whole detail |
| `test_a_result_less_phase_is_ok_with_no_result_at_all:389` | reshaped | `S::test_classify[a result-less phase is ok with no result at all]` | the whole `Verdict`, so `detail` and `fatal` too |
| `test_a_result_less_phase_judges_a_bad_exit_on_status_alone[2]:401` | reshaped | `S::test_classify[a result-less phase judges a timeout on status alone, a result-less phase judges exit 2 on status alone]` | |
| `test_a_result_less_phase_never_reads_a_result_file_that_is_there:413` | reshaped | `S::test_classify[a result-less phase never reads a result file that is there]` | the fake records no call |
| `test_a_result_less_phase_with_no_file_on_disk_is_still_ok:423` | reshaped | `S::test_classify[a result-less phase with no file is ok]` | |
| `test_a_missing_result_file_after_exit_zero_classifies_harness_error:430` | reshaped | `S::test_classify[a missing result after exit zero is a harness error]` | |
| `test_a_non_zero_exit_classifies_harness_error:437` | reshaped | `S::test_classify[a non-zero exit never reads the result]` | |
| `test_a_timeout_classifies_harness_error_and_never_reads_the_result:447` | reshaped | `S::test_classify[a timeout never reads the result]`, `L::test_exit_verdict[a timeout is a harness error marked timed out]` | the fake records no call |
| `test_a_non_zero_exit_classifies_harness_error_not_timed_out:460` | reshaped | `S::test_classify[a non-zero exit never reads the result]`, `L::test_exit_verdict[a non-zero exit is a harness error not timed out]` | |
| `test_stdout_is_never_the_channel:470` | reshaped | `S::test_classify[a good log does not rescue a bad result file]` | Finding 4 |
| `test_read_result_with_no_model_is_ok_without_touching_the_path:483` | reshaped | `S::test_read_result[no model is ok without touching the path, no model and no path is ok]` | the fake records no call |
| `test_read_result_judges_the_file_alone:487` | reshaped | `S::test_read_result[a missing file is a harness error, text that is not json is schema invalid, json the model refuses is schema invalid, bytes that are not utf-8 are schema invalid, a valid file is ok with its dump]` | one row per case |
| `test_classify_after_a_clean_exit_is_read_result:509` | reshaped | `S::test_classify_after_a_clean_exit_is_read_result` | |
| `test_a_valid_result_with_passing_gates_is_the_phase_result:613` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_the_injected_launcher_is_the_only_way_a_process_could_start:631` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_the_outcome_is_journalled_on_the_attempt:664` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_the_engine_never_opens_the_harness_log[3]:703` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_timed_out_attempt_journals_its_duration_and_no_usage:748` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_persistently_invalid_result_retries_to_max_attempts_then_fails:767` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_non_json_result_is_schema_invalid_and_retried:793` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_two_harness_errors_fail_the_phase_as_today:808` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_non_zero_exit_is_harness_error:838` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_timeout_is_harness_error_and_the_log_survives:851` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_harness_error_is_redispatched_once_and_the_second_attempt_can_succeed:876` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_an_ok_first_attempt_dispatches_once:894` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_redispatch_brief_carries_no_harness_error_feedback:906` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_the_redispatch_warning_names_the_journalled_attempt_number:922` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_redispatch_does_not_consume_the_retry_budget:941` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_redispatch_plus_a_spent_retry_budget_stops_at_budget_plus_one:957` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_harness_error_after_a_schema_retry_is_still_redispatched:975` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_second_harness_error_after_a_schema_retry_fails_the_phase:997` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_phase_with_no_retry_block_still_gets_the_redispatch:1017` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_broken_gate_on_the_redispatch_fails_at_once:1032` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_non_zero_exit_is_redispatched:1049` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_timeout_is_never_redispatched:1061` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_timeout_for_prefers_the_phase_override_then_the_run_default_then_1800:1119` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_the_production_runner_factory_resolves_1800_for_every_phase:1173` | left | — | card `bc8bb7ca` (03.4.4.3): the runner factory |
| `test_runners_do_not_share_one_overrides_table:1185` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_each_attempt_journals_the_timeout_resolved_for_its_phase:1202` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_the_launcher_receives_the_resolved_timeout:1226` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_a_redispatch_keeps_the_phase_timeout:1246` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_a_timed_out_attempt_under_an_override_is_dispatched_once_with_it:1265` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_timeout_is_not_a_runner_field:1288` | left | — | card `bc8bb7ca` (03.4.4.3): timeouts per phase |
| `test_a_result_less_phase_redispatches_a_bad_exit:1302` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_launcher_exception_is_not_redispatched:1324` | left | — | card `bc8bb7ca` (03.4.4.3): the one-shot redispatch |
| `test_a_retryable_gate_failure_re_dispatches_with_the_gate_detail:1344` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_gate_failure_outside_retry_on_is_not_retried:1369` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_gate_failure_keeps_the_dispatch_s_own_result:1385` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_gate_that_raises_stops_after_one_dispatch:1403` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_agent_runner_maps_a_broken_gate_to_a_fatal_gate_failed[3]:1479` | left | — | card `bc8bb7ca` (03.4.4.3): a broken gate through the runner; the text is proved by `L::test_broken_gate_message` |
| `test_a_warning_gate_passes_and_warns_exactly_once:1499` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_failing_gate_records_the_rendered_message_as_the_detail:1517` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_an_unbindable_gate_parameter_propagates_as_engine_error:1543` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_warning_before_a_failing_gate_is_kept_once:1567` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_result_less_phase_still_runs_its_gates_against_none:1585` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_control_flow_signal_from_a_gate_is_not_caught:1608` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_agent_runner_takes_a_failing_verdict_from_the_shared_evaluator:1622` | left | — | card `bc8bb7ca` (03.4.4.3): a broken gate through the runner; the text is proved by `L::test_broken_gate_message` |
| `test_agent_runner_maps_a_broken_verdict_from_the_shared_evaluator_to_fatal:1651` | left | — | card `bc8bb7ca` (03.4.4.3): a broken gate through the runner; the text is proved by `L::test_broken_gate_message` |
| `test_a_phase_with_no_retry_block_dispatches_exactly_once:1676` | left | — | card `bc8bb7ca` (03.4.4.3): gates on an agent phase |
| `test_a_phase_with_no_result_model_declared_needs_no_table_entry:1693` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_spec_phase_validates_its_result_and_returns_the_json_dump:1742` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_spec_result_missing_path_is_schema_invalid_and_fails_the_phase:1759` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_spec_attempt_that_writes_no_result_file_is_a_harness_error:1776` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_an_unregistered_result_model_is_a_named_engine_error:1790` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_context_with_no_worktree_is_a_named_engine_error:1805` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_failed_attempt_row_write_leaves_neither_line_nor_row:1818` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_all_four_outcome_names_are_journalled_as_distinct_values:1842` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_an_unexpected_error_mid_attempt_still_closes_the_phase:1879` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_busy_record_propagates_without_a_failed_phase_record[2]:1903` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_a_default_runner_carries_the_shipped_result_model_table:1943` | left | — | card `bc8bb7ca` (03.4.4.3): the runner of an agent phase |
| `test_the_production_runner_factory_carries_the_shipped_table:1961` | left | — | card `bc8bb7ca` (03.4.4.3): the runner factory |
| `test_the_prompt_the_launcher_is_pointed_at_is_the_full_brief:1992` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_the_result_contract_embeds_the_phases_result_schema:2013` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_phase_with_no_declared_result_gets_no_result_contract:2028` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_the_journalled_prompt_path_is_the_file_the_launcher_was_pointed_at:2051` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_role_with_no_methodology_still_composes_a_brief:2083` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_methodology_documents_own_headings_survive_into_the_brief:2099` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_prompt_that_cannot_be_written_is_a_named_engine_error:2116` | left | — | card `bc8bb7ca` (03.4.4.3): through the runner; the refusal is proved by `S::test_write_prompt_refuses` |
| `test_a_retry_prompt_carries_the_feedback_after_exactly_one_contract:2142` | left | — | card `bc8bb7ca` (03.4.4.3): feedback through the runner; the joining is proved by `L::test_append_feedback` |
| `test_a_third_attempt_accumulates_both_feedback_blocks_with_one_contract:2162` | left | — | card `bc8bb7ca` (03.4.4.3): feedback through the runner; the joining is proved by `L::test_append_feedback` |
| `test_each_attempts_prompt_names_its_own_result_path:2186` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_retry_changes_only_the_result_path_and_the_feedback:2204` | left | — | card `bc8bb7ca` (03.4.4.3): feedback through the runner; the joining is proved by `L::test_append_feedback` |
| `test_accumulated_feedback_blocks_keep_the_order_they_were_produced:2226` | left | — | card `bc8bb7ca` (03.4.4.3): feedback through the runner; the joining is proved by `L::test_append_feedback` |
| `test_result_class_is_used_directly:2254` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_result_class_wins_over_a_same_named_table_entry:2271` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_phase_model_retry_is_honoured:2294` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_phase_model_retry_does_not_retry_an_outcome_outside_on:2313` | left | — | card `bc8bb7ca` (03.4.4.3): the brief per attempt |
| `test_a_launcher_that_declares_on_spawn_gets_the_bridge_calls_hook:2350` | left | — | card `bc8bb7ca` (03.4.4.3): `on_spawn` |
| `test_a_launcher_that_declares_on_spawn_gets_none_outside_a_bridge_call:2366` | left | — | card `bc8bb7ca` (03.4.4.3): `on_spawn` |
| `test_a_launcher_without_on_spawn_still_works_inside_a_bridge_call:2378` | left | — | card `bc8bb7ca` (03.4.4.3): `on_spawn` |
| `test_adopt_returns_the_recorded_result_without_dispatching:2494` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_adopted_is_a_frozen_plain_value:2508` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_an_attempt_at_or_below_the_floor_is_not_adopted:2516` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_an_orphaned_attempt_is_never_adopted:2526` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_result_that_no_longer_validates_is_declined[3]:2560` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_gate_that_fails_now_declines:2583` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_gate_that_raises_now_declines_rather_than_raising:2596` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_adopt_reads_the_journal_not_the_projection:2613` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_adopt_reads_another_runs_journal:2624` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_adopt_finds_the_card_under_any_story_of_the_source_run:2650` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_phase_or_card_the_source_run_never_recorded_adopts_nothing_silently:2668` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_the_highest_ok_attempt_above_the_floor_is_adopted:2688` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_source_run_with_no_events_declines:2707` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_phase_without_a_result_model_adopts_none:2727` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_source_event_that_fails_validation_declines:2741` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_source_event_whose_payload_is_not_json_declines:2760` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_source_run_whose_ok_attempt_carries_retired_usage_keys_is_still_adopted:2776` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_an_adopted_phase_keeps_the_recorded_start:2811` | left | — | card `cc440b98` (03.4.4.4): `adopt` |
| `test_a_limit_hit_waits_for_the_reset_then_dispatches_again:2921` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_limit_hit_uses_up_neither_the_retry_budget_nor_the_free_redispatch:2942` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_reset_beyond_the_cap_escalates_naming_the_reset_time:2958` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_cap_of_zero_never_waits:2974` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_cap_above_the_wait_still_waits:2988` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_an_unknown_reset_backs_off_a_fixed_time:2998` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_an_unknown_reset_that_keeps_coming_back_escalates:3007` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_stop_during_the_wait_interrupts_it_without_failing_the_phase:3017` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_the_default_stop_is_the_running_subtasks_signal:3044` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_the_turn_allowance_covers_the_waits_and_is_zero_when_waiting_is_off:3060` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_only_a_failing_exit_can_be_a_limit_hit:3070` | reshaped | `L::test_exit_verdict[a non-zero exit carries its limit hit, a non-zero exit without a limit has none, a clean exit drops a limit]`, `S::test_classify[a non-zero exit keeps its limit hit]` | the harness reads the log (Finding 3); a harness that reports no limit hands in `None` |
| `test_by_default_a_limit_hit_escalates_at_once_without_spending_any_budget:3088` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_a_harness_without_limit_reporting_keeps_the_ordinary_harness_error_path:3109` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_the_default_runner_factory_restores_the_runs_recorded_limit_wait:3120` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |
| `test_the_default_runner_factory_without_a_recorded_run_is_refused_not_given_a_default_wait:3139` | left | — | card `cc440b98` (03.4.4.4): usage-limit waits |

## Added

- `D::test_the_dispatch_record_refuses`, `D::test_the_dispatch_record_defaults_its_timeout`,
  `D::test_the_dispatch_record_cannot_be_changed`, `D::test_a_harness_assignment_refuses_an_empty_name`: the records'
  rules, pinned in `am` by `tests/test_models.py`, not by this file.
- `L::test_exit_verdict[a timeout drops a limit, a missing exit code that is not a timeout is a harness error]`.
- `L::test_append_feedback`, `L::test_append_feedback_follows_the_process_safety_block`: `_append_feedback`, proved in
  `am` through the runner and `tests/test_prompt.py:1087`.
- `L::test_broken_gate_message`: `_broken_gate_message`, proved in `am` through the runner.
- `S::test_next_attempt[a gap stops the count, a plain file is not an attempt]` (Finding 5).
- `S::test_write_prompt[an earlier prompt is replaced]`, `S::test_write_prompt_refuses`: carried from
  `tests/test_prompt.py:562` and `:572`.
- `S::test_read_result[a folder is not a result file, no path with a model is a harness error, an unreadable file is
  schema invalid naming its error class]`, `S::test_classify[a clean exit with a limit is judged on the file]`.
- `tests/modules/workflow/application/ports/test_dispatch_files.py` and
  `tests/modules/workflow/adapters/test_local_dispatch_files.py`: the port's fake and its disk adapter.
````

- [ ] **Step 2: Edit `test_prompt.md`: Findings 3 and 5**

In `docs/project/engine-test-map/test_prompt.md`, replace Finding 3 (lines 16-18, from `3. **\`RenderedPrompt.write\`
is left for milestone 4**` to `refuses a missing folder. Milestone 4.`) with:

```markdown
3. **`RenderedPrompt.write` is `AttemptService.write_prompt`** (rows 40-42): a domain value does no I/O, so the service
   writes `rendered.text` through the `DispatchFiles` port, and the rows name its tests and the disk adapter's. Closed
   by card `d0d50a8e` (03.4.4.2).
```

Replace Finding 5 (lines 23-24, from `5. **\`dispatch\`'s reuse of` to `Milestone 4.`) with:

```markdown
5. **`dispatch`'s reuse of `FEEDBACK_HEADING` and its `_append_feedback`** (rows 43, 78) are proved by
   `append_feedback`'s tests, which import the heading from `brief.py`. Closed by card `d0d50a8e` (03.4.4.2).
```

- [ ] **Step 3: Edit `test_prompt.md`: the abbreviations, the count and five rows**

Replace the abbreviations paragraph above the `## Tests` table (lines 62-66, from `` `D` is `` to
`Five rows are \`left\` (40, 41, 42, 72, 87).`) with:

```markdown
`D` is `tests/modules/workflow/domain/test_prompt.py`, `L` `tests/modules/workflow/application/logic/test_prompt.py`,
`B` `tests/modules/workflow/application/logic/test_brief.py`, `W` `tests/modules/workflow/application/logic/test_writes_path.py`,
`A` `tests/modules/workflow/adapters/test_local_repo_doc_reader.py`, `S` `tests/modules/workflow/adapters/test_shipped_brief_parts.py`,
`P` `tests/modules/workflow/application/ports/test_repo_doc_reader.py`, `AS` `tests/modules/workflow/application/services/test_attempt_service.py`,
`AD` `tests/modules/workflow/adapters/test_local_dispatch_files.py`, `LD` `tests/modules/workflow/application/logic/test_dispatch.py`.
Two rows are `left` (72, 87).
```

Replace the four rows for `:552`, `:562`, `:572` and `:584` (lines 109-112) with:

```markdown
| `test_write_puts_utf8_prompt_text_in_the_attempt_directory:552` | reshaped | `AS::test_write_prompt[the prompt lands in the attempt folder as utf-8]`, `AD::test_write_text_writes_the_exact_utf8_bytes` | `RenderedPrompt.write` is `AttemptService.write_prompt` (Finding 3) |
| `test_write_overwrites_a_prompt_left_by_an_earlier_attempt:562` | reshaped | `AS::test_write_prompt[an earlier prompt is replaced]`, `AD::test_write_text_replaces_an_existing_file` | |
| `test_write_does_not_create_the_directory_and_says_which_one_was_missing:572` | reshaped | `AS::test_write_prompt_refuses[a missing folder is named and not created]`, `AD::test_write_text_into_a_missing_folder_raises_and_creates_nothing` | the phase, the path and the folder still missing |
| `test_the_feedback_heading_lives_in_prompt_and_dispatch_reuses_it:584` | reshaped | `B::test_the_headings_are_fixed`, `LD::test_append_feedback[blocks keep their order, one heading each]` | the value, and its reuse by `append_feedback` (Finding 5) |
```

Replace the row for `:1087` (line 147) with:

```markdown
| `test_feedback_still_appends_after_the_process_safety_block:1087` | reshaped | `B::test_feedback_still_appends_after_the_process_safety_block`, `LD::test_append_feedback_follows_the_process_safety_block` | the `compose_brief` half, and the `_append_feedback` half (Finding 5) |
```

In the `## Where each class went` table, add this row directly after the row that starts `` | `expand_writes`, ``:

```markdown
| `RenderedPrompt.write` | `AttemptService.write_prompt` in `unlit/modules/workflow/application/services/attempt_service.py` (Finding 3) |
```

- [ ] **Step 4: Edit the README**

In `docs/project/engine-test-map/README.md`, replace finding 35 (lines 182-183) with:

```markdown
35. `RenderedPrompt.write` is `AttemptService.write_prompt`, and its three tests are mapped to its tests. Closed by card
    `d0d50a8e` (03.4.4.2). [test_prompt.md, Finding 3](test_prompt.md#findings)
```

Replace finding 37 (lines 186-187) with:

```markdown
37. `dispatch`'s reuse of `FEEDBACK_HEADING` and its `_append_feedback` are proved by `append_feedback`'s tests.
    Closed by card `d0d50a8e` (03.4.4.2). [test_prompt.md, Finding 5](test_prompt.md#findings)
```

In the `## Not yet brought over` table, in the row that starts `| 4, \`workflow\` |` (line 880), replace
`` the rest of `prompt.py` (`RenderedPrompt.write`, and the parts named by `test_prompt.md`'s findings 1, 3, 5 and 6) ``
with `` the rest of `prompt.py` (the parts named by `test_prompt.md`'s findings 1 and 6) ``. Nothing else in the
README changes: the `Milestone 1: the files mapped` table records what milestone 1 mapped, and the milestone-4
section is card S7's (`b71967cd`).

- [ ] **Step 5: Run the map meta-tests**

Run: `uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py -q`
Expected: PASS. A failure names the file and line: a row naming a test or a table row id that does not exist (fix the
map to the name Tasks 1-4 wrote, never the test), or a finding whose last sentence is not a closing.

Also check the row count: `grep -c '^| \`test_' docs/project/engine-test-map/test_dispatch.md` prints `138`, and
`grep -c '| left |' docs/project/engine-test-map/test_dispatch.md` prints `110`.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/test_dispatch.md docs/project/engine-test-map/test_prompt.md docs/project/engine-test-map/README.md
git commit -m "docs: the test map of am's test_dispatch.py, and the prompt findings it closes"
```

---

## Self-review against the spec

| Spec | Where |
|---|---|
| 5.1 values, `ResultModel`, `Verdict.of_result_text`; `Adopted` not brought | Task 1; Finding 6 of `test_dispatch.md` |
| 5.2 `resolve_target`, both texts byte for byte | Task 2 (`test_resolve_target`, `test_resolve_target_refuses`, whole reasons) |
| 5.3 `build_dispatch` | Task 2 |
| 5.4 `exit_verdict`, order, a clean exit drops a limit | Task 2 (`test_exit_verdict`, 8 rows) |
| 5.5 `DispatchFiles`, `LocalDispatchFiles`, `FakeDispatchFiles` | Task 3 |
| 5.6 `AttemptService` (`next_attempt`, `write_prompt`, `read_result`, `classify`) | Task 4 |
| 5.7 `append_feedback`, `broken_gate_message` | Task 2 |
| 5.8 the deviation | Task 4, Steps 7-8 |
| 6 placement, each path through `xarch where` | every create step |
| 7.1-7.5 tests | Tasks 1-4. Shape changes: the "json the model refuses" case of `test_of_result_text` is the standalone `test_json_the_model_refuses_is_schema_invalid_with_the_models_own_text` (pydantic's text is compared whole, which a literal row cannot do across pydantic versions); "a clean exit is read_result" is the standalone `test_classify_after_a_clean_exit_is_read_result` (a table body compares one call to `then`); the service test uses `SpecResult` because a service test may import no `pydantic` |
| 8.1 `test_dispatch.md`, 138 rows, Findings 1-6 with closings | Task 5, Step 1 (closings by card id: the meta-test refuses a dotted number alone) |
| 8.2 `test_prompt.md` | Task 5, Steps 2-3 |
| 8.3 README findings 35, 37 and the `Not yet brought over` row | Task 5, Step 4 |
| 10 gates | the last steps of every task |
<!-- task-pipeline: validated -->
