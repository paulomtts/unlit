<!-- The spec this plan implements, prepended in full; the plan follows the line after it. -->

# 07.2.5 profile: the prompt files

Card `9be2e6b4` (story S2, `faa91e53`), after 07.2.4 (`eea06457`, HEAD `cacf189e`/`24d87ec0`), before 07.2.2.

- **The spec**: `docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` at commit `2820681f` (branch
  `docs/repository-roles-spec`), read with `git show 2820681f:<path>`. Line numbers below are of that print.
- **The plan**: `docs/superpowers/plans/2026-12-08-phase-07-revised.md` at the same commit; this card is its section
  "07.2.5 profile: the prompt files", lines 489-514. Its "Global Constraints" (lines 40-55) and "Review Focus"
  (lines 57-72, point 5 names this card) bind it.
- The first design (`m07-spec`, `320042c9`) is background only.

All source paths below are under `unlit/modules/profile/` unless written in full.

## 1. What this card delivers

A step table of a flow names its prompt by a path (`prompt = ".unlit/prompts/changelog.md"`). 07.2.4 judges only the
form of that path. After this card, `profile` also **reads the file**, once, from the folder of `unlit.toml`, while it
checks the profile:

- every prompt that cannot be used is a problem under its key, all reported at once as one `ProfileInvalid`, so
  `unlit profile check` and `unlit run` refuse it before any git call;
- the `Profile` it returns holds every prompt as `{"path": <as written>, "text": <the file's text>}`, so a run can
  record the text (07.2.2 and 07.2.3 carry it);
- `unlit profile check` shows each prompt as `{"path", "sha256", "bytes"}`, never the text.

A profile with no prompt (in particular, no `[workflow]` table) reads no file beyond `unlit.toml` and is handed on,
shown and printed exactly as today.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| A prompt is read once, from the repository, by `profile` while it reads `unlit.toml`, from the folder of that file; never from a worktree | spec 5 point 1, lines 169-170 |
| `profile` hands on each flow with every `prompt` as `{path, text}` | spec 5 point 2, lines 171-172 |
| A malformed prompt is a problem under `workflow.<flow>.step.<name>.prompt`, from `profile check` and `run` alike, before any git call; the five rows this card owns: `names no file: <path>`, `resolves outside the repository: <path>`, `is <n> bytes; a prompt is at most 32768`, `is not valid UTF-8: <path>`, `is empty: <path>` | spec 5 point 5, lines 177-188; the first two rows are 07.2.4's |
| `unlit profile check` shows each prompt as `{path, sha256, bytes}`, never the text | spec 5 point 6, line 189 |
| A step's `prompt` is a path of a file inside the repository | spec 3.2, line 100 |
| `Profile.task_edits` stays the document of the flow `task`; `Profile.flows` holds every flow | spec 9, lines 349-350 |
| No declaration, no difference: with no `[workflow]` table, `Profile.as_document` and `unlit profile check`'s output are today's | spec 11, lines 374-378; card footer |
| Tests of `tests/modules/profile/` cover every row of section 5's table over real files | spec 13, line 422 |
| `read_prompt(root, relative)`, `PromptUnreadable(message)`, `PROMPT_BYTES = 32768`, `real_path` of the file against `real_path` of `root`, `FakeProfileFile(files, prompts=None)`, the test names, the commit message | plan 07.2.5, lines 489-514 |
| A prompt read from the repository at run start; a symlink out of the repository is refused | plan, Review Focus point 5, lines 69-70 |
| No `#` comments; docstrings state the contract only; frozen envelope, exit codes, every existing refusal and help text; nothing new in `unlit/bootstrap/` | `CLAUDE.md`; card footer |

Checked against HEAD (the code wins where it differs): `ProfileFile` has `read` and `create`
(`application/ports/profile_file.py:6-9`); `TomlProfileFile(files: LocalFiles)` (`adapters/toml_profile_file.py`);
`ProfileService.check` is `read_profile(document or {}), document is not None` (`application/services/profile_service.py:15-17`);
`prompt_keys(document)` returns `(flow, key, path)` (`application/logic/prompt_paths.py:15-25`); `LocalFiles.read_bytes`
returns `None` for a missing path or a non-regular file and follows symlinks, `LocalFiles.real_path` resolves
(`unlit/infra/files.py`); `ProfileController` already maps `ProfileInvalid` to `Invalid`
(`application/controller.py:35`); `bootstrap/app.py:284` already builds `TomlProfileFile(files)`, so no wiring changes.

## 3. Observable behavior

### 3.1 `PROMPT_BYTES` and `PromptUnreadable`

- `domain/settings.py`: `PROMPT_BYTES = 32768`, beside `PHASES`. It is not a `Setting`: `SETTINGS` and `KEYS` do not
  change.
- `domain/errors.py`: `PromptUnreadable(Exception)` with one argument, `message: str`, kept as `.message` (the shape of
  `ProfileUnreadable`). It is raised by `ProfileFile.read_prompt` and never leaves `ProfileService`: the controller and
  the contract do not change.

### 3.2 `ProfileFile.read_prompt(root: Path, relative: str) -> str`

The port gains this method. `relative` is a path that `prompt_path_problem` accepts (relative, no `..` part);
`<path>` in every message is `relative` exactly as written (not resolved, not normalised).

`TomlProfileFile.read_prompt` judges, in this order, and raises `PromptUnreadable` with the first that applies:

| # | Case | Message |
|---|---|---|
| 1 | `root / relative` is not a regular file, symlinks followed: missing, a folder, a dangling symlink, a path the OS cannot name (a NUL byte), or an `OSError` while looking at it (a parent folder that cannot be searched, a name too long) | `names no file: <path>` |
| 2 | `real_path(root / relative)` is not inside `real_path(root)` (`is_relative_to`): a symlink, at any part of the path, leading outside the repository | `resolves outside the repository: <path>` |
| 3 | the file has more than `PROMPT_BYTES` bytes | `is <n> bytes; a prompt is at most 32768` (`<n>` the file's size; no path) |
| 4 | its bytes are not valid UTF-8 (strict decoding) | `is not valid UTF-8: <path>` |
| 5 | the decoded text is empty or only whitespace (`str.strip()` empty) | `is empty: <path>` |

The adapter works in this sequence, so that rows 1 and 2 do not collide: `LocalFiles.is_file` (row 1), then
`real_path` of both (row 2), then `LocalFiles.read_bytes`; a `None` from it or any `OSError` from it (for example no
read permission on the file) is also `names no file: <path>`. The `try` for `OSError` covers `is_file` too: on this
Python (3.13) it raises `PermissionError` rather than answering `False`. So a file outside the root that cannot be
read is reported as outside, not as naming no file.

Otherwise it returns the text **as it is**: the bytes decoded as UTF-8, with no newline translation (`\r\n` stays
`\r\n`), no stripping (a trailing newline stays), no BOM removal. Exactly 32768 bytes is accepted. A symlink whose
target lies inside the repository is read. A `root` reached through a symlink is fine, because both sides are
`real_path`ed. The outside check (2) is made before the file's bytes are read, and a file judged outside is never
read.

`names no file` covering an `OSError` is this card's choice: the spec's table has no message for an unreadable
file, and a traceback from `profile check` would break the envelope. No other exception escapes `read_prompt` for a
`relative` of the accepted form.

### 3.3 `ProfileService.check(path)`

1. Reads `unlit.toml` and calls `read_profile` as today. A form problem (07.2.4's, including the two prompt-path rows)
   raises `ProfileInvalid` as today, and **no prompt file is read**.
2. For every `(flow, key, relative)` of `prompt_keys(document)`, in that order, calls
   `read_prompt(path.parent, relative)`. Every `PromptUnreadable` becomes `Problem(key, error.message)`. When any
   arose, all of them are raised as one `ProfileInvalid(problems)`, in `prompt_keys`' order (flows in the document's
   order, steps in each flow's order). A prompt named by two step tables is read for each and, if unreadable,
   reported under each key.
3. Otherwise returns `(profile, document is not None)` where `profile` is `read_profile`'s with its `flows` replaced
   by `with_prompt_texts(flows, texts)` (3.4), `texts` mapping each key to the text read.
4. With no prompt (no file, no `[workflow]`, or no step table with a `prompt`), the result equals `read_profile`'s and
   `read_prompt` is never called.

The document `ProfileFile.read` returned is not changed (the fake hands out the same mapping on every read).

### 3.4 `with_prompt_texts` (new, pure)

In `application/logic/prompt_paths.py` (`uv run xarch where` accepts it: pure, unit-tested in
`tests/modules/profile/application/logic/test_prompt_paths.py`).

`with_prompt_texts(flows: tuple[tuple[str, Mapping[str, object]], ...], texts: Mapping[str, str]) -> tuple[tuple[str,
Mapping[str, object]], ...]`: the same flows, in the same order, where every step table whose key
`workflow.<flow>.step.<step>.prompt` is in `texts` holds `prompt` as `{"path": <the string it held>, "text":
texts[key]}`. Such a step table, the `step` table holding it and the flow holding that are new dicts with the same
keys in the same order; a flow with no such step table, and every step table without a prompt, is the very object
given. Nothing given is changed.

### 3.5 `Profile`

In `domain/published.py`:

- `flows` and `task_edits` keep their contract; a loaded prompt is `{"path", "text"}` inside the step table, so
  `task_edits` carries the text. Its docstring says so.
- `as_document()`: each step table whose `prompt` is a mapping with `path` and `text` is shown as a new step table,
  same keys and order, with `prompt` = `{"path": <path>, "sha256": <hex SHA-256 of the text encoded as UTF-8>,
  "bytes": <length of that encoding>}`; the `step` table holding it is then a new dict. Since the text was decoded
  strictly from the file, `sha256` and `bytes` are the file's own. A step table with no prompt or a string prompt,
  and a `step` table with no loaded prompt, is the held object, as today
  (`test_task_edits_and_as_document_are_fresh` stays green). The text never appears in `as_document()`.
- The docstring of `as_document()` today says the `workflow` table holds "the step tables the profile holds"; it is
  rewritten to state that a loaded prompt is shown as `{path, sha256, bytes}`.
- `hashlib` is the only new import; the domain stays free of I/O.

### 3.6 `FakeProfileFile` and the helper

- `tests/fakes/fake_profile_file.py`: `FakeProfileFile(files=None, prompts=None)`, `prompts: Mapping[Path, str]`.
  `read_prompt(root, relative)` appends `(root, relative)` to `self.prompts_read` and returns `prompts[root /
  relative]`, else raises `PromptUnreadable(f"names no file: {relative}")`. With `path = Path("unlit.toml")` the root
  is `Path(".")`, and `Path(".") / "a.md" == Path("a.md")`.
- `tests/modules/profile/application/helpers.py`: `controller(files=None, prompts=None)` passes both on.

### 3.7 What does not change

- With no prompt: `Profile`, `as_document()`, `unlit profile check`'s output, byte for byte; no file read beyond
  `unlit.toml`.
- `SETTINGS`, `KEYS`, `read_profile`, `prompt_path_problem`, `prompt_keys`, the controller, the contract, the CLI,
  `bootstrap/`, `runs`, `workflow`; every existing refusal and help text, the envelope, the exit codes.

## 4. Error paths, end to end

`unlit profile check <file>` prints every problem of 3.2 under its key in the existing `ProfileInvalid` envelope,
exit code 1. `unlit run` gets the same problems from the same service through `profile_run_settings`, which already
turns them into `runs`' existing `InvalidProfileError` (unchanged by this card). Form problems come alone: no prompt
is read while one stands. An unreadable `unlit.toml` stays `ProfileUnreadable`.

## 5. Tests

Tests first: each refusal's test is written before its code and fails for the right reason (no `read_prompt`, no
`PromptUnreadable`). Tables use `pytest.param` ids. `export TMPDIR=/home/mtts/.cache/ur-tmp` before a run.

### 5.1 New tests

| Test | File | Tier, and why |
|---|---|---|
| `test_read_prompt_refuses` over `tmp_path`, root `tmp_path / "repo"`: missing file; a folder; a dangling symlink; a symlink to a file outside the root; a file under a symlinked folder that points outside; 32769 bytes (`is 32769 bytes; a prompt is at most 32768`); `b"\xff\xfe"`; a zero-byte file; a file of spaces, tabs and newlines; a relative path holding a NUL byte (`names no file`). Each asserts the exact message | `tests/modules/profile/adapters/test_toml_profile_file.py` | adapter tier (`xarch where`'s unit tier for the adapter): real files are the only way to prove symlinks, sizes and decoding |
| `test_a_prompt_that_cannot_be_read_names_no_file`: `TomlProfileFile` over a `LocalFiles` subclass whose `read_bytes` raises `PermissionError` | same | the `OSError` path, without relying on `chmod` (which a root user ignores) |
| `test_read_prompt_returns_the_text_as_it_is`: `"Be brief.\n"` (newline kept); `"a\r\nb\r\n"` (no translation); `"\ufeffhi"` (written as that escape; BOM kept); exactly 32768 bytes; `./a.md`; `.unlit/prompts/a.md`; a symlink to a file inside the root; a root reached through a symlink | same | adapter tier, real files |
| `test_with_prompt_texts_loads_every_named_prompt`: two flows, three step tables of which two have a prompt; asserts the result, that the given flows are unchanged, and that a flow without a prompt and a step table without one are the very objects given | `tests/modules/profile/application/logic/test_prompt_paths.py` | unit: a pure rule |
| `test_a_loaded_prompt_is_shown_by_its_hash_and_size`: `{"path": "p.md", "text": "Be brief.\n"}` shown as `{"path": "p.md", "sha256": <hashlib literal of b"Be brief.\n">, "bytes": 10}`; `"é\n"` shows `bytes` 3; `"text"` is not in `json.dumps(as_document())`; the held step table still has the text, and `task_edits` carries it | `tests/modules/profile/domain/test_published.py` | unit: a value object's view |
| `test_check_hands_on_the_prompt_text_and_shows_its_hash`: `P = Path("repo/unlit.toml")`, prompts `{Path("repo/.unlit/p.md"): "Be brief.\n"}`; `Checked.profile.task_edits["step"][...]["prompt"] == {"path": ".unlit/p.md", "text": "Be brief.\n"}`, `as_document()` shows the hash and 10 bytes, `prompts_read == [(Path("repo"), ".unlit/p.md")]` | `tests/modules/profile/application/test_check.py` | integration through the fakes: the use case (the module's convention for `check`) |
| `test_every_unreadable_prompt_is_one_problem_under_its_key`: two flows, three prompts, two missing from the fake; one `Invalid` with the two `Problem`s in `prompt_keys` order | same | integration through the fakes |
| `test_a_form_problem_is_reported_before_any_prompt_is_read`: a flow named `Bad` beside a flow `task` with a missing prompt; only the name problem; `prompts_read == []` | same | integration through the fakes |
| `test_a_profile_without_a_prompt_reads_no_prompt`: a `[workflow.task]` with `verify = false` and a step table with no `prompt`; the profile equals `read_profile`'s; `prompts_read == []` | same | integration: no declaration, no difference |
| `test_the_document_read_is_not_changed`: after `check`, the mapping the fake holds is equal to a deep copy taken before | same | integration: the fake shares the mapping |
| acceptance row `a missing prompt names no file`: `FLOWS` with no prompt file → exit 1, `[{"key": "workflow.task.step.changelog.prompt", "message": "names no file: .unlit/prompts/changelog.md"}]` | `tests/acceptance/test_profile.py`, a row of `test_profile` | acceptance: the user's view of `profile check` |
| `test_two_flows_are_printed_with_the_prompt_hash` (see 5.2) | same | acceptance |

### 5.2 The pin that turns (only this)

`tests/acceptance/test_profile.py`, row `two flows are printed under the workflow table` of `test_profile`: it checks
`FLOWS`, whose prompt file is never created, and expects the prompt printed as the string. Spec 5 points 5 and 6 make
both false, and the shared body of `test_profile` writes only `unlit.toml`. The card does not name it; it is the one
existing test that must turn. It moves out of the table into its own test, `test_two_flows_are_printed_with_the_prompt_hash`,
which writes `unlit.toml` from `FLOWS` and `.unlit/prompts/changelog.md` with `"Add a line to CHANGELOG.md.\n"`, and
expects exit 0 and the same `workflow` document with `"prompt": {"path": ".unlit/prompts/changelog.md", "sha256":
<literal>, "bytes": <literal>}`. Every other key it asserted (`quick.remove`, `task.verify`, `after`, `blocks`) keeps
its assertion. The commit message and the report say so.

`BAD_PROMPT`, `ENGINE_FLOW`, `BAD_FLOW_NAME`, `EMPTY_TASK`, `test_task_edits_and_as_document_are_fresh`, and every
test of `read_profile` and `prompt_paths` stay as they are and green. Any other test that turns red is a defect of
this card: stop and say so.

## 6. Out of scope

- Carrying the flow into the run row (07.2.2, 07.2.3); a resume reading no profile and a prompt edited after the run
  started (spec 5 point 3; 07.3.4's acceptance); the digest's `prompt` field (spec 5 point 4; 07.1.x).
- Protecting prompt paths from the fixer (spec 5 point 7); a prompt replacing `system.md` (point 8); `model` and
  `timeout_minutes` (points 9-10); judging any other key of a step table (07.1.5).
- `--workflow` and judging every flow in `profile check` (07.3.6); `unlit workflow show` (07.3.7); docs (07.3.5);
  a deviation section (spec 11 lists none for this card).
- Everything of the spec's sections 14 and 16; a `[workflow]` table in this repository's `unlit.toml`; any file in
  `unlit/bootstrap/`, `tests/scenario/` or `unlit/modules/workflow/adapters/bundles/`.

## 7. For the planner

One task: the port, the error, the constant, the adapter, the pure rule, `as_document`, the service, the fake and the
turned acceptance row change together (the fake must implement the port the service calls). Order inside it: the
adapter tests red, then `PROMPT_BYTES`, `PromptUnreadable`, the port and the adapter green; `with_prompt_texts` red
then green; the `as_document` test red then green; the use-case tests red (fake and helper extended first), the
service green; the acceptance row added and the turned pin moved; the three gates green. Commit
`profile: the prompt files`, with the `Plan-Hash` trailer.

Review Focus for this card (inputs most likely to bite, each pinned by a row of 5.1):

1. `.unlit/prompts -> /home/me/shared` (a symlinked folder leading out): refused as outside, its file never read.
2. A prompt saved by an editor that writes `\r\n` or a BOM: handed on byte-identical, so the hash shown is the file's.
3. A prompt the user cannot read: `names no file`, in the envelope, not a traceback.
4. A missing prompt beside a bad flow name: only the name is reported; fix it, then the missing file shows.
5. A repository whose `unlit.toml` has no prompt: no extra file read, output unchanged.

---

# 07.2.5 profile: the prompt files Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `profile` reads every prompt file a flow's step table names, once, from the folder of `unlit.toml`, refuses
each one that cannot be used as a `Problem` under its key, hands each prompt on as `{"path", "text"}`, and shows it in
`unlit profile check` as `{"path", "sha256", "bytes"}`.

**Architecture:** The port `ProfileFile` gains `read_prompt(root, relative) -> str`; `TomlProfileFile` implements it
over `LocalFiles` and raises the new `PromptUnreadable(message)`. `ProfileService.check` reads every prompt of
`prompt_keys(document)` after `read_profile` accepts the document, gathers every `PromptUnreadable` into one
`ProfileInvalid`, and replaces `Profile.flows` with the pure `with_prompt_texts(flows, texts)`. `Profile.as_document`
shows a loaded prompt by its hash and size. The controller, the contract, the CLI and `bootstrap/` do not change.

**Tech Stack:** Python 3.13, `pathlib`, `hashlib`, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/07-2-5-profile-the-9be2e6b4.md` (prepended above, in full).

## Global Constraints

- Gates, all three green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Before every test run on this machine: `export TMPDIR=/home/mtts/.cache/ur-tmp`.
- No `#` comments in `unlit/` or `tests/`; tool directives stay. Docstrings state the contract only.
- `tests/scenario/` is frozen. Nothing in `unlit/bootstrap/`, `unlit/modules/workflow/adapters/bundles/`, `runs` or
  `workflow` changes.
- Never loosen the profile (`architecture/unlit/unlit.yaml`), a guard, a gate or an existing test. The only existing
  test that changes is the acceptance row `two flows are printed under the workflow table` (spec 5.2); any other red
  test is a defect of this card: stop and say so.
- No declaration, no difference: with no prompt, `Profile`, `as_document()` and `unlit profile check`'s output are
  today's, byte for byte, and no file beyond `unlit.toml` is read.
- `PROMPT_BYTES = 32768`. The five messages, exactly: `names no file: <path>`, `resolves outside the repository:
  <path>`, `is <n> bytes; a prompt is at most 32768`, `is not valid UTF-8: <path>`, `is empty: <path>`; `<path>` is
  `relative` exactly as written.
- `SETTINGS`, `KEYS`, `read_profile`, `prompt_path_problem`, `prompt_keys`, the controller, the contract, the CLI, every
  existing refusal and help text, the envelope and the exit codes do not change.
- Commit message: `profile: the prompt files`, with the `Plan-Hash` trailer.

## Review Focus

1. `.unlit/prompts -> /home/me/shared` (a symlinked folder leading out): refused as `resolves outside the repository`,
   its file never read. Pinned in Step 1 (`a file under a symlinked folder that points outside` row and
   `test_a_prompt_outside_the_repository_is_never_read`).
2. A prompt saved with `\r\n` or a BOM: handed on byte-identical, so the hash shown is the file's. Pinned in Step 1
   (`test_read_prompt_returns_the_text_as_it_is`) and Step 9 (`test_a_loaded_prompt_is_shown_by_its_hash_and_size`).
3. A prompt the user cannot read, or a name the OS refuses (too long, a NUL byte): `names no file`, in the envelope,
   never a traceback. Pinned in Step 1 (`test_a_prompt_that_cannot_be_read_names_no_file`, the `a name too long` and
   `a NUL byte` rows).
4. A missing prompt beside a bad flow name: only the name is reported, no prompt read. Pinned in Step 14
   (`test_a_form_problem_is_reported_before_any_prompt_is_read`).
5. A repository whose `unlit.toml` has no prompt: no extra file read, output unchanged. Pinned in Step 14
   (`test_a_profile_without_a_prompt_reads_no_prompt`) and by the unchanged acceptance tests
   `test_a_profile_without_a_workflow_table_prints_none` and `test_a_flow_with_no_key_prints_no_workflow`.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/profile/domain/settings.py` | modify | `PROMPT_BYTES = 32768` beside `PHASES` |
| `unlit/modules/profile/domain/errors.py` | modify | `PromptUnreadable(message)` |
| `unlit/modules/profile/application/ports/profile_file.py` | modify | the port gains `read_prompt` |
| `unlit/modules/profile/adapters/toml_profile_file.py` | modify | `TomlProfileFile.read_prompt` over `LocalFiles` |
| `unlit/modules/profile/application/logic/prompt_paths.py` | modify | the pure `with_prompt_texts` |
| `unlit/modules/profile/domain/published.py` | modify | `as_document` shows a loaded prompt as `{path, sha256, bytes}` |
| `unlit/modules/profile/application/services/profile_service.py` | modify | `check` reads the prompts |
| `tests/fakes/fake_profile_file.py` | modify | `FakeProfileFile(files=None, prompts=None)`, `read_prompt`, `prompts_read` |
| `tests/modules/profile/application/helpers.py` | modify | `controller(files=None, prompts=None)`, `wired(...)` |
| `tests/modules/profile/adapters/test_toml_profile_file.py` | modify | the adapter's tests over real files |
| `tests/modules/profile/application/logic/test_prompt_paths.py` | modify | `with_prompt_texts`' test |
| `tests/modules/profile/domain/test_published.py` | modify | `as_document`'s test |
| `tests/modules/profile/application/test_check.py` | modify | the use-case tests |
| `tests/acceptance/test_profile.py` | modify | the new row, the turned pin moved into its own test |

---

### Task 1: profile: the prompt files

One task (spec 7): the fake must implement the port the service calls, so everything lands in one commit.

**Files:**
- Modify: `unlit/modules/profile/domain/settings.py:5` (after `PHASES`)
- Modify: `unlit/modules/profile/domain/errors.py` (append)
- Modify: `unlit/modules/profile/application/ports/profile_file.py`
- Modify: `unlit/modules/profile/adapters/toml_profile_file.py`
- Modify: `unlit/modules/profile/application/logic/prompt_paths.py` (append)
- Modify: `unlit/modules/profile/domain/published.py`
- Modify: `unlit/modules/profile/application/services/profile_service.py`
- Modify: `tests/fakes/fake_profile_file.py`
- Modify: `tests/modules/profile/application/helpers.py`
- Test: `tests/modules/profile/adapters/test_toml_profile_file.py`
- Test: `tests/modules/profile/application/logic/test_prompt_paths.py`
- Test: `tests/modules/profile/domain/test_published.py`
- Test: `tests/modules/profile/application/test_check.py`
- Test: `tests/acceptance/test_profile.py`

**Interfaces:**
- Consumes (existing): `LocalFiles.is_file(path) -> bool`, `LocalFiles.real_path(path) -> Path`,
  `LocalFiles.read_bytes(path) -> bytes | None` (`unlit/infra/files.py`); `read_profile(document) -> Profile`;
  `prompt_keys(document) -> tuple[tuple[str, str, str], ...]` giving `(flow, key, path)`; `Problem(key, message)`;
  `ProfileInvalid(problems: tuple)`.
- Produces:
  - `unlit.modules.profile.domain.settings.PROMPT_BYTES: int = 32768`
  - `unlit.modules.profile.domain.errors.PromptUnreadable(message: str)`, attribute `.message: str`
  - `ProfileFile.read_prompt(self, root: Path, relative: str) -> str` (port) and `TomlProfileFile.read_prompt`
  - `with_prompt_texts(flows: tuple[tuple[str, Mapping[str, object]], ...], texts: Mapping[str, str]) ->
    tuple[tuple[str, Mapping[str, object]], ...]` in `application/logic/prompt_paths.py`
  - `FakeProfileFile(files=None, prompts: Mapping[Path, str] | None = None)` with `.prompts_read: list[tuple[Path,
    str]]`
  - `tests.modules.profile.application.helpers.controller(files=None, prompts=None) -> ProfileController` and
    `wired(files=None, prompts=None) -> tuple[ProfileController, FakeProfileFile]`

#### Part A: the adapter

- [ ] **Step 1: Write the failing adapter tests**

In `tests/modules/profile/adapters/test_toml_profile_file.py`, replace the import block at the top with:

```python
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.profile.adapters.toml_profile_file import TomlProfileFile
from unlit.modules.profile.domain.errors import ProfileExists, ProfileUnreadable, ProfileUnwritable, PromptUnreadable
```

and append at the end of the file:

```python
_Layout = Callable[[Path], tuple[Path, str]]


def _repo(tmp: Path) -> Path:
    root = tmp / "repo"
    root.mkdir()
    return root


def _written(tmp: Path, relative: str, data: bytes) -> tuple[Path, str]:
    root = _repo(tmp)
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_bytes(data)
    return root, relative


def _missing(tmp: Path) -> tuple[Path, str]:
    return _repo(tmp), "missing.md"


def _folder(tmp: Path) -> tuple[Path, str]:
    root = _repo(tmp)
    (root / "d").mkdir()
    return root, "d"


def _dangling(tmp: Path) -> tuple[Path, str]:
    root = _repo(tmp)
    (root / "p.md").symlink_to(root / "gone.md")
    return root, "p.md"


def _linked_out(tmp: Path) -> tuple[Path, str]:
    root = _repo(tmp)
    (tmp / "out.md").write_bytes(b"Be brief.\n")
    (root / "p.md").symlink_to(tmp / "out.md")
    return root, "p.md"


def _folder_linked_out(tmp: Path) -> tuple[Path, str]:
    root = _repo(tmp)
    (tmp / "shared").mkdir()
    (tmp / "shared" / "p.md").write_bytes(b"Be brief.\n")
    (root / ".unlit").mkdir()
    (root / ".unlit" / "prompts").symlink_to(tmp / "shared")
    return root, ".unlit/prompts/p.md"


def _too_big(tmp: Path) -> tuple[Path, str]:
    return _written(tmp, "p.md", b"a" * 32769)


def _not_utf8(tmp: Path) -> tuple[Path, str]:
    return _written(tmp, "p.md", b"\xff\xfe")


def _zero_bytes(tmp: Path) -> tuple[Path, str]:
    return _written(tmp, "p.md", b"")


def _blank(tmp: Path) -> tuple[Path, str]:
    return _written(tmp, "p.md", b" \t\n  \r\n")


def _nul(tmp: Path) -> tuple[Path, str]:
    return _repo(tmp), "a\x00b.md"


def _too_long(tmp: Path) -> tuple[Path, str]:
    return _repo(tmp), "x" * 300


@pytest.mark.parametrize("layout, message", [
    pytest.param(_missing, "names no file: missing.md", id="a missing file names no file"),
    pytest.param(_folder, "names no file: d", id="a folder names no file"),
    pytest.param(_dangling, "names no file: p.md", id="a dangling symlink names no file"),
    pytest.param(_linked_out, "resolves outside the repository: p.md", id="a symlink to a file outside the root"),
    pytest.param(_folder_linked_out, "resolves outside the repository: .unlit/prompts/p.md",
                 id="a file under a symlinked folder that points outside"),
    pytest.param(_too_big, "is 32769 bytes; a prompt is at most 32768", id="32769 bytes is too big"),
    pytest.param(_not_utf8, "is not valid UTF-8: p.md", id="bytes that are not UTF-8"),
    pytest.param(_zero_bytes, "is empty: p.md", id="a zero-byte file is empty"),
    pytest.param(_blank, "is empty: p.md", id="spaces, tabs and newlines are empty"),
    pytest.param(_nul, "names no file: a\x00b.md", id="a NUL byte names no file"),
    pytest.param(_too_long, "names no file: " + "x" * 300, id="a name too long names no file"),
])
def test_read_prompt_refuses(tmp_path: Path, layout: _Layout, message: str):
    root, relative = layout(tmp_path)
    with pytest.raises(PromptUnreadable) as caught:
        adapter().read_prompt(root, relative)
    assert caught.value.message == message


class _UnreadableFiles(LocalFiles):
    def read_bytes(self, path: Path) -> bytes | None:
        raise PermissionError(13, "Permission denied", str(path))


def test_a_prompt_that_cannot_be_read_names_no_file(tmp_path: Path):
    root, relative = _written(tmp_path, "p.md", b"Be brief.\n")
    with pytest.raises(PromptUnreadable) as caught:
        TomlProfileFile(_UnreadableFiles()).read_prompt(root, relative)
    assert caught.value.message == "names no file: p.md"


class _RecordingFiles(LocalFiles):
    def __init__(self) -> None:
        self.read: list[Path] = []

    def read_bytes(self, path: Path) -> bytes | None:
        self.read.append(path)
        return super().read_bytes(path)


def test_a_prompt_outside_the_repository_is_never_read(tmp_path: Path):
    root, relative = _folder_linked_out(tmp_path)
    files = _RecordingFiles()
    with pytest.raises(PromptUnreadable):
        TomlProfileFile(files).read_prompt(root, relative)
    assert files.read == []


def _linked_in(tmp: Path) -> tuple[Path, str]:
    root, _ = _written(tmp, "real.md", b"Be brief.\n")
    (root / "p.md").symlink_to(root / "real.md")
    return root, "p.md"


def _root_linked(tmp: Path) -> tuple[Path, str]:
    root, relative = _written(tmp, "p.md", b"Be brief.\n")
    (tmp / "link").symlink_to(root)
    return tmp / "link", relative


@pytest.mark.parametrize("layout, text", [
    pytest.param(lambda tmp: _written(tmp, "p.md", b"Be brief.\n"), "Be brief.\n", id="the trailing newline is kept"),
    pytest.param(lambda tmp: _written(tmp, "p.md", b"a\r\nb\r\n"), "a\r\nb\r\n", id="CRLF is not translated"),
    pytest.param(lambda tmp: _written(tmp, "p.md", "\ufeffhi".encode()), "\ufeffhi", id="a BOM is kept"),
    pytest.param(lambda tmp: _written(tmp, "p.md", b"a" * 32768), "a" * 32768, id="exactly 32768 bytes is read"),
    pytest.param(lambda tmp: (_written(tmp, "a.md", b"Be brief.\n")[0], "./a.md"), "Be brief.\n",
                 id="a leading dot part is read"),
    pytest.param(lambda tmp: _written(tmp, ".unlit/prompts/a.md", b"Be brief.\n"), "Be brief.\n",
                 id="a file in a hidden folder is read"),
    pytest.param(_linked_in, "Be brief.\n", id="a symlink to a file inside the root is read"),
    pytest.param(_root_linked, "Be brief.\n", id="a root reached through a symlink is read"),
])
def test_read_prompt_returns_the_text_as_it_is(tmp_path: Path, layout: _Layout, text: str):
    root, relative = layout(tmp_path)
    assert adapter().read_prompt(root, relative) == text
```

- [ ] **Step 2: Run the adapter tests to see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/modules/profile/adapters/test_toml_profile_file.py`
Expected: collection error, `ImportError: cannot import name 'PromptUnreadable' from 'unlit.modules.profile.domain.errors'`.

- [ ] **Step 3: Add `PROMPT_BYTES`, `PromptUnreadable`, the port method and the adapter**

In `unlit/modules/profile/domain/settings.py`, directly under the `PHASES = (...)` line, add:

```python
PROMPT_BYTES = 32768
```

`SETTINGS` and everything else in that file stay as they are.

Append to `unlit/modules/profile/domain/errors.py`:

```python


class PromptUnreadable(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
```

Replace `unlit/modules/profile/application/ports/profile_file.py` with:

```python
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol


class ProfileFile(Protocol):
    def read(self, path: Path) -> Mapping[str, object] | None: ...

    def create(self, path: Path, text: str) -> None: ...

    def read_prompt(self, root: Path, relative: str) -> str:
        """The text of the file `relative` names under the folder `root`, its bytes decoded as UTF-8 and nothing else
        changed. Raises `PromptUnreadable`, its message naming `relative` as written, with the first that applies:
        `names no file` when no regular file is there or it cannot be looked at or read, `resolves outside the
        repository` when its real path is not inside the real path of `root` (the file is then not read), `is <n>
        bytes; a prompt is at most 32768`, `is not valid UTF-8`, `is empty` when the text is only whitespace."""
        ...
```

Replace `unlit/modules/profile/adapters/toml_profile_file.py` with:

```python
import tomllib
from collections.abc import Mapping
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.profile.domain.errors import (
    ProfileExists,
    ProfileUnreadable,
    ProfileUnwritable,
    PromptUnreadable,
)
from unlit.modules.profile.domain.settings import PROMPT_BYTES


class TomlProfileFile:
    def __init__(self, files: LocalFiles) -> None:
        self._files = files

    def read(self, path: Path) -> Mapping[str, object] | None:
        try:
            text = self._files.read_text(path)
            if text is None:
                return None
            return tomllib.loads(text)
        except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError) as error:
            raise ProfileUnreadable(str(error)) from error

    def create(self, path: Path, text: str) -> None:
        try:
            created = self._files.create_text(path, text)
        except (OSError, UnicodeEncodeError) as error:
            raise ProfileUnwritable(str(error)) from error
        if not created:
            raise ProfileExists(path)

    def read_prompt(self, root: Path, relative: str) -> str:
        path = root / relative
        try:
            if not self._files.is_file(path):
                raise PromptUnreadable(f"names no file: {relative}")
            if not self._files.real_path(path).is_relative_to(self._files.real_path(root)):
                raise PromptUnreadable(f"resolves outside the repository: {relative}")
            data = self._files.read_bytes(path)
        except OSError as error:
            raise PromptUnreadable(f"names no file: {relative}") from error
        if data is None:
            raise PromptUnreadable(f"names no file: {relative}")
        return _prompt_text(data, relative)


def _prompt_text(data: bytes, relative: str) -> str:
    if len(data) > PROMPT_BYTES:
        raise PromptUnreadable(f"is {len(data)} bytes; a prompt is at most {PROMPT_BYTES}")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise PromptUnreadable(f"is not valid UTF-8: {relative}") from error
    if not text.strip():
        raise PromptUnreadable(f"is empty: {relative}")
    return text
```

Notes for the implementer: `PromptUnreadable` is not an `OSError`, so the two raised inside the `try` pass through the
`except` untouched. `Path.is_file()` on Python 3.13 answers `False` for a NUL byte and raises `OSError` for a name too
long (and `PermissionError` for a parent that cannot be searched); the `try` turns both into `names no file`. Decode
with `"utf-8"`, never `"utf-8-sig"`: the BOM must stay.

- [ ] **Step 4: Run the adapter tests to see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/modules/profile/adapters/test_toml_profile_file.py`
Expected: all pass (the nine existing tests and the new ones).

#### Part B: `with_prompt_texts`

- [ ] **Step 5: Write the failing test of `with_prompt_texts`**

In `tests/modules/profile/application/logic/test_prompt_paths.py`, replace the import block with:

```python
import copy

import pytest

from unlit.modules.profile.application.logic.prompt_paths import (
    prompt_keys,
    prompt_path_problem,
    with_prompt_texts,
)
```

and append:

```python
def test_with_prompt_texts_loads_every_named_prompt():
    quick_a = {"prompt": "q.md", "after": "plan"}
    quick_b = {"after": "review"}
    quick = {"name": "quick", "step": {"a": quick_a, "b": quick_b}}
    idle = {"name": "idle", "verify": False}
    task_z = {"after": "review", "prompt": "z.md", "blocks": False}
    task = {"name": "task", "verify": False, "step": {"z": task_z}}
    flows = (("quick", quick), ("idle", idle), ("task", task))
    before = copy.deepcopy(flows)
    texts = {"workflow.quick.step.a.prompt": "Q\n", "workflow.task.step.z.prompt": "Z\r\n"}
    result = with_prompt_texts(flows, texts)
    assert result == (
        ("quick", {"name": "quick", "step": {
            "a": {"prompt": {"path": "q.md", "text": "Q\n"}, "after": "plan"}, "b": {"after": "review"}}}),
        ("idle", {"name": "idle", "verify": False}),
        ("task", {"name": "task", "verify": False, "step": {
            "z": {"after": "review", "prompt": {"path": "z.md", "text": "Z\r\n"}, "blocks": False}}}),
    )
    assert flows == before
    assert (result[1][1] is idle, result[0][1]["step"]["b"] is quick_b) == (True, True)
    assert (list(result[2][1]), list(result[2][1]["step"]["z"])) == (
        ["name", "verify", "step"], ["after", "prompt", "blocks"])


def test_with_no_text_every_flow_is_the_one_given():
    quick = {"name": "quick", "step": {"a": {"prompt": "q.md"}}}
    task = {"name": "task", "verify": False}
    result = with_prompt_texts((("quick", quick), ("task", task)), {})
    assert (result[0][1] is quick, result[1][1] is task) == (True, True)
```

- [ ] **Step 6: Run it to see it fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/modules/profile/application/logic/test_prompt_paths.py`
Expected: collection error, `ImportError: cannot import name 'with_prompt_texts'`.

- [ ] **Step 7: Write `with_prompt_texts`**

Append to `unlit/modules/profile/application/logic/prompt_paths.py`:

```python


_Flows = tuple[tuple[str, Mapping[str, object]], ...]


def with_prompt_texts(flows: _Flows, texts: Mapping[str, str]) -> _Flows:
    """`flows` in the same order, where every step table whose key `workflow.<flow>.step.<step>.prompt` is in `texts`
    holds its `prompt` as `{"path": <the string it held>, "text": texts[<that key>]}`. Such a step table, the `step`
    table holding it and the flow holding that are new dicts with the same keys in the same order; every other flow
    and step table is the very object given. Nothing given is changed."""
    return tuple((name, _with_texts(name, flow, texts)) for name, flow in flows)


def _with_texts(name: str, flow: Mapping[str, object], texts: Mapping[str, str]) -> Mapping[str, object]:
    steps = flow.get("step")
    if not isinstance(steps, Mapping):
        return flow
    keys = {step: f"workflow.{name}.step.{step}.prompt" for step in steps}
    if not any(key in texts for key in keys.values()):
        return flow
    loaded = {
        step: _with_text(table, texts[keys[step]]) if keys[step] in texts else table for step, table in steps.items()
    }
    return {**flow, "step": loaded}


def _with_text(table: Mapping[str, object], text: str) -> dict[str, object]:
    return {**table, "prompt": {"path": table["prompt"], "text": text}}
```

- [ ] **Step 8: Run it to see it pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/modules/profile/application/logic/test_prompt_paths.py`
Expected: all pass.

#### Part C: `Profile.as_document`

- [ ] **Step 9: Write the failing test of `as_document`**

In `tests/modules/profile/domain/test_published.py`, replace the first line `import pytest` with:

```python
import json

import pytest
```

and append:

```python
def test_a_loaded_prompt_is_shown_by_its_hash_and_size():
    loaded = {"after": "review", "prompt": {"path": "p.md", "text": "Be brief.\n"}, "blocks": False}
    plain = {"after": "plan"}
    wide = {"prompt": {"path": "e.md", "text": "é\n"}}
    step = {"a": loaded, "b": plain, "c": wide}
    profile = _profile(flows=(("task", {"name": "task", "step": step}),))
    document = profile.as_document()
    shown = document["workflow"]["task"]["step"]
    assert shown == {
        "a": {"after": "review", "prompt": {
            "path": "p.md", "sha256": "96fb1c7f068c5ce63e2b45fc4aea602d48d5302be6ca033f3e1f0c7148558a49", "bytes": 10,
        }, "blocks": False},
        "b": {"after": "plan"},
        "c": {"prompt": {
            "path": "e.md", "sha256": "edd3a863872a04239eb29ad4bc12fc892b3d4ae57cc7e786a3697816f8e141c2", "bytes": 3,
        }},
    }
    assert (list(shown["a"]), shown["b"] is plain) == (["after", "prompt", "blocks"], True)
    assert '"text"' not in json.dumps(document)
    assert loaded["prompt"] == {"path": "p.md", "text": "Be brief.\n"}
    assert profile.task_edits["step"] is step
    assert profile.task_edits["step"]["a"]["prompt"]["text"] == "Be brief.\n"
```

(The two hashes are `hashlib.sha256(b"Be brief.\n").hexdigest()` and `hashlib.sha256("é\n".encode()).hexdigest()`;
they are literals on purpose.)

- [ ] **Step 10: Run it to see it fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/modules/profile/domain/test_published.py`
Expected: `test_a_loaded_prompt_is_shown_by_its_hash_and_size` FAILS on `assert shown == {...}` (the prompt is shown
with its `text`); every other test passes.

- [ ] **Step 11: Show a loaded prompt by its hash and size**

In `unlit/modules/profile/domain/published.py`:

Replace the import block with:

```python
import hashlib
from collections.abc import Mapping
from dataclasses import dataclass

from unlit.modules.profile.domain.settings import PHASES as PHASES
from unlit.modules.profile.domain.settings import SETTINGS
```

After the existing `_fresh` function, add:

```python
def _is_loaded(table: object) -> bool:
    prompt = table.get("prompt") if isinstance(table, Mapping) else None
    return isinstance(prompt, Mapping) and "path" in prompt and "text" in prompt


def _shown_prompt(table: Mapping[str, object]) -> dict[str, object]:
    prompt = table["prompt"]
    data = prompt["text"].encode("utf-8")
    return {**table, "prompt": {"path": prompt["path"], "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}}


def _shown_steps(step: object) -> object:
    if not isinstance(step, Mapping) or not any(_is_loaded(table) for table in step.values()):
        return step
    return {name: _shown_prompt(table) if _is_loaded(table) else table for name, table in step.items()}


def _shown_flow(flow: Mapping[str, object]) -> dict[str, object]:
    return {key: _shown_steps(value) if key == "step" else value for key, value in _fresh(flow).items() if key != "name"}
```

Replace the `task_edits` docstring with:

```python
        """The document of the flow `task`, `{"name": "task"}` followed by the keys the file wrote, as a new dict whose
        `steps` and `remove` lists are new lists and whose `step` table is the one the profile holds, a loaded prompt
        in it being `{"path": <as written>, "text": <the file's text>}`; `None` when the profile has no flow `task` or
        that flow wrote no key."""
```

Replace the `as_document` docstring with:

```python
        """The profile as a new document, one table per table of the profile; a `workflow` table comes after `check`
        only when a flow wrote a key, holding `{<flow>: <the keys it wrote>}` for each such flow in the order of
        `flows`, with new `steps` and `remove` lists. A step table whose prompt is loaded is shown as a new table, same
        keys in the same order, its `prompt` being `{"path", "sha256", "bytes"}` of the text encoded as UTF-8, inside a
        new `step` table; every other step table and `step` table is the one the profile holds. The text of a prompt is
        never shown."""
```

Replace the `written = {...}` expression in `as_document` with:

```python
        written = {name: _shown_flow(flow) for name, flow in self.flows if _wrote(flow)}
```

- [ ] **Step 12: Run the domain tests to see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/modules/profile/domain/`
Expected: all pass, `test_task_edits_and_as_document_are_fresh` among them unchanged.

#### Part D: the service

- [ ] **Step 13: Extend the fake and the helper**

Replace `tests/fakes/fake_profile_file.py` with:

```python
from collections.abc import Mapping
from pathlib import Path

from unlit.modules.profile.domain.errors import ProfileExists, ProfileUnreadable, ProfileUnwritable, PromptUnreadable


class FakeProfileFile:
    def __init__(
        self,
        files: Mapping[Path, Mapping[str, object] | str] | None = None,
        prompts: Mapping[Path, str] | None = None,
    ) -> None:
        self.files = dict(files or {})
        self.prompts = dict(prompts or {})
        self.created: dict[Path, str] = {}
        self.prompts_read: list[tuple[Path, str]] = []

    def read(self, path: Path) -> Mapping[str, object] | None:
        content = self.files.get(path)
        if isinstance(content, str):
            raise ProfileUnreadable(content)
        return content

    def create(self, path: Path, text: str) -> None:
        if path in self.files or path in self.created:
            raise ProfileExists(path)
        if path.parent.name == "missing":
            raise ProfileUnwritable("no such folder")
        self.created[path] = text

    def read_prompt(self, root: Path, relative: str) -> str:
        self.prompts_read.append((root, relative))
        text = self.prompts.get(root / relative)
        if text is None:
            raise PromptUnreadable(f"names no file: {relative}")
        return text
```

Replace `tests/modules/profile/application/helpers.py` with:

```python
from collections.abc import Mapping
from pathlib import Path

from tests.fakes.fake_profile_file import FakeProfileFile
from unlit.modules.profile.application.controller import ProfileController
from unlit.modules.profile.application.services.profile_service import ProfileService


def wired(
    files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None
) -> tuple[ProfileController, FakeProfileFile]:
    file = FakeProfileFile(files, prompts)
    return ProfileController(ProfileService(file)), file


def controller(
    files: Mapping[Path, Mapping[str, object] | str] | None = None, prompts: Mapping[Path, str] | None = None
) -> ProfileController:
    return wired(files, prompts)[0]
```

- [ ] **Step 14: Write the failing use-case tests**

In `tests/modules/profile/application/test_check.py`, replace the import block (the lines after the module docstring,
up to but not including `P = Path("unlit.toml")`, which stays) with:

```python
import copy
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.profile.application.helpers import controller, wired
from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.contract import Checked, CheckProfile, Invalid, Problem, Profile, Unreadable
```

and append:

```python
_PROMPTED = {"workflow": {"task": {"step": {"changelog": {"after": "review", "prompt": ".unlit/p.md"}}}}}


def test_check_hands_on_the_prompt_text_and_shows_its_hash():
    path = Path("repo/unlit.toml")
    check, file = wired({path: _PROMPTED}, {Path("repo/.unlit/p.md"): "Be brief.\n"})
    result = check.check(CheckProfile(path))
    assert isinstance(result, Checked) and result.found
    assert result.profile.task_edits["step"]["changelog"]["prompt"] == {"path": ".unlit/p.md", "text": "Be brief.\n"}
    assert result.profile.as_document()["workflow"]["task"]["step"]["changelog"]["prompt"] == {
        "path": ".unlit/p.md", "sha256": "96fb1c7f068c5ce63e2b45fc4aea602d48d5302be6ca033f3e1f0c7148558a49", "bytes": 10,
    }
    assert file.prompts_read == [(Path("repo"), ".unlit/p.md")]


def test_every_unreadable_prompt_is_one_problem_under_its_key():
    document = {"workflow": {
        "quick": {"step": {"a": {"prompt": "a.md"}, "b": {"prompt": "b.md"}}},
        "task": {"step": {"c": {"after": "review", "prompt": "c.md"}}},
    }}
    result = controller({P: document}, {Path("b.md"): "B\n"}).check(CheckProfile(P))
    assert result == Invalid((
        Problem("workflow.quick.step.a.prompt", "names no file: a.md"),
        Problem("workflow.task.step.c.prompt", "names no file: c.md"),
    ))


def test_a_form_problem_is_reported_before_any_prompt_is_read():
    document = {"workflow": {"Bad": {"verify": False}, "task": {"step": {"c": {"prompt": "c.md"}}}}}
    check, file = wired({P: document})
    result = check.check(CheckProfile(P))
    assert isinstance(result, Invalid) and [problem.key for problem in result.problems] == ["workflow.Bad"]
    assert file.prompts_read == []


def test_a_profile_without_a_prompt_reads_no_prompt():
    document = {"workflow": {"task": {"verify": False, "step": {"c": {"after": "review"}}}}}
    check, file = wired({P: document})
    assert check.check(CheckProfile(P)) == Checked(read_profile(document), True)
    assert file.prompts_read == []


def test_the_document_read_is_not_changed():
    document = {"workflow": {
        "quick": {"remove": ["spec"]},
        "task": {"verify": False, "step": {"changelog": {"after": "review", "prompt": ".unlit/p.md"}}},
    }}
    before = copy.deepcopy(document)
    result = controller({P: document}, {Path(".unlit/p.md"): "Be brief.\n"}).check(CheckProfile(P))
    assert isinstance(result, Checked)
    assert document == before
```

(`P = Path("unlit.toml")`, so the root is `Path(".")` and `Path(".") / "b.md" == Path("b.md")`.)

- [ ] **Step 15: Run them to see the right ones fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/modules/profile/application/test_check.py`
Expected: FAIL `test_check_hands_on_the_prompt_text_and_shows_its_hash` (the prompt is still the string `.unlit/p.md`)
and `test_every_unreadable_prompt_is_one_problem_under_its_key` (a `Checked`, not an `Invalid`). The other three new
tests already pass, since nothing reads a prompt yet: they pin that the service keeps these properties. The four
existing tests pass.

- [ ] **Step 16: Read the prompts in `ProfileService.check`**

Replace `unlit/modules/profile/application/services/profile_service.py` with:

```python
from dataclasses import replace
from pathlib import Path

from unlit.modules.profile.application.logic.lookup import keys_named
from unlit.modules.profile.application.logic.prompt_paths import prompt_keys, with_prompt_texts
from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.application.logic.starter import starter_text
from unlit.modules.profile.application.ports.profile_file import ProfileFile
from unlit.modules.profile.domain.errors import ProfileInvalid, PromptUnreadable, UnknownKey
from unlit.modules.profile.domain.published import KEYS, Key, Problem, Profile


class ProfileService:
    def __init__(self, file: ProfileFile) -> None:
        self._file = file

    def check(self, path: Path) -> tuple[Profile, bool]:
        document = self._file.read(path)
        profile = read_profile(document or {})
        texts = self._prompt_texts(path.parent, prompt_keys(document or {}))
        return replace(profile, flows=with_prompt_texts(profile.flows, texts)), document is not None

    def _prompt_texts(self, root: Path, keys: tuple[tuple[str, str, str], ...]) -> dict[str, str]:
        texts: dict[str, str] = {}
        problems: list[Problem] = []
        for _, key, relative in keys:
            try:
                texts[key] = self._file.read_prompt(root, relative)
            except PromptUnreadable as error:
                problems.append(Problem(key, error.message))
        if problems:
            raise ProfileInvalid(tuple(problems))
        return texts

    def explain(self, key: str | None) -> tuple[Key, ...]:
        if key is None:
            return KEYS
        found = keys_named(KEYS, key)
        if not found:
            raise UnknownKey(key)
        return found

    def new(self, path: Path) -> Path:
        self._file.create(path, starter_text())
        return path
```

`read_profile` raises its `ProfileInvalid` before `_prompt_texts` runs, so a form problem reads no prompt. With no
prompt, `texts` is `{}`, `with_prompt_texts` returns every flow as given, and the `Profile` equals `read_profile`'s.

- [ ] **Step 17: Run the module's tests to see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/modules/profile/`
Expected: all pass.

#### Part E: the acceptance tests

- [ ] **Step 18: See the old pin turn red**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/acceptance/test_profile.py`
Expected: exactly one failure, `test_profile[two flows are printed under the workflow table]` (exit code 1: its prompt
file is never written, so it now names no file). Any other failure is a defect: stop and say so.

- [ ] **Step 19: Turn the pin and add the new row**

In `tests/acceptance/test_profile.py`, in the parameter table of `test_profile`, replace this row:

```python
    pytest.param(FLOWS, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"workflow": {
                     "quick": {"remove": ["spec", "validate_spec", "plan", "validate_plan"]},
                     "task": {"verify": False, "step": {"changelog": {
                         "after": "review", "prompt": ".unlit/prompts/changelog.md", "blocks": False}}}}}}},
                 id="two flows are printed under the workflow table"),
```

with:

```python
    pytest.param(FLOWS, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.task.step.changelog.prompt",
                      "message": "names no file: .unlit/prompts/changelog.md"}]}},
                 id="a missing prompt names no file"),
```

and add this test directly after `test_profile`:

```python
def test_two_flows_are_printed_with_the_prompt_hash(client, tmp_path: Path):
    (tmp_path / "unlit.toml").write_text(FLOWS, encoding="utf-8")
    (tmp_path / ".unlit" / "prompts").mkdir(parents=True)
    (tmp_path / ".unlit" / "prompts" / "changelog.md").write_bytes(b"Add a line to CHANGELOG.md.\n")
    result = client(["profile", "check", str(tmp_path / "unlit.toml")])
    assert (result.exit_code, json.loads(result.stdout)["data"]["profile"]["workflow"]) == (0, {
        "quick": {"remove": ["spec", "validate_spec", "plan", "validate_plan"]},
        "task": {"verify": False, "step": {"changelog": {
            "after": "review",
            "prompt": {
                "path": ".unlit/prompts/changelog.md",
                "sha256": "dbe9232747f587ca5c4bcb10196d11307b00b8bc7982832a12144bdab570c1cc",
                "bytes": 28,
            },
            "blocks": False,
        }}},
    })
```

(`dbe92…` is `hashlib.sha256(b"Add a line to CHANGELOG.md.\n").hexdigest()`; 28 its length.)

- [ ] **Step 20: Run the acceptance tests to see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && timeout 300 uv run pytest -q tests/acceptance/test_profile.py`
Expected: all pass.

#### Part F: the gates and the commit

- [ ] **Step 21: Run the three gates**

Run:

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all three green. If `ruff` reports a line over the limit, wrap it; if `xarch` reports a violation, follow its
`fix:` and `hint:` lines (never loosen the profile). Any red test outside the files this task changed is a defect:
stop and say so.

- [ ] **Step 22: Commit**

The `Plan-Hash` value is the trailer of the run's docs commit of this plan; read it with:

```bash
git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/07-2-5-profile-the-9be2e6b4.md
```

Then:

```bash
git add unlit/modules/profile/domain/settings.py unlit/modules/profile/domain/errors.py \
  unlit/modules/profile/application/ports/profile_file.py unlit/modules/profile/adapters/toml_profile_file.py \
  unlit/modules/profile/application/logic/prompt_paths.py unlit/modules/profile/domain/published.py \
  unlit/modules/profile/application/services/profile_service.py tests/fakes/fake_profile_file.py \
  tests/modules/profile/application/helpers.py tests/modules/profile/adapters/test_toml_profile_file.py \
  tests/modules/profile/application/logic/test_prompt_paths.py tests/modules/profile/domain/test_published.py \
  tests/modules/profile/application/test_check.py tests/acceptance/test_profile.py
git commit -m "profile: the prompt files" \
  -m "The acceptance row 'two flows are printed under the workflow table' turned: its prompt file was never written, so it now names no file; it is the row 'a missing prompt names no file', and the printed prompt hash moved to test_two_flows_are_printed_with_the_prompt_hash." \
  -m "Plan-Hash: <the value read above>"
```

The report says the same about the turned pin.

---

## Self-review against the spec

1. **Spec coverage.** 3.1 `PROMPT_BYTES`, `PromptUnreadable`: Step 3. 3.2 the port and the five rows, in order, with
   the `OSError` choice and the never-read outside file: Steps 1-4. 3.3 the service, problems in `prompt_keys` order,
   form problems first, no prompt read without a prompt: Steps 14-17. 3.4 `with_prompt_texts`, identity and no
   mutation: Steps 5-8. 3.5 `as_document`, both docstrings, `hashlib`: Steps 9-12. 3.6 the fake and the helper:
   Step 13. 3.7 nothing else changes: Global Constraints and Step 21. 4 the envelope and exit code: Steps 19-20
   (`unlit run` uses the same service; unchanged). 5.1 every named test is written, with the same names; 5.2 the pin
   turned: Steps 18-19. 7 the order and the commit: Parts A-F, Step 22.
2. **Placeholders.** None; the only `<...>` is the `Plan-Hash` value, read by the command in Step 22.
3. **Type consistency.** `read_prompt(root: Path, relative: str) -> str` in the port, adapter and fake;
   `PromptUnreadable.message`; `with_prompt_texts(flows, texts)` called with `profile.flows` and `dict[str, str]`;
   `wired`/`controller` signatures match their uses in `test_check.py`.
4. **Review Focus.** Each of the five lines names the step whose test pins it.
<!-- task-pipeline: validated -->
