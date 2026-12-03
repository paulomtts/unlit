# 03.4.1.3 workflow: the stale base and the repository lock — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring over `am`'s stale-base fast-forward and the repository git lock: the port `RepositoryLock` (with its error and fake, no adapter), the pure rule `checkout_of`, `StaleBaseService.fast_forward_base`, and `WorktreeService` holding the lock and gaining `fast_forward` / `base_fast_forwarded`, with every test of §5 and every map of §6.

**Architecture:** Pure rule in `application/logic/worktree.py`; the lock is a `Protocol` in `application/ports/repository_lock.py` whose only implementation in this card is `tests/fakes/fake_repository_lock.py`; the sequence is a new service `StaleBaseService` that `WorktreeService` builds and calls. Every service test runs over `FakeGitPort` with `FakeRepositoryLock(journal=git.calls)` so one list shows git argvs and lock events interleaved. The git tier proves what each stale-base command does to a real repository.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`; real `git` (2.56) in the git tier only.

**Spec:** `docs/superpowers/specs/03-4-1-3-workflow-the-217474fe.md` (copied in full below, under "The spec").

## Where this plan departs from the spec's letter, and why

1. **Card ids in Findings are the 8-hex ids.** `tests/architecture/test_findings_name_their_closing.py` only accepts
   ``Closed by card `<8 hex>` ``. Card 03.4.3.2 ("harness: holding a project lock") is `5c5fda84`; card 03.4.1.5
   ("docs_commit, backfilling the trailer and retiring a stale branch") is `9f7e3355`. Both are written as
   ``card `5c5fda84` (03.4.3.2)`` in prose and ``Closed by card `5c5fda84`.`` as the last sentence of a Finding.
2. **`test_stale_base.md` Finding 3 ends ``Milestone 4, the maintainer's call.``** — the meta-test's accepted form of
   "the maintainer's call".
3. **`SB` gets a row 17**, `a failing status under the lock propagates and releases the lock`, so Review Focus 5 covers
   `status` as well as `worktree list`.
4. **`S` row 28's id has no apostrophe**: `another repositorys lock never blocks this one`, like the existing
   `... surfaces gits failure` ids.
5. **`S` rows 22–25 and 29 script origin as resolving** (`PROBE` answers `NEW`), as a repository behind origin really
   does; the worktree is then cut from and counted against `origin/main`.
6. **`test_stale_base.md` gains an `## Added` section** listing the `SB` rows and `G` rows that have no `am` test behind
   them (the README's layout allows it).
7. **`R`'s lock-case replay keeps the lock journal apart from `git.calls`** (`FakeRepositoryLock()` with its own
   journal), so the existing replay's comparison of `git.calls` with the recorded `git_calls` stays pure git.
8. **`WorktreeService` takes `stale_base: StaleBaseService` as a fourth constructor argument** instead of building it
   (§4.6 says it builds its own): `xarch check --strict` allows only `bootstrap/` to build a service
   (`parts.services.holds.classes.built_by`). Tests pass `StaleBaseService(git, lock)` over the same fakes.

## Global Constraints

- Gates, all green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` excepted).
- Docstrings state the contract only: not history, implementation, or a comparison with `am`.
- `tests/scenario/` and `/home/mtts/Code/agent-manager-pin` are read, never edited, never imported.
- Never loosen the profile, a guard, a gate or an existing test; nothing skipped or xfailed; no wall clock, no sleeping.
- No text a person, agent or repository sees names `am`, `brd`, `AM_` or `am-key:`. The only new message is the fake's: `the git lock of <repo> is held by another holder`.
- Test ids of table rows carry no comma.
- `uv run xarch where <path>` before every new file (all new paths of this plan were checked).
- Line length 140 (`ruff.toml`); parametrize names as one comma-separated string, values a list of tuples / `pytest.param`.
- No deviation from `am` is decided here; an obvious defect found while implementing is fixed and gets a section in `docs/project/engine-deviations.md`.
- Never run a process-killing command by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. Another writer moves the local base between the ancestor check and the lock: the compare-and-swap `update-ref` refuses and the step answers `False` with the lock released — `SB` row 11 (Task 2) and the `G` row `update-ref with a wrong old value is refused and main stays` (Task 4).
2. Only an untracked file in the checked-out base: it counts as dirty, no merge — `SB` row 6 (Task 2) and the `G` row `status with an untracked file prints it` (Task 4).
3. The lock times out in the stale base rather than the add: `RepositoryLockTimeoutError` leaves `ensure` before the origin probe — `S` row 29 (Task 3).
4. The base is checked out in a linked worktree at a path with a space: `status` and `merge` run `-C` that path, not the repository — `SB` row 3 (Task 2).
5. `worktree list` or `status` fails under the lock: the `GitError` propagates as that object and `["unlock", repo]` is the last journal entry — `SB` rows 14 and 17 (Task 2).

Also pinned, because a natural implementation gets it wrong: `FakeRepositoryLock(journal=[])` must keep **that** empty list (a `journal or []` would silently drop every lock event from `git.calls`) — `PL::test_holding_journals_the_lock_and_its_release` (Task 2).

---

# The spec

# Card 03.4.1.3 — workflow: the stale base and the repository lock

Card `217474fe`, story S1 of milestone 4. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below **M4**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below **P3**), sections 5 to 7. The previous card of the
story, `175188b8` (`docs/superpowers/specs/03-4-1-2-workflow-175188b8.md`, below **C2**), brought `GitPort`, `GitCli`,
`FakeGitPort` and `WorktreeService.ensure` and is the model for shape and maps.

## 1. What this card delivers

The rest of `am`'s `src/agent_manager/steps/worktree.py` at `74cc2a0`: `_ok`, `_checkout_of`, `fast_forward_base`
(l. 202-245), the repository lock (`_REPO_LOCKS`, `_REPO_LOCKS_GUARD`, `_repo_lock`, `git_lock`, l. 248-288), and in
`ensure` the `fast_forward` parameter, the lock around the re-check and the `worktree add`, and the `base_fast_forwarded`
result key (l. 297-398). It delivers:

- the port `RepositoryLock` (hold a repository's git lock around a block), its error `RepositoryLockTimeoutError`
  (domain) and its fake `FakeRepositoryLock`; **no adapter** (§3, the design call);
- the pure rule `checkout_of` in `application/logic/worktree.py`;
- the sequence `StaleBaseService.fast_forward_base` in a new `application/services/stale_base_service.py`;
- `WorktreeService` taking the lock and gaining `fast_forward` and `base_fast_forwarded`;
- the 9 tests of `am`'s `tests/steps/test_stale_base.py` mapped in a new `docs/project/engine-test-map/test_stale_base.md`;
- the 9 `stale_base` cases of `tests/scenario/recordings/seams/steps.json` mapped in a new
  `docs/project/engine-test-map/steps_seam_stale_base.md`;
- the 15 rows of `test_worktree.md` and the 8 rows of `steps_seam_worktree.md` that C2 left to this card, each replaced
  by the test that proves it or kept `left` with a new reason; 2 of those 8 seam cases replayed.

The behaviour is `am`'s. No deviation is decided by this spec (the race noted in §8 item 1 is a Finding left to the
maintainer). An implementer who finds an obvious defect fixes it and writes a section of
`docs/project/engine-deviations.md` (CLAUDE.md, "Rules for every card"), naming the recorded case it differs from.

## 2. Inherited constraints

- Code comes over as it is; a move may reshape layout, never behaviour (card text; P3 §5, P3 §6).
- Pure rules go to `application/logic/` or `domain/`; anything touching git, files, processes or locks goes behind a
  port in `application/ports/`; the sequence is a service (M4 §3 l. 55-66). `uv run xarch where <path>` before every
  new file, source or test (all paths of §3 were checked).
- A port lands with its first user (M4 §3 l. 74-75): `StaleBaseService` and `WorktreeService` name `RepositoryLock`.
- The repository lock is a `ProcessLock` of the `harness` module, reached by `workflow` only through `harness`'s
  `contract/`, by a port of `workflow` with an adapter over `harness`'s controller; adding that use case to `harness`
  is the card "harness: hold a project lock" (M4 §5 l. 96-109, M4 §8 l. 148), card 03.4.3.2.
- Tests in the tier their folder gives, in that tier's shape, no private names, nothing skipped or xfailed, no wall
  clock and no sleeping (M4 §6 l. 120-122, M4 §7 l. 128-131; P3 §7; `docs/project/testing.md`).
- One map per `am` test file; one `steps_seam_stale_base.md`; a case that cannot be driven the same way is listed, not
  forced (M4 §7 l. 133-136).
- The engine speaks as `unlit` (P3 §5): no text a person, agent or repository sees names `am`, `brd`, `AM_` or `am-key:`.
  This card adds one message, the fake's (§4.5); the error's text comes from whoever raises it.
- No `#` comments in `unlit/` or `tests/`; `tests/scenario/` and `/home/mtts/Code/agent-manager-pin` are read, never
  edited, never imported. Never loosen the profile, a guard, a gate or an existing test.
- Test ids of table rows carry no comma: the map meta-test splits a cell on commas.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone.

## 3. Placement and the design call

| What | Path | Part / tier |
|---|---|---|
| `RepositoryLockTimeoutError` | `unlit/modules/workflow/domain/errors.py` (add) | domain; unit test `tests/modules/workflow/domain/test_errors.py` |
| `RepositoryLock` | `unlit/modules/workflow/application/ports/repository_lock.py` (new) | ports; integration test `tests/modules/workflow/application/ports/test_repository_lock.py` |
| `FakeRepositoryLock` | `tests/fakes/fake_repository_lock.py` (new) | fake |
| `checkout_of` | `unlit/modules/workflow/application/logic/worktree.py` (add) | logic; unit test `tests/modules/workflow/application/logic/test_worktree.py` |
| `StaleBaseService` | `unlit/modules/workflow/application/services/stale_base_service.py` (new) | services; integration test `tests/modules/workflow/application/services/test_stale_base_service.py` |
| `WorktreeService` | `unlit/modules/workflow/application/services/worktree_service.py` (edit) | services; `test_worktree_service.py` (edit) |
| argv builders for both services' tests | `tests/modules/workflow/application/services/worktree_answers.py` (edit) | integration support file |
| seam meta-test for `stale_base` | `tests/modules/workflow/application/services/test_stale_base_replay.py` (new) | integration |
| `worktree` lock-case replay | `tests/modules/workflow/application/services/test_worktree_replay.py` (edit) | integration |
| real-git commands of the stale base | `tests/git/modules/workflow/adapters/test_git_cli.py` (edit), `repos.py` (edit) | git tier |

### The design call: the port and its fake here, the adapter in card 03.4.3.2

The card offers two options; this spec takes the smaller consistent one. `harness` has `ProcessLocks` and
`ProcessLock` (`unlit/modules/harness/adapters/process_lock.py`) but no controller use case and no contract command for
holding a lock, so a `workflow` adapter over `harness`'s controller cannot be written without designing that use case
(a lock is held across a block, so it needs a hold-and-release pair or a handle), which is card 03.4.3.2's work. So
this card adds the `workflow` port `RepositoryLock`, its error and its fake, used by both services, and **no adapter**.

`xarch check --strict` accepts this: tried on this card's base with a throwaway port named by `WorktreeService`, the
only finding was `RepositoryLock is a read port with no fake (stand-ins)`, fixed by `FakeRepositoryLock` in
`tests/fakes/fake_repository_lock.py` (the class name must be `Fake` plus the Protocol's name). The dead-code guard does
not force the adapter. Nothing in `harness` changes.

What card 03.4.3.2 then owns, said in the maps as a Finding closed by it: the `harness` use case, the `workflow` adapter
(`xarch where` proposes `unlit/modules/workflow/adapters/harness_locks.py`) that holds `ProcessLocks.lock(Path(repo),
"git")` and maps `harness`'s `LockTimeoutError` to `RepositoryLockTimeoutError(str(error), repo=repo)`, and the bootstrap
wiring of one `ProcessLocks(settings.data_dir)`. The keying of the lock by the repository's real path, the
in-process layer shared by threads and the `flock` shared by processes are `ProcessLocks`' behaviour, already proved in
`tests/modules/harness/adapters/test_process_lock.py`; this card's tests name them as the other half of `am`'s lock
tests (§6).

### Why the stale base is not run on real git end to end

As C2 §3: the `git` tier may import only adapters and domain, and both steps are services, so no tier runs them over
`GitCli`. Each is proved in two halves: the git tier proves what every command `fast_forward_base` issues does to a real
repository (`G`), and the integration tier proves the service issues the right commands in the right order, under the
lock where it must be, for every state (`S`, `SB`). Milestone 5's whole-run replay runs them on real git.

## 4. Observable behaviour

### 4.1 `RepositoryLockTimeoutError` — `domain/errors.py`

`class RepositoryLockTimeoutError(RuntimeError)`, constructed `RepositoryLockTimeoutError(reason: str, *, repo: str)`:
attributes `reason` and `repo` as given; `str(error) == reason`, exactly. Docstring: a repository's git lock was not
obtained within the wait; `repo` names the repository as the caller spelled it, `reason` says why.

### 4.2 `RepositoryLock` — `application/ports/repository_lock.py`

```python
class RepositoryLock(Protocol):
    def held(self, repo: str) -> AbstractContextManager[None]: ...
```

Contract (docstrings): "Where the workflow's steps take a repository's git lock." `held(repo)` returns a context
manager; entering it takes the git lock of the repository at `repo` (an absolute path), waiting at most the lock's
wait, and raises `RepositoryLockTimeoutError` when that wait runs out, holding nothing; leaving it releases the lock,
whatever the block raised, and the block's exception propagates as it is. One lock per repository: every spelling of
one repository (a trailing separator, a `..` hop, a symlink) names the same lock, shared by every thread of the process
and every other `unlit` process; different repositories never block each other. (`contextlib.AbstractContextManager`;
the port imports nothing outside the standard library and its own module.)

### 4.3 `checkout_of` — `application/logic/worktree.py`

`checkout_of(porcelain: str, branch: str) -> str | None`: walking `porcelain.split("\n")`, a line starting with
`worktree ` sets the current path to the rest of the line `.strip()`ped; the first line whose `.strip()` equals
`branch refs/heads/<branch>` returns the current path, which is `None` when no `worktree ` line came before it; no such
line returns `None`. This is `am`'s `_checkout_of` minus its git call; it is not `paths_holding(...)[0]`, which skips a
branch line with no path and keeps looking (C2 §4.4). Contract docstring: the path of the worktree that has `branch`
checked out, or `None`.

### 4.4 `StaleBaseService.fast_forward_base` — `application/services/stale_base_service.py`

`StaleBaseService(git: GitPort, lock: RepositoryLock)`; `fast_forward_base(repo: str, base: str) -> bool`. `repo` is an
absolute path text and `base` a branch name, both already checked by the caller (no checks here). `L` is
`refs/heads/<base>`, `O` is `refs/remotes/origin/<base>`. "`ok(argv)`" means: run it, `True` if it returns, `False` if
it raises `GitError`; any other exception propagates. The sequence, with exact argvs:

1. If not `ok(["-C", repo, "rev-parse", "--verify", "--quiet", L])`: return `False` (`O` is not probed).
2. If not `ok(["-C", repo, "rev-parse", "--verify", "--quiet", O])`: return `False`.
3. `old = git.run(["-C", repo, "rev-parse", L]).strip()`; `new = git.run(["-C", repo, "rev-parse", O]).strip()`
   (a `GitError` here propagates).
4. If `old == new`: return `False` (no `merge-base`). If not `ok(["-C", repo, "merge-base", "--is-ancestor", old,
   new])`: return `False`. Nothing so far takes the lock.
5. `with lock.held(repo):`
   - `checkout = checkout_of(git.run(["-C", repo, "worktree", "list", "--porcelain"]), base)`;
   - `checkout is None`: return `ok(["-C", repo, "update-ref", L, new, old])` (the compare-and-swap: git refuses when
     `L` is no longer `old`);
   - `git.run(["-C", checkout, "status", "--porcelain"]).strip()` non-empty (a modified, staged or untracked file):
     return `False`;
   - else return `ok(["-C", checkout, "merge", "--ff-only", "-q", new])`.

Error paths: a `GitError` from step 3, the `worktree list` or the `status` propagates (inside step 5 the lock is
released first); `RepositoryLockTimeoutError` from `held` propagates and no command of step 5 runs. It never resets,
rewrites, commits, pushes, checks out with `-f` or deletes. The docstring states this contract: fast-forwards local
`base` to `origin/<base>` only when the local branch is a strict ancestor of it, a checked-out base only when its
checkout is clean, and returns whether it moved.

### 4.5 `FakeRepositoryLock` — `tests/fakes/fake_repository_lock.py`

`FakeRepositoryLock(journal: list[list[str]] | None = None, busy: Iterable[str] = ())`, implementing `RepositoryLock`:

- `journal`: the list given (so a test passes `FakeGitPort.calls` and reads lock events interleaved with git argvs),
  else a new list; `busy: set[str]`, the repositories another holder holds, a public set a test may change between
  calls.
- `held(repo)` returns a context manager; on enter, if `repo in busy` it appends nothing and raises
  `RepositoryLockTimeoutError(f"the git lock of {repo} is held by another holder", repo=repo)`; else it appends
  `["lock", repo]`; on exit, whatever the block raised, it appends `["unlock", repo]` and lets the exception propagate.
- Keys are the text as given: the fake does not resolve spellings (said in its docstring; that half is `ProcessLocks'`,
  §3).

### 4.6 `WorktreeService` — edit

`WorktreeService(git: GitPort, files: Files, lock: RepositoryLock)`, building its own `StaleBaseService(git, lock)`;
`ensure(branch, base, worktree, repo_dir, fast_forward: bool = False) -> dict[str, object]`. C2 §4.5 holds, with these
changes (`R` the repo text):

1. After `worktree_existed` is computed (step 3 of C2) and before the origin probe:
   `base_fast_forwarded = bool(fast_forward) and stale_base.fast_forward_base(R, base)`. With `fast_forward` false no
   stale-base command runs. It runs whether or not the worktree exists (as `am`).
2. When the worktree does not exist, the re-check `worktree list` and the `worktree add` (or the finding that it now
   exists) run inside `with lock.held(R):`; the reads before and the `rev-list` after stay outside. An existing
   worktree takes no lock in `ensure`.
3. The result is C2's six keys in order, then `"base_fast_forwarded": True` as a seventh key only when the base moved;
   never the key with `False`.
4. `RepositoryLockTimeoutError` from either lock propagates: from the stale base's, before the origin probe; from the
   add's, before the re-check, with no add and no `rev-list`. A `GitError` from the re-check or the add propagates
   after the lock is released.

The docstring gains: the `fast_forward` contract and the seventh key; that the re-check and the add hold the
repository's git lock; that a lock timeout propagates.

## 5. Tests

Whole messages and whole call lists are asserted. Test ids below are the ones the maps cite.

### 5.1 Unit — `tests/modules/workflow/domain/test_errors.py` (add)

`test_a_repository_lock_timeout_carries_its_repository`: `reason` and `repo` as given, `str()` is the reason, a
`RuntimeError`.

### 5.2 Unit — `tests/modules/workflow/application/logic/test_worktree.py` (add)

`test_the_checkout_of_a_branch` (table): checked out in the main worktree → its path; in a linked worktree → that
path; checked out nowhere → `None`; only a branch sharing a prefix (`main2`) → `None`; a padded branch line matches; a
detached record before the match is skipped; a branch line before any `worktree` line → `None` even when a later record
holds it; `""` → `None`.

### 5.3 Integration — `tests/modules/workflow/application/ports/test_repository_lock.py` (new)

Pins `FakeRepositoryLock` to the port: `test_holding_journals_the_lock_and_its_release` (`["lock", r]`, then the block,
then `["unlock", r]`, into a journal given or its own); `test_a_block_that_raises_releases_the_lock_and_the_error_propagates`;
`test_a_busy_repository_times_out_holding_nothing` (exact message, `repo` attribute, nothing journaled, the block not
run); `test_another_repository_is_not_busy`; `test_busy_may_change_between_holds`.

### 5.4 Integration — `tests/modules/workflow/application/services/test_stale_base_service.py` (new, `SB`)

One Given/When/Then table, `test_fast_forward_base` (given: scripted git answers and `busy`; when: `("/abs/repo",
"main")`; then: the returned bool or the raised error **and** the whole `FakeGitPort.calls`, lock events included). Rows:

1. a checked-out clean base behind origin is merged `--ff-only`: `True`; calls: verify `L`, verify `O`, rev-parse `L`,
   rev-parse `O`, merge-base, `lock`, worktree list, `status` in the checkout, `merge --ff-only -q <new>` in the
   checkout, `unlock` (am l. 57);
2. a base checked out nowhere is moved by `update-ref L new old`: `True` (am l. 72);
3. a base checked out in a linked worktree (a path with a space): `status` and `merge` run `-C` that path;
4. local-only commits (merge-base fails): `False`, no lock taken (am l. 83);
5. a dirty checkout (` M a\n`): `False`, no merge, the lock released (am l. 94);
6. only an untracked file (`?? x\n`): `False`, as dirty;
7. a status of `"\n"` alone is clean: merged;
8. the local branch is missing: `False`, one call;
9. origin's branch is missing: `False`, two calls;
10. local and origin at one commit: `False`, no merge-base, no lock;
11. a refused compare-and-swap (`update-ref` raises): `False`, the lock released;
12. a refused `merge --ff-only`: `False`, the lock released;
13. `rev-parse L` fails after its verify succeeded: the `GitError` propagates as that object;
14. `worktree list` fails under the lock: it propagates, `["unlock", repo]` is the last entry;
15. the repository's lock is busy: `RepositoryLockTimeoutError` propagates; calls end at merge-base;
16. an error other than a git failure from a probe (an unscripted argv's `LookupError`) propagates, not read as
    `False`.

Plus `test_the_stale_base_never_rewrites`: over every row's calls, no argv contains `reset`, `rebase`, `commit`,
`push`, `clean`, `-f`, `--force` or `branch` followed by `-D`/`-f`.

### 5.5 Integration — `tests/modules/workflow/application/services/test_worktree_service.py` (edit, `S`)

Every row builds `FakeRepositoryLock(journal=git.calls, busy=...)` and passes it as the third argument. The expected
call lists of every existing row that re-checks gain `["lock", REPO]` before the re-check and `["unlock", REPO]` right
after the add (or the re-check that finds the worktree); `FRESH` and the rows using it change accordingly. Row ids are
kept. The rows "a folder that is not a registered worktree surfaces gits failure", "a branch live at another path
surfaces gits failure" and "a stale path now holding a file surfaces gits failure from add -f" now also prove the lock is
released after git's error. New rows:

22. `a stale base is fast-forwarded and reported`: `fast_forward=True`, base behind origin and checked out clean; the
    stale-base calls (with their own lock and unlock) sit between the first worktree list and the origin probe; the
    result is the six keys then `base_fast_forwarded: True`, seven keys in that order (am l. 57);
23. `a base that does not move is not reported`: `fast_forward=True`, merge-base fails; six keys (am l. 83, 94);
24. `without fast forward no stale base command runs`: `fast_forward` omitted on the same answers as row 22; the calls
    are exactly the fresh ones, six keys (am l. 107);
25. `an existing worktree still fast-forwards its base`: live worktree, `fast_forward=True`, stale base: the stale-base
    lock is taken, the worktree lock is not, `base_fast_forwarded` True;
26. `a busy lock stops the add`: `busy={REPO}`, fresh worktree: `RepositoryLockTimeoutError` propagates, calls are
    `[REFS, LIST, PROBE]`, no re-check, no add, no rev-list (am l. 915);
27. `an existing worktree takes no lock`: `busy={REPO}`, live worktree: the existing result, no lock entry (am l. 813);
28. `another repository's lock never blocks this one`: `busy={"/abs/other-repo"}`, fresh worktree: created (am l. 794);
29. `a busy lock stops the stale base`: `busy={REPO}`, `fast_forward=True`, base behind: the error propagates before the
    origin probe.

Row 21 (exactly six keys) stays for every row without the seventh key; `test_no_forbidden_git_operation_runs_on_any_path`
covers the new rows (its list gains `update-ref` only if it is ever run with `-d`: assert no `-d`).

### 5.6 Git tier — `tests/git/modules/workflow/adapters/` (edit)

`repos.py` gains `behind_origin(root: Path) -> tuple[Path, Path]` (`am`'s `clone` fixture through `GitCli`: a bare
`origin.git`, a `seed` repository on `main` with commit `a` pushed, `local` cloned from origin with a repository-local
identity and `commit.gpgsign false`, then `upstream-only` committed in seed, pushed and fetched into local; returns
`(local, seed)`) and `upstream(local)`-style helpers only if the table needs them.

`test_git_cli.py` gains `test_what_each_stale_base_command_does_to_a_repository` (table: arrange, argv, what is asserted
after; ids without commas):

- `rev-parse --verify --quiet refs/heads/main` and `refs/remotes/origin/main` in `local` print one sha line;
  `refs/remotes/origin/nope` fails with exit 1 and `no output`;
- `merge-base --is-ancestor <main> <origin/main>` exits 0 with no output in `local`; reversed it fails with exit 1;
  after a local-only commit on `main` it fails with exit 1;
- `worktree list --porcelain` in `local` holds `branch refs/heads/main` under `local`'s own path, and after `switch -c
  other` no record holds `main`;
- `update-ref refs/heads/main <new> <old>` with `main` not checked out moves `main` to `new`; with a wrong `old` it
  fails non-zero and `main` stays;
- `status --porcelain` in a clean `local` prints nothing, after editing `a` prints ` M a`, with an untracked file
  prints `?? <name>`;
- `merge --ff-only -q <new>` in a clean `local` moves `main` and its files to `new` (`upstream-only` present) and
  prints nothing (am l. 57);
- after `update-ref` moves a non-checked-out `main`, `worktree add <wt> -b task-1 origin/main` gives a worktree whose
  `rev-list --count main..HEAD` is `0` (am l. 57's last assertion).

### 5.7 Seam replay and meta-tests

**`test_stale_base_replay.py` (new, `SR`):** `test_every_recorded_stale_base_case_is_mapped`: the recording holds 9
`stale_base` cases with unique ids; the 5 that call `ensure` and the 4 that call `commit_documents` (by their last
`call` step) are exactly the two id sets held as literals; of the 5, exactly
`a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches` and
`a_base_that_is_not_checked_out_is_moved_by_update_ref` recorded `base_fast_forwarded`. No case is replayed (§6.2).

**`test_worktree_replay.py` (edit, `R`):** a new set `REPLAYED_HOLDING` of the 2 cases
`worktree.a_different_repository_is_never_blocked_by_this_ones_lock` and `worktree.an_existing_worktree_takes_no_lock`,
removed from `LEFT`; `test_every_recorded_worktree_case_is_mapped` asserts `(16, 2, 3, 27)` and the union of the four
sets is the 48 ids; its `calls` check stays over `REPLAYED` only. New `test_a_lock_case_answers_what_am_recorded`,
parametrized over those 2 cases: `<case>` expanded to `/case` (`expand`); `FakeGitPort` scripted as a fresh repository
answers (refs `main`; the worktree list of the repository alone, then, after the add, with the new worktree; no
origin; the add `""`; rev-list `"0\n"`); `FakeFiles` with the worktree's folder; each `ensure` step run in order, a
`holding` step putting its `path` in `FakeRepositoryLock.busy` for its inner steps and taking it out after; `repo`
steps need nothing. Asserted: the answers equal the expanded recorded `returned`, and every inner call of a `holding`
step returned (the recorded `finished: [true]`).

## 6. The maps

Format as `docs/project/engine-test-map/README.md`. Abbreviations as C2 §6, plus `SB`
`tests/modules/workflow/application/services/test_stale_base_service.py`, `PL`
`tests/modules/workflow/application/ports/test_repository_lock.py`, `SR`
`tests/modules/workflow/application/services/test_stale_base_replay.py`, `HL`
`tests/modules/harness/adapters/test_process_lock.py`. Every `left` row that names tests counts as `Left`.

### 6.1 `test_stale_base.md` (new; 9 rows)

`Source:` `am` at `74cc2a0`, `tests/steps/test_stale_base.py`, testing `src/agent_manager/steps/worktree.py`
(`fast_forward_base`) and `docs_commit.py`. Card `217474fe`. `## Where each name went`: `_ok` → the services' handling of
`GitError` as `False`; `_checkout_of` → `checkout_of` (logic) plus the service's `worktree list`; `fast_forward_base` →
`StaleBaseService.fast_forward_base`; `_REPO_LOCKS`, `_REPO_LOCKS_GUARD`, `_repo_lock`, `git_lock` → the port
`RepositoryLock`, whose adapter over `ProcessLocks.lock(root, "git")` is card 03.4.3.2's; `_git`, `_init`, `_commit`,
`clone` → `git`, `init_repo`, `commit`, `behind_origin` in `repos.py`; `_documents`, `_commit_documents`, `repo` → card
03.4.1.5.

Rows:

- l. 57, 72, 83, 94, 107: `reshaped`, each naming its `SB` row(s), its `S` row (22-24) and its `G` rows; note "proved
  in two halves (Finding 1)".
- l. 139, 155, 170, 184: `left`, "`docs_commit` stale-branch retirement: card 03.4.1.5" (M4 §8 l. 146, the fifth card
  of S1).

`## Findings`:

1. The stale base is proved in two halves, never on real git end to end (§3). Milestone 5.
2. The repository lock is the port `RepositoryLock` with a fake; the adapter over `harness`, the `harness` use case
   and the bootstrap wiring are not in this card. Closed by card 03.4.3.2.
3. A checked-out base is re-checked for cleanliness under the lock but not for its tip: if another writer moved it
   between the ancestor check and the lock, `merge --ff-only` either refuses (`False`) or finds nothing to do and the
   step reports `True` without having moved it. No commit can be lost. The maintainer's call.

### 6.2 `steps_seam_stale_base.md` (new; 9 rows)

`Source:` card `217474fe`; the 9 cases whose `call` is `stale_base`. Rows: the 5 `ensure` cases `left`, each naming the
`SB`, `S` and `G` tests of its `am` test, reason Finding 1 (the recording holds the final repositories, not the git calls,
so the step cannot be replayed over `FakeGitPort`); the 4 `commit_documents` cases `left`, "card 03.4.1.5". Pinned by
`SR::test_every_recorded_stale_base_case_is_mapped`. `## Findings`: 1. the real-git cases: Milestone 5.

### 6.3 `test_worktree.md` (edit)

- Finding 3 becomes: the lock is the port `RepositoryLock` with a fake, `fast_forward` and `base_fast_forwarded` are
  here; what remains is the adapter. Closed by card 03.4.3.2. Add Finding 5: threads on real git (l. 631, 685, 1076) are
  proved in halves: `S` shows the re-check and the add held under the lock and the re-check finding the other thread's
  worktree, `HL` shows two threads serialise on one lock. Milestone 5.
- `Where each name went`: the row for `_ok` … `git_lock` points at `test_stale_base.md`'s table.
- l. 747, 771, 1127: `reshaped`, same tests, note "the lock released after git's error: the journal of `S`".
- l. 794, 813, 915: `reshaped`, `S` rows 28, 27, 26.
- l. 589 (`HL::test_one_object_per_real_path`), 602 (`HL::test_the_file_differs_per_name_and_per_root`), 611
  (`HL::test_two_registries_share_one_object_per_file`), 834 (`HL::test_nesting_on_one_thread_takes_one_flock`), 846
  (`HL::test_one_object_per_real_path`), 857 (`HL::test_a_lock_held_by_another_process_times_out_then_is_acquired`):
  `left`, naming the `HL` test, "the lock's keying, layers and waiting are `ProcessLocks`'; the git lock's adapter:
  card 03.4.3.2".
- l. 631, 685, 1076: `left`, naming `S::test_ensure[a worktree another process created before the re-check is not added]`,
  the `S` fresh row and `HL::test_two_threads_serialise_on_the_in_process_layer`, "Finding 5".
- `## Added`: the new `U`, `E`, `PL` tests and `S` rows 25 and 29.

### 6.4 `steps_seam_worktree.md` (edit)

Finding 2 becomes: 2 lock cases replayed over `FakeRepositoryLock`; the 6 others build real repositories or run real
threads and observe the real lock (`locks_free`, `overlap_peak`), each naming its `S` rows and `HL` test; Milestone 5.
Rows: the 2 `replayed` with `R::test_a_lock_case_answers_what_am_recorded[<id>]`; the 6 `left` with their tests named.
The intro's counts become 16 + 2 replayed by `R`, 3 by `GR`, 27 left.

### 6.5 Not edited

`README.md` (its milestone 4 section is story S7's), `test_locks.md`, `docs/project/engine-deviations.md` (no deviation
decided), anything in `harness`.

## 7. Out of scope

- The `workflow` adapter of `RepositoryLock`, the `harness` hold-a-lock use case and contract command, bootstrap wiring:
  card 03.4.3.2.
- `docs_commit`'s stale-branch retirement and its 4 tests and 4 cases: card 03.4.1.5. `refresh_git`, the other user of
  `am`'s `git_lock`: milestone 5.
- Any controller use case, contract command or `cli/` wiring of the step (M4 §3 l. 76-78).
- Editing `tests/scenario/`, the pinned `am` checkout, the profile or a guard.

## 8. Review focus for the planner

Inputs the `am` tests do not exercise that are most likely to bite; each has its row above:

1. Another writer moves the local base between the ancestor check and the lock: the compare-and-swap refuses (`SB` row
   11, `G` wrong-`old` row); a checked-out base may report a move that was not this step's (Finding 3).
2. Untracked files make a checked-out base dirty and stop the fast-forward (`SB` row 6, `G` status row).
3. The lock times out in the stale base rather than the add: the error propagates out of `ensure` before the origin
   probe (`S` row 29).
4. The base checked out in a linked worktree, at a path with a space: `status` and `merge` run there, not in the
   repository (`SB` row 3).
5. A failing `worktree list` or `status` under the lock: the error propagates and the lock is released (`SB` row 14).

## 9. Done when

- Every file of §3 exists where `xarch where` put it; the tests of §5 pass; the maps of §6 are written with every row.
- `xarch check --strict` reports no finding (in particular no port without a fake).
- `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` are green.

---

# The plan

## File map

| File | Task | What changes |
|---|---|---|
| `unlit/modules/workflow/domain/errors.py` | 1 | add `RepositoryLockTimeoutError` |
| `tests/modules/workflow/domain/test_errors.py` | 1 | add one test |
| `unlit/modules/workflow/application/logic/worktree.py` | 1 | add `checkout_of` |
| `tests/modules/workflow/application/logic/test_worktree.py` | 1 | add one table |
| `unlit/modules/workflow/application/ports/repository_lock.py` | 2 | new port |
| `tests/fakes/fake_repository_lock.py` | 2 | new fake |
| `tests/modules/workflow/application/ports/test_repository_lock.py` | 2 | new (`PL`) |
| `tests/modules/workflow/application/services/worktree_answers.py` | 2 | stale-base argvs and answers |
| `unlit/modules/workflow/application/services/stale_base_service.py` | 2 | new service |
| `tests/modules/workflow/application/services/test_stale_base_service.py` | 2 | new (`SB`) |
| `unlit/modules/workflow/application/services/worktree_service.py` | 3 | lock, `fast_forward`, seventh key |
| `tests/modules/workflow/application/services/test_worktree_service.py` | 3 | rewritten rows + rows 22–29 (`S`) |
| `tests/modules/workflow/application/services/test_worktree_replay.py` | 3 | new constructor, 2 lock cases replayed (`R`) |
| `tests/git/modules/workflow/adapters/repos.py` | 4 | `identify`, `behind_origin` |
| `tests/git/modules/workflow/adapters/test_git_cli.py` | 4 | stale-base command table (`G`) |
| `tests/modules/workflow/application/services/test_stale_base_replay.py` | 5 | new (`SR`) |
| `docs/project/engine-test-map/test_stale_base.md` | 5 | new map |
| `docs/project/engine-test-map/steps_seam_stale_base.md` | 5 | new map |
| `docs/project/engine-test-map/test_worktree.md` | 5 | 15 rows, Findings 3 and 5, Added |
| `docs/project/engine-test-map/steps_seam_worktree.md` | 5 | Finding 2, intro counts, 8 rows |

---

### Task 1: `RepositoryLockTimeoutError` and `checkout_of`

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (append at the end)
- Modify: `tests/modules/workflow/domain/test_errors.py` (import list at the top; append a test)
- Modify: `unlit/modules/workflow/application/logic/worktree.py` (insert after `paths_holding`)
- Modify: `tests/modules/workflow/application/logic/test_worktree.py` (import list at the top; append a table)

**Interfaces:**
- Consumes: nothing new.
- Produces:
  - `RepositoryLockTimeoutError(reason: str, *, repo: str)` in `unlit.modules.workflow.domain.errors`, a `RuntimeError` with attributes `reason: str`, `repo: str`; `str(error) == reason`.
  - `checkout_of(porcelain: str, branch: str) -> str | None` in `unlit.modules.workflow.application.logic.worktree`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/domain/test_errors.py`, change the import block to:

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

and append:

```python
def test_a_repository_lock_timeout_carries_its_repository():
    error = RepositoryLockTimeoutError("the git lock of /abs/repo is held by another holder", repo="/abs/repo/")

    assert (error.reason, error.repo) == ("the git lock of /abs/repo is held by another holder", "/abs/repo/")
    assert str(error) == "the git lock of /abs/repo is held by another holder"
    assert isinstance(error, RuntimeError)
```

In `tests/modules/workflow/application/logic/test_worktree.py`, change the import block to:

```python
from unlit.modules.workflow.application.logic.worktree import (
    add_argv,
    branch_exists,
    checkout_of,
    commit_count,
    paths_holding,
    required_absolute,
    required_name,
    worktree_paths,
)
```

and append (it reuses the module's existing `TWO_RECORDS`: `/abs/repo` on `main`, `/abs/wt` on `m1/task-9`):

```python
@pytest.mark.parametrize("porcelain, branch, checkout", [
    pytest.param(TWO_RECORDS, "main", "/abs/repo", id="checked out in the main worktree"),
    pytest.param(TWO_RECORDS, "m1/task-9", "/abs/wt", id="checked out in a linked worktree"),
    pytest.param(TWO_RECORDS, "other", None, id="checked out nowhere"),
    pytest.param("worktree /abs/wt\nHEAD 1111\nbranch refs/heads/main2\n", "main", None,
                 id="only a branch sharing a prefix is checked out"),
    pytest.param("worktree /abs/wt\n  branch refs/heads/main  \n", "main", "/abs/wt", id="a padded branch line matches"),
    pytest.param("worktree /abs/a\nHEAD 1111\ndetached\n\nworktree /abs/b\nHEAD 2222\nbranch refs/heads/main\n", "main", "/abs/b",
                 id="a detached record before the match is skipped"),
    pytest.param("branch refs/heads/main\nworktree /abs/wt\nbranch refs/heads/main\n", "main", None,
                 id="a branch line before any worktree line names no checkout even when a later record holds it"),
    pytest.param("", "main", None, id="empty output"),
])
def test_the_checkout_of_a_branch(porcelain, branch, checkout):
    assert checkout_of(porcelain, branch) == checkout
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/application/logic/test_worktree.py`
Expected: collection errors, `ImportError: cannot import name 'RepositoryLockTimeoutError'` and `cannot import name 'checkout_of'`.

- [ ] **Step 3: Write the implementation**

Append to `unlit/modules/workflow/domain/errors.py`:

```python
class RepositoryLockTimeoutError(RuntimeError):
    """A repository's git lock was not obtained within the wait.

    `repo` names the repository as the caller spelled it; `reason` says why, and is the whole `str()`.
    """

    def __init__(self, reason: str, *, repo: str) -> None:
        self.reason = reason
        self.repo = repo
        super().__init__(reason)
```

Insert into `unlit/modules/workflow/application/logic/worktree.py`, right after `paths_holding`:

```python
def checkout_of(porcelain: str, branch: str) -> str | None:
    """The path of the worktree that has `branch` checked out, from `git worktree list --porcelain` output, or `None`.

    The first line that is `branch refs/heads/<branch>` once stripped decides: its path is the last `worktree ` line
    before it, stripped, and `None` when no `worktree ` line came before it. No such line is `None`."""
    path: str | None = None
    for line in porcelain.split("\n"):
        if line.startswith(_WORKTREE):
            path = line[len(_WORKTREE):].strip()
        elif line.strip() == f"branch refs/heads/{branch}":
            return path
    return None
```

- [ ] **Step 4: Run them to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/application/logic/test_worktree.py`
Expected: all pass (8 new `test_the_checkout_of_a_branch` rows, 1 new error test).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: no violations.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/domain/errors.py tests/modules/workflow/domain/test_errors.py \
  unlit/modules/workflow/application/logic/worktree.py tests/modules/workflow/application/logic/test_worktree.py
git commit -m "feat(workflow): RepositoryLockTimeoutError and the checkout of a branch"
```

---

### Task 2: the port `RepositoryLock`, its fake, and `StaleBaseService.fast_forward_base`

The port lands with its first user (`StaleBaseService`), and its fake with the test that pins it, so `xarch check --strict`
has no unused port and no port without a fake (a fake no test names is reported as dead code).

**Files:**
- Create: `unlit/modules/workflow/application/ports/repository_lock.py`
- Create: `tests/fakes/fake_repository_lock.py`
- Create: `tests/modules/workflow/application/ports/test_repository_lock.py`
- Modify: `tests/modules/workflow/application/services/worktree_answers.py` (append constants and two helpers; docstring)
- Create: `unlit/modules/workflow/application/services/stale_base_service.py`
- Create: `tests/modules/workflow/application/services/test_stale_base_service.py`

**Interfaces:**
- Consumes: `RepositoryLockTimeoutError`, `checkout_of` (Task 1); `GitPort.run(argv: Sequence[str]) -> str`, `GitError`, `FakeGitPort(answers)` with `.calls: list[list[str]]` (existing).
- Produces:
  - `class RepositoryLock(Protocol): def held(self, repo: str) -> AbstractContextManager[None]`
  - `FakeRepositoryLock(journal: list[list[str]] | None = None, busy: Iterable[str] = ())` with public `journal: list[list[str]]`, `busy: set[str]`, `held(repo)`.
  - `StaleBaseService(git: GitPort, lock: RepositoryLock)` with `fast_forward_base(repo: str, base: str) -> bool`.
  - In `worktree_answers.py`: `ONLY_REPO_LISTING`, `LOCK`, `UNLOCK`, `OLD`, `NEW`, `LOCAL_REF`, `ORIGIN_REF`, `VERIFY_LOCAL`, `VERIFY_ORIGIN`, `PARSE_LOCAL`, `PARSE_ORIGIN`, `ANCESTOR`, `UPDATE_REF`, `STALE_PROBES`, `BEHIND`, `NOT_ANCESTOR`, `BUSY`, `status(checkout: str = REPO)`, `merge(checkout: str = REPO)`.

- [ ] **Step 1: Write the port** (a `Protocol` has no behaviour to test first; the fake's test below pins it)

Create `unlit/modules/workflow/application/ports/repository_lock.py`:

```python
from contextlib import AbstractContextManager
from typing import Protocol


class RepositoryLock(Protocol):
    """Where the workflow's steps take a repository's git lock."""

    def held(self, repo: str) -> AbstractContextManager[None]:
        """A context manager that holds the git lock of the repository at `repo`, an absolute path, for its block.

        Entering it takes the lock, waiting at most the lock's wait, and raises `RepositoryLockTimeoutError` when that
        wait runs out, holding nothing. Leaving it releases the lock whatever the block raised; the block's exception
        propagates as it is. There is one lock per repository: every spelling of one repository (a trailing separator,
        a `..` hop, a symlink) names the same lock, shared by every thread of the process and every other `unlit`
        process, and different repositories never block each other."""
        ...
```

- [ ] **Step 2: Write the failing fake test**

Create `tests/modules/workflow/application/ports/test_repository_lock.py`:

```python
import pytest

from tests.fakes.fake_repository_lock import FakeRepositoryLock
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.domain.errors import GitError, RepositoryLockTimeoutError

REPO = "/abs/repo"
OTHER = "/abs/other-repo"


def hold(lock: RepositoryLock, repo: str, ran: list[str]) -> None:
    with lock.held(repo):
        ran.append(repo)


def raise_inside(lock: RepositoryLock, error: Exception) -> None:
    with lock.held(REPO):
        raise error


def test_holding_journals_the_lock_and_its_release():
    given: list[list[str]] = []
    lock: RepositoryLock = FakeRepositoryLock(journal=given)
    own = FakeRepositoryLock()

    with lock.held(REPO):
        given.append(["inside"])
    hold(own, REPO, [])

    assert FakeRepositoryLock(journal=given).journal is given
    assert given == [["lock", REPO], ["inside"], ["unlock", REPO]]
    assert own.journal == [["lock", REPO], ["unlock", REPO]]


def test_a_block_that_raises_releases_the_lock_and_the_error_propagates():
    fake = FakeRepositoryLock()
    failure = GitError("fatal: not a git repository", argv=["-C", REPO, "status", "--porcelain"], exit_code=128)

    with pytest.raises(GitError) as raised:
        raise_inside(fake, failure)

    assert raised.value is failure
    assert fake.journal == [["lock", REPO], ["unlock", REPO]]


def test_a_busy_repository_times_out_holding_nothing():
    fake = FakeRepositoryLock(busy=[REPO])
    ran: list[str] = []

    with pytest.raises(RepositoryLockTimeoutError) as raised:
        hold(fake, REPO, ran)

    assert (str(raised.value), raised.value.reason, raised.value.repo) == (
        f"the git lock of {REPO} is held by another holder", f"the git lock of {REPO} is held by another holder", REPO)
    assert (fake.journal, ran) == ([], [])


def test_another_repository_is_not_busy():
    fake = FakeRepositoryLock(busy=[OTHER])
    ran: list[str] = []

    hold(fake, REPO, ran)

    assert (fake.journal, ran) == ([["lock", REPO], ["unlock", REPO]], [REPO])


def test_busy_may_change_between_holds():
    fake = FakeRepositoryLock()
    ran: list[str] = []

    fake.busy.add(REPO)
    with pytest.raises(RepositoryLockTimeoutError):
        hold(fake, REPO, ran)
    fake.busy.discard(REPO)
    hold(fake, REPO, ran)

    assert (fake.journal, ran) == ([["lock", REPO], ["unlock", REPO]], [REPO])
```

- [ ] **Step 3: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_repository_lock.py`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.fakes.fake_repository_lock'`.

- [ ] **Step 4: Write the fake**

Create `tests/fakes/fake_repository_lock.py`:

```python
from collections.abc import Iterable, Iterator
from contextlib import contextmanager

from unlit.modules.workflow.domain.errors import RepositoryLockTimeoutError


class FakeRepositoryLock:
    """`RepositoryLock` in memory, journaling each hold.

    `journal` is the list given, kept as that very object (pass `FakeGitPort.calls` to read lock events interleaved
    with git argvs), else a new list. Entering `held(repo)` appends `["lock", repo]`; leaving it appends
    `["unlock", repo]` whatever the block raised, and the block's exception propagates. `busy` holds the repositories
    another holder holds, and a test may change it between holds: entering `held` on one of them appends nothing and
    raises `RepositoryLockTimeoutError("the git lock of <repo> is held by another holder", repo=repo)`. Keys are the
    text as given: no spelling of a repository is resolved to another."""

    def __init__(self, journal: list[list[str]] | None = None, busy: Iterable[str] = ()) -> None:
        self.journal: list[list[str]] = journal if journal is not None else []
        self.busy: set[str] = set(busy)

    @contextmanager
    def held(self, repo: str) -> Iterator[None]:
        if repo in self.busy:
            raise RepositoryLockTimeoutError(f"the git lock of {repo} is held by another holder", repo=repo)
        self.journal.append(["lock", repo])
        try:
            yield
        finally:
            self.journal.append(["unlock", repo])
```

- [ ] **Step 5: Run the fake test to verify it passes**

Run: `uv run pytest -q tests/modules/workflow/application/ports/test_repository_lock.py`
Expected: 5 passed.

- [ ] **Step 6: Add the stale-base answers to `worktree_answers.py`**

Replace the module docstring of `tests/modules/workflow/application/services/worktree_answers.py` with:

```python
"""What git answers `WorktreeService.ensure` and `StaleBaseService.fast_forward_base`, as `FakeGitPort` scripts: the
arguments' usual values, the argv of each command the steps run, the text git prints for a ref list and a worktree
list, and the lock events `FakeRepositoryLock` journals."""
```

Append to the end of the same file:

```python
ONLY_REPO_LISTING = porcelain((REPO, BASE))
LOCK = ("lock", REPO)
UNLOCK = ("unlock", REPO)

OLD = "a" * 40
NEW = "b" * 40
LOCAL_REF = "refs/heads/main"
ORIGIN_REF = "refs/remotes/origin/main"
VERIFY_LOCAL = ("-C", REPO, "rev-parse", "--verify", "--quiet", LOCAL_REF)
VERIFY_ORIGIN = ("-C", REPO, "rev-parse", "--verify", "--quiet", ORIGIN_REF)
PARSE_LOCAL = ("-C", REPO, "rev-parse", LOCAL_REF)
PARSE_ORIGIN = ("-C", REPO, "rev-parse", ORIGIN_REF)
ANCESTOR = ("-C", REPO, "merge-base", "--is-ancestor", OLD, NEW)
UPDATE_REF = ("-C", REPO, "update-ref", LOCAL_REF, NEW, OLD)
STALE_PROBES = [VERIFY_LOCAL, VERIFY_ORIGIN, PARSE_LOCAL, PARSE_ORIGIN, ANCESTOR]
BEHIND = {VERIFY_LOCAL: f"{OLD}\n", VERIFY_ORIGIN: f"{NEW}\n", PARSE_LOCAL: f"{OLD}\n", PARSE_ORIGIN: f"{NEW}\n", ANCESTOR: ""}
NOT_ANCESTOR = GitError("no output", argv=list(ANCESTOR), exit_code=1)
BUSY = RepositoryLockTimeoutError(f"the git lock of {REPO} is held by another holder", repo=REPO)


def status(checkout: str = REPO) -> tuple[str, ...]:
    """The argv that asks whether the checkout at `checkout` has any change, untracked files included."""
    return ("-C", checkout, "status", "--porcelain")


def merge(checkout: str = REPO) -> tuple[str, ...]:
    """The argv that fast-forwards the checkout at `checkout` to `NEW`."""
    return ("-C", checkout, "merge", "--ff-only", "-q", NEW)
```

and change its import line to:

```python
from unlit.modules.workflow.domain.errors import GitError, RepositoryLockTimeoutError
```

(`ONLY_REPO_LISTING` is the repository alone with `main` checked out; `BEHIND` is the answers of a local `main` at `OLD`
that is a strict ancestor of `origin/main` at `NEW`.)

- [ ] **Step 7: Write the failing service test**

Create `tests/modules/workflow/application/services/test_stale_base_service.py`:

```python
import pytest

from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_repository_lock import FakeRepositoryLock
from tests.modules.workflow.application.services.worktree_answers import (
    ANCESTOR,
    BASE,
    BEHIND,
    BUSY,
    LIST,
    LOCAL_REF,
    LOCK,
    NEW,
    NOT_ANCESTOR,
    OLD,
    ONLY_REPO_LISTING,
    PARSE_LOCAL,
    PARSE_ORIGIN,
    REPO,
    STALE_PROBES,
    UNLOCK,
    UPDATE_REF,
    VERIFY_LOCAL,
    VERIFY_ORIGIN,
    merge,
    porcelain,
    status,
)
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.domain.errors import GitError, RepositoryLockTimeoutError

SPACED = "/abs/base wt"
NOWHERE = porcelain((REPO, "other"))
LINKED = porcelain((REPO, "other"), (SPACED, BASE))
MERGED_HERE = [*STALE_PROBES, LOCK, LIST, status(), merge(), UNLOCK]
MISSING_LOCAL = GitError("no output", argv=list(VERIFY_LOCAL), exit_code=1)
MISSING_ORIGIN = GitError("no output", argv=list(VERIFY_ORIGIN), exit_code=1)
PARSE_FAILED = GitError(f"fatal: ambiguous argument '{LOCAL_REF}': unknown revision", argv=list(PARSE_LOCAL), exit_code=128)
LIST_FAILED = GitError("fatal: not a git repository", argv=list(LIST), exit_code=128)
STATUS_FAILED = GitError("fatal: not a git repository", argv=list(status()), exit_code=128)
CAS_REFUSED = GitError(
    f"fatal: update_ref failed for ref '{LOCAL_REF}': cannot lock ref '{LOCAL_REF}': is at {NEW} but expected {OLD}",
    argv=list(UPDATE_REF), exit_code=128,
)
FF_REFUSED = GitError("fatal: Not possible to fast-forward, aborting.", argv=list(merge()), exit_code=128)
UNSCRIPTED = LookupError(f"no git answer scripted for {list(VERIFY_ORIGIN)!r}")
REWRITES = ("reset", "rebase", "commit", "push", "clean", "-f", "--force")

ROWS = [
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): "", merge(): ""}), True, MERGED_HERE,
                 id="a checked-out clean base behind origin is merged ff-only"),
    pytest.param(dict(answers={**BEHIND, LIST: NOWHERE, UPDATE_REF: ""}), True,
                 [*STALE_PROBES, LOCK, LIST, UPDATE_REF, UNLOCK], id="a base checked out nowhere is moved by update-ref"),
    pytest.param(dict(answers={**BEHIND, LIST: LINKED, status(SPACED): "", merge(SPACED): ""}), True,
                 [*STALE_PROBES, LOCK, LIST, status(SPACED), merge(SPACED), UNLOCK],
                 id="a base checked out in a linked worktree at a spaced path is merged there"),
    pytest.param(dict(answers={**BEHIND, ANCESTOR: NOT_ANCESTOR}), False, STALE_PROBES,
                 id="local-only commits are never touched and no lock is taken"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): " M a\n"}), False,
                 [*STALE_PROBES, LOCK, LIST, status(), UNLOCK], id="a dirty checkout is left alone and the lock released"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): "?? x\n"}), False,
                 [*STALE_PROBES, LOCK, LIST, status(), UNLOCK], id="an untracked file makes the checkout dirty"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): "\n", merge(): ""}), True, MERGED_HERE,
                 id="a status of a lone newline is clean"),
    pytest.param(dict(answers={VERIFY_LOCAL: MISSING_LOCAL}), False, [VERIFY_LOCAL],
                 id="a missing local branch is left alone after one call"),
    pytest.param(dict(answers={VERIFY_LOCAL: f"{OLD}\n", VERIFY_ORIGIN: MISSING_ORIGIN}), False, [VERIFY_LOCAL, VERIFY_ORIGIN],
                 id="a missing origin branch is left alone after two calls"),
    pytest.param(dict(answers={**BEHIND, PARSE_ORIGIN: f"{OLD}\n"}), False, [VERIFY_LOCAL, VERIFY_ORIGIN, PARSE_LOCAL, PARSE_ORIGIN],
                 id="local and origin at one commit run no merge-base and take no lock"),
    pytest.param(dict(answers={**BEHIND, LIST: NOWHERE, UPDATE_REF: CAS_REFUSED}), False,
                 [*STALE_PROBES, LOCK, LIST, UPDATE_REF, UNLOCK], id="a refused compare-and-swap is no move and releases the lock"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): "", merge(): FF_REFUSED}), False, MERGED_HERE,
                 id="a refused ff-only merge is no move and releases the lock"),
    pytest.param(dict(answers={**BEHIND, PARSE_LOCAL: PARSE_FAILED}), PARSE_FAILED, [VERIFY_LOCAL, VERIFY_ORIGIN, PARSE_LOCAL],
                 id="a failing rev-parse after its verify succeeded propagates"),
    pytest.param(dict(answers={**BEHIND, LIST: LIST_FAILED}), LIST_FAILED, [*STALE_PROBES, LOCK, LIST, UNLOCK],
                 id="a failing worktree list under the lock propagates and releases the lock"),
    pytest.param(dict(answers=dict(BEHIND), busy={REPO}), BUSY, STALE_PROBES,
                 id="a busy lock times out before any command under it"),
    pytest.param(dict(answers={VERIFY_LOCAL: f"{OLD}\n"}), UNSCRIPTED, [VERIFY_LOCAL, VERIFY_ORIGIN],
                 id="an error other than a git failure from a probe propagates"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): STATUS_FAILED}), STATUS_FAILED,
                 [*STALE_PROBES, LOCK, LIST, status(), UNLOCK],
                 id="a failing status under the lock propagates and releases the lock"),
]


def fast_forwarded(given: dict[str, object]) -> tuple[object, FakeGitPort]:
    git = FakeGitPort(given["answers"])
    lock = FakeRepositoryLock(journal=git.calls, busy=given.get("busy", ()))
    try:
        outcome: object = StaleBaseService(git, lock).fast_forward_base(REPO, BASE)
    except (GitError, RepositoryLockTimeoutError, LookupError) as error:
        outcome = error
    return outcome, git


@pytest.mark.parametrize("given, then, calls", ROWS)
def test_fast_forward_base(given, then, calls):
    outcome, git = fast_forwarded(given)

    assert git.calls == [list(argv) for argv in calls]
    if isinstance(then, GitError):
        assert outcome is then
    elif isinstance(then, Exception):
        assert (type(outcome), str(outcome), getattr(outcome, "repo", None)) == (type(then), str(then), getattr(then, "repo", None))
    else:
        assert outcome is then


@pytest.mark.parametrize("given, then, calls", ROWS)
def test_the_stale_base_never_rewrites(given, then, calls):
    _, git = fast_forwarded(given)

    for argv in git.calls:
        assert not set(argv) & set(REWRITES), argv
        assert not ("branch" in argv and {"-D", "-f"} & set(argv)), argv
```

- [ ] **Step 8: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_stale_base_service.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.services.stale_base_service'`.

- [ ] **Step 9: Write the service**

Create `unlit/modules/workflow/application/services/stale_base_service.py`:

```python
from unlit.modules.workflow.application.logic.worktree import checkout_of
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.domain.errors import GitError


class StaleBaseService:
    """Brings a repository's local base branch up to its fetched upstream when that loses nothing."""

    def __init__(self, git: GitPort, lock: RepositoryLock) -> None:
        self._git = git
        self._lock = lock

    def fast_forward_base(self, repo: str, base: str) -> bool:
        """Fast-forward local `base` to `origin/<base>` in the repository at `repo`, and return whether it moved.

        It moves only when the local branch is a strict ancestor of `origin/<base>`, so a branch holding local-only
        commits is never touched; a missing local or origin branch, or one already at origin's commit, is not moved.
        Under the repository's git lock, a base checked out nowhere is moved by a compare-and-swap `update-ref` (refused,
        and `False`, when the branch is no longer where it was read), and a checked-out base by `merge --ff-only` in its
        checkout, only when that checkout has no change, untracked files included. A git failure of the probes, the
        swap or the merge is `False`; any other `GitError`, and a `RepositoryLockTimeoutError`, propagates with the lock
        released. It never resets, rewrites, commits, pushes, forces or deletes."""
        local, remote = f"refs/heads/{base}", f"refs/remotes/origin/{base}"
        if not (self._ok(["-C", repo, "rev-parse", "--verify", "--quiet", local])
                and self._ok(["-C", repo, "rev-parse", "--verify", "--quiet", remote])):
            return False
        old = self._git.run(["-C", repo, "rev-parse", local]).strip()
        new = self._git.run(["-C", repo, "rev-parse", remote]).strip()
        if old == new or not self._ok(["-C", repo, "merge-base", "--is-ancestor", old, new]):
            return False
        with self._lock.held(repo):
            checkout = checkout_of(self._git.run(["-C", repo, "worktree", "list", "--porcelain"]), base)
            if checkout is None:
                return self._ok(["-C", repo, "update-ref", local, new, old])
            if self._git.run(["-C", checkout, "status", "--porcelain"]).strip():
                return False
            return self._ok(["-C", checkout, "merge", "--ff-only", "-q", new])

    def _ok(self, argv: list[str]) -> bool:
        try:
            self._git.run(argv)
        except GitError:
            return False
        return True
```

- [ ] **Step 10: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_stale_base_service.py tests/modules/workflow/application/ports/test_repository_lock.py tests/modules/workflow/application/services/test_worktree_service.py`
Expected: all pass (17 + 17 rows in `SB`, 5 in `PL`; `S` unchanged and still green).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: no violations. If `xarch` reports a `strict:` finding, follow its `fix:` line; never loosen the profile.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/workflow/application/ports/repository_lock.py tests/fakes/fake_repository_lock.py \
  tests/modules/workflow/application/ports/test_repository_lock.py \
  tests/modules/workflow/application/services/worktree_answers.py \
  unlit/modules/workflow/application/services/stale_base_service.py \
  tests/modules/workflow/application/services/test_stale_base_service.py
git commit -m "feat(workflow): RepositoryLock, its fake, and the stale base fast-forward"
```


---

### Task 3: `WorktreeService` holds the lock and fast-forwards a stale base

**Files:**
- Modify: `unlit/modules/workflow/application/services/worktree_service.py` (whole file below)
- Modify: `tests/modules/workflow/application/services/test_worktree_service.py` (whole file below)
- Modify: `tests/modules/workflow/application/services/test_worktree_replay.py` (whole file below)

**Interfaces:**
- Consumes: `RepositoryLock`, `FakeRepositoryLock(journal=..., busy=...)`, `StaleBaseService(git, lock)`, and from
  `worktree_answers.py`: `ANCESTOR`, `BEHIND`, `BUSY`, `LOCK`, `UNLOCK`, `NEW`, `NOT_ANCESTOR`, `STALE_PROBES`, `status`,
  `merge` (Task 2); `RepositoryLockTimeoutError` (Task 1).
- Produces: `WorktreeService(git: GitPort, files: Files, lock: RepositoryLock, stale_base: StaleBaseService)` with
  `ensure(branch, base, worktree, repo_dir, fast_forward: bool = False) -> dict[str, object]`.

**Why `stale_base` is a constructor parameter (spec §4.6 says the service builds its own):** `xarch check --strict`
refuses it — "services/ of modules/workflow builds StaleBaseService, a class of services/ …, which only bootstrap/ may
build" (`parts.services.holds.classes.built_by`), fix: "take StaleBaseService as a parameter of the constructor". Tests
pass `StaleBaseService(git, lock)` over the same fakes. Behaviour is unchanged.

**Row changes in `S`, for the reviewer:** every row that re-checks gains `LOCK` before the re-check `LIST` and `UNLOCK`
right after the add (or after the re-check that finds the worktree); `FRESH` is now
`[REFS, LIST, PROBE, LOCK, LIST, FRESH_ADD, UNLOCK, rev_list()]`. Row ids are kept. The three git-failure rows now end in
`UNLOCK`, proving the lock released after git's error. Rows that shared identical answers now share `FRESH_ANSWERS` /
`LIVE_ANSWERS` (same values as before). New rows: `a stale base is fast-forwarded and reported`, `a base that does not
move is not reported`, `without fast forward no stale base command runs`, `an existing worktree still fast-forwards its
base`, `a busy lock stops the add`, `an existing worktree takes no lock`, `another repositorys lock never blocks this
one`, `a busy lock stops the stale base`. The key-order assertion now expects the seventh key exactly when the row's
result has it. `test_no_forbidden_git_operation_runs_on_any_path` also asserts no `update-ref … -d`.

- [ ] **Step 1: Write the failing tests**

Replace the whole of `tests/modules/workflow/application/services/test_worktree_service.py` with:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_repository_lock import FakeRepositoryLock
from tests.modules.workflow.application.services.worktree_answers import (
    ANCESTOR,
    BASE,
    BEHIND,
    BRANCH,
    BUSY,
    LIST,
    LOCK,
    NEW,
    NO_ORIGIN,
    NOT_ANCESTOR,
    OTHER,
    PROBE,
    REFS,
    REPO,
    STALE_PROBES,
    UNLOCK,
    WT,
    add,
    merge,
    porcelain,
    refs,
    rev_list,
    status,
)
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError, RepositoryLockTimeoutError

KEYS = ["branch", "worktree", "branch_existed", "worktree_existed", "created", "commit_count"]
ARGS = {"branch": BRANCH, "base": BASE, "worktree": WT, "repo_dir": REPO}
ONLY_REPO = porcelain((REPO, BASE))
LIVE_HERE = porcelain((REPO, BASE), (WT, BRANCH))
STALE_OTHER_BRANCH = porcelain((REPO, BASE), (WT, "m1/other"), (OTHER, BRANCH))
FRESH_ADD = add(WT, "-b", BRANCH, BASE)
FRESH = [REFS, LIST, PROBE, LOCK, LIST, FRESH_ADD, UNLOCK, rev_list()]
EXISTING = [REFS, LIST, PROBE, rev_list()]
ORIGIN_ADD = add(WT, "-b", BRANCH, "origin/main")
ORIGIN_FRESH = [REFS, LIST, PROBE, LOCK, LIST, ORIGIN_ADD, UNLOCK, rev_list("origin/main")]
STALE_MERGED = [*STALE_PROBES, LOCK, LIST, status(), merge(), UNLOCK]
FRESH_ANSWERS = {REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "0\n"}
LIVE_ANSWERS = {REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN, rev_list(): "0\n"}
BEHIND_FRESH = {REFS: refs(BASE), LIST: ONLY_REPO, PROBE: f"{NEW}\n", ORIGIN_ADD: "", rev_list("origin/main"): "0\n", **BEHIND,
                status(): "", merge(): ""}
BEHIND_LIVE = {REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: f"{NEW}\n", rev_list("origin/main"): "0\n", **BEHIND,
               status(): "", merge(): ""}
ALREADY_EXISTS = GitError(f"fatal: '{WT}' already exists", argv=list(FRESH_ADD), exit_code=128)
USED_ELSEWHERE = GitError(f"fatal: '{BRANCH}' is already used by worktree at '{OTHER}'", argv=list(add(WT, BRANCH)), exit_code=128)
MISSING_BUT_REGISTERED = GitError(
    f"fatal: '{WT}' is a missing but already registered worktree;\nuse 'add -f' to override, or 'prune' or 'remove' to clear",
    argv=list(add(WT, BRANCH)), exit_code=128,
)
OCCUPIED = GitError(f"fatal: '{WT}' already exists", argv=list(add("-f", WT, BRANCH)), exit_code=128)
NOT_A_REPOSITORY = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(REFS), exit_code=128)
BAD_REVISION = GitError("fatal: bad revision 'main..HEAD'", argv=list(rev_list()), exit_code=128)
NOTHING = {"answers": {}, "folders": []}
FORBIDDEN = ("reset", "clean", "commit", "push", "prune")


def result(**changes: object) -> dict[str, object]:
    return {"branch": BRANCH, "worktree": WT, "branch_existed": False, "worktree_existed": False, "created": True,
            "commit_count": 0, **changes}


ROWS = [
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a fresh branch and no worktree are created from the local base"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, FRESH_ADD: "", rev_list(): "0\n",
                               PROBE: GitError("fatal: bad revision", argv=list(PROBE), exit_code=128)},
                      folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a failing origin probe leaves the base local and is no error"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: "1111\n", ORIGIN_ADD: "", rev_list("origin/main"): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(), ORIGIN_FRESH, id="an origin base that resolves is cut from and counted against"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: ONLY_REPO, PROBE: NO_ORIGIN, add(WT, BRANCH): "",
                               rev_list(): "1\n"},
                      folders=[Path(REPO)]),
                 {}, result(branch_existed=True, commit_count=1),
                 [REFS, LIST, PROBE, LOCK, LIST, add(WT, BRANCH), UNLOCK, rev_list()], id="an existing branch is checked out with no -b"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: ONLY_REPO, PROBE: NO_ORIGIN, add(WT, "-b", "m1/task-", BASE): "",
                               rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {"branch": "m1/task-"}, result(branch="m1/task-"),
                 [REFS, LIST, PROBE, LOCK, LIST, add(WT, "-b", "m1/task-", BASE), UNLOCK, rev_list()],
                 id="a branch sharing only a prefix with an existing one is cut new"),
    pytest.param(dict(answers=LIVE_ANSWERS, folders=[Path(REPO), Path(WT)]),
                 {}, result(branch_existed=True, worktree_existed=True, created=False), EXISTING,
                 id="a live registered worktree is neither re-checked nor added"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN,
                               rev_list(worktree=f"{WT}/./"): "0\n"},
                      folders=[Path(REPO), Path(WT)]),
                 {"worktree": f"{WT}/./"},
                 result(worktree=f"{WT}/./", branch_existed=True, worktree_existed=True, created=False),
                 [REFS, LIST, PROBE, rev_list(worktree=f"{WT}/./")], id="another spelling of a live worktree counts as existing"),
    pytest.param(dict(answers={REFS: refs(BASE, "m1/task-8"), LIST: porcelain((REPO, BASE), (OTHER, "m1/task-8")), PROBE: NO_ORIGIN,
                               FRESH_ADD: "", rev_list(): "0\n"},
                      folders=[Path(REPO), Path(OTHER)]),
                 {}, result(), FRESH, id="a sibling worktree at another path does not count as this one"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN, add("-f", WT, BRANCH): "",
                               rev_list(): "1\n"},
                      folders=[Path(REPO)]),
                 {}, result(branch_existed=True, commit_count=1),
                 [REFS, LIST, PROBE, LOCK, LIST, add("-f", WT, BRANCH), UNLOCK, rev_list()],
                 id="a registered worktree whose folder is gone is re-added with -f, its branch checked out"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: LIVE_HERE, PROBE: NO_ORIGIN, add("-f", WT, "-b", BRANCH, BASE): "",
                               rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(),
                 [REFS, LIST, PROBE, LOCK, LIST, add("-f", WT, "-b", BRANCH, BASE), UNLOCK, rev_list()],
                 id="a registered worktree whose folder and branch are gone is re-cut with -f"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a cleanly removed worktree and branch take the plain add"),
    pytest.param(dict(answers={REFS: refs(BASE, "m1/other", BRANCH), LIST: STALE_OTHER_BRANCH, PROBE: NO_ORIGIN,
                               add(WT, BRANCH): MISSING_BUT_REGISTERED},
                      folders=[Path(REPO), Path(OTHER)]),
                 {}, MISSING_BUT_REGISTERED, [REFS, LIST, PROBE, LOCK, LIST, add(WT, BRANCH), UNLOCK],
                 id="a stale path is not forced while its branch is live at another path"),
    pytest.param(dict(answers={REFS: refs(BASE, "m1/other", BRANCH), LIST: STALE_OTHER_BRANCH, PROBE: NO_ORIGIN,
                               add("-f", WT, BRANCH): "", rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(branch_existed=True),
                 [REFS, LIST, PROBE, LOCK, LIST, add("-f", WT, BRANCH), UNLOCK, rev_list()],
                 id="a stale path is forced when the other path holding its branch is gone too"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: [ONLY_REPO, LIVE_HERE], PROBE: NO_ORIGIN, rev_list(): "0\n"},
                      folders=[Path(REPO), Path(WT)]),
                 {}, result(branch_existed=True, worktree_existed=True, created=False),
                 [REFS, LIST, PROBE, LOCK, LIST, UNLOCK, rev_list()],
                 id="a worktree another process created before the re-check is not added"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: ALREADY_EXISTS},
                      folders=[Path(REPO), Path(WT)]),
                 {}, ALREADY_EXISTS, [REFS, LIST, PROBE, LOCK, LIST, FRESH_ADD, UNLOCK],
                 id="a folder that is not a registered worktree surfaces gits failure"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: porcelain((REPO, BASE), (OTHER, BRANCH)), PROBE: NO_ORIGIN,
                               add(WT, BRANCH): USED_ELSEWHERE},
                      folders=[Path(REPO), Path(OTHER)]),
                 {}, USED_ELSEWHERE, [REFS, LIST, PROBE, LOCK, LIST, add(WT, BRANCH), UNLOCK],
                 id="a branch live at another path surfaces gits failure"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN, add("-f", WT, BRANCH): OCCUPIED},
                      folders=[Path(REPO)]),
                 {}, OCCUPIED, [REFS, LIST, PROBE, LOCK, LIST, add("-f", WT, BRANCH), UNLOCK],
                 id="a stale path now holding a file surfaces gits failure from add -f"),
    pytest.param(dict(answers={REFS: NOT_A_REPOSITORY}, folders=[]),
                 {}, NOT_A_REPOSITORY, [REFS], id="a repo dir that is not a repository stops at the first command"),
    pytest.param(dict(answers={**FRESH_ANSWERS, rev_list(): "\n"}, folders=[Path(REPO)]),
                 {}, result(), FRESH, id="an empty commit count is zero"),
    pytest.param(dict(answers={**FRESH_ANSWERS, rev_list(): "not a number"}, folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a commit count that is not a number is zero"),
    pytest.param(dict(answers={**LIVE_ANSWERS, rev_list(): "2\n"}, folders=[Path(REPO), Path(WT)]),
                 {}, result(branch_existed=True, worktree_existed=True, created=False, commit_count=2), EXISTING,
                 id="the commits on top of the base are counted"),
    pytest.param(dict(answers={**FRESH_ANSWERS, rev_list(): BAD_REVISION}, folders=[Path(REPO)]),
                 {}, BAD_REVISION, FRESH, id="a failing commit count propagates"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)]),
                 {"worktree": Path(WT), "repo_dir": Path(REPO)}, result(), FRESH, id="paths given as path objects are used as text"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)]),
                 {"worktree": f"  {WT}  ", "repo_dir": f"{REPO} "}, result(), FRESH, id="padded paths are stripped"),
    pytest.param(dict(answers=BEHIND_FRESH, folders=[Path(REPO)]),
                 {"fast_forward": True}, result(base_fast_forwarded=True),
                 [REFS, LIST, *STALE_MERGED, *ORIGIN_FRESH[2:]], id="a stale base is fast-forwarded and reported"),
    pytest.param(dict(answers={**BEHIND_FRESH, ANCESTOR: NOT_ANCESTOR}, folders=[Path(REPO)]),
                 {"fast_forward": True}, result(), [REFS, LIST, *STALE_PROBES, *ORIGIN_FRESH[2:]],
                 id="a base that does not move is not reported"),
    pytest.param(dict(answers=BEHIND_FRESH, folders=[Path(REPO)]),
                 {}, result(), ORIGIN_FRESH, id="without fast forward no stale base command runs"),
    pytest.param(dict(answers=BEHIND_LIVE, folders=[Path(REPO), Path(WT)]),
                 {"fast_forward": True}, result(branch_existed=True, worktree_existed=True, created=False, base_fast_forwarded=True),
                 [REFS, LIST, *STALE_MERGED, PROBE, rev_list("origin/main")], id="an existing worktree still fast-forwards its base"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)], busy={REPO}),
                 {}, BUSY, [REFS, LIST, PROBE], id="a busy lock stops the add"),
    pytest.param(dict(answers=LIVE_ANSWERS, folders=[Path(REPO), Path(WT)], busy={REPO}),
                 {}, result(branch_existed=True, worktree_existed=True, created=False), EXISTING,
                 id="an existing worktree takes no lock"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)], busy={"/abs/other-repo"}),
                 {}, result(), FRESH, id="another repositorys lock never blocks this one"),
    pytest.param(dict(answers=BEHIND_FRESH, folders=[Path(REPO)], busy={REPO}),
                 {"fast_forward": True}, BUSY, [REFS, LIST, *STALE_PROBES], id="a busy lock stops the stale base"),
    pytest.param(NOTHING, {"branch": ""},
                 ValueError("worktree.ensure needs a non-empty branch name, got ''"), [], id="empty-branch"),
    pytest.param(NOTHING, {"branch": "   "},
                 ValueError("worktree.ensure needs a non-empty branch name, got '   '"), [], id="blank-branch"),
    pytest.param(NOTHING, {"base": ""},
                 ValueError("worktree.ensure needs a non-empty base name, got ''"), [], id="empty-base"),
    pytest.param(NOTHING, {"base": "   "},
                 ValueError("worktree.ensure needs a non-empty base name, got '   '"), [], id="blank-base"),
    pytest.param(NOTHING, {"worktree": "relative/wt"},
                 ValueError("worktree.ensure needs an absolute path for worktree, got 'relative/wt'"), [], id="relative-worktree"),
    pytest.param(NOTHING, {"worktree": ""},
                 ValueError("worktree.ensure needs an absolute path for worktree, got ''"), [], id="empty-worktree"),
    pytest.param(NOTHING, {"repo_dir": "relative/repo"},
                 ValueError("worktree.ensure needs an absolute path for repo_dir, got 'relative/repo'"), [], id="relative-repo-dir"),
    pytest.param(NOTHING, {"repo_dir": ""},
                 ValueError("worktree.ensure needs an absolute path for repo_dir, got ''"), [], id="empty-repo-dir"),
    pytest.param(NOTHING, {"branch": None},
                 ValueError("worktree.ensure needs a non-empty branch name, got None"), [], id="none-branch"),
    pytest.param(NOTHING, {"base": None},
                 ValueError("worktree.ensure needs a non-empty base name, got None"), [], id="none-base"),
    pytest.param(NOTHING, {"worktree": None},
                 ValueError("worktree.ensure needs an absolute path for worktree, got None"), [], id="none-worktree"),
    pytest.param(NOTHING, {"repo_dir": 42},
                 ValueError("worktree.ensure needs an absolute path for repo_dir, got 42"), [], id="non-path-repo-dir"),
]


def ensured(given: dict[str, object], when: dict[str, object]) -> tuple[object, FakeGitPort, FakeFiles]:
    git = FakeGitPort(given["answers"])
    files = FakeFiles(folders=given["folders"])
    lock = FakeRepositoryLock(journal=git.calls, busy=given.get("busy", ()))
    try:
        outcome: object = WorktreeService(git, files, lock, StaleBaseService(git, lock)).ensure(**{**ARGS, **when})
    except (ValueError, GitError, RepositoryLockTimeoutError) as error:
        outcome = error
    return outcome, git, files


@pytest.mark.parametrize("given, when, then, calls", ROWS)
def test_ensure(given, when, then, calls):
    outcome, git, files = ensured(given, when)

    assert git.calls == [list(argv) for argv in calls]
    if isinstance(then, GitError):
        assert outcome is then
    elif isinstance(then, RepositoryLockTimeoutError):
        assert (type(outcome), str(outcome), getattr(outcome, "repo", None)) == (RepositoryLockTimeoutError, str(then), then.repo)
    elif isinstance(then, ValueError):
        assert (type(outcome), str(outcome), files.asked) == (ValueError, str(then), [])
    else:
        assert outcome == then
        assert list(outcome) == [*KEYS, *(["base_fast_forwarded"] if "base_fast_forwarded" in then else [])]


@pytest.mark.parametrize("given, when, then, calls", ROWS)
def test_no_forbidden_git_operation_runs_on_any_path(given, when, then, calls):
    _, git, _ = ensured(given, when)

    for argv in git.calls:
        assert not set(argv) & set(FORBIDDEN), argv
        assert not ("checkout" in argv and "-f" in argv), argv
        assert not ("worktree" in argv and "remove" in argv), argv
        assert not ("update-ref" in argv and "-d" in argv), argv
```

Replace the whole of `tests/modules/workflow/application/services/test_worktree_replay.py` with (adds
`REPLAYED_HOLDING`, moves its 2 ids out of `LEFT`, counts `(16, 2, 3, 27)`, the new constructor, and
`test_a_lock_case_answers_what_am_recorded`):

```python
"""The `worktree` cases of the steps' seam recording that need no real repository, replayed against the step's pure rules
and `WorktreeService` over `FakeGitPort`, `FakeFiles` and `FakeRepositoryLock`."""

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_repository_lock import FakeRepositoryLock
from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from tests.modules.workflow.steps_recording import CASES, Case, cases, expand
from unlit.modules.workflow.application.logic.worktree import branch_exists, worktree_paths
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError, RepositoryLockTimeoutError

BAD_ARGUMENTS = frozenset({
    "worktree.bad_arguments_empty_branch", "worktree.bad_arguments_blank_branch", "worktree.bad_arguments_empty_base",
    "worktree.bad_arguments_blank_base", "worktree.bad_arguments_relative_worktree", "worktree.bad_arguments_empty_worktree",
    "worktree.bad_arguments_relative_repo_dir", "worktree.bad_arguments_empty_repo_dir", "worktree.bad_arguments_none_branch",
    "worktree.bad_arguments_none_base", "worktree.bad_arguments_none_worktree", "worktree.bad_arguments_non_path_repo_dir",
})
REPLAYED = BAD_ARGUMENTS | {
    "worktree.worktree_paths_takes_only_the_worktree_lines", "worktree.worktree_paths_of_empty_output_is_empty",
    "worktree.branch_exists_matches_a_whole_line_never_a_prefix", "worktree.branch_exists_ignores_blank_and_padded_lines",
}
REPLAYED_HOLDING = frozenset({
    "worktree.a_different_repository_is_never_blocked_by_this_ones_lock", "worktree.an_existing_worktree_takes_no_lock",
})
REPLAYED_ON_GIT = frozenset({
    "worktree.run_git_returns_stdout", "worktree.run_git_raises_git_error_carrying_argv_and_exit_code",
    "worktree.a_missing_git_executable_becomes_a_git_error",
})
LEFT = frozenset({
    "worktree.a_fresh_branch_and_missing_worktree_is_created",
    "worktree.a_directory_that_is_not_a_registered_worktree_propagates_gits_failure",
    "worktree.an_exact_branch_match_is_required_before_checking_out", "worktree.a_second_identical_call_is_a_no_op",
    "worktree.an_existing_worktree_add_is_never_attempted_a_second_time", "worktree.uncommitted_local_changes_survive_untouched",
    "worktree.a_non_normalized_worktree_path_still_counts_as_existing",
    "worktree.a_sibling_worktree_at_another_path_does_not_count_as_this_one",
    "worktree.an_existing_branchs_commits_survive_the_checkout_path",
    "worktree.commit_count_counts_only_the_commits_on_top_of_the_base",
    "worktree.an_unparseable_commit_count_is_zero_rather_than_a_crash",
    "worktree.a_non_numeric_commit_count_is_zero_rather_than_a_crash", "worktree.a_base_with_no_origin_falls_back_to_the_local_ref",
    "worktree.origin_is_preferred_over_the_local_ref_when_it_resolves",
    "worktree.the_origin_probe_is_recorded_and_its_failure_is_not_an_error", "worktree.no_forbidden_git_operation_runs_on_any_path",
    "worktree.eight_distinct_lanes_in_parallel_all_succeed", "worktree.two_threads_ensuring_the_same_worktree_both_succeed",
    "worktree.a_failed_add_releases_the_repository_lock",
    "worktree.a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock",
    "worktree.a_cleanly_removed_worktree_and_branch_take_the_plain_add",
    "worktree.an_rm_rf_worktree_whose_branch_survives_is_re_added_with_its_commits",
    "worktree.an_rm_rf_worktree_whose_branch_is_also_gone_is_re_cut_from_base",
    "worktree.two_threads_recovering_the_same_rm_rf_worktree_both_succeed",
    "worktree.a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock",
    "worktree.recovering_a_stale_worktree_leaves_every_other_worktree_registered",
    "worktree.a_stale_path_never_forces_a_branch_already_live_at_another_path",
})
CASE_FOLDER = Path("/case")


def test_every_recorded_worktree_case_is_mapped():
    recorded = [case for case in CASES if case.call == "worktree"]
    calls = {step["call"] for case in recorded if case.id in REPLAYED for step in case.given["do"]}

    assert (len(recorded), len({case.id for case in recorded})) == (48, 48)
    assert (len(REPLAYED), len(REPLAYED_HOLDING), len(REPLAYED_ON_GIT), len(LEFT)) == (16, 2, 3, 27)
    assert REPLAYED | REPLAYED_HOLDING | REPLAYED_ON_GIT | LEFT == {case.id for case in recorded}
    assert calls == {"worktree_paths", "branch_exists", "ensure"}


def argument(value: Any) -> Any:
    if isinstance(value, dict) and set(value) == {"$join"}:
        return "".join(value["$join"])
    return value


def outcome(act: Callable[[], Any]) -> dict[str, Any]:
    try:
        return {"returned": act()}
    except ValueError as error:
        return {"raised": {"attributes": {}, "message": str(error), "type": type(error).__name__}}


@pytest.mark.parametrize("case", [param for param in cases("worktree") if param.values[0].id in REPLAYED])
def test_a_worktree_case_answers_what_am_recorded(case: Case):
    git = FakeGitPort()
    files = FakeFiles()
    lock = FakeRepositoryLock()
    service = WorktreeService(git, files, lock, StaleBaseService(git, lock))
    targets: dict[str, Callable[..., Any]] = {
        "worktree_paths": worktree_paths, "branch_exists": branch_exists, "ensure": service.ensure,
    }
    answers = []
    for step in case.given["do"]:
        arguments = {name: argument(value) for name, value in step["args"].items()}
        answers.append(outcome(lambda: targets[step["call"]](**arguments)))

    assert answers == case.returned
    if "git_calls" in case.observed:
        assert {"all_git_calls": git.calls, "git_calls": {"0": git.calls}} == case.observed
        assert files.asked == []


def a_fresh_repository(repo: str, worktree: str, branch: str) -> dict[tuple[str, ...], Any]:
    """What git answers `ensure` for `branch` at `worktree` in a repository holding only `main`, with no origin, over two
    calls: the first finds nothing and adds the worktree, the second finds it."""
    listing = ("-C", repo, "worktree", "list", "--porcelain")
    probe = ("-C", repo, "rev-parse", "--verify", "--quiet", "origin/main")
    alone = porcelain((repo, "main"))
    return {
        ("-C", repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/"): [refs("main"), refs("main", branch)],
        listing: [alone, alone, porcelain((repo, "main"), (worktree, branch))],
        probe: GitError("no output", argv=list(probe), exit_code=1),
        ("-C", repo, "worktree", "add", worktree, "-b", branch, "main"): "",
        ("-C", worktree, "rev-list", "--count", "main..HEAD"): "0\n",
    }


def ensure_arguments(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The arguments of every `ensure` step in `steps`, those inside a `holding` step included, in order."""
    found: list[dict[str, Any]] = []
    for step in steps:
        if "holding" in step:
            found.extend(ensure_arguments(step["holding"]["do"]))
        elif step.get("call") == "ensure":
            found.append(step["args"])
    return found


def answered(service: WorktreeService, arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        return {"returned": service.ensure(**arguments)}
    except (ValueError, RepositoryLockTimeoutError) as error:
        return {"raised": {"message": str(error), "type": type(error).__name__}}


@pytest.mark.parametrize("case", [param for param in cases("worktree") if param.values[0].id in REPLAYED_HOLDING])
def test_a_lock_case_answers_what_am_recorded(case: Case):
    steps = expand(case.given["do"], CASE_FOLDER)
    targets = sorted({(each["repo_dir"], each["worktree"], each["branch"]) for each in ensure_arguments(steps)})
    script: dict[tuple[str, ...], Any] = {}
    for repo, worktree, branch in targets:
        script.update(a_fresh_repository(repo, worktree, branch))
    git = FakeGitPort(script)
    lock = FakeRepositoryLock()
    service = WorktreeService(git, FakeFiles(folders=[Path(worktree) for _, worktree, _ in targets]), lock, StaleBaseService(git, lock))
    answers: list[dict[str, Any]] = []
    finished: list[bool] = []
    for step in steps:
        if "holding" in step:
            lock.busy.add(step["holding"]["path"])
            inner = [answered(service, each["args"]) for each in step["holding"]["do"]]
            lock.busy.discard(step["holding"]["path"])
            answers.extend(inner)
            finished.append(all("returned" in each for each in inner))
        elif step.get("call") == "ensure":
            answers.append(answered(service, step["args"]))

    assert answers == expand(case.returned, CASE_FOLDER)
    assert {"finished": finished} == case.observed
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_worktree_service.py tests/modules/workflow/application/services/test_worktree_replay.py`
Expected: FAIL — `TypeError: WorktreeService.__init__() takes 3 positional arguments but 5 were given` in every row that
reaches the constructor.

- [ ] **Step 3: Write the implementation**

Replace the whole of `unlit/modules/workflow/application/services/worktree_service.py` with:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.worktree import (
    add_argv,
    branch_exists,
    commit_count,
    paths_holding,
    required_absolute,
    required_name,
    worktree_paths,
)
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.repository_lock import RepositoryLock
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.domain.errors import GitError


class WorktreeService:
    """Makes sure a subtask's worktree exists, and reports what was already there."""

    def __init__(self, git: GitPort, files: Files, lock: RepositoryLock, stale_base: StaleBaseService) -> None:
        self._git = git
        self._files = files
        self._lock = lock
        self._stale_base = stale_base

    def ensure(
        self, branch: object, base: object, worktree: object, repo_dir: object, fast_forward: bool = False,
    ) -> dict[str, object]:
        """Make sure `branch` is checked out in a worktree at `worktree` of the repository at `repo_dir`.

        Returns `{"branch", "worktree", "branch_existed", "worktree_existed", "created", "commit_count"}`, in that order,
        then `"base_fast_forwarded": True` as a seventh key only when the base was fast-forwarded (never the key with
        `False`): `worktree` is the stripped text given, `commit_count` the commits on `HEAD` not on the base
        (`origin/<base>` when it resolves, else `<base>`), `0` when git's count is not a number. A missing branch is cut
        from that base; an existing one is checked out as it is. A path git still has registered but whose folder is gone
        is re-added with `-f`, unless the branch is checked out in a live folder at another path.

        With `fast_forward` true, local `base` is first fast-forwarded to `origin/<base>` when that loses nothing, whether
        or not the worktree exists; with it false no command for that runs. When the worktree does not exist, the
        re-check of the registered worktrees and the `worktree add` hold the repository's git lock; an existing worktree
        takes no lock here. A `RepositoryLockTimeoutError` from either lock propagates, and nothing after it runs.

        A blank `branch` or `base`, or a `worktree` or `repo_dir` that is not an absolute path, raises `ValueError`
        (`worktree.ensure needs a non-empty <field> name, got <value!r>` or
        `worktree.ensure needs an absolute path for <field>, got <value!r>`) before git runs. Any `GitError` but the
        origin probe's and the fast-forward's refusals propagates as it is, the lock released, and nothing after it runs.
        It never resets, cleans, commits, pushes, prunes, removes a worktree or deletes anything.
        """
        branch = required_name(branch, "branch")
        base = required_name(base, "base")
        target = required_absolute(worktree, "worktree")
        repo = required_absolute(repo_dir, "repo_dir")
        branch_existed = branch_exists(
            self._git.run(["-C", repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/"]), branch
        )
        registered = worktree_paths(self._git.run(["-C", repo, "worktree", "list", "--porcelain"]))
        worktree_existed = self._is_live(target, registered)
        base_fast_forwarded = bool(fast_forward) and self._stale_base.fast_forward_base(repo, base)
        resolved = self._resolved_base(repo, base)
        created = False
        if not worktree_existed:
            with self._lock.held(repo):
                porcelain = self._git.run(["-C", repo, "worktree", "list", "--porcelain"])
                registered = worktree_paths(porcelain)
                if self._is_live(target, registered):
                    worktree_existed = True
                else:
                    force = self._is_registered(target, registered) and not self._live_elsewhere(target, porcelain, branch)
                    self._git.run(add_argv(repo, target, branch, resolved, branch_existed=branch_existed, force=force))
                    created = True
        count = commit_count(self._git.run(["-C", target, "rev-list", "--count", f"{resolved}..HEAD"]))
        result: dict[str, object] = {
            "branch": branch,
            "worktree": target,
            "branch_existed": branch_existed,
            "worktree_existed": worktree_existed,
            "created": created,
            "commit_count": count,
        }
        if base_fast_forwarded:
            result["base_fast_forwarded"] = True
        return result

    def _resolved_base(self, repo: str, base: str) -> str:
        try:
            self._git.run(["-C", repo, "rev-parse", "--verify", "--quiet", f"origin/{base}"])
        except GitError:
            return base
        return f"origin/{base}"

    def _is_registered(self, target: str, registered: list[str]) -> bool:
        if target in registered:
            return True
        return any(self._files.same_place(Path(target), Path(path)) for path in registered)

    def _is_live(self, target: str, registered: list[str]) -> bool:
        return self._is_registered(target, registered) and self._files.is_folder(Path(target))

    def _live_elsewhere(self, target: str, porcelain: str, branch: str) -> bool:
        return any(
            not self._files.same_place(Path(path), Path(target)) and self._files.is_folder(Path(path))
            for path in paths_holding(porcelain, branch)
        )
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow`
Expected: all pass (`S` 41 rows × 2 tests; `R` 19 tests, including
`test_a_lock_case_answers_what_am_recorded[a_different_repository_is_never_blocked_by_this_ones_lock]` and
`[an_existing_worktree_takes_no_lock]`).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/application/services/worktree_service.py \
  tests/modules/workflow/application/services/test_worktree_service.py \
  tests/modules/workflow/application/services/test_worktree_replay.py
git commit -m "feat(workflow): ensure holds the repository lock and fast-forwards a stale base"
```

---

### Task 4: the git tier — what each stale-base command does to a real repository

**Files:**
- Modify: `tests/git/modules/workflow/adapters/repos.py` (`init_repo` uses a new `identify`; append `identify`, `behind_origin`)
- Modify: `tests/git/modules/workflow/adapters/test_git_cli.py` (import block; append the table and test)

**Interfaces:**
- Consumes: `GIT`, `git`, `commit`, `names` (existing, `repos.py`); `printed` (existing, `test_git_cli.py`).
- Produces: `identify(folder: Path) -> None`, `behind_origin(root: Path) -> tuple[Path, Path]` in `repos.py`;
  `G::test_what_each_stale_base_command_does_to_a_repository[<id>]` with the 15 ids below (cited by the maps of Task 5).

- [ ] **Step 1: Add the repository builders**

In `tests/git/modules/workflow/adapters/repos.py`, replace these four lines of `init_repo`:

```python
    GIT.run(["init", "-q", "-b", "main", str(root)])
    git(root, "config", "user.email", "tests@example.com")
    git(root, "config", "user.name", "unlit tests")
    git(root, "config", "commit.gpgsign", "false")
```

with:

```python
    GIT.run(["init", "-q", "-b", "main", str(root)])
    identify(root)
```

and append to the end of the file:

```python
def identify(folder: Path) -> None:
    """Give the repository at `folder` a repository-local identity and no commit signing."""
    git(folder, "config", "user.email", "tests@example.com")
    git(folder, "config", "user.name", "unlit tests")
    git(folder, "config", "commit.gpgsign", "false")


def behind_origin(root: Path) -> tuple[Path, Path]:
    """A clone one commit behind its origin, and the repository that pushed that commit: a bare `origin.git` on `main`; a
    `seed` that commits `a` and pushes it; `local`, cloned from origin; then `upstream-only` committed in `seed`, pushed,
    and fetched into `local`, whose `main` stays at `a`. Returns `(local, seed)`."""
    origin = root / "origin.git"
    GIT.run(["init", "-q", "--bare", "-b", "main", str(origin)])
    seed = root / "seed"
    seed.mkdir(parents=True)
    GIT.run(["init", "-q", "-b", "main", str(seed)])
    identify(seed)
    commit(seed, "a", "a\n")
    git(seed, "remote", "add", "origin", str(origin))
    git(seed, "push", "-q", "origin", "main")
    local = root / "local"
    GIT.run(["clone", "-q", str(origin), str(local)])
    identify(local)
    commit(seed, "upstream-only", "upstream-only\n")
    git(seed, "push", "-q", "origin", "main")
    git(local, "fetch", "-q", "origin")
    return local, seed
```

- [ ] **Step 2: Write the failing test**

In `tests/git/modules/workflow/adapters/test_git_cli.py`, replace the import of `repos` with:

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

and append to the end of the file (it reuses the file's existing `printed` observer):

```python
def behind(tmp_path: Path) -> Path:
    return behind_origin(tmp_path)[0]


def behind_with_a_local_commit(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    commit(local, "local-only", "local-only\n")
    return local


def behind_on_another_branch(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    git(local, "switch", "-q", "-c", "other")
    return local


def behind_and_edited(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    (local / "a").write_text("edited\n", encoding="utf-8")
    return local


def behind_with_an_untracked_file(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    (local / "x").write_text("scratch\n", encoding="utf-8")
    return local


def moved_while_on_another_branch(tmp_path: Path) -> Path:
    local = behind_on_another_branch(tmp_path)
    git(local, "update-ref", "refs/heads/main", git(local, "rev-parse", "refs/remotes/origin/main").strip())
    return local


def exited(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"exit code": out.exit_code if isinstance(out, GitError) else 0}


def main_holders(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    held: list[str | None] = []
    path: str | None = None
    for line in str(out).splitlines():
        if line.startswith("worktree "):
            path = line.removeprefix("worktree ")
        elif line == "branch refs/heads/main":
            held.append(path)
    return {"main held at": held}


def main_tip(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {**exited(repo, tmp, out), "main": git(repo, "rev-parse", "refs/heads/main").strip()}


def merged(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"stdout": out, "main": git(repo, "rev-parse", "refs/heads/main").strip(), "files": names(repo)}


def cut_from_origin(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"on top of main": git(tmp / "wt", "rev-list", "--count", "main..HEAD").strip()}


def filled(value: object, values: dict[str, str]) -> object:
    if isinstance(value, str):
        return value.format(**values)
    if isinstance(value, list):
        return [filled(each, values) for each in value]
    if isinstance(value, dict):
        return {key: filled(each, values) for key, each in value.items()}
    return value


STALE_BASE_COMMANDS = [
    pytest.param(behind, ["{local}", "rev-parse", "--verify", "--quiet", "refs/heads/main"], None, printed, {"stdout": "{old}\n"},
                 id="rev-parse verify of the local base prints its sha"),
    pytest.param(behind, ["{local}", "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main"], None, printed,
                 {"stdout": "{new}\n"}, id="rev-parse verify of origins base prints its sha"),
    pytest.param(behind, ["{local}", "rev-parse", "--verify", "--quiet", "refs/remotes/origin/nope"], "no output", exited,
                 {"exit code": 1}, id="rev-parse verify of a missing origin branch fails with no output"),
    pytest.param(behind, ["{local}", "merge-base", "--is-ancestor", "{old}", "{new}"], None, printed, {"stdout": ""},
                 id="merge-base is-ancestor of a base behind origin succeeds silently"),
    pytest.param(behind, ["{local}", "merge-base", "--is-ancestor", "{new}", "{old}"], "no output", exited, {"exit code": 1},
                 id="merge-base is-ancestor reversed fails"),
    pytest.param(behind_with_a_local_commit, ["{local}", "merge-base", "--is-ancestor", "{old}", "{new}"], "no output", exited,
                 {"exit code": 1}, id="merge-base after a local-only commit fails"),
    pytest.param(behind, ["{local}", "worktree", "list", "--porcelain"], None, main_holders, {"main held at": ["{local}"]},
                 id="worktree list holds main under the clone"),
    pytest.param(behind_on_another_branch, ["{local}", "worktree", "list", "--porcelain"], None, main_holders, {"main held at": []},
                 id="worktree list holds main nowhere once the clone switched away"),
    pytest.param(behind_on_another_branch, ["{local}", "update-ref", "refs/heads/main", "{new}", "{old}"], None, main_tip,
                 {"exit code": 0, "main": "{new}"}, id="update-ref moves a base checked out nowhere"),
    pytest.param(behind_on_another_branch, ["{local}", "update-ref", "refs/heads/main", "{new}", "{new}"], "but expected", main_tip,
                 {"exit code": 128, "main": "{old}"}, id="update-ref with a wrong old value is refused and main stays"),
    pytest.param(behind, ["{local}", "status", "--porcelain"], None, printed, {"stdout": ""},
                 id="status in a clean checkout prints nothing"),
    pytest.param(behind_and_edited, ["{local}", "status", "--porcelain"], None, printed, {"stdout": " M a\n"},
                 id="status in an edited checkout prints the edit"),
    pytest.param(behind_with_an_untracked_file, ["{local}", "status", "--porcelain"], None, printed, {"stdout": "?? x\n"},
                 id="status with an untracked file prints it"),
    pytest.param(behind, ["{local}", "merge", "--ff-only", "-q", "{new}"], None, merged,
                 {"stdout": "", "main": "{new}", "files": ["a", "upstream-only"]},
                 id="merge ff-only in a clean checkout moves main and its files to origin"),
    pytest.param(moved_while_on_another_branch, ["{local}", "worktree", "add", "{tmp}/wt", "-b", "task-1", "origin/main"], None,
                 cut_from_origin, {"on top of main": "0"},
                 id="a worktree cut from origin main after the base moved has nothing on top of main"),
]


@pytest.mark.parametrize("arrange, argv, failure, observe, holds", STALE_BASE_COMMANDS)
def test_what_each_stale_base_command_does_to_a_repository(
    tmp_path, arrange: Callable[[Path], Path], argv: list[str], failure: str | None,
    observe: Callable[[Path, Path, str | GitError], dict[str, object]], holds: dict[str, object],
):
    local = arrange(tmp_path)
    values = {"local": str(local), "tmp": str(tmp_path), "old": git(local, "rev-parse", "refs/heads/main").strip(),
              "new": git(local, "rev-parse", "refs/remotes/origin/main").strip()}
    whole = ["-C", *(part.format(**values) for part in argv)]

    try:
        out: str | GitError = GIT.run(whole)
    except GitError as error:
        out = error

    assert (failure is None) == isinstance(out, str)
    if isinstance(out, GitError):
        assert failure in out.message
    assert observe(local, tmp_path, out) == filled(holds, values)
```

- [ ] **Step 3: Run it**

Run: `timeout 300 uv run pytest -q tests/git/modules/workflow/adapters/test_git_cli.py -k stale_base`
Expected: 15 passed. These rows pin what real git does (checked by hand on git 2.56: a refused compare-and-swap exits
128 with `… but expected …`; `merge --ff-only -q` prints nothing; `--verify --quiet` of a missing ref exits 1 with no
output). A failure here means git behaves differently than the service assumes: stop and report it, do not edit the
expectation to match.

Run: `timeout 300 uv run pytest -q tests/git && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no violations.

- [ ] **Step 4: Commit**

```bash
git add tests/git/modules/workflow/adapters/repos.py tests/git/modules/workflow/adapters/test_git_cli.py
git commit -m "test(workflow): what each stale-base command does to a real repository"
```

---

### Task 5: the stale-base seam meta-test and the maps

**Files:**
- Create: `tests/modules/workflow/application/services/test_stale_base_replay.py`
- Create: `docs/project/engine-test-map/test_stale_base.md`
- Create: `docs/project/engine-test-map/steps_seam_stale_base.md`
- Modify: `docs/project/engine-test-map/test_worktree.md`
- Modify: `docs/project/engine-test-map/steps_seam_worktree.md`
- Not edited: `docs/project/engine-test-map/README.md`, `test_locks.md`, `docs/project/engine-deviations.md`, anything in `harness`.

**Interfaces:**
- Consumes: every test id produced by Tasks 1–4; `CASES` from `tests/modules/workflow/steps_recording.py`.
- Produces: `SR::test_every_recorded_stale_base_case_is_mapped`; the maps, checked by
  `tests/architecture/test_map_rows_name_real_tests.py` (every non-`left` row names tests that exist) and
  `tests/architecture/test_findings_name_their_closing.py` (each Finding's last sentence is `Closed by card \`<8 hex>\`.`,
  `Milestone 5.`, `Milestone 4, the maintainer's call.` or `None, by design.`).

- [ ] **Step 1: Write the seam meta-test**

Create `tests/modules/workflow/application/services/test_stale_base_replay.py`:

```python
"""The `stale_base` cases of the steps' seam recording, each mapped: none is replayed, since each builds real
repositories and records their final state, not the git calls."""

from tests.modules.workflow.steps_recording import CASES

ENSURE = frozenset({
    "stale_base.a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches",
    "stale_base.a_base_that_is_not_checked_out_is_moved_by_update_ref",
    "stale_base.a_base_with_local_only_commits_is_never_touched",
    "stale_base.a_dirty_checked_out_base_is_left_alone",
    "stale_base.without_the_flag_the_base_never_moves",
})
COMMIT_DOCUMENTS = frozenset({
    "stale_base.a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated",
    "stale_base.a_branch_with_some_commits_of_this_plan_resumes_untouched",
    "stale_base.a_dirty_worktree_keeps_a_stale_branch_as_it_is",
    "stale_base.a_stale_branch_is_recreated_on_the_fetched_base",
})
FAST_FORWARDED = frozenset({
    "stale_base.a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches",
    "stale_base.a_base_that_is_not_checked_out_is_moved_by_update_ref",
})


def test_every_recorded_stale_base_case_is_mapped():
    recorded = [case for case in CASES if case.call == "stale_base"]
    last_call = {case.id: [step["call"] for step in case.given["do"] if "call" in step][-1] for case in recorded}
    forwarded = {case.id for case in recorded if case.id in ENSURE
                 and any("base_fast_forwarded" in answer.get("returned", {}) for answer in case.returned)}

    assert (len(recorded), len(last_call)) == (9, 9)
    assert {name for name, call in last_call.items() if call == "ensure"} == ENSURE
    assert {name for name, call in last_call.items() if call == "commit_documents"} == COMMIT_DOCUMENTS
    assert forwarded == FAST_FORWARDED
```

- [ ] **Step 2: Run it**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_stale_base_replay.py`
Expected: 1 passed. (It pins the recording, which already exists; if it fails, the recording differs from what the spec
read — stop and report, never edit `tests/scenario/`.)

- [ ] **Step 3: Write `test_stale_base.md`**

Create `docs/project/engine-test-map/test_stale_base.md` with exactly:

```markdown
# Test map: `am` `tests/steps/test_stale_base.py`

Source: `am` at `74cc2a0`, `tests/steps/test_stale_base.py`, which tests `src/agent_manager/steps/worktree.py`
(`fast_forward_base`) and `src/agent_manager/steps/docs_commit.py`. Card `217474fe`.

## Findings

1. **The stale base is proved in two halves, never on real git end to end.** The git tier may import only adapters and
   domain, and `StaleBaseService` and `WorktreeService` are services, so no tier runs them over the real `GitCli`. `G`
   proves what each command `fast_forward_base` issues does to a real repository; `SB` and `S` prove that the services
   issue the right commands in the right order, under the lock where it must be, for every state, over `FakeGitPort`
   and `FakeRepositoryLock`. Milestone 5.
2. **The repository lock is a port with a fake, and no adapter yet.** Both services hold `RepositoryLock`; its adapter
   over `harness`'s `ProcessLocks.lock(Path(repo), "git")`, the `harness` use case that holds a lock across a block, and
   the bootstrap wiring of one `ProcessLocks` are not in this card. Closed by card `5c5fda84`.
3. **A checked-out base is re-checked under the lock for cleanliness, not for its tip.** If another writer moves it
   between the ancestor check and the lock, `merge --ff-only` either refuses (`False`) or finds nothing to do, and the
   step then reports `True` without having moved it. No commit can be lost. Milestone 4, the maintainer's call.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `_ok` | `StaleBaseService`'s handling of a `GitError` as `False`, in `unlit/modules/workflow/application/services/stale_base_service.py` |
| `_checkout_of` | `checkout_of` in `unlit/modules/workflow/application/logic/worktree.py`, plus the service's `worktree list` |
| `fast_forward_base` | `StaleBaseService(git, lock).fast_forward_base` |
| `_REPO_LOCKS`, `_REPO_LOCKS_GUARD`, `_repo_lock`, `git_lock` | the port `RepositoryLock` in `unlit/modules/workflow/application/ports/repository_lock.py` and its fake `FakeRepositoryLock`; the adapter over `ProcessLocks.lock(root, "git")` is card `5c5fda84`'s (Finding 2) |
| `_git`, `_init`, `_commit`, `clone` | `git`, `identify`, `init_repo`, `commit`, `behind_origin` in `tests/git/modules/workflow/adapters/repos.py` |
| `_documents`, `_commit_documents`, `repo` | card `9f7e3355` (03.4.1.5) |

## Tests

Abbreviations: as in [test_worktree.md](test_worktree.md); `SB` is
`tests/modules/workflow/application/services/test_stale_base_service.py`; `PL` is
`tests/modules/workflow/application/ports/test_repository_lock.py`; `SR` is
`tests/modules/workflow/application/services/test_stale_base_replay.py`; `HL` is
`tests/modules/harness/adapters/test_process_lock.py`; `S` is
`tests/modules/workflow/application/services/test_worktree_service.py`; `G` is
`tests/git/modules/workflow/adapters/test_git_cli.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches:57` | reshaped | `SB::test_fast_forward_base[a checked-out clean base behind origin is merged ff-only]`, `S::test_ensure[a stale base is fast-forwarded and reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge ff-only in a clean checkout moves main and its files to origin]`, `G::test_what_each_stale_base_command_does_to_a_repository[a worktree cut from origin main after the base moved has nothing on top of main]` | proved in two halves (Finding 1) |
| `test_a_base_that_is_not_checked_out_is_moved_by_update_ref:72` | reshaped | `SB::test_fast_forward_base[a base checked out nowhere is moved by update-ref]`, `S::test_ensure[a stale base is fast-forwarded and reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[update-ref moves a base checked out nowhere]`, `G::test_what_each_stale_base_command_does_to_a_repository[worktree list holds main nowhere once the clone switched away]` | proved in two halves (Finding 1) |
| `test_a_base_with_local_only_commits_is_never_touched:83` | reshaped | `SB::test_fast_forward_base[local-only commits are never touched and no lock is taken]`, `S::test_ensure[a base that does not move is not reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base after a local-only commit fails]` | proved in two halves (Finding 1) |
| `test_a_dirty_checked_out_base_is_left_alone:94` | reshaped | `SB::test_fast_forward_base[a dirty checkout is left alone and the lock released]`, `S::test_ensure[a base that does not move is not reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[status in an edited checkout prints the edit]` | proved in two halves (Finding 1) |
| `test_without_the_flag_the_base_never_moves:107` | reshaped | `S::test_ensure[without fast forward no stale base command runs]` | the whole call list holds no stale-base command |
| `test_a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated:139` | left |  | `docs_commit` stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_branch_with_some_commits_of_this_plan_resumes_untouched:155` | left |  | `docs_commit` stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_dirty_worktree_keeps_a_stale_branch_as_it_is:170` | left |  | `docs_commit` stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `test_a_stale_branch_is_recreated_on_the_fetched_base:184` | left |  | `docs_commit` stale-branch retirement: card `9f7e3355` (03.4.1.5) |

## Added

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| | added | `SB::test_fast_forward_base[a base checked out in a linked worktree at a spaced path is merged there]` | `status` and `merge` run in that checkout |
| | added | `SB::test_fast_forward_base[an untracked file makes the checkout dirty]` | with `G::test_what_each_stale_base_command_does_to_a_repository[status with an untracked file prints it]` |
| | added | `SB::test_fast_forward_base[a status of a lone newline is clean]` |  |
| | added | `SB::test_fast_forward_base[a missing local branch is left alone after one call]` | origin is not probed |
| | added | `SB::test_fast_forward_base[a missing origin branch is left alone after two calls]` | with `G::test_what_each_stale_base_command_does_to_a_repository[rev-parse verify of a missing origin branch fails with no output]` |
| | added | `SB::test_fast_forward_base[local and origin at one commit run no merge-base and take no lock]` |  |
| | added | `SB::test_fast_forward_base[a refused compare-and-swap is no move and releases the lock]` | with `G::test_what_each_stale_base_command_does_to_a_repository[update-ref with a wrong old value is refused and main stays]` |
| | added | `SB::test_fast_forward_base[a refused ff-only merge is no move and releases the lock]` |  |
| | added | `SB::test_fast_forward_base[a failing rev-parse after its verify succeeded propagates]` | as that `GitError` object |
| | added | `SB::test_fast_forward_base[a failing worktree list under the lock propagates and releases the lock]` |  |
| | added | `SB::test_fast_forward_base[a failing status under the lock propagates and releases the lock]` |  |
| | added | `SB::test_fast_forward_base[a busy lock times out before any command under it]` |  |
| | added | `SB::test_fast_forward_base[an error other than a git failure from a probe propagates]` | not read as `False` |
| | added | `SB::test_the_stale_base_never_rewrites` | over every row's calls |
| | added | `G::test_what_each_stale_base_command_does_to_a_repository[merge-base is-ancestor reversed fails]` | the strict-ancestor direction |
```

- [ ] **Step 4: Write `steps_seam_stale_base.md`**

Create `docs/project/engine-test-map/steps_seam_stale_base.md` with exactly:

```markdown
# Seam map: the `stale_base` cases of the steps' recording

Source: card `217474fe`; the steps' seam recording, `tests/scenario/recordings/seams/steps.json`, made by `am` at
`74cc2a0` (format 1); its 9 cases whose `call` is `stale_base`. The `am` tests behind them are mapped in
[test_stale_base.md](test_stale_base.md).

## Findings

1. **The real-git cases are not replayed.** Each case builds real repositories (a bare origin, a seed, a clone) and
   records their final state, not the git calls, so the step cannot be replayed over `FakeGitPort`; the 5 `ensure`
   cases are proved in two halves, as their rows say ([test_stale_base.md, Finding 1](test_stale_base.md#findings)).
   Milestone 5.

## Tests

Abbreviations: as in [test_worktree.md](test_worktree.md); `SB` is
`tests/modules/workflow/application/services/test_stale_base_service.py`; `SR` is
`tests/modules/workflow/application/services/test_stale_base_replay.py`; `S` is
`tests/modules/workflow/application/services/test_worktree_service.py`; `G` is
`tests/git/modules/workflow/adapters/test_git_cli.py`.

`SR::test_every_recorded_stale_base_case_is_mapped` fails the gate when the recording's `stale_base` cases change: 9
unique ids, exactly the 5 whose last call is `ensure` and the 4 whose last call is `commit_documents`, and of the 5
exactly the 2 that recorded `base_fast_forwarded`.

| case | verdict | `unlit` test | note |
|---|---|---|---|
| `a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches` | left | `SB::test_fast_forward_base[a checked-out clean base behind origin is merged ff-only]`, `S::test_ensure[a stale base is fast-forwarded and reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge ff-only in a clean checkout moves main and its files to origin]`, `G::test_what_each_stale_base_command_does_to_a_repository[a worktree cut from origin main after the base moved has nothing on top of main]` | real repositories (Finding 1); proved by the tests named |
| `a_base_that_is_not_checked_out_is_moved_by_update_ref` | left | `SB::test_fast_forward_base[a base checked out nowhere is moved by update-ref]`, `S::test_ensure[a stale base is fast-forwarded and reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[update-ref moves a base checked out nowhere]` | real repositories (Finding 1); proved by the tests named |
| `a_base_with_local_only_commits_is_never_touched` | left | `SB::test_fast_forward_base[local-only commits are never touched and no lock is taken]`, `S::test_ensure[a base that does not move is not reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base after a local-only commit fails]` | real repositories (Finding 1); proved by the tests named |
| `a_dirty_checked_out_base_is_left_alone` | left | `SB::test_fast_forward_base[a dirty checkout is left alone and the lock released]`, `S::test_ensure[a base that does not move is not reported]`, `G::test_what_each_stale_base_command_does_to_a_repository[status in an edited checkout prints the edit]` | real repositories (Finding 1); proved by the tests named |
| `without_the_flag_the_base_never_moves` | left | `S::test_ensure[without fast forward no stale base command runs]` | real repositories (Finding 1); proved by the test named |
| `a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` | left |  | `docs_commit` stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `a_branch_with_some_commits_of_this_plan_resumes_untouched` | left |  | `docs_commit` stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `a_dirty_worktree_keeps_a_stale_branch_as_it_is` | left |  | `docs_commit` stale-branch retirement: card `9f7e3355` (03.4.1.5) |
| `a_stale_branch_is_recreated_on_the_fetched_base` | left |  | `docs_commit` stale-branch retirement: card `9f7e3355` (03.4.1.5) |
```

- [ ] **Step 5: Edit `test_worktree.md`**

Apply this change to `docs/project/engine-test-map/test_worktree.md` (`diff` normal format against the file as it is at
this card's base: `<` lines go, `>` lines come; the last hunk appends 9 rows to the end of the `## Added` table):

```diff
15,16c15,18
< 3. **No repository lock yet.** `ensure`'s re-check and `worktree add` run with no repository lock, and the
<    `fast_forward` parameter and the `base_fast_forwarded` key are absent. Closed by card `217474fe`.
---
> 3. **The repository lock is a port with a fake.** `ensure` holds `RepositoryLock` around its re-check and its
>    `worktree add`, and the `fast_forward` parameter and the `base_fast_forwarded` key are here; what remains is the
>    adapter over `harness`'s `ProcessLocks`, the `harness` use case that holds a lock across a block, and the bootstrap
>    wiring. Closed by card `5c5fda84`.
19a22,24
> 5. **Threads on real git are proved in halves.** `S` shows the re-check and the add held under the lock, and the
>    re-check finding a worktree another thread or process added; `HL` shows two threads serialise on one lock. No tier
>    runs threads over real git through the service. Milestone 5.
33c38
< | `_is_registered`, `_is_live_worktree`, `_resolve_base`, `ensure` | `WorktreeService(git, files).ensure` in `unlit/modules/workflow/application/services/worktree_service.py`; the `git_runner=` parameter is gone (Finding 2) |
---
> | `_is_registered`, `_is_live_worktree`, `_resolve_base`, `ensure` | `WorktreeService(git, files, lock, stale_base).ensure` in `unlit/modules/workflow/application/services/worktree_service.py`; the `git_runner=` parameter is gone (Finding 2) |
34c39
< | `_ok`, `_checkout_of`, `fast_forward_base`, `_REPO_LOCKS`, `_REPO_LOCKS_GUARD`, `_repo_lock`, `git_lock` | card 03.4.1.3 (Finding 3) |
---
> | `_ok`, `_checkout_of`, `fast_forward_base`, `_REPO_LOCKS`, `_REPO_LOCKS_GUARD`, `_repo_lock`, `git_lock` | the table of [test_stale_base.md](test_stale_base.md#where-each-name-went) (Finding 3) |
45c50,52
< `G` is `tests/git/modules/workflow/adapters/test_git_cli.py`.
---
> `G` is `tests/git/modules/workflow/adapters/test_git_cli.py`; `PL` is
> `tests/modules/workflow/application/ports/test_repository_lock.py`; `HL` is
> `tests/modules/harness/adapters/test_process_lock.py`.
73,85c80,92
< | `test_every_spelling_of_one_repository_shares_one_lock:589` | left |  | the repository lock: card 03.4.1.3 |
< | `test_different_repositories_get_different_locks:602` | left |  | the repository lock: card 03.4.1.3 |
< | `test_concurrent_first_lookups_all_get_the_same_lock:611` | left |  | the repository lock: card 03.4.1.3 |
< | `test_eight_distinct_lanes_in_parallel_all_succeed:631` | left |  | threads and the repository lock: card 03.4.1.3 |
< | `test_two_threads_ensuring_the_same_worktree_both_succeed:685` | left |  | threads and the repository lock: card 03.4.1.3 |
< | `test_a_failed_add_releases_the_repository_lock:747` | left | `S::test_ensure[a folder that is not a registered worktree surfaces gits failure]`, `G::test_what_each_ensure_command_does_to_a_repository[add -b onto an existing unregistered folder is refused and registers nothing`, `though git has cut the branch]` | the git-error half proved here; the lock half: card 03.4.1.3 |
< | `test_a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock:771` | left | `S::test_ensure[a branch live at another path surfaces gits failure]`, `G::test_what_each_ensure_command_does_to_a_repository[add of a branch checked out at another path is refused]` | the git-error half proved here; the lock half: card 03.4.1.3 |
< | `test_a_different_repository_is_never_blocked_by_this_ones_lock:794` | left |  | the repository lock: card 03.4.1.3 |
< | `test_an_existing_worktree_takes_no_lock:813` | left |  | the repository lock: card 03.4.1.3 |
< | `test_the_repository_lock_is_reentrant:834` | left |  | the repository lock: card 03.4.1.3 |
< | `test_git_lock_is_keyed_by_the_resolved_repository:846` | left |  | the repository lock: card 03.4.1.3 |
< | `test_worktree_add_waits_for_the_git_lock_of_another_process:857` | left |  | the repository lock: card 03.4.1.3 |
< | `test_a_git_lock_timeout_propagates_and_no_worktree_is_added:915` | left |  | the repository lock: card 03.4.1.3 |
---
> | `test_every_spelling_of_one_repository_shares_one_lock:589` | left | `HL::test_one_object_per_real_path` | the lock's keying, layers and waiting are `ProcessLocks`'; the git lock's adapter: card `5c5fda84` (03.4.3.2) |
> | `test_different_repositories_get_different_locks:602` | left | `HL::test_the_file_differs_per_name_and_per_root` | the lock's keying, layers and waiting are `ProcessLocks`'; the git lock's adapter: card `5c5fda84` (03.4.3.2) |
> | `test_concurrent_first_lookups_all_get_the_same_lock:611` | left | `HL::test_two_registries_share_one_object_per_file` | the lock's keying, layers and waiting are `ProcessLocks`'; the git lock's adapter: card `5c5fda84` (03.4.3.2) |
> | `test_eight_distinct_lanes_in_parallel_all_succeed:631` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | Finding 5 |
> | `test_two_threads_ensuring_the_same_worktree_both_succeed:685` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | Finding 5 |
> | `test_a_failed_add_releases_the_repository_lock:747` | reshaped | `S::test_ensure[a folder that is not a registered worktree surfaces gits failure]`, `G::test_what_each_ensure_command_does_to_a_repository[add -b onto an existing unregistered folder is refused and registers nothing`, `though git has cut the branch]` | the lock released after git's error: the journal of `S` |
> | `test_a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock:771` | reshaped | `S::test_ensure[a branch live at another path surfaces gits failure]`, `G::test_what_each_ensure_command_does_to_a_repository[add of a branch checked out at another path is refused]` | the lock released after git's error: the journal of `S` |
> | `test_a_different_repository_is_never_blocked_by_this_ones_lock:794` | reshaped | `S::test_ensure[another repositorys lock never blocks this one]` | the other repository's lock is busy; this one's add runs |
> | `test_an_existing_worktree_takes_no_lock:813` | reshaped | `S::test_ensure[an existing worktree takes no lock]` | the repository's lock is busy; the call returns with no lock event |
> | `test_the_repository_lock_is_reentrant:834` | left | `HL::test_nesting_on_one_thread_takes_one_flock` | the lock's keying, layers and waiting are `ProcessLocks`'; the git lock's adapter: card `5c5fda84` (03.4.3.2) |
> | `test_git_lock_is_keyed_by_the_resolved_repository:846` | left | `HL::test_one_object_per_real_path` | the lock's keying, layers and waiting are `ProcessLocks`'; the git lock's adapter: card `5c5fda84` (03.4.3.2) |
> | `test_worktree_add_waits_for_the_git_lock_of_another_process:857` | left | `HL::test_a_lock_held_by_another_process_times_out_then_is_acquired` | the lock's keying, layers and waiting are `ProcessLocks`'; the git lock's adapter: card `5c5fda84` (03.4.3.2) |
> | `test_a_git_lock_timeout_propagates_and_no_worktree_is_added:915` | reshaped | `S::test_ensure[a busy lock stops the add]` | `RepositoryLockTimeoutError` propagates; no re-check, no add, no count |
89,90c96,97
< | `test_two_threads_recovering_the_same_rm_rf_worktree_both_succeed:1076` | left |  | threads and the repository lock: card 03.4.1.3 |
< | `test_a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock:1127` | left | `S::test_ensure[a stale path now holding a file surfaces gits failure from add -f]`, `G::test_what_each_ensure_command_does_to_a_repository[add -f onto a stale path now holding a file is refused and keeps the file]` | the git-error half proved here; the lock half: card 03.4.1.3 |
---
> | `test_two_threads_recovering_the_same_rm_rf_worktree_both_succeed:1076` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | Finding 5 |
> | `test_a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock:1127` | reshaped | `S::test_ensure[a stale path now holding a file surfaces gits failure from add -f]`, `G::test_what_each_ensure_command_does_to_a_repository[add -f onto a stale path now holding a file is refused and keeps the file]` | the lock released after git's error: the journal of `S` |
114a122,130
> | | added | `U::test_the_checkout_of_a_branch` | `am`'s `_checkout_of` without its git call |
> | | added | `E::test_a_repository_lock_timeout_carries_its_repository` | `RepositoryLockTimeoutError`'s attributes and its `str()` |
> | | added | `PL::test_holding_journals_the_lock_and_its_release` | `FakeRepositoryLock` pinned to the port; the journal given is kept as that object |
> | | added | `PL::test_a_block_that_raises_releases_the_lock_and_the_error_propagates` |  |
> | | added | `PL::test_a_busy_repository_times_out_holding_nothing` |  |
> | | added | `PL::test_another_repository_is_not_busy` |  |
> | | added | `PL::test_busy_may_change_between_holds` |  |
> | | added | `S::test_ensure[an existing worktree still fast-forwards its base]` | the stale base's lock is taken; the add's is not |
> | | added | `S::test_ensure[a busy lock stops the stale base]` | the timeout leaves `ensure` before the origin probe |
```

- [ ] **Step 6: Edit `steps_seam_worktree.md`**

Apply this change to `docs/project/engine-test-map/steps_seam_worktree.md` (same format):

```diff
8c8,10
< and whole message) and the recorded `all_git_calls` and `git_calls` against `FakeGitPort.calls`. `GR` replays a case
---
> and whole message) and the recorded `all_git_calls` and `git_calls` against `FakeGitPort.calls`. Its lock cases script
> `FakeGitPort` as a fresh repository, put a `holding` step's path in `FakeRepositoryLock.busy` for its inner steps, and
> assert each answer and the recorded `finished`. `GR` replays a case
17c19,22
< 2. **The lock cases.** 8 cases observe threads and the repository lock. Closed by card `217474fe`.
---
> 2. **The lock cases.** 8 cases observe threads and the repository lock. 2 are replayed over `FakeRepositoryLock` by
>    `R::test_a_lock_case_answers_what_am_recorded`; the 6 others build real repositories or run real threads and observe
>    the real lock (`locks_free`, `overlap_peak`), so each is proved in halves by the `S` rows and the `HL` test its row
>    names ([test_worktree.md, Finding 5](test_worktree.md#findings)). Milestone 5.
26c31,32
< unique ids, exactly the 16 replayed by `R`, the 3 replayed by `GR` and the 29 left. `GR::test_exactly_the_three_run_git_cases_are_replayed`
---
> unique ids, exactly the 16 replayed by `R::test_a_worktree_case_answers_what_am_recorded`, the 2 replayed by
> `R::test_a_lock_case_answers_what_am_recorded`, the 3 replayed by `GR` and the 27 left. `GR::test_exactly_the_three_run_git_cases_are_replayed`
66,71c72,77
< | `eight_distinct_lanes_in_parallel_all_succeed` | left |  | threads or the repository lock: card 03.4.1.3 |
< | `two_threads_ensuring_the_same_worktree_both_succeed` | left |  | threads or the repository lock: card 03.4.1.3 |
< | `a_failed_add_releases_the_repository_lock` | left |  | threads or the repository lock: card 03.4.1.3 |
< | `a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock` | left |  | threads or the repository lock: card 03.4.1.3 |
< | `a_different_repository_is_never_blocked_by_this_ones_lock` | left |  | threads or the repository lock: card 03.4.1.3 |
< | `an_existing_worktree_takes_no_lock` | left |  | threads or the repository lock: card 03.4.1.3 |
---
> | `eight_distinct_lanes_in_parallel_all_succeed` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
> | `two_threads_ensuring_the_same_worktree_both_succeed` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
> | `a_failed_add_releases_the_repository_lock` | left | `S::test_ensure[a folder that is not a registered worktree surfaces gits failure]`, `HL::test_an_exception_in_the_body_releases_both_layers` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
> | `a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock` | left | `S::test_ensure[a branch live at another path surfaces gits failure]`, `HL::test_an_exception_in_the_body_releases_both_layers` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
> | `a_different_repository_is_never_blocked_by_this_ones_lock` | replayed | `R::test_a_lock_case_answers_what_am_recorded[a_different_repository_is_never_blocked_by_this_ones_lock]` |  |
> | `an_existing_worktree_takes_no_lock` | replayed | `R::test_a_lock_case_answers_what_am_recorded[an_existing_worktree_takes_no_lock]` |  |
75,76c81,82
< | `two_threads_recovering_the_same_rm_rf_worktree_both_succeed` | left |  | threads or the repository lock: card 03.4.1.3 |
< | `a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock` | left |  | threads or the repository lock: card 03.4.1.3 |
---
> | `two_threads_recovering_the_same_rm_rf_worktree_both_succeed` | left | `S::test_ensure[a worktree another process created before the re-check is not added]`, `S::test_ensure[a fresh branch and no worktree are created from the local base]`, `HL::test_two_threads_serialise_on_the_in_process_layer` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
> | `a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock` | left | `S::test_ensure[a stale path now holding a file surfaces gits failure from add -f]`, `HL::test_an_exception_in_the_body_releases_both_layers` | real repositories or real threads and the real lock (Finding 2); proved in halves by the tests named |
```

- [ ] **Step 7: Run the map meta-tests and every gate**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: pass. A failure names the map line and the reference that does not resolve: fix the map, not the meta-test.

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green, `All checks passed!`, `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/workflow/application/services/test_stale_base_replay.py \
  docs/project/engine-test-map/test_stale_base.md docs/project/engine-test-map/steps_seam_stale_base.md \
  docs/project/engine-test-map/test_worktree.md docs/project/engine-test-map/steps_seam_worktree.md
git commit -m "docs(test-map): map am's stale-base tests and cases, and the lock rows of the worktree maps"
```

---

## Self-review against the spec

- §4.1 error → Task 1. §4.2 port → Task 2. §4.3 `checkout_of` → Task 1. §4.4 service, every step and error path → Task 2
  (`SB` rows 1–17). §4.5 fake → Task 2 (`PL`). §4.6 `WorktreeService` items 1–4 → Task 3 (`S` rows 22–29, lock events in
  every re-check row); constructor departs (departure 8 below). §5.1–5.7 → Tasks 1–5 as named. §6.1–6.4 → Task 5; §6.5
  untouched. §9 gates → every task's last run step, all three in Task 5.
- Departure 8 (found by dry-running this plan's code against `xarch`): `WorktreeService` takes `stale_base:
  StaleBaseService` as a fourth constructor argument instead of building it, because only `bootstrap/` may build a
  service.
- Every code block of this plan was applied to a throwaway copy of this card's base and run: Tasks 1–5 green on
  `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict`.
<!-- task-pipeline: validated -->
