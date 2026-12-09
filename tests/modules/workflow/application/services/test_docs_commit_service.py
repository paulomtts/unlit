import hashlib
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
    EDITED_SPEC_BODY,
    EDITED_SPEC_DIGEST,
    IDENTITY,
    OLD,
    PLAN,
    PLAN_BODY,
    PLAN_SUBJECT,
    SCRATCH,
    SPEC,
    SPEC_BODY,
    SPEC_DIGEST,
    SPEC_SUBJECT,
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
    add_one,
    backfill_probes,
    blob_of,
    cat,
    commit,
    commit_one,
    dirty,
    dirty_one,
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
    one_file,
    ordered,
    preserve,
    probes,
    raw,
    rebuilt_raws,
    reset,
    resolves,
    restored,
    retire_probes,
    saved,
    staged,
    staged_one,
    tracked,
    under_head,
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
            ordered(BASE, ["^main"]): "", dirty(): "", under_head(): f"{TASK}\n", preserve(STALE, OLD): "", reset("main"): "", add(): "",
            saved(SPEC): f"{blob_of(SPEC)}\n", saved(PLAN): f"{blob_of(PLAN)}\n",
            **{argv: "" for path in (SPEC, PLAN) for argv in restored(path)}, staged(): STAGED_BOTH, commit(): ""}
RETIRED_CALLS = [*CHECKS, *retire_probes(), cat(OLD), dirty(), under_head(), head_tip(), preserve(STALE, OLD),
                 resolves("origin/main"),
                 saved(SPEC), saved(PLAN), reset("main"), *restored(SPEC), *restored(PLAN), *backfill_probes(BASE), add(), staged(),
                 commit()]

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
        service(git, fake).commit_documents(**{**ARGS, **overrides})

    assert (type(raised.value), str(raised.value)) == (ValueError, message)
    assert git.calls == []
    assert fake.read == []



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


PLAN_ARGS = dict(card_details=SimpleNamespace(title=TITLE), plan_path=PLAN, worktree=WT, base_branch="main")
SPEC_ARGS = dict(card_details=SimpleNamespace(title=TITLE), spec_path=SPEC, worktree=WT, base_branch="main")
SPEC_RESULT = {"plan_hash": SPEC_DIGEST, "backfilled": [], "documents_committed": True}
KEYS = ["plan_hash", "backfilled", "documents_committed"]
COMMIT_PLAN = commit_one(PLAN, DIGEST, PLAN_SUBJECT)
COMMIT_SPEC = commit_one(SPEC, SPEC_DIGEST, SPEC_SUBJECT)
ONE_DOCUMENT = [
    pytest.param("commit_plan", PLAN, PLAN_BODY, DIGEST, dict(spec_path=None, plan_path=PLAN), id="the plan"),
    pytest.param("commit_spec", SPEC, SPEC_BODY, SPEC_DIGEST, dict(spec_path=SPEC, plan_path=None), id="the spec"),
]


def one_step_args(method: str) -> dict[str, object]:
    return {"commit_plan": PLAN_ARGS, "commit_spec": SPEC_ARGS}[method]


def test_commit_plan_commits_the_plan_alone_under_its_hash():
    git = FakeGitPort({ignore(PLAN): not_ignored(PLAN), **on_main(TIP), add_one(PLAN): "", staged_one(PLAN): f"{PLAN}\n",
                       COMMIT_PLAN: ""})
    fake = one_file(PLAN, PLAN_BODY)

    outcome = service(git, fake).commit_plan(**PLAN_ARGS)

    assert (outcome, list(outcome)) == (RESULT, KEYS)
    assert git.calls == [list(argv) for argv in [ignore(PLAN), *PROBES, add_one(PLAN), staged_one(PLAN), COMMIT_PLAN]]
    assert fake.read == [Path(WT) / PLAN]


def test_commit_plan_twice_commits_once():
    git = FakeGitPort({ignore(PLAN): not_ignored(PLAN), **on_main(TIP), add_one(PLAN): "",
                       staged_one(PLAN): [f"{PLAN}\n", ""], COMMIT_PLAN: "",
                       log(): f"{PLAN_SUBJECT}\n\nPlan-Hash: {DIGEST}\n\nbase\n\n"})
    step = service(git, one_file(PLAN, PLAN_BODY))

    first = step.commit_plan(**PLAN_ARGS)
    second = step.commit_plan(**PLAN_ARGS)

    assert (first, second) == (RESULT, RESULT)
    assert git.calls == [list(argv) for argv in [
        ignore(PLAN), *PROBES, add_one(PLAN), staged_one(PLAN), COMMIT_PLAN,
        ignore(PLAN), *PROBES, add_one(PLAN), staged_one(PLAN), log(),
    ]]


def test_commit_plan_backfills_the_branch():
    git = FakeGitPort({ignore(PLAN): not_ignored(PLAN), **drafted(), add_one(PLAN): "", staged_one(PLAN): f"{PLAN}\n",
                       COMMIT_PLAN: ""})

    outcome = service(git, one_file(PLAN, PLAN_BODY)).commit_plan(**PLAN_ARGS)

    assert outcome == {"plan_hash": DIGEST, "backfilled": [A, C], "documents_committed": True}
    assert git.calls == [list(argv) for argv in [ignore(PLAN), *drafted_calls(), add_one(PLAN), staged_one(PLAN), COMMIT_PLAN]]


def test_commit_spec_commits_the_spec_alone_under_the_specs_hash():
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC), **on_main(TIP), add_one(SPEC): "", staged_one(SPEC): f"{SPEC}\n",
                       COMMIT_SPEC: ""})
    fake = one_file(SPEC, SPEC_BODY)

    outcome = service(git, fake).commit_spec(**SPEC_ARGS)

    assert SPEC_DIGEST == hashlib.sha256(SPEC_BODY.encode("utf-8")).hexdigest()[:8]
    assert (outcome, list(outcome)) == (SPEC_RESULT, KEYS)
    assert git.calls == [list(argv) for argv in [ignore(SPEC), *PROBES, add_one(SPEC), staged_one(SPEC), COMMIT_SPEC]]
    assert fake.read == [Path(WT) / SPEC]


def test_commit_spec_twice_commits_once():
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC), **on_main(TIP), add_one(SPEC): "",
                       staged_one(SPEC): [f"{SPEC}\n", ""], COMMIT_SPEC: "",
                       log(): f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n\nbase\n\n"})
    step = service(git, one_file(SPEC, SPEC_BODY))

    first = step.commit_spec(**SPEC_ARGS)
    second = step.commit_spec(**SPEC_ARGS)

    assert (first, second) == (SPEC_RESULT, SPEC_RESULT)
    assert git.calls == [list(argv) for argv in [
        ignore(SPEC), *PROBES, add_one(SPEC), staged_one(SPEC), COMMIT_SPEC,
        ignore(SPEC), *PROBES, add_one(SPEC), staged_one(SPEC), log(),
    ]]


def test_commit_spec_backfills_the_branch():
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC), **drafted(digest=SPEC_DIGEST), add_one(SPEC): "",
                       staged_one(SPEC): f"{SPEC}\n", COMMIT_SPEC: ""})
    scratch = FakeScratch()
    step = DocsCommitService(git, one_file(SPEC, SPEC_BODY), DocsBackfillService(git, scratch, FakeClock(NOW)))

    outcome = step.commit_spec(**SPEC_ARGS)

    assert outcome == {"plan_hash": SPEC_DIGEST, "backfilled": [A, C], "documents_committed": True}
    assert git.calls == [list(argv) for argv in [
        ignore(SPEC), *drafted_calls(digest=SPEC_DIGEST), add_one(SPEC), staged_one(SPEC), COMMIT_SPEC]]
    assert [f"Plan-Hash: {SPEC_DIGEST}" in text.decode("utf-8") for text in scratch.written] == [True, False, True]


def test_a_spec_edited_after_its_commit_makes_the_branch_stale():
    commit_edited = commit_one(SPEC, EDITED_SPEC_DIGEST, SPEC_SUBJECT)
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC),
                       **on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old(f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n")}),
                       head_tip(): [f"{OLD}\n", f"{BASE}\n"], ordered(BASE, ["^main"]): "", dirty_one(SPEC): "",
                       under_head(): f"{TASK}\n", preserve(STALE, OLD): "", reset("main"): "",
                       saved(SPEC): f"{blob_of(SPEC)}\n", **{argv: "" for argv in restored(SPEC)},
                       add_one(SPEC): "", staged_one(SPEC): f"{SPEC}\n", commit_edited: ""})

    outcome = service(git, one_file(SPEC, EDITED_SPEC_BODY)).commit_spec(**SPEC_ARGS)

    assert outcome == {"plan_hash": EDITED_SPEC_DIGEST, "backfilled": [], "documents_committed": True, "preserved_ref": STALE}
    assert git.calls == [list(argv) for argv in [
        ignore(SPEC), *retire_probes(), cat(OLD), dirty_one(SPEC), under_head(), head_tip(), preserve(STALE, OLD),
        resolves("origin/main"), saved(SPEC), reset("main"), *restored(SPEC), *backfill_probes(BASE),
        add_one(SPEC), staged_one(SPEC), commit_edited,
    ]]


def test_an_unedited_spec_keeps_its_branch():
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC),
                       **on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old(f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n")}),
                       add_one(SPEC): "", staged_one(SPEC): "", log(): f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n\nbase\n\n"})

    outcome = service(git, one_file(SPEC, SPEC_BODY)).commit_spec(**SPEC_ARGS)

    assert outcome == SPEC_RESULT
    assert git.calls == [list(argv) for argv in [
        ignore(SPEC), *retire_probes(), cat(OLD), *backfill_probes(OLD), add_one(SPEC), staged_one(SPEC), log()]]


def test_commit_spec_refuses_a_missing_spec_naming_itself():
    fake = one_file(PLAN, PLAN_BODY)
    git = FakeGitPort()

    with pytest.raises(ValueError, match="cannot find the spec_path document") as raised:
        service(git, fake).commit_spec(**SPEC_ARGS)

    assert str(raised.value) == (
        f"docs_commit.commit_spec cannot find the spec_path document at '/abs/wt/{SPEC}'; the `spec` phase was supposed to "
        "write it"
    )
    assert (git.calls, fake.read) == ([], [])


@pytest.mark.parametrize("method, overrides, message", [
    pytest.param("commit_plan", dict(plan_path="docs/superpowers/plans/absent.md"),
                 "docs_commit.commit_plan cannot find the plan_path document at '/abs/wt/docs/superpowers/plans/absent.md'; "
                 "the `plan` phase was supposed to write it", id="plan absent"),
    pytest.param("commit_plan", dict(plan_path="/tmp/p.md"),
                 "docs_commit.commit_plan needs a worktree-relative plan_path, but '/tmp/p.md' is absolute; `git add --` would "
                 "stage a file outside the run", id="plan absolute"),
    pytest.param("commit_spec", dict(spec_path=None), "docs_commit.commit_spec needs a path string for spec_path, got None",
                 id="spec none"),
    pytest.param("commit_spec", dict(spec_path="  "), "docs_commit.commit_spec needs a non-empty spec_path, got '  '",
                 id="spec blank"),
    pytest.param("commit_plan", dict(worktree="relative/worktree"),
                 "docs_commit.commit_plan needs an existing absolute worktree directory, got 'relative/worktree'",
                 id="plan relative worktree"),
    pytest.param("commit_spec", dict(worktree=None), "docs_commit.commit_spec needs an absolute worktree path, got None",
                 id="spec no worktree"),
    pytest.param("commit_spec", dict(worktree="/nonexistent/wt"),
                 "docs_commit.commit_spec needs an existing absolute worktree directory, got '/nonexistent/wt'",
                 id="spec missing worktree"),
    pytest.param("commit_plan", dict(card_details=SimpleNamespace(title="  ")),
                 "docs_commit.commit_plan needs card_details carrying a non-blank title for the commit subject, got "
                 "namespace(title='  ')", id="plan blank title"),
    pytest.param("commit_spec", dict(base_branch=""), "docs_commit.commit_spec needs a non-empty base_branch, got ''",
                 id="spec empty base"),
    pytest.param("commit_plan", dict(plan_path="../escape.md"),
                 "docs_commit.commit_plan refuses plan_path '/abs/wt/../escape.md': it resolves to '/abs/escape.md', which "
                 "is outside the worktree '/abs/wt'", id="plan escaping by dot-dot"),
])
def test_the_one_document_steps_refuse_naming_themselves(method, overrides, message):
    fake = files()
    git = FakeGitPort()

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        getattr(service(git, fake), method)(**{**one_step_args(method), **overrides})

    assert (type(raised.value), str(raised.value)) == (ValueError, message)
    assert (git.calls, fake.read) == ([], [])


@pytest.mark.parametrize("method, path, body, digest, paths", ONE_DOCUMENT)
def test_commit_spec_with_nothing_to_commit_and_no_tagged_commit_is_untagged(method, path, body, digest, paths):
    git = FakeGitPort({ignore(path): not_ignored(path), **on_main(TIP), add_one(path): "", staged_one(path): "",
                       log(): "docs: by hand\n\nPlan-Hash: 0123abcd\n\n"})

    with pytest.raises(UntaggedDocumentsError) as raised:
        getattr(service(git, one_file(path, body)), method)(**one_step_args(method))

    assert shape(raised.value) == shape(UntaggedDocumentsError(plan_hash=digest, **paths))
    assert git.calls == [list(argv) for argv in [ignore(path), *PROBES, add_one(path), staged_one(path), log()]]


@pytest.mark.parametrize("method, path, body, digest, paths", ONE_DOCUMENT)
def test_an_ignored_document_is_hashed_and_never_committed(method, path, body, digest, paths):
    git = FakeGitPort({ignore(path): "", **on_main(TIP)})

    outcome = getattr(service(git, one_file(path, body)), method)(**one_step_args(method))

    assert outcome == {"plan_hash": digest, "backfilled": [], "documents_committed": False}
    assert git.calls == [list(argv) for argv in [ignore(path), *PROBES]]
