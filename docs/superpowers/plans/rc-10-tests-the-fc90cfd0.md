# RC.10 tests: the scripted agent commits an implement and resolves a merge: design

Card `fc90cfd0` (milestone M09 Real-code tests, story SA Foundations). Plan: Story A, Task 10 of
`docs/superpowers/plans/2026-12-09-real-code-tests.md` (commit `f649c345`, lines 446-473). Parent spec:
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (commit `f649c345`), referred to below as **RCT**.
Neither file is in this checkout's tree; read them with `git show f649c345:<path>`. RC.09 (`ScriptedAgent`, plays
`Passes`/`Answers`/`Garbles`/`Ends`, `FakeProcessLauncher(agent=...)`) has landed on this branch (commits `acbff6da`,
`9b4a6ce8`, `92195380`); its design is `docs/superpowers/specs/rc-09-tests-a-scripted-6240ade3.md`.

## 1. Goal

A real agent does work in its worktree: an `implement` commits code carrying the plan's `Plan-Hash` trailer, and a
`resolve` finishes a merge. The runs module's tests run on real `git` (RCT 5.5, lines 432-440), so the gates after
those phases (`plan_hash`, `merge_completed`) read the repository, not the result file. This card makes
`ScriptedAgent` do that work, with real `git`, when the launch's `cwd` is a repository, so Task 11 (one card through
the real code) has an agent whose `implement` passes the real gates.

Nothing in `unlit/` changes. Only `tests/fakes/scripted_agent.py` and
`tests/modules/harness/application/test_scripted_agent.py` change.

## 2. Inherited constraints

- RCT 5.4 (lines 403-430), the play table: `Passes()` "writes a schema-shaped result that passes; an `implement` also
  writes a file in `cwd` and commits it with real `git` when `cwd` is a repository, carrying the brief's `Plan-Hash`;
  a `resolve` keeps both sides and commits"; `Answers(fields)` is "as `Passes`" with other result fields;
  `Garbles(text)` writes `text`; `Ends(outcome)` writes nothing. The agent imports nothing from `tests/scenario/`.
- RCT 5.5 (lines 432-440): runs tests use real `git` in a repository in the sandbox; workflow tests keep
  `FakeGitPort`. A stateful fake of `git` is not written: the agent runs the real `git` binary.
- RCT 3.1 / 4.1 (lines 53-91, 215-228): `git` is an edge; the agent is the stand-in for the `claude` child process,
  which runs `git` itself, so the agent runs `git` with `subprocess` (plan Task 10 Step 3, line 468).
- Plan Task 10 (lines 446-473): files, the three test names, the `IMPLEMENTATION.md` file, the subject
  `feat: implement this card`, the `Plan-Hash: <## plan_hash>` trailer, "in a `cwd` that is not a repository neither
  touches `git`", commit author and date from the environment the test sets, every test under 1 s.
- Plan Global Constraints (lines 20-36) and the card's rules: no `#` comments, docstrings state the contract only, no
  wall clock in tests (`tests/architecture/test_no_wall_clock.py`), `uv run xarch where <path>` before creating a file,
  three gates green.

## 3. The brief, as the code writes it (code wins)

- Each input renders as `\n## <name>\n<body>\n` after the `# phase:`/`# role:` head
  (`unlit/modules/workflow/application/logic/prompt.py:220-221`). A section's body is the lines after its heading up
  to the next line that starts `## ` (or the end of the file), stripped.
- `## plan_hash` (`prompt.py:161`) is one line, the `docs_commit` result's `plan_hash` verbatim (8 lowercase hex,
  `gates.is_plan_hash`).
- `## conflict_files` (`prompt.py:163`) is a JSON list of repository-relative paths, indented by 2.
- `## branch` (`prompt.py:158`) is the card branch's name, verbatim.
- The real `implement` brief has the inputs `plan_path, spec_path, branch, base_branch, plan_hash`
  (`unlit/modules/workflow/application/logic/bundled_workflows.py:71`): **it has no `## card` section**. The plan's
  "`IMPLEMENTATION.md` naming the brief's card" is therefore met by naming the brief's `## branch` (the card's branch,
  which carries the card's slug and short id). This is the one place the plan and the code disagree; the commit message
  of the card says so.
- The real `resolve` brief has `branch, base_branch, merge_tip, conflict_files, verification`
  (`bundled_workflows.py:97`).
- The trailer is `TRAILER_PREFIX` (`"Plan-Hash: "`) and `with_trailer(message, digest)` of
  `unlit/modules/workflow/application/logic/docs_commit.py:26,46-55`; the agent may import them, as it already imports
  `PROMPT_INSTRUCTION` and `RESULT_HEADING`.
- What "the merge is finished" means is `MergeGateService.merge_completed_gate`
  (`unlit/modules/workflow/application/services/merge_gate_service.py:38-48`): no `MERGE_HEAD`, a clean
  `git status --porcelain --untracked-files=all`, and no touched file holding both a `<<<<<<< ` and a `>>>>>>> ` line
  (`merge_gate.has_conflict_markers`, `merge_gate.py:16`).

## 4. Observable behaviour

Everything RC.09 specified stays (its section 4). What this card adds:

### 4.1 When the agent does work

- Only a launch whose play is `Passes()` or `Answers(fields)` does work (RCT 5.4: `Answers` is "as `Passes`").
  `Garbles` and `Ends` never touch `cwd` or `git`.
- Only the phases `implement` and `resolve` do work; every other phase behaves exactly as in RC.09.
- Work is done only when `cwd` is inside a `git` work tree: `git -C <cwd> rev-parse --is-inside-work-tree` exits 0 and
  prints `true`. A `cwd` that does not exist, or is not in a repository, gets no work and no file: the launch writes
  its result and its `stdout_path` line only, as in RC.09.
- The work is done after the brief is read and the launch recorded, and **before** the result file is written. A `git`
  command that fails raises `subprocess.CalledProcessError` (its `stderr` captured) out of `play`; no result file is
  written and no `stdout_path` line is appended. A real agent that cannot commit does not report success. The two
  probes are the exception: the work-tree probe (`rev-parse --is-inside-work-tree`, which exits 128 for a missing or
  non-repository `cwd`) and the `MERGE_HEAD` probe of 4.3 (exit 1 when no merge is in progress) answer by their exit
  code and never raise.
- Every `git` command is `git -C <cwd> ...`, run with the process environment as it is (no environment of its own), so
  the author, committer and dates are what the test set (`GIT_AUTHOR_NAME`, `GIT_AUTHOR_EMAIL`, `GIT_AUTHOR_DATE`,
  `GIT_COMMITTER_*`), not the machine's clock or identity.

### 4.2 `implement`

1. Writes `cwd/IMPLEMENTATION.md` (replacing an old one) with a text that names the brief's `## branch` value (the
   literal `this card` when the brief has no `## branch` section) and the number of this launch of `implement` on this
   agent, counted from 1. The number makes the file differ on every launch, so a second `implement` of the same card
   (after a red review) still has something to commit.
2. `git add --all`: everything in the work tree is staged, not only the file the agent wrote.
3. `git commit` with the message `feat: implement this card`, and, when the brief has a non-empty `## plan_hash`
   section, that message passed through `with_trailer(message, <the section's value>)`, so the last line of the commit
   message is `Plan-Hash: <value>`, exactly as written in the brief. With no `## plan_hash` section the commit carries
   no trailer.
4. After the launch `git status --porcelain` is empty and `HEAD` is one commit further than before.

### 4.3 `resolve`

1. For each path of the JSON list in `## conflict_files` (no section, or an empty list: no file), the file
   `cwd/<path>` is rewritten keeping both sides of every conflict block: the lines between `<<<<<<< ` and `=======`
   (ours) followed by the lines between `=======` and `>>>>>>> ` (theirs); the marker lines themselves are dropped, and
   a `diff3` base section (from a `||||||| ` line to `=======`) is dropped with them. Lines outside conflict blocks are
   kept in place. A file with no markers is left as it is. Then `git add -- <path>`.
2. When a merge is in progress (`git rev-parse --verify --quiet MERGE_HEAD` exits 0), `git commit --no-edit` concludes
   it. When none is in progress, no commit is made.
3. After a resolve of a real conflict: no `MERGE_HEAD`, `git status --porcelain --untracked-files=all` empty, every
   conflict file free of marker lines and holding the lines of both sides, `HEAD` a merge commit with two parents.
   That is exactly what `merge_completed_gate` passes.
4. A listed path that does not exist raises the `FileNotFoundError` of the read, before any commit.

### 4.4 Docstrings

The module docstring, `Passes`, `Answers`, `ScriptedAgent` and `ScriptedAgent.play` state the new contract (4.1-4.3)
in contract terms only.

## 5. Tests

All in `tests/modules/harness/application/test_scripted_agent.py`, **integration tier** (`xarch where` places
`tests/modules/harness/application/` there, as in RC.09): the subject is the fake every module's integration tests run
on, it touches real disk in `SANDBOX` and runs the real `git` edge, as Task 11's runs tests will. The autouse fixture of
`tests/modules/harness/application/conftest.py` gives every test an empty `SANDBOX`.

Each test builds its repository in `SANDBOX` with real `git` through one local helper. The helper:

- sets, with `monkeypatch.setenv`, `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1`, `GIT_AUTHOR_NAME`,
  `GIT_AUTHOR_EMAIL`, `GIT_COMMITTER_NAME`, `GIT_COMMITTER_EMAIL`, and fixed `GIT_AUTHOR_DATE` / `GIT_COMMITTER_DATE`
  strings (literals, not read from the clock), so no user config (signing, default branch, conflict style) leaks in;
- runs `git init -q -b main` and one first commit in `REPO` (`SANDBOX / "repo"`, `tests/fakes/edges.py`), never in
  `SANDBOX` itself: the briefs (`SANDBOX/briefs`), the result files (`SANDBOX/results`) and the log
  (`SANDBOX/logs/stdout.log`) of `_brief` and `LOG` stay outside the work tree, so `git add --all` does not commit the
  brief and the log the agent appends after its commit does not leave `git status --porcelain` dirty. The
  outside-a-repository test uses `CWD` (`SANDBOX / "worktree"`), made as a plain folder.
- runs every `git` call of the test itself with `check=True` except the `git merge` of the resolve test, which is
  expected to exit 1 on the conflict (the test asserts that exit code, so a merge that did not conflict fails the
  test).

The briefs are written by the RC.09 helper `_brief`, extended with keyword sections (`branch`, `plan_hash`,
`conflict_files`) rendered as `prompt.py` renders them (section 3), and a phase/role of `implement`/`coder` or
`resolve`/`resolver`.

| Test | Proves |
|---|---|
| `test_a_passing_implement_commits_its_work_with_the_plan_hash` | In a repository with a stray untracked file, `Passes` on an `implement` brief with `## branch` and `## plan_hash` `ab12cd34`: `git log -1 --format=%B` has the subject `feat: implement this card` and its last line is `Plan-Hash: ab12cd34`; `git status --porcelain` is empty (the stray file committed too); `IMPLEMENTATION.md` names the branch; the commit's author is the one the test set; the result file is the passing payload. |
| `test_a_passing_implement_outside_a_repository_writes_only_its_result` | `cwd` is a folder in `SANDBOX` that is not a repository: after `Passes` on an `implement`, `cwd` holds exactly what it held before (no `IMPLEMENTATION.md`, no `.git`), and the result file and the `stdout_path` line are written. |
| `test_a_passing_resolve_keeps_both_sides_and_commits_the_merge` | A repository where `main` and a branch change the same line of `a.txt`, `git merge` left in conflict; `Passes` on a `resolve` brief whose `## conflict_files` is `["a.txt"]`: `a.txt` holds both sides' lines and no marker line; `git rev-parse --verify --quiet MERGE_HEAD` exits 1; status is empty; `git log -1 --format=%P` names two parents. |
| `test_a_second_implement_commits_again` | Two `Passes` launches of `implement` in the same repository make two commits, each with the trailer: the repeated launch of a card after a red review is not a failed `git commit`. |
| `test_an_implement_that_garbles_or_ends_leaves_the_repository_untouched` | In a repository, `Garbles` and `Ends` on `implement` leave `HEAD` and the work tree as they were. |

Every test is first seen failing (Step 2 of the plan): before the change the first, third and fourth fail on the
missing commit; the second and fifth pass before the change and guard that the new work stays inside its conditions
(they are written in the same step and must stay green after it). Each test runs under 1 s
(`--durations=5`); a repository costs `git init` plus one commit, and the resolve test a branch, two commits and a
merge.

## 6. Out of scope

- Task 11 (`tests/modules/runs/application/test_wired_card.py`, the card run through the real code), and wiring the
  agent into `tests/fakes/edges.py`'s default launcher.
- The repository template of RCT 5.5 line 439 (copied once per process for runs tests): it belongs to the runs rig.
- Work in phases other than `implement` and `resolve` (for example a `fix` or `docs` phase committing).
- Any change in `unlit/`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, the profile, a guard or
  an existing test. No row of `docs/project/engine-test-map/` names these tests; none is touched.

## 7. Risks

- The machine's git config (default branch `master`, a `merge.conflictstyle`, commit signing) leaking into a test:
  closed by `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1` and `git init -b main` in the helper, and by the
  agent dropping a `diff3` base section.
- `SANDBOX` lying inside some repository, which would make the "outside a repository" test lie: `SANDBOX` is under a
  `tempfile.mkdtemp` folder (`tests/fakes/edges.py:27`); the test asserts no `.git` appeared in `cwd`, and
  `rev-parse` decides, not a `.git` lookup.

---

# RC.10 tests: the scripted agent commits an implement and resolves a merge Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A passing `implement` of `ScriptedAgent` commits its work with the brief's `Plan-Hash` trailer, and a passing `resolve` keeps both sides of each conflict file and finishes the merge, both with the real `git`, when the launch's `cwd` is a `git` work tree.

**Architecture:** Only `tests/fakes/scripted_agent.py` (kind `fake`) and its integration test `tests/modules/harness/application/test_scripted_agent.py` change. `ScriptedAgent.play` gains one call, `_work(phase, text, cwd, number)`, made after the payload is built and before the result file is written; `_work` probes the work tree with `git rev-parse --is-inside-work-tree` and runs `_implement` or `_resolve`, which run `git -C <cwd> ...` with `subprocess` under the process environment as it is. The brief's `## <name>` sections are read by a new `_section(text, name)`; the trailer is built by `unlit`'s own `with_trailer`. A public pure function `both_sides(content)` rewrites conflict blocks. The tests build a real repository in `REPO` (`SANDBOX / "repo"`) with a fixed git identity, dates and no user config. Nothing in `unlit/` changes.

**Tech Stack:** Python 3.13, `subprocess`, `json`, the `git` binary, pytest (`monkeypatch`), `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/rc-10-tests-the-fc90cfd0.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay). The `xarch` guard `no-comments` enforces it. A Markdown `## branch` or `# phase:` inside a Python string is not a comment.
- Docstrings state the contract only: no history, implementation or comparison with `am`.
- Nothing in `unlit/` changes. Only `tests/fakes/scripted_agent.py` and `tests/modules/harness/application/test_scripted_agent.py` change. `tests/fakes/edges.py` is not changed.
- `uv run xarch where <path>` before touching a file. Already run while planning: `tests/fakes/scripted_agent.py` is kind `fake` (lives in `tests/fakes/`); the test file is integration tier, which may touch "real `git` only in a repository in the sandbox". No file is created.
- No test reads or asserts on the wall clock (`tests/architecture/test_no_wall_clock.py`): the git dates are string literals set with `monkeypatch.setenv`; no `time`/`datetime` import in either file.
- The agent imports nothing from `tests/scenario/`. It runs `git` itself with `subprocess` (it stands for the `claude` process, which runs `git` itself; RCT 3.1/4.1).
- Every `git` call of the agent is `git -C <cwd> ...`, with no `env=` of its own: author, committer and dates come from the environment the test sets.
- Never edit `architecture/unlit/unlit.yaml`, `tests/architecture/`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`, `docs/project/engine-test-map/`. Never loosen a guard, a gate or an existing test.
- Names fixed by plan Task 10: the file `IMPLEMENTATION.md`, the subject `feat: implement this card`, the trailer `Plan-Hash: <## plan_hash>`, the test names `test_a_passing_implement_commits_its_work_with_the_plan_hash`, `test_a_passing_implement_outside_a_repository_writes_only_its_result`, `test_a_passing_resolve_keeps_both_sides_and_commits_the_merge`.
- Every test runs under 1 s (`--durations=5`). Measured while planning: the slowest new test takes 0.02 s.
- The repository is public: no personal names, e-mail addresses or home paths in code, tests or commit messages (use `example.invalid`).
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Fix the code, never the profile.

## Review Focus

1. The machine's git config leaking into a test (commit signing, `init.defaultBranch=master`, `merge.conflictStyle=diff3`, a global hook). Expected: no effect; the helper sets `GIT_CONFIG_GLOBAL=/dev/null`, `GIT_CONFIG_NOSYSTEM=1` and `git init -b main`, and the agent drops a diff3 base section. Pinned by the `diff3 base dropped` case of `test_both_sides_keeps_ours_then_theirs` (Task 2) and by every repository test running under the helper.
2. A brief with no `## plan_hash` (or a brief from a workflow whose implement does not read one). Expected: a commit with the subject only, no empty `Plan-Hash: ` trailer, and `IMPLEMENTATION.md` naming `this card` when `## branch` is missing too; `Answers` does the same work as `Passes`. Pinned by `test_an_implement_without_a_plan_hash_commits_without_a_trailer` (Task 1).
3. A `resolve` launched when no merge is in progress (the conflict was already concluded, or `## conflict_files` is `[]`). Expected: no commit and no `git commit` error; the result is still written. Pinned by `test_a_resolve_with_no_merge_in_progress_commits_nothing` (Task 2).
4. A `## conflict_files` path that does not exist. Expected: `FileNotFoundError` out of `play`, the merge still in progress, no result file and no log line, so the test sees the bug of its own brief. Pinned by `test_a_resolve_naming_a_missing_file_raises_before_any_commit` (Task 2).
5. A `cwd` that does not exist at all (a worktree the run has not made yet). Expected: no `git` work, no folder made, the result and the log line written, as outside a repository. Pinned by the second launch of `test_a_passing_implement_outside_a_repository_writes_only_its_result` (Task 1). Also: a conflict file with CRLF line endings keeps them, and `=======` with trailing text outside a block is not a marker: the `crlf kept` and `no block` cases of `test_both_sides_keeps_ours_then_theirs` (Task 2).

---

### Task 1: A passing `implement` commits its work with the plan's hash

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (module docstring line 1, imports lines 2-11, constants after line 16, `Passes` lines 33-35, `Answers` lines 38-43, `ScriptedAgent` lines 63-110, new private functions before `_brief_path` at line 124)
- Test: `tests/modules/harness/application/test_scripted_agent.py` (imports lines 1-13, constants after line 18, `_brief` lines 50-70, new helpers and tests at the end)

**Interfaces:**
- Consumes (RC.09, already on the branch): `ScriptedAgent(plays=None)`, `ScriptedAgent.play(argv, cwd, stdout_path) -> Outcome`, `Passes()`, `Answers(fields)`, `Garbles(text)`, `Ends(outcome)`, the private helper `_index(lines, wanted, start=0) -> int | None` of `scripted_agent.py`; the test helpers `_brief(phase, role, *, name, schema, head, contract)`, `_read(result)`, `CWD`, `LOG`, `PASSING`, `SCHEMA`; `REPO` and `SANDBOX` of `tests/fakes/edges.py`; `with_trailer(message, digest) -> str` of `unlit/modules/workflow/application/logic/docs_commit.py`.
- Produces: in `scripted_agent.py`: constants `IMPLEMENTATION_FILE = "IMPLEMENTATION.md"`, `IMPLEMENT_SUBJECT = "feat: implement this card"`, `UNNAMED_CARD = "this card"`; private `_work(phase: str, text: str, cwd: Path, number: int) -> None`, `_implement(text: str, cwd: Path, number: int) -> None`, `_section(text: str, name: str) -> str | None`, `_in_work_tree(cwd: Path) -> bool`, `_probe(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]`, `_git(cwd: Path, *args: str) -> None`. In the test file: `_brief(..., sections: dict[str, str] | None = None)`, `_git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]` (runs in `REPO`), `_repo(monkeypatch) -> None`, `_implement(name="implement", **sections) -> tuple[list[str], Path, Path]`, constants `BRANCH`, `HASH`, `SUBJECT`, `GIT_ENV`. Task 2 uses all of them.

- [ ] **Step 1: Extend the test file's imports, constants and `_brief`**

In `tests/modules/harness/application/test_scripted_agent.py`, replace the import block head:

```python
import json
from pathlib import Path
```

with:

```python
import json
import subprocess
from pathlib import Path
```

and replace:

```python
from tests.fakes.edges import SANDBOX
```

with:

```python
from tests.fakes.edges import REPO, SANDBOX
```

After the line `RED = {"ok": False, "feedback": "red"}` add:

```python
BRANCH = "m09/task-rc-10-the-card-fc90cfd0"
HASH = "ab12cd34"
SUBJECT = "feat: implement this card"
GIT_ENV = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_AUTHOR_NAME": "Scripted Author",
    "GIT_AUTHOR_EMAIL": "author@example.invalid",
    "GIT_COMMITTER_NAME": "Scripted Committer",
    "GIT_COMMITTER_EMAIL": "committer@example.invalid",
    "GIT_AUTHOR_DATE": "2026-01-01T00:00:00+00:00",
    "GIT_COMMITTER_DATE": "2026-01-01T00:00:00+00:00",
}
```

In `_brief`, replace:

```python
           head: bool = True, contract: bool = True) -> tuple[list[str], Path, Path]:
    brief = SANDBOX / "briefs" / f"{name}.txt"
    result = SANDBOX / "results" / name / "result.json"
    parts = ["# Reviewer\n\nYou review one change.", "## Process safety\n\nSignal only a process you started."]
    if head:
        parts.append(f"# phase: {phase}\n# role: {role}\n\n## spec_path\ndocs/spec.md")
```

with (the sections render as `prompt.py` renders an input: `\n## <name>\n<body>\n`):

```python
           head: bool = True, contract: bool = True, sections: dict[str, str] | None = None) -> tuple[list[str], Path, Path]:
    brief = SANDBOX / "briefs" / f"{name}.txt"
    result = SANDBOX / "results" / name / "result.json"
    parts = ["# Reviewer\n\nYou review one change.", "## Process safety\n\nSignal only a process you started."]
    if head:
        inputs = "".join(f"\n## {key}\n{body}\n" for key, body in (sections or {}).items())
        parts.append(f"# phase: {phase}\n# role: {role}\n\n## spec_path\ndocs/spec.md\n{inputs}")
```

- [ ] **Step 2: Write the failing tests**

Append to the end of `tests/modules/harness/application/test_scripted_agent.py`:

```python


def _git(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=check)


def _repo(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in GIT_ENV.items():
        monkeypatch.setenv(key, value)
    REPO.mkdir()
    _git("init", "-q", "-b", "main")
    (REPO / "a.txt").write_text("base\n", encoding="utf-8")
    _git("add", "--all")
    _git("commit", "-q", "-m", "first")


def _implement(name: str = "implement", **sections: str) -> tuple[list[str], Path, Path]:
    return _brief("implement", "coder", name=name, sections=sections)


def test_a_passing_implement_commits_its_work_with_the_plan_hash(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    (REPO / "stray.txt").write_text("left by the agent\n", encoding="utf-8")
    argv, _, result = _implement(branch=BRANCH, plan_hash=HASH)

    outcome = ScriptedAgent().play(argv, REPO, LOG)

    message = _git("log", "-1", "--format=%B").stdout.strip().splitlines()
    assert (message[0], message[-1]) == (SUBJECT, f"Plan-Hash: {HASH}")
    assert _git("status", "--porcelain", "--untracked-files=all").stdout == ""
    assert _git("ls-files").stdout.split() == ["IMPLEMENTATION.md", "a.txt", "stray.txt"]
    assert BRANCH in (REPO / "IMPLEMENTATION.md").read_text(encoding="utf-8")
    assert _git("log", "-1", "--format=%an <%ae> %at").stdout.strip() == (
        "Scripted Author <author@example.invalid> 1767225600"
    )
    assert _git("rev-list", "--count", "HEAD").stdout.strip() == "2"
    assert (_read(result), outcome) == (PASSING, Outcome(argv, 0, False, 0.0, LOG))


def test_a_passing_implement_outside_a_repository_writes_only_its_result() -> None:
    CWD.mkdir()
    (CWD / "notes.txt").write_text("kept\n", encoding="utf-8")
    argv, _, result = _implement(branch=BRANCH, plan_hash=HASH)
    agent = ScriptedAgent()

    agent.play(argv, CWD, LOG)
    agent.play(argv, SANDBOX / "missing", LOG)

    assert sorted(path.name for path in CWD.iterdir()) == ["notes.txt"]
    assert not (SANDBOX / "missing").exists()
    assert _read(result) == PASSING
    assert LOG.read_text(encoding="utf-8") == "scripted agent: implement passes\n" * 2


def test_a_second_implement_commits_again(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    argv, _, _ = _implement(branch=BRANCH, plan_hash=HASH)
    agent = ScriptedAgent()

    agent.play(argv, REPO, LOG)
    agent.play(argv, REPO, LOG)

    bodies = _git("log", "-2", "--format=%B%x00").stdout.split("\0")[:2]
    assert [body.strip().splitlines()[-1] for body in bodies] == [f"Plan-Hash: {HASH}"] * 2
    assert _git("rev-list", "--count", "HEAD").stdout.strip() == "3"
    assert _git("status", "--porcelain").stdout == ""


def test_an_implement_that_garbles_or_ends_leaves_the_repository_untouched(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    argv, _, _ = _implement(branch=BRANCH, plan_hash=HASH)
    head = _git("rev-parse", "HEAD").stdout
    agent = ScriptedAgent({"implement": [Garbles("not json {"), Ends(Outcome(argv, 1, False, 0.0, LOG))]})

    agent.play(argv, REPO, LOG)
    agent.play(argv, REPO, LOG)

    assert _git("rev-parse", "HEAD").stdout == head
    assert _git("status", "--porcelain", "--untracked-files=all").stdout == ""
    assert not (REPO / "IMPLEMENTATION.md").exists()


def test_an_implement_without_a_plan_hash_commits_without_a_trailer(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    argv, _, result = _implement()

    ScriptedAgent({"implement": [Answers({"feedback": "done"})]}).play(argv, REPO, LOG)

    assert _git("log", "-1", "--format=%B").stdout.strip() == SUBJECT
    assert "this card" in (REPO / "IMPLEMENTATION.md").read_text(encoding="utf-8")
    assert _read(result) == {"ok": True, "feedback": "done"}
```

Notes for the engineer: `1767225600` is `2026-01-01T00:00:00+00:00` as a Unix timestamp (`%at` is used because `%aI` prints `Z` or `+00:00` depending on the git version). `REPO`, the briefs (`SANDBOX/briefs`), the results (`SANDBOX/results`) and `LOG` (`SANDBOX/logs/stdout.log`) are siblings, so the brief and the log never land in the work tree. The autouse fixture of `tests/modules/harness/application/conftest.py` gives each test an empty `SANDBOX`, so `REPO.mkdir()` and `CWD.mkdir()` never find an old folder.

- [ ] **Step 3: Run the new tests to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py -k "implement"`
Expected: 3 FAIL, 2 PASS. `test_a_passing_implement_commits_its_work_with_the_plan_hash` fails on `message[0]` being `first` (no commit made); `test_a_second_implement_commits_again` fails on the trailer list (the bodies are `first` only); `test_an_implement_without_a_plan_hash_commits_without_a_trailer` fails on the subject. `test_a_passing_implement_outside_a_repository_writes_only_its_result` and `test_an_implement_that_garbles_or_ends_leaves_the_repository_untouched` PASS: they guard that the new work stays inside its conditions and must stay green after Step 5.

- [ ] **Step 4: Write the module docstring, imports, constants and play docstrings**

In `tests/fakes/scripted_agent.py`, replace line 1 and the imports:

```python
"""The agent a launch plays in the test's own process: it reads the brief its `argv` names and writes a result."""
import json
import re
from collections.abc import Mapping, Sequence
```

with:

```python
"""The agent a launch plays in the test's own process: it reads the brief its `argv` names, does a passing `implement`'s
work with real `git` when its `cwd` is a `git` work tree, and writes a result."""
import json
import re
import subprocess
from collections.abc import Mapping, Sequence
```

Replace:

```python
from unlit.modules.workflow.application.logic.brief import RESULT_HEADING
```

with:

```python
from unlit.modules.workflow.application.logic.brief import RESULT_HEADING
from unlit.modules.workflow.application.logic.docs_commit import with_trailer
```

Before the line `PATH_LINE = "When you are done, write your result as valid JSON to exactly this path:"` add:

```python
IMPLEMENTATION_FILE = "IMPLEMENTATION.md"
"""The file a passing `implement` writes in its `cwd` before it commits."""

IMPLEMENT_SUBJECT = "feat: implement this card"
"""The subject of the commit a passing `implement` makes."""

UNNAMED_CARD = "this card"
"""What `IMPLEMENTATION.md` names when the brief has no `## branch` section."""

```

Replace the `Passes` docstring:

```python
    """Write the passing payload of the brief's schema and exit 0."""
```

with:

```python
    """Write the passing payload of the brief's schema and exit 0; in a `cwd` that is a `git` work tree an `implement`
    first commits its work (see `ScriptedAgent.play`)."""
```

Replace the `Answers` docstring:

```python
    """Write the passing payload with each key of `fields` set to its value, and exit 0; a key the schema lacks raises
    `KeyError`."""
```

with:

```python
    """Write the passing payload with each key of `fields` set to its value, and exit 0; a key the schema lacks raises
    `KeyError` before any work. An `implement` does the same work as with `Passes`."""
```

In the `ScriptedAgent` class docstring replace:

```python
    once they run out, and a phase with no plays passes. `launches` lists every launch played, in order.
    """
```

with:

```python
    once they run out, and a phase with no plays passes. `launches` lists every launch played, in order. A passing
    `implement` (`Passes` or `Answers`) whose `cwd` is a `git` work tree does its work there with the real `git`, under
    the process environment as it is.
    """
```

In the `play` docstring replace:

```python
        missing brief file raises `FileNotFoundError`; a schema property the agent cannot fill raises `ValueError`.
        """
```

with:

```python
        missing brief file raises `FileNotFoundError`; a schema property the agent cannot fill raises `ValueError`.

        Before its result is written, a `Passes` or `Answers` launch whose phase is `implement` and whose `cwd` is
        inside a `git` work tree does that phase's work there: it writes `IMPLEMENTATION.md` naming the brief's
        `## branch` (`this card` without one) and the number of this `implement` launch, counted from 1, stages
        everything and commits `feat: implement this card`, with the trailer `Plan-Hash: <## plan_hash>` when the brief
        has a non-empty `## plan_hash`. A `git` command that fails raises `subprocess.CalledProcessError`, and then no
        result file and no `stdout_path` line are written. A `cwd` outside a work tree, or missing, gets no work.
        """
```

- [ ] **Step 5: Do the work in `play` and write the helpers**

In `ScriptedAgent.play`, replace:

```python
        if isinstance(chosen, Garbles):
            content, verb = chosen.text, "garbles"
        elif isinstance(chosen, Answers):
            content, verb = json.dumps(_answered(passing_payload(schema), chosen.fields, phase)), "answers"
        else:
            content, verb = json.dumps(passing_payload(schema)), "passes"
```

with (the payload is built first, so a misspelt `Answers` key raises before any commit):

```python
        if isinstance(chosen, Garbles):
            content, verb = chosen.text, "garbles"
        else:
            if isinstance(chosen, Answers):
                content, verb = json.dumps(_answered(passing_payload(schema), chosen.fields, phase)), "answers"
            else:
                content, verb = json.dumps(passing_payload(schema)), "passes"
            _work(phase, text, cwd, launch + 1)
```

(`launch` is already the count of earlier launches of this phase, so `launch + 1` is this launch's number, counted from 1.)

Directly before `def _brief_path(argv: Sequence[str]) -> Path:` add:

```python
def _work(phase: str, text: str, cwd: Path, number: int) -> None:
    """Do the work of the `number`-th launch of `phase` in `cwd` when `phase` is `implement` and `cwd` is a `git` work
    tree; nothing otherwise."""
    if phase != "implement" or not _in_work_tree(cwd):
        return
    _implement(text, cwd, number)


def _implement(text: str, cwd: Path, number: int) -> None:
    """Write `IMPLEMENTATION.md`, stage everything and commit, with the brief's `Plan-Hash` trailer when it has one."""
    card = _section(text, "branch") or UNNAMED_CARD
    (cwd / IMPLEMENTATION_FILE).write_text(f"Implementation of {card}, launch {number}.\n", encoding="utf-8")
    _git(cwd, "add", "--all")
    digest = _section(text, "plan_hash")
    _git(cwd, "commit", "-q", "-m", with_trailer(IMPLEMENT_SUBJECT, digest) if digest else IMPLEMENT_SUBJECT)


def _section(text: str, name: str) -> str | None:
    """The stripped body of the brief's first `## <name>` section, up to the next line starting `## `; `None` when the
    brief has no such section."""
    lines = text.splitlines()
    heading = _index(lines, f"## {name}")
    if heading is None:
        return None
    end = next((i for i in range(heading + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[heading + 1:end]).strip()


def _in_work_tree(cwd: Path) -> bool:
    """Whether `cwd` is inside a `git` work tree; a missing `cwd` is not."""
    probe = _probe(cwd, "rev-parse", "--is-inside-work-tree")
    return probe.returncode == 0 and probe.stdout.strip() == "true"


def _probe(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    """`git -C <cwd> <args>`, answered by its exit code; it never raises on a non-zero exit."""
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=False)


def _git(cwd: Path, *args: str) -> None:
    """`git -C <cwd> <args>`; a non-zero exit raises `subprocess.CalledProcessError` with its output captured."""
    subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True)


```

Why each piece: `git add --all` stages the agent's whole work tree (spec 4.2.2), so the stray file of the first test is committed too; `with_trailer` is `unlit`'s own, so the trailer is exactly what the `plan_hash` gate reads; the launch number makes `IMPLEMENTATION.md` differ on each launch, so a second `implement` has something to commit (an unchanged tree would make `git commit` exit 1).

- [ ] **Step 6: Run the file's tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py --durations=5`
Expected: all pass (19 tests), none over 1 s.

- [ ] **Step 7: Gates**

Run: `timeout 600 uv run pytest -q`, `uv run ruff check`, `timeout 300 uv run xarch check --strict`
Expected: all green; `xarch` prints `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "tests: the scripted agent commits a passing implement with the plan's hash" -m "A passing implement in a cwd that is a git work tree writes IMPLEMENTATION.md, stages everything and commits
'feat: implement this card' with the brief's Plan-Hash trailer, using the real git under the test's environment.
The real implement brief has no '## card' section, so IMPLEMENTATION.md names the brief's '## branch' (the card's
branch) in place of the card."
```

(Add the `Plan-Hash:` trailer of this card's plan and the attribution trailer your harness requires, as on every commit of this branch.)

---

### Task 2: A passing `resolve` keeps both sides and finishes the merge

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (module docstring, `Passes`, `Answers`, `ScriptedAgent` and `play` docstrings; `_work`; new `_resolve` and `both_sides` after `_implement`)
- Test: `tests/modules/harness/application/test_scripted_agent.py` (the `tests.fakes.scripted_agent` import line; new helpers and tests at the end)

**Interfaces:**
- Consumes (Task 1): `_work(phase, text, cwd, number)`, `_section(text, name) -> str | None`, `_probe(cwd, *args) -> subprocess.CompletedProcess[str]`, `_git(cwd, *args) -> None` of `scripted_agent.py`; the test helpers `_git(*args, check=True)`, `_repo(monkeypatch)`, `_brief(..., sections=...)`, `_read`, `BRANCH`, `PASSING`, `LOG`, `REPO`.
- Produces: public `both_sides(content: str) -> str` and private `_resolve(text: str, cwd: Path) -> None` in `scripted_agent.py`; test helpers `_conflict(monkeypatch) -> None` and `_resolve_brief(files: list[str]) -> tuple[list[str], Path, Path]`. Task 11 (a later card) relies on `ScriptedAgent` passing `merge_completed_gate` after a `resolve`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/harness/application/test_scripted_agent.py` replace:

```python
from tests.fakes.scripted_agent import AgentLaunch, Answers, Ends, Garbles, Passes, ScriptedAgent
```

with:

```python
from tests.fakes.scripted_agent import AgentLaunch, Answers, Ends, Garbles, Passes, ScriptedAgent, both_sides
```

Append to the end of the file:

```python


def _conflict(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    _git("switch", "-q", "-c", "side")
    (REPO / "a.txt").write_text("theirs\n", encoding="utf-8")
    _git("commit", "-q", "-am", "theirs")
    _git("switch", "-q", "main")
    (REPO / "a.txt").write_text("ours\n", encoding="utf-8")
    _git("commit", "-q", "-am", "ours")
    assert _git("merge", "-q", "side", check=False).returncode == 1


def _resolve_brief(files: list[str]) -> tuple[list[str], Path, Path]:
    return _brief("resolve", "resolver", name="resolve",
                  sections={"branch": BRANCH, "conflict_files": json.dumps(files, indent=2)})


def test_a_passing_resolve_keeps_both_sides_and_commits_the_merge(monkeypatch: pytest.MonkeyPatch) -> None:
    _conflict(monkeypatch)
    argv, _, result = _resolve_brief(["a.txt"])

    ScriptedAgent().play(argv, REPO, LOG)

    assert (REPO / "a.txt").read_text(encoding="utf-8") == "ours\ntheirs\n"
    assert _git("rev-parse", "--verify", "--quiet", "MERGE_HEAD", check=False).returncode == 1
    assert _git("status", "--porcelain", "--untracked-files=all").stdout == ""
    assert len(_git("log", "-1", "--format=%P").stdout.split()) == 2
    assert _read(result) == PASSING


def test_a_resolve_with_no_merge_in_progress_commits_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    _repo(monkeypatch)
    head = _git("rev-parse", "HEAD").stdout
    argv, _, result = _resolve_brief([])

    ScriptedAgent().play(argv, REPO, LOG)

    assert _git("rev-parse", "HEAD").stdout == head
    assert _read(result) == PASSING


def test_a_resolve_naming_a_missing_file_raises_before_any_commit(monkeypatch: pytest.MonkeyPatch) -> None:
    _conflict(monkeypatch)
    argv, _, result = _resolve_brief(["gone.txt"])

    with pytest.raises(FileNotFoundError):
        ScriptedAgent().play(argv, REPO, LOG)

    assert _git("rev-parse", "--verify", "--quiet", "MERGE_HEAD", check=False).returncode == 0
    assert (result.exists(), LOG.exists()) == (False, False)


@pytest.mark.parametrize("content, kept", [
    pytest.param("a\n<<<<<<< HEAD\nours\n=======\ntheirs\n>>>>>>> side\nz\n", "a\nours\ntheirs\nz\n", id="merge style"),
    pytest.param("<<<<<<< HEAD\nours\n||||||| base\nold\n=======\ntheirs\n>>>>>>> side\n", "ours\ntheirs\n", id="diff3 base dropped"),
    pytest.param("<<<<<<< HEAD\r\nours\r\n=======\r\ntheirs\r\n>>>>>>> side\r\n", "ours\r\ntheirs\r\n", id="crlf kept"),
    pytest.param("plain\n======= not a marker\n", "plain\n======= not a marker\n", id="no block"),
])
def test_both_sides_keeps_ours_then_theirs(content: str, kept: str) -> None:
    assert both_sides(content) == kept
```

`_conflict` asserts the merge exits 1, so a merge that did not conflict fails the test instead of passing it vacuously.

- [ ] **Step 2: Run the new tests to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py`
Expected: collection ERROR, `ImportError: cannot import name 'both_sides' from 'tests.fakes.scripted_agent'`. That is the RED of `test_both_sides_keeps_ours_then_theirs`. To see the resolve tests' own RED, temporarily add `def both_sides(content: str) -> str: return content` at the end of `tests/fakes/scripted_agent.py` and run again: `test_a_passing_resolve_keeps_both_sides_and_commits_the_merge` fails on the content of `a.txt` (it still holds the markers), `test_a_resolve_naming_a_missing_file_raises_before_any_commit` fails with `DID NOT RAISE`, `test_a_resolve_with_no_merge_in_progress_commits_nothing` passes (it guards that a resolve with nothing to conclude stays quiet), and of the `both_sides` cases only `no block` passes. Remove the temporary stub before Step 3.

- [ ] **Step 3: Write `_resolve` and `both_sides`, and route `resolve` in `_work`**

In `tests/fakes/scripted_agent.py` replace `_work`:

```python
def _work(phase: str, text: str, cwd: Path, number: int) -> None:
    """Do the work of the `number`-th launch of `phase` in `cwd` when `phase` is `implement` and `cwd` is a `git` work
    tree; nothing otherwise."""
    if phase != "implement" or not _in_work_tree(cwd):
        return
    _implement(text, cwd, number)
```

with:

```python
def _work(phase: str, text: str, cwd: Path, number: int) -> None:
    """Do the work of the `number`-th launch of `phase` in `cwd` when `phase` is `implement` or `resolve` and `cwd` is a
    `git` work tree; nothing otherwise."""
    if phase not in ("implement", "resolve") or not _in_work_tree(cwd):
        return
    if phase == "implement":
        _implement(text, cwd, number)
    else:
        _resolve(text, cwd)
```

Directly after the `_implement` function (before `def _section`) add:

```python
def _resolve(text: str, cwd: Path) -> None:
    """Keep both sides of each file of `## conflict_files`, stage it, and conclude a merge in progress."""
    listed = _section(text, "conflict_files")
    for path in json.loads(listed) if listed else []:
        target = cwd / path
        target.write_text(both_sides(target.read_text(encoding="utf-8")), encoding="utf-8")
        _git(cwd, "add", "--", path)
    if _probe(cwd, "rev-parse", "--verify", "--quiet", "MERGE_HEAD").returncode == 0:
        _git(cwd, "commit", "-q", "--no-edit")


def both_sides(content: str) -> str:
    """`content` with every conflict block replaced by its ours lines followed by its theirs lines.

    A block runs from a line starting `<<<<<<< ` to a line starting `>>>>>>> `; its `=======` line splits ours from
    theirs, and a diff3 base (from a line starting `||||||| ` to the `=======` line) is dropped with the marker lines.
    Every other line, its line ending included, is kept in place; text with no block comes back as it is."""
    kept: list[str] = []
    part = "outside"
    for line in content.splitlines(keepends=True):
        if line.startswith("<<<<<<< "):
            part = "ours"
        elif part != "outside" and line.startswith("||||||| "):
            part = "base"
        elif part != "outside" and line.rstrip("\r\n") == "=======":
            part = "theirs"
        elif part == "theirs" and line.startswith(">>>>>>> "):
            part = "outside"
        elif part != "base":
            kept.append(line)
    return "".join(kept)


```

Why: `merge_completed_gate` (`unlit/modules/workflow/application/services/merge_gate_service.py:38-48`) passes when there is no `MERGE_HEAD`, `git status --porcelain --untracked-files=all` is clean, and no touched file has both a `<<<<<<< ` and a `>>>>>>> ` line; `git commit --no-edit` during a merge makes the two-parent merge commit with git's own message. A read of a missing listed file raises `FileNotFoundError` before any commit.

- [ ] **Step 4: Update the docstrings to the whole contract**

In `tests/fakes/scripted_agent.py`, replace the module docstring:

```python
"""The agent a launch plays in the test's own process: it reads the brief its `argv` names, does a passing `implement`'s
work with real `git` when its `cwd` is a `git` work tree, and writes a result."""
```

with:

```python
"""The agent a launch plays in the test's own process: it reads the brief its `argv` names, does a passing `implement`'s
or `resolve`'s work with real `git` when its `cwd` is a `git` work tree, and writes a result."""
```

Replace the `Passes` docstring:

```python
    """Write the passing payload of the brief's schema and exit 0; in a `cwd` that is a `git` work tree an `implement`
    first commits its work (see `ScriptedAgent.play`)."""
```

with:

```python
    """Write the passing payload of the brief's schema and exit 0; in a `cwd` that is a `git` work tree an `implement`
    first commits its work and a `resolve` first finishes the merge (see `ScriptedAgent.play`)."""
```

Replace in the `Answers` docstring:

```python
    `KeyError` before any work. An `implement` does the same work as with `Passes`."""
```

with:

```python
    `KeyError` before any work. An `implement` or a `resolve` does the same work as with `Passes`."""
```

Replace in the `ScriptedAgent` class docstring:

```python
    once they run out, and a phase with no plays passes. `launches` lists every launch played, in order. A passing
    `implement` (`Passes` or `Answers`) whose `cwd` is a `git` work tree does its work there with the real `git`, under
    the process environment as it is.
    """
```

with:

```python
    once they run out, and a phase with no plays passes. `launches` lists every launch played, in order. A passing
    `implement` or `resolve` (`Passes` or `Answers`) whose `cwd` is a `git` work tree does its work there with the real
    `git`, under the process environment as it is.
    """
```

Replace the second paragraph of the `play` docstring:

```python
        Before its result is written, a `Passes` or `Answers` launch whose phase is `implement` and whose `cwd` is
        inside a `git` work tree does that phase's work there: it writes `IMPLEMENTATION.md` naming the brief's
        `## branch` (`this card` without one) and the number of this `implement` launch, counted from 1, stages
        everything and commits `feat: implement this card`, with the trailer `Plan-Hash: <## plan_hash>` when the brief
        has a non-empty `## plan_hash`. A `git` command that fails raises `subprocess.CalledProcessError`, and then no
        result file and no `stdout_path` line are written. A `cwd` outside a work tree, or missing, gets no work.
        """
```

with:

```python
        Before its result is written, a `Passes` or `Answers` launch whose phase is `implement` or `resolve` and whose
        `cwd` is inside a `git` work tree does that phase's work there. An `implement` writes `IMPLEMENTATION.md` naming
        the brief's `## branch` (`this card` without one) and the number of this `implement` launch, counted from 1,
        stages everything and commits `feat: implement this card`, with the trailer `Plan-Hash: <## plan_hash>` when the
        brief has a non-empty `## plan_hash`. A `resolve` rewrites each file of the JSON list in `## conflict_files`
        keeping both sides of every conflict block (ours, then theirs; marker lines and a diff3 base dropped), stages
        it, and commits with `--no-edit` when a merge is in progress; a listed file that does not exist raises
        `FileNotFoundError`. A `git` command that fails raises `subprocess.CalledProcessError`, and then no result file
        and no `stdout_path` line are written. A `cwd` outside a work tree, or missing, gets no work.
        """
```

- [ ] **Step 5: Run the file's tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/harness/application/test_scripted_agent.py --durations=5`
Expected: 26 passed, none over 1 s (measured while planning: 0.02 s at most).

- [ ] **Step 6: Gates**

Run: `timeout 600 uv run pytest -q`, `uv run ruff check`, `timeout 300 uv run xarch check --strict`
Expected: all green; `xarch` prints `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "tests: the scripted agent commits an implement and resolves a merge" -m "A passing resolve in a git work tree keeps both sides of each file of '## conflict_files' (ours then theirs, a
diff3 base dropped), stages it and concludes a merge in progress with 'git commit --no-edit', so merge_completed_gate
passes; with no merge in progress it commits nothing, and a listed file that does not exist raises FileNotFoundError."
```

(Add the `Plan-Hash:` trailer of this card's plan and the attribution trailer your harness requires.)

---

## Self-review against the spec

- Spec 4.1 (only `Passes`/`Answers`, only `implement`/`resolve`, only in a work tree, work before the result, failing git raises, probes never raise, `git -C`, no env of its own): `_work`, `_probe`, `_git` (Tasks 1-2); pinned by the outside-a-repository test (non-repository and missing `cwd`), the garbles-or-ends test, the `Answers` test, the missing-file test (no result, no log line).
- Spec 4.2 (`IMPLEMENTATION.md` naming `## branch` or `this card` and the launch number; `git add --all`; subject and `with_trailer`; clean status, HEAD one further): Task 1 `_implement`; pinned by the first, second and no-plan-hash tests.
- Spec 4.3 (both sides, diff3 base dropped, `git add -- <path>`, `--no-edit` only when `MERGE_HEAD`, gate-passing state, missing path raises before commit): Task 2 `_resolve`, `both_sides`; pinned by the resolve, no-merge, missing-file and `both_sides` tests.
- Spec 4.4 (docstrings): Task 1 Step 4, Task 2 Step 4.
- Spec 5 (the five named tests, the helper's env vars, `git init -q -b main` in `REPO`, `CWD` plain folder, the merge's exit 1 asserted, `_brief` extended with sections, integration tier, < 1 s): Tasks 1-2. Four tests beyond the table pin the Review Focus.
- Spec 6 (out of scope): no task touches `unlit/`, `edges.py`, Task 11 files, the test map or the frozen folders.
- Spec 3 deviation (no `## card` in the real implement brief, so `## branch` is named): written in the Task 1 commit body.
- Placeholders: none; every code step carries its code. Names checked across tasks: `_work`, `_implement`, `_resolve`, `_section`, `_probe`, `_git`, `both_sides`, `IMPLEMENTATION_FILE`, `IMPLEMENT_SUBJECT`, `UNNAMED_CARD` in the agent; `_git`, `_repo`, `_implement`, `_conflict`, `_resolve_brief`, `BRANCH`, `HASH`, `SUBJECT`, `GIT_ENV` in the test file. (The test file's `_git`/`_implement` are its own helpers, distinct from the agent's private functions of the same names.)
- Verified while planning: the final code of both tasks was applied to this checkout, the 26 tests of the file passed in 0.14 s, the full `uv run pytest -q` passed (16043 tests), `uv run ruff check` passed, `uv run xarch check --strict` printed `OK: no violations`; with the RC.09 agent and a `both_sides` stub the RED of each task was exactly as written in its Step 3 / Step 2; the change was then reverted, so the engineer starts from the RC.09 state.
<!-- task-pipeline: validated -->
