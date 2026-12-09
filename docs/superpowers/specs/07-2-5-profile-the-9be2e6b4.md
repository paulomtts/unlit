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
