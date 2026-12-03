# Card 03.4.1.4 — workflow: docs_commit, the plan hash, the trailer and the commit

Card `3429c885`, story S1 of milestone 4. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below **M4**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below **P3**), sections 5 to 7. The previous cards of the
story, `175188b8` (`03-4-1-2-workflow-175188b8.md`, below **C2**) and `217474fe` (`03-4-1-3-workflow-the-217474fe.md`,
below **C3**), brought `GitPort`, `GitCli`, `FakeGitPort`, the git tier and the shape of the seam maps; they are the
model. The next card, `9f7e3355` (03.4.1.5), brings the backfill and the stale-branch retirement of the same step.

## 1. What this card delivers

The first and last parts of `am`'s `src/agent_manager/steps/docs_commit.py` at `74cc2a0`: `_HASH_LENGTH`, `plan_hash`
(l. 34-49), `SUBJECT_TEMPLATE`, `TRAILER_PREFIX`, `_TRAILER_LINE`, `_PARAGRAPH_BREAK`, `with_trailer` (l. 52-88),
`UntaggedDocumentsError`, `PartlyIgnoredDocumentsError` (l. 91-121), `_branch_carries`, `_is_ignored` (l. 124-150), the
argument checks `_required_relative_path`, `_required_worktree`, `_required_title`, `_required_base_branch` (l.
153-210), `_inside`, `_document_paths` (l. 213-232), and `commit_documents` (l. 468-571) **without** its two calls
`_retire_stale_branch` (l. 518) and `_backfill` (l. 521), which are card 03.4.1.5's. It delivers:

- the pure rules in a new `application/logic/docs_commit.py`;
- the two errors in `domain/errors.py`;
- three questions added to the `Files` port (`real_path`, `is_file`, `read_bytes`), to `DiskFiles` and to `FakeFiles`;
- the sequence `DocsCommitService.commit_documents` in a new `application/services/docs_commit_service.py`;
- what each git command of the step does to a real repository, in the git tier;
- the map `docs/project/engine-test-map/test_docs_commit.md` for all 37 tests of `am`'s `tests/steps/test_docs_commit.py`
  (21 of this card's: 20 proved here and the symlinked worktree `left` with the tests that prove it in halves; 16
  `left` for card 03.4.1.5);
- the map `docs/project/engine-test-map/steps_seam_docs_commit.md` for all 60 `docs_commit` cases of
  `tests/scenario/recordings/seams/steps.json` (26 replayed here, 17 `left` as real repositories, 17 `left` for card
  03.4.1.5).

The behaviour is `am`'s. **No deviation is decided by this spec**; `docs/project/engine-deviations.md` is not edited
unless the implementer finds an obvious defect, which is then fixed and written up as CLAUDE.md says, naming the
recorded case it differs from. The commit that lands the maps says "no deviation" when there is none.

## 2. Inherited constraints

- Code comes over as it is; a move may reshape layout, never behaviour (card text; P3 §5, P3 §6).
- Pure rules go to `application/logic/` or `domain/`; anything touching git or files goes behind a port; the sequence is
  a service (M4 §3 l. 55-66). `uv run xarch where <path>` before every new file (every path of §3 was checked).
- A port method lands with its first user (M4 §3 l. 74-75): `DocsCommitService` is the user of the three new `Files`
  methods. `GitPort` is reused as it is.
- Git only through `GitPort`, files only through `Files` (card text; M4 §3 l. 60-64). The service never calls `Path`
  methods that touch the disk, `os.path.realpath` or `Path.resolve` (the profile forbids them in services).
- Tests in the tier their folder gives, in that tier's shape, no private names, nothing skipped or xfailed, no wall
  clock (M4 §6 l. 120-122, M4 §7 l. 128-131; P3 §7; `docs/project/testing.md`). The git tier may import only adapters
  and domain (C3 §3, "Why the stale base is not run on real git end to end").
- One map per `am` test file; one `steps_seam_docs_commit.md`; a case that cannot be driven the same way is listed, not
  forced (M4 §7 l. 133-136). When two cards share a map file, the first writes every row and marks the other's `left`
  with `card 03.4.x.y` (card text).
- The engine speaks as `unlit` (P3 §5). The step's visible texts are frozen as they are: the commit subject
  `docs: add spec and plan for {title}` and the trailer `Plan-Hash: ` (read by `application/logic/gates.py` and
  `application/logic/prompt.py:139`); none of the in-scope messages names `am`, `brd` or `AM_`, so nothing is renamed.
  The `ValueError` texts keep their prefix `docs_commit.commit_documents` verbatim (the recording asserts them).
- No `#` comments in `unlit/` or `tests/` (`am`'s comments at l. 515-517, 531, 550 become docstring contract or go);
  docstrings state the contract only. `tests/scenario/` and `/home/mtts/Code/agent-manager-pin` are read, never edited,
  never imported. Never loosen the profile, a guard, a gate or an existing test.
- Test ids of table rows carry no comma (the map meta-test splits a cell on commas).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone.

## 3. Placement

| What | Path | Part / tier |
|---|---|---|
| `plan_hash`, `SUBJECT_TEMPLATE`, `TRAILER_PREFIX`, `with_trailer`, the argument checks, `required_inside`, `missing_document`, `branch_carries` | `unlit/modules/workflow/application/logic/docs_commit.py` (new) | logic; unit test `tests/modules/workflow/application/logic/test_docs_commit.py` (`U`) |
| `UntaggedDocumentsError`, `PartlyIgnoredDocumentsError` | `unlit/modules/workflow/domain/errors.py` (add) | domain; unit test `tests/modules/workflow/domain/test_errors.py` (`E`, add) |
| `Files.real_path`, `Files.is_file`, `Files.read_bytes` | `unlit/modules/workflow/application/ports/files.py` (add) | ports; `tests/modules/workflow/application/ports/test_files.py` (`F`, add) |
| the same three on `FakeFiles` | `tests/fakes/fake_files.py` (add) | fake |
| the same three on `DiskFiles` | `unlit/modules/workflow/adapters/disk_files.py` (add) | adapter; unit test `tests/modules/workflow/adapters/test_disk_files.py` (`DF`, add) |
| `DocsCommitService` | `unlit/modules/workflow/application/services/docs_commit_service.py` (new) | services; integration test `tests/modules/workflow/application/services/test_docs_commit_service.py` (`S`) |
| shared constants and argv builders of `S` and `R` | `tests/modules/workflow/application/services/docs_commit_answers.py` (new) | integration support file |
| seam replay and its meta-test | `tests/modules/workflow/application/services/test_docs_commit_replay.py` (new, `R`) | integration |
| real-git commands of the step | `tests/git/modules/workflow/adapters/test_git_cli.py` (edit, `G`), `repos.py` (edit) | git tier |

### Why the step is proved in two halves

As C3 §3: `DocsCommitService` is a service and the git tier may not import services, so no tier runs it over `GitCli`.
`G` proves what each command the step issues does to a real repository; `S` proves the service issues the right commands,
with the right arguments, in the right order, for every state, over `FakeGitPort` and `FakeFiles`. Milestone 5's whole-run
replay runs the step on real git.

### Why `Files` grows

`am` hashes the plan's **bytes** (`Path.read_bytes`); `Files.read_text` decodes strict UTF-8 and would raise on a plan
that is not UTF-8, so `read_bytes` is added. `am` asks `Path.is_file()` of each document, so `is_file` is added. The
containment check needs each side's real path (symlinks followed, `..` undone), and the missing-document and outside
messages print that path, so `real_path` is added rather than reusing `same_place`, which answers only a bool. The
worktree check reuses `is_folder`.

## 4. Observable behaviour

### 4.1 The pure rules — `application/logic/docs_commit.py`

Every check's message starts `docs_commit.commit_documents`, verbatim as below; `{v!r}` is the repr of the value as the
caller gave it.

- `plan_hash(content: bytes) -> str`: the first 8 characters of `hashlib.sha256(content).hexdigest()`. Contract: always
  what `gates.is_plan_hash` accepts.
- `SUBJECT_TEMPLATE = "docs: add spec and plan for {title}"`; `TRAILER_PREFIX = "Plan-Hash: "` (the trailing space is
  part of it). Each has a docstring stating that contract.
- `with_trailer(message: str, digest: str) -> str`: `body = message.rstrip("\n")`; the paragraphs of `body` are split on
  `\n[ \t]*\n`; the trailer joins the last paragraph (separator `"\n"`) when there is more than one paragraph and every
  line of the last one matches `[A-Za-z0-9-]+: ` at its start; otherwise it starts a new paragraph (separator
  `"\n\n"`). Returns `f"{body}{separator}Plan-Hash: {digest}\n"`. Not used by the service in this card (the backfill of
  03.4.1.5 is its user); it lands here because the recording and `am`'s tests place it here. The `dead-code` guard
  fails only on an unnamed port or fake (`docs/project/testing.md` l. 398); a logic name only the tests use is listed
  as `weak` in `xarch check`'s enforcement section without failing, as `plan_check.has_validated_plan` already is.
- `required_relative_path(value: object, field: str) -> str`: not a `str` or `Path` → `ValueError(f"docs_commit.
  commit_documents needs a path string for {field}, got {value!r}")`; `text = str(value).strip()` empty →
  `"... needs a non-empty {field}, got {value!r}"`; `Path(text).is_absolute()` → `"... needs a worktree-relative
  {field}, but {text!r} is absolute; `git add --` would stage a file outside the run"`; else `text`.
- `required_worktree(value: object) -> str`: not a `str` or `Path` → `"... needs an absolute worktree path, got
  {value!r}"`; stripped text empty or not absolute → `not_a_worktree(value)` raised; else the stripped text.
  `not_a_worktree(value: object) -> ValueError` returns (does not raise) `ValueError("docs_commit.commit_documents needs
  an existing absolute worktree directory, got {value!r}")`, so the service raises the same error when the folder is
  missing.
- `required_title(card_details: object) -> str`: `getattr(card_details, "title", None)`; not a `str`, or blank once
  stripped → `"docs_commit.commit_documents needs card_details carrying a non-blank title for the commit subject, got
  {card_details!r}"`; else the title **as given, not stripped**. `None` and a mapping are refused (no `AttributeError`).
- `required_base_branch(value: object) -> str`: not a `str` or blank → `"... needs a non-empty base_branch, got
  {value!r}"`; else `value.strip()`.
- `required_inside(root: str, candidate: Path, real_root: Path, real_candidate: Path, field: str) -> Path`:
  `real_candidate` when it equals `real_root` or `real_root` is one of its parents; otherwise `ValueError(f"docs_commit.
  commit_documents refuses {field} {str(candidate)!r}: it resolves to {str(real_candidate)!r}, which is outside the
  worktree {root!r}")`. Pure: the real paths are the caller's.
- `missing_document(field: str, path: Path) -> ValueError`: returns `ValueError(f"docs_commit.commit_documents cannot
  find the {field} document at {str(path)!r}; the `{field.removesuffix('_path')}` phase was supposed to write it")`.
- `branch_carries(log: str, digest: str) -> bool`: whether some line of `log.splitlines()`, stripped, equals
  `f"Plan-Hash: {digest}"`. Whole-line equality, never a substring.

### 4.2 The errors — `domain/errors.py`

- `UntaggedDocumentsError(RuntimeError)`, constructed with keyword-only `plan_hash`, `spec_path`, `plan_path`, kept as
  attributes; `str()` is exactly `f"{spec_path} and {plan_path} have nothing to commit, but no commit on this branch
  carries the trailer Plan-Hash: {plan_hash}. The documents are tracked and untagged, so a resumed run would read them
  as debris. Commit them with the trailer, or remove them, by hand."`. Domain may not import logic, so the trailer prefix
  is written in the message literally.
- `PartlyIgnoredDocumentsError(RuntimeError)`, keyword-only `ignored`, `tracked`, kept as attributes; `str()` is exactly
  `f"git ignores {ignored} but not {tracked}. The spec and the plan are committed together or not at all: ignore both
  paths, or neither."`.

Docstrings: the first, the documents are committed but no commit on the branch carries this hash; the second, git
ignores one of the two documents and not the other.

### 4.3 `Files` grows — port, adapter, fake

Port contracts (docstrings):

- `real_path(path: Path) -> Path`: `path` made absolute, its symlinks followed and its `.` and `..` undone; a tail that
  does not exist is kept as written once its `..` are undone. Never raises for a missing path.
- `is_file(path: Path) -> bool`: whether a regular file exists at `path`, symlinks followed; a folder or a missing path
  is `False` and never raises.
- `read_bytes(path: Path) -> bytes`: the whole bytes of the regular file at `path`, symlinks followed, nothing decoded.
  `FileNotFoundError(2, "No such file or directory", str(path))` when no regular file is there (a folder included);
  any other `OSError` reading it as the file system gives it.

`DiskFiles`: `real_path` is `LocalFiles.real_path`; `is_file` is `path.is_file()`; `read_bytes` is `LocalFiles.read_bytes`,
its `None` turned into that `FileNotFoundError`.

`FakeFiles` (no symlinks, as its docstring already says): `real_path` → `Path(os.path.normpath(path))`, recording
`("real_path", str(path))` in `asked`; `is_file` → whether `Path(os.path.normpath(path))` is a key of `files`, recording
`("is_file", str(path))`; `read_bytes` → appends `path` to `read`, raises `refused[path]` when set, raises the
`FileNotFoundError` above when `path` is not a key of `files`, else the stored bytes, untouched (no newline rewriting).

### 4.4 `DocsCommitService.commit_documents` — `application/services/docs_commit_service.py`

`DocsCommitService(git: GitPort, files: Files)`; `commit_documents(card_details: object, spec_path: object, plan_path:
object, worktree: object, base_branch: object) -> dict[str, object]`. The parameter names are the binding table's names
and stay as they are. The sequence, `W` the checked worktree text, `S`/`P` the checked document texts:

1. Checks, in this order, each raising its `ValueError` of §4.1 before any git call and before any file is read:
   `W = required_worktree(worktree)`, then `files.is_folder(Path(W))` false raises `not_a_worktree(worktree)`;
   `S = required_relative_path(spec_path, "spec_path")`; `P = required_relative_path(plan_path, "plan_path")`;
   `title = required_title(card_details)`; `required_base_branch(base_branch)` (its value is unused in this card; the
   check stays so the step refuses what `am` refused).
2. `real_root = files.real_path(Path(W))`; for `spec_path` then `plan_path`: `candidate = Path(W) / S` (resp. `P`),
   `real = required_inside(W, candidate, real_root, files.real_path(candidate), field)`.
3. For `spec_path` then `plan_path`: `files.is_file(real)` false raises `missing_document(field, real)`.
4. `digest = plan_hash(files.read_bytes(real_plan))`; an `OSError` propagates.
5. `ignored(X)` runs `git.run(["-C", W, "check-ignore", "-q", "--", X])`: returns `True`; a `GitError` with `exit_code
   == 1` is `False`; any other `GitError` (another code, or `None` when git could not start) propagates. Asked for `S`,
   then `P`, both always asked. If they differ, raise `PartlyIgnoredDocumentsError(ignored=<the ignored one>,
   tracked=<the other>)`, with no further git call.
6. Both ignored: return `{"plan_hash": digest, "backfilled": [], "documents_committed": False}`; no `add`, no `commit`,
   no `log`.
7. `git.run(["-C", W, "add", "--", S, P])`; `staged = git.run(["-C", W, "diff", "--cached", "--name-only", "--", S,
   P])`.
8. `staged.strip() == ""`: `log` is `git.run(["-C", W, "log", "--format=%B"])`, or `""` when it raises `GitError` (an
   empty repository has no `HEAD`); `branch_carries(log, digest)` returns `{"plan_hash": digest, "backfilled": [],
   "documents_committed": True}`, else raises `UntaggedDocumentsError(plan_hash=digest, spec_path=S, plan_path=P)`.
9. Else `git.run(["-C", W, "commit", "-m", SUBJECT_TEMPLATE.format(title=title), "-m", f"Plan-Hash: {digest}", "--",
   S, P])` (a partial commit: anything else in the index stays staged) and return `{"plan_hash": digest, "backfilled":
   [], "documents_committed": True}`.

The result's keys are exactly those three, in that order; `backfilled` is always `[]` in this card, so the step's result
shape does not change when card 03.4.1.5 fills it. A `GitError` from `add`, `diff` or `commit` propagates as that
object. Git receives the stripped relative texts `S` and `P`, never the real paths. The step never runs `add -A`,
`add .`, `--all`, `--amend`, `reset`, `clean`, `push`, `rm`, `restore`, `rebase`, `filter-branch`, `cherry-pick` or
`checkout -f`.

Docstring (contract only): commits the spec and the plan, tagged with the plan's `Plan-Hash`; the three keys and their
meaning; documents git ignores are hashed but never added or committed; a check failure is a `ValueError` before any git
command; `PartlyIgnoredDocumentsError` before any write when git ignores exactly one; `UntaggedDocumentsError` when
tracked documents have nothing to commit and no commit on the branch carries the hash.

## 5. Tests

Whole messages, whole results and whole `FakeGitPort.calls` lists are asserted. Test ids below are the ones the maps cite.

### 5.1 Unit — `U` `tests/modules/workflow/application/logic/test_docs_commit.py` (new)

- `test_plan_hash_is_the_first_eight_hex_of_the_sha256` (am l. 24); `test_plan_hash_has_the_shape_the_reducer_accepts`
  (am l. 29, through `gates.is_plan_hash`); `test_plan_hash_changes_when_one_byte_of_the_plan_changes` (am l. 36);
  `test_plan_hash_of_bytes_that_are_not_utf8` (`b"\xff\xfe"` hashes like any bytes).
- `test_trailer_rule`, table, the six `am` ids `subject-only`, `subject-and-body`, `co-authored-block`,
  `extra-trailing-newlines`, `prose-with-a-colon`, `subject-that-looks-like-a-trailer` (am l. 81), plus
  `a-last-paragraph-with-one-prose-line-is-not-a-trailer-block`, `a-whitespace-only-line-splits-paragraphs`,
  `an-empty-message`.
- `test_a_bad_argument_is_refused`, table over the four `required_*` checks, whole messages: `None`, `""`, `"   "`, an
  `int`, an absolute `str` and an absolute `Path` for a document; `None`, `"relative/worktree"`, `""` and an `int` for the
  worktree; `None`, a namespace with title `"  "`, a namespace with no title, a `dict` with a `title` key, a non-`str`
  title for the card; `""`, `"   "`, `None` for the base branch.
- `test_a_good_argument_is_kept`, table: a padded relative path is stripped; a `Path` is accepted; a padded absolute
  worktree is stripped; a title keeps its padding; a padded base branch is stripped.
- `test_not_a_worktree_names_the_value`.
- `test_containment`, table: a candidate under the root → the real candidate; the root itself → kept; a sibling sharing
  a prefix (`/r/wt2` vs root `/r/wt`) → refused, whole message; a parent → refused.
- `test_missing_document_names_the_phase` (`spec_path` → `` `spec` phase``, `plan_path` → `` `plan` phase``).
- `test_whether_a_log_carries_the_trailer`, table: the exact line; a padded line; the hash as a substring of a longer
  line (`Plan-Hash: <h>0`, `x Plan-Hash: <h>`) → `False`; another hash → `False`; `""` → `False`.

### 5.2 Unit — `E` `tests/modules/workflow/domain/test_errors.py` (add)

`test_untagged_documents_carry_the_hash_and_both_paths` and `test_partly_ignored_documents_name_both_paths`: attributes
as given, whole `str()`, a `RuntimeError`.

### 5.3 Ports and adapter — `F` and `DF` (add)

`F`: `test_the_fake_reads_bytes_untouched` (`b"a\r\nb\xff"` back as it is); `test_the_fake_refuses_bytes` (missing and
folder → the `FileNotFoundError`, refused → that error); `test_the_fake_says_whether_a_path_is_a_file` (file, folder,
missing, a `..` spelling of a file); `test_the_fake_real_path_undoes_dots`; the existing
`test_the_fake_records_every_question` gains `is_file` and `real_path`.

`DF`: `test_bytes_are_read_as_they_are`; `test_reading_bytes_of_a_missing_path_or_a_folder_raises` (whole message);
`test_whether_a_path_is_a_file` (file, folder, missing, a symlink to a file → `True`, a dangling symlink → `False`);
`test_the_real_path_follows_a_symlink_and_undoes_dots` (a symlinked folder, a `..` hop, a missing tail kept).

### 5.4 Integration — `S` `tests/modules/workflow/application/services/test_docs_commit_service.py` (new)

`docs_commit_answers.py` holds `WT = "/abs/wt"`, `SPEC` and `PLAN` (the `am` relative paths), `TITLE`, the documents'
bodies, `files()` (a `FakeFiles` with the folder `WT` and both documents), and builders `ignore(path)`, `add()`,
`staged()`, `log()`, `commit(digest)` returning the exact argvs of §4.4, and `not_ignored(path)` returning
`GitError("no output", argv=..., exit_code=1)`.

`test_commit_documents`, one Given/When/Then table (given: files and git answers; when: arguments; then: the result or
the raised error **and** the whole `calls`):

1. `tracked documents are added and committed under the exact subject and trailer`: calls check-ignore `S`, check-ignore
   `P`, add, diff, commit; result `{plan_hash: <sha of the plan body>, backfilled: [], documents_committed: True}` (am l.
   267, 279, 289, 305);
2. `nothing staged and a branch commit carries the hash commits nothing`: diff `""`, log holds the trailer line; no
   commit (am l. 362);
3. `nothing staged and only another hash on the branch raises untagged`: whole message; no commit (am l. 393);
4. `the hash as part of a longer log line does not count`: `UntaggedDocumentsError`;
5. `a log that fails reads as no tagged commit`: log raises `GitError` exit 128 → `UntaggedDocumentsError`;
6. `both ignored are hashed and neither added nor committed`: both check-ignores return `""`; calls are exactly those
   two (am l. 840, 860, 891);
7. `only the spec ignored raises before any add`: `PartlyIgnoredDocumentsError(ignored=SPEC, tracked=PLAN)`, calls the
   two check-ignores (am l. 921 `spec`);
8. `only the plan ignored raises before any add`: the reverse (am l. 921 `plan`);
9. `a check-ignore failing otherwise propagates`: exit 128 on `S`, that very `GitError`, one call;
10. `git that cannot start propagates`: `exit_code=None` on `S`;
11. `a failing add propagates`: three calls, no diff;
12. `a failing commit propagates`;
13. `padded arguments reach git stripped`: worktree `" /abs/wt "`, spec and plan padded, base `" main "`: the argvs carry
    the stripped texts;
14. `path objects are accepted`: `Path` worktree, spec and plan;
15. `a padded title is kept in the subject`: title `"  Spaced  "` → subject `docs: add spec and plan for   Spaced  `;
16. `a plan that is not utf8 is hashed`: plan bytes `b"\xff\xfe plan"`;
17. `a worktree spelled with a dot-dot hop still works`: worktree `/abs/x/../wt`, the files under `/abs/wt` (the fake's
    `real_path`); git receives `-C /abs/x/../wt` as given.

`test_a_bad_argument_raises_value_error_before_any_git_runs`, table with the 15 `am` cases under ids
`absent plan`, `absent spec`, `empty spec`, `blank plan`, `none plan`, `absolute spec`, `absolute plan`, `relative
worktree`, `missing worktree`, `none card`, `blank title`, `spec escaping by dot-dot`, `empty base`, `blank base`, `none
base` (am l. 454) plus `outside through an existing file` (am l. 471: the escape target exists, the whole message names
both the given and the resolved path), `a worktree that is a file`, and `the worktree is checked first` (bad worktree and
bad spec: the worktree's message). Each asserts the whole message, `calls == []`, and that `files.read` is empty.

`test_a_plan_unreadable_raises_before_any_git_runs`: the plan in `refused` with a `PermissionError` → it propagates,
`calls == []`.

`test_a_plan_edited_between_runs_gets_its_own_commit` (am l. 375) and
`test_ignored_documents_track_a_plan_edited_between_runs` (am l. 904): one service, two calls, the plan rewritten in
`FakeFiles` between them; the second hash differs and, tracked, the second commit carries it; ignored, no add and no
commit either time.

`test_the_step_runs_no_forbidden_git_verb` (am l. 322, `documents_only`): over every row of `test_commit_documents`,
no argv holds the verbs and flags of §4.4, an `add` holds neither `.` nor `*`, and at least one row ran an `add` and a
`commit` (non-vacuity).

### 5.5 Git tier — `G` `tests/git/modules/workflow/adapters/` (edit)

`repos.py` gains `write_documents(root: Path) -> None` (the spec and the plan at `am`'s relative paths and bodies) and
`ignore_documents(root: Path, source: str) -> None` (`"gitignore"`: a committed `.gitignore` holding
`docs/superpowers/`; `"exclude"`: the same rule in the file `git rev-parse --git-path info/exclude` names, uncommitted).

`test_git_cli.py` gains `DOCS_COMMIT_COMMANDS` and `test_what_each_docs_commit_command_does_to_a_repository` in the
shape of the stale-base table (arrange, argv, failure, observe, holds), ids:

- `check-ignore of a document no rule ignores fails with exit 1` (no output);
- `check-ignore of a document gitignore ignores exits 0`; `check-ignore of a document info exclude ignores exits 0`;
- `check-ignore of a tracked document under an ignore rule fails with exit 1`;
- `check-ignore outside a repository fails with exit 128`;
- `add of the two documents stages exactly them` (the cached names are the two);
- `diff cached of committed documents prints nothing`;
- `commit with two messages and pathspecs commits only the documents` (README staged before: HEAD's message is
  `<subject>\n\nPlan-Hash: <h>\n`, HEAD's names are the two, README still staged, one more commit) (am l. 267, 305);
- `commit with pathspecs leaves an untracked and a modified file alone` (am l. 289);
- `log of a repository with no commit fails`;
- `log lists the trailer line of a commit`;
- `check-ignore in a linked task worktree follows the rule committed on main` (exit 0 ignored, exit 1 tracked) (am l. 949).

### 5.6 Seam replay — `R` `tests/modules/workflow/application/services/test_docs_commit_replay.py` (new)

`test_every_recorded_docs_commit_case_is_mapped`: the recording holds 60 `docs_commit` cases with unique ids, exactly the
union of five disjoint literal sets: `PURE` (the 3 `plan_hash` and 6 `trailer_rule_*` cases), `REFUSED` (the 15
`a_bad_argument_*_overrides0..14` and `a_document_path_resolving_outside_the_worktree_is_refused`), `RETURNED`
(`the_returned_hash_is_the_hash_of_the_plan_file_on_disk`), `REAL` (the 17 cases of this card left as real
repositories, §6.2) and `LATER` (the 17 cases of card 03.4.1.5, §6.2). Every `PURE` case calls only `plan_hash` or
`with_trailer`; every `REFUSED` case recorded `all_git_calls == []`.

`test_a_pure_case_answers_what_am_recorded`, parametrized over `PURE`: each call run on the logic function, `$bytes`
arguments encoded as UTF-8; the answers equal the recorded `returned`.

`test_a_refused_case_answers_what_am_recorded`, over `REFUSED`: `<case>` expanded to `/case`; a `repo` step makes its
folder in `FakeFiles`, a `write` step writes its text; `card_details` `{"$object": {...}}` becomes a
`types.SimpleNamespace` (its repr is the recorded `namespace(...)`); the service over `FakeGitPort()` with no answer.
Asserted: the answer equals the expanded recorded answer (type and whole message) and `calls == []`, as the recorded
`git_calls`.

`test_a_returned_case_answers_what_am_recorded`, over `RETURNED`: as above, git scripted with the two check-ignores
failing with exit 1, `add` `""`, the diff naming both documents, `commit` `""`; the answer equals the recorded
`{"backfilled": [], "documents_committed": true, "plan_hash": "28140e8b"}`.

## 6. The maps

Format as `docs/project/engine-test-map/README.md` and `test_stale_base.md`. Abbreviations: `U`, `E`, `F`, `DF`, `S`,
`R`, `G` as §3 and §5.

### 6.1 `test_docs_commit.md` (new; 37 rows)

`Source:` `am` at `74cc2a0`, `tests/steps/test_docs_commit.py`, testing `src/agent_manager/steps/docs_commit.py`.
Cards `3429c885` and `9f7e3355`.

`## Where each name went`: `_HASH_LENGTH`, `plan_hash`, `SUBJECT_TEMPLATE`, `TRAILER_PREFIX`, `_TRAILER_LINE`,
`_PARAGRAPH_BREAK`, `with_trailer` → `logic/docs_commit.py`; the two errors → `domain/errors.py`; `_branch_carries` →
`branch_carries` plus the service's `log`; `_is_ignored` → the service; `_required_*` → `required_*` plus the service's
`is_folder`; `_inside` → `required_inside` plus `Files.real_path`; `_document_paths` → the service; `commit_documents` →
`DocsCommitService(git, files).commit_documents`; `git_runner=`, `run_git` → the `GitPort` given to the service;
`_recorder`, `_exploding_runner` → `FakeGitPort.calls` and a `FakeGitPort` with no answer; `FakeCard` →
`types.SimpleNamespace`; `_git`, `repo`, `_write_documents`, `_ignore_documents` → `git`, `init_repo`,
`write_documents`, `ignore_documents` of `repos.py`; `_run`, `_commit_count`, `_message` → `S`'s table and `G`'s
observers; `_is_stamped` … `_backfill`, `_retire_stale_branch`, `OTHER_HASH`, `DRAFT_AUTHOR`, `_task_branch`,
`_commit_file`, `_rev`, `_range`, `_digest`, `_identity`, `_drafts_scenario` → card `9f7e3355` (03.4.1.5).

Rows: l. 24, 29, 36 `moved` to `U`; l. 81 `reshaped` (`U::test_trailer_rule` with its six ids); l. 267, 279, 289, 305,
362, 375, 393, 840, 860, 891, 904, 921, 949 `reshaped`, each naming its `S` row(s) and `G` row(s) of §5.4-§5.5; l. 322
`reshaped` naming `S::test_the_step_runs_no_forbidden_git_verb`, note "the `unstamped_drafts` parameter: card
`9f7e3355` (03.4.1.5)"; l. 454 `reshaped` (`S::test_a_bad_argument_raises_value_error_before_any_git_runs` with its 15
ids); l. 471 `reshaped` (`[outside through an existing file]`); l. 493 `left` naming `DF::test_the_real_path_follows_a_
symlink_and_undoes_dots` and `S::test_commit_documents[a worktree spelled with a dot-dot hop still works]`, "Finding
1"; l. 508, 558, 574, 588, 612, 637, 653, 673, 690, 714, 732, 743, 754, 768, 787, 873 `left`, "backfill and
stale-branch retirement: card `9f7e3355` (03.4.1.5)".

`## Findings`:

1. **The step is proved in two halves, never on real git end to end** (§3); the symlinked worktree is proved by `DF`
   (the real path follows the link) and `S` (the service decides containment on `real_path`). Milestone 5.
2. **`backfilled` is always `[]` and no stale branch is retired**: the backfill and the retirement, and the
   `preserved_ref` key, are not in this card. Closed by card `9f7e3355`.

`## Added`: the `U`, `E`, `F`, `DF` tests and `S` rows with no `am` test behind them (`U::test_plan_hash_of_bytes_that_
are_not_utf8`, the extra `test_trailer_rule` ids, `S` rows 4, 5, 9-17, `test_a_plan_unreadable_raises_before_any_git_runs`).

### 6.2 `steps_seam_docs_commit.md` (new; 60 rows)

Header as `steps_seam_stale_base.md`: `Source:` card `3429c885`; the 60 cases whose `call` is `docs_commit`; a pointer
to `test_docs_commit.md`; the meta-test `R::test_every_recorded_docs_commit_case_is_mapped` named.

Rows:

- the 9 `PURE` cases `replayed`, `R::test_a_pure_case_answers_what_am_recorded[<id>]`;
- the 16 `REFUSED` cases `replayed`, `R::test_a_refused_case_answers_what_am_recorded[<id>]`;
- `the_returned_hash_is_the_hash_of_the_plan_file_on_disk` `replayed`, `R::test_a_returned_case_answers_what_am_recorded[...]`;
- `left`, "real repositories (Finding 1)", each naming the `S` and `G` tests of its `am` test:
  `the_step_makes_one_commit_whose_subject_and_trailer_are_exact`, `only_the_two_declared_documents_are_committed`,
  `an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit`, `the_step_runs_no_forbidden_git_verb_documents_only`
  (its recorded calls also hold card 03.4.1.5's probes), `a_second_call_commits_nothing_and_returns_the_same_hash`,
  `a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash`,
  `documents_committed_without_a_trailer_raise_instead_of_lying`, `a_worktree_reached_through_a_symlink_still_works`,
  `ignored_documents_are_hashed_but_not_committed_gitignore`, `..._exclude`, `ignored_documents_run_no_add_and_no_commit`,
  `ignored_documents_with_no_tagged_commit_do_not_raise`, `ignored_documents_track_a_plan_edited_between_runs`,
  `only_one_ignored_document_raises_before_any_add_spec`, `..._plan`,
  `a_task_worktree_commits_the_documents_only_when_git_tracks_them_ignored`, `..._tracked` (17);
- `left`, "card `9f7e3355` (03.4.1.5)", no test named: `the_step_runs_no_forbidden_git_verb_unstamped_drafts`,
  `unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched`,
  `a_branch_with_nothing_unstamped_is_left_exactly_as_it_was`, `commits_below_the_first_unstamped_keep_their_shas`,
  `drafts_that_already_hold_the_documents_are_stamped_instead_of_raising`,
  `the_backfill_leaves_index_and_worktree_as_they_were`, `a_second_call_after_a_backfill_is_a_no_op`,
  `the_backfill_moves_the_ref_once_and_records_it_in_the_reflog`, `a_malformed_plan_hash_does_not_count_as_stamped`,
  `a_branch_moved_meanwhile_makes_the_update_ref_refuse`, `a_merge_commit_in_range_leaves_the_branch_untouched`,
  `a_root_commit_in_range_leaves_the_branch_untouched`, `an_unresolvable_base_leaves_the_branch_untouched`,
  `a_detached_head_leaves_the_branch_untouched`, `commits_reachable_from_origin_base_are_never_rewritten`,
  `a_signed_commit_is_rewritten_unsigned`, `ignored_documents_still_get_their_drafts_backfilled` (17).

`## Findings`: 1. **The real-repository cases are not replayed**: they build real repositories and record their final
state; each is proved in two halves. Milestone 5. 2. **The returned case is replayed without the backfill's probes**:
`am` ran them and found nothing to backfill, so the answer is the same. Closed by card `9f7e3355`.

### 6.3 Not edited

`README.md` (milestone 4's section is story S7's), `steps_seam_stale_base.md` and `test_stale_base.md` (their pointers to
`9f7e3355` stay), `docs/project/engine-deviations.md` (no deviation decided).

## 7. Out of scope

- `_is_stamped`, `_split_commit`, `_SIGNATURE_HEADERS`, `_rebuild_commit`, `_resolves`, `_preserved`, `_git_ok`,
  `_retire_stale_branch`, `_backfill` (`am` l. 233-465), the `preserved_ref` key, the 16 `am` tests and 17 cases above,
  and the 4 `stale_base` cases that call `commit_documents`: card `9f7e3355` (03.4.1.5).
- Any controller use case, contract command or `cli/` wiring of the step (M4 §3 l. 76-78); binding the step into the
  declared `TASK` workflow (story S5).
- Editing `tests/scenario/`, the pinned `am` checkout, the profile or a guard.

## 8. Review focus for the planner

Inputs the `am` tests do not exercise that are most likely to bite; each has its test above:

1. A plan whose bytes are not UTF-8 is hashed, not refused (`U::test_plan_hash_of_bytes_that_are_not_utf8`, `S` row 16):
   reading it as text would break the step on a valid plan.
2. `git check-ignore` failing for a reason other than "not ignored" (exit 128, or git missing) propagates instead of
   being read as "tracked" (`S` rows 9, 10).
3. A trailer present only as part of a longer line, or a `git log` that fails, never counts as tagged (`U` log table, `S`
   rows 4, 5).
4. Padded arguments: git receives the stripped texts and the subject keeps the title's padding (`S` rows 13, 15).
5. A plan that cannot be read stops the step before any git command (`S::test_a_plan_unreadable_raises_before_any_git_runs`).

## 9. Done when

- Every file of §3 exists where `xarch where` put it; the tests of §5 pass; the maps of §6 are written with every row.
- `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` are green (the three map meta-tests
  included).
