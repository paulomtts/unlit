# 03.4.1.4 workflow: docs_commit, the plan hash, the trailer and the commit — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring over the first and last parts of `am`'s `docs_commit` step: the plan hash, the trailer rule, the argument checks, the two errors, three new `Files` questions, and `DocsCommitService.commit_documents` (without the backfill and the stale-branch retirement), with every test of §5 and both maps of §6.

**Architecture:** Pure rules in a new `application/logic/docs_commit.py`; the two errors in `domain/errors.py`; `Files` (port, `DiskFiles`, `FakeFiles`) gains `real_path`, `is_file`, `read_bytes`; the sequence is a new service `DocsCommitService(git, files)` over `GitPort` and `Files`. The service is proved over `FakeGitPort` and `FakeFiles` (whole `calls` lists); the git tier proves what each git command of the step does to a real repository; a seam replay runs the recording's pure, refused and returned cases.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`; real `git` in the git tier only.

**Spec:** `docs/superpowers/specs/03-4-1-4-workflow-docs-3429c885.md` (copied in full below, under "The spec").

## Where this plan departs from the spec's letter, and why

1. **`DiskFiles.real_path` is `self._files.real_path(self._files.absolute(path))`, not a bare forward to
   `LocalFiles.real_path`.** A method of `adapters/` whose whole body passes its own arguments to one call on a
   collaborator is a `pass-through` finding, and `xarch check --strict` fails on it
   (`docs/project/testing.md` l. 399, l. 409). `Path.resolve` makes a path absolute against the current folder before it
   follows links, so making it absolute first changes nothing a caller sees; the port's contract names both steps.
   `is_file` (`path.is_file()`) and `read_bytes` (a `None` check) are not forwards.
2. **`G` splits the linked-worktree id in two rows**, `check-ignore in a linked task worktree follows the rule committed
   on main` (exit 0) and `check-ignore in a linked task worktree with no rule fails with exit 1`: one argv per row, and
   the table's shape gives one outcome per row.
3. **`G` gains `diff cached of staged documents names both`**: the service decides "something to commit" on that
   output, so its real shape (one name per line, sorted) is pinned too.
4. **`U::test_containment` gains a row `a root reached through a link keeps the real candidate`**: the root's given and
   real spellings differ, as on a symlinked worktree; the pure half of Finding 1.
5. **`R`'s returned-case replay scripts `FakeGitPort` from `docs_commit_answers.py`'s builders with the worktree
   `/case/repo`**; the builders take the worktree as a keyword so `S` and `R` share one spelling of each argv.

## Global Constraints

- Gates, all green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` excepted).
- Docstrings state the contract only: not history, implementation, or a comparison with `am`.
- `tests/scenario/` and `/home/mtts/Code/agent-manager-pin` are read, never edited, never imported.
- Never loosen the profile, a guard, a gate or an existing test; nothing skipped or xfailed; no wall clock, no sleeping.
- The step's visible texts are frozen: subject `docs: add spec and plan for {title}`, trailer `Plan-Hash: `, every `ValueError` text starting `docs_commit.commit_documents` verbatim. None names `am`, `brd` or `AM_`.
- Git only through `GitPort`, files only through `Files`; the service never calls `Path` methods that touch the disk, `os.path.realpath` or `Path.resolve`.
- The git tier imports only adapters, domain and its own `repos.py`.
- Test ids of table rows carry no comma.
- `uv run xarch where <path>` before every new file (every new path of this plan was checked).
- Line length 140 (`ruff.toml`).
- No deviation from `am` is decided here; an obvious defect found while implementing is fixed and gets a section in `docs/project/engine-deviations.md`, naming the recorded case it differs from.
- `pytest.raises(ValueError)` (and `OSError`) without `match=` fails `uv run ruff check` (`PT011`, `PT` is selected in `ruff.toml`): every `raises(ValueError)` of this plan passes `match=re.escape(<the whole message>)`, and the whole message is still asserted after it.
- Never run a process-killing command by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. A plan whose bytes are not UTF-8 is hashed, not refused — `U::test_plan_hash_of_bytes_that_are_not_utf8` (Task 1) and `S` row `a plan that is not utf8 is hashed` (Task 3).
2. `git check-ignore` failing for a reason other than "not ignored" (exit 128, or git that cannot start) propagates as that `GitError` instead of being read as "tracked" — `S` rows `a check-ignore failing otherwise propagates` and `git that cannot start propagates` (Task 3).
3. A trailer present only as part of a longer line, or a `git log` that fails, never counts as tagged — `U::test_whether_a_log_carries_the_trailer` (Task 1), `S` rows `the hash as part of a longer log line does not count` and `a log that fails reads as no tagged commit` (Task 3).
4. Padded arguments: git receives the stripped texts and the subject keeps the title's padding — `S` rows `padded arguments reach git stripped` and `a padded title is kept in the subject` (Task 3).
5. A plan that cannot be read stops the step before any git command — `S::test_a_plan_unreadable_raises_before_any_git_runs` (Task 3).

---

# The spec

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

---

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/workflow/domain/errors.py` (modify) | 1 | `UntaggedDocumentsError`, `PartlyIgnoredDocumentsError` |
| `tests/modules/workflow/domain/test_errors.py` (modify, `E`) | 1 | their attributes and whole `str()` |
| `unlit/modules/workflow/application/logic/docs_commit.py` (create) | 1 | `plan_hash`, `SUBJECT_TEMPLATE`, `TRAILER_PREFIX`, `with_trailer`, the `required_*` checks, `not_a_worktree`, `required_inside`, `missing_document`, `branch_carries` |
| `tests/modules/workflow/application/logic/test_docs_commit.py` (create, `U`) | 1 | the pure rules |
| `unlit/modules/workflow/application/ports/files.py` (modify) | 2 | `real_path`, `is_file`, `read_bytes` contracts |
| `tests/fakes/fake_files.py` (modify) | 2 | the three in memory |
| `unlit/modules/workflow/adapters/disk_files.py` (modify) | 2 | the three on disk |
| `tests/modules/workflow/application/ports/test_files.py` (modify, `F`) | 2 | the fake's answers |
| `tests/modules/workflow/adapters/test_disk_files.py` (modify, `DF`) | 2 | the adapter's answers |
| `unlit/modules/workflow/application/services/docs_commit_service.py` (create) | 3 | `DocsCommitService.commit_documents` |
| `tests/modules/workflow/application/services/docs_commit_answers.py` (create) | 3 | constants, `files()`, argv builders |
| `tests/modules/workflow/application/services/test_docs_commit_service.py` (create, `S`) | 3 | the service over fakes |
| `tests/git/modules/workflow/adapters/repos.py` (modify) | 4 | `SPEC`, `PLAN`, `write_documents`, `ignore_documents` |
| `tests/git/modules/workflow/adapters/test_git_cli.py` (modify, `G`) | 4 | `DOCS_COMMIT_COMMANDS` |
| `tests/modules/workflow/application/services/test_docs_commit_replay.py` (create, `R`) | 5 | the seam replay and its meta-test |
| `docs/project/engine-test-map/test_docs_commit.md` (create) | 5 | 37 rows |
| `docs/project/engine-test-map/steps_seam_docs_commit.md` (create) | 5 | 60 rows |

Not edited: `docs/project/engine-test-map/README.md`, `test_stale_base.md`, `steps_seam_stale_base.md`,
`docs/project/engine-deviations.md`.

---

### Task 1: the two errors and the pure rules

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (append two classes at the end)
- Modify: `tests/modules/workflow/domain/test_errors.py` (import block at l. 5-13; append two tests)
- Create: `unlit/modules/workflow/application/logic/docs_commit.py`
- Create: `tests/modules/workflow/application/logic/test_docs_commit.py`

**Interfaces:**
- Consumes: `unlit.modules.workflow.application.logic.gates.is_plan_hash(value: object) -> bool` (test only).
- Produces (domain): `UntaggedDocumentsError(*, plan_hash: str, spec_path: str, plan_path: str)`,
  `PartlyIgnoredDocumentsError(*, ignored: str, tracked: str)`, both `RuntimeError`, attributes as the keywords.
- Produces (logic, `unlit.modules.workflow.application.logic.docs_commit`):
  `plan_hash(content: bytes) -> str`; `SUBJECT_TEMPLATE: str`; `TRAILER_PREFIX: str`;
  `with_trailer(message: str, digest: str) -> str`; `required_relative_path(value: object, field: str) -> str`;
  `required_worktree(value: object) -> str`; `not_a_worktree(value: object) -> ValueError`;
  `required_title(card_details: object) -> str`; `required_base_branch(value: object) -> str`;
  `required_inside(root: str, candidate: Path, real_root: Path, real_candidate: Path, field: str) -> Path`;
  `missing_document(field: str, path: Path) -> ValueError`; `branch_carries(log: str, digest: str) -> bool`.

- [ ] **Step 1: Write the failing error tests**

In `tests/modules/workflow/domain/test_errors.py`, replace the import block

```python
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    GitError,
    LimitWaitInterrupted,
    RepositoryLockTimeoutError,
    RoleBundleError,
    WorkflowError,
)
```

with

```python
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    GitError,
    LimitWaitInterrupted,
    PartlyIgnoredDocumentsError,
    RepositoryLockTimeoutError,
    RoleBundleError,
    UntaggedDocumentsError,
    WorkflowError,
)
```

and append at the end of the file:

```python
SPEC_DOC = "docs/superpowers/specs/task-a.md"
PLAN_DOC = "docs/superpowers/plans/task-a.md"


def test_untagged_documents_carry_the_hash_and_both_paths():
    error = UntaggedDocumentsError(plan_hash="28140e8b", spec_path=SPEC_DOC, plan_path=PLAN_DOC)

    assert (error.plan_hash, error.spec_path, error.plan_path) == ("28140e8b", SPEC_DOC, PLAN_DOC)
    assert str(error) == (
        "docs/superpowers/specs/task-a.md and docs/superpowers/plans/task-a.md have nothing to commit, but no commit on "
        "this branch carries the trailer Plan-Hash: 28140e8b. The documents are tracked and untagged, so a resumed run "
        "would read them as debris. Commit them with the trailer, or remove them, by hand."
    )
    assert isinstance(error, RuntimeError)
    with pytest.raises(TypeError):
        UntaggedDocumentsError("28140e8b", SPEC_DOC, PLAN_DOC)


def test_partly_ignored_documents_name_both_paths():
    error = PartlyIgnoredDocumentsError(ignored=SPEC_DOC, tracked=PLAN_DOC)

    assert (error.ignored, error.tracked) == (SPEC_DOC, PLAN_DOC)
    assert str(error) == (
        "git ignores docs/superpowers/specs/task-a.md but not docs/superpowers/plans/task-a.md. The spec and the plan are "
        "committed together or not at all: ignore both paths, or neither."
    )
    assert isinstance(error, RuntimeError)
    with pytest.raises(TypeError):
        PartlyIgnoredDocumentsError(SPEC_DOC, PLAN_DOC)
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/domain/test_errors.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'PartlyIgnoredDocumentsError'`.

- [ ] **Step 3: Add the two errors**

Append to `unlit/modules/workflow/domain/errors.py`:

```python


class UntaggedDocumentsError(RuntimeError):
    """The spec and the plan are committed, but no commit on the branch carries this plan's hash.

    `plan_hash`, `spec_path` and `plan_path` are as given; `str()` names all three and says the documents must be committed
    with the trailer, or removed, by hand.
    """

    def __init__(self, *, plan_hash: str, spec_path: str, plan_path: str) -> None:
        self.plan_hash = plan_hash
        self.spec_path = spec_path
        self.plan_path = plan_path
        super().__init__(
            f"{spec_path} and {plan_path} have nothing to commit, but no commit on this branch carries the trailer "
            f"Plan-Hash: {plan_hash}. The documents are tracked and untagged, so a resumed run would read them as debris. "
            "Commit them with the trailer, or remove them, by hand."
        )


class PartlyIgnoredDocumentsError(RuntimeError):
    """Git ignores one of the two documents and not the other.

    `ignored` is the path git ignores, `tracked` the other; `str()` names both.
    """

    def __init__(self, *, ignored: str, tracked: str) -> None:
        self.ignored = ignored
        self.tracked = tracked
        super().__init__(
            f"git ignores {ignored} but not {tracked}. The spec and the plan are committed together or not at all: "
            "ignore both paths, or neither."
        )
```

- [ ] **Step 4: Run them to see them pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/domain/test_errors.py -q`
Expected: all pass.

- [ ] **Step 5: Write the failing unit tests of the pure rules**

Create `tests/modules/workflow/application/logic/test_docs_commit.py`:

```python
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from unlit.modules.workflow.application.logic.docs_commit import (
    SUBJECT_TEMPLATE,
    TRAILER_PREFIX,
    branch_carries,
    missing_document,
    not_a_worktree,
    plan_hash,
    required_base_branch,
    required_inside,
    required_relative_path,
    required_title,
    required_worktree,
    with_trailer,
)
from unlit.modules.workflow.application.logic.gates import is_plan_hash

DIGEST = "a1b2c3d4"
HASH = "28140e8b"
P = "docs_commit.commit_documents"
ROOT = "/r/wt"


def test_plan_hash_is_the_first_eight_hex_of_the_sha256():
    assert plan_hash(b"# plan\n\n<!-- task-pipeline: validated -->\n") == "9ac4d313"


def test_plan_hash_has_the_shape_the_reducer_accepts():
    digest = plan_hash(b"anything at all")

    assert digest == "25f4ec36"
    assert is_plan_hash(digest)


def test_plan_hash_changes_when_one_byte_of_the_plan_changes():
    assert (plan_hash(b"# plan\n\nbody\n"), plan_hash(b"# plan\n\nbody\n<!-- task-pipeline: validated -->\n")) == (
        "0e649680", "a26c1e12")
    assert (plan_hash(b"a"), plan_hash(b"b")) == ("ca978112", "3e23e816")


def test_plan_hash_of_bytes_that_are_not_utf8():
    assert plan_hash(b"\xff\xfe") == "b3d510ef"


def test_the_subject_and_the_trailer_are_frozen():
    assert SUBJECT_TEMPLATE.format(title="T") == "docs: add spec and plan for T"
    assert TRAILER_PREFIX == "Plan-Hash: "


@pytest.mark.parametrize("message, expected", [
    pytest.param("wip", "wip\n\nPlan-Hash: a1b2c3d4\n", id="subject-only"),
    pytest.param("subject\n\nbody line one\nbody line two\n",
                 "subject\n\nbody line one\nbody line two\n\nPlan-Hash: a1b2c3d4\n", id="subject-and-body"),
    pytest.param("subject\n\nbody\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n",
                 "subject\n\nbody\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nPlan-Hash: a1b2c3d4\n",
                 id="co-authored-block"),
    pytest.param("subject\n\nbody\n\n\n\n", "subject\n\nbody\n\nPlan-Hash: a1b2c3d4\n", id="extra-trailing-newlines"),
    pytest.param("subject\n\nNote this: the colon is mid-line prose\n",
                 "subject\n\nNote this: the colon is mid-line prose\n\nPlan-Hash: a1b2c3d4\n", id="prose-with-a-colon"),
    pytest.param("fix: the thing", "fix: the thing\n\nPlan-Hash: a1b2c3d4\n", id="subject-that-looks-like-a-trailer"),
    pytest.param("subject\n\nCo-Authored-By: X <x@y>\njust prose\n",
                 "subject\n\nCo-Authored-By: X <x@y>\njust prose\n\nPlan-Hash: a1b2c3d4\n",
                 id="a-last-paragraph-with-one-prose-line-is-not-a-trailer-block"),
    pytest.param("subject\n \t\nSigned-off-by: A <a@b>", "subject\n \t\nSigned-off-by: A <a@b>\nPlan-Hash: a1b2c3d4\n",
                 id="a-whitespace-only-line-splits-paragraphs"),
    pytest.param("", "\n\nPlan-Hash: a1b2c3d4\n", id="an-empty-message"),
])
def test_trailer_rule(message, expected):
    assert with_trailer(message, DIGEST) == expected


@pytest.mark.parametrize("check, message", [
    pytest.param(lambda: required_relative_path(None, "spec_path"), f"{P} needs a path string for spec_path, got None",
                 id="a none document"),
    pytest.param(lambda: required_relative_path("", "spec_path"), f"{P} needs a non-empty spec_path, got ''",
                 id="an empty document"),
    pytest.param(lambda: required_relative_path("   ", "plan_path"), f"{P} needs a non-empty plan_path, got '   '",
                 id="a blank document"),
    pytest.param(lambda: required_relative_path(7, "spec_path"), f"{P} needs a path string for spec_path, got 7",
                 id="an int document"),
    pytest.param(lambda: required_relative_path("/etc/passwd", "spec_path"),
                 f"{P} needs a worktree-relative spec_path, but '/etc/passwd' is absolute; `git add --` would stage a file "
                 "outside the run", id="an absolute document string"),
    pytest.param(lambda: required_relative_path(Path("/tmp/absolute-plan.md"), "plan_path"),
                 f"{P} needs a worktree-relative plan_path, but '/tmp/absolute-plan.md' is absolute; `git add --` would "
                 "stage a file outside the run", id="an absolute document path"),
    pytest.param(lambda: required_worktree(None), f"{P} needs an absolute worktree path, got None", id="a none worktree"),
    pytest.param(lambda: required_worktree("relative/worktree"),
                 f"{P} needs an existing absolute worktree directory, got 'relative/worktree'", id="a relative worktree"),
    pytest.param(lambda: required_worktree(""), f"{P} needs an existing absolute worktree directory, got ''",
                 id="an empty worktree"),
    pytest.param(lambda: required_worktree(5), f"{P} needs an absolute worktree path, got 5", id="an int worktree"),
    pytest.param(lambda: required_title(None),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got None", id="a none card"),
    pytest.param(lambda: required_title(SimpleNamespace(title="  ")),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got namespace(title='  ')",
                 id="a blank title"),
    pytest.param(lambda: required_title(SimpleNamespace()),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got namespace()",
                 id="a card with no title"),
    pytest.param(lambda: required_title({"title": "x"}),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got {{'title': 'x'}}",
                 id="a mapping with a title key"),
    pytest.param(lambda: required_title(SimpleNamespace(title=3)),
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got namespace(title=3)",
                 id="a title that is not a string"),
    pytest.param(lambda: required_base_branch(""), f"{P} needs a non-empty base_branch, got ''", id="an empty base"),
    pytest.param(lambda: required_base_branch("   "), f"{P} needs a non-empty base_branch, got '   '", id="a blank base"),
    pytest.param(lambda: required_base_branch(None), f"{P} needs a non-empty base_branch, got None", id="a none base"),
])
def test_a_bad_argument_is_refused(check, message):
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        check()

    assert (type(raised.value), str(raised.value)) == (ValueError, message)


@pytest.mark.parametrize("check, kept", [
    pytest.param(lambda: required_relative_path("  docs/a.md \n", "spec_path"), "docs/a.md", id="a padded document is stripped"),
    pytest.param(lambda: required_relative_path(Path("docs/a.md"), "plan_path"), "docs/a.md", id="a document path is accepted"),
    pytest.param(lambda: required_worktree("  /abs/wt "), "/abs/wt", id="a padded worktree is stripped"),
    pytest.param(lambda: required_worktree(Path("/abs/wt")), "/abs/wt", id="a worktree path is accepted"),
    pytest.param(lambda: required_title(SimpleNamespace(title="  Spaced  ")), "  Spaced  ", id="a title keeps its padding"),
    pytest.param(lambda: required_base_branch(" main "), "main", id="a padded base is stripped"),
])
def test_a_good_argument_is_kept(check, kept):
    assert check() == kept


def test_not_a_worktree_names_the_value():
    error = not_a_worktree("/gone")

    assert (type(error), str(error)) == (ValueError, f"{P} needs an existing absolute worktree directory, got '/gone'")


@pytest.mark.parametrize("root, candidate, real_root, real_candidate, kept", [
    pytest.param(ROOT, Path("/r/wt/a.md"), Path(ROOT), Path("/r/wt/a.md"), Path("/r/wt/a.md"), id="a candidate under the root"),
    pytest.param(ROOT, Path(ROOT), Path(ROOT), Path(ROOT), Path(ROOT), id="the root itself"),
    pytest.param("/link/wt", Path("/link/wt/a.md"), Path("/real/wt"), Path("/real/wt/a.md"), Path("/real/wt/a.md"),
                 id="a root reached through a link keeps the real candidate"),
    pytest.param(ROOT, Path("/r/wt/../wt2/a.md"), Path(ROOT), Path("/r/wt2/a.md"),
                 f"{P} refuses spec_path '/r/wt/../wt2/a.md': it resolves to '/r/wt2/a.md', which is outside the worktree "
                 "'/r/wt'", id="a sibling sharing a prefix is refused"),
    pytest.param(ROOT, Path("/r/wt/.."), Path(ROOT), Path("/r"),
                 f"{P} refuses spec_path '/r/wt/..': it resolves to '/r', which is outside the worktree '/r/wt'",
                 id="a parent is refused"),
])
def test_containment(root, candidate, real_root, real_candidate, kept):
    if isinstance(kept, Path):
        assert required_inside(root, candidate, real_root, real_candidate, "spec_path") == kept
        return
    with pytest.raises(ValueError, match=re.escape(kept)) as raised:
        required_inside(root, candidate, real_root, real_candidate, "spec_path")
    assert str(raised.value) == kept


@pytest.mark.parametrize("field, message", [
    pytest.param("spec_path", f"{P} cannot find the spec_path document at '/r/wt/s.md'; the `spec` phase was supposed to "
                 "write it", id="the spec"),
    pytest.param("plan_path", f"{P} cannot find the plan_path document at '/r/wt/s.md'; the `plan` phase was supposed to "
                 "write it", id="the plan"),
])
def test_missing_document_names_the_phase(field, message):
    error = missing_document(field, Path("/r/wt/s.md"))

    assert (type(error), str(error)) == (ValueError, message)


@pytest.mark.parametrize("log, carries", [
    pytest.param(f"subject\n\nPlan-Hash: {HASH}\n", True, id="the exact line"),
    pytest.param(f"subject\n\n  Plan-Hash: {HASH}  \n", True, id="a padded line"),
    pytest.param(f"subject\n\nPlan-Hash: {HASH}0\n", False, id="the hash with a character after it"),
    pytest.param(f"subject\n\nx Plan-Hash: {HASH}\n", False, id="the trailer inside a longer line"),
    pytest.param("subject\n\nPlan-Hash: 0123abcd\n", False, id="another hash"),
    pytest.param("", False, id="an empty log"),
])
def test_whether_a_log_carries_the_trailer(log, carries):
    assert branch_carries(log, HASH) is carries
```

- [ ] **Step 6: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/logic/test_docs_commit.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.docs_commit'`.

- [ ] **Step 7: Write the pure rules**

Create `unlit/modules/workflow/application/logic/docs_commit.py`:

```python
import hashlib
import re
from pathlib import Path

_HASH_LENGTH = 8
"""How many hex characters of the SHA-256 a plan hash keeps."""

_TRAILER_LINE = re.compile(r"[A-Za-z0-9-]+: ")
"""A git trailer line's start: `Token: `."""

_PARAGRAPH_BREAK = re.compile(r"\n[ \t]*\n")
"""A blank or whitespace-only line between two paragraphs of a message."""

SUBJECT_TEMPLATE = "docs: add spec and plan for {title}"
"""The subject of the commit that adds the spec and the plan; `{title}` is the card's title as given."""

TRAILER_PREFIX = "Plan-Hash: "
"""The trailer that tags a commit with a plan, its trailing space included: a line `Plan-Hash: <hash>`."""


def plan_hash(content: bytes) -> str:
    """The first 8 lowercase hex characters of the SHA-256 of `content`; always a value `gates.is_plan_hash` accepts."""
    return hashlib.sha256(content).hexdigest()[:_HASH_LENGTH]


def with_trailer(message: str, digest: str) -> str:
    """`message` with `Plan-Hash: <digest>` appended as a git trailer, ended by one newline.

    Trailing newlines of `message` are dropped first. When the message has more than one paragraph and every line of
    its last paragraph starts `Token: `, the trailer joins that paragraph on the next line; otherwise it starts a new
    paragraph after a blank line."""
    body = message.rstrip("\n")
    paragraphs = _PARAGRAPH_BREAK.split(body)
    joins_block = len(paragraphs) > 1 and all(_TRAILER_LINE.match(line) for line in paragraphs[-1].split("\n"))
    separator = "\n" if joins_block else "\n\n"
    return f"{body}{separator}{TRAILER_PREFIX}{digest}\n"


def required_relative_path(value: object, field: str) -> str:
    """`value` as stripped text when it is a `str` or `Path` naming a non-empty relative path; otherwise a `ValueError`
    naming `field` and the value."""
    if not isinstance(value, (str, Path)):
        raise ValueError(f"docs_commit.commit_documents needs a path string for {field}, got {value!r}")
    text = str(value).strip()
    if text == "":
        raise ValueError(f"docs_commit.commit_documents needs a non-empty {field}, got {value!r}")
    if Path(text).is_absolute():
        raise ValueError(
            f"docs_commit.commit_documents needs a worktree-relative {field}, but {text!r} is absolute; "
            "`git add --` would stage a file outside the run"
        )
    return text


def not_a_worktree(value: object) -> ValueError:
    """The error that refuses `value` as the worktree: not an existing absolute directory."""
    return ValueError(f"docs_commit.commit_documents needs an existing absolute worktree directory, got {value!r}")


def required_worktree(value: object) -> str:
    """`value` as stripped text when it is a `str` or `Path` naming an absolute path; otherwise a `ValueError`. Whether
    the folder exists is the caller's question."""
    if not isinstance(value, (str, Path)):
        raise ValueError(f"docs_commit.commit_documents needs an absolute worktree path, got {value!r}")
    text = str(value).strip()
    if text == "" or not Path(text).is_absolute():
        raise not_a_worktree(value)
    return text


def required_title(card_details: object) -> str:
    """The `title` attribute of `card_details`, as given and not stripped, when it is a non-blank `str`; otherwise a
    `ValueError`. `None`, a mapping or an object with no `title` is refused, never an `AttributeError`."""
    title = getattr(card_details, "title", None)
    if not isinstance(title, str) or title.strip() == "":
        raise ValueError(
            "docs_commit.commit_documents needs card_details carrying a non-blank title for the commit subject, "
            f"got {card_details!r}"
        )
    return title


def required_base_branch(value: object) -> str:
    """`value` stripped when it is a non-blank `str`; otherwise a `ValueError`."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"docs_commit.commit_documents needs a non-empty base_branch, got {value!r}")
    return value.strip()


def required_inside(root: str, candidate: Path, real_root: Path, real_candidate: Path, field: str) -> Path:
    """`real_candidate` when it is `real_root` or lies under it; otherwise a `ValueError` naming `field`, `candidate`,
    `real_candidate` and `root`. The real paths are the caller's."""
    if real_root != real_candidate and real_root not in real_candidate.parents:
        raise ValueError(
            f"docs_commit.commit_documents refuses {field} {str(candidate)!r}: it resolves to {str(real_candidate)!r}, "
            f"which is outside the worktree {root!r}"
        )
    return real_candidate


def missing_document(field: str, path: Path) -> ValueError:
    """The error that says no document named by `field` is at `path`, and which phase should have written it."""
    return ValueError(
        f"docs_commit.commit_documents cannot find the {field} document at {str(path)!r}; "
        f"the `{field.removesuffix('_path')}` phase was supposed to write it"
    )


def branch_carries(log: str, digest: str) -> bool:
    """Whether some line of `log`, stripped, is exactly `Plan-Hash: <digest>`; a longer line holding it never counts."""
    wanted = f"{TRAILER_PREFIX}{digest}"
    return any(line.strip() == wanted for line in log.splitlines())
```

- [ ] **Step 8: Run the unit tests to see them pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/logic/test_docs_commit.py tests/modules/workflow/domain/test_errors.py -q`
Expected: all pass.

- [ ] **Step 9: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. (`with_trailer` is used only by tests in this card; the `dead-code` guard does not fail on a logic name only tests use, as `plan_check.has_validated_plan` already shows.)

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/workflow/domain/errors.py tests/modules/workflow/domain/test_errors.py \
  unlit/modules/workflow/application/logic/docs_commit.py tests/modules/workflow/application/logic/test_docs_commit.py
git commit -m "feat(workflow): the plan hash, the trailer rule, the docs_commit checks and their errors"
```

---

### Task 2: `Files` grows `real_path`, `is_file` and `read_bytes`

**Files:**
- Modify: `unlit/modules/workflow/application/ports/files.py` (append three methods to `Files`)
- Modify: `tests/fakes/fake_files.py` (class docstring; append three methods)
- Modify: `unlit/modules/workflow/adapters/disk_files.py` (append three methods)
- Modify: `tests/modules/workflow/application/ports/test_files.py` (replace `test_the_fake_records_every_question`; append four tests)
- Modify: `tests/modules/workflow/adapters/test_disk_files.py` (imports; append four tests)

**Interfaces:**
- Consumes: `LocalFiles.real_path(path: Path) -> Path`, `LocalFiles.absolute(path: Path) -> Path`,
  `LocalFiles.read_bytes(path: Path) -> bytes | None` (`unlit/infra/files.py`).
- Produces: on `Files`, `DiskFiles` and `FakeFiles`: `real_path(path: Path) -> Path`, `is_file(path: Path) -> bool`,
  `read_bytes(path: Path) -> bytes`. `FakeFiles.real_path` and `is_file` append `("real_path", str(path))` /
  `("is_file", str(path))` to `asked`; `FakeFiles.read_bytes` appends `path` to `read`.

- [ ] **Step 1: Write the failing fake tests**

In `tests/modules/workflow/application/ports/test_files.py`, replace

```python
def test_the_fake_records_every_question():
    fake = FakeFiles(folders=[PLANS])

    fake.is_folder(PLANS)
    fake.same_place(PLANS, PLAN)

    assert fake.asked == [("is_folder", "/repo/plans"), ("same_place", "/repo/plans", "/repo/plans/task-a32af745.md")]
```

with

```python
def test_the_fake_records_every_question():
    fake = FakeFiles(folders=[PLANS])

    fake.is_folder(PLANS)
    fake.same_place(PLANS, PLAN)
    fake.is_file(PLAN)
    fake.real_path(PLANS / ".." / "plans")

    assert fake.asked == [("is_folder", "/repo/plans"), ("same_place", "/repo/plans", "/repo/plans/task-a32af745.md"),
                          ("is_file", "/repo/plans/task-a32af745.md"), ("real_path", "/repo/plans/../plans")]


def test_the_fake_reads_bytes_untouched():
    fake = FakeFiles(files={PLAN: b"a\r\nb\xff"})
    port: Files = fake

    assert port.read_bytes(PLAN) == b"a\r\nb\xff"
    assert fake.read == [PLAN]


@pytest.mark.parametrize("given, error, message", [
    pytest.param(dict(folders=[PLANS]), FileNotFoundError, "[Errno 2] No such file or directory: '/repo/plans/task-a32af745.md'",
                 id="a missing file"),
    pytest.param(dict(folders=[PLAN]), FileNotFoundError, "[Errno 2] No such file or directory: '/repo/plans/task-a32af745.md'",
                 id="a folder"),
    pytest.param(dict(files={PLAN: "# plan"}, refused={PLAN: PermissionError(13, "EACCES: permission denied")}),
                 PermissionError, "[Errno 13] EACCES: permission denied", id="a refused file"),
])
def test_the_fake_refuses_bytes(given, error, message):
    port: Files = FakeFiles(**given)

    with pytest.raises(error) as raised:
        port.read_bytes(PLAN)

    assert (type(raised.value), str(raised.value)) == (error, message)


@pytest.mark.parametrize("given, path, answer", [
    pytest.param(dict(files={PLAN: "# plan"}), PLAN, True, id="a file is a file"),
    pytest.param(dict(folders=[PLAN]), PLAN, False, id="a folder is not a file"),
    pytest.param(dict(), PLAN, False, id="a missing path is not a file"),
    pytest.param(dict(files={PLAN: "# plan"}), PLANS / "x" / ".." / "task-a32af745.md", True,
                 id="a file spelled with a dot dot is a file"),
])
def test_the_fake_says_whether_a_path_is_a_file(given, path, answer):
    port: Files = FakeFiles(**given)
    assert port.is_file(path) is answer


@pytest.mark.parametrize("path, real", [
    pytest.param(Path("/repo/x/../plans/./a.md"), Path("/repo/plans/a.md"), id="dot and dot dot are undone"),
    pytest.param(Path("/repo/plans"), Path("/repo/plans"), id="a plain path is kept"),
])
def test_the_fake_real_path_undoes_dots(path, real):
    port: Files = FakeFiles()
    assert port.real_path(path) == real
```

- [ ] **Step 2: Write the failing adapter tests**

In `tests/modules/workflow/adapters/test_disk_files.py`, add `from pathlib import Path` as the first import line
(above `import pytest`, with one blank line between them: ruff's `I001` is a gate), and append at the end:

```python
def test_bytes_are_read_as_they_are(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_bytes(b"a\r\nb\xff")

    assert disk().read_bytes(plan) == b"a\r\nb\xff"


@pytest.mark.parametrize("make", [
    pytest.param(lambda path: None, id="a missing path"),
    pytest.param(lambda path: path.mkdir(), id="a folder"),
])
def test_reading_bytes_of_a_missing_path_or_a_folder_raises(tmp_path, make):
    path = tmp_path / "task-a32af745.md"
    make(path)

    with pytest.raises(FileNotFoundError) as raised:
        disk().read_bytes(path)

    assert str(raised.value) == f"[Errno 2] No such file or directory: '{path}'"


def a_file(path: Path) -> None:
    path.write_text("# plan\n", encoding="utf-8")


def a_folder(path: Path) -> None:
    path.mkdir()


def nothing(path: Path) -> None:
    return None


def a_link_to_a_file(path: Path) -> None:
    (path.parent / "target.md").write_text("# plan\n", encoding="utf-8")
    path.symlink_to(path.parent / "target.md")


def a_dangling_link(path: Path) -> None:
    path.symlink_to(path.parent / "gone.md")


@pytest.mark.parametrize("make, answer", [
    pytest.param(a_file, True, id="a file is a file"),
    pytest.param(a_folder, False, id="a folder is not a file"),
    pytest.param(nothing, False, id="a missing path is not a file"),
    pytest.param(a_link_to_a_file, True, id="a symlink to a file is a file"),
    pytest.param(a_dangling_link, False, id="a dangling symlink is not a file"),
])
def test_whether_a_path_is_a_file(tmp_path, make, answer):
    path = tmp_path / "task-a32af745.md"
    make(path)

    assert disk().is_file(path) is answer


@pytest.mark.parametrize("given, under_real_tmp", [
    pytest.param(lambda tmp: tmp / "link" / "wt", ("real", "wt"), id="a symlinked folder is followed"),
    pytest.param(lambda tmp: tmp / "real" / "x" / ".." / "wt", ("real", "wt"), id="a dot dot hop is undone"),
    pytest.param(lambda tmp: tmp / "real" / "gone" / "a" / ".." / "b", ("real", "gone", "b"), id="a missing tail is kept"),
])
def test_the_real_path_follows_a_symlink_and_undoes_dots(tmp_path, given, under_real_tmp):
    (tmp_path / "real" / "wt").mkdir(parents=True)
    (tmp_path / "link").symlink_to(tmp_path / "real")
    files = disk()

    assert files.real_path(given(tmp_path)) == files.real_path(tmp_path).joinpath(*under_real_tmp)
```

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/ports/test_files.py tests/modules/workflow/adapters/test_disk_files.py -q`
Expected: FAIL, `AttributeError: 'FakeFiles' object has no attribute 'is_file'` (and `read_bytes`, `real_path`), and
`AttributeError: 'DiskFiles' object has no attribute 'read_bytes'` (and `is_file`, `real_path`).

- [ ] **Step 4: Add the port's three contracts**

Append to the `Files` protocol in `unlit/modules/workflow/application/ports/files.py` (after `same_place`):

```python

    def real_path(self, path: Path) -> Path:
        """`path` made absolute, its symlinks followed and its `.` and `..` undone; a tail that does not exist is kept as
        written once its `..` are undone. Never raises for a missing path."""
        ...

    def is_file(self, path: Path) -> bool:
        """Whether a regular file exists at `path`, symlinks followed; a folder or a missing path is `False`, and it never
        raises."""
        ...

    def read_bytes(self, path: Path) -> bytes:
        """The whole bytes of the regular file at `path`, symlinks followed, nothing decoded.
        `FileNotFoundError(2, "No such file or directory", str(path))` when no regular file is there, a folder included;
        any other `OSError` reading it as the file system gives it."""
        ...
```

Also extend the class docstring's first line to name the new questions:

```python
class Files(Protocol):
    """Where the workflow's steps list folders, read and append files, and ask whether a path is a folder or a file,
    where it really is, and whether two paths name one place."""
```

- [ ] **Step 5: Add them to the fake**

In `tests/fakes/fake_files.py`, replace the class docstring with

```python
    """`Files` in memory. It has no symlinks: `same_place` compares the two paths with `os.path.normpath`, and
    `real_path` is `os.path.normpath` of the path. `asked` holds every `is_folder`, `is_file`, `real_path` and
    `same_place` question, in order; `read` every path `read_text` or `read_bytes` was given."""
```

and append to the class:

```python

    def real_path(self, path: Path) -> Path:
        self.asked.append(("real_path", str(path)))
        return Path(os.path.normpath(path))

    def is_file(self, path: Path) -> bool:
        self.asked.append(("is_file", str(path)))
        return Path(os.path.normpath(path)) in self.files

    def read_bytes(self, path: Path) -> bytes:
        self.read.append(path)
        if path in self.refused:
            raise self.refused[path]
        if path not in self.files:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return self.files[path]
```

- [ ] **Step 6: Add them to the adapter**

Append to `DiskFiles` in `unlit/modules/workflow/adapters/disk_files.py`:

```python

    def real_path(self, path: Path) -> Path:
        """`path` made absolute against the current folder, then its symlinks followed and its `..` undone; a missing
        tail is kept."""
        return self._files.real_path(self._files.absolute(path))

    def is_file(self, path: Path) -> bool:
        """Whether `path` is a regular file, symlinks followed; `False` for a folder, a missing path or a dangling link."""
        return path.is_file()

    def read_bytes(self, path: Path) -> bytes:
        """The file's bytes; `FileNotFoundError(2, "No such file or directory", str(path))` when no regular file is
        there, and any other `OSError` reading it as it is."""
        data = self._files.read_bytes(path)
        if data is None:
            raise FileNotFoundError(2, "No such file or directory", str(path))
        return data
```

(Do not write `real_path` as `return self._files.real_path(path)`: that is a `pass-through`, which fails
`xarch check --strict`. See "Where this plan departs", item 1.)

- [ ] **Step 7: Run the tests to see them pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/ports/test_files.py tests/modules/workflow/adapters/test_disk_files.py -q`
Expected: all pass.

- [ ] **Step 8: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; the `enforcement` section lists no `pass-through` and no `weak` fake.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/application/ports/files.py tests/fakes/fake_files.py \
  unlit/modules/workflow/adapters/disk_files.py tests/modules/workflow/application/ports/test_files.py \
  tests/modules/workflow/adapters/test_disk_files.py
git commit -m "feat(workflow): Files answers a real path, whether a path is a file, and a file's bytes"
```

---

### Task 3: `DocsCommitService.commit_documents`

**Files:**
- Create: `tests/modules/workflow/application/services/docs_commit_answers.py`
- Create: `tests/modules/workflow/application/services/test_docs_commit_service.py`
- Create: `unlit/modules/workflow/application/services/docs_commit_service.py`

**Interfaces:**
- Consumes: everything Task 1 produces; `Files.is_folder`, `Files.real_path`, `Files.is_file`, `Files.read_bytes`
  (Task 2); `GitPort.run(argv: Sequence[str]) -> str`; `FakeGitPort(answers)` with `.calls: list[list[str]]`;
  `FakeFiles(files=..., folders=..., refused=...)` with `.read`, `.write(path, data)`.
- Produces: `DocsCommitService(git: GitPort, files: Files)` with
  `commit_documents(card_details: object, spec_path: object, plan_path: object, worktree: object, base_branch: object)
  -> dict[str, object]` returning exactly `{"plan_hash": str, "backfilled": [], "documents_committed": bool}`.
- Produces (test support, `tests.modules.workflow.application.services.docs_commit_answers`): `WT`, `SPEC`, `PLAN`,
  `TITLE`, `SUBJECT`, `SPEC_BODY`, `PLAN_BODY`, `DIGEST`, `STAGED_BOTH`, `files(plan=PLAN_BODY, worktree=WT)`,
  `ignore(path, worktree=WT)`, `not_ignored(path, worktree=WT)`, `tracked(worktree=WT)`, `add(worktree=WT)`,
  `staged(worktree=WT)`, `log(worktree=WT)`, `commit(digest=DIGEST, subject=SUBJECT, worktree=WT)`. Task 5 uses them.

- [ ] **Step 1: Write the answers module**

Create `tests/modules/workflow/application/services/docs_commit_answers.py`:

```python
"""What `DocsCommitService.commit_documents` is given and what git answers it, as `FakeGitPort` scripts: the usual
arguments, the documents' bodies and their hash, a `FakeFiles` holding them, and the argv of each command the step runs.
Every builder takes the worktree as `worktree`, `/abs/wt` unless given."""

from pathlib import Path

from tests.fakes.fake_files import FakeFiles
from unlit.modules.workflow.domain.errors import GitError

WT = "/abs/wt"
SPEC = "docs/superpowers/specs/task-commit-the-spec-and-ba15da20.md"
PLAN = "docs/superpowers/plans/task-commit-the-spec-and-ba15da20.md"
TITLE = "Commit the spec and plan with the Plan-Hash trailer"
SUBJECT = f"docs: add spec and plan for {TITLE}"
SPEC_BODY = "# spec\n\nthe design.\n"
PLAN_BODY = "# plan\n\nthe steps.\n<!-- task-pipeline: validated -->\n"
DIGEST = "28140e8b"
STAGED_BOTH = f"{PLAN}\n{SPEC}\n"


def files(plan: bytes | str = PLAN_BODY, worktree: str = WT) -> FakeFiles:
    """A `FakeFiles` with the folder `worktree`, the spec and the plan (`plan` its body) under it."""
    root = Path(worktree)
    return FakeFiles(files={root / SPEC: SPEC_BODY, root / PLAN: plan}, folders=[root])


def ignore(path: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether git ignores `path`."""
    return ("-C", worktree, "check-ignore", "-q", "--", path)


def not_ignored(path: str, worktree: str = WT) -> GitError:
    """What git raises when it does not ignore `path`: exit 1, no output."""
    return GitError("no output", argv=list(ignore(path, worktree)), exit_code=1)


def tracked(worktree: str = WT) -> dict[tuple[str, ...], GitError]:
    """The answers that say git ignores neither document."""
    return {ignore(SPEC, worktree): not_ignored(SPEC, worktree), ignore(PLAN, worktree): not_ignored(PLAN, worktree)}


def add(worktree: str = WT) -> tuple[str, ...]:
    """The argv that stages the two documents."""
    return ("-C", worktree, "add", "--", SPEC, PLAN)


def staged(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists which of the two documents the index changes."""
    return ("-C", worktree, "diff", "--cached", "--name-only", "--", SPEC, PLAN)


def log(worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints every message reachable from `HEAD`."""
    return ("-C", worktree, "log", "--format=%B")


def commit(digest: str = DIGEST, subject: str = SUBJECT, worktree: str = WT) -> tuple[str, ...]:
    """The argv that commits only the two documents under `subject` and the trailer of `digest`."""
    return ("-C", worktree, "commit", "-m", subject, "-m", f"Plan-Hash: {digest}", "--", SPEC, PLAN)
```

- [ ] **Step 2: Write the failing service tests**

Create `tests/modules/workflow/application/services/test_docs_commit_service.py`:

```python
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services.docs_commit_answers import (
    DIGEST,
    PLAN,
    SPEC,
    STAGED_BOTH,
    SUBJECT,
    TITLE,
    WT,
    add,
    commit,
    files,
    ignore,
    log,
    not_ignored,
    staged,
    tracked,
)
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.domain.errors import GitError, PartlyIgnoredDocumentsError, UntaggedDocumentsError

P = "docs_commit.commit_documents"
ARGS = dict(card_details=SimpleNamespace(title=TITLE), spec_path=SPEC, plan_path=PLAN, worktree=WT, base_branch="main")
COMMITTED = [ignore(SPEC), ignore(PLAN), add(), staged(), commit()]
CHECKED = [ignore(SPEC), ignore(PLAN), add(), staged(), log()]
IGNORED = {ignore(SPEC): "", ignore(PLAN): ""}
TRACKED_AND_STAGED = {**tracked(), add(): "", staged(): STAGED_BOTH, commit(): ""}
NOTHING_STAGED = {**tracked(), add(): "", staged(): ""}
RESULT = {"plan_hash": DIGEST, "backfilled": [], "documents_committed": True}
UNTAGGED = UntaggedDocumentsError(plan_hash=DIGEST, spec_path=SPEC, plan_path=PLAN)
EDITED_PLAN = "# plan\n\nrewritten.\n"
EDITED_DIGEST = "078495f9"
NOT_UTF8_DIGEST = "33145b47"
DOTTED = "/abs/x/../wt"
SPACED_SUBJECT = "docs: add spec and plan for   Spaced  "
CHECK_FAILED = GitError("fatal: not a git repository", argv=list(ignore(SPEC)), exit_code=128)
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(ignore(SPEC)), exit_code=None)
ADD_FAILED = GitError("fatal: Unable to create '/abs/wt/.git/index.lock': File exists.", argv=list(add()), exit_code=128)
COMMIT_FAILED = GitError("Author identity unknown", argv=list(commit()), exit_code=128)
LOG_FAILED = GitError("fatal: your current branch 'main' does not have any commits yet", argv=list(log()), exit_code=128)
FORBIDDEN = {"-A", "--all", "--amend", "reset", "clean", "push", "rm", "restore", "rebase", "filter-branch", "cherry-pick"}

ROWS = [
    pytest.param(dict(answers=TRACKED_AND_STAGED), RESULT, COMMITTED,
                 id="tracked documents are added and committed under the exact subject and trailer"),
    pytest.param(dict(answers={**NOTHING_STAGED, log(): f"{SUBJECT}\n\nPlan-Hash: {DIGEST}\n\nbase\n\n"}), RESULT, CHECKED,
                 id="nothing staged and a branch commit carries the hash commits nothing"),
    pytest.param(dict(answers={**NOTHING_STAGED, log(): "docs: by hand\n\nPlan-Hash: 0123abcd\n\n"}), UNTAGGED, CHECKED,
                 id="nothing staged and only another hash on the branch raises untagged"),
    pytest.param(dict(answers={**NOTHING_STAGED, log(): f"Plan-Hash: {DIGEST}0\nx Plan-Hash: {DIGEST}\n"}), UNTAGGED, CHECKED,
                 id="the hash as part of a longer log line does not count"),
    pytest.param(dict(answers={**NOTHING_STAGED, log(): LOG_FAILED}), UNTAGGED, CHECKED,
                 id="a log that fails reads as no tagged commit"),
    pytest.param(dict(answers=IGNORED), {"plan_hash": DIGEST, "backfilled": [], "documents_committed": False},
                 [ignore(SPEC), ignore(PLAN)], id="both ignored are hashed and neither added nor committed"),
    pytest.param(dict(answers={ignore(SPEC): "", ignore(PLAN): not_ignored(PLAN)}),
                 PartlyIgnoredDocumentsError(ignored=SPEC, tracked=PLAN), [ignore(SPEC), ignore(PLAN)],
                 id="only the spec ignored raises before any add"),
    pytest.param(dict(answers={ignore(SPEC): not_ignored(SPEC), ignore(PLAN): ""}),
                 PartlyIgnoredDocumentsError(ignored=PLAN, tracked=SPEC), [ignore(SPEC), ignore(PLAN)],
                 id="only the plan ignored raises before any add"),
    pytest.param(dict(answers={ignore(SPEC): CHECK_FAILED}), CHECK_FAILED, [ignore(SPEC)],
                 id="a check-ignore failing otherwise propagates"),
    pytest.param(dict(answers={ignore(SPEC): NO_GIT}), NO_GIT, [ignore(SPEC)], id="git that cannot start propagates"),
    pytest.param(dict(answers={**tracked(), add(): ADD_FAILED}), ADD_FAILED, [ignore(SPEC), ignore(PLAN), add()],
                 id="a failing add propagates"),
    pytest.param(dict(answers={**TRACKED_AND_STAGED, commit(): COMMIT_FAILED}), COMMIT_FAILED, COMMITTED,
                 id="a failing commit propagates"),
    pytest.param(dict(answers=TRACKED_AND_STAGED,
                      args=dict(worktree=f" {WT} ", spec_path=f"  {SPEC} ", plan_path=f" {PLAN}  ", base_branch=" main ")),
                 RESULT, COMMITTED, id="padded arguments reach git stripped"),
    pytest.param(dict(answers=TRACKED_AND_STAGED, args=dict(worktree=Path(WT), spec_path=Path(SPEC), plan_path=Path(PLAN))),
                 RESULT, COMMITTED, id="path objects are accepted"),
    pytest.param(dict(answers={**tracked(), add(): "", staged(): STAGED_BOTH, commit(subject=SPACED_SUBJECT): ""},
                      args=dict(card_details=SimpleNamespace(title="  Spaced  "))),
                 RESULT, [ignore(SPEC), ignore(PLAN), add(), staged(), commit(subject=SPACED_SUBJECT)],
                 id="a padded title is kept in the subject"),
    pytest.param(dict(answers={**tracked(), add(): "", staged(): STAGED_BOTH, commit(NOT_UTF8_DIGEST): ""},
                      files=dict(plan=b"\xff\xfe plan")),
                 {**RESULT, "plan_hash": NOT_UTF8_DIGEST}, [ignore(SPEC), ignore(PLAN), add(), staged(), commit(NOT_UTF8_DIGEST)],
                 id="a plan that is not utf8 is hashed"),
    pytest.param(dict(answers={**tracked(DOTTED), add(DOTTED): "", staged(DOTTED): STAGED_BOTH, commit(worktree=DOTTED): ""},
                      args=dict(worktree=DOTTED)),
                 RESULT, [ignore(SPEC, DOTTED), ignore(PLAN, DOTTED), add(DOTTED), staged(DOTTED), commit(worktree=DOTTED)],
                 id="a worktree spelled with a dot-dot hop still works"),
]


def committed(given: dict[str, object]) -> tuple[object, FakeGitPort]:
    git = FakeGitPort(given["answers"])
    fake = files(**given.get("files", {}))
    try:
        outcome: object = DocsCommitService(git, fake).commit_documents(**{**ARGS, **given.get("args", {})})
    except (RuntimeError, ValueError, OSError, LookupError) as error:
        outcome = error
    return outcome, git


def shape(error: BaseException) -> tuple[type, str, dict[str, object]]:
    return type(error), str(error), vars(error)


@pytest.mark.parametrize("given, then, calls", ROWS)
def test_commit_documents(given, then, calls):
    outcome, git = committed(given)

    assert git.calls == [list(argv) for argv in calls]
    if isinstance(then, GitError):
        assert outcome is then
    elif isinstance(then, Exception):
        assert isinstance(outcome, Exception) and shape(outcome) == shape(then)
    else:
        assert outcome == then
        assert list(outcome) == ["plan_hash", "backfilled", "documents_committed"]


@pytest.mark.parametrize("overrides, extra, message", [
    pytest.param(dict(plan_path="docs/superpowers/plans/absent.md"), {},
                 f"{P} cannot find the plan_path document at '/abs/wt/docs/superpowers/plans/absent.md'; the `plan` phase was "
                 "supposed to write it", id="absent plan"),
    pytest.param(dict(spec_path="docs/superpowers/specs/absent.md"), {},
                 f"{P} cannot find the spec_path document at '/abs/wt/docs/superpowers/specs/absent.md'; the `spec` phase was "
                 "supposed to write it", id="absent spec"),
    pytest.param(dict(spec_path=""), {}, f"{P} needs a non-empty spec_path, got ''", id="empty spec"),
    pytest.param(dict(plan_path="   "), {}, f"{P} needs a non-empty plan_path, got '   '", id="blank plan"),
    pytest.param(dict(plan_path=None), {}, f"{P} needs a path string for plan_path, got None", id="none plan"),
    pytest.param(dict(spec_path="/etc/passwd"), {},
                 f"{P} needs a worktree-relative spec_path, but '/etc/passwd' is absolute; `git add --` would stage a file "
                 "outside the run", id="absolute spec"),
    pytest.param(dict(plan_path="/tmp/absolute-plan.md"), {},
                 f"{P} needs a worktree-relative plan_path, but '/tmp/absolute-plan.md' is absolute; `git add --` would stage "
                 "a file outside the run", id="absolute plan"),
    pytest.param(dict(worktree="relative/worktree"), {},
                 f"{P} needs an existing absolute worktree directory, got 'relative/worktree'", id="relative worktree"),
    pytest.param(dict(worktree="/nonexistent/agent-manager-docs-commit"), {},
                 f"{P} needs an existing absolute worktree directory, got '/nonexistent/agent-manager-docs-commit'",
                 id="missing worktree"),
    pytest.param(dict(card_details=None), {},
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got None", id="none card"),
    pytest.param(dict(card_details=SimpleNamespace(title="  ")), {},
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got namespace(title='  ')",
                 id="blank title"),
    pytest.param(dict(spec_path="../escape.md"), {},
                 f"{P} refuses spec_path '/abs/wt/../escape.md': it resolves to '/abs/escape.md', which is outside the "
                 "worktree '/abs/wt'", id="spec escaping by dot-dot"),
    pytest.param(dict(base_branch=""), {}, f"{P} needs a non-empty base_branch, got ''", id="empty base"),
    pytest.param(dict(base_branch="   "), {}, f"{P} needs a non-empty base_branch, got '   '", id="blank base"),
    pytest.param(dict(base_branch=None), {}, f"{P} needs a non-empty base_branch, got None", id="none base"),
    pytest.param(dict(spec_path="../escape.md"), {Path("/abs/escape.md"): "# not in the worktree\n"},
                 f"{P} refuses spec_path '/abs/wt/../escape.md': it resolves to '/abs/escape.md', which is outside the "
                 "worktree '/abs/wt'", id="outside through an existing file"),
    pytest.param(dict(worktree=f"{WT}/{SPEC}"), {},
                 f"{P} needs an existing absolute worktree directory, got '/abs/wt/{SPEC}'", id="a worktree that is a file"),
    pytest.param(dict(worktree="relative/worktree", spec_path=""), {},
                 f"{P} needs an existing absolute worktree directory, got 'relative/worktree'", id="the worktree is checked first"),
])
def test_a_bad_argument_raises_value_error_before_any_git_runs(overrides, extra, message):
    fake = files()
    for path, body in extra.items():
        fake.write(path, body)
    git = FakeGitPort()

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        DocsCommitService(git, fake).commit_documents(**{**ARGS, **overrides})

    assert (type(raised.value), str(raised.value)) == (ValueError, message)
    assert git.calls == []
    assert fake.read == []


def test_a_plan_unreadable_raises_before_any_git_runs():
    denied = PermissionError(13, "Permission denied", f"{WT}/{PLAN}")
    fake = files()
    fake.refused[Path(WT) / PLAN] = denied
    git = FakeGitPort()

    with pytest.raises(PermissionError) as raised:
        DocsCommitService(git, fake).commit_documents(**ARGS)

    assert raised.value is denied
    assert git.calls == []


def test_a_plan_edited_between_runs_gets_its_own_commit():
    fake = files()
    git = FakeGitPort({**tracked(), add(): "", staged(): [STAGED_BOTH, f"{PLAN}\n"], commit(): "", commit(EDITED_DIGEST): ""})
    service = DocsCommitService(git, fake)

    first = service.commit_documents(**ARGS)
    fake.write(Path(WT) / PLAN, EDITED_PLAN)
    second = service.commit_documents(**ARGS)

    assert (first, second) == (RESULT, {**RESULT, "plan_hash": EDITED_DIGEST})
    assert git.calls == [list(argv) for argv in [*COMMITTED, ignore(SPEC), ignore(PLAN), add(), staged(), commit(EDITED_DIGEST)]]


def test_ignored_documents_track_a_plan_edited_between_runs():
    fake = files()
    git = FakeGitPort(IGNORED)
    service = DocsCommitService(git, fake)

    first = service.commit_documents(**ARGS)
    fake.write(Path(WT) / PLAN, EDITED_PLAN)
    second = service.commit_documents(**ARGS)

    assert (first, second) == ({"plan_hash": DIGEST, "backfilled": [], "documents_committed": False},
                               {"plan_hash": EDITED_DIGEST, "backfilled": [], "documents_committed": False})
    assert git.calls == [list(argv) for argv in [ignore(SPEC), ignore(PLAN), ignore(SPEC), ignore(PLAN)]]


def test_the_step_runs_no_forbidden_git_verb():
    seen = [committed(row.values[0])[1].calls for row in ROWS]
    every = [argv for calls in seen for argv in calls]

    for argv in every:
        assert not set(argv) & FORBIDDEN, argv
        if "add" in argv:
            assert "." not in argv and "*" not in " ".join(argv), argv
        if "checkout" in argv:
            assert "-f" not in argv, argv
    assert any("add" in argv for argv in every)
    assert any("commit" in argv for argv in every)
```

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_docs_commit_service.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.services.docs_commit_service'`.

- [ ] **Step 4: Write the service**

Create `unlit/modules/workflow/application/services/docs_commit_service.py`:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.docs_commit import (
    SUBJECT_TEMPLATE,
    TRAILER_PREFIX,
    branch_carries,
    missing_document,
    not_a_worktree,
    plan_hash,
    required_base_branch,
    required_inside,
    required_relative_path,
    required_title,
    required_worktree,
)
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.errors import GitError, PartlyIgnoredDocumentsError, UntaggedDocumentsError


class DocsCommitService:
    """Commits a task's spec and plan in its worktree, tagged with the plan's hash."""

    def __init__(self, git: GitPort, files: Files) -> None:
        self._git = git
        self._files = files

    def commit_documents(
        self, card_details: object, spec_path: object, plan_path: object, worktree: object, base_branch: object,
    ) -> dict[str, object]:
        """Commit the spec and the plan at `spec_path` and `plan_path`, relative to `worktree`, under the subject
        `docs: add spec and plan for <title>` and the trailer `Plan-Hash: <hash>`, `<hash>` being the plan file's hash.

        Returns exactly `plan_hash` (the hash of the plan's bytes on disk), `backfilled` (always `[]`) and
        `documents_committed`: `False` when git ignores both documents, which are then hashed but never added or
        committed; `True` when they are committed, or already committed under a commit carrying this hash. Only the two
        documents are committed; anything else in the index stays staged.

        A bad argument, a worktree that is no existing absolute folder, a document outside the worktree or missing, is a
        `ValueError` before any git command and before any file is read; a plan that cannot be read raises its `OSError`
        before any git command. `PartlyIgnoredDocumentsError` when git ignores exactly one document, before anything is
        written; `UntaggedDocumentsError` when tracked documents have nothing to commit and no commit on the branch
        carries the hash. Any other `GitError` propagates as it is."""
        root = required_worktree(worktree)
        if not self._files.is_folder(Path(root)):
            raise not_a_worktree(worktree)
        spec = required_relative_path(spec_path, "spec_path")
        plan = required_relative_path(plan_path, "plan_path")
        title = required_title(card_details)
        required_base_branch(base_branch)

        real_root = self._files.real_path(Path(root))
        documents: dict[str, Path] = {}
        for field, relative in (("spec_path", spec), ("plan_path", plan)):
            candidate = Path(root) / relative
            documents[field] = required_inside(root, candidate, real_root, self._files.real_path(candidate), field)
        for field, path in documents.items():
            if not self._files.is_file(path):
                raise missing_document(field, path)

        digest = plan_hash(self._files.read_bytes(documents["plan_path"]))
        spec_ignored = self._ignored(root, spec)
        plan_ignored = self._ignored(root, plan)
        if spec_ignored != plan_ignored:
            ignored, tracked = (spec, plan) if spec_ignored else (plan, spec)
            raise PartlyIgnoredDocumentsError(ignored=ignored, tracked=tracked)
        if spec_ignored:
            return {"plan_hash": digest, "backfilled": [], "documents_committed": False}

        self._git.run(["-C", root, "add", "--", spec, plan])
        staged = self._git.run(["-C", root, "diff", "--cached", "--name-only", "--", spec, plan])
        if staged.strip() == "":
            if branch_carries(self._log(root), digest):
                return {"plan_hash": digest, "backfilled": [], "documents_committed": True}
            raise UntaggedDocumentsError(plan_hash=digest, spec_path=spec, plan_path=plan)
        self._git.run([
            "-C", root, "commit", "-m", SUBJECT_TEMPLATE.format(title=title), "-m", f"{TRAILER_PREFIX}{digest}", "--", spec, plan,
        ])
        return {"plan_hash": digest, "backfilled": [], "documents_committed": True}

    def _ignored(self, root: str, path: str) -> bool:
        try:
            self._git.run(["-C", root, "check-ignore", "-q", "--", path])
        except GitError as error:
            if error.exit_code == 1:
                return False
            raise
        return True

    def _log(self, root: str) -> str:
        try:
            return self._git.run(["-C", root, "log", "--format=%B"])
        except GitError:
            return ""
```

- [ ] **Step 5: Run the service tests to see them pass**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_docs_commit_service.py -q`
Expected: all pass (17 + 18 + 1 + 1 + 1 + 1 tests).

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/docs_commit_service.py \
  tests/modules/workflow/application/services/docs_commit_answers.py \
  tests/modules/workflow/application/services/test_docs_commit_service.py
git commit -m "feat(workflow): DocsCommitService commits the spec and the plan under the Plan-Hash trailer"
```

---

### Task 4: the git tier — what each docs_commit command does to a real repository

**Files:**
- Modify: `tests/git/modules/workflow/adapters/repos.py` (append constants and two functions)
- Modify: `tests/git/modules/workflow/adapters/test_git_cli.py` (import block at l. 8-17; append arranges, observers, table and test)

**Interfaces:**
- Consumes: `repos.GIT`, `git`, `init_repo` (existing); `exited(repo, tmp, out)`, `printed(repo, tmp, out)`,
  `outside(tmp_path)` already defined in `test_git_cli.py`.
- Produces (`repos.py`): `SPEC: str`, `PLAN: str`, `write_documents(root: Path) -> None`,
  `ignore_documents(root: Path, source: str) -> None`.

- [ ] **Step 1: Write the failing git-tier table**

In `tests/git/modules/workflow/adapters/test_git_cli.py`, replace the import block

```python
from tests.git.modules.workflow.adapters.repos import (
    GIT,
    behind_origin,
    commit,
    git,
    init_repo,
    names,
    registered,
    stale_worktree,
)
```

with

```python
from tests.git.modules.workflow.adapters.repos import (
    GIT,
    PLAN,
    SPEC,
    behind_origin,
    commit,
    git,
    ignore_documents,
    init_repo,
    names,
    registered,
    stale_worktree,
    write_documents,
)
```

and append at the end of the file:

```python
SUBJECT = "docs: add spec and plan for Commit the spec and plan with the Plan-Hash trailer"
TRAILER = "Plan-Hash: 28140e8b"
BOTH = f"{PLAN}\n{SPEC}\n"
CHECK_SPEC = ["check-ignore", "-q", "--", SPEC]
COMMIT_DOCUMENTS = ["{repo}", "commit", "-m", SUBJECT, "-m", TRAILER, "--", SPEC, PLAN]
DIFF_DOCUMENTS = ["{repo}", "diff", "--cached", "--name-only", "--", SPEC, PLAN]


def with_documents(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    write_documents(repo)
    return repo


def with_documents_ignored(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    ignore_documents(repo, "gitignore")
    write_documents(repo)
    return repo


def with_documents_excluded(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    ignore_documents(repo, "exclude")
    write_documents(repo)
    return repo


def with_documents_staged(tmp_path: Path) -> Path:
    repo = with_documents(tmp_path)
    git(repo, "add", "--", SPEC, PLAN)
    return repo


def with_documents_committed(tmp_path: Path) -> Path:
    repo = with_documents_staged(tmp_path)
    git(repo, "commit", "-q", "-m", "docs: committed by hand")
    return repo


def with_tracked_documents_under_a_rule(tmp_path: Path) -> Path:
    repo = with_documents_committed(tmp_path)
    ignore_documents(repo, "gitignore")
    return repo


def with_documents_and_a_staged_readme(tmp_path: Path) -> Path:
    repo = with_documents_staged(tmp_path)
    (repo / "README.md").write_text("staged by somebody else\n", encoding="utf-8")
    git(repo, "add", "README.md")
    return repo


def with_documents_a_stray_and_an_edit(tmp_path: Path) -> Path:
    repo = with_documents_staged(tmp_path)
    (repo / "stray.txt").write_text("not mine\n", encoding="utf-8")
    (repo / "README.md").write_text("edited by somebody else\n", encoding="utf-8")
    return repo


def with_no_commit(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    GIT.run(["init", "-q", "-b", "main", str(root)])
    return root


def with_a_tagged_commit(tmp_path: Path) -> Path:
    repo = with_documents_staged(tmp_path)
    git(repo, "commit", "-q", "-m", SUBJECT, "-m", TRAILER)
    return repo


def a_task_worktree(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "worktree", "add", "-q", "-b", "task", str(tmp_path / "wt"), "main")
    write_documents(tmp_path / "wt")
    return repo


def a_task_worktree_under_a_rule(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    ignore_documents(repo, "gitignore")
    git(repo, "worktree", "add", "-q", "-b", "task", str(tmp_path / "wt"), "main")
    write_documents(tmp_path / "wt")
    return repo


def cached(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"stdout": out, "cached": git(repo, "diff", "--cached", "--name-only")}


def committed_alone(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"message": git(repo, "cat-file", "commit", "HEAD").split("\n\n", 1)[1],
            "names": git(repo, "show", "--name-only", "--format=", "HEAD"),
            "staged": git(repo, "diff", "--cached", "--name-only"),
            "commits": git(repo, "rev-list", "--count", "HEAD").strip()}


def left_alone(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"names": git(repo, "show", "--name-only", "--format=", "HEAD"), "status": git(repo, "status", "--porcelain")}


def trailer_lines(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"trailer lines": [line for line in str(out).splitlines() if line.startswith("Plan-Hash: ")]}


DOCS_COMMIT_COMMANDS = [
    pytest.param(with_documents, ["{repo}", *CHECK_SPEC], "no output", exited, {"exit code": 1},
                 id="check-ignore of a document no rule ignores fails with exit 1"),
    pytest.param(with_documents_ignored, ["{repo}", *CHECK_SPEC], None, exited, {"exit code": 0},
                 id="check-ignore of a document gitignore ignores exits 0"),
    pytest.param(with_documents_excluded, ["{repo}", *CHECK_SPEC], None, exited, {"exit code": 0},
                 id="check-ignore of a document info exclude ignores exits 0"),
    pytest.param(with_tracked_documents_under_a_rule, ["{repo}", *CHECK_SPEC], "no output", exited, {"exit code": 1},
                 id="check-ignore of a tracked document under an ignore rule fails with exit 1"),
    pytest.param(outside, ["{repo}", *CHECK_SPEC], "not a git repository", exited, {"exit code": 128},
                 id="check-ignore outside a repository fails with exit 128"),
    pytest.param(with_documents, ["{repo}", "add", "--", SPEC, PLAN], None, cached, {"stdout": "", "cached": BOTH},
                 id="add of the two documents stages exactly them"),
    pytest.param(with_documents_staged, DIFF_DOCUMENTS, None, printed, {"stdout": BOTH},
                 id="diff cached of staged documents names both"),
    pytest.param(with_documents_committed, DIFF_DOCUMENTS, None, printed, {"stdout": ""},
                 id="diff cached of committed documents prints nothing"),
    pytest.param(with_documents_and_a_staged_readme, COMMIT_DOCUMENTS, None, committed_alone,
                 {"message": f"{SUBJECT}\n\n{TRAILER}\n", "names": BOTH, "staged": "README.md\n", "commits": "2"},
                 id="commit with two messages and pathspecs commits only the documents"),
    pytest.param(with_documents_a_stray_and_an_edit, COMMIT_DOCUMENTS, None, left_alone,
                 {"names": BOTH, "status": " M README.md\n?? stray.txt\n"},
                 id="commit with pathspecs leaves an untracked and a modified file alone"),
    pytest.param(with_no_commit, ["{repo}", "log", "--format=%B"], "does not have any commits yet", exited, {"exit code": 128},
                 id="log of a repository with no commit fails"),
    pytest.param(with_a_tagged_commit, ["{repo}", "log", "--format=%B"], None, trailer_lines, {"trailer lines": [TRAILER]},
                 id="log lists the trailer line of a commit"),
    pytest.param(a_task_worktree_under_a_rule, ["{tmp}/wt", *CHECK_SPEC], None, exited, {"exit code": 0},
                 id="check-ignore in a linked task worktree follows the rule committed on main"),
    pytest.param(a_task_worktree, ["{tmp}/wt", *CHECK_SPEC], "no output", exited, {"exit code": 1},
                 id="check-ignore in a linked task worktree with no rule fails with exit 1"),
]


@pytest.mark.parametrize("arrange, argv, failure, observe, holds", DOCS_COMMIT_COMMANDS)
def test_what_each_docs_commit_command_does_to_a_repository(
    tmp_path, arrange: Callable[[Path], Path], argv: list[str], failure: str | None,
    observe: Callable[[Path, Path, str | GitError], dict[str, object]], holds: dict[str, object],
):
    repo = arrange(tmp_path)
    whole = ["-C", *(part.format(repo=repo, tmp=tmp_path) for part in argv)]

    try:
        out: str | GitError = GIT.run(whole)
    except GitError as error:
        out = error

    assert (failure is None) == isinstance(out, str)
    if isinstance(out, GitError):
        assert failure in out.message
    assert observe(repo, tmp_path, out) == holds
```

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 300 uv run pytest tests/git/modules/workflow/adapters/test_git_cli.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'PLAN' from 'tests.git.modules.workflow.adapters.repos'`.

- [ ] **Step 3: Add the documents to `repos.py`**

Append to `tests/git/modules/workflow/adapters/repos.py`:

```python


SPEC = "docs/superpowers/specs/task-commit-the-spec-and-ba15da20.md"
"""Where a task's spec is written, relative to its worktree."""

PLAN = "docs/superpowers/plans/task-commit-the-spec-and-ba15da20.md"
"""Where a task's plan is written, relative to its worktree."""


def write_documents(root: Path) -> None:
    """Write the spec and the plan under `root` at `SPEC` and `PLAN`, their folders made."""
    for relative, body in ((SPEC, "# spec\n\nthe design.\n"), (PLAN, "# plan\n\nthe steps.\n<!-- task-pipeline: validated -->\n")):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")


def ignore_documents(root: Path, source: str) -> None:
    """Make git ignore `docs/superpowers/` in the repository at `root`: `"gitignore"` commits a `.gitignore` holding the
    rule on the current branch; `"exclude"` writes it, uncommitted, to the file `git rev-parse --git-path info/exclude`
    names."""
    if source == "gitignore":
        (root / ".gitignore").write_text("docs/superpowers/\n", encoding="utf-8")
        git(root, "add", ".gitignore")
        git(root, "commit", "-q", "-m", "ignore docs/superpowers")
        return
    exclude = Path(git(root, "rev-parse", "--git-path", "info/exclude").strip())
    exclude = exclude if exclude.is_absolute() else root / exclude
    exclude.parent.mkdir(parents=True, exist_ok=True)
    exclude.write_text("docs/superpowers/\n", encoding="utf-8")
```

- [ ] **Step 4: Run the git tier to see it pass**

Run: `timeout 300 uv run pytest tests/git/modules/workflow/adapters/test_git_cli.py -q`
Expected: all pass, the 14 new rows included. If `with_no_commit`'s message differs on this machine's git, read
`out.message` and keep the failure fragment a substring git really prints (do not loosen it to `""`).

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/git/modules/workflow/adapters/repos.py tests/git/modules/workflow/adapters/test_git_cli.py
git commit -m "test(workflow): what each docs_commit git command does to a real repository"
```

---

### Task 5: the seam replay, its meta-test, and the two maps

**Files:**
- Create: `tests/modules/workflow/application/services/test_docs_commit_replay.py`
- Create: `docs/project/engine-test-map/test_docs_commit.md`
- Create: `docs/project/engine-test-map/steps_seam_docs_commit.md`

**Interfaces:**
- Consumes: `CASES`, `Case`, `cases(*calls)`, `expand(value, folder)` from `tests.modules.workflow.steps_recording`;
  `plan_hash`, `with_trailer` (Task 1); `DocsCommitService` (Task 3); `tracked`, `add`, `staged`, `commit`,
  `STAGED_BOTH` from `docs_commit_answers` (Task 3); `FakeFiles`, `FakeGitPort`.
- Produces: the test names the maps cite: `test_every_recorded_docs_commit_case_is_mapped`,
  `test_a_pure_case_answers_what_am_recorded`, `test_a_refused_case_answers_what_am_recorded`,
  `test_a_returned_case_answers_what_am_recorded`.

- [ ] **Step 1: Write the replay**

Create `tests/modules/workflow/application/services/test_docs_commit_replay.py`:

```python
"""The `docs_commit` cases of the steps' seam recording, each mapped: the pure ones replayed on the step's rules, the
refused and returned ones on `DocsCommitService` over `FakeFiles` and `FakeGitPort`, the case folder `/case`."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services.docs_commit_answers import STAGED_BOTH, add, commit, staged, tracked
from tests.modules.workflow.steps_recording import CASES, Case, cases, expand
from unlit.modules.workflow.application.logic.docs_commit import plan_hash, with_trailer
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService

FOLDER = Path("/case")
REPO = "/case/repo"
PURE = frozenset({
    "docs_commit.plan_hash_is_the_first_eight_hex_of_the_sha256",
    "docs_commit.plan_hash_has_the_shape_the_reducer_accepts",
    "docs_commit.plan_hash_changes_when_one_byte_of_the_plan_changes",
    "docs_commit.trailer_rule_subject_only",
    "docs_commit.trailer_rule_subject_and_body",
    "docs_commit.trailer_rule_co_authored_block",
    "docs_commit.trailer_rule_extra_trailing_newlines",
    "docs_commit.trailer_rule_prose_with_a_colon",
    "docs_commit.trailer_rule_subject_that_looks_like_a_trailer",
})
REFUSED = frozenset({
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides0",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides1",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides2",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides3",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides4",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides5",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides6",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides7",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides8",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides9",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides10",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides11",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides12",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides13",
    "docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_overrides14",
    "docs_commit.a_document_path_resolving_outside_the_worktree_is_refused",
})
RETURNED = frozenset({"docs_commit.the_returned_hash_is_the_hash_of_the_plan_file_on_disk"})
REAL = frozenset({
    "docs_commit.the_step_makes_one_commit_whose_subject_and_trailer_are_exact",
    "docs_commit.only_the_two_declared_documents_are_committed",
    "docs_commit.an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit",
    "docs_commit.the_step_runs_no_forbidden_git_verb_documents_only",
    "docs_commit.a_second_call_commits_nothing_and_returns_the_same_hash",
    "docs_commit.a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash",
    "docs_commit.documents_committed_without_a_trailer_raise_instead_of_lying",
    "docs_commit.a_worktree_reached_through_a_symlink_still_works",
    "docs_commit.ignored_documents_are_hashed_but_not_committed_gitignore",
    "docs_commit.ignored_documents_are_hashed_but_not_committed_exclude",
    "docs_commit.ignored_documents_run_no_add_and_no_commit",
    "docs_commit.ignored_documents_with_no_tagged_commit_do_not_raise",
    "docs_commit.ignored_documents_track_a_plan_edited_between_runs",
    "docs_commit.only_one_ignored_document_raises_before_any_add_spec",
    "docs_commit.only_one_ignored_document_raises_before_any_add_plan",
    "docs_commit.a_task_worktree_commits_the_documents_only_when_git_tracks_them_ignored",
    "docs_commit.a_task_worktree_commits_the_documents_only_when_git_tracks_them_tracked",
})
LATER = frozenset({
    "docs_commit.the_step_runs_no_forbidden_git_verb_unstamped_drafts",
    "docs_commit.unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched",
    "docs_commit.a_branch_with_nothing_unstamped_is_left_exactly_as_it_was",
    "docs_commit.commits_below_the_first_unstamped_keep_their_shas",
    "docs_commit.drafts_that_already_hold_the_documents_are_stamped_instead_of_raising",
    "docs_commit.the_backfill_leaves_index_and_worktree_as_they_were",
    "docs_commit.a_second_call_after_a_backfill_is_a_no_op",
    "docs_commit.the_backfill_moves_the_ref_once_and_records_it_in_the_reflog",
    "docs_commit.a_malformed_plan_hash_does_not_count_as_stamped",
    "docs_commit.a_branch_moved_meanwhile_makes_the_update_ref_refuse",
    "docs_commit.a_merge_commit_in_range_leaves_the_branch_untouched",
    "docs_commit.a_root_commit_in_range_leaves_the_branch_untouched",
    "docs_commit.an_unresolvable_base_leaves_the_branch_untouched",
    "docs_commit.a_detached_head_leaves_the_branch_untouched",
    "docs_commit.commits_reachable_from_origin_base_are_never_rewritten",
    "docs_commit.a_signed_commit_is_rewritten_unsigned",
    "docs_commit.ignored_documents_still_get_their_drafts_backfilled",
})
PURE_CALLS = {"plan_hash": plan_hash, "with_trailer": with_trailer}


def test_every_recorded_docs_commit_case_is_mapped():
    recorded = [case for case in CASES if case.call == "docs_commit"]
    ids = {case.id for case in recorded}

    assert (len(recorded), len(ids)) == (60, 60)
    assert [len(group) for group in (PURE, REFUSED, RETURNED, REAL, LATER)] == [9, 16, 1, 17, 17]
    assert ids == PURE | REFUSED | RETURNED | REAL | LATER
    assert {step["call"] for case in recorded if case.id in PURE for step in case.given["do"]} == set(PURE_CALLS)
    assert all(case.observed["all_git_calls"] == [] for case in recorded if case.id in REFUSED)


def selected(group: frozenset[str]) -> list[pytest.ParameterSet]:
    return [param for param in cases("docs_commit") if param.values[0].id in group]


def value(argument: Any) -> Any:
    if isinstance(argument, dict) and set(argument) == {"$bytes"}:
        return argument["$bytes"].encode("utf-8")
    if isinstance(argument, dict) and set(argument) == {"$object"}:
        return SimpleNamespace(**argument["$object"])
    return expand(argument, FOLDER)


@pytest.mark.parametrize("case", selected(PURE))
def test_a_pure_case_answers_what_am_recorded(case: Case):
    answers = [{"returned": PURE_CALLS[step["call"]](**{key: value(each) for key, each in step["args"].items()})}
               for step in case.given["do"]]

    assert answers == case.returned


def arranged(case: Case) -> tuple[FakeFiles, dict[str, Any]]:
    fake = FakeFiles()
    call: dict[str, Any] = {}
    for step in case.given["do"]:
        if "repo" in step:
            fake.mkdir(Path(expand(step["repo"], FOLDER)))
        elif "write" in step:
            fake.write(Path(expand(step["write"]["path"], FOLDER)), step["write"]["text"])
        else:
            assert step["call"] == "commit_documents"
            call = step
    return fake, {key: value(each) for key, each in call["args"].items()}


def answered(git: FakeGitPort, fake: FakeFiles, args: dict[str, Any]) -> dict[str, Any]:
    try:
        return {"returned": DocsCommitService(git, fake).commit_documents(**args)}
    except ValueError as error:
        return {"raised": {"attributes": {}, "message": str(error), "type": type(error).__name__}}


@pytest.mark.parametrize("case", selected(REFUSED))
def test_a_refused_case_answers_what_am_recorded(case: Case):
    fake, args = arranged(case)
    git = FakeGitPort()

    assert [answered(git, fake, args)] == expand(case.returned, FOLDER)
    assert git.calls == case.observed["all_git_calls"]


@pytest.mark.parametrize("case", selected(RETURNED))
def test_a_returned_case_answers_what_am_recorded(case: Case):
    fake, args = arranged(case)
    git = FakeGitPort({**tracked(REPO), add(REPO): "", staged(REPO): STAGED_BOTH, commit(worktree=REPO): ""})

    assert [answered(git, fake, args)] == expand(case.returned, FOLDER)
```

- [ ] **Step 2: Run the replay**

Run: `timeout 300 uv run pytest tests/modules/workflow/application/services/test_docs_commit_replay.py -q`
Expected: 1 + 9 + 16 + 1 = 27 passed. (The replay runs code built in Tasks 1 and 3; if a case fails, the service or a
rule differs from the recording: fix the code, never the recording.)

- [ ] **Step 3: Write `docs/project/engine-test-map/test_docs_commit.md`**

```markdown
# Test map: `am` `tests/steps/test_docs_commit.py`

Source: `am` at `74cc2a0`, `tests/steps/test_docs_commit.py`, which tests `src/agent_manager/steps/docs_commit.py`.
Cards `3429c885` and `9f7e3355`.

## Findings

1. **The step is proved in two halves, never on real git end to end.** The git tier may import only adapters and
   domain, and `DocsCommitService` is a service, so no tier runs it over the real `GitCli`. `G` proves what each command
   the step issues does to a real repository; `S` proves that the service issues the right commands, with the right
   arguments, in the right order, for every state, over `FakeGitPort` and `FakeFiles`. The symlinked worktree is proved
   by `DF` (the real path follows the link) and by `S` and `U` (containment is decided on the real paths). Milestone 5.
2. **`backfilled` is always `[]` and no stale branch is retired.** The backfill of unstamped drafts, the stale-branch
   retirement and the `preserved_ref` key are not in this card. Closed by card `9f7e3355`.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `_HASH_LENGTH`, `plan_hash`, `SUBJECT_TEMPLATE`, `TRAILER_PREFIX`, `_TRAILER_LINE`, `_PARAGRAPH_BREAK`, `with_trailer` | `unlit/modules/workflow/application/logic/docs_commit.py` |
| `UntaggedDocumentsError`, `PartlyIgnoredDocumentsError` | `unlit/modules/workflow/domain/errors.py` |
| `_branch_carries` | `branch_carries` in `logic/docs_commit.py`, plus `DocsCommitService`'s `git log` (a failing log reads as `""`) |
| `_is_ignored` | `DocsCommitService`'s `check-ignore` (exit 1 is `False`, any other `GitError` propagates) |
| `_required_relative_path`, `_required_worktree`, `_required_title`, `_required_base_branch` | `required_relative_path`, `required_worktree` with `not_a_worktree`, `required_title`, `required_base_branch` in `logic/docs_commit.py`, plus the service's `Files.is_folder` |
| `_inside` | `required_inside` in `logic/docs_commit.py`, plus `Files.real_path` |
| `_document_paths` | `DocsCommitService.commit_documents`, with `missing_document` and `Files.is_file` |
| `commit_documents` | `DocsCommitService(git, files).commit_documents` in `unlit/modules/workflow/application/services/docs_commit_service.py` |
| `git_runner=`, `run_git` | the `GitPort` given to `DocsCommitService` |
| `_recorder`, `_exploding_runner` | `FakeGitPort.calls`, and a `FakeGitPort` with no answer |
| `FakeCard` | `types.SimpleNamespace` |
| `_git`, `repo`, `_write_documents`, `_ignore_documents` | `git`, `init_repo`, `write_documents`, `ignore_documents` in `tests/git/modules/workflow/adapters/repos.py` |
| `_run`, `_commit_count`, `_message` | `S`'s table, and `G`'s observers |
| `_is_stamped`, `_split_commit`, `_SIGNATURE_HEADERS`, `_rebuild_commit`, `_resolves`, `_preserved`, `_git_ok`, `_backfill`, `_retire_stale_branch`, `OTHER_HASH`, `DRAFT_AUTHOR`, `_task_branch`, `_commit_file`, `_rev`, `_range`, `_digest`, `_identity`, `_drafts_scenario` | card `9f7e3355` (03.4.1.5) |

## Tests

Abbreviations: `U` is `tests/modules/workflow/application/logic/test_docs_commit.py`; `E` is
`tests/modules/workflow/domain/test_errors.py`; `F` is `tests/modules/workflow/application/ports/test_files.py`; `DF` is
`tests/modules/workflow/adapters/test_disk_files.py`; `S` is
`tests/modules/workflow/application/services/test_docs_commit_service.py`; `R` is
`tests/modules/workflow/application/services/test_docs_commit_replay.py`; `G` is
`tests/git/modules/workflow/adapters/test_git_cli.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_plan_hash_is_the_first_eight_hex_of_the_sha256:24` | moved | `U::test_plan_hash_is_the_first_eight_hex_of_the_sha256` | the recorded hash, literal |
| `test_plan_hash_has_the_shape_the_reducer_accepts:29` | moved | `U::test_plan_hash_has_the_shape_the_reducer_accepts` | through `gates.is_plan_hash` |
| `test_plan_hash_changes_when_one_byte_of_the_plan_changes:36` | moved | `U::test_plan_hash_changes_when_one_byte_of_the_plan_changes` |  |
| `test_trailer_rule:81` | reshaped | `U::test_trailer_rule[subject-only]`, `U::test_trailer_rule[subject-and-body]`, `U::test_trailer_rule[co-authored-block]`, `U::test_trailer_rule[extra-trailing-newlines]`, `U::test_trailer_rule[prose-with-a-colon]`, `U::test_trailer_rule[subject-that-looks-like-a-trailer]` | three more rows: see Added |
| `test_the_step_makes_one_commit_whose_subject_and_trailer_are_exact:267` | reshaped | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with two messages and pathspecs commits only the documents]` | proved in two halves (Finding 1) |
| `test_the_returned_hash_is_the_hash_of_the_plan_file_on_disk:279` | reshaped | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `R::test_a_returned_case_answers_what_am_recorded[the_returned_hash_is_the_hash_of_the_plan_file_on_disk]` | the whole result |
| `test_only_the_two_declared_documents_are_committed:289` | reshaped | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[add of the two documents stages exactly them]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with pathspecs leaves an untracked and a modified file alone]` | proved in two halves (Finding 1) |
| `test_an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit:305` | reshaped | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with two messages and pathspecs commits only the documents]` | proved in two halves (Finding 1) |
| `test_the_step_runs_no_forbidden_git_verb:322` | reshaped | `S::test_the_step_runs_no_forbidden_git_verb` | over every row of `S::test_commit_documents`; the `unstamped_drafts` parameter: card `9f7e3355` (03.4.1.5) |
| `test_a_second_call_commits_nothing_and_returns_the_same_hash:362` | reshaped | `S::test_commit_documents[nothing staged and a branch commit carries the hash commits nothing]`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of committed documents prints nothing]`, `G::test_what_each_docs_commit_command_does_to_a_repository[log lists the trailer line of a commit]` | proved in two halves (Finding 1) |
| `test_a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash:375` | reshaped | `S::test_a_plan_edited_between_runs_gets_its_own_commit`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of staged documents names both]` | proved in two halves (Finding 1) |
| `test_documents_committed_without_a_trailer_raise_instead_of_lying:393` | reshaped | `S::test_commit_documents[nothing staged and only another hash on the branch raises untagged]`, `E::test_untagged_documents_carry_the_hash_and_both_paths`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of committed documents prints nothing]` | proved in two halves (Finding 1) |
| `test_a_bad_argument_raises_value_error_before_any_git_runs:454` | reshaped | `S::test_a_bad_argument_raises_value_error_before_any_git_runs[absent plan]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[absent spec]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[empty spec]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[blank plan]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[none plan]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[absolute spec]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[absolute plan]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[relative worktree]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[missing worktree]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[none card]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[blank title]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[spec escaping by dot-dot]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[empty base]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[blank base]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[none base]` | whole messages, no git call, no file read |
| `test_a_document_path_resolving_outside_the_worktree_is_refused:471` | reshaped | `S::test_a_bad_argument_raises_value_error_before_any_git_runs[outside through an existing file]` | the whole message names the given and the resolved path |
| `test_a_worktree_reached_through_a_symlink_still_works:493` | left | `DF::test_the_real_path_follows_a_symlink_and_undoes_dots`, `S::test_commit_documents[a worktree spelled with a dot-dot hop still works]`, `U::test_containment[a root reached through a link keeps the real candidate]` | proved in halves, never through a real symlinked worktree (Finding 1) |
| `test_unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched:508` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_branch_with_nothing_unstamped_is_left_exactly_as_it_was:558` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_commits_below_the_first_unstamped_keep_their_shas:574` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_drafts_that_already_hold_the_documents_are_stamped_instead_of_raising:588` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_the_backfill_leaves_index_and_worktree_as_they_were:612` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_second_call_after_a_backfill_is_a_no_op:637` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_the_backfill_moves_the_ref_once_and_records_it_in_the_reflog:653` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_malformed_plan_hash_does_not_count_as_stamped:673` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_branch_moved_meanwhile_makes_the_update_ref_refuse:690` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_merge_commit_in_range_leaves_the_branch_untouched:714` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_root_commit_in_range_leaves_the_branch_untouched:732` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_an_unresolvable_base_leaves_the_branch_untouched:743` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_detached_head_leaves_the_branch_untouched:754` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_commits_reachable_from_origin_base_are_never_rewritten:768` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_signed_commit_is_rewritten_unsigned:787` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_ignored_documents_are_hashed_but_not_committed:840` | reshaped | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document info exclude ignores exits 0]` | both parameters; proved in two halves (Finding 1) |
| `test_ignored_documents_run_no_add_and_no_commit:860` | reshaped | `S::test_commit_documents[both ignored are hashed and neither added nor committed]` | the whole call list is the two check-ignores |
| `test_ignored_documents_still_get_their_drafts_backfilled:873` | left |  | backfill and stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_ignored_documents_with_no_tagged_commit_do_not_raise:891` | reshaped | `S::test_commit_documents[both ignored are hashed and neither added nor committed]` | no `git log` runs when both are ignored |
| `test_ignored_documents_track_a_plan_edited_between_runs:904` | reshaped | `S::test_ignored_documents_track_a_plan_edited_between_runs` |  |
| `test_only_one_ignored_document_raises_before_any_add:921` | reshaped | `S::test_commit_documents[only the spec ignored raises before any add]`, `S::test_commit_documents[only the plan ignored raises before any add]`, `E::test_partly_ignored_documents_name_both_paths`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document no rule ignores fails with exit 1]` | both parameters; proved in two halves (Finding 1) |
| `test_a_task_worktree_commits_the_documents_only_when_git_tracks_them:949` | reshaped | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore in a linked task worktree follows the rule committed on main]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore in a linked task worktree with no rule fails with exit 1]` | both parameters; proved in two halves (Finding 1) |

## Added

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| | added | `U::test_plan_hash_of_bytes_that_are_not_utf8` | the plan's bytes are hashed, never decoded |
| | added | `U::test_the_subject_and_the_trailer_are_frozen` |  |
| | added | `U::test_trailer_rule[a-last-paragraph-with-one-prose-line-is-not-a-trailer-block]`, `U::test_trailer_rule[a-whitespace-only-line-splits-paragraphs]`, `U::test_trailer_rule[an-empty-message]` |  |
| | added | `U::test_a_bad_argument_is_refused`, `U::test_a_good_argument_is_kept`, `U::test_not_a_worktree_names_the_value`, `U::test_containment`, `U::test_missing_document_names_the_phase`, `U::test_whether_a_log_carries_the_trailer` | each rule alone, whole messages |
| | added | `E::test_untagged_documents_carry_the_hash_and_both_paths`, `E::test_partly_ignored_documents_name_both_paths` | keyword-only, whole `str()` |
| | added | `F::test_the_fake_reads_bytes_untouched`, `F::test_the_fake_refuses_bytes`, `F::test_the_fake_says_whether_a_path_is_a_file`, `F::test_the_fake_real_path_undoes_dots`, `F::test_the_fake_records_every_question` |  |
| | added | `DF::test_bytes_are_read_as_they_are`, `DF::test_reading_bytes_of_a_missing_path_or_a_folder_raises`, `DF::test_whether_a_path_is_a_file`, `DF::test_the_real_path_follows_a_symlink_and_undoes_dots` |  |
| | added | `S::test_commit_documents[the hash as part of a longer log line does not count]` | whole-line equality |
| | added | `S::test_commit_documents[a log that fails reads as no tagged commit]` |  |
| | added | `S::test_commit_documents[a check-ignore failing otherwise propagates]`, `S::test_commit_documents[git that cannot start propagates]` | never read as tracked |
| | added | `S::test_commit_documents[a failing add propagates]`, `S::test_commit_documents[a failing commit propagates]` | as that `GitError` object |
| | added | `S::test_commit_documents[padded arguments reach git stripped]`, `S::test_commit_documents[path objects are accepted]`, `S::test_commit_documents[a padded title is kept in the subject]` |  |
| | added | `S::test_commit_documents[a plan that is not utf8 is hashed]` |  |
| | added | `S::test_commit_documents[a worktree spelled with a dot-dot hop still works]` | git gets the worktree as given |
| | added | `S::test_a_bad_argument_raises_value_error_before_any_git_runs[a worktree that is a file]`, `S::test_a_bad_argument_raises_value_error_before_any_git_runs[the worktree is checked first]` |  |
| | added | `S::test_a_plan_unreadable_raises_before_any_git_runs` |  |
| | added | `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a tracked document under an ignore rule fails with exit 1]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore outside a repository fails with exit 128]`, `G::test_what_each_docs_commit_command_does_to_a_repository[log of a repository with no commit fails]` | the failures the service reads |
```

- [ ] **Step 4: Write `docs/project/engine-test-map/steps_seam_docs_commit.md`**

```markdown
# Seam map: the `docs_commit` cases of the steps' recording

Source: card `3429c885`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); its 60 cases whose `call` is `docs_commit`. The `am` tests behind them are mapped in
[test_docs_commit.md](test_docs_commit.md).

Each replay holds the case folder `/case` in a fresh `FakeFiles`: `<case>` is that folder, a `repo` step makes its
folder, a `write` step writes its text, and a `card_details` `$object` is a `types.SimpleNamespace`. A raised call is
asserted by its class name and its whole message.

## Findings

1. **The real-repository cases are not replayed.** Each builds a real repository and records its final state, not
   the git calls the step made; each is proved in two halves, as its row says
   ([test_docs_commit.md, Finding 1](test_docs_commit.md#findings)). Milestone 5.
2. **The returned case is replayed without the backfill's probes.** `am` ran them and found nothing to backfill, so
   the answer is the same; the replay scripts only the commands of this card. Closed by card `9f7e3355`.

## Tests

Abbreviations: as in [test_docs_commit.md](test_docs_commit.md#tests).

`R::test_every_recorded_docs_commit_case_is_mapped` fails the gate when the recording's `docs_commit` cases change: 60
unique ids, exactly the union of the disjoint sets `PURE` (9), `REFUSED` (16), `RETURNED` (1), `REAL` (17) and `LATER`
(17); every `PURE` case calls only `plan_hash` and `with_trailer`; every `REFUSED` case recorded no git call.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `plan_hash_is_the_first_eight_hex_of_the_sha256` | replayed | `R::test_a_pure_case_answers_what_am_recorded[plan_hash_is_the_first_eight_hex_of_the_sha256]` |  |
| `plan_hash_has_the_shape_the_reducer_accepts` | replayed | `R::test_a_pure_case_answers_what_am_recorded[plan_hash_has_the_shape_the_reducer_accepts]` |  |
| `plan_hash_changes_when_one_byte_of_the_plan_changes` | replayed | `R::test_a_pure_case_answers_what_am_recorded[plan_hash_changes_when_one_byte_of_the_plan_changes]` |  |
| `trailer_rule_subject_only` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_subject_only]` |  |
| `trailer_rule_subject_and_body` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_subject_and_body]` |  |
| `trailer_rule_co_authored_block` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_co_authored_block]` |  |
| `trailer_rule_extra_trailing_newlines` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_extra_trailing_newlines]` |  |
| `trailer_rule_prose_with_a_colon` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_prose_with_a_colon]` |  |
| `trailer_rule_subject_that_looks_like_a_trailer` | replayed | `R::test_a_pure_case_answers_what_am_recorded[trailer_rule_subject_that_looks_like_a_trailer]` |  |
| `the_step_makes_one_commit_whose_subject_and_trailer_are_exact` | left | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with two messages and pathspecs commits only the documents]` | real repositories (Finding 1); proved by the tests named |
| `the_returned_hash_is_the_hash_of_the_plan_file_on_disk` | replayed | `R::test_a_returned_case_answers_what_am_recorded[the_returned_hash_is_the_hash_of_the_plan_file_on_disk]` | without the backfill's probes (Finding 2) |
| `only_the_two_declared_documents_are_committed` | left | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[add of the two documents stages exactly them]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with pathspecs leaves an untracked and a modified file alone]` | real repositories (Finding 1); proved by the tests named |
| `an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit` | left | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[commit with two messages and pathspecs commits only the documents]` | real repositories (Finding 1); proved by the tests named |
| `the_step_runs_no_forbidden_git_verb_documents_only` | left | `S::test_the_step_runs_no_forbidden_git_verb` | real repositories (Finding 1); its recorded calls also hold card 03.4.1.5's probes |
| `the_step_runs_no_forbidden_git_verb_unstamped_drafts` | left |  | card `9f7e3355` (03.4.1.5) |
| `a_second_call_commits_nothing_and_returns_the_same_hash` | left | `S::test_commit_documents[nothing staged and a branch commit carries the hash commits nothing]`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of committed documents prints nothing]`, `G::test_what_each_docs_commit_command_does_to_a_repository[log lists the trailer line of a commit]` | real repositories (Finding 1); proved by the tests named |
| `a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash` | left | `S::test_a_plan_edited_between_runs_gets_its_own_commit` | real repositories (Finding 1); proved by the test named |
| `documents_committed_without_a_trailer_raise_instead_of_lying` | left | `S::test_commit_documents[nothing staged and only another hash on the branch raises untagged]`, `G::test_what_each_docs_commit_command_does_to_a_repository[diff cached of committed documents prints nothing]` | real repositories (Finding 1); proved by the tests named |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides0` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides0]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides1` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides1]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides2` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides2]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides3` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides3]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides4` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides4]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides5` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides5]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides6` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides6]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides7` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides7]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides8` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides8]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides9` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides9]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides10` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides10]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides11` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides11]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides12` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides12]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides13` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides13]` |  |
| `a_bad_argument_raises_value_error_before_any_git_runs_overrides14` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_bad_argument_raises_value_error_before_any_git_runs_overrides14]` |  |
| `a_document_path_resolving_outside_the_worktree_is_refused` | replayed | `R::test_a_refused_case_answers_what_am_recorded[a_document_path_resolving_outside_the_worktree_is_refused]` |  |
| `a_worktree_reached_through_a_symlink_still_works` | left | `DF::test_the_real_path_follows_a_symlink_and_undoes_dots`, `S::test_commit_documents[a worktree spelled with a dot-dot hop still works]` | real repositories (Finding 1); proved by the tests named |
| `unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched` | left |  | card `9f7e3355` (03.4.1.5) |
| `a_branch_with_nothing_unstamped_is_left_exactly_as_it_was` | left |  | card `9f7e3355` (03.4.1.5) |
| `commits_below_the_first_unstamped_keep_their_shas` | left |  | card `9f7e3355` (03.4.1.5) |
| `drafts_that_already_hold_the_documents_are_stamped_instead_of_raising` | left |  | card `9f7e3355` (03.4.1.5) |
| `the_backfill_leaves_index_and_worktree_as_they_were` | left |  | card `9f7e3355` (03.4.1.5) |
| `a_second_call_after_a_backfill_is_a_no_op` | left |  | card `9f7e3355` (03.4.1.5) |
| `the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` | left |  | card `9f7e3355` (03.4.1.5) |
| `a_malformed_plan_hash_does_not_count_as_stamped` | left |  | card `9f7e3355` (03.4.1.5) |
| `a_branch_moved_meanwhile_makes_the_update_ref_refuse` | left |  | card `9f7e3355` (03.4.1.5) |
| `a_merge_commit_in_range_leaves_the_branch_untouched` | left |  | card `9f7e3355` (03.4.1.5) |
| `a_root_commit_in_range_leaves_the_branch_untouched` | left |  | card `9f7e3355` (03.4.1.5) |
| `an_unresolvable_base_leaves_the_branch_untouched` | left |  | card `9f7e3355` (03.4.1.5) |
| `a_detached_head_leaves_the_branch_untouched` | left |  | card `9f7e3355` (03.4.1.5) |
| `commits_reachable_from_origin_base_are_never_rewritten` | left |  | card `9f7e3355` (03.4.1.5) |
| `a_signed_commit_is_rewritten_unsigned` | left |  | card `9f7e3355` (03.4.1.5) |
| `ignored_documents_are_hashed_but_not_committed_gitignore` | left | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]` | real repositories (Finding 1); proved by the tests named |
| `ignored_documents_are_hashed_but_not_committed_exclude` | left | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document info exclude ignores exits 0]` | real repositories (Finding 1); proved by the tests named |
| `ignored_documents_run_no_add_and_no_commit` | left | `S::test_commit_documents[both ignored are hashed and neither added nor committed]` | real repositories (Finding 1); proved by the test named |
| `ignored_documents_still_get_their_drafts_backfilled` | left |  | card `9f7e3355` (03.4.1.5) |
| `ignored_documents_with_no_tagged_commit_do_not_raise` | left | `S::test_commit_documents[both ignored are hashed and neither added nor committed]` | real repositories (Finding 1); proved by the test named |
| `ignored_documents_track_a_plan_edited_between_runs` | left | `S::test_ignored_documents_track_a_plan_edited_between_runs` | real repositories (Finding 1); proved by the test named |
| `only_one_ignored_document_raises_before_any_add_spec` | left | `S::test_commit_documents[only the spec ignored raises before any add]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document no rule ignores fails with exit 1]` | real repositories (Finding 1); proved by the tests named |
| `only_one_ignored_document_raises_before_any_add_plan` | left | `S::test_commit_documents[only the plan ignored raises before any add]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document gitignore ignores exits 0]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore of a document no rule ignores fails with exit 1]` | real repositories (Finding 1); proved by the tests named |
| `a_task_worktree_commits_the_documents_only_when_git_tracks_them_ignored` | left | `S::test_commit_documents[both ignored are hashed and neither added nor committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore in a linked task worktree follows the rule committed on main]` | real repositories (Finding 1); proved by the tests named |
| `a_task_worktree_commits_the_documents_only_when_git_tracks_them_tracked` | left | `S::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]`, `G::test_what_each_docs_commit_command_does_to_a_repository[check-ignore in a linked task worktree with no rule fails with exit 1]` | real repositories (Finding 1); proved by the tests named |
```

- [ ] **Step 5: Run the map meta-tests and the replay**

Run: `timeout 300 uv run pytest tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/modules/workflow/application/services/test_docs_commit_replay.py -q`
Expected: all pass. A failure of `test_every_map_row_names_a_test_that_exists` names the map line and the reference;
fix the reference, never the meta-test.

- [ ] **Step 6: Count the rows**

Run: `grep -c '^| `test_' docs/project/engine-test-map/test_docs_commit.md; grep -cE '^\| `[a-z]' docs/project/engine-test-map/steps_seam_docs_commit.md`
Expected: `37` and `60`.

- [ ] **Step 7: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/workflow/application/services/test_docs_commit_replay.py \
  docs/project/engine-test-map/test_docs_commit.md docs/project/engine-test-map/steps_seam_docs_commit.md
git commit -m "docs(test-map): map am's docs_commit tests and cases, and replay the pure, refused and returned ones

No deviation from am."
```

---

## Self-review against the spec

- §4.1: every rule in Task 1 (`plan_hash`, `SUBJECT_TEMPLATE`, `TRAILER_PREFIX`, `with_trailer`, the four `required_*`,
  `not_a_worktree`, `required_inside`, `missing_document`, `branch_carries`), messages verbatim.
- §4.2: both errors, keyword-only, attributes, whole `str()`, literal `Plan-Hash: ` in domain — Task 1.
- §4.3: port, adapter, fake for `real_path`, `is_file`, `read_bytes`; `asked` and `read` recording — Task 2.
- §4.4 steps 1-9, result keys and order, partial commit, stripped texts to git, forbidden verbs — Task 3.
- §5.1-§5.6: `U`, `E`, `F`, `DF`, `S` (17 rows, 18 bad-argument rows, unreadable plan, two edited-plan tests, forbidden
  verbs with non-vacuity), `G` (14 rows), `R` (meta-test, pure, refused, returned) — Tasks 1-5.
- §6.1 (37 rows, two Findings, names, Added) and §6.2 (60 rows, two Findings) — Task 5. §6.3 files untouched.
- §8 Review Focus: all five have their tests (see Review Focus above).
