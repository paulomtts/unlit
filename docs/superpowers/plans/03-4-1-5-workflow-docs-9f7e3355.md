# Card 03.4.1.5 — docs_commit backfill and stale-branch retirement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Before `docs_commit` commits the spec and the plan, stamp every unstamped commit of the task branch with the
current `Plan-Hash` trailer, and preserve-then-recreate a branch whose own commits all belong to an older plan.

**Architecture:** The pure rules (`is_stamped`, `split_commit`, `rebuild_commit`, `linear_range`, `excluded_range`,
`stale_ref`, two constants) join `application/logic/docs_commit.py`. A new port `Scratch` (a file outside every
repository, handed to `git hash-object`) gets a fake and an adapter `TempScratch` over `infra/files.py`'s `LocalFiles`.
A new service `DocsBackfillService(git, scratch, clock)` runs the two git sequences; `DocsCommitService` takes one as a
constructor parameter (the profile lets only `bootstrap/` build a service, as `WorktreeService` takes `StaleBaseService`),
calls `retire_stale_branch` then `backfill` after the partly-ignored check, and fills `backfilled` and `preserved_ref`. Services are proved over `FakeGitPort`; what each new git command does is proved on real git in the git
tier.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`; git through `GitPort` only.

**Spec:** `docs/superpowers/specs/03-4-1-5-workflow-docs-9f7e3355.md` (prepended below). Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md`,
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, and the previous card
`docs/superpowers/specs/03-4-1-4-workflow-docs-3429c885.md`.

## Global Constraints

- Gates, green on every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only (what a caller can rely on): no history, no implementation, no `am`.
- `tests/scenario/` and the `am` pin (`/home/mtts/Code/agent-manager-pin`) are read, never edited.
- Never loosen the profile, a guard, a gate or an existing test; existing expected call lists grow by the probes this
  card adds, and no assertion is dropped.
- Git only through `GitPort`; services never call `Path.resolve`, `os.environ` or the clock directly; the clock is the
  kernel's `Clock` (`unlit/kernel/time.py`), never a port in `application/ports/`.
- `GitPort`, `Files`, `GitCli` and `FakeGitPort` are not changed.
- The stale ref prefix is `refs/unlit/stale/`; the scratch folder prefix is `unlit-docs-commit-`; the reflog message is
  `docs_commit: backfill Plan-Hash <hash>`.
- Tests: whole results, whole `FakeGitPort.calls`, whole `FakeScratch.written`, `FakeClock.reads` asserted; fake shas
  are 40 hex characters; `NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)`; no wall clock; nothing skipped.
- Test ids carry no comma.
- Run `uv run xarch where <path>` before creating any file (every new path of this plan was checked).
- Never run a process-killing command by pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

### Two deviations from the spec, forced by the profile

Both were found by applying this plan's code to a scratch copy of the repository and running the gates there.

1. **§4.4: `DocsCommitService(git, files, backfill: DocsBackfillService)`, not `(git, files, scratch, clock)`.** The
   profile lets only `bootstrap/` build a class of `services/` (`parts.services.holds.classes.built_by`); a service
   that builds `DocsBackfillService` in its constructor fails `xarch check --strict`. The existing precedent is
   `WorktreeService(git, files, lock, stale_base: StaleBaseService)`. Tests build
   `DocsCommitService(git, files, DocsBackfillService(git, FakeScratch(), FakeClock(NOW)))`.
2. **§4.2: `TempScratch` goes through `LocalFiles`.** `xarch check --strict` requires every file of `adapters/` to import from `infra/` or `contract/`
(`parts.adapters.imports.must`); an adapter that only uses `tempfile` fails it (checked while writing this plan). So
`TempScratch` works through `unlit.infra.files.LocalFiles`, which gains one method,
`temporary_folder(prefix, parent=None) -> Path` (a `tempfile.mkdtemp` wrapper), and `TempScratch` takes
`TempScratch(parent: Path | None = None, files: LocalFiles | None = None)`. `TempScratch(parent)` keeps the spec's call
shape and its contract.

`DocsBackfillService` answers "does this git command succeed" through two purpose-named probes, `_resolves` and
`_descends`, not a generic `_succeeds(argv)`: a generic one is the same code as `StaleBaseService._ok`, which the
`no-duplicates` guard refuses.

## Review Focus

1. **A status of only whitespace** (git prints `"\n"`) must read as a clean worktree and retire the branch — pinned by
   `B::test_retire_stale_branch[a status of a lone newline is clean]` (Task 3).
2. **A commit carrying an `encoding` header** (a non-UTF-8 commit encoding) must keep it byte for byte when rebuilt —
   pinned by `U::test_a_rebuilt_commit[the parent is replaced and every other header kept]`, whose headers hold
   `encoding ISO-8859-1` (Task 1).
3. **A commit whose message is empty** after the header block must split to `""` (and so gain a trailer) — pinned by
   `U::test_a_raw_commit_splits_at_its_first_blank_line[an empty message]` (Task 1).
4. **A failing `update-ref` of the stale ref** must propagate before any `reset` runs, so nothing is discarded while the
   tip is unpreserved — pinned by `B::test_retire_stale_branch[a failing preserve propagates before any reset]` (Task 3).
5. **A signature header followed by another header** must stop dropping at the next header line (only the signature
   and its continuation lines go) — pinned by `U::test_a_rebuilt_commit[a gpgsig header and its continuation lines are
   dropped]`, whose headers carry `encoding UTF-8` after the signature (Task 1).

---

## The spec

The spec `docs/superpowers/specs/03-4-1-5-workflow-docs-9f7e3355.md`, verbatim below its marker; the
workflow commits both files together. Its sections map to tasks: §4.1 and §5.1 → Task 1; §4.2 and §5.2 → Task 2; §4.3
and §5.3 → Task 3; §4.4, §4.5 and §5.4 → Task 4; §5.6 → Task 5; §5.5 → Task 6; §4.6 and §6 → Task 7.

<!-- spec begins -->

#### Card 03.4.1.5 — workflow: docs_commit, backfilling the trailer and retiring a stale branch

Card `9f7e3355`, story S1 of milestone 4. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-4-workflow-design.md` (below **M4**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below **P3**), sections 5 to 7. The previous card,
`3429c885` (`docs/superpowers/specs/03-4-1-4-workflow-docs-3429c885.md`, below **C4**), brought the rest of the step
(`DocsCommitService`, the logic file, the git-tier table, both maps); it is the model and this card extends its files.

#### 1. What this card delivers

The middle of `am`'s `src/agent_manager/steps/docs_commit.py` at `74cc2a0`: `_is_stamped`, `_split_commit`,
`_SIGNATURE_HEADERS`, `_rebuild_commit`, `_resolves`, `_preserved`, `_git_ok` (l. 235-311), `_retire_stale_branch`
(l. 314-383), `_backfill` (l. 386-465), and the two calls `commit_documents` makes to them (l. 518-521) with the
`preserved_ref` key they add to its result. Before the documents are committed, every commit of the unmerged task branch
that carries no well-formed `Plan-Hash` trailer is rewritten to carry the current one, and a branch whose own commits all
belong to an older plan is preserved under a ref and recreated at its base. It delivers:

- the pure rules, added to `application/logic/docs_commit.py`;
- a new port `Scratch` (a file outside every repository, handed to `git hash-object`), its adapter `TempScratch` and its
  fake `FakeScratch`;
- a new service `DocsBackfillService` (the two git sequences), used by `DocsCommitService`, which now takes a `Scratch`
  and the kernel `Clock` and fills `backfilled` and `preserved_ref`;
- what each new git command does to a real repository, in the git tier;
- the rows this card owns in four maps: `test_docs_commit.md` (16 rows), `test_stale_base.md` (4 rows),
  `steps_seam_docs_commit.md` (17 rows, plus 2 of card `3429c885` whose recorded calls hold this card's probes),
  `steps_seam_stale_base.md` (4 rows);
- one section of `docs/project/engine-deviations.md`: the stale ref and the scratch folder are named for `unlit`
  (§4.6).

#### 2. Inherited constraints

- Code comes over as it is; a move may reshape layout, never behaviour, except an obvious defect, which is fixed and
  written up (card text; P3 §5 l. 112-116, P3 §6 l. 161-162; M4 §6 l. 123-125).
- Pure rules go to `application/logic/` or `domain/`; git, files, the clock behind a port or the kernel `Clock`; the
  sequence is a service (M4 §3 l. 55-66). `uv run xarch where` before every new file; every path of §3 was checked.
- A port lands with its first user (M4 §3 l. 74-75): `Scratch`'s user is `DocsBackfillService`, in this card. The clock
  is the kernel's `Clock` (`unlit/kernel/time.py`); a clock port is forbidden in `application/ports/` (its
  `xarch where` litmus: "a generic primitive with no business meaning (such as `Clock`) belongs in `kernel/`").
  `GitPort` and `Files` are reused unchanged.
- Git only through `GitPort` (M4 §3 l. 60-62). Services never call `Path.resolve`, `os.environ` or the clock directly.
- The engine speaks as `unlit` (P3 §5 l. 112-116; card text): `am`'s `refs/am/stale/` becomes `refs/unlit/stale/`, its
  scratch prefix `agent-manager-docs-commit-` becomes `unlit-docs-commit-`. The reflog message
  `docs_commit: backfill Plan-Hash <hash>`, the subject and the trailer have no `am` word and stay.
- Tests in their folder's tier and that tier's shape; no private names; nothing skipped or xfailed; no wall clock:
  the clock is a `FakeClock` and its `reads` are counted (M4 §6 l. 120-122, M4 §7 l. 128-131;
  `docs/project/testing.md`). The git tier imports only adapters and domain (C4 §3 "Why the step is proved in two
  halves"), so it writes the rebuilt commit texts literally, never through the logic.
- One map row per `am` test; a seam case not driven the same way is listed, not forced; a case where `unlit` differs
  because of a decided deviation is in the deviations file with its case id (M4 §7 l. 133-136; card text).
- No `#` comments; docstrings state the contract only (no `am`, no history). `tests/scenario/` and the `am` pin are read,
  never edited. Never loosen the profile, a guard, a gate or an existing test: existing expected call lists grow by
  the probes this card adds (that is the behaviour change), and no assertion is dropped.
- Test ids carry no comma (the map meta-test splits cells on commas).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, green on this card alone.

#### 3. Placement

| What | Path | Part / tier |
|---|---|---|
| `is_stamped`, `split_commit`, `rebuild_commit`, `linear_range`, `excluded_range`, `stale_ref`, `STALE_REF_PREFIX`, `BACKFILL_REFLOG` | `unlit/modules/workflow/application/logic/docs_commit.py` (add) | logic; unit `tests/modules/workflow/application/logic/test_docs_commit.py` (`U`, add) |
| `Scratch` | `unlit/modules/workflow/application/ports/scratch.py` (new) | ports; integration `tests/modules/workflow/application/ports/test_scratch.py` (`SC`, new) |
| `FakeScratch` | `tests/fakes/fake_scratch.py` (new) | fake |
| `TempScratch` | `unlit/modules/workflow/adapters/temp_scratch.py` (new) | adapter; unit `tests/modules/workflow/adapters/test_temp_scratch.py` (`TS`, new; real files in `tmp_path`, as `test_disk_files.py` does) |
| `DocsBackfillService` | `unlit/modules/workflow/application/services/docs_backfill_service.py` (new) | services; integration `tests/modules/workflow/application/services/test_docs_backfill_service.py` (`B`, new) |
| `DocsCommitService` gains the two calls | `unlit/modules/workflow/application/services/docs_commit_service.py` (edit) | services; `S` (`test_docs_commit_service.py`, edit) |
| shared argv builders and commit texts of `B`, `S`, `R` | `tests/modules/workflow/application/services/docs_commit_answers.py` (edit) | integration support file |
| seam replay | `tests/modules/workflow/application/services/test_docs_commit_replay.py` (`R`, edit), `test_stale_base_replay.py` (`SR`, untouched: its 4 retirement cases stay `left`) | integration |
| real-git commands | `tests/git/modules/workflow/adapters/test_git_cli.py` (`G`, edit), `repos.py` (edit) | git tier |

Why a second service: the two sequences are about 120 lines with tables of their own; `DocsCommitService` builds one
`DocsBackfillService(git, scratch, clock)` in its constructor and calls it, so the wiring stays one object. Why a port
for the scratch file: `GitPort.run` has no stdin, so `hash-object -w` reads a file, and that file must be outside the
worktree (a stray file there fails `review`'s porcelain check). Changing `GitPort` (frozen by card `175188b8`) is
avoided.

Why still two halves: `DocsBackfillService` and `DocsCommitService` are services; no tier runs them on real git
(C4 §3). `B` and `S` prove the commands, their order and the answers read; `G` proves what each command does to a real
repository. Milestone 5's whole-run replay runs them together.

#### 4. Observable behaviour

`W` is the worktree text, `base` the stripped base branch, `D` the plan hash, `S`/`P` the documents' relative texts.
Every git call is `git.run(["-C", W, ...])`. "Resolves `X`" means `["-C", W, "rev-parse", "--verify", "--quiet",
f"{X}^{{commit}}"]` returns (any `GitError` is "does not resolve").

##### 4.1 Pure rules — `application/logic/docs_commit.py` (add)

- `is_stamped(message: str) -> bool`: some line of `message.split("\n")` starts with `TRAILER_PREFIX` and the rest,
  right-stripped, is accepted by `gates.is_plan_hash`. Any well-formed hash counts, another plan's included;
  `Plan-Hash: zzz`, an upper-case hash, a 9-character hash, an indented line and `Plan-Hash:0123abcd` do not.
- `split_commit(raw: str) -> tuple[list[str], str]`: `raw` partitioned at its first `"\n\n"`: the header part split on
  `"\n"`, and the message after it, untouched (blank lines inside it kept). No `"\n\n"`: the headers are all of `raw`,
  the message `""`.
- `rebuild_commit(headers: list[str], parent: str, message: str) -> str`: `"\n".join(kept) + "\n\n" + message`, where
  `kept` is `headers` in order with each `parent <x>` line replaced by `parent <parent>`, and every `gpgsig` or
  `gpgsig-sha256` header dropped together with its continuation lines (lines starting with a space). A continuation
  line of any other header is kept. Every other header (`tree`, `author`, `committer`, `encoding`, ...) is kept byte
  for byte, so names, emails, dates and time zones survive. No `parent` line is added when there is none.
- `linear_range(listing: str) -> list[tuple[str, str]] | None`: the `(commit, parent)` pairs of a `git rev-list
  --parents` listing, in its order, blank lines skipped; `None` when any row has other than two tokens (a merge, or a
  root). An empty listing is `[]`.
- `excluded_range(base: str, origin_resolves: bool) -> list[str]`: `[f"^{base}"]`, plus `f"^origin/{base}"` when
  `origin_resolves`.
- `STALE_REF_PREFIX = "refs/unlit/stale/"`; `stale_ref(head_ref: str, tip: str, now: datetime) -> str`:
  `f"{STALE_REF_PREFIX}{head_ref.removeprefix('refs/heads/')}/{tip[:8]}-{now.strftime('%Y%m%dT%H%M%SZ')}"`. `now` is the
  kernel clock's reading, UTC by its contract; it is formatted as given.
- `BACKFILL_REFLOG = "docs_commit: backfill Plan-Hash {digest}"`: the reflog message of the backfill's branch move.
- `branch_carries` (existing) is reused for "this message carries `D`": whole-line equality on stripped lines.

Each constant has a docstring stating its contract, in the file's existing style.

##### 4.2 The port `Scratch`, its fake and its adapter

`Scratch(Protocol)`, docstring "Where the workflow writes a file it hands to a program and then forgets":

- `holding(content: bytes) -> AbstractContextManager[Path]`: a context manager whose value is the absolute path of a
  file holding exactly `content`, alone in a new folder outside every repository. Leaving it removes the file and its
  folder whatever the block raised; the block's exception propagates.

`FakeScratch(path: Path = Path("/scratch/unlit-docs-commit-fake/commit"), journal: list[list[str]] | None = None)`:
`holding(content)` appends `content` to `written`, appends `["hold", str(path)]` to `journal`, yields `path`, and on
leaving appends `["release", str(path)]` whatever the block raised. `journal` is the list given, kept as that object
(pass `FakeGitPort.calls` to read holds interleaved with git argvs, as `FakeRepositoryLock` does), else a new list.
Nothing touches the disk.

`TempScratch(parent: Path | None = None)`: `holding` makes a folder with `tempfile` under `parent` (else the system's
temporary folder), its name starting `unlit-docs-commit-`, writes `content` to `commit` in it, yields that path, and
removes the folder on leaving, an exception included. Two holdings never share a folder.

##### 4.3 `DocsBackfillService(git: GitPort, scratch: Scratch, clock: Clock)`

#### `retire_stale_branch(worktree: str, base_branch: str, digest: str, documents: tuple[str, str]) -> str | None`

Contract: preserves and recreates a branch whose own commits all belong to an older plan; returns the preserved ref, or
`None` when nothing was done. No commit is rewritten. Sequence:

1. Resolves `base`, else `None` (one call).
2. `symbolic-ref -q HEAD`: a `GitError` (detached `HEAD`) is `None`; `ref = out.strip()`; not starting `refs/heads/`
   is `None`.
3. Resolves `origin/<base>` → `excluded = excluded_range(base, ...)`.
4. `rev-list --parents HEAD <excluded...> --` → `linear_range`; `None` (a merge or a root) or `[]` is `None`.
5. For each commit, in the listing's order (newest first): `cat-file commit <sha>`; its message (`split_commit`) not
   `is_stamped`, or carrying `D` (`branch_carries(message, D)`), is `None` at once, with no further `cat-file`.
6. `status --porcelain -- . :(exclude)<S> :(exclude)<P>`: anything but whitespace is `None` (work a person or a killed
   run left).
7. `rev-parse --verify HEAD^{commit}` → `tip` (stripped).
8. `stale = stale_ref(ref, tip, clock.now())`: the clock is read exactly once, here and nowhere else.
9. `update-ref <stale> <tip>`.
10. Resolves `origin/<base>` again; if it does and `merge-base --is-ancestor <base> origin/<base>` succeeds, the new
    base is `origin/<base>`, else `<base>` (a `GitError` of `merge-base` is "no").
11. `reset --hard -q <new base>`; returns `stale`.

A `GitError` of steps 4, 5, 6, 7, 9 or 11 propagates as that object (after step 9 the preserved ref stays written).

#### `backfill(worktree: str, base_branch: str, digest: str) -> list[str]`

Contract: stamps every unstamped commit of `base..HEAD` (excluding `origin/<base>`) with `D`; returns the pre-rewrite
shas of the commits that gained the trailer, oldest first. Commits before the first unstamped one keep their shas; from
there on each is recreated on its recreated parent with its tree, author and committer lines as they were; the branch
moves once, as a compare-and-swap. Nothing is reset, checked out or rebased, so the index and the working tree are
untouched. Sequence:

1. Resolves `base`, else `[]`.
2. `symbolic-ref -q HEAD`: a `GitError` is `[]`; `ref = out.strip()`.
3. `rev-parse --verify HEAD^{commit}` → `old_tip` (stripped).
4. Resolves `origin/<base>` → `excluded`.
5. `rev-list --reverse --topo-order --parents <old_tip> <excluded...> --` → `linear_range`; `None` is `[]`.
6. `cat-file commit <sha>` for every listed commit, oldest first, all before any write.
7. The first commit whose message is not `is_stamped`; none (an empty range included) is `[]`, nothing written.
8. `parent` = that commit's listed parent. For it and every later commit, in order: split it; if its message is not
   stamped, `message = with_trailer(message, D)` and its original sha is appended to the result; then inside
   `scratch.holding(rebuild_commit(headers, parent, message).encode("utf-8")) as path`,
   `parent = git.run([..., "hash-object", "-t", "commit", "-w", str(path)]).strip()`. A stamped commit after the first
   unstamped one is rebuilt with its message byte for byte (its sha changes because its parent did).
9. `update-ref -m <BACKFILL_REFLOG with D> <ref> <parent> <old_tip>`; a branch moved since step 3 makes git refuse,
   and that `GitError` propagates; returns the list.

A `GitError` of steps 3, 5, 6, 8 or 9 propagates as that object; the scratch file of a failing `hash-object` is still
released.

##### 4.4 `DocsCommitService(git: GitPort, files: Files, scratch: Scratch, clock: Clock)` (edit)

Unchanged up to and including the `PartlyIgnoredDocumentsError` check (C4 §4.4 steps 1-5), except that the stripped
`base = required_base_branch(base_branch)` is now kept. Then, before the both-ignored return:

- `preserved = DocsBackfillService(...).retire_stale_branch(W, base, D, (S, P))`;
- `backfilled = ....backfill(W, base, D)` (after a retirement the range is empty, so it is `[]`).

Every return (both ignored; nothing staged and the branch carries `D`; committed) is `{"plan_hash": D, "backfilled":
backfilled, "documents_committed": ...}`, plus a fourth key `"preserved_ref": preserved` only when a branch was
retired. Because the backfill runs before `add`, drafts a role committed holding the documents themselves are stamped,
nothing is staged, and `log` then finds `D` instead of raising `UntaggedDocumentsError`. Documents git ignores still get
their drafts backfilled. The step's only `reset` is the retirement's `reset --hard -q <base>`, run only on a clean
worktree after the tip is preserved; it never runs `add -A`, `add .`, `--all`, `--amend`, `clean`, `push`, `rm`,
`restore`, `rebase`, `filter-branch`, `cherry-pick` or `checkout -f`.

Docstring (contract only, replacing "`backfilled` (always `[]`)"): `backfilled` lists the pre-rewrite shas of the
commits that gained the trailer, oldest first; `preserved_ref` is present only when a stale branch was preserved and
recreated at its base.

##### 4.5 The probes on a branch with nothing to do

On a repository on `main` with `base` `main` and no `origin` (every existing `S` row, and the recorded
`the_step_runs_no_forbidden_git_verb_documents_only`), the nine calls after the two `check-ignore`s are, exactly:
resolves `main`; `symbolic-ref -q HEAD` (`refs/heads/main\n`); resolves `origin/main` (fails, exit 1);
`rev-list --parents HEAD ^main --` (`""`); resolves `main`; `symbolic-ref -q HEAD`; `rev-parse --verify HEAD^{commit}`
(the tip); resolves `origin/main` (fails); `rev-list --reverse --topo-order --parents <tip> ^main --` (`""`).
That is six distinct argvs, three of them asked twice; `docs_commit_answers.py` gains `probes(tip, worktree=WT)` (the
nine in order) and `on_main(tip, worktree=WT)` (their answers), and every existing `S` and `R` script that passes the
partly-ignored check gains them.

##### 4.6 The deviation

Section `## The stale-branch ref and the scratch folder are named for unlit` in `docs/project/engine-deviations.md`,
in the file's shape:

- **`am`.** Preserves a stale branch at `refs/am/stale/<branch>/<sha8>-<stamp>` and writes rebuilt commits under a
  temporary folder named `agent-manager-docs-commit-...`.
- **`unlit`.** `refs/unlit/stale/<branch>/<sha8>-<stamp>` and `unlit-docs-commit-...`: the engine speaks as `unlit`
  (P3 §5).
- **Differs from.** The `stale_base` cases `a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` and
  `a_stale_branch_is_recreated_on_the_fetched_base` (their returned `preserved_ref` and observed refs) and the
  `docs_commit` cases `the_step_runs_no_forbidden_git_verb_unstamped_drafts` and
  `the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` (the `hash-object` path in their recorded calls). The
  `unlit` pins are `U::test_the_stale_ref_names_the_branch_the_tip_and_the_time` and
  `TS::test_the_file_is_alone_in_a_folder_named_for_unlit` (full paths in the section).
- **Commit.** The sha of the commit that lands `stale_ref` (the implementer fills it in).
- **Milestone 5.** The replay must expect `refs/unlit/stale/` where the recordings say `refs/am/stale/`, also inside the
  `stale_branch_gate` warning that names the ref; the scratch path is masked in the recordings apart from its prefix.

No other deviation is decided: no defect was found in the code this card brings.

#### 5. Tests

Whole results, whole `FakeGitPort.calls`, whole `FakeScratch.written` and `FakeClock.reads` are asserted. Fake shas are
40 hex characters, distinct per role (for example `"1" * 40` for the base tip, `"a" * 40`, `"b" * 40`, `"c" * 40` for
drafts A, B, C, and `"d" * 40`... for their rebuilds); `NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)`.
`docs_commit_answers.py` gains the argv builders `resolves(rev)`, `head_ref()`, `head_tip()`, `listing(excluded)`,
`ordered(tip, excluded)`, `cat(sha)`, `hashed(path)`, `moved(ref, new, old, digest)`, `dirty(spec, plan)`,
`preserve(ref, tip)`, `is_ancestor(base)`, `reset(target)`, and a `raw(tree, parent, author, committer, message,
extra_headers=())` builder of `cat-file commit` text; each with a one-line docstring, as the file's builders have.

##### 5.1 Unit — `U` (add to `tests/modules/workflow/application/logic/test_docs_commit.py`)

- `test_whether_a_message_is_stamped`, table, ids: `the current hash`, `another plan's hash`, `a hash with trailing
  spaces`, `a malformed hash` (`zzz`), `an upper-case hash`, `a nine-character hash`, `an indented trailer`, `no space
  after the colon`, `an empty message`.
- `test_a_raw_commit_splits_at_its_first_blank_line`, table: headers and message; a message holding blank lines kept
  whole; a raw text with no blank line.
- `test_a_rebuilt_commit`, table, whole text: `the parent is replaced and every other header kept`, `a gpgsig header and
  its continuation lines are dropped`, `a gpgsig-sha256 header is dropped`, `a continuation of another header is kept`,
  `a root commit gains no parent`, `the message is carried byte for byte`.
- `test_a_linear_range`, table: empty → `[]`; two rows → pairs in order; blank lines skipped; a row with three tokens →
  `None`; a row with one token → `None`.
- `test_the_excluded_range` (with and without origin).
- `test_the_stale_ref_names_the_branch_the_tip_and_the_time`: `refs/heads/task-1`, a tip starting `7fc72f9f`, `NOW` →
  `refs/unlit/stale/task-1/7fc72f9f-20261203T020707Z`; `refs/heads/feat/x` keeps its slash.
- `test_the_backfill_reflog_message`.

##### 5.2 Port, fake, adapter — `SC` and `TS` (new)

`SC::test_the_fake_holds_the_content_and_releases_it` (yields its path, `written` holds the bytes, journal hold then
release); `SC::test_the_fake_releases_when_the_block_raises` (the exception propagates as that object);
`SC::test_the_fake_journals_into_a_given_list` (the very list).

`TS::test_the_file_holds_exactly_the_content` (bytes with `\r\n` and `\xff` back as they are);
`TS::test_the_file_is_alone_in_a_folder_named_for_unlit` (under the given parent, folder name starts
`unlit-docs-commit-`, file name `commit`, nothing else in the folder); `TS::test_the_folder_is_removed_after_the_block`;
`TS::test_the_folder_is_removed_when_the_block_raises`; `TS::test_two_holdings_never_share_a_folder`;
`TS::test_without_a_parent_the_folder_is_in_the_system_temporary_folder` (under `tempfile.gettempdir()`).

##### 5.3 Integration — `B` `test_docs_backfill_service.py` (new)

`test_backfill`, table (given: git answers; then: the result or the error, the whole calls, the scratch's `written`):

1. `unstamped drafts gain the current hash and the stamped one is rebuilt untouched` — A (unstamped, message ending in a
   `Co-Authored-By` block, a foreign author and dates with time zones), B (`Plan-Hash: 0123abcd`), C (unstamped): result
   `[A, C]`; three `hash-object`s; `written` is A rebuilt on the base with the trailer joining its `Co-Authored-By`
   block, B rebuilt on A' with its message byte for byte, C rebuilt on B' with the trailer; one `update-ref -m
   "docs_commit: backfill Plan-Hash <D>" refs/heads/task C' C` (am 508, 653);
2. `a branch with nothing unstamped is left exactly as it was`: `[]`, the calls end at the last `cat-file` (am 558);
3. `commits below the first unstamped keep their shas`: one `hash-object`, rebuilt on the stamped commit's original sha
   (am 574);
4. `a malformed plan hash does not count as stamped`: `draft\n\nPlan-Hash: zzz` gains `\nPlan-Hash: <D>\n` after it
   (am 673);
5. `a branch moved meanwhile makes the update-ref refuse`: `update-ref` raises `GitError` (exit 128, `cannot lock ref
   ... but expected ...`), that object propagates (am 690);
6. `a merge in range leaves the branch untouched`: a three-token row, `[]`, no `cat-file` (am 714);
7. `a root commit in range leaves the branch untouched`: a one-token row (am 732);
8. `an unresolvable base leaves the branch untouched`: one call (am 743);
9. `a detached head leaves the branch untouched`: two calls (am 754);
10. `commits reachable from origin base are never rewritten`: origin resolves; the `rev-list` argv carries
    `^origin/main`; only the task commit is listed and stamped (am 768);
11. `a signed commit is rewritten unsigned`: a `gpgsig` header with continuation lines is absent from `written`, its
    author line kept (am 787);
12. `an empty range writes nothing`;
13. `a failing hash-object propagates and its scratch file is released`.

`test_each_scratch_file_is_released_before_the_next_is_held`: `FakeScratch(journal=git.calls)` on row 1's answers;
the calls interleave `hold`, `hash-object`, `release` three times, then `update-ref`.

`test_retire_stale_branch`, table (then: the returned ref or `None`, the whole calls, `clock.reads`):

1. `a branch holding only an older plan's commits is preserved and recreated`: one commit stamped `11111111`, clean
   status: `refs/unlit/stale/task-1/<tip8>-20261203T020707Z`; `update-ref <stale> <tip>`, origin asked again (fails),
   `reset --hard -q main`; one clock read (am `test_stale_base.py` 139);
2. `a branch with some commits of this plan resumes untouched`: the newest commit carries `D`: `None` after one
   `cat-file`; no clock read (am 155);
3. `a dirty worktree keeps a stale branch as it is`: status `?? scratch.txt\n`: `None`, no `update-ref`, no clock read
   (am 170);
4. `a stale branch is recreated on the fetched base`: origin resolves both times, `merge-base --is-ancestor main
   origin/main` succeeds: `reset --hard -q origin/main`; `rev-list` carries `^origin/main` (am 184);
5. `a local base ahead of origin is the new base`: `merge-base` fails (exit 1): `reset --hard -q main`;
6. `an unstamped commit keeps the branch for the backfill`: `None`;
7. `a malformed hash keeps the branch`: `None`;
8. `this plan's hash inside a longer line does not keep the branch`: `x Plan-Hash: <D>` beside a valid other stamp:
   retired;
9. `an empty range retires nothing`; 10. `a merge in range retires nothing`; 11. `an unresolvable base retires
   nothing`; 12. `a detached head retires nothing`; 13. `a head outside refs/heads retires nothing`;
14. `a failing reset propagates after the tip is preserved`: the calls hold the `update-ref` of the stale ref.

##### 5.4 Integration — `S` (edit `test_docs_commit_service.py`)

`DocsCommitService(git, files, FakeScratch(), FakeClock(NOW))` everywhere. Every existing `test_commit_documents` row
that passes the partly-ignored check gains `on_main` answers and the §4.5 probes in its expected calls, between the two
`check-ignore`s and what follows; `both ignored are hashed and neither added nor committed` now expects the two
`check-ignore`s and the probes, still no `add`, `commit` or `log`. The result-keys assertion becomes `list(outcome) ==
list(then)` (the order of the expected dict, a fourth key included). New rows:

- `drafts on the branch are backfilled before the documents are committed`: the drafts of `B` row 1, result
  `backfilled == [A, C]`, the calls the recording's `unstamped_drafts` case holds (am 322 `unstamped_drafts`, 508);
- `drafts that already hold the documents are stamped instead of raising`: one unstamped draft; `diff --cached` `""`;
  `log` (asked after the `update-ref`) carries `D`: `{backfilled: [draft], documents_committed: True}` (am 588);
- `ignored documents still get their drafts backfilled`: both ignored, the drafts of row 1:
  `{backfilled: [A, C], documents_committed: False}`, no `add` (am 873);
- `a stale branch is retired before the documents are committed`: the result's fourth key `preserved_ref`; the
  backfill then reads the base tip as `HEAD` (a sequence answer) and an empty range;
- `a refused backfill update-ref propagates before any add` (am 690).

`test_the_step_runs_no_forbidden_git_verb` keeps every assertion over every row and gains the `unstamped_drafts` row
(am 322 `unstamped_drafts`) and the non-vacuity check `any("update-ref" in argv ...)`. The retirement row is the one row
holding `reset`: the test asserts the only `reset` argv over all rows is `[..., "reset", "--hard", "-q", <base>]`
preceded in the same row by the stale ref's `update-ref`, and every other forbidden verb stays forbidden everywhere.

`test_a_second_call_after_a_backfill_is_a_no_op` (am 637): one service, two calls; the second listing is all stamped
and nothing is staged; the second result is `{backfilled: [], documents_committed: True}`, no second `update-ref`.

##### 5.5 Git tier — `G` (edit `test_git_cli.py`, `repos.py`)

`repos.py` gains `commit_object(folder, tree, parent, author, committer, message, extra_headers=()) -> str` (writes the
raw commit text to a file in the test's `tmp_path`, outside the repository, runs `hash-object -t commit -w` on it and
returns the sha, as `am`'s signed-commit test does: authors, committers, dates and time zones are chosen literally, and
no environment variable is set, since `GitCli` takes none) and `drafts(root, tmp) -> dict[str, str]` (`task` off
`main`: A, B, C as in `B` row 1, each a `commit_object` of a tree holding its file, `refs/heads/task` moved to C).

`DOCS_COMMIT_COMMANDS` gains rows, ids:

- `rev-parse verify quiet of a base that does not exist fails with exit 1`;
- `symbolic-ref of a branch prints its ref`; `symbolic-ref of a detached head fails with exit 1`;
- `rev-list parents lists the task commits newest first with their parent`;
- `rev-list reverse topo-order parents lists them oldest first`;
- `rev-list parents of a range holding a merge prints a row with two parents`;
- `rev-list parents of an orphan branch prints a root row`;
- `rev-list parents excluding origin main leaves out what origin holds`;
- `cat-file commit prints the headers and the message verbatim` (author and committer with their time zones);
- `cat-file commit of a signed commit prints its gpgsig header and continuation lines`;
- `hash-object of a rebuilt commit keeps its tree and identity and git reads its trailers` (the text written literally:
  `%(trailers:key=Plan-Hash,valueonly)` is `D`, `Co-Authored-By` still parsed, `%an%ae%ad%cn%ce%cd` as the original's)
  (am 508);
- `update-ref with a message and the old tip moves the branch once and writes the reflog line` (am 653);
- `update-ref with an old tip the branch has moved from fails` (`but expected`) (am 690);
- `update-ref to a commit of the same tree leaves the index and the worktree as they were` (a staged and an edited file;
  `status --porcelain --untracked-files=all` unchanged) (am 612);
- `status porcelain excluding the untracked documents prints nothing`; `status porcelain excluding the documents prints
  another untracked file`;
- `reset hard to the base after preserving the tip keeps the tip at the stale ref` (am `test_stale_base.py` 139).

The stale-base table's `merge-base` rows already prove `merge-base --is-ancestor` (exit 0 and exit 1); the map names
them.

##### 5.6 Seam replay — `R` (edit `test_docs_commit_replay.py`)

Sets: `PURE` 9, `REFUSED` 16, `RETURNED` 1 (unchanged), a new `CALLED` 4, and `REAL` 30 (the 15 of card `3429c885`
still left and the 15 cases of this card that record no calls). `LATER` is removed.
`test_every_recorded_docs_commit_case_is_mapped` asserts `[9, 16, 1, 4, 30]`, the union equal to the 60 ids, and in
addition that every `CALLED` case recorded a non-empty `all_git_calls`.

`CALLED`: `the_step_runs_no_forbidden_git_verb_documents_only`, `the_step_runs_no_forbidden_git_verb_unstamped_drafts`,
`the_backfill_moves_the_ref_once_and_records_it_in_the_reflog`, `ignored_documents_run_no_add_and_no_commit`.
`test_a_called_case_runs_the_calls_am_recorded`, over `CALLED`: the case's documents in `FakeFiles` as now; a
`FakeGitPort` scripted per case with what the real repository answered (on main for the first and last, with the
drafts A=`<sha:19>`, B=`<sha:21>`, C=`<sha:20>` for the middle two, rewritten tip `<sha:22>`); each `<sha:N>` stands for
`f"{N:040d}"`, and the recorded `hash-object` path for `FakeScratch`'s path. Asserted: the answer equals the recorded
`returned` with that substitution, and `git.calls` equals the recorded `all_git_calls` with `<case>` expanded and that
substitution. The reflog the third case observes is proved by `G`.

`test_a_returned_case_answers_what_am_recorded` scripts the §4.5 probes too; its answer is unchanged.

#### 6. The maps

##### 6.1 `test_docs_commit.md`

- Header keeps "Cards `3429c885` and `9f7e3355`"; abbreviations gain `B`, `SC`, `TS`.
- Findings: Finding 1 also names `B` (the backfill and the retirement are proved in the same two halves). Finding 2 is
  replaced by: **A commit whose raw object is not UTF-8 text** makes `cat-file`'s decoding raise
  `UnicodeDecodeError` out of the step, as in `am`; no test pins it. Milestone 5, the maintainer's call.
- "Where each name went": `_is_stamped`, `_split_commit`, `_SIGNATURE_HEADERS`, `_rebuild_commit` → `is_stamped`,
  `split_commit`, `rebuild_commit` in `logic/docs_commit.py`; `_resolves`, `_git_ok` → `DocsBackfillService`'s handling
  of a `GitError` as "no"; `_preserved` → `DocsCommitService`'s fourth key; `_backfill`, `_retire_stale_branch` →
  `DocsBackfillService(git, scratch, clock).backfill` / `.retire_stale_branch`; the `tempfile` folder → `Scratch`,
  `TempScratch`; `OTHER_HASH`, `DRAFT_AUTHOR`, `_task_branch`, `_commit_file`, `_drafts_scenario`, `_identity` →
  `docs_commit_answers.py` builders and `repos.py`'s `commit_object` and `drafts`; `_rev`, `_range`, `_digest` → `G`'s
  observers and `B`'s literal shas.
- Rows l. 508, 558, 574, 588, 612, 637, 653, 673, 690, 714, 732, 743, 754, 768, 787, 873: `reshaped`, each naming its
  `B` row, `S` row or test, and `G` row of §5.3-§5.5, note "proved in two halves (Finding 1)". Row l. 322: the note
  becomes "both parameters: `[drafts on the branch are backfilled before the documents are committed]` is
  `unstamped_drafts`". Rows citing `[both ignored are hashed and neither added nor committed]` keep it (its id is
  unchanged); the l. 860 note becomes "no `add` and no `commit`; the calls are the two check-ignores and the probes".
- Added: the `U`, `SC`, `TS` tests, `B` rows 12-13 and retirement rows 5-14, `S`'s retirement row,
  `test_each_scratch_file_is_released_before_the_next_is_held`.

##### 6.2 `test_stale_base.md`

Rows l. 139, 155, 170, 184 `reshaped`, naming `B::test_retire_stale_branch[...]` rows 1-4, `S::test_commit_documents[a
stale branch is retired before the documents are committed]` (l. 139), and the `G` rows (status with excludes, reset
after preserving, the stale-base table's `merge-base` rows for l. 184); note "proved in two halves (Finding 1); the ref
is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md))". "Where each name went": `_documents`,
`_commit_documents`, `repo` → `write_documents`, `init_repo` of `repos.py` and `S`'s table. Abbreviations gain `B`.

##### 6.3 `steps_seam_docs_commit.md`

Source line names cards `3429c885` and `9f7e3355`. Finding 2 is removed (the returned case now scripts the probes); the
meta-test sentence names the five sets with their new counts. Rows: the four `CALLED` cases `replayed`,
`R::test_a_called_case_runs_the_calls_am_recorded[<id>]` (the reflog case's note: "the reflog: `G` `[update-ref with a
message ...]`"); the 15 other cases of this card `left`, "real repositories (Finding 1); proved by the tests named",
each naming the `B`/`S`/`G` tests of its `am` test; the returned case's note drops "(Finding 2)".

##### 6.4 `steps_seam_stale_base.md`

The 4 retirement rows stay `left` ("real repositories (Finding 1); proved by the tests named"), now naming the tests of
§6.2, plus "the recorded ref is `refs/am/stale/` (deviation)".

#### 7. Out of scope

- Wiring `TempScratch`, `SystemClock` and the services into a controller use case (the subtask walk, S6) and anything of
  milestone 5 (`runs`, the outer replay).
- The integrate step (card 03.4.1.6), `stale_branch_gate` (already in `gates.py`, untouched), `review`'s own range
  check.
- Changing `GitPort`, `Files`, `GitCli` or `FakeGitPort`.
- Replaying the 4 retirement cases of `stale_base` or the real-repository `docs_commit` cases on real git: they record
  repository states, not calls (Finding 1 of each map).
- The two partly-ignored cases that record calls (`only_one_ignored_document_raises_before_any_add_*`): card
  `3429c885`'s rows, unchanged.

#### 8. Risks for the planner

- `FakeGitPort` keys answers by whole argv: `symbolic-ref`, "resolves `main`" and "resolves `origin/main`" are asked
  twice, `rev-parse --verify HEAD^{commit}` twice with different answers after a retirement (use a sequence answer).
- The `status` exclude pathspecs with the documents in an untracked folder: the git row of §5.5 pins that git prints
  nothing, which the retirement depends on.
- `with_trailer` joins a `Plan-Hash: zzz` last paragraph as a trailer block; the expected text of `B` row 4 follows from
  that rule, not from a guess.
- Adding the probes to every existing row is the largest edit; build the expected lists from `probes()` so each row
  reads as before plus one splice.
- Test ids: no commas, and the map cells cite them verbatim.

<!-- spec ends -->

## File structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/workflow/application/logic/docs_commit.py` | modify | pure rules: stamped?, split, rebuild, linear range, excluded range, stale ref, reflog message |
| `tests/modules/workflow/application/logic/test_docs_commit.py` | modify (`U`) | unit tests of those rules |
| `unlit/modules/workflow/application/ports/scratch.py` | create | the `Scratch` port |
| `tests/fakes/fake_scratch.py` | create | `FakeScratch` |
| `tests/modules/workflow/application/ports/test_scratch.py` | create (`SC`) | the fake through the port |
| `unlit/infra/files.py` | modify | `LocalFiles.temporary_folder` |
| `unlit/modules/workflow/adapters/temp_scratch.py` | create | `TempScratch` |
| `tests/modules/workflow/adapters/test_temp_scratch.py` | create (`TS`) | real files in `tmp_path` |
| `tests/modules/workflow/application/services/docs_commit_answers.py` | modify | argv builders, commit texts, scripted branches |
| `unlit/modules/workflow/application/services/docs_backfill_service.py` | create | `DocsBackfillService` |
| `tests/modules/workflow/application/services/test_docs_backfill_service.py` | create (`B`) | both sequences over fakes |
| `unlit/modules/workflow/application/services/docs_commit_service.py` | modify | wiring, `backfilled`, `preserved_ref` |
| `tests/modules/workflow/application/services/test_docs_commit_service.py` | rewrite (`S`) | probes spliced in, new rows |
| `tests/modules/workflow/application/services/test_docs_commit_replay.py` | rewrite (`R`) | `CALLED` set, probes in the returned case |
| `tests/git/modules/workflow/adapters/repos.py` | modify | `commit_object`, `drafts` |
| `tests/git/modules/workflow/adapters/test_git_cli.py` | modify (`G`) | new `DOCS_COMMIT_COMMANDS` rows |
| `docs/project/engine-test-map/test_docs_commit.md`, `test_stale_base.md`, `steps_seam_docs_commit.md`, `steps_seam_stale_base.md` | modify | the maps |
| `docs/project/engine-deviations.md` | modify | the stale-ref and scratch-folder section |

---

### Task 1: The pure rules

**Files:**
- Modify: `unlit/modules/workflow/application/logic/docs_commit.py` (imports at the top; new code appended at the end)
- Test: `tests/modules/workflow/application/logic/test_docs_commit.py` (imports at the top; new tests appended)

**Interfaces:**
- Consumes: `TRAILER_PREFIX` (same file), `gates.is_plan_hash(value: object) -> bool`.
- Produces (later tasks import these exact names from
  `unlit.modules.workflow.application.logic.docs_commit`):
  - `STALE_REF_PREFIX: str = "refs/unlit/stale/"`
  - `BACKFILL_REFLOG: str = "docs_commit: backfill Plan-Hash {digest}"` (use `.format(digest=...)`)
  - `is_stamped(message: str) -> bool`
  - `split_commit(raw: str) -> tuple[list[str], str]`
  - `rebuild_commit(headers: list[str], parent: str, message: str) -> str`
  - `linear_range(listing: str) -> list[tuple[str, str]] | None`
  - `excluded_range(base: str, origin_resolves: bool) -> list[str]`
  - `stale_ref(head_ref: str, tip: str, now: datetime) -> str`

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/logic/test_docs_commit.py`, replace the import block at the top with:

```python
import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from unlit.modules.workflow.application.logic.docs_commit import (
    BACKFILL_REFLOG,
    STALE_REF_PREFIX,
    SUBJECT_TEMPLATE,
    TRAILER_PREFIX,
    branch_carries,
    excluded_range,
    is_stamped,
    linear_range,
    missing_document,
    not_a_worktree,
    plan_hash,
    rebuild_commit,
    required_base_branch,
    required_inside,
    required_relative_path,
    required_title,
    required_worktree,
    split_commit,
    stale_ref,
    with_trailer,
)
from unlit.modules.workflow.application.logic.gates import is_plan_hash
```

and below the existing constants (`DIGEST`, `HASH`, `P`, `ROOT`) add:

```python
NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)
TIP = "7fc72f9f" + "a" * 32
```

Append at the end of the file:

```python
@pytest.mark.parametrize("message, stamped", [
    pytest.param(f"subject\n\nPlan-Hash: {DIGEST}\n", True, id="the current hash"),
    pytest.param("subject\n\nPlan-Hash: 0123abcd\n", True, id="another plan's hash"),
    pytest.param(f"subject\n\nPlan-Hash: {DIGEST}   \n", True, id="a hash with trailing spaces"),
    pytest.param("subject\n\nPlan-Hash: zzz\n", False, id="a malformed hash"),
    pytest.param("subject\n\nPlan-Hash: A1B2C3D4\n", False, id="an upper-case hash"),
    pytest.param(f"subject\n\nPlan-Hash: {DIGEST}e\n", False, id="a nine-character hash"),
    pytest.param(f"subject\n\n  Plan-Hash: {DIGEST}\n", False, id="an indented trailer"),
    pytest.param(f"subject\n\nPlan-Hash:{DIGEST}\n", False, id="no space after the colon"),
    pytest.param("", False, id="an empty message"),
])
def test_whether_a_message_is_stamped(message, stamped):
    assert is_stamped(message) is stamped


@pytest.mark.parametrize("raw, headers, message", [
    pytest.param("tree T\nparent P\n\nsubject\n", ["tree T", "parent P"], "subject\n", id="headers and message"),
    pytest.param("tree T\n\nsubject\n\nbody\n\n\nmore\n", ["tree T"], "subject\n\nbody\n\n\nmore\n",
                 id="a message holding blank lines is kept whole"),
    pytest.param("tree T\nparent P", ["tree T", "parent P"], "", id="a raw text with no blank line"),
    pytest.param("tree T\n\n", ["tree T"], "", id="an empty message"),
])
def test_a_raw_commit_splits_at_its_first_blank_line(raw, headers, message):
    assert split_commit(raw) == (headers, message)


@pytest.mark.parametrize("headers, message, rebuilt", [
    pytest.param(["tree T", "parent OLD", "author X <x@y> 981153306 +0530", "committer Y <y@z> 1015243567 -0700",
                  "encoding ISO-8859-1"], "m\n",
                 "tree T\nparent NEW\nauthor X <x@y> 981153306 +0530\ncommitter Y <y@z> 1015243567 -0700\n"
                 "encoding ISO-8859-1\n\nm\n",
                 id="the parent is replaced and every other header kept"),
    pytest.param(["tree T", "parent OLD", "author X", "committer Y", "gpgsig -----BEGIN PGP SIGNATURE-----", " ",
                  " iQEzBAABCAAdFiEE", " -----END PGP SIGNATURE-----", "encoding UTF-8"], "m\n",
                 "tree T\nparent NEW\nauthor X\ncommitter Y\nencoding UTF-8\n\nm\n",
                 id="a gpgsig header and its continuation lines are dropped"),
    pytest.param(["tree T", "parent OLD", "author X", "committer Y", "gpgsig-sha256 -----BEGIN SSH SIGNATURE-----",
                  " U1NIU0lH", " -----END SSH SIGNATURE-----"], "m\n",
                 "tree T\nparent NEW\nauthor X\ncommitter Y\n\nm\n", id="a gpgsig-sha256 header is dropped"),
    pytest.param(["tree T", "parent OLD", "author X", "committer Y", "mergetag object M", " type commit", " tag v1"], "m\n",
                 "tree T\nparent NEW\nauthor X\ncommitter Y\nmergetag object M\n type commit\n tag v1\n\nm\n",
                 id="a continuation of another header is kept"),
    pytest.param(["tree T", "author X", "committer Y"], "m\n", "tree T\nauthor X\ncommitter Y\n\nm\n",
                 id="a root commit gains no parent"),
    pytest.param(["tree T", "parent OLD"], "subject\n\n\nbody  \n\nPlan-Hash: 0123abcd",
                 "tree T\nparent NEW\n\nsubject\n\n\nbody  \n\nPlan-Hash: 0123abcd",
                 id="the message is carried byte for byte"),
])
def test_a_rebuilt_commit(headers, message, rebuilt):
    assert rebuild_commit(headers, "NEW", message) == rebuilt


@pytest.mark.parametrize("listing, rows", [
    pytest.param("", [], id="an empty listing"),
    pytest.param("a1 b1\na2 b2\n", [("a1", "b1"), ("a2", "b2")], id="two rows in order"),
    pytest.param("\na1 b1\n  \na2 b2\n", [("a1", "b1"), ("a2", "b2")], id="blank lines are skipped"),
    pytest.param("a1 b1\nm p1 p2\n", None, id="a row with three tokens"),
    pytest.param("a1 b1\nr\n", None, id="a row with one token"),
])
def test_a_linear_range(listing, rows):
    assert linear_range(listing) == rows


def test_the_excluded_range():
    assert (excluded_range("main", False), excluded_range("main", True)) == (["^main"], ["^main", "^origin/main"])


def test_the_stale_ref_names_the_branch_the_tip_and_the_time():
    assert STALE_REF_PREFIX == "refs/unlit/stale/"
    assert stale_ref("refs/heads/task-1", TIP, NOW) == "refs/unlit/stale/task-1/7fc72f9f-20261203T020707Z"
    assert stale_ref("refs/heads/feat/x", TIP, NOW) == "refs/unlit/stale/feat/x/7fc72f9f-20261203T020707Z"


def test_the_backfill_reflog_message():
    assert BACKFILL_REFLOG.format(digest="28140e8b") == "docs_commit: backfill Plan-Hash 28140e8b"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/workflow/application/logic/test_docs_commit.py -q`
Expected: collection error, `ImportError: cannot import name 'BACKFILL_REFLOG'`.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/application/logic/docs_commit.py`, replace the import block with:

```python
import hashlib
import re
from datetime import datetime
from pathlib import Path

from unlit.modules.workflow.application.logic.gates import is_plan_hash
```

Below the existing `TRAILER_PREFIX` constant and its docstring, add:

```python
STALE_REF_PREFIX = "refs/unlit/stale/"
"""Where a retired branch's tip is preserved: `refs/unlit/stale/<branch>/<sha8>-<UTC stamp>`."""

BACKFILL_REFLOG = "docs_commit: backfill Plan-Hash {digest}"
"""The reflog message of the branch move that stamps a branch's commits; `{digest}` is the plan hash."""

_SIGNATURE_HEADERS = ("gpgsig", "gpgsig-sha256")
"""The commit headers that hold a signature; a rebuilt commit carries neither."""

_STAMP_FORMAT = "%Y%m%dT%H%M%SZ"
"""How a stale ref writes the time it was made."""
```

Append at the end of the file:

```python
def is_stamped(message: str) -> bool:
    """Whether some line of `message` starts `Plan-Hash: ` and the rest, right-stripped, is a well-formed plan hash; any
    plan's hash counts."""
    return any(
        line.startswith(TRAILER_PREFIX) and is_plan_hash(line[len(TRAILER_PREFIX):].rstrip()) for line in message.split("\n")
    )


def split_commit(raw: str) -> tuple[list[str], str]:
    """A raw commit object as its header lines and its message: `raw` split at its first blank line, the message kept
    whole; with no blank line the headers are all of `raw` and the message is `""`."""
    headers, _, message = raw.partition("\n\n")
    return headers.split("\n"), message


def rebuild_commit(headers: list[str], parent: str, message: str) -> str:
    """The raw text of a commit object: `headers` in order with each `parent` line naming `parent`, every `gpgsig` and
    `gpgsig-sha256` header dropped with its continuation lines, every other line kept byte for byte, then a blank line
    and `message` as given. No `parent` line is added when `headers` has none."""
    kept: list[str] = []
    dropping = False
    for line in headers:
        if line.startswith(" "):
            if not dropping:
                kept.append(line)
            continue
        key = line.split(" ", 1)[0]
        dropping = key in _SIGNATURE_HEADERS
        if dropping:
            continue
        kept.append(f"parent {parent}" if key == "parent" else line)
    return "\n".join(kept) + "\n\n" + message


def linear_range(listing: str) -> list[tuple[str, str]] | None:
    """The `(commit, parent)` pairs of a `git rev-list --parents` listing, in its order, blank lines skipped; `None` when
    a row holds other than two names (a merge or a root). An empty listing is `[]`."""
    rows = [line.split() for line in listing.splitlines() if line.strip()]
    if any(len(row) != 2 for row in rows):
        return None
    return [(row[0], row[1]) for row in rows]


def excluded_range(base: str, origin_resolves: bool) -> list[str]:
    """The revisions a task branch's range leaves out: `^<base>`, and `^origin/<base>` when that resolves."""
    return [f"^{base}", f"^origin/{base}"] if origin_resolves else [f"^{base}"]


def stale_ref(head_ref: str, tip: str, now: datetime) -> str:
    """The ref that preserves `tip` of the branch `head_ref`: `refs/unlit/stale/<branch>/<first 8 of tip>-<now as
    %Y%m%dT%H%M%SZ>`, `<branch>` being `head_ref` without `refs/heads/`. `now` is formatted as given."""
    return f"{STALE_REF_PREFIX}{head_ref.removeprefix('refs/heads/')}/{tip[:8]}-{now.strftime(_STAMP_FORMAT)}"
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/application/logic/test_docs_commit.py -q`
Expected: all pass.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. (If `xarch --strict` reports a logic name no service reaches yet as `weak`, it clears in Task 3;
if it fails the gate here, carry on to Task 3 before committing and commit Tasks 1 and 3 together.)

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/docs_commit.py tests/modules/workflow/application/logic/test_docs_commit.py
git commit -m "feat(workflow): the backfill's pure rules: stamped, split, rebuild, ranges and the stale ref"
```

---

### Task 2: The `Scratch` port, its fake and its adapter

**Files:**
- Create: `unlit/modules/workflow/application/ports/scratch.py`
- Create: `tests/fakes/fake_scratch.py`
- Create: `tests/modules/workflow/application/ports/test_scratch.py` (`SC`)
- Modify: `unlit/infra/files.py` (add one method to `LocalFiles`, after `delete_tree`)
- Create: `unlit/modules/workflow/adapters/temp_scratch.py`
- Create: `tests/modules/workflow/adapters/test_temp_scratch.py` (`TS`)

**Interfaces:**
- Produces:
  - `Scratch(Protocol).holding(content: bytes) -> AbstractContextManager[Path]`
  - `FakeScratch(path: Path = DEFAULT_PATH, journal: list[list[str]] | None = None)` with `.path`, `.written:
    list[bytes]`, `.journal: list[list[str]]`; `DEFAULT_PATH = Path("/scratch/unlit-docs-commit-fake/commit")`
  - `LocalFiles.temporary_folder(prefix: str, parent: Path | None = None) -> Path`
  - `TempScratch(parent: Path | None = None, files: LocalFiles | None = None)`; `FOLDER_PREFIX = "unlit-docs-commit-"`

- [ ] **Step 1: Write the failing port test**

Create `tests/modules/workflow/application/ports/test_scratch.py`:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_scratch import FakeScratch
from unlit.modules.workflow.application.ports.scratch import Scratch
from unlit.modules.workflow.domain.errors import GitError

HELD = "/scratch/unlit-docs-commit-fake/commit"


def raise_inside(scratch: Scratch, error: Exception) -> None:
    with scratch.holding(b"tree x\n"):
        raise error


def test_the_fake_holds_the_content_and_releases_it():
    fake = FakeScratch()
    scratch: Scratch = fake
    inside: list[list[list[str]]] = []

    with scratch.holding(b"tree x\n\nm\n") as path:
        inside.append([list(entry) for entry in fake.journal])

    assert path == Path(HELD)
    assert fake.written == [b"tree x\n\nm\n"]
    assert inside == [[["hold", HELD]]]
    assert fake.journal == [["hold", HELD], ["release", HELD]]


def test_the_fake_releases_when_the_block_raises():
    fake = FakeScratch()
    failure = GitError("fatal: bad object", argv=["-C", "/abs/wt", "hash-object", "-t", "commit", "-w", HELD], exit_code=128)

    with pytest.raises(GitError) as raised:
        raise_inside(fake, failure)

    assert raised.value is failure
    assert fake.journal == [["hold", HELD], ["release", HELD]]


def test_the_fake_journals_into_a_given_list():
    given: list[list[str]] = [["-C", "/abs/wt", "cat-file", "commit", "a" * 40]]
    fake = FakeScratch(path=Path("/elsewhere/commit"), journal=given)

    with fake.holding(b"x"):
        pass

    assert fake.journal is given
    assert given == [["-C", "/abs/wt", "cat-file", "commit", "a" * 40], ["hold", "/elsewhere/commit"],
                     ["release", "/elsewhere/commit"]]
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/workflow/application/ports/test_scratch.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.fakes.fake_scratch'`.

- [ ] **Step 3: Write the port and the fake**

Create `unlit/modules/workflow/application/ports/scratch.py`:

```python
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Protocol


class Scratch(Protocol):
    """Where the workflow writes a file it hands to a program and then forgets."""

    def holding(self, content: bytes) -> AbstractContextManager[Path]:
        """A context manager whose value is the absolute path of a file holding exactly `content`, alone in a new folder
        outside every repository. Leaving it removes the file and its folder whatever the block raised; the block's
        exception propagates as it is."""
        ...
```

Create `tests/fakes/fake_scratch.py`:

```python
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

DEFAULT_PATH = Path("/scratch/unlit-docs-commit-fake/commit")


class FakeScratch:
    """`Scratch` in memory, journaling each holding; nothing touches the disk.

    `holding(content)` appends `content` to `written` and `["hold", str(path)]` to `journal`, yields `path`, and on leaving
    appends `["release", str(path)]` whatever the block raised; the block's exception propagates. `journal` is the list
    given, kept as that very object (pass `FakeGitPort.calls` to read holds interleaved with git argvs), else a new list."""

    def __init__(self, path: Path = DEFAULT_PATH, journal: list[list[str]] | None = None) -> None:
        self.path = path
        self.journal: list[list[str]] = journal if journal is not None else []
        self.written: list[bytes] = []

    @contextmanager
    def holding(self, content: bytes) -> Iterator[Path]:
        self.written.append(content)
        self.journal.append(["hold", str(self.path)])
        try:
            yield self.path
        finally:
            self.journal.append(["release", str(self.path)])
```

- [ ] **Step 4: Run the port test to verify it passes**

Run: `uv run pytest tests/modules/workflow/application/ports/test_scratch.py -q`
Expected: 3 passed.

- [ ] **Step 5: Write the failing adapter tests**

Create `tests/modules/workflow/adapters/test_temp_scratch.py`:

```python
import tempfile
from pathlib import Path

import pytest

from unlit.modules.workflow.adapters.temp_scratch import TempScratch


def test_the_file_holds_exactly_the_content(tmp_path):
    content = b"tree x\r\nparent y\n\n\xff message\n"

    with TempScratch(tmp_path).holding(content) as path:
        read = path.read_bytes()

    assert read == content


def test_the_file_is_alone_in_a_folder_named_for_unlit(tmp_path):
    with TempScratch(tmp_path).holding(b"x") as path:
        seen = (path.is_absolute(), path.parent.parent, path.parent.name.startswith("unlit-docs-commit-"), path.name,
                sorted(entry.name for entry in path.parent.iterdir()))

    assert seen == (True, tmp_path, True, "commit", ["commit"])


def test_the_folder_is_removed_after_the_block(tmp_path):
    with TempScratch(tmp_path).holding(b"x") as path:
        folder = path.parent

    assert (folder.exists(), list(tmp_path.iterdir())) == (False, [])


def raise_inside(scratch: TempScratch, error: Exception, held: list[Path]) -> None:
    with scratch.holding(b"x") as path:
        held.append(path)
        raise error


def test_the_folder_is_removed_when_the_block_raises(tmp_path):
    failure = ValueError("the block failed")
    held: list[Path] = []

    with pytest.raises(ValueError, match="the block failed") as raised:
        raise_inside(TempScratch(tmp_path), failure, held)

    assert raised.value is failure
    assert (held[0].parent.exists(), list(tmp_path.iterdir())) == (False, [])


def test_two_holdings_never_share_a_folder(tmp_path):
    scratch = TempScratch(tmp_path)

    with scratch.holding(b"first") as first, scratch.holding(b"second") as second:
        seen = (first.parent != second.parent, first.read_bytes(), second.read_bytes())

    assert seen == (True, b"first", b"second")
    assert list(tmp_path.iterdir()) == []


def test_without_a_parent_the_folder_is_in_the_system_temporary_folder():
    with TempScratch().holding(b"x") as path:
        seen = (path.parent.parent, path.parent.name.startswith("unlit-docs-commit-"))
        folder = path.parent

    assert seen == (Path(tempfile.gettempdir()), True)
    assert not folder.exists()
```

- [ ] **Step 6: Run them to verify they fail**

Run: `uv run pytest tests/modules/workflow/adapters/test_temp_scratch.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.adapters.temp_scratch'`.

- [ ] **Step 7: Write `LocalFiles.temporary_folder` and `TempScratch`**

In `unlit/infra/files.py`, add this method to `LocalFiles` directly after `delete_tree`:

```python
    def temporary_folder(self, prefix: str, parent: Path | None = None) -> Path:
        """A new, empty folder whose name starts with `prefix`, made under `parent`, else under the system's temporary
        folder; no two calls return the same folder. An `OSError` making it raises as it is."""
        return Path(tempfile.mkdtemp(prefix=prefix, dir=parent))
```

Create `unlit/modules/workflow/adapters/temp_scratch.py`:

```python
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.application.ports.scratch import Scratch

FOLDER_PREFIX = "unlit-docs-commit-"
"""How the name of every folder a holding makes starts."""


class TempScratch(Scratch):
    """`Scratch` on the local file system: each holding is a new folder named `unlit-docs-commit-...` under `parent`, else
    under the system's temporary folder, holding one file named `commit`."""

    def __init__(self, parent: Path | None = None, files: LocalFiles | None = None) -> None:
        self._parent = parent
        self._files = files if files is not None else LocalFiles()

    @contextmanager
    def holding(self, content: bytes) -> Iterator[Path]:
        """The path of `<new folder>/commit` holding exactly `content`; the folder is removed on leaving, an exception
        of the block included, and that exception propagates."""
        folder = self._files.temporary_folder(FOLDER_PREFIX, self._parent)
        try:
            path = folder / "commit"
            self._files.write_bytes(path, content)
            yield path
        finally:
            self._files.delete_tree(folder)
```

- [ ] **Step 8: Run the adapter tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/adapters/test_temp_scratch.py tests/modules/workflow/application/ports/test_scratch.py -q`
Expected: 9 passed.

- [ ] **Step 9: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `TempScratch` has no production user yet (wiring is S6, out of scope); its unit test reaches it, so
`xarch` reports nothing for it. If `--strict` reports the port `Scratch` as having no user, keep going to Task 3, which
adds its user, and commit Tasks 2 and 3 together.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/workflow/application/ports/scratch.py tests/fakes/fake_scratch.py \
  tests/modules/workflow/application/ports/test_scratch.py unlit/infra/files.py \
  unlit/modules/workflow/adapters/temp_scratch.py tests/modules/workflow/adapters/test_temp_scratch.py
git commit -m "feat(workflow): Scratch holds a file outside every repository, faked and on disk"
```

---

### Task 3: `DocsBackfillService`

**Files:**
- Modify: `tests/modules/workflow/application/services/docs_commit_answers.py` (append builders; extend imports)
- Create: `unlit/modules/workflow/application/services/docs_backfill_service.py`
- Create: `tests/modules/workflow/application/services/test_docs_backfill_service.py` (`B`)

**Interfaces:**
- Consumes: Task 1's logic names; Task 2's `Scratch`, `FakeScratch`; `GitPort`; `unlit.kernel.time.Clock`;
  `tests.fakes.fake_clock.FakeClock(now)` (`.reads`).
- Produces:
  - `DocsBackfillService(git: GitPort, scratch: Scratch, clock: Clock)`
  - `.retire_stale_branch(worktree: str, base_branch: str, digest: str, documents: tuple[str, str]) -> str | None`
  - `.backfill(worktree: str, base_branch: str, digest: str) -> list[str]`
  - in `docs_commit_answers.py` (used by Tasks 4 and 5): constants `BASE`, `A`, `B`, `C`, `A2`, `B2`, `C2`, `ORIGIN`,
    `SHAS`, `TREES`, `TASK`, `SCRATCH`, `OTHER_HASH`, `IDENTITY`, `DRAFT_AUTHOR`, `AUTHORS`, `COMMITTERS`, `OLD`,
    `OLD_MESSAGE`, `STALE`; builders `raw`, `resolves`, `unresolved`, `head_ref`, `head_tip`, `excluding`, `listing`,
    `ordered`, `cat`, `hashed`, `moved`, `dirty`, `preserve`, `is_ancestor`, `reset`, `retire_probes`,
    `backfill_probes`, `probes`, `on_main`, `on_task`, `draft_raws`, `rebuilt_raws`, `drafted`, `backfilled_calls`,
    `drafted_calls`, `old`.

- [ ] **Step 1: Add the builders to `docs_commit_answers.py`**

In `tests/modules/workflow/application/services/docs_commit_answers.py`, replace the import block with:

```python
from collections.abc import Mapping, Sequence
from pathlib import Path

from tests.fakes.fake_files import FakeFiles
from unlit.modules.workflow.domain.errors import GitError
```

Append at the end of the file:

```python
BASE = "1" * 40
A, B, C = "a" * 40, "b" * 40, "c" * 40
A2, B2, C2 = "d" * 40, "e" * 40, "f" * 40
ORIGIN = "8" * 40
SHAS = {"base": BASE, "a": A, "b": B, "c": C, "a2": A2, "b2": B2, "c2": C2}
TREES = {"a": "2" * 40, "b": "3" * 40, "c": "4" * 40}
TASK = "refs/heads/task"
SCRATCH = "/scratch/unlit-docs-commit-fake/commit"
OTHER_HASH = "0123abcd"
IDENTITY = "unlit tests <tests@example.com>"
DRAFT_AUTHOR = "Draft Author <draft@example.com>"
CO_AUTHORED = "Co-Authored-By: Claude <noreply@anthropic.com>"
MESSAGES = {"a": f"draft spec\n\n{CO_AUTHORED}\n", "b": f"stamped by an earlier plan\n\nPlan-Hash: {OTHER_HASH}\n",
            "c": "draft plan\n"}
STAMPED = {"a": f"draft spec\n\n{CO_AUTHORED}\nPlan-Hash: {DIGEST}\n", "b": MESSAGES["b"], "c": f"draft plan\n\nPlan-Hash: {DIGEST}\n"}
AUTHORS = {"a": f"{DRAFT_AUTHOR} 981153306 +0530", "b": f"{IDENTITY} 1049519228 +0100", "c": f"{IDENTITY} 1118142550 -0300"}
COMMITTERS = {"a": f"{IDENTITY} 1015243567 -0700", "b": f"{IDENTITY} 1083827289 +0000", "c": f"{IDENTITY} 1152317411 +0900"}
OLD = "7fc72f9f" + "0" * 32
OLD_MESSAGE = "old work\n\nPlan-Hash: 11111111\n"
STALE = "refs/unlit/stale/task/7fc72f9f-20261203T020707Z"


def raw(tree: str, parent: str | None, author: str, committer: str, message: str, extra_headers: Sequence[str] = ()) -> str:
    """The `cat-file commit` text of a commit: its headers (no `parent` line when `parent` is `None`, `extra_headers`
    after `committer`), a blank line, and `message` as given."""
    lines = [f"tree {tree}", *([f"parent {parent}"] if parent is not None else []), f"author {author}",
             f"committer {committer}", *extra_headers]
    return "\n".join(lines) + "\n\n" + message


def resolves(rev: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether `rev` names a commit."""
    return ("-C", worktree, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")


def unresolved(rev: str, worktree: str = WT) -> GitError:
    """What git raises when `rev` names no commit: exit 1, no output."""
    return GitError("no output", argv=list(resolves(rev, worktree)), exit_code=1)


def head_ref(worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints the ref `HEAD` points at."""
    return ("-C", worktree, "symbolic-ref", "-q", "HEAD")


def head_tip(worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints the commit `HEAD` names."""
    return ("-C", worktree, "rev-parse", "--verify", "HEAD^{commit}")


def excluding(origin: bool = False) -> list[str]:
    """The revisions the task range leaves out: `^main`, and `^origin/main` when origin resolves."""
    return ["^main", "^origin/main"] if origin else ["^main"]


def listing(excluded: Sequence[str], worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists the task commits newest first, each with its parents."""
    return ("-C", worktree, "rev-list", "--parents", "HEAD", *excluded, "--")


def ordered(tip: str, excluded: Sequence[str], worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists the task commits up to `tip` oldest first, each with its parents."""
    return ("-C", worktree, "rev-list", "--reverse", "--topo-order", "--parents", tip, *excluded, "--")


def cat(sha: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints the raw commit `sha`."""
    return ("-C", worktree, "cat-file", "commit", sha)


def hashed(path: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that writes the commit object whose text is the file at `path`."""
    return ("-C", worktree, "hash-object", "-t", "commit", "-w", path)


def moved(ref: str, new: str, old: str, digest: str = DIGEST, worktree: str = WT) -> tuple[str, ...]:
    """The argv that moves `ref` from `old` to `new` under the backfill's reflog message."""
    return ("-C", worktree, "update-ref", "-m", f"docs_commit: backfill Plan-Hash {digest}", ref, new, old)


def dirty(spec: str = SPEC, plan: str = PLAN, worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints what is dirty in the worktree, the two documents left out."""
    return ("-C", worktree, "status", "--porcelain", "--", ".", f":(exclude){spec}", f":(exclude){plan}")


def preserve(ref: str, tip: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that writes `ref` at `tip`."""
    return ("-C", worktree, "update-ref", ref, tip)


def is_ancestor(base: str = "main", worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether `base` is an ancestor of `origin/<base>`."""
    return ("-C", worktree, "merge-base", "--is-ancestor", base, f"origin/{base}")


def reset(target: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that moves the branch, the index and the worktree to `target`."""
    return ("-C", worktree, "reset", "--hard", "-q", target)


def retire_probes(origin: bool = False, worktree: str = WT) -> list[tuple[str, ...]]:
    """The retirement's first four calls: the base, the head ref, origin, and the newest-first listing."""
    return [resolves("main", worktree), head_ref(worktree), resolves("origin/main", worktree),
            listing(excluding(origin), worktree)]


def backfill_probes(tip: str, origin: bool = False, worktree: str = WT) -> list[tuple[str, ...]]:
    """The backfill's first five calls: the base, the head ref, the tip, origin, and the oldest-first listing of `tip`."""
    return [resolves("main", worktree), head_ref(worktree), head_tip(worktree), resolves("origin/main", worktree),
            ordered(tip, excluding(origin), worktree)]


def probes(tip: str, worktree: str = WT) -> list[tuple[str, ...]]:
    """The nine calls the step makes on `main` with no origin and nothing on top of the base, `tip` being `HEAD`."""
    return [*retire_probes(worktree=worktree), *backfill_probes(tip, worktree=worktree)]


def on_main(tip: str, worktree: str = WT) -> dict[tuple[str, ...], str | GitError]:
    """The answers of `probes(tip)`: on `main`, no origin, empty ranges."""
    return {resolves("main", worktree): f"{tip}\n", head_ref(worktree): "refs/heads/main\n",
            resolves("origin/main", worktree): unresolved("origin/main", worktree), listing(["^main"], worktree): "",
            head_tip(worktree): f"{tip}\n", ordered(tip, ["^main"], worktree): ""}


def on_task(
    tip: str, newest_first: str, oldest_first: str, raws: Mapping[str, str], origin: bool = False, worktree: str = WT,
) -> dict[tuple[str, ...], object]:
    """The answers of a branch `task` off `main` at `tip`: the two listings as given, the `cat-file` text of each sha of
    `raws`, origin resolving at `ORIGIN` only when `origin`."""
    return {resolves("main", worktree): f"{BASE}\n", head_ref(worktree): f"{TASK}\n",
            resolves("origin/main", worktree): f"{ORIGIN}\n" if origin else unresolved("origin/main", worktree),
            listing(excluding(origin), worktree): newest_first, head_tip(worktree): f"{tip}\n",
            ordered(tip, excluding(origin), worktree): oldest_first,
            **{cat(sha, worktree): text for sha, text in raws.items()}}


def draft_raws(shas: Mapping[str, str] = SHAS) -> dict[str, str]:
    """The `cat-file commit` texts of drafts A (unstamped, a `Co-Authored-By` block, a foreign author), B (stamped by
    another plan) and C (unstamped), keyed `a`, `b`, `c`, on the shas of `shas`."""
    parents = {"a": shas["base"], "b": shas["a"], "c": shas["b"]}
    return {key: raw(TREES[key], parents[key], AUTHORS[key], COMMITTERS[key], MESSAGES[key]) for key in "abc"}


def rebuilt_raws(shas: Mapping[str, str] = SHAS) -> dict[str, str]:
    """The texts the backfill writes for A, B and C: each on the rebuilt parent, A and C with this plan's trailer."""
    parents = {"a": shas["base"], "b": shas["a2"], "c": shas["b2"]}
    return {key: raw(TREES[key], parents[key], AUTHORS[key], COMMITTERS[key], STAMPED[key]) for key in "abc"}


def drafted(worktree: str = WT, shas: Mapping[str, str] = SHAS) -> dict[tuple[str, ...], object]:
    """The answers of a branch `task` holding drafts A, B and C on `main` with no origin, rewritten to A2, B2 and C2."""
    s = shas
    raws = draft_raws(shas)
    return {**on_task(s["c"], f"{s['c']} {s['b']}\n{s['b']} {s['a']}\n{s['a']} {s['base']}\n",
                      f"{s['a']} {s['base']}\n{s['b']} {s['a']}\n{s['c']} {s['b']}\n",
                      {s[key]: raws[key] for key in "abc"}, worktree=worktree),
            hashed(SCRATCH, worktree): [f"{s['a2']}\n", f"{s['b2']}\n", f"{s['c2']}\n"],
            moved(TASK, s["c2"], s["c"], worktree=worktree): ""}


def backfilled_calls(worktree: str = WT, shas: Mapping[str, str] = SHAS) -> list[tuple[str, ...]]:
    """The backfill's calls on `drafted`'s branch: probes, three `cat-file`s, three `hash-object`s, one `update-ref`."""
    s = shas
    return [*backfill_probes(s["c"], worktree=worktree), cat(s["a"], worktree), cat(s["b"], worktree),
            cat(s["c"], worktree), hashed(SCRATCH, worktree), hashed(SCRATCH, worktree), hashed(SCRATCH, worktree),
            moved(TASK, s["c2"], s["c"], worktree=worktree)]


def drafted_calls(worktree: str = WT, shas: Mapping[str, str] = SHAS) -> list[tuple[str, ...]]:
    """The step's calls on `drafted`'s branch after the two `check-ignore`s: the retirement stops at C, then the backfill."""
    return [*retire_probes(worktree=worktree), cat(shas["c"], worktree), *backfilled_calls(worktree, shas)]


def old(message: str = OLD_MESSAGE) -> str:
    """The `cat-file commit` text of `OLD`, on `BASE`, carrying `message`."""
    return raw(TREES["a"], BASE, AUTHORS["b"], COMMITTERS["b"], message)
```

Also update the module docstring's last sentence to: `Every builder takes the worktree as `worktree`, `/abs/wt` unless
given; the branch builders script a task branch's commits as 40-character fake shas.`

- [ ] **Step 2: Write the failing service tests**

Create `tests/modules/workflow/application/services/test_docs_backfill_service.py`:

```python
from datetime import datetime, timezone

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_scratch import FakeScratch
from tests.modules.workflow.application.services.docs_commit_answers import (
    A2,
    AUTHORS,
    B2,
    BASE,
    C2,
    COMMITTERS,
    DIGEST,
    OLD,
    ORIGIN,
    PLAN,
    SCRATCH,
    SPEC,
    STALE,
    STAMPED,
    TASK,
    TREES,
    WT,
    A,
    B,
    C,
    backfill_probes,
    backfilled_calls,
    cat,
    dirty,
    draft_raws,
    drafted,
    excluding,
    hashed,
    head_ref,
    head_tip,
    is_ancestor,
    listing,
    moved,
    old,
    on_task,
    preserve,
    raw,
    rebuilt_raws,
    reset,
    resolves,
    retire_probes,
    unresolved,
)
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.domain.errors import GitError

NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)
MINE = "9" * 40
HELD = [["hold", SCRATCH], ["release", SCRATCH]]
REBUILT = [text.encode("utf-8") for text in rebuilt_raws().values()]
STAMPED_A = raw(TREES["a"], BASE, AUTHORS["a"], COMMITTERS["a"], STAMPED["a"])
SIGNATURE = ("gpgsig -----BEGIN PGP SIGNATURE-----", " ", " iQEzBAABCAAdFiEEfake", " -----END PGP SIGNATURE-----")
DETACHED = GitError("no output", argv=list(head_ref()), exit_code=1)
MOVED = GitError(f"cannot lock ref '{TASK}': is at {'9' * 40} but expected {C}", argv=list(moved(TASK, C2, C)), exit_code=128)
HASH_FAILED = GitError("fatal: corrupt commit", argv=list(hashed(SCRATCH)), exit_code=128)
NOT_ANCESTOR = GitError("no output", argv=list(is_ancestor()), exit_code=1)
RESET_FAILED = GitError("fatal: Unable to create '/abs/wt/.git/index.lock': File exists.", argv=list(reset("main")),
                        exit_code=128)
PRESERVE_FAILED = GitError("fatal: update_ref failed", argv=list(preserve(STALE, OLD)), exit_code=128)


def single(sha: str, parent: str, message: str, extra_headers: tuple[str, ...] = (), origin: bool = False) -> dict:
    return {**on_task(sha, "", f"{sha} {parent}\n",
                      {sha: raw(TREES["a"], parent, AUTHORS["a"], COMMITTERS["a"], message, extra_headers)}, origin=origin),
            hashed(SCRATCH): f"{A2}\n", moved(TASK, A2, sha): ""}


def rewritten(parent: str, message: str) -> list[bytes]:
    return [raw(TREES["a"], parent, AUTHORS["a"], COMMITTERS["a"], message).encode("utf-8")]


BACKFILLS = [
    pytest.param(drafted(), [A, C], backfilled_calls(), REBUILT,
                 id="unstamped drafts gain the current hash and the stamped one is rebuilt untouched"),
    pytest.param(on_task(B, "", f"{A} {BASE}\n{B} {A}\n", {A: STAMPED_A, B: draft_raws()["b"]}), [],
                 [*backfill_probes(B), cat(A), cat(B)], [], id="a branch with nothing unstamped is left exactly as it was"),
    pytest.param({**on_task(B, "", f"{A} {BASE}\n{B} {A}\n",
                            {A: STAMPED_A, B: raw(TREES["b"], A, AUTHORS["b"], COMMITTERS["b"], "draft plan\n")}),
                  hashed(SCRATCH): f"{B2}\n", moved(TASK, B2, B): ""},
                 [B], [*backfill_probes(B), cat(A), cat(B), hashed(SCRATCH), moved(TASK, B2, B)],
                 [raw(TREES["b"], A, AUTHORS["b"], COMMITTERS["b"], f"draft plan\n\nPlan-Hash: {DIGEST}\n").encode("utf-8")],
                 id="commits below the first unstamped keep their shas"),
    pytest.param(single(A, BASE, "draft\n\nPlan-Hash: zzz\n"), [A],
                 [*backfill_probes(A), cat(A), hashed(SCRATCH), moved(TASK, A2, A)],
                 rewritten(BASE, f"draft\n\nPlan-Hash: zzz\nPlan-Hash: {DIGEST}\n"),
                 id="a malformed plan hash does not count as stamped"),
    pytest.param({**drafted(), moved(TASK, C2, C): MOVED}, MOVED, backfilled_calls(), REBUILT,
                 id="a branch moved meanwhile makes the update-ref refuse"),
    pytest.param(on_task(C, "", f"{A} {BASE}\n{C} {A} {B}\n", {}), [], backfill_probes(C), [],
                 id="a merge in range leaves the branch untouched"),
    pytest.param(on_task(A, "", f"{A}\n", {}), [], backfill_probes(A), [], id="a root commit in range leaves the branch untouched"),
    pytest.param({resolves("main"): unresolved("main")}, [], [resolves("main")], [],
                 id="an unresolvable base leaves the branch untouched"),
    pytest.param({resolves("main"): f"{BASE}\n", head_ref(): DETACHED}, [], [resolves("main"), head_ref()], [],
                 id="a detached head leaves the branch untouched"),
    pytest.param(single(A, ORIGIN, "task work\n", origin=True), [A],
                 [*backfill_probes(A, origin=True), cat(A), hashed(SCRATCH), moved(TASK, A2, A)],
                 rewritten(ORIGIN, f"task work\n\nPlan-Hash: {DIGEST}\n"),
                 id="commits reachable from origin base are never rewritten"),
    pytest.param(single(A, BASE, "signed draft\n", SIGNATURE), [A],
                 [*backfill_probes(A), cat(A), hashed(SCRATCH), moved(TASK, A2, A)],
                 rewritten(BASE, f"signed draft\n\nPlan-Hash: {DIGEST}\n"), id="a signed commit is rewritten unsigned"),
    pytest.param(on_task(BASE, "", "", {}), [], backfill_probes(BASE), [], id="an empty range writes nothing"),
    pytest.param({**drafted(), hashed(SCRATCH): HASH_FAILED}, HASH_FAILED,
                 [*backfill_probes(C), cat(A), cat(B), cat(C), hashed(SCRATCH)], REBUILT[:1],
                 id="a failing hash-object propagates and its scratch file is released"),
]


def ran(answers: dict, call) -> tuple[object, FakeGitPort, FakeScratch, FakeClock]:
    git = FakeGitPort(answers)
    scratch = FakeScratch()
    clock = FakeClock(NOW)
    try:
        outcome: object = call(DocsBackfillService(git, scratch, clock))
    except (GitError, LookupError) as error:
        outcome = error
    return outcome, git, scratch, clock


def judged(outcome: object, then: object) -> None:
    if isinstance(then, GitError):
        assert outcome is then
    else:
        assert outcome == then


@pytest.mark.parametrize("given, then, calls, written", BACKFILLS)
def test_backfill(given, then, calls, written):
    outcome, git, scratch, clock = ran(given, lambda service: service.backfill(WT, "main", DIGEST))

    judged(outcome, then)
    assert git.calls == [list(argv) for argv in calls]
    assert scratch.written == written
    assert scratch.journal == HELD * len(written)
    assert clock.reads == 0


def test_each_scratch_file_is_released_before_the_next_is_held():
    git = FakeGitPort(drafted())
    service = DocsBackfillService(git, FakeScratch(journal=git.calls), FakeClock(NOW))

    service.backfill(WT, "main", DIGEST)

    hold, release = HELD
    assert git.calls == [*[list(argv) for argv in [*backfill_probes(C), cat(A), cat(B), cat(C)]],
                         hold, list(hashed(SCRATCH)), release, hold, list(hashed(SCRATCH)), release,
                         hold, list(hashed(SCRATCH)), release, list(moved(TASK, C2, C))]


def stale(message: str | None = None, origin: bool = False, status: str = "", changes: dict | None = None) -> dict:
    return {**on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old() if message is None else old(message)}, origin=origin),
            dirty(): status, preserve(STALE, OLD): "", reset("main"): "", is_ancestor(): "", reset("origin/main"): "",
            **(changes or {})}


def retired(origin: bool = False, ancestor: bool = True) -> list[tuple[str, ...]]:
    tail = [is_ancestor(), reset("origin/main" if ancestor else "main")] if origin else [reset("main")]
    return [*retire_probes(origin), cat(OLD), dirty(), head_tip(), preserve(STALE, OLD), resolves("origin/main"), *tail]


RETIREMENTS = [
    pytest.param(stale(), STALE, retired(), 1, id="a branch holding only an older plan's commits is preserved and recreated"),
    pytest.param(stale(changes={listing(excluding()): f"{MINE} {OLD}\n{OLD} {BASE}\n",
                                cat(MINE): raw(TREES["b"], OLD, AUTHORS["b"], COMMITTERS["b"], f"my work\n\nPlan-Hash: {DIGEST}\n")}),
                 None, [*retire_probes(), cat(MINE)], 0, id="a branch with some commits of this plan resumes untouched"),
    pytest.param(stale(status="?? scratch.txt\n"), None, [*retire_probes(), cat(OLD), dirty()], 0,
                 id="a dirty worktree keeps a stale branch as it is"),
    pytest.param(stale(origin=True), STALE, retired(origin=True), 1, id="a stale branch is recreated on the fetched base"),
    pytest.param(stale(origin=True, changes={is_ancestor(): NOT_ANCESTOR}), STALE, retired(origin=True, ancestor=False), 1,
                 id="a local base ahead of origin is the new base"),
    pytest.param(stale("old work\n"), None, [*retire_probes(), cat(OLD)], 0, id="an unstamped commit keeps the branch for the backfill"),
    pytest.param(stale("old work\n\nPlan-Hash: zzz\n"), None, [*retire_probes(), cat(OLD)], 0, id="a malformed hash keeps the branch"),
    pytest.param(stale(f"old work\n\nPlan-Hash: 11111111\nx Plan-Hash: {DIGEST}\n"), STALE, retired(), 1,
                 id="this plan's hash inside a longer line does not keep the branch"),
    pytest.param(stale(changes={listing(excluding()): ""}), None, retire_probes(), 0, id="an empty range retires nothing"),
    pytest.param(stale(changes={listing(excluding()): f"{OLD} {BASE} {A}\n"}), None, retire_probes(), 0,
                 id="a merge in range retires nothing"),
    pytest.param({resolves("main"): unresolved("main")}, None, [resolves("main")], 0, id="an unresolvable base retires nothing"),
    pytest.param({resolves("main"): f"{BASE}\n", head_ref(): DETACHED}, None, [resolves("main"), head_ref()], 0,
                 id="a detached head retires nothing"),
    pytest.param(stale(changes={head_ref(): "refs/tags/v1\n"}), None, [resolves("main"), head_ref()], 0,
                 id="a head outside refs/heads retires nothing"),
    pytest.param(stale(changes={reset("main"): RESET_FAILED}), RESET_FAILED, retired(), 1,
                 id="a failing reset propagates after the tip is preserved"),
    pytest.param(stale(status="\n"), STALE, retired(), 1, id="a status of a lone newline is clean"),
    pytest.param(stale(changes={preserve(STALE, OLD): PRESERVE_FAILED}), PRESERVE_FAILED,
                 [*retire_probes(), cat(OLD), dirty(), head_tip(), preserve(STALE, OLD)], 1,
                 id="a failing preserve propagates before any reset"),
]


@pytest.mark.parametrize("given, then, calls, reads", RETIREMENTS)
def test_retire_stale_branch(given, then, calls, reads):
    outcome, git, scratch, clock = ran(given, lambda service: service.retire_stale_branch(WT, "main", DIGEST, (SPEC, PLAN)))

    judged(outcome, then)
    assert git.calls == [list(argv) for argv in calls]
    assert clock.reads == reads
    assert (scratch.written, scratch.journal) == ([], [])
```

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest tests/modules/workflow/application/services/test_docs_backfill_service.py -q`
Expected: collection error, `ModuleNotFoundError: No module named
'unlit.modules.workflow.application.services.docs_backfill_service'`.

- [ ] **Step 4: Write the service**

Create `unlit/modules/workflow/application/services/docs_backfill_service.py`:

```python
from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.docs_commit import (
    BACKFILL_REFLOG,
    branch_carries,
    excluded_range,
    is_stamped,
    linear_range,
    rebuild_commit,
    split_commit,
    stale_ref,
    with_trailer,
)
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.scratch import Scratch
from unlit.modules.workflow.domain.errors import GitError


class DocsBackfillService:
    """Stamps a task branch's unstamped commits with the current plan hash, and retires a branch whose own commits all
    belong to an older plan."""

    def __init__(self, git: GitPort, scratch: Scratch, clock: Clock) -> None:
        self._git = git
        self._scratch = scratch
        self._clock = clock

    def retire_stale_branch(self, worktree: str, base_branch: str, digest: str, documents: tuple[str, str]) -> str | None:
        """Preserve and recreate the branch at `HEAD` when every commit of `<base>..HEAD` (excluding `origin/<base>`)
        carries some plan hash, none carries `digest`, and the worktree is clean apart from `documents`; returns the ref
        that keeps the old tip (`refs/unlit/stale/<branch>/<sha8>-<UTC stamp>`), or `None` when nothing was done. The
        branch is then reset to `origin/<base>` when that resolves and `<base>` is its ancestor, else to `<base>`. No
        commit is rewritten; the clock is read once, only when a branch is retired. A `GitError` of the listing, a
        `cat-file`, the status, the tip, the preserving `update-ref` or the reset propagates as that object."""
        if not self._resolves(worktree, base_branch):
            return None
        ref = self._head_ref(worktree)
        if ref is None or not ref.startswith("refs/heads/"):
            return None
        excluded = excluded_range(base_branch, self._resolves(worktree, f"origin/{base_branch}"))
        rows = linear_range(self._git.run(["-C", worktree, "rev-list", "--parents", "HEAD", *excluded, "--"]))
        if not rows:
            return None
        for sha, _ in rows:
            message = split_commit(self._git.run(["-C", worktree, "cat-file", "commit", sha]))[1]
            if not is_stamped(message) or branch_carries(message, digest):
                return None
        status = self._git.run(
            ["-C", worktree, "status", "--porcelain", "--", ".", *(f":(exclude){path}" for path in documents)]
        )
        if status.strip():
            return None
        tip = self._git.run(["-C", worktree, "rev-parse", "--verify", "HEAD^{commit}"]).strip()
        preserved = stale_ref(ref, tip, self._clock.now())
        self._git.run(["-C", worktree, "update-ref", preserved, tip])
        origin = f"origin/{base_branch}"
        ahead = self._resolves(worktree, origin) and self._descends(worktree, base_branch, origin)
        self._git.run(["-C", worktree, "reset", "--hard", "-q", origin if ahead else base_branch])
        return preserved

    def backfill(self, worktree: str, base_branch: str, digest: str) -> list[str]:
        """Stamp every commit of `<base>..HEAD` (excluding `origin/<base>`) that carries no well-formed plan hash with
        `Plan-Hash: <digest>`; returns the pre-rewrite shas of the commits that gained it, oldest first. Commits before
        the first unstamped one keep their shas; from there on each is recreated on its recreated parent with its tree,
        author and committer as they were, a signature dropped; the branch moves once, from the tip read at the start,
        under the reflog message `docs_commit: backfill Plan-Hash <digest>`. Nothing is reset or checked out. An
        unresolvable base, a detached `HEAD`, a merge or a root in range, or nothing unstamped is `[]` with nothing
        written. A `GitError` of the tip, the listing, a `cat-file`, a `hash-object` or the final `update-ref` (a branch
        moved meanwhile) propagates as that object."""
        if not self._resolves(worktree, base_branch):
            return []
        ref = self._head_ref(worktree)
        if ref is None:
            return []
        old_tip = self._git.run(["-C", worktree, "rev-parse", "--verify", "HEAD^{commit}"]).strip()
        excluded = excluded_range(base_branch, self._resolves(worktree, f"origin/{base_branch}"))
        rows = linear_range(
            self._git.run(["-C", worktree, "rev-list", "--reverse", "--topo-order", "--parents", old_tip, *excluded, "--"])
        )
        if rows is None:
            return []
        commits = [(sha, parent, self._git.run(["-C", worktree, "cat-file", "commit", sha])) for sha, parent in rows]
        first = next((index for index, (_, _, raw) in enumerate(commits) if not is_stamped(split_commit(raw)[1])), None)
        if first is None:
            return []
        parent = commits[first][1]
        backfilled: list[str] = []
        for sha, _, raw in commits[first:]:
            headers, message = split_commit(raw)
            if not is_stamped(message):
                message = with_trailer(message, digest)
                backfilled.append(sha)
            with self._scratch.holding(rebuild_commit(headers, parent, message).encode("utf-8")) as path:
                parent = self._git.run(["-C", worktree, "hash-object", "-t", "commit", "-w", str(path)]).strip()
        self._git.run(["-C", worktree, "update-ref", "-m", BACKFILL_REFLOG.format(digest=digest), ref, parent, old_tip])
        return backfilled

    def _resolves(self, worktree: str, revision: str) -> bool:
        try:
            self._git.run(["-C", worktree, "rev-parse", "--verify", "--quiet", f"{revision}^{{commit}}"])
        except GitError:
            return False
        return True

    def _descends(self, worktree: str, base: str, origin: str) -> bool:
        try:
            self._git.run(["-C", worktree, "merge-base", "--is-ancestor", base, origin])
        except GitError:
            return False
        return True

    def _head_ref(self, worktree: str) -> str | None:
        try:
            return self._git.run(["-C", worktree, "symbolic-ref", "-q", "HEAD"]).strip()
        except GitError:
            return None
```

- [ ] **Step 5: Run the service tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/application/services/test_docs_backfill_service.py -q`
Expected: 30 passed (13 + 1 + 16).

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green (checked on a scratch copy with this exact code).

- [ ] **Step 7: Commit**

```bash
git add tests/modules/workflow/application/services/docs_commit_answers.py \
  unlit/modules/workflow/application/services/docs_backfill_service.py \
  tests/modules/workflow/application/services/test_docs_backfill_service.py
git commit -m "feat(workflow): DocsBackfillService stamps unstamped drafts and retires a stale branch"
```

---

### Task 4: `DocsCommitService` runs the retirement and the backfill

**Files:**
- Modify: `unlit/modules/workflow/application/services/docs_commit_service.py`
- Rewrite: `tests/modules/workflow/application/services/test_docs_commit_service.py` (`S`)

**Interfaces:**
- Consumes: `DocsBackfillService(git, scratch, clock)` (Task 3), `FakeScratch`, `FakeClock`, Task 3's builders.
- Produces: `DocsCommitService(git: GitPort, files: Files, backfill: DocsBackfillService)`; `commit_documents` returns
  `{"plan_hash", "backfilled", "documents_committed"}` plus `"preserved_ref"` only when a branch was retired.

- [ ] **Step 1: Rewrite the service test**

Replace the whole of `tests/modules/workflow/application/services/test_docs_commit_service.py` with:

```python
import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_scratch import FakeScratch
from tests.modules.workflow.application.services.docs_commit_answers import (
    A2,
    B2,
    BASE,
    C2,
    DIGEST,
    IDENTITY,
    OLD,
    PLAN,
    SCRATCH,
    SPEC,
    STAGED_BOTH,
    STALE,
    SUBJECT,
    TASK,
    TITLE,
    WT,
    A,
    B,
    C,
    add,
    backfill_probes,
    cat,
    commit,
    dirty,
    draft_raws,
    drafted,
    drafted_calls,
    files,
    hashed,
    head_tip,
    ignore,
    listing,
    log,
    moved,
    not_ignored,
    old,
    on_main,
    on_task,
    ordered,
    preserve,
    probes,
    raw,
    rebuilt_raws,
    reset,
    resolves,
    retire_probes,
    staged,
    tracked,
)
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.domain.errors import GitError, PartlyIgnoredDocumentsError, UntaggedDocumentsError

P = "docs_commit.commit_documents"
NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)
ARGS = dict(card_details=SimpleNamespace(title=TITLE), spec_path=SPEC, plan_path=PLAN, worktree=WT, base_branch="main")
TIP = BASE
PROBES = probes(TIP)
CHECKS = [ignore(SPEC), ignore(PLAN)]
COMMITTED = [*CHECKS, *PROBES, add(), staged(), commit()]
CHECKED = [*CHECKS, *PROBES, add(), staged(), log()]
IGNORED = {ignore(SPEC): "", ignore(PLAN): "", **on_main(TIP)}
TRACKED_AND_STAGED = {**tracked(), **on_main(TIP), add(): "", staged(): STAGED_BOTH, commit(): ""}
NOTHING_STAGED = {**tracked(), **on_main(TIP), add(): "", staged(): ""}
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
MOVED = GitError(f"cannot lock ref '{TASK}': is at {'9' * 40} but expected {C}", argv=list(moved(TASK, C2, C)), exit_code=128)
FORBIDDEN = {"-A", "--all", "--amend", "clean", "push", "rm", "restore", "rebase", "filter-branch", "cherry-pick"}
DRAFTED = {**tracked(), **drafted(), add(): "", staged(): STAGED_BOTH, commit(): ""}
HOLDING = {**tracked(), **on_task(A, f"{A} {BASE}\n", f"{A} {BASE}\n", {A: draft_raws()["a"]}), hashed(SCRATCH): f"{A2}\n",
           moved(TASK, A2, A): "", add(): "", staged(): "",
           log(): f"draft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nPlan-Hash: {DIGEST}\n\nbase\n\n"}
HOLDING_CALLS = [*CHECKS, *retire_probes(), cat(A), *backfill_probes(A), cat(A), hashed(SCRATCH), moved(TASK, A2, A),
                 add(), staged(), log()]
RETIRING = {**tracked(), **on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old()}), head_tip(): [f"{OLD}\n", f"{BASE}\n"],
            ordered(BASE, ["^main"]): "", dirty(): "", preserve(STALE, OLD): "", reset("main"): "", add(): "",
            staged(): STAGED_BOTH, commit(): ""}
RETIRED_CALLS = [*CHECKS, *retire_probes(), cat(OLD), dirty(), head_tip(), preserve(STALE, OLD), resolves("origin/main"),
                 reset("main"), *backfill_probes(BASE), add(), staged(), commit()]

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
                 [*CHECKS, *PROBES], id="both ignored are hashed and neither added nor committed"),
    pytest.param(dict(answers={ignore(SPEC): "", ignore(PLAN): not_ignored(PLAN)}),
                 PartlyIgnoredDocumentsError(ignored=SPEC, tracked=PLAN), CHECKS,
                 id="only the spec ignored raises before any add"),
    pytest.param(dict(answers={ignore(SPEC): not_ignored(SPEC), ignore(PLAN): ""}),
                 PartlyIgnoredDocumentsError(ignored=PLAN, tracked=SPEC), CHECKS,
                 id="only the plan ignored raises before any add"),
    pytest.param(dict(answers={ignore(SPEC): CHECK_FAILED}), CHECK_FAILED, [ignore(SPEC)],
                 id="a check-ignore failing otherwise propagates"),
    pytest.param(dict(answers={ignore(SPEC): NO_GIT}), NO_GIT, [ignore(SPEC)], id="git that cannot start propagates"),
    pytest.param(dict(answers={**tracked(), **on_main(TIP), add(): ADD_FAILED}), ADD_FAILED, [*CHECKS, *PROBES, add()],
                 id="a failing add propagates"),
    pytest.param(dict(answers={**TRACKED_AND_STAGED, commit(): COMMIT_FAILED}), COMMIT_FAILED, COMMITTED,
                 id="a failing commit propagates"),
    pytest.param(dict(answers=TRACKED_AND_STAGED,
                      args=dict(worktree=f" {WT} ", spec_path=f"  {SPEC} ", plan_path=f" {PLAN}  ", base_branch=" main ")),
                 RESULT, COMMITTED, id="padded arguments reach git stripped"),
    pytest.param(dict(answers=TRACKED_AND_STAGED, args=dict(worktree=Path(WT), spec_path=Path(SPEC), plan_path=Path(PLAN))),
                 RESULT, COMMITTED, id="path objects are accepted"),
    pytest.param(dict(answers={**tracked(), **on_main(TIP), add(): "", staged(): STAGED_BOTH, commit(subject=SPACED_SUBJECT): ""},
                      args=dict(card_details=SimpleNamespace(title="  Spaced  "))),
                 RESULT, [*CHECKS, *PROBES, add(), staged(), commit(subject=SPACED_SUBJECT)],
                 id="a padded title is kept in the subject"),
    pytest.param(dict(answers={**tracked(), **on_main(TIP), add(): "", staged(): STAGED_BOTH, commit(NOT_UTF8_DIGEST): ""},
                      files=dict(plan=b"\xff\xfe plan")),
                 {**RESULT, "plan_hash": NOT_UTF8_DIGEST}, [*CHECKS, *PROBES, add(), staged(), commit(NOT_UTF8_DIGEST)],
                 id="a plan that is not utf8 is hashed"),
    pytest.param(dict(answers={**tracked(DOTTED), **on_main(TIP, DOTTED), add(DOTTED): "", staged(DOTTED): STAGED_BOTH,
                               commit(worktree=DOTTED): ""},
                      args=dict(worktree=DOTTED)),
                 RESULT, [ignore(SPEC, DOTTED), ignore(PLAN, DOTTED), *probes(TIP, DOTTED), add(DOTTED), staged(DOTTED),
                          commit(worktree=DOTTED)],
                 id="a worktree spelled with a dot-dot hop still works"),
    pytest.param(dict(answers=DRAFTED), {"plan_hash": DIGEST, "backfilled": [A, C], "documents_committed": True},
                 [*CHECKS, *drafted_calls(), add(), staged(), commit()],
                 id="drafts on the branch are backfilled before the documents are committed"),
    pytest.param(dict(answers=HOLDING), {"plan_hash": DIGEST, "backfilled": [A], "documents_committed": True}, HOLDING_CALLS,
                 id="drafts that already hold the documents are stamped instead of raising"),
    pytest.param(dict(answers={ignore(SPEC): "", ignore(PLAN): "", **drafted()}),
                 {"plan_hash": DIGEST, "backfilled": [A, C], "documents_committed": False}, [*CHECKS, *drafted_calls()],
                 id="ignored documents still get their drafts backfilled"),
    pytest.param(dict(answers=RETIRING),
                 {"plan_hash": DIGEST, "backfilled": [], "documents_committed": True, "preserved_ref": STALE}, RETIRED_CALLS,
                 id="a stale branch is retired before the documents are committed"),
    pytest.param(dict(answers={**DRAFTED, moved(TASK, C2, C): MOVED}), MOVED, [*CHECKS, *drafted_calls()],
                 id="a refused backfill update-ref propagates before any add"),
]


def service(git: FakeGitPort, fake) -> DocsCommitService:
    return DocsCommitService(git, fake, DocsBackfillService(git, FakeScratch(), FakeClock(NOW)))


def committed(given: dict[str, object]) -> tuple[object, FakeGitPort]:
    git = FakeGitPort(given["answers"])
    fake = files(**given.get("files", {}))
    try:
        outcome: object = service(git, fake).commit_documents(**{**ARGS, **given.get("args", {})})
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
        assert list(outcome) == list(then)
```

Then append, unchanged except for the constructor, the existing
`@pytest.mark.parametrize("overrides, extra, message", [...])` table and
`test_a_bad_argument_raises_value_error_before_any_git_runs` (copy the whole table of the current file verbatim; in the
test body replace `DocsCommitService(git, fake).commit_documents(**{**ARGS, **overrides})` with
`service(git, fake).commit_documents(**{**ARGS, **overrides})`), and then:

```python
def test_a_plan_unreadable_raises_before_any_git_runs():
    denied = PermissionError(13, "Permission denied", f"{WT}/{PLAN}")
    fake = files()
    fake.refused[Path(WT) / PLAN] = denied
    git = FakeGitPort()

    with pytest.raises(PermissionError) as raised:
        service(git, fake).commit_documents(**ARGS)

    assert raised.value is denied
    assert git.calls == []


def test_a_plan_edited_between_runs_gets_its_own_commit():
    fake = files()
    git = FakeGitPort({**tracked(), **on_main(TIP), add(): "", staged(): [STAGED_BOTH, f"{PLAN}\n"], commit(): "",
                       commit(EDITED_DIGEST): ""})
    step = service(git, fake)

    first = step.commit_documents(**ARGS)
    fake.write(Path(WT) / PLAN, EDITED_PLAN)
    second = step.commit_documents(**ARGS)

    assert (first, second) == (RESULT, {**RESULT, "plan_hash": EDITED_DIGEST})
    assert git.calls == [list(argv) for argv in [*COMMITTED, *CHECKS, *PROBES, add(), staged(), commit(EDITED_DIGEST)]]


def test_ignored_documents_track_a_plan_edited_between_runs():
    fake = files()
    git = FakeGitPort(IGNORED)
    step = service(git, fake)

    first = step.commit_documents(**ARGS)
    fake.write(Path(WT) / PLAN, EDITED_PLAN)
    second = step.commit_documents(**ARGS)

    assert (first, second) == ({"plan_hash": DIGEST, "backfilled": [], "documents_committed": False},
                               {"plan_hash": EDITED_DIGEST, "backfilled": [], "documents_committed": False})
    assert git.calls == [list(argv) for argv in [*CHECKS, *PROBES, *CHECKS, *PROBES]]


def test_a_second_call_after_a_backfill_is_a_no_op():
    docs = "5" * 40
    rebuilt = rebuilt_raws()
    docs_raw = raw("6" * 40, C2, f"{IDENTITY} 1767225600 +0000", f"{IDENTITY} 1767225600 +0000",
                   f"{SUBJECT}\n\nPlan-Hash: {DIGEST}\n")
    git = FakeGitPort({**DRAFTED,
                       listing(["^main"]): [f"{C} {B}\n{B} {A}\n{A} {BASE}\n", f"{docs} {C2}\n{C2} {B2}\n{B2} {A2}\n{A2} {BASE}\n"],
                       head_tip(): [f"{C}\n", f"{docs}\n"],
                       ordered(docs, ["^main"]): f"{A2} {BASE}\n{B2} {A2}\n{C2} {B2}\n{docs} {C2}\n",
                       cat(A2): rebuilt["a"], cat(B2): rebuilt["b"], cat(C2): rebuilt["c"], cat(docs): docs_raw,
                       staged(): [STAGED_BOTH, ""], log(): f"{SUBJECT}\n\nPlan-Hash: {DIGEST}\n\n"})
    step = service(git, files())

    first = step.commit_documents(**ARGS)
    second = step.commit_documents(**ARGS)

    assert (first, second) == ({"plan_hash": DIGEST, "backfilled": [A, C], "documents_committed": True}, RESULT)
    assert git.calls == [list(argv) for argv in [
        *CHECKS, *drafted_calls(), add(), staged(), commit(),
        *CHECKS, *retire_probes(), cat(docs), *backfill_probes(docs), cat(A2), cat(B2), cat(C2), cat(docs), add(), staged(), log(),
    ]]
    assert [argv for argv in git.calls if "update-ref" in argv] == [list(moved(TASK, C2, C))]


def test_the_step_runs_no_forbidden_git_verb():
    seen = [committed(row.values[0])[1].calls for row in ROWS]
    every = [argv for calls in seen for argv in calls]
    resets = [(calls, index) for calls in seen for index, argv in enumerate(calls) if "reset" in argv]

    for argv in every:
        assert not set(argv) & FORBIDDEN, argv
        if "add" in argv:
            assert "." not in argv and "*" not in " ".join(argv), argv
        if "checkout" in argv:
            assert "-f" not in argv, argv
    assert [calls[index] for calls, index in resets] == [list(reset("main"))]
    assert all(any(argv[:4] == ["-C", WT, "update-ref", STALE] for argv in calls[:index]) for calls, index in resets)
    assert any("add" in argv for argv in every)
    assert any("commit" in argv for argv in every)
    assert any("update-ref" in argv for argv in every)
```

(Note `"."` appears in the `status` argv of the retirement row; the `"." not in argv` check is only applied to argvs
holding `add`, so it is unchanged and still passes.)

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/workflow/application/services/test_docs_commit_service.py -q`
Expected: FAIL — `TypeError: DocsCommitService.__init__() takes 3 positional arguments but 4 were given`.

- [ ] **Step 3: Wire the service**

In `unlit/modules/workflow/application/services/docs_commit_service.py`:

Add the import (after the `ports` imports, sorted as ruff wants):

```python
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
```

Replace the constructor with:

```python
    def __init__(self, git: GitPort, files: Files, backfill: DocsBackfillService) -> None:
        self._git = git
        self._files = files
        self._backfill = backfill
```

In the docstring of `commit_documents`, replace the sentence beginning `Returns exactly` through `committed under a
commit carrying this hash.` with:

```text
        Returns `plan_hash` (the hash of the plan's bytes on disk), `backfilled` (the pre-rewrite shas of the commits of
        the task branch that gained the trailer, oldest first) and `documents_committed`: `False` when git ignores both
        documents, which are then hashed but never added or committed; `True` when they are committed, or already
        committed under a commit carrying this hash. A fourth key, `preserved_ref`, is present only when a branch whose
        commits all belong to an older plan was preserved under that ref and recreated at its base.
```

Replace `required_base_branch(base_branch)` with `base = required_base_branch(base_branch)`.

Replace the block from `if spec_ignored:` to the end of `commit_documents` with:

```python
        preserved = self._backfill.retire_stale_branch(root, base, digest, (spec, plan))
        backfilled = self._backfill.backfill(root, base, digest)
        kept: dict[str, object] = {} if preserved is None else {"preserved_ref": preserved}
        if spec_ignored:
            return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": False, **kept}

        self._git.run(["-C", root, "add", "--", spec, plan])
        staged = self._git.run(["-C", root, "diff", "--cached", "--name-only", "--", spec, plan])
        if staged.strip() == "":
            if branch_carries(self._log(root), digest):
                return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": True, **kept}
            raise UntaggedDocumentsError(plan_hash=digest, spec_path=spec, plan_path=plan)
        self._git.run([
            "-C", root, "commit", "-m", SUBJECT_TEMPLATE.format(title=title), "-m", f"{TRAILER_PREFIX}{digest}", "--", spec, plan,
        ])
        return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": True, **kept}
```

- [ ] **Step 4: Run the service tests to verify they pass**

Run: `uv run pytest tests/modules/workflow/application/services/test_docs_commit_service.py -q`
Expected: all pass.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: `test_docs_commit_replay.py` FAILS (`DocsCommitService(git, fake)` takes the old arguments, and the returned
case is not scripted for the probes). That is Task 5.

- [ ] **Step 6: Do not commit yet**

Tasks 4 and 5 are one commit, made at Task 5 Step 4, once the replay is green; committing here would leave the gates
red.

---

### Task 5: The seam replay runs the calls `am` recorded

**Files:**
- Rewrite: `tests/modules/workflow/application/services/test_docs_commit_replay.py` (`R`)

**Interfaces:**
- Consumes: `DocsCommitService(git, files, DocsBackfillService(git, scratch, clock))` (Task 4), Task 3's builders, `tests.modules.workflow.steps_recording`
  (`CASES`, `Case`, `cases`, `expand`).

- [ ] **Step 1: Rewrite the replay**

Replace the whole of `tests/modules/workflow/application/services/test_docs_commit_replay.py` with:

```python
"""The `docs_commit` cases of the steps' seam recording, each mapped: the pure ones replayed on the step's rules, the
refused, returned and called ones on `DocsCommitService` over `FakeFiles`, `FakeGitPort` and `FakeScratch`, the case
folder `/case`."""

import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_scratch import FakeScratch
from tests.modules.workflow.application.services.docs_commit_answers import (
    PLAN,
    SCRATCH,
    SPEC,
    STAGED_BOTH,
    add,
    commit,
    drafted,
    ignore,
    on_main,
    staged,
    tracked,
)
from tests.modules.workflow.steps_recording import CASES, Case, cases, expand
from unlit.modules.workflow.application.logic.docs_commit import plan_hash, with_trailer
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService

FOLDER = Path("/case")
REPO = "/case/repo"
NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)
RECORDED_SCRATCH = "<tmp>/scratch/agent-manager-docs-commit-<scratch>/commit"
SHA = re.compile(r"<sha:(\d+)>")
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
CALLED = frozenset({
    "docs_commit.the_step_runs_no_forbidden_git_verb_documents_only",
    "docs_commit.the_step_runs_no_forbidden_git_verb_unstamped_drafts",
    "docs_commit.the_backfill_moves_the_ref_once_and_records_it_in_the_reflog",
    "docs_commit.ignored_documents_run_no_add_and_no_commit",
})
REAL = frozenset({
    "docs_commit.the_step_makes_one_commit_whose_subject_and_trailer_are_exact",
    "docs_commit.only_the_two_declared_documents_are_committed",
    "docs_commit.an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit",
    "docs_commit.a_second_call_commits_nothing_and_returns_the_same_hash",
    "docs_commit.a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash",
    "docs_commit.documents_committed_without_a_trailer_raise_instead_of_lying",
    "docs_commit.a_worktree_reached_through_a_symlink_still_works",
    "docs_commit.ignored_documents_are_hashed_but_not_committed_gitignore",
    "docs_commit.ignored_documents_are_hashed_but_not_committed_exclude",
    "docs_commit.ignored_documents_with_no_tagged_commit_do_not_raise",
    "docs_commit.ignored_documents_track_a_plan_edited_between_runs",
    "docs_commit.only_one_ignored_document_raises_before_any_add_spec",
    "docs_commit.only_one_ignored_document_raises_before_any_add_plan",
    "docs_commit.a_task_worktree_commits_the_documents_only_when_git_tracks_them_ignored",
    "docs_commit.a_task_worktree_commits_the_documents_only_when_git_tracks_them_tracked",
    "docs_commit.unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched",
    "docs_commit.a_branch_with_nothing_unstamped_is_left_exactly_as_it_was",
    "docs_commit.commits_below_the_first_unstamped_keep_their_shas",
    "docs_commit.drafts_that_already_hold_the_documents_are_stamped_instead_of_raising",
    "docs_commit.the_backfill_leaves_index_and_worktree_as_they_were",
    "docs_commit.a_second_call_after_a_backfill_is_a_no_op",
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
REPOSITORY_STEPS = frozenset({"git", "env", "capture"})


def sha(number: int) -> str:
    return f"{number:040d}"


RECORDED_DRAFTS = {"base": sha(1), "a": sha(19), "b": sha(21), "c": sha(20), "a2": sha(23), "b2": sha(24), "c2": sha(22)}
COMMITTING = {**tracked(REPO), add(REPO): "", staged(REPO): STAGED_BOTH, commit(worktree=REPO): ""}
SCRIPTS = {
    "docs_commit.the_step_runs_no_forbidden_git_verb_documents_only": {**COMMITTING, **on_main(sha(1), REPO)},
    "docs_commit.the_step_runs_no_forbidden_git_verb_unstamped_drafts": {**COMMITTING, **drafted(REPO, RECORDED_DRAFTS)},
    "docs_commit.the_backfill_moves_the_ref_once_and_records_it_in_the_reflog": {**COMMITTING, **drafted(REPO, RECORDED_DRAFTS)},
    "docs_commit.ignored_documents_run_no_add_and_no_commit": {ignore(SPEC, REPO): "", ignore(PLAN, REPO): "",
                                                               **on_main(sha(62), REPO)},
}


def test_every_recorded_docs_commit_case_is_mapped():
    recorded = [case for case in CASES if case.call == "docs_commit"]
    ids = {case.id for case in recorded}

    assert (len(recorded), len(ids)) == (60, 60)
    assert [len(group) for group in (PURE, REFUSED, RETURNED, CALLED, REAL)] == [9, 16, 1, 4, 30]
    assert ids == PURE | REFUSED | RETURNED | CALLED | REAL
    assert {step["call"] for case in recorded if case.id in PURE for step in case.given["do"]} == set(PURE_CALLS)
    assert all(case.observed["all_git_calls"] == [] for case in recorded if case.id in REFUSED)
    assert all(case.observed["all_git_calls"] for case in recorded if case.id in CALLED)
    assert set(SCRIPTS) == CALLED


def selected(group: frozenset[str]) -> list[pytest.ParameterSet]:
    return [param for param in cases("docs_commit") if param.values[0].id in group]


def value(argument: Any) -> Any:
    if isinstance(argument, dict) and set(argument) == {"$bytes"}:
        return argument["$bytes"].encode("utf-8")
    if isinstance(argument, dict) and set(argument) == {"$object"}:
        return SimpleNamespace(**argument["$object"])
    return expand(argument, FOLDER)


def substituted(recorded: Any) -> Any:
    if isinstance(recorded, str):
        return SHA.sub(lambda found: sha(int(found[1])), recorded.replace(RECORDED_SCRATCH, SCRATCH))
    if isinstance(recorded, list):
        return [substituted(each) for each in recorded]
    if isinstance(recorded, dict):
        return {substituted(key): substituted(each) for key, each in recorded.items()}
    return recorded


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
        elif set(step) & REPOSITORY_STEPS:
            continue
        else:
            assert step["call"] == "commit_documents"
            call = step
    return fake, {key: value(each) for key, each in call["args"].items()}


def answered(git: FakeGitPort, fake: FakeFiles, args: dict[str, Any]) -> dict[str, Any]:
    try:
        return {"returned": DocsCommitService(git, fake, DocsBackfillService(git, FakeScratch(), FakeClock(NOW))).commit_documents(**args)}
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
    git = FakeGitPort({**COMMITTING, **on_main(sha(1), REPO)})

    assert [answered(git, fake, args)] == expand(case.returned, FOLDER)


@pytest.mark.parametrize("case", selected(CALLED))
def test_a_called_case_runs_the_calls_am_recorded(case: Case):
    fake, args = arranged(case)
    git = FakeGitPort(SCRIPTS[case.id])

    assert [answered(git, fake, args)] == expand(substituted(case.returned), FOLDER)
    assert git.calls == expand(substituted(case.observed["all_git_calls"]), FOLDER)
```

- [ ] **Step 2: Run the replay**

Run: `uv run pytest tests/modules/workflow/application/services/test_docs_commit_replay.py -q`
Expected: all pass (9 pure, 16 refused, 1 returned, 4 called, 1 mapping test). If a `CALLED` case fails on its call
list, print both lists and compare: the recorded list is the truth; fix the service or the script, never the
recording.

- [ ] **Step 3: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 4: Commit (Tasks 4 and 5, one commit)**

```bash
git add unlit/modules/workflow/application/services/docs_commit_service.py \
  tests/modules/workflow/application/services/test_docs_commit_service.py \
  tests/modules/workflow/application/services/test_docs_commit_replay.py
git commit -m "feat(workflow): docs_commit retires a stale branch and backfills its drafts before committing"
```

---

### Task 6: What each new git command does to a real repository

**Files:**
- Modify: `tests/git/modules/workflow/adapters/repos.py` (append; add `Sequence` import)
- Modify: `tests/git/modules/workflow/adapters/test_git_cli.py` (imports; new arranges and observers before
  `DOCS_COMMIT_COMMANDS`; rows appended to it; the test function)

**Interfaces:**
- Produces in `repos.py`: `IDENTITY`, `DRAFT_AUTHOR`, `DRAFTS`, `SIGNATURE`,
  `commit_object(folder: Path, tree: str, parent: str | None, author: str, committer: str, message: str,
  extra_headers: Sequence[str] = ()) -> str`, `drafts(root: Path) -> dict[str, str]` (keys `base`, `a`, `b`, `c`,
  `a_tree`, `b_tree`, `c_tree`, `c_short`).

- [ ] **Step 1: Add the repository builders**

In `tests/git/modules/workflow/adapters/repos.py`, change the imports to:

```python
import shutil
from collections.abc import Sequence
from pathlib import Path

from unlit.modules.workflow.adapters.git_cli import GitCli
```

Append:

```python
IDENTITY = "unlit tests <tests@example.com>"
"""The committer every repository of this tier is given."""

DRAFT_AUTHOR = "Draft Author <draft@example.com>"
"""A foreign author, so a rewrite that kept only the repository's identity would show."""

DRAFTS = (
    ("drafts/a.md", "draft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n", f"{DRAFT_AUTHOR} 981153306 +0530",
     f"{IDENTITY} 1015243567 -0700"),
    ("drafts/b.md", "stamped by an earlier plan\n\nPlan-Hash: 0123abcd\n", f"{IDENTITY} 1049519228 +0100",
     f"{IDENTITY} 1083827289 +0000"),
    ("drafts/c.md", "draft plan\n", f"{IDENTITY} 1118142550 -0300", f"{IDENTITY} 1152317411 +0900"),
)
"""Drafts A (unstamped, a `Co-Authored-By` block), B (stamped by another plan) and C (unstamped): each its file, message,
author line and committer line, dates and time zones literal."""

SIGNATURE = ("gpgsig -----BEGIN PGP SIGNATURE-----", " ", " iQEzBAABCAAdFiEEfake", " -----END PGP SIGNATURE-----")
"""A signature header and its continuation lines, as a signed commit carries them."""


def commit_object(
    folder: Path, tree: str, parent: str | None, author: str, committer: str, message: str, extra_headers: Sequence[str] = (),
) -> str:
    """Write the commit object whose raw text is exactly `tree`, `parent` (none when `None`), `author`, `committer`,
    `extra_headers`, a blank line and `message`, through a file beside `folder`, outside the repository; returns its
    sha."""
    lines = [f"tree {tree}", *([f"parent {parent}"] if parent is not None else []), f"author {author}",
             f"committer {committer}", *extra_headers]
    text = folder.parent / "commit-object"
    text.write_bytes(("\n".join(lines) + "\n\n" + message).encode("utf-8"))
    return git(folder, "hash-object", "-t", "commit", "-w", str(text)).strip()


def drafts(root: Path) -> dict[str, str]:
    """Cut `task` off `main` in the repository at `root` and check it out, then commit drafts A, B and C on it as `DRAFTS`
    says, each a `commit_object` of the tree holding its file and the ones before, and move `task` to C. Returns the shas
    `base`, `a`, `b`, `c`, the trees `a_tree`, `b_tree`, `c_tree`, and `c_short`, C's first 8 characters."""
    git(root, "checkout", "-q", "-b", "task")
    shas = {"base": git(root, "rev-parse", "HEAD").strip()}
    parent = shas["base"]
    for key, (name, message, author, committer) in zip("abc", DRAFTS, strict=True):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{name}\n", encoding="utf-8")
        git(root, "add", "--", name)
        tree = git(root, "write-tree").strip()
        parent = commit_object(root, tree, parent, author, committer, message)
        shas[key], shas[f"{key}_tree"] = parent, tree
    git(root, "update-ref", "refs/heads/task", parent)
    shas["c_short"] = parent[:8]
    return shas
```

- [ ] **Step 2: Write the new git-tier rows (failing until the test function reads marks)**

In `tests/git/modules/workflow/adapters/test_git_cli.py`, extend the `repos` import to include `DRAFT_AUTHOR`,
`IDENTITY`, `SIGNATURE`, `commit_object` and `drafts` (sorted as ruff wants). Directly above `DOCS_COMMIT_COMMANDS =`,
add:

```python
BACKFILL_MESSAGE = "docs_commit: backfill Plan-Hash 28140e8b"
REBUILT_A = ("tree {a_tree}\nparent {base}\nauthor " + DRAFT_AUTHOR + " 981153306 +0530\ncommitter " + IDENTITY
             + " 1015243567 -0700\n\ndraft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nPlan-Hash: 28140e8b\n")
STALE_REF = "refs/unlit/stale/task/{c_short}-20261203T020707Z"
EXCLUDED_DOCUMENTS = ["{repo}", "status", "--porcelain", "--", ".", f":(exclude){SPEC}", f":(exclude){PLAN}"]


def with_drafts(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = init_repo(tmp_path / "repo")
    return repo, drafts(repo)


def detached(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "--detach")
    return repo


def with_a_merge(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "-b", "task")
    commit(repo, "one", "1\n")
    git(repo, "checkout", "-q", "-b", "side", "main")
    commit(repo, "two", "2\n")
    git(repo, "checkout", "-q", "task")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge side", "side")
    return repo


def with_an_orphan(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "--orphan", "task")
    commit(repo, "root.txt", "root\n")
    return repo


def with_a_task_off_origin(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    git(local, "checkout", "-q", "-b", "task", "origin/main")
    commit(local, "task.txt", "task\n")
    return local


def with_a_signed_commit(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "-b", "task")
    marks = {"base": git(repo, "rev-parse", "HEAD").strip(), "tree": git(repo, "rev-parse", "HEAD^{tree}").strip()}
    marks["signed"] = commit_object(repo, marks["tree"], marks["base"], f"{DRAFT_AUTHOR} 981153306 +0530",
                                    f"{IDENTITY} 1015243567 -0700", "signed draft\n", SIGNATURE)
    git(repo, "update-ref", "refs/heads/task", marks["signed"])
    return repo, marks


def with_a_rebuilt_draft(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts(tmp_path)
    (tmp_path / "rebuilt").write_bytes(REBUILT_A.format(**marks).encode("utf-8"))
    return repo, marks


def with_a_rewrite(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts(tmp_path)
    marks["new"] = commit_object(repo, marks["c_tree"], marks["c"], f"{IDENTITY} 1767225600 +0000",
                                 f"{IDENTITY} 1767225600 +0000", "rewritten\n")
    return repo, marks


def with_a_rewrite_and_local_changes(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_a_rewrite(tmp_path)
    (repo / "drafts" / "a.md").write_text("edited by a person\n", encoding="utf-8")
    (repo / "drafts" / "staged.md").write_text("staged by a person\n", encoding="utf-8")
    git(repo, "add", "--", "drafts/staged.md")
    return repo, marks


def with_drafts_and_documents(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts(tmp_path)
    write_documents(repo)
    return repo, marks


def with_drafts_documents_and_a_stray(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts_and_documents(tmp_path)
    (repo / "scratch.txt").write_text("work in progress\n", encoding="utf-8")
    return repo, marks


def with_a_preserved_tip(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts(tmp_path)
    git(repo, "update-ref", STALE_REF.format(**marks), marks["c"])
    return repo, marks


def row_widths(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"names per row": sorted(len(line.split()) for line in str(out).splitlines())}


def subjects(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"subjects": [git(repo, "log", "-1", "--format=%s", line.split()[0]).strip() for line in str(out).splitlines()]}


def read_back(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    made = str(out).strip()
    return {"plan hash": git(repo, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", made).strip(),
            "co-authored-by": git(repo, "log", "-1", "--format=%(trailers:key=Co-Authored-By,valueonly)", made).strip(),
            "identity": git(repo, "log", "-1", "--date=raw", "--format=%an|%ae|%ad|%cn|%ce|%cd", made).strip(),
            "tree": git(repo, "rev-parse", f"{made}^{{tree}}").strip()}


def reflogged(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    entries = git(repo, "reflog", "show", "--format=%gs", "refs/heads/task").splitlines()
    return {"tip": git(repo, "rev-parse", "refs/heads/task").strip(), "newest": entries[0],
            "backfill entries": entries.count(BACKFILL_MESSAGE)}


def task_tip(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {**exited(repo, tmp, out), "tip": git(repo, "rev-parse", "refs/heads/task").strip()}


def kept_local_changes(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"tip": git(repo, "rev-parse", "refs/heads/task").strip(),
            "status": git(repo, "status", "--porcelain", "--untracked-files=all")}


def preserved(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"task": git(repo, "rev-parse", "refs/heads/task").strip(),
            "stale": git(repo, "for-each-ref", "--format=%(refname) %(objectname)", "refs/unlit/stale/"),
            "files": names(repo)}
```

Append these rows at the end of the `DOCS_COMMIT_COMMANDS` list (before its closing `]`). Every argv part and every
`holds` string is passed through `.format(**values)`, so a literal brace is doubled (`{{commit}}`):

```python
    pytest.param(a_repository, ["{repo}", "rev-parse", "--verify", "--quiet", "nope^{{commit}}"], "no output", exited,
                 {"exit code": 1}, id="rev-parse verify quiet of a base that does not exist fails with exit 1"),
    pytest.param(with_drafts, ["{repo}", "symbolic-ref", "-q", "HEAD"], None, printed, {"stdout": "refs/heads/task\n"},
                 id="symbolic-ref of a branch prints its ref"),
    pytest.param(detached, ["{repo}", "symbolic-ref", "-q", "HEAD"], "no output", exited, {"exit code": 1},
                 id="symbolic-ref of a detached head fails with exit 1"),
    pytest.param(with_drafts, ["{repo}", "rev-list", "--parents", "HEAD", "^main", "--"], None, printed,
                 {"stdout": "{c} {b}\n{b} {a}\n{a} {base}\n"},
                 id="rev-list parents lists the task commits newest first with their parent"),
    pytest.param(with_drafts, ["{repo}", "rev-list", "--reverse", "--topo-order", "--parents", "{c}", "^main", "--"], None,
                 printed, {"stdout": "{a} {base}\n{b} {a}\n{c} {b}\n"},
                 id="rev-list reverse topo-order parents lists them oldest first"),
    pytest.param(with_a_merge, ["{repo}", "rev-list", "--parents", "HEAD", "^main", "--"], None, row_widths,
                 {"names per row": [2, 2, 3]}, id="rev-list parents of a range holding a merge prints a row with two parents"),
    pytest.param(with_an_orphan, ["{repo}", "rev-list", "--parents", "HEAD", "^main", "--"], None, row_widths,
                 {"names per row": [1]}, id="rev-list parents of an orphan branch prints a root row"),
    pytest.param(with_a_task_off_origin, ["{repo}", "rev-list", "--parents", "HEAD", "^main", "^origin/main", "--"], None,
                 subjects, {"subjects": ["add task.txt"]},
                 id="rev-list parents excluding origin main leaves out what origin holds"),
    pytest.param(with_drafts, ["{repo}", "cat-file", "commit", "{a}"], None, printed,
                 {"stdout": "tree {a_tree}\nparent {base}\nauthor Draft Author <draft@example.com> 981153306 +0530\n"
                            "committer unlit tests <tests@example.com> 1015243567 -0700\n\ndraft spec\n\n"
                            "Co-Authored-By: Claude <noreply@anthropic.com>\n"},
                 id="cat-file commit prints the headers and the message verbatim"),
    pytest.param(with_a_signed_commit, ["{repo}", "cat-file", "commit", "{signed}"], None, printed,
                 {"stdout": "tree {tree}\nparent {base}\nauthor Draft Author <draft@example.com> 981153306 +0530\n"
                            "committer unlit tests <tests@example.com> 1015243567 -0700\n"
                            "gpgsig -----BEGIN PGP SIGNATURE-----\n \n iQEzBAABCAAdFiEEfake\n -----END PGP SIGNATURE-----\n\n"
                            "signed draft\n"},
                 id="cat-file commit of a signed commit prints its gpgsig header and continuation lines"),
    pytest.param(with_a_rebuilt_draft, ["{repo}", "hash-object", "-t", "commit", "-w", "{tmp}/rebuilt"], None, read_back,
                 {"plan hash": "28140e8b", "co-authored-by": "Claude <noreply@anthropic.com>",
                  "identity": "Draft Author|draft@example.com|981153306 +0530|unlit tests|tests@example.com|1015243567 -0700",
                  "tree": "{a_tree}"},
                 id="hash-object of a rebuilt commit keeps its tree and identity and git reads its trailers"),
    pytest.param(with_a_rewrite, ["{repo}", "update-ref", "-m", BACKFILL_MESSAGE, "refs/heads/task", "{new}", "{c}"], None,
                 reflogged, {"tip": "{new}", "newest": BACKFILL_MESSAGE, "backfill entries": 1},
                 id="update-ref with a message and the old tip moves the branch once and writes the reflog line"),
    pytest.param(with_a_rewrite, ["{repo}", "update-ref", "-m", BACKFILL_MESSAGE, "refs/heads/task", "{new}", "{b}"],
                 "but expected", task_tip, {"exit code": 128, "tip": "{c}"},
                 id="update-ref with an old tip the branch has moved from fails"),
    pytest.param(with_a_rewrite_and_local_changes,
                 ["{repo}", "update-ref", "-m", BACKFILL_MESSAGE, "refs/heads/task", "{new}", "{c}"], None, kept_local_changes,
                 {"tip": "{new}", "status": " M drafts/a.md\nA  drafts/staged.md\n"},
                 id="update-ref to a commit of the same tree leaves the index and the worktree as they were"),
    pytest.param(with_drafts_and_documents, EXCLUDED_DOCUMENTS, None, printed, {"stdout": ""},
                 id="status porcelain excluding the untracked documents prints nothing"),
    pytest.param(with_drafts_documents_and_a_stray, EXCLUDED_DOCUMENTS, None, printed, {"stdout": "?? scratch.txt\n"},
                 id="status porcelain excluding the documents prints another untracked file"),
    pytest.param(with_a_preserved_tip, ["{repo}", "reset", "--hard", "-q", "main"], None, preserved,
                 {"task": "{base}", "stale": STALE_REF + " {c}\n", "files": ["README.md"]},
                 id="reset hard to the base after preserving the tip keeps the tip at the stale ref"),
```

- [ ] **Step 3: Make the test function read the marks an arrange returns**

Replace `test_what_each_docs_commit_command_does_to_a_repository` with:

```python
@pytest.mark.parametrize("arrange, argv, failure, observe, holds", DOCS_COMMIT_COMMANDS)
def test_what_each_docs_commit_command_does_to_a_repository(
    tmp_path, arrange: Callable[[Path], Path | tuple[Path, dict[str, str]]], argv: list[str], failure: str | None,
    observe: Callable[[Path, Path, str | GitError], dict[str, object]], holds: dict[str, object],
):
    arranged = arrange(tmp_path)
    repo, marks = arranged if isinstance(arranged, tuple) else (arranged, {})
    values = {"repo": str(repo), "tmp": str(tmp_path), **marks}
    whole = ["-C", *(part.format(**values) for part in argv)]

    try:
        out: str | GitError = GIT.run(whole)
    except GitError as error:
        out = error

    assert (failure is None) == isinstance(out, str)
    if isinstance(out, GitError):
        assert failure in out.message
    assert observe(repo, tmp_path, out) == filled(holds, values)
```

(The existing rows hold no brace in their `holds`, so `filled` leaves them as they were; no existing assertion is
dropped.)

- [ ] **Step 4: Run the git tier**

Run: `timeout 300 uv run pytest tests/git/modules/workflow/adapters/test_git_cli.py -q`
Expected: all pass. If `test_git_cli.py` lives in a tier `uv run pytest -q` does not collect, run it by path as above
and keep it green.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/git/modules/workflow/adapters/repos.py tests/git/modules/workflow/adapters/test_git_cli.py
git commit -m "test(workflow): what each backfill and retirement git command does to a real repository"
```

---

### Task 7: The maps and the deviation

**Files:**
- Modify: `docs/project/engine-deviations.md` (append a section)
- Modify: `docs/project/engine-test-map/test_docs_commit.md`
- Modify: `docs/project/engine-test-map/test_stale_base.md`
- Modify: `docs/project/engine-test-map/steps_seam_docs_commit.md`
- Modify: `docs/project/engine-test-map/steps_seam_stale_base.md`

Every `unlit test` cell below names tests that exist after Tasks 1-6; the meta-test
`tests/architecture/test_map_rows_name_real_tests.py` checks it, and
`tests/architecture/test_findings_name_their_closing.py` checks that every Findings entry ends with what closes it.

- [ ] **Step 1: Append the deviation**

Find the commit that landed `stale_ref`: `git log --format=%h -1 -- unlit/modules/workflow/application/logic/docs_commit.py`
(Task 1's commit; no later task touches that file). Append to `docs/project/engine-deviations.md`, with `<sha>` replaced
by that hash:

```markdown

## The stale-branch ref and the scratch folder are named for unlit

- **`am`.** Preserves a stale branch at `refs/am/stale/<branch>/<sha8>-<stamp>` and writes rebuilt commits under a
  temporary folder named `agent-manager-docs-commit-...`.
- **`unlit`.** `refs/unlit/stale/<branch>/<sha8>-<stamp>` and `unlit-docs-commit-...`: the engine speaks as `unlit`.
- **Differs from.** The `stale_base` cases `a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` and
  `a_stale_branch_is_recreated_on_the_fetched_base` (their returned `preserved_ref` and observed refs) and the
  `docs_commit` cases `the_step_runs_no_forbidden_git_verb_unstamped_drafts` and
  `the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` (the `hash-object` path in their recorded calls). The
  `unlit` pins are
  `tests/modules/workflow/application/logic/test_docs_commit.py::test_the_stale_ref_names_the_branch_the_tip_and_the_time`
  and `tests/modules/workflow/adapters/test_temp_scratch.py::test_the_file_is_alone_in_a_folder_named_for_unlit`.
- **Commit.** `<sha>`.
- **Milestone 5.** The replay must expect `refs/unlit/stale/` where the recordings say `refs/am/stale/`, also inside the
  `stale_branch_gate` warning that names the ref; the scratch path is masked in the recordings apart from its prefix.
```

- [ ] **Step 2: Edit `test_docs_commit.md`**

Replace the `## Findings` section's second entry (the one starting `2. **\`backfilled\` is always \`[]\``) with:

```markdown
2. **A commit whose raw object is not UTF-8 text** makes `cat-file`'s decoding raise `UnicodeDecodeError` out of the
   step, as in `am`; no test pins it. Milestone 5, the maintainer's call.
```

In Finding 1, replace `` `S` proves that the service issues `` with `` `S` and `B` prove that the services issue ``,
and `` and `DocsCommitService` is a service `` with `` and `DocsCommitService` and `DocsBackfillService` are services ``.

In "Where each name went", replace the last row (the one starting `` | `_is_stamped`, ``) with these rows:

```markdown
| `_is_stamped`, `_split_commit`, `_SIGNATURE_HEADERS`, `_rebuild_commit` | `is_stamped`, `split_commit`, `_SIGNATURE_HEADERS`, `rebuild_commit` in `logic/docs_commit.py` |
| `_resolves`, `_git_ok` | `DocsBackfillService`'s handling of a `GitError` as "no" |
| `_preserved` | `DocsCommitService`'s fourth key, `preserved_ref` |
| `_backfill`, `_retire_stale_branch` | `DocsBackfillService(git, scratch, clock).backfill` / `.retire_stale_branch` in `unlit/modules/workflow/application/services/docs_backfill_service.py` |
| the `tempfile` folder | the port `Scratch`, its fake `FakeScratch` and its adapter `TempScratch` |
| `OTHER_HASH`, `DRAFT_AUTHOR`, `_task_branch`, `_commit_file`, `_drafts_scenario`, `_identity` | `docs_commit_answers.py`'s builders, and `repos.py`'s `commit_object` and `drafts` |
| `_rev`, `_range`, `_digest` | `G`'s observers and `B`'s literal shas |
```

In the `## Tests` abbreviations paragraph, append: `` `B` is
`tests/modules/workflow/application/services/test_docs_backfill_service.py`; `SC` is
`tests/modules/workflow/application/ports/test_scratch.py`; `TS` is
`tests/modules/workflow/adapters/test_temp_scratch.py`. ``

Replace the row for `test_the_step_runs_no_forbidden_git_verb:322` with:

```markdown
| `test_the_step_runs_no_forbidden_git_verb:322` | reshaped | `S::test_the_step_runs_no_forbidden_git_verb` | both parameters: `[drafts on the branch are backfilled before the documents are committed]` is `unstamped_drafts` |
```

Replace the sixteen `left` rows 508 to 787 and 873 with (`G` stands for
`G::test_what_each_docs_commit_command_does_to_a_repository`, written out in full in every cell):

```markdown
| `test_unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched:508` | reshaped | `B::test_backfill[unstamped drafts gain the current hash and the stamped one is rebuilt untouched]`, `S::test_commit_documents[drafts on the branch are backfilled before the documents are committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[hash-object of a rebuilt commit keeps its tree and identity and git reads its trailers]`, `G::test_what_each_docs_commit_command_does_to_a_repository[cat-file commit prints the headers and the message verbatim]` | proved in two halves (Finding 1) |
| `test_a_branch_with_nothing_unstamped_is_left_exactly_as_it_was:558` | reshaped | `B::test_backfill[a branch with nothing unstamped is left exactly as it was]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list reverse topo-order parents lists them oldest first]` | proved in two halves (Finding 1) |
| `test_commits_below_the_first_unstamped_keep_their_shas:574` | reshaped | `B::test_backfill[commits below the first unstamped keep their shas]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list reverse topo-order parents lists them oldest first]` | proved in two halves (Finding 1) |
| `test_drafts_that_already_hold_the_documents_are_stamped_instead_of_raising:588` | reshaped | `S::test_commit_documents[drafts that already hold the documents are stamped instead of raising]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref with a message and the old tip moves the branch once and writes the reflog line]` | proved in two halves (Finding 1) |
| `test_the_backfill_leaves_index_and_worktree_as_they_were:612` | reshaped | `B::test_backfill[unstamped drafts gain the current hash and the stamped one is rebuilt untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref to a commit of the same tree leaves the index and the worktree as they were]` | proved in two halves (Finding 1); the backfill's calls hold no reset and no checkout |
| `test_a_second_call_after_a_backfill_is_a_no_op:637` | reshaped | `S::test_a_second_call_after_a_backfill_is_a_no_op` | proved in two halves (Finding 1) |
| `test_the_backfill_moves_the_ref_once_and_records_it_in_the_reflog:653` | reshaped | `B::test_backfill[unstamped drafts gain the current hash and the stamped one is rebuilt untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref with a message and the old tip moves the branch once and writes the reflog line]` | proved in two halves (Finding 1) |
| `test_a_malformed_plan_hash_does_not_count_as_stamped:673` | reshaped | `B::test_backfill[a malformed plan hash does not count as stamped]`, `U::test_whether_a_message_is_stamped[a malformed hash]` | proved in two halves (Finding 1) |
| `test_a_branch_moved_meanwhile_makes_the_update_ref_refuse:690` | reshaped | `B::test_backfill[a branch moved meanwhile makes the update-ref refuse]`, `S::test_commit_documents[a refused backfill update-ref propagates before any add]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref with an old tip the branch has moved from fails]` | proved in two halves (Finding 1) |
| `test_a_merge_commit_in_range_leaves_the_branch_untouched:714` | reshaped | `B::test_backfill[a merge in range leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents of a range holding a merge prints a row with two parents]` | proved in two halves (Finding 1) |
| `test_a_root_commit_in_range_leaves_the_branch_untouched:732` | reshaped | `B::test_backfill[a root commit in range leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents of an orphan branch prints a root row]` | proved in two halves (Finding 1) |
| `test_an_unresolvable_base_leaves_the_branch_untouched:743` | reshaped | `B::test_backfill[an unresolvable base leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-parse verify quiet of a base that does not exist fails with exit 1]` | proved in two halves (Finding 1) |
| `test_a_detached_head_leaves_the_branch_untouched:754` | reshaped | `B::test_backfill[a detached head leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[symbolic-ref of a detached head fails with exit 1]` | proved in two halves (Finding 1) |
| `test_commits_reachable_from_origin_base_are_never_rewritten:768` | reshaped | `B::test_backfill[commits reachable from origin base are never rewritten]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents excluding origin main leaves out what origin holds]` | proved in two halves (Finding 1) |
| `test_a_signed_commit_is_rewritten_unsigned:787` | reshaped | `B::test_backfill[a signed commit is rewritten unsigned]`, `G::test_what_each_docs_commit_command_does_to_a_repository[cat-file commit of a signed commit prints its gpgsig header and continuation lines]` | proved in two halves (Finding 1) |
```

and, in place of the `test_ignored_documents_still_get_their_drafts_backfilled:873` row:

```markdown
| `test_ignored_documents_still_get_their_drafts_backfilled:873` | reshaped | `S::test_commit_documents[ignored documents still get their drafts backfilled]` | proved in two halves (Finding 1) |
```

Replace the note of the `test_ignored_documents_run_no_add_and_no_commit:860` row with `no \`add\` and no \`commit\`;
the calls are the two check-ignores and the probes`.

Append to the `## Added` table:

```markdown
| | added | `U::test_whether_a_message_is_stamped`, `U::test_a_raw_commit_splits_at_its_first_blank_line`, `U::test_a_rebuilt_commit`, `U::test_a_linear_range`, `U::test_the_excluded_range`, `U::test_the_stale_ref_names_the_branch_the_tip_and_the_time`, `U::test_the_backfill_reflog_message` | each rule alone, whole values |
| | added | `SC::test_the_fake_holds_the_content_and_releases_it`, `SC::test_the_fake_releases_when_the_block_raises`, `SC::test_the_fake_journals_into_a_given_list` |  |
| | added | `TS::test_the_file_holds_exactly_the_content`, `TS::test_the_file_is_alone_in_a_folder_named_for_unlit`, `TS::test_the_folder_is_removed_after_the_block`, `TS::test_the_folder_is_removed_when_the_block_raises`, `TS::test_two_holdings_never_share_a_folder`, `TS::test_without_a_parent_the_folder_is_in_the_system_temporary_folder` | real files in `tmp_path` |
| | added | `B::test_backfill[an empty range writes nothing]`, `B::test_backfill[a failing hash-object propagates and its scratch file is released]`, `B::test_each_scratch_file_is_released_before_the_next_is_held` |  |
| | added | `B::test_retire_stale_branch[a local base ahead of origin is the new base]`, `B::test_retire_stale_branch[an unstamped commit keeps the branch for the backfill]`, `B::test_retire_stale_branch[a malformed hash keeps the branch]`, `B::test_retire_stale_branch[this plan's hash inside a longer line does not keep the branch]`, `B::test_retire_stale_branch[an empty range retires nothing]`, `B::test_retire_stale_branch[a merge in range retires nothing]`, `B::test_retire_stale_branch[an unresolvable base retires nothing]`, `B::test_retire_stale_branch[a detached head retires nothing]`, `B::test_retire_stale_branch[a head outside refs/heads retires nothing]`, `B::test_retire_stale_branch[a failing reset propagates after the tip is preserved]`, `B::test_retire_stale_branch[a status of a lone newline is clean]`, `B::test_retire_stale_branch[a failing preserve propagates before any reset]` |  |
| | added | `S::test_commit_documents[a stale branch is retired before the documents are committed]` | the fourth key, `preserved_ref` |
| | added | `G::test_what_each_docs_commit_command_does_to_a_repository[symbolic-ref of a branch prints its ref]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents lists the task commits newest first with their parent]` | the retirement's listing |
```

- [ ] **Step 3: Edit `test_stale_base.md`**

In the Source line, replace `Card \`217474fe\`.` with `Cards \`217474fe\` and \`9f7e3355\`.`. In "Where each name went",
replace the row `` | `_documents`, `_commit_documents`, `repo` | card `9f7e3355` (03.4.1.5) | `` with:

```markdown
| `_documents`, `_commit_documents`, `repo` | `write_documents`, `init_repo` in `tests/git/modules/workflow/adapters/repos.py`, and `S`'s table in `test_docs_commit_service.py` |
```

In the `## Tests` abbreviations paragraph, append: `` `B` is
`tests/modules/workflow/application/services/test_docs_backfill_service.py`; `DS` is
`tests/modules/workflow/application/services/test_docs_commit_service.py`. `` (The map's `S` is already the worktree
service, so the docs-commit service test gets `DS` here.)

Replace the four rows 139, 155, 170, 184 with:

```markdown
| `test_a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated:139` | reshaped | `B::test_retire_stale_branch[a branch holding only an older plan's commits is preserved and recreated]`, `DS::test_commit_documents[a stale branch is retired before the documents are committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[reset hard to the base after preserving the tip keeps the tip at the stale ref]`, `G::test_what_each_docs_commit_command_does_to_a_repository[status porcelain excluding the untracked documents prints nothing]` | proved in two halves (Finding 1); the ref is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md)) |
| `test_a_branch_with_some_commits_of_this_plan_resumes_untouched:155` | reshaped | `B::test_retire_stale_branch[a branch with some commits of this plan resumes untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[cat-file commit prints the headers and the message verbatim]` | proved in two halves (Finding 1); the ref is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md)) |
| `test_a_dirty_worktree_keeps_a_stale_branch_as_it_is:170` | reshaped | `B::test_retire_stale_branch[a dirty worktree keeps a stale branch as it is]`, `G::test_what_each_docs_commit_command_does_to_a_repository[status porcelain excluding the documents prints another untracked file]` | proved in two halves (Finding 1); the ref is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md)) |
| `test_a_stale_branch_is_recreated_on_the_fetched_base:184` | reshaped | `B::test_retire_stale_branch[a stale branch is recreated on the fetched base]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base is-ancestor of a base behind origin succeeds silently]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base after a local-only commit fails]` | proved in two halves (Finding 1); the ref is `refs/unlit/stale/` ([engine-deviations.md](../engine-deviations.md)) |
```

- [ ] **Step 4: Edit `steps_seam_docs_commit.md`**

Source line: replace `Source: card \`3429c885\`;` with `Source: cards \`3429c885\` and \`9f7e3355\`;`. Delete Finding 2
(the paragraph starting `2. **The returned case is replayed without the backfill's probes.**`). Replace the paragraph
starting `` `R::test_every_recorded_docs_commit_case_is_mapped` `` with:

```markdown
`R::test_every_recorded_docs_commit_case_is_mapped` fails the gate when the recording's `docs_commit` cases change: 60
unique ids, exactly the union of the disjoint sets `PURE` (9), `REFUSED` (16), `RETURNED` (1), `CALLED` (4) and `REAL`
(30); every `PURE` case calls only `plan_hash` and `with_trailer`; every `REFUSED` case recorded no git call; every
`CALLED` case recorded its git calls.
```

Replace the note of the `the_returned_hash_is_the_hash_of_the_plan_file_on_disk` row with `the probes scripted on
\`main\``. Replace the rows of these cases:

```markdown
| `the_step_runs_no_forbidden_git_verb_documents_only` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_step_runs_no_forbidden_git_verb_documents_only]` | the probes on `main`; with `S::test_the_step_runs_no_forbidden_git_verb` |
| `the_step_runs_no_forbidden_git_verb_unstamped_drafts` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_step_runs_no_forbidden_git_verb_unstamped_drafts]` | the scratch path is `FakeScratch`'s ([engine-deviations.md](../engine-deviations.md)) |
| `the_backfill_moves_the_ref_once_and_records_it_in_the_reflog` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[the_backfill_moves_the_ref_once_and_records_it_in_the_reflog]` | the reflog: `G` `[update-ref with a message and the old tip moves the branch once and writes the reflog line]` |
| `ignored_documents_run_no_add_and_no_commit` | replayed | `R::test_a_called_case_runs_the_calls_am_recorded[ignored_documents_run_no_add_and_no_commit]` | the two check-ignores and the probes |
```

Replace the rows of the 15 other cases of this card with (each `left`):

```markdown
| `unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched` | left | `B::test_backfill[unstamped drafts gain the current hash and the stamped one is rebuilt untouched]`, `S::test_commit_documents[drafts on the branch are backfilled before the documents are committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[hash-object of a rebuilt commit keeps its tree and identity and git reads its trailers]` | real repositories (Finding 1); proved by the tests named |
| `a_branch_with_nothing_unstamped_is_left_exactly_as_it_was` | left | `B::test_backfill[a branch with nothing unstamped is left exactly as it was]` | real repositories (Finding 1); proved by the test named |
| `commits_below_the_first_unstamped_keep_their_shas` | left | `B::test_backfill[commits below the first unstamped keep their shas]` | real repositories (Finding 1); proved by the test named |
| `drafts_that_already_hold_the_documents_are_stamped_instead_of_raising` | left | `S::test_commit_documents[drafts that already hold the documents are stamped instead of raising]` | real repositories (Finding 1); proved by the test named |
| `the_backfill_leaves_index_and_worktree_as_they_were` | left | `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref to a commit of the same tree leaves the index and the worktree as they were]` | real repositories (Finding 1); proved by the test named |
| `a_second_call_after_a_backfill_is_a_no_op` | left | `S::test_a_second_call_after_a_backfill_is_a_no_op` | real repositories (Finding 1); proved by the test named |
| `a_malformed_plan_hash_does_not_count_as_stamped` | left | `B::test_backfill[a malformed plan hash does not count as stamped]` | real repositories (Finding 1); proved by the test named |
| `a_branch_moved_meanwhile_makes_the_update_ref_refuse` | left | `B::test_backfill[a branch moved meanwhile makes the update-ref refuse]`, `G::test_what_each_docs_commit_command_does_to_a_repository[update-ref with an old tip the branch has moved from fails]` | real repositories (Finding 1); proved by the tests named |
| `a_merge_commit_in_range_leaves_the_branch_untouched` | left | `B::test_backfill[a merge in range leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents of a range holding a merge prints a row with two parents]` | real repositories (Finding 1); proved by the tests named |
| `a_root_commit_in_range_leaves_the_branch_untouched` | left | `B::test_backfill[a root commit in range leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents of an orphan branch prints a root row]` | real repositories (Finding 1); proved by the tests named |
| `an_unresolvable_base_leaves_the_branch_untouched` | left | `B::test_backfill[an unresolvable base leaves the branch untouched]` | real repositories (Finding 1); proved by the test named |
| `a_detached_head_leaves_the_branch_untouched` | left | `B::test_backfill[a detached head leaves the branch untouched]`, `G::test_what_each_docs_commit_command_does_to_a_repository[symbolic-ref of a detached head fails with exit 1]` | real repositories (Finding 1); proved by the tests named |
| `commits_reachable_from_origin_base_are_never_rewritten` | left | `B::test_backfill[commits reachable from origin base are never rewritten]`, `G::test_what_each_docs_commit_command_does_to_a_repository[rev-list parents excluding origin main leaves out what origin holds]` | real repositories (Finding 1); proved by the tests named |
| `a_signed_commit_is_rewritten_unsigned` | left | `B::test_backfill[a signed commit is rewritten unsigned]`, `G::test_what_each_docs_commit_command_does_to_a_repository[cat-file commit of a signed commit prints its gpgsig header and continuation lines]` | real repositories (Finding 1); proved by the tests named |
| `ignored_documents_still_get_their_drafts_backfilled` | left | `S::test_commit_documents[ignored documents still get their drafts backfilled]` | real repositories (Finding 1); proved by the test named |
```

(The `B` alias reaches this map through `Abbreviations: as in [test_docs_commit.md]`, which Step 2 extended.)

- [ ] **Step 5: Edit `steps_seam_stale_base.md`**

Source line: replace `Source: card \`217474fe\`;` with `Source: cards \`217474fe\` and \`9f7e3355\`;`. In the
abbreviations paragraph append `` `B` is `tests/modules/workflow/application/services/test_docs_backfill_service.py`;
`DS` is `tests/modules/workflow/application/services/test_docs_commit_service.py`. `` Replace the four retirement rows
with:

```markdown
| `a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated` | left | `B::test_retire_stale_branch[a branch holding only an older plan's commits is preserved and recreated]`, `DS::test_commit_documents[a stale branch is retired before the documents are committed]`, `G::test_what_each_docs_commit_command_does_to_a_repository[reset hard to the base after preserving the tip keeps the tip at the stale ref]` | real repositories (Finding 1); proved by the tests named; the recorded ref is `refs/am/stale/` (deviation) |
| `a_branch_with_some_commits_of_this_plan_resumes_untouched` | left | `B::test_retire_stale_branch[a branch with some commits of this plan resumes untouched]` | real repositories (Finding 1); proved by the test named |
| `a_dirty_worktree_keeps_a_stale_branch_as_it_is` | left | `B::test_retire_stale_branch[a dirty worktree keeps a stale branch as it is]`, `G::test_what_each_docs_commit_command_does_to_a_repository[status porcelain excluding the documents prints another untracked file]` | real repositories (Finding 1); proved by the tests named |
| `a_stale_branch_is_recreated_on_the_fetched_base` | left | `B::test_retire_stale_branch[a stale branch is recreated on the fetched base]`, `G::test_what_each_stale_base_command_does_to_a_repository[merge-base is-ancestor of a base behind origin succeeds silently]` | real repositories (Finding 1); proved by the tests named; the recorded ref is `refs/am/stale/` (deviation) |
```

- [ ] **Step 6: Run the map meta-tests and the gates**

Run: `uv run pytest tests/architecture -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. A meta-test failure names the map, the line and the reference; fix the cell (a typo in a test
name, or an alias the map does not define), never the meta-test.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-deviations.md docs/project/engine-test-map/test_docs_commit.md \
  docs/project/engine-test-map/test_stale_base.md docs/project/engine-test-map/steps_seam_docs_commit.md \
  docs/project/engine-test-map/steps_seam_stale_base.md
git commit -m "docs(test-map): map am's backfill and stale-branch tests and cases, and the unlit stale ref"
```

---

## Self-review (done while writing)

- **Spec coverage.** §4.1 → Task 1; §4.2 → Task 2 (with the profile-forced `LocalFiles` route, stated in Global
  Constraints); §4.3 → Task 3; §4.4 and §4.5 → Task 4 (`probes`, `on_main` in Task 3's builders); §4.6 → Task 7 Step 1;
  §5.1 → Task 1; §5.2 → Task 2; §5.3 → Task 3 (all 13 backfill rows, the release-order test, all 14 retirement rows
  plus two Review Focus rows); §5.4 → Task 4 (probes spliced, five new rows, the forbidden-verb test, the second-call
  test); §5.5 → Task 6 (all 17 rows; `merge-base` already proved by the stale-base table); §5.6 → Task 5; §6.1-§6.4 →
  Task 7. §7 (out of scope) is respected: no `GitPort`, `Files`, `GitCli` or `FakeGitPort` change, no wiring of
  `TempScratch`.
- **Placeholders.** The one value left to the implementer is the deviation's commit hash, with the exact command that
  yields it (the spec asks for exactly that).
- **Type consistency.** `moved(ref, new, old, digest=DIGEST, worktree=WT)`, `on_task(tip, newest_first, oldest_first,
  raws, origin=False, worktree=WT)`, `drafted(worktree=WT, shas=SHAS)`, `backfilled_calls(worktree, shas)`,
  `drafted_calls(worktree, shas)` are used with these signatures in Tasks 3, 4 and 5; `DocsBackfillService(git,
  scratch, clock)` and `DocsCommitService(git, files, backfill)` match across Tasks 3-5; `FakeScratch`'s default
  path equals `SCRATCH`.
- **Validated:** Tasks 1-6's code was applied to a scratch copy of the repository: `ruff check` clean, `xarch check
  --strict` clean, the whole suite green (the one failure there, `tests/acceptance/test_app.py`'s installed-script
  test, comes from the copied virtualenv's script paths and passes in the real worktree).
- **Spec divergences, stated:** `DocsCommitService` takes a `DocsBackfillService` (profile rule); `TempScratch` takes an
  optional `files: LocalFiles` (profile rule); `drafts(root)` takes
  no `tmp` (it writes beside `root`, which is `tmp_path / "repo"`); `test_stale_base.md` and `steps_seam_stale_base.md`
  use the alias `DS` for the docs-commit service test because their `S` already names the worktree service test.
<!-- task-pipeline: validated -->
