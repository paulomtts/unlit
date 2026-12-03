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
