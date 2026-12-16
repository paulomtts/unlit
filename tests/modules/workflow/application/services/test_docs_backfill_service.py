"""Integration: `DocsBackfillService` over `FakeGitPort`, the real scratch and the clock of a wired program; git sees
each scratch file at the fixed `SCRATCH` path through `Scratched`."""
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

import pytest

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
    Scratched,
    backfill_probes,
    backfilled_calls,
    blob_of,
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
    ordered,
    preserve,
    raw,
    rebuilt_raws,
    reset,
    resolves,
    restored,
    retire_probes,
    saved,
    under_head,
    unresolved,
)
from tests.modules.workflow.application.wired import Wired, wired
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.domain.errors import GitError, SharedStaleBranchError

NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)
MINE = "9" * 40
REBUILT = [text.encode("utf-8") for text in rebuilt_raws().values()]
STAMPED_A = raw(TREES["a"], BASE, AUTHORS["a"], COMMITTERS["a"], STAMPED["a"])
SIGNATURE = ("gpgsig -----BEGIN PGP SIGNATURE-----", " ", " iQEzBAABCAAdFiEEfake", " -----END PGP SIGNATURE-----")
DETACHED = GitError("no output", argv=list(head_ref()), exit_code=1)
MOVED = GitError(f"cannot lock ref '{TASK}': is at {'9' * 40} but expected {C}", argv=list(moved(TASK, C2, C)), exit_code=128)
HASH_FAILED = GitError("fatal: corrupt commit", argv=list(hashed(SCRATCH)), exit_code=128)
NOT_ANCESTOR = GitError("no output", argv=list(is_ancestor()), exit_code=1)
RESET_FAILED = GitError("fatal: Unable to create '/abs/wt/.git/index.lock': File exists.", argv=list(reset("main")),
                        exit_code=128)
ABSENT_DOCUMENT = GitError("fatal: could not open 'docs' for reading: No such file or directory", argv=list(saved(SPEC)),
                           exit_code=128)
SAVE_FAILED = GitError("error: unable to write object", argv=list(saved(PLAN)), exit_code=1)
PRESERVE_FAILED = GitError("fatal: update_ref failed", argv=list(preserve(STALE, OLD)), exit_code=128)


def single(sha: str, parent: str, message: str, extra_headers: tuple[str, ...] = (), origin: bool = False) -> dict:
    return {**on_task(sha, "", f"{sha} {parent}\n",
                      {sha: raw(TREES["a"], parent, AUTHORS["a"], COMMITTERS["a"], message, extra_headers)}, origin=origin),
            hashed(SCRATCH): f"{A2}\n", moved(TASK, A2, sha): ""}


def rewritten(parent: str, message: str, extra_headers: tuple[str, ...] = ()) -> list[bytes]:
    return [raw(TREES["a"], parent, AUTHORS["a"], COMMITTERS["a"], message, extra_headers).encode("utf-8", errors="surrogateescape")]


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
    pytest.param({resolves("main"): unresolved("main"), resolves("origin/main"): unresolved("origin/main")}, [],
                 [resolves("main"), resolves("origin/main")], [], id="an unresolvable base leaves the branch untouched"),
    pytest.param({**single(A, ORIGIN, "task work\n", origin=True), resolves("main"): unresolved("main"),
                  ordered(A, ["^origin/main"]): f"{A} {ORIGIN}\n"}, [A],
                 [resolves("main"), resolves("origin/main"), head_ref(), head_tip(), resolves("origin/main"),
                  ordered(A, ["^origin/main"]), cat(A), hashed(SCRATCH), moved(TASK, A2, A)],
                 rewritten(ORIGIN, f"task work\n\nPlan-Hash: {DIGEST}\n"), id="a base only origin holds is stamped against it"),
    pytest.param({resolves("main"): f"{BASE}\n", head_ref(): DETACHED}, [], [resolves("main"), head_ref()], [],
                 id="a detached head leaves the branch untouched"),
    pytest.param(single(A, ORIGIN, "task work\n", origin=True), [A],
                 [*backfill_probes(A, origin=True), cat(A), hashed(SCRATCH), moved(TASK, A2, A)],
                 rewritten(ORIGIN, f"task work\n\nPlan-Hash: {DIGEST}\n"),
                 id="commits reachable from origin base are never rewritten"),
    pytest.param(single(A, BASE, "caf\udce9\n", ("encoding ISO-8859-1",)), [A],
                 [*backfill_probes(A), cat(A), hashed(SCRATCH), moved(TASK, A2, A)],
                 rewritten(BASE, f"caf\udce9\n\nPlan-Hash: {DIGEST}\n", ("encoding ISO-8859-1",)),
                 id="a commit message that is not utf-8 is rewritten byte for byte"),
    pytest.param(single(A, BASE, "signed draft\n", SIGNATURE), [A],
                 [*backfill_probes(A), cat(A), hashed(SCRATCH), moved(TASK, A2, A)],
                 rewritten(BASE, f"signed draft\n\nPlan-Hash: {DIGEST}\n"), id="a signed commit is rewritten unsigned"),
    pytest.param(on_task(BASE, "", "", {}), [], backfill_probes(BASE), [], id="an empty range writes nothing"),
    pytest.param({**drafted(), hashed(SCRATCH): HASH_FAILED}, HASH_FAILED,
                 [*backfill_probes(C), cat(A), cat(B), cat(C), hashed(SCRATCH)], REBUILT[:1],
                 id="a failing hash-object propagates and its scratch file is released"),
]


def ran(answers: dict, call) -> tuple[object, Wired, Scratched]:
    w = wired(git=answers, now=NOW)
    git = Scratched(w.fakes.git)
    try:
        outcome: object = call(DocsBackfillService(git, w.app.ports.workflow.scratch, w.fakes.clock))
    except (GitError, LookupError) as error:
        outcome = error
    return outcome, w, git


def judged(outcome: object, then: object) -> None:
    if isinstance(then, GitError):
        assert outcome is then
    else:
        assert outcome == then


@pytest.mark.parametrize("given, then, calls, written", BACKFILLS)
def test_backfill(given, then, calls, written):
    outcome, w, git = ran(given, lambda service: service.backfill(WT, "main", DIGEST))

    judged(outcome, then)
    assert w.fakes.git.calls == [list(argv) for argv in calls]
    assert git.written == written
    assert [(path.name, path.exists()) for path in git.held] == [("commit", False)] * len(written)
    assert w.fakes.clock.reads == 0


class Overlap:
    """`GitPort` over `scratched`: before each scratch `hash-object` is passed on, notes whether each file held so far,
    this call's included, still exists."""

    def __init__(self, scratched: Scratched) -> None:
        self._scratched = scratched
        self.alive: list[list[bool]] = []

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> str:
        if list(argv[2:6]) == ["hash-object", "-t", "commit", "-w"]:
            self.alive.append([path.exists() for path in [*self._scratched.held, Path(argv[6])]])
        return self._scratched.run(argv, timeout=timeout)


def test_each_scratch_file_is_released_before_the_next_is_held():
    w = wired(git=drafted(), now=NOW)
    scratched = Scratched(w.fakes.git)
    overlap = Overlap(scratched)

    DocsBackfillService(overlap, w.app.ports.workflow.scratch, w.fakes.clock).backfill(WT, "main", DIGEST)

    assert overlap.alive == [[True], [False, True], [False, False, True]]
    assert len({path.parent for path in scratched.held}) == 3
    assert w.fakes.git.calls == [list(argv) for argv in [*backfill_probes(C), cat(A), cat(B), cat(C), hashed(SCRATCH),
                                                         hashed(SCRATCH), hashed(SCRATCH), moved(TASK, C2, C)]]


def stale(message: str | None = None, origin: bool = False, status: str = "", changes: dict | None = None) -> dict:
    return {**on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old() if message is None else old(message)}, origin=origin),
            dirty(): status, under_head(): f"{TASK}\n", under_head(excluding(True)): f"{TASK}\n",
            under_head(["^origin/main"]): f"{TASK}\n",
            preserve(STALE, OLD): "", reset("main"): "", is_ancestor(): "", reset("origin/main"): "",
            saved(SPEC): f"{blob_of(SPEC)}\n", saved(PLAN): f"{blob_of(PLAN)}\n",
            **restoring(SPEC), **restoring(PLAN), **(changes or {})}


def restoring(path: str) -> dict[tuple[str, ...], object]:
    return {argv: "" for argv in restored(path)}


def retired(origin: bool = False, present: tuple[str, ...] = (SPEC, PLAN)) -> list[tuple[str, ...]]:
    return [*retire_probes(origin), cat(OLD), dirty(), under_head(excluding(origin)), head_tip(), preserve(STALE, OLD),
            resolves("origin/main"),
            saved(SPEC), saved(PLAN), reset("origin/main" if origin else "main"),
            *[call for path in present for call in restored(path)]]


RETIREMENTS = [
    pytest.param(stale(), STALE, retired(), 1, id="a branch holding only an older plan's commits is preserved and recreated"),
    pytest.param(stale(changes={saved(SPEC): ABSENT_DOCUMENT}), STALE, retired(present=(PLAN,)), 1,
                 id="a document missing from the worktree is not restored"),
    pytest.param(stale(changes={saved(PLAN): SAVE_FAILED}), SAVE_FAILED,
                 [*retire_probes(), cat(OLD), dirty(), under_head(), head_tip(), preserve(STALE, OLD), resolves("origin/main"),
                  saved(SPEC), saved(PLAN)], 1, id="a document that cannot be saved stops the retirement before the reset"),
    pytest.param(stale(changes={listing(excluding()): f"{MINE} {OLD}\n{OLD} {BASE}\n",
                                cat(MINE): raw(TREES["b"], OLD, AUTHORS["b"], COMMITTERS["b"], f"my work\n\nPlan-Hash: {DIGEST}\n")}),
                 None, [*retire_probes(), cat(MINE)], 0, id="a branch with some commits of this plan resumes untouched"),
    pytest.param(stale(status="?? scratch.txt\n"), None, [*retire_probes(), cat(OLD), dirty()], 0,
                 id="a dirty worktree keeps a stale branch as it is"),
    pytest.param(stale(origin=True), STALE, retired(origin=True), 1, id="a stale branch is recreated on the fetched base"),
    pytest.param(stale(origin=True, changes={is_ancestor(): NOT_ANCESTOR}), STALE, retired(origin=True), 1,
                 id="a local base that left origin is not the new base"),
    pytest.param(stale("old work\n"), None, [*retire_probes(), cat(OLD)], 0, id="an unstamped commit keeps the branch for the backfill"),
    pytest.param(stale("old work\n\nPlan-Hash: zzz\n"), None, [*retire_probes(), cat(OLD)], 0, id="a malformed hash keeps the branch"),
    pytest.param(stale(f"old work\n\nPlan-Hash: 11111111\nx Plan-Hash: {DIGEST}\n"), STALE, retired(), 1,
                 id="this plan's hash inside a longer line does not keep the branch"),
    pytest.param(stale(changes={listing(excluding()): ""}), None, retire_probes(), 0, id="an empty range retires nothing"),
    pytest.param(stale(changes={listing(excluding()): f"{OLD} {BASE} {A}\n"}), None, retire_probes(), 0,
                 id="a merge in range retires nothing"),
    pytest.param({resolves("main"): unresolved("main"), resolves("origin/main"): unresolved("origin/main")}, None,
                 [resolves("main"), resolves("origin/main")], 0, id="an unresolvable base retires nothing"),
    pytest.param({**stale(origin=True), resolves("main"): unresolved("main"),
                  listing(["^origin/main"]): f"{OLD} {BASE}\n"}, STALE,
                 [resolves("main"), resolves("origin/main"), head_ref(), resolves("origin/main"), listing(["^origin/main"]),
                  cat(OLD), dirty(), under_head(["^origin/main"]), *retired(origin=True)[7:]], 1,
                 id="a stale branch on a base only origin holds is recreated on it"),
    pytest.param({resolves("main"): f"{BASE}\n", head_ref(): DETACHED}, None, [resolves("main"), head_ref()], 0,
                 id="a detached head retires nothing"),
    pytest.param(stale(changes={head_ref(): "refs/tags/v1\n"}), None, [resolves("main"), head_ref()], 0,
                 id="a head outside refs/heads retires nothing"),
    pytest.param(stale(changes={reset("main"): RESET_FAILED}), RESET_FAILED, retired()[:-4], 1,
                 id="a failing reset propagates after the tip is preserved"),
    pytest.param(stale(status="\n"), STALE, retired(), 1, id="a status of a lone newline is clean"),
    pytest.param(stale(changes={preserve(STALE, OLD): PRESERVE_FAILED}), PRESERVE_FAILED,
                 [*retire_probes(), cat(OLD), dirty(), under_head(), head_tip(), preserve(STALE, OLD)], 1,
                 id="a failing preserve propagates before any reset"),
]


@pytest.mark.parametrize("listed, others", [
    pytest.param(f"refs/heads/t/task-b\n{TASK}\n", ("t/task-b",), id="a branch it is stacked on"),
    pytest.param("refs/heads/t/task-a\nrefs/heads/t/task-b\n", ("t/task-a", "t/task-b"), id="a whole stack"),
])
def test_a_stale_branch_holding_another_branchs_commits_is_refused_and_left_as_it_is(listed, others):
    w = wired(git=stale(changes={under_head(): listed}), now=NOW)
    git = Scratched(w.fakes.git)

    with pytest.raises(SharedStaleBranchError) as raised:
        DocsBackfillService(git, w.app.ports.workflow.scratch, w.fakes.clock).retire_stale_branch(WT, "main", DIGEST, (SPEC, PLAN))

    assert (raised.value.branch, raised.value.base_branch, raised.value.others, w.fakes.clock.reads) == ("task", "main", others, 0)
    assert (git.held, git.written) == ([], [])
    assert w.fakes.git.calls == [list(argv) for argv in [*retire_probes(), cat(OLD), dirty(), under_head()]]
    assert f"--base-branch <one of: {', '.join(others)}>" in str(raised.value)


@pytest.mark.parametrize("given, then, calls, reads", RETIREMENTS)
def test_retire_stale_branch(given, then, calls, reads):
    outcome, w, git = ran(given, lambda service: service.retire_stale_branch(WT, "main", DIGEST, (SPEC, PLAN)))

    judged(outcome, then)
    assert w.fakes.git.calls == [list(argv) for argv in calls]
    assert w.fakes.clock.reads == reads
    assert (git.held, git.written) == ([], [])
