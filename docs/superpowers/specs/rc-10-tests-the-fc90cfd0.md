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
