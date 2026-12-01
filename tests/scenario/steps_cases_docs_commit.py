"""The docs_commit group of the steps seam: one case per test of `am`'s `tests/steps/test_docs_commit.py`."""

import hashlib

from tests.scenario.steps_builders import (
    CASE,
    REC,
    before_answer,
    call,
    capture,
    case,
    check,
    commit,
    contains,
    encoded,
    env,
    equals,
    err,
    git,
    git_runner,
    lacks,
    namespace,
    obs,
    repo,
    ret,
    same_as,
    symlink,
    write,
)

GROUP = "docs_commit"
"""The group every case here belongs to."""

R = f"{CASE}/repo"
"""The case's repository on `main`."""

SPEC = "docs/superpowers/specs/task-commit-the-spec-and-ba15da20.md"
"""The spec's worktree-relative path."""

PLAN = "docs/superpowers/plans/task-commit-the-spec-and-ba15da20.md"
"""The plan's worktree-relative path."""

TITLE = "Commit the spec and plan with the Plan-Hash trailer"
"""The card title the step reads."""

SUBJECT = f"docs: add spec and plan for {TITLE}"
"""The docs commit's subject."""

SPEC_TEXT = "# spec\n\nthe design.\n"
"""The spec's text."""

PLAN_TEXT = "# plan\n\nthe steps.\n<!-- task-pipeline: validated -->\n"
"""The plan's text."""

REWRITTEN = "# plan\n\nrewritten.\n"
"""The plan's text after an edit between two calls."""


def digest_of(text: str) -> str:
    """The first eight hex of the sha256 of `text` encoded as UTF-8."""
    return hashlib.sha256(text.encode()).hexdigest()[:8]


DIGEST = digest_of(PLAN_TEXT)
"""The plan's hash."""

DIGEST2 = digest_of(REWRITTEN)
"""The rewritten plan's hash."""

TRAILER = f"Plan-Hash: {DIGEST}"
"""The trailer line the plan's hash makes."""

OTHER_HASH = "0123abcd"
"""A valid Plan-Hash that is not the plan's."""

DRAFT_AUTHOR = "Draft Author <draft@example.com>"
"""The author of draft A."""

PLAN_HASH_SHAPE = "[0-9a-f]{8}"
"""The shape `reducers.is_plan_hash` accepts."""

NO_CALLS = git_runner(inner="empty", record=True)
"""A runner that runs nothing and records every argv."""

TASK = git(R, "checkout", "-q", "-b", "task", "main")
"""Create and check out `task` from `main`."""


def DOCS(root: str = R) -> list[dict]:
    """Write the spec and the plan under `root`."""
    return [write(f"{root}/{SPEC}", SPEC_TEXT), write(f"{root}/{PLAN}", PLAN_TEXT)]


def CD(runner: dict | None = None, **changes: object) -> dict:
    """`commit_documents` with the test's standard arguments, `changes` applied."""
    args: dict = {"card_details": namespace(title=TITLE), "spec_path": SPEC, "plan_path": PLAN, "worktree": R, "base_branch": "main"}
    args.update(changes)
    return call("commit_documents", runner=runner, **args)


def commit_file(name: str, message: str, author: str | None = None, author_date: str | None = None,
                committer_date: str | None = None, root: str = R) -> list[dict]:
    """Write `name` = `<name>: <message>`, add it, commit it alone with `message`, the author and dates given."""
    if author is None and author_date is None and committer_date is None:
        return [commit(root, name, f"{name}: {message}\n", message)]
    actions = [] if committer_date is None else [env(GIT_COMMITTER_DATE=committer_date)]
    flags = [] if author is None else ["--author", author]
    flags += [] if author_date is None else ["--date", author_date]
    committed = git(root, "commit", "-q", "-m", message, *flags)
    return [*actions, write(f"{root}/{name}", f"{name}: {message}\n"), git(root, "add", "--", name), committed]


def head_sha(name: str, revision: str = "HEAD") -> dict:
    """Capture the full sha of `revision` under `name`."""
    return capture(name, R, "rev-parse", "--verify", revision)


def identity(name: str, revision: str) -> list[dict]:
    """Capture `revision`'s author line as `<name>_author` and its committer line as `<name>_committer`, dates raw."""
    return [
        capture(f"{name}_author", R, "show", "-s", "--date=raw", "--format=%an <%ae> %ad", revision),
        capture(f"{name}_committer", R, "show", "-s", "--date=raw", "--format=%cn <%ce> %cd", revision),
    ]


DRAFTS = [
    TASK,
    *commit_file("drafts/a.md", "draft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>", author=DRAFT_AUTHOR,
                 author_date="981153306 +0530", committer_date="1015243567 -0700"),
    head_sha("A"),
    *commit_file("drafts/b.md", f"stamped by an earlier plan\n\nPlan-Hash: {OTHER_HASH}", author_date="1049519228 +0100",
                 committer_date="1083827289 +0000"),
    head_sha("B"),
    *commit_file("drafts/c.md", "draft plan", author_date="1118142550 -0300", committer_date="1152317411 +0900"),
    head_sha("C"),
    env(GIT_COMMITTER_DATE="1767225600 +0000"),
    *DOCS(),
]
"""`task` off `main`: unstamped draft A, B stamped by another plan, unstamped draft C, shas captured; documents written."""


def IGN(folder: str = "docs/superpowers/") -> list[dict]:
    """Commit a `.gitignore` ignoring `folder` on the current branch."""
    return [write(f"{R}/.gitignore", f"{folder}\n"), git(R, "add", ".gitignore"), git(R, "commit", "-q", "-m", f"ignore {folder}")]


def branch(name: str, *keys: object, root: str = R) -> list:
    """The path to branch `name`'s commits (newest first) in the observed repository, then `keys`."""
    return obs("repos", root, "branches", name, *keys)


def mine(name: str) -> list:
    """The path to the captured value `name`."""
    return obs("captured", name)


def result(digest: str, committed: bool, *backfilled: str) -> list[dict]:
    """Checks that call 0 returned `digest`, the captured shas `backfilled` in order, and `committed`."""
    checks = [equals(ret(0, "plan_hash"), digest), check(ret(0, "backfilled"), "length", value=len(backfilled))]
    checks += [same_as(ret(0, "backfilled", index), mine(name)) for index, name in enumerate(backfilled)]
    return [*checks, equals(ret(0, "documents_committed"), committed)]


REPOS = {"repos": [R]}
"""Observe the case's repository."""

FORBIDDEN_VERBS = ["-A", "--all", "--amend", "reset", "clean", "push", "rm", "restore", "rebase", "filter-branch", "cherry-pick"]
"""Argv elements the step never passes to git."""

TRAILER_CASES = [
    ("subject_only", "wip", "wip\n\nPlan-Hash: a1b2c3d4\n"),
    ("subject_and_body", "subject\n\nbody line one\nbody line two\n", "subject\n\nbody line one\nbody line two\n\nPlan-Hash: a1b2c3d4\n"),
    ("co_authored_block", "subject\n\nbody\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n",
     "subject\n\nbody\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nPlan-Hash: a1b2c3d4\n"),
    ("extra_trailing_newlines", "subject\n\nbody\n\n\n\n", "subject\n\nbody\n\nPlan-Hash: a1b2c3d4\n"),
    ("prose_with_a_colon", "subject\n\nNote this: the colon is mid-line prose\n",
     "subject\n\nNote this: the colon is mid-line prose\n\nPlan-Hash: a1b2c3d4\n"),
    ("subject_that_looks_like_a_trailer", "fix: the thing", "fix: the thing\n\nPlan-Hash: a1b2c3d4\n"),
]
"""The trailer rule's rows: pin id, message, expected text."""

BAD_ARGUMENTS = [
    ({"plan_path": "docs/superpowers/plans/absent.md"}, "cannot find the plan_path document"),
    ({"spec_path": "docs/superpowers/specs/absent.md"}, "cannot find the spec_path document"),
    ({"spec_path": ""}, "needs a non-empty spec_path"),
    ({"plan_path": "   "}, "needs a non-empty plan_path"),
    ({"plan_path": None}, "needs a path string for plan_path"),
    ({"spec_path": "/etc/passwd"}, "needs a worktree-relative spec_path"),
    ({"plan_path": "/var/absolute-plan.md"}, "needs a worktree-relative plan_path"),
    ({"worktree": "relative/worktree"}, "needs an existing absolute worktree directory"),
    ({"worktree": "/nonexistent/agent-manager-docs-commit"}, "needs an existing absolute worktree directory"),
    ({"card_details": None}, "needs card_details carrying a non-blank"),
    ({"card_details": namespace(title="  ")}, "needs card_details carrying a non-blank"),
    ({"spec_path": "../escape.md"}, "outside the worktree"),
    ({"base_branch": ""}, "needs a non-empty base_branch"),
    ({"base_branch": "   "}, "needs a non-empty base_branch"),
    ({"base_branch": None}, "needs a non-empty base_branch"),
]
"""The bad-argument rows in pin order: overrides, needle."""


ADD_CALL = {"documents_only": 11, "unstamped_drafts": 19}
"""The index of the step's one `add` among its recorded git calls, by scenario."""

UPDATE_REF_CALL = 18
"""The index of the backfill's one `update-ref` among the step's recorded git calls in the drafts scenario."""


def forbidden_verbs(scenario: str) -> dict:
    """The forbidden-verb case for `scenario` (`documents_only` or `unstamped_drafts`)."""
    setup = DRAFTS if scenario == "unstamped_drafts" else DOCS()
    checks = [
        check(obs("all_git_calls"), "differs", value=[]),
        check(obs("all_git_calls"), "each_lacks", value=FORBIDDEN_VERBS),
        check(obs("all_git_calls"), "count_containing", value=["add"], count=1),
        equals(obs("all_git_calls", ADD_CALL[scenario]), ["-C", R, "add", "--", SPEC, PLAN]),
        check(obs("all_git_calls"), "count_containing", value=["checkout", "-f"], count=0),
    ]
    if scenario == "unstamped_drafts":
        checks.append(check(obs("all_git_calls"), "count_containing", value=["update-ref"], count=1))
    return case(GROUP, f"the_step_runs_no_forbidden_git_verb_{scenario}", [repo(R), *setup, CD(runner=REC)], ["returned"], checks)


def untouched(name: str, setup: list[dict], **changes: object) -> dict:
    """A case whose branch the backfill must leave alone: no backfill, the old tip under the docs commit."""
    do = [repo(R), *setup, *DOCS(), head_sha("old_tip"), CD(**changes), head_sha("parent", "HEAD~1")]
    checks = [equals(ret(0, "backfilled"), []), same_as(mine("parent"), mine("old_tip")), equals(obs("trees", R, "head"), SUBJECT)]
    return case(GROUP, name, do, ["returned"], checks, observe={"trees": [R], **REPOS})


def ignored_hashed(source: str) -> dict:
    """The ignored-documents case for `source` (`gitignore` or `exclude`)."""
    rule = IGN() if source == "gitignore" else [write(f"{R}/.git/info/exclude", "docs/superpowers/\n")]
    do = [
        repo(R), *rule, *DOCS(), head_sha("head"), capture("porcelain", R, "status", "--porcelain", "--untracked-files=all", raw=True),
        CD(), capture("porcelain_after", R, "status", "--porcelain", "--untracked-files=all", raw=True),
        capture("cached", R, "diff", "--cached", "--name-only", raw=True),
    ]
    checks = [
        equals(ret(0), {"plan_hash": DIGEST, "backfilled": [], "documents_committed": False}),
        same_as(obs("trees", R, "sha"), mine("head")),
        same_as(mine("porcelain_after"), mine("porcelain")),
        equals(mine("cached"), ""),
        equals(obs("exists", f"{R}/{SPEC}"), True),
        equals(obs("exists", f"{R}/{PLAN}"), True),
    ]
    observe = {"trees": [R], "exists": [f"{R}/{SPEC}", f"{R}/{PLAN}"]}
    return case(GROUP, f"ignored_documents_are_hashed_but_not_committed_{source}", do, ["returned"], checks, observe=observe)


def one_ignored(ignored: str) -> dict:
    """The case where git ignores only the `ignored` document (`spec` or `plan`)."""
    folder = "docs/superpowers/specs/" if ignored == "spec" else "docs/superpowers/plans/"
    expected, other = (SPEC, PLAN) if ignored == "spec" else (PLAN, SPEC)
    do = [
        repo(R), *IGN(folder), TASK, *commit_file("draft.txt", "unstamped draft"), *DOCS(), head_sha("head"), CD(runner=REC),
        capture("cached", R, "diff", "--cached", "--name-only", raw=True),
    ]
    checks = [
        equals(err(0, "attributes", "ignored"), expected),
        equals(err(0, "attributes", "tracked"), other),
        contains(err(0, "message"), expected),
        contains(err(0, "message"), other),
        check(obs("all_git_calls"), "count_containing", value=["add"], count=0),
        check(obs("all_git_calls"), "count_containing", value=["update-ref"], count=0),
        same_as(obs("trees", R, "sha"), mine("head")),
        equals(mine("cached"), ""),
    ]
    return case(GROUP, f"only_one_ignored_document_raises_before_any_add_{ignored}", do, ["raised:PartlyIgnoredDocumentsError"], checks,
                observe={"trees": [R]})


def task_worktree(row: str) -> dict:
    """The linked-worktree case, the documents ignored on `main` (`ignored`) or tracked (`tracked`)."""
    wt = f"{CASE}/worktrees/task"
    rule = IGN() if row == "ignored" else []
    do = [
        repo(R), *rule, git(R, "worktree", "add", "-q", "-b", "task", wt, "main"), *DOCS(wt),
        capture("before", wt, "rev-list", "--count", "main..HEAD"), CD(worktree=wt),
        capture("after", wt, "rev-list", "--count", "main..HEAD"),
        capture("status", wt, "status", "--porcelain", "--untracked-files=all", raw=True),
    ]
    checks = [equals(ret(0, "plan_hash"), DIGEST), equals(ret(0, "backfilled"), [])]
    checks.append(equals(ret(0, "documents_committed"), row == "tracked"))
    if row == "ignored":
        checks += [equals(mine("after"), "0"), same_as(mine("before"), mine("after")), equals(mine("status"), "")]
    else:
        checks += [
            equals(mine("after"), "1"),
            check(branch("task", 0, "message"), "ends_with", value=f"\n{TRAILER}"),
            equals(branch("task", 0, "files"), sorted([SPEC, PLAN])),
        ]
    return case(GROUP, f"a_task_worktree_commits_the_documents_only_when_git_tracks_them_{row}", do, ["returned"], checks, observe=REPOS)


DOCS_COMMIT_CASES: list[dict] = [
    case(GROUP, "plan_hash_is_the_first_eight_hex_of_the_sha256",
         [call("plan_hash", content=encoded("# plan\n\n<!-- task-pipeline: validated -->\n"))], ["returned"],
         [equals(ret(0), digest_of("# plan\n\n<!-- task-pipeline: validated -->\n"))]),
    case(GROUP, "plan_hash_has_the_shape_the_reducer_accepts", [call("plan_hash", content=encoded("anything at all"))], ["returned"],
         [check(ret(0), "length", value=8), check(ret(0), "matches", value="[^A-Z]*"), check(ret(0), "matches", value=PLAN_HASH_SHAPE)]),
    case(GROUP, "plan_hash_changes_when_one_byte_of_the_plan_changes",
         [call("plan_hash", content=encoded("# plan\n\nbody\n")),
          call("plan_hash", content=encoded("# plan\n\nbody\n<!-- task-pipeline: validated -->\n")),
          call("plan_hash", content=encoded("a")), call("plan_hash", content=encoded("b"))],
         ["returned"] * 4, [check(ret(0), "differs_from", other=ret(1)), check(ret(2), "differs_from", other=ret(3))]),
    *[case(GROUP, f"trailer_rule_{row}", [call("with_trailer", message=message, digest="a1b2c3d4")], ["returned"],
           [equals(ret(0), expected)])
      for row, message, expected in TRAILER_CASES],
    case(GROUP, "the_step_makes_one_commit_whose_subject_and_trailer_are_exact", [repo(R), *DOCS(), CD()], ["returned"],
         [check(branch("main"), "length", value=2), check(branch("main", 0, "message"), "starts_with", value=f"{SUBJECT}\n"),
          check(branch("main", 0, "message"), "ends_with", value=f"\nPlan-Hash: {DIGEST}"), equals(ret(0, "plan_hash"), DIGEST)],
         observe=REPOS),
    case(GROUP, "the_returned_hash_is_the_hash_of_the_plan_file_on_disk", [repo(R), *DOCS(), CD()], ["returned"],
         [equals(ret(0), {"plan_hash": DIGEST, "backfilled": [], "documents_committed": True}),
          check(ret(0, "plan_hash"), "matches", value=PLAN_HASH_SHAPE)]),
    case(GROUP, "only_the_two_declared_documents_are_committed",
         [repo(R), *DOCS(), write(f"{R}/stray.txt", "not mine\n"), write(f"{R}/README.md", "edited by somebody else\n"), CD(),
          capture("porcelain", R, "status", "--porcelain", raw=True)], ["returned"],
         [equals(branch("main", 0, "files"), sorted([SPEC, PLAN])), contains(mine("porcelain"), "stray.txt"),
          contains(mine("porcelain"), "README.md")], observe=REPOS),
    case(GROUP, "an_unrelated_already_staged_file_is_not_swept_into_the_docs_commit",
         [repo(R), *DOCS(), write(f"{R}/README.md", "staged by somebody else\n"), git(R, "add", "README.md"), CD(),
          capture("cached", R, "diff", "--cached", "--name-only", raw=True)], ["returned"],
         [equals(branch("main", 0, "files"), sorted([SPEC, PLAN])), contains(mine("cached"), "README.md")], observe=REPOS),
    forbidden_verbs("documents_only"),
    forbidden_verbs("unstamped_drafts"),
    case(GROUP, "a_second_call_commits_nothing_and_returns_the_same_hash",
         [repo(R), *DOCS(), CD(), capture("after_first", R, "rev-list", "--count", "HEAD"), CD(),
          capture("after_second", R, "rev-list", "--count", "HEAD")], ["returned"] * 2,
         [same_as(ret(1), ret(0)), same_as(mine("after_second"), mine("after_first"))]),
    case(GROUP, "a_plan_edited_between_runs_gets_its_own_commit_with_the_new_hash",
         [repo(R), *DOCS(), CD(), write(f"{R}/{PLAN}", REWRITTEN), capture("after_first", R, "rev-list", "--count", "HEAD"), CD(),
          capture("after_second", R, "rev-list", "--count", "HEAD")], ["returned"] * 2,
         [check(ret(1, "plan_hash"), "differs_from", other=ret(0, "plan_hash")), equals(mine("after_first"), "2"),
          equals(mine("after_second"), "3"), equals(ret(1, "plan_hash"), DIGEST2),
          check(branch("main", 0, "message"), "ends_with", value=f"\nPlan-Hash: {DIGEST2}")], observe=REPOS),
    case(GROUP, "documents_committed_without_a_trailer_raise_instead_of_lying",
         [repo(R), *DOCS(), git(R, "add", "--", SPEC, PLAN), git(R, "commit", "-m", "docs: committed by a human, untagged"), CD()],
         ["raised:UntaggedDocumentsError"],
         [equals(err(0, "attributes", "plan_hash"), DIGEST), contains(err(0, "message"), DIGEST), contains(err(0, "message"), SPEC),
          contains(err(0, "message"), PLAN), check(branch("main"), "length", value=2)], observe=REPOS),
    *[case(GROUP, f"a_bad_argument_raises_value_error_before_any_git_runs_overrides{index}",
           [repo(R), *DOCS(), CD(runner=NO_CALLS, **overrides)], ["raised:ValueError"],
           [contains(err(0, "message"), needle), equals(obs("git_calls", "0"), [])])
      for index, (overrides, needle) in enumerate(BAD_ARGUMENTS)],
    case(GROUP, "a_document_path_resolving_outside_the_worktree_is_refused",
         [repo(R), *DOCS(), write(f"{CASE}/escape.md", "# not in the worktree\n"), CD(runner=NO_CALLS, spec_path="../escape.md")],
         ["raised:ValueError"],
         [contains(err(0, "message"), "outside the worktree"), contains(err(0, "message"), f"{CASE}/escape.md"),
          equals(obs("git_calls", "0"), [])]),
    case(GROUP, "a_worktree_reached_through_a_symlink_still_works",
         [repo(R), *DOCS(), symlink(f"{CASE}/link-to-repo", R), CD(worktree=f"{CASE}/link-to-repo")], ["returned"],
         [check(ret(0, "plan_hash"), "matches", value=PLAN_HASH_SHAPE), check(branch("main"), "length", value=2)], observe=REPOS),
    case(GROUP, "unstamped_drafts_gain_the_current_hash_and_the_stamped_one_is_untouched",
         [repo(R), *DRAFTS, head_sha("main_before", "main"), head_sha("old_tip"),
          capture("b_message", R, "show", "-s", "--format=%B", "<captured:B>"),
          *identity("a", "<captured:A>"), *identity("b", "<captured:B>"), *identity("c", "<captured:C>"), CD(),
          capture("diff", R, "diff", "<captured:old_tip>", "task~1", raw=True)],
         ["returned"],
         [*result(DIGEST, True, "A", "C"),
          check(branch("task"), "length", value=5),
          check(branch("task", 3, "message"), "ends_with", value=f"\n{TRAILER}"),
          check(branch("task", 1, "message"), "ends_with", value=f"\n{TRAILER}"),
          equals(branch("task", 3, "message"), f"draft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n{TRAILER}"),
          equals(branch("task", 1, "message"), f"draft plan\n\n{TRAILER}"),
          same_as(branch("task", 2, "message"), mine("b_message")),
          lacks(branch("task", 2, "message"), DIGEST),
          check(branch("task", 2, "sha"), "differs_from", other=mine("B")),
          equals(mine("diff"), ""),
          same_as(branch("task", 3, "author"), mine("a_author")), same_as(branch("task", 3, "committer"), mine("a_committer")),
          same_as(branch("task", 2, "author"), mine("b_author")), same_as(branch("task", 2, "committer"), mine("b_committer")),
          same_as(branch("task", 1, "author"), mine("c_author")), same_as(branch("task", 1, "committer"), mine("c_committer")),
          equals(mine("a_author"), "Draft Author <draft@example.com> 981153306 +0530"),
          check(mine("a_committer"), "ends_with", value=" 1015243567 -0700"),
          check(mine("b_author"), "ends_with", value=" 1049519228 +0100"),
          check(mine("b_committer"), "ends_with", value=" 1083827289 +0000"),
          check(mine("c_author"), "ends_with", value=" 1118142550 -0300"),
          check(mine("c_committer"), "ends_with", value=" 1152317411 +0900"),
          check(branch("task", 0, "message"), "starts_with", value=f"{SUBJECT}\n"),
          check(branch("task", 0, "message"), "ends_with", value=f"\n{TRAILER}"),
          same_as(branch("main", 0, "sha"), mine("main_before"))],
         observe=REPOS),
    case(GROUP, "a_branch_with_nothing_unstamped_is_left_exactly_as_it_was",
         [repo(R), TASK, *DOCS(), *commit_file("a.txt", f"current\n\nPlan-Hash: {DIGEST}"),
          *commit_file("b.txt", f"earlier\n\nPlan-Hash: {OTHER_HASH}"), head_sha("old_tip", "task"),
          capture("before", R, "rev-list", "--reverse", "main..HEAD"), CD(), head_sha("parent", "HEAD~1"),
          capture("after", R, "rev-list", "--reverse", "main..HEAD~1")], ["returned"],
         [equals(ret(0, "backfilled"), []), same_as(mine("parent"), mine("old_tip")), same_as(mine("after"), mine("before"))]),
    case(GROUP, "commits_below_the_first_unstamped_keep_their_shas",
         [repo(R), TASK, *commit_file("s.txt", f"stamped\n\nPlan-Hash: {OTHER_HASH}"), head_sha("stamped"),
          *commit_file("u.txt", "unstamped"), head_sha("unstamped"), *DOCS(), CD()], ["returned"],
         [*result(DIGEST, True, "unstamped"), check(branch("task"), "length", value=4), same_as(branch("task", 2, "sha"), mine("stamped")),
          check(branch("task", 1, "sha"), "differs_from", other=mine("unstamped"))], observe=REPOS),
    case(GROUP, "drafts_that_already_hold_the_documents_are_stamped_instead_of_raising",
         [repo(R), TASK, *DOCS(), git(R, "add", "--", SPEC, PLAN), git(R, "commit", "-q", "-m", "docs: drafts committed by the role"),
          head_sha("draft"), capture("before", R, "rev-list", "--count", "HEAD"), CD(), capture("after", R, "rev-list", "--count", "HEAD")],
         ["returned"],
         [*result(DIGEST, True, "draft"), same_as(mine("after"), mine("before")),
          check(branch("task", 0, "message"), "ends_with", value=f"\n{TRAILER}")], observe=REPOS),
    case(GROUP, "the_backfill_leaves_index_and_worktree_as_they_were",
         [repo(R), TASK, *commit_file("notes.txt", "unstamped draft"), head_sha("unstamped"), *DOCS(),
          write(f"{R}/README.md", "staged by somebody else\n"), git(R, "add", "README.md"), write(f"{R}/notes.txt", "edited, not staged\n"),
          capture("before", R, "status", "--porcelain", "--untracked-files=all", raw=True), CD(),
          capture("after", R, "status", "--porcelain", "--untracked-files=all", raw=True)], ["returned"],
         [contains(mine("before"), f"?? {SPEC}\n"), contains(mine("before"), f"?? {PLAN}\n"),
          *result(DIGEST, True, "unstamped"),
          equals(mine("before"), f"M  README.md\n M notes.txt\n?? {PLAN}\n?? {SPEC}\n"),
          equals(mine("after"), "M  README.md\n M notes.txt\n"),
          contains(mine("after"), "M  README.md\n"), contains(mine("after"), " M notes.txt\n"),
          equals(branch("task", 0, "files"), sorted([SPEC, PLAN]))], observe=REPOS),
    case(GROUP, "a_second_call_after_a_backfill_is_a_no_op",
         [repo(R), *DRAFTS, CD(), head_sha("head"), CD()], ["returned"] * 2,
         [check(ret(0, "backfilled"), "differs", value=[]),
          equals(ret(1, "backfilled"), []), same_as(ret(1, "plan_hash"), ret(0, "plan_hash")), equals(ret(1, "documents_committed"), True),
          check(ret(1), "keys", value=["backfilled", "documents_committed", "plan_hash"]),
          same_as(obs("trees", R, "sha"), mine("head"))], observe={"trees": [R]}),
    case(GROUP, "the_backfill_moves_the_ref_once_and_records_it_in_the_reflog",
         [repo(R), *DRAFTS, head_sha("old_tip"), CD(runner=REC)], ["returned"],
         [check(obs("all_git_calls"), "count_containing", value=["update-ref"], count=1),
          check(obs("all_git_calls"), "count_containing", value=["update-ref", "refs/heads/task"], count=1),
          same_as(obs("all_git_calls", UPDATE_REF_CALL, -1), mine("old_tip")),
          check(obs("reflogs", f"{R} refs/heads/task"), "has_item", where={"message": f"docs_commit: backfill Plan-Hash {DIGEST}"}),
          same_as(obs("reflogs", f"{R} refs/heads/task", 2, "sha"), mine("old_tip"))],
         observe={"reflogs": [[R, "refs/heads/task"]]}),
    case(GROUP, "a_malformed_plan_hash_does_not_count_as_stamped",
         [repo(R), TASK, *commit_file("m.txt", "draft\n\nPlan-Hash: zzz"), head_sha("malformed"), *DOCS(), CD()], ["returned"],
         [*result(DIGEST, True, "malformed"), check(branch("task"), "length", value=3),
          contains(branch("task", 1, "message"), "\nPlan-Hash: zzz\n"),
          check(branch("task", 1, "message"), "ends_with", value=f"\n{TRAILER}")],
         observe=REPOS),
    case(GROUP, "a_branch_moved_meanwhile_makes_the_update_ref_refuse",
         [repo(R), *DRAFTS,
          CD(runner=git_runner(answers=(before_answer(["update-ref"], [git(R, "commit", "-q", "--allow-empty", "-m", "racer")]),)))],
         ["raised:GitError"], [equals(branch("task", 0, "message"), "racer")], observe=REPOS),
    untouched("a_merge_commit_in_range_leaves_the_branch_untouched",
              [TASK, *commit_file("x.txt", "unstamped on task"), git(R, "checkout", "-q", "-b", "side", "main"),
               *commit_file("y.txt", "unstamped on side"), git(R, "checkout", "-q", "task"),
               git(R, "merge", "-q", "--no-ff", "side", "-m", "merge side"), *commit_file("u.txt", "unstamped after the merge")]),
    untouched("a_root_commit_in_range_leaves_the_branch_untouched",
              [git(R, "checkout", "-q", "--orphan", "task"), *commit_file("orphan.txt", "unstamped root")]),
    untouched("an_unresolvable_base_leaves_the_branch_untouched", [TASK, *commit_file("u.txt", "unstamped")], base_branch="no-such-branch"),
    case(GROUP, "a_detached_head_leaves_the_branch_untouched",
         [repo(R), TASK, *commit_file("u.txt", "unstamped"), git(R, "checkout", "-q", "--detach", "task"), *DOCS(), head_sha("old_tip"),
          CD(),
          head_sha("parent", "HEAD~1")], ["returned"],
         [equals(ret(0, "backfilled"), []), same_as(mine("parent"), mine("old_tip")), equals(obs("trees", R, "head"), SUBJECT),
          same_as(branch("task", 0, "sha"), mine("old_tip"))], observe={"trees": [R], **REPOS}),
    case(GROUP, "commits_reachable_from_origin_base_are_never_rewritten",
         [repo(R), git(R, "checkout", "-q", "-b", "upstream", "main"), *commit_file("u0.txt", "unstamped upstream commit"), head_sha("u0"),
          git(R, "update-ref", "refs/remotes/origin/main", "<captured:u0>"), git(R, "checkout", "-q", "-b", "task", "upstream"),
          *commit_file("u1.txt", "unstamped task commit"), head_sha("u1"), *DOCS(), CD()], ["returned"],
         [*result(DIGEST, True, "u1"), same_as(branch("task", 2, "sha"), mine("u0")),
          check(branch("task", 1, "message"), "ends_with", value=f"\n{TRAILER}"), lacks(branch("task", 2, "message"), TRAILER)],
         observe=REPOS),
    case(GROUP, "a_signed_commit_is_rewritten_unsigned",
         [repo(R), TASK, *commit_file("before.txt", "unstamped before the signed one"), head_sha("base"),
          head_sha("tree", "HEAD^{tree}"),
          write(f"{CASE}/signed-commit",
                "tree <captured:tree>\nparent <captured:base>\nauthor Signer <signer@example.com> 1000000000 +0200\n"
                "committer Signer <signer@example.com> 1000000000 +0200\ngpgsig -----BEGIN PGP SIGNATURE-----\n \n"
                " not-a-real-signature\n -----END PGP SIGNATURE-----\n\nsigned draft\n"),
          git(R, "hash-object", "-t", "commit", "-w", f"{CASE}/signed-commit", capture="signed"),
          git(R, "update-ref", "refs/heads/task", "<captured:signed>"), *DOCS(), CD(),
          capture("rewritten", R, "cat-file", "commit", "task~1", raw=True)], ["returned"],
         [*result(DIGEST, True, "base", "signed"), check(branch("task"), "length", value=4),
          equals(branch("task", 1, "signed"), False),
          lacks(mine("rewritten"), "gpgsig"), lacks(mine("rewritten"), "not-a-real-signature"),
          contains(mine("rewritten"), "author Signer <signer@example.com> 1000000000 +0200\n"),
          check(branch("task", 1, "message"), "ends_with", value=f"\n{TRAILER}")], observe=REPOS),
    ignored_hashed("gitignore"),
    ignored_hashed("exclude"),
    case(GROUP, "ignored_documents_run_no_add_and_no_commit", [repo(R), *IGN(), *DOCS(), CD(runner=REC)], ["returned"],
         [check(obs("all_git_calls"), "count_containing", value=["check-ignore"], count=2),
          check(obs("all_git_calls"), "each_lacks", value=["add", "commit"])]),
    case(GROUP, "ignored_documents_still_get_their_drafts_backfilled", [repo(R), *IGN(), *DRAFTS, CD()], ["returned"],
         [*result(DIGEST, False, "A", "C"), check(branch("task"), "length", value=5),
          check(branch("task", 2, "message"), "ends_with", value=f"\n{TRAILER}"),
          check(branch("task", 1, "message"), "ends_with", value=f"\nPlan-Hash: {OTHER_HASH}"),
          check(branch("task", 0, "message"), "ends_with", value=f"\n{TRAILER}")], observe=REPOS),
    case(GROUP, "ignored_documents_with_no_tagged_commit_do_not_raise",
         [repo(R), *IGN(), TASK, *DOCS(), CD(), capture("range", R, "rev-list", "main..HEAD", raw=True)], ["returned"],
         [equals(ret(0, "documents_committed"), False), equals(mine("range"), "")]),
    case(GROUP, "ignored_documents_track_a_plan_edited_between_runs",
         [repo(R), *IGN(), *DOCS(), CD(), head_sha("head"), write(f"{R}/{PLAN}", REWRITTEN), CD()], ["returned"] * 2,
         [equals(ret(1, "plan_hash"), DIGEST2), check(ret(1, "plan_hash"), "differs_from", other=ret(0, "plan_hash")),
          equals(ret(1, "documents_committed"), False), same_as(obs("trees", R, "sha"), mine("head"))], observe={"trees": [R]}),
    one_ignored("spec"),
    one_ignored("plan"),
    task_worktree("ignored"),
    task_worktree("tracked"),
]
"""Every docs_commit case, in the pin test file's line order."""
