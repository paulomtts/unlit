"""The integrate group of the steps seam: one case per test of `am`'s `tests/steps/test_integrate.py`, in pin line order."""

from tests.scenario.steps_builders import (
    CASE,
    REC,
    bare,
    call,
    capture,
    case,
    check,
    commit,
    contains,
    equals,
    err,
    error_answer,
    git,
    git_runner,
    lacks,
    mkdir,
    obs,
    path,
    repo,
    ret,
    same_as,
    write,
    write_bytes,
)

R = f"{CASE}/repo"
"""The repository under integration."""

W = f"{CASE}/integrate-wt"
"""The integration worktree `merge_tip` makes."""

ORIGIN = f"{CASE}/origin.git"
"""The bare origin of row 241."""

SOLO = f"{CASE}/solo"
"""The single-commit repository of row 779."""

BRANCH = "m5-integrate"
"""The integration branch."""

MARKED = "<<<<<<< ours\nkept\n=======\ntheirs\n>>>>>>> m5/story-b\n"
"""A file body holding both conflict-marker lines."""

RESOLVED = {"resolved": True, "files": ["a.js"], "summary": "kept both sides"}
"""What a resolver that claims success returns."""

FORBIDDEN_TOKENS = ["reset", "clean", "commit", "push", "prune", "--abort", "update-ref", "branch"]
"""Tokens no recorded git call may hold."""

READ_ONLY = "rev-parse|status|diff"
"""The subcommands a measuring git call may run."""


def no_merge_dict(merged: str, created: bool = False) -> dict:
    """The result of a tip already merged."""
    return {"created": created, "conflict": False, "files": [], "merged": merged, "already_merged": True, "detail": ""}


def S0() -> list[dict]:
    """A repository on `main` holding README.md, a.js and b.js."""
    return [repo(R), commit(R, "a.js", "shared line\n"), commit(R, "b.js", "shared line\n")]


def tip(branch: str, files: dict[str, str], capture_as: str | None = None) -> list[dict]:
    """Cut `branch` from main in a throwaway worktree, commit `files` as `work on <branch>`, remove the worktree."""
    scratch = f"{CASE}/scratch-{branch.replace('/', '-')}"
    actions = [git(R, "worktree", "add", scratch, "-b", branch, "main")]
    for name, body in files.items():
        actions += [write(f"{scratch}/{name}", body), git(scratch, "add", name)]
    actions.append(git(scratch, "commit", "-m", f"work on {branch}"))
    if capture_as is not None:
        actions.append(capture(capture_as, scratch, "rev-parse", "HEAD"))
    actions.append(git(R, "worktree", "remove", scratch))
    return actions


def M(tip_ref: str, runner: dict | None = None, worktree: object = W) -> dict:
    """`merge_tip` of `tip_ref` into the integration branch, from `main`."""
    return call("merge_tip", runner=runner, repo_dir=R, worktree=worktree, integration_branch=BRANCH, base_branch="main", tip=tip_ref)


def LC(runner: dict | None = None) -> list[dict]:
    """Merge story-a cleanly, then story-b onto the same line (a conflict); story-b's sha captured as `tip_b`."""
    return [
        *tip("m5/story-a", {"a.js": "from story a\n"}),
        *tip("m5/story-b", {"a.js": "from story b\n"}, capture_as="tip_b"),
        M("m5/story-a"),
        M("m5/story-b", runner),
    ]


def MC(files: dict[str, str]) -> list[dict]:
    """Merge a story-a tip carrying `files` into a fresh integration worktree."""
    return [*tip("m5/story-a", files), M("m5/story-a")]


def merged_cleanly(index: int) -> list[dict]:
    """The checks `_merged_cleanly` makes on its merge, call `index`."""
    return [equals(ret(index, "conflict"), False), equals(ret(index, "already_merged"), False)]


def left_a_conflict(index: int) -> list[dict]:
    """The check `_leave_a_conflict` makes on its conflicting merge, call `index`."""
    return [equals(ret(index, "conflict"), True)]


BEFORE = capture("main", R, "rev-parse", "refs/heads/main")
"""The base's sha, captured where the pin takes `before`."""


def BASE() -> list[dict]:
    """The pin's `_base_state` unchanged: main's sha, main checked out, a clean checkout, no remote refs."""
    return [
        same_as(obs("repos", R, "branches", "main", 0, "sha"), obs("captured", "main")),
        equals(obs("repos", R, "head"), "main"),
        equals(obs("trees", R, "status"), ""),
        equals(obs("repos", R, "refs"), []),
    ]


def parents(first: str, second: str) -> list[dict]:
    """Capture the integration worktree's HEAD parents as `p1` and `p2`."""
    return [capture(first, W, "rev-parse", "HEAD^1"), capture(second, W, "rev-parse", "HEAD^2")]


def two_parents(subjects: list[str], first: str, second: str) -> list[dict]:
    """The merge commit has exactly the parents `subjects`, whose shas are the captures `first` and `second`."""
    return [
        equals(obs("repos", R, "branches", BRANCH, 0, "parents"), subjects),
        same_as(obs("captured", "p1"), obs("captured", first)),
        same_as(obs("captured", "p2"), obs("captured", second)),
    ]


def NO_FORBIDDEN() -> list[dict]:
    """No recorded git call holds a forbidden token, a forced checkout or a worktree removal."""
    return [
        check(obs("all_git_calls"), "each_lacks", value=FORBIDDEN_TOKENS),
        check(obs("all_git_calls"), "count_containing", value=["checkout", "-f"], count=0),
        check(obs("all_git_calls"), "count_containing", value=["worktree", "remove"], count=0),
    ]


def ROG(count: int, where: str = W) -> list[dict]:
    """The `count` recorded calls all ask `where` a read-only question, and none is forbidden."""
    checks = [check(obs("all_git_calls"), "length", value=count)]
    for index in range(count):
        checks += [
            check(obs("all_git_calls", index), "starts_with", value=["-C", where]),
            check(obs("all_git_calls", index, 2), "matches", value=READ_ONLY),
        ]
    return checks + NO_FORBIDDEN()


def seen(trees: tuple[str, ...] = (W,), base: bool = True, **more: list) -> dict:
    """An `observe` with the base's repository and checkout, `trees`, and `more`."""
    wanted: dict = {"trees": ([R] if base else []) + list(trees), **more}
    if base:
        wanted["repos"] = [R]
    return wanted


def gate(result: object, runner: dict | None = None, worktree: str = W) -> dict:
    """`merge_completed_gate(result, worktree)`."""
    return call("merge_completed_gate", runner=runner, result=result, worktree=worktree)


def measure(worktree: object = W, runner: dict | None = None) -> dict:
    """`measure_merge(worktree)`."""
    return call("measure_merge", runner=runner, worktree=worktree)


BAD_ARGUMENTS = [
    ("empty_tip", {"tip": ""}, "non-empty tip ref"),
    ("blank_tip", {"tip": "   "}, "non-empty tip ref"),
    ("none_tip", {"tip": None}, "non-empty tip ref"),
    ("empty_integration_branch", {"integration_branch": ""}, "integration_branch"),
    ("none_integration_branch", {"integration_branch": None}, "integration_branch"),
    ("blank_base_branch", {"base_branch": "   "}, "base_branch"),
    ("relative_worktree", {"worktree": "relative/wt"}, "absolute path for worktree"),
    ("relative_repo_dir", {"repo_dir": "relative/repo"}, "absolute path for repo_dir"),
]
"""Row 185: id, override, needle."""

MARKER_BODIES = [
    ("both_markers", MARKED, True),
    ("both_markers_crlf", "<<<<<<< ours\r\nkept\r\n>>>>>>> theirs\r\n", True),
    ("markdown_underline_only", "Title\n=======\n\nBody text.\n", False),
    ("opening_only", "<<<<<<< only the opening marker\n", False),
    ("closing_only", ">>>>>>> only the closing marker\n", False),
    ("markers_mid_line", "text <<<<<<< mid-line\ntext >>>>>>> mid-line\n", False),
    ("markers_without_the_space", "<<<<<<<no-space\n>>>>>>>no-space\n", False),
]
"""Row 711: id, body, marked."""

UNUSUAL_NAMES = [("my_notes_md", "my notes.md"), ("cafe_md", "café.md"), ("say_hi_md", 'say "hi".md')]
"""Row 739: id, file name."""

DIRTY_PATHS = [("untracked", "scratch.txt"), ("modified", "b.js")]
"""Row 837: id, path."""

OTHER_FAILURES = [("status_exit_1", "status", 1), ("diff_exit_1", "diff", 1), ("first_parent_probe_exit_128", "HEAD^1", 128)]
"""Row 966: id, token, exit code."""


def bad_argument(name: str, override: dict, needle: str) -> dict:
    """Row 185: `merge_tip` with one bad argument raises before any git call."""
    args = {"repo_dir": "/abs/repo", "worktree": "/abs/wt", "integration_branch": BRANCH, "base_branch": "main", "tip": "m5/story-a"}
    args.update(override)
    return case(
        "integrate",
        f"bad_arguments_raise_before_any_git_invocation_{name}",
        [call("merge_tip", runner=git_runner(inner="empty", record=True), **args)],
        ["raised:ValueError"],
        [contains(err(0, "message"), needle), equals(obs("all_git_calls"), [])],
    )


def marked_body(name: str, body: str, marked: bool) -> dict:
    """Row 711: a touched file is marked only with both marker lines."""
    return case(
        "integrate",
        f"a_touched_file_is_marked_only_with_both_marker_lines_{name}",
        [*S0(), BEFORE, *MC({"notes.md": body}), measure()],
        ["returned", "returned"],
        [
            *merged_cleanly(0),
            equals(ret(1, "marked_files"), ["notes.md"] if marked else []),
            equals(ret(1, "merge_in_progress"), False),
            equals(ret(1, "status"), ""),
            *BASE(),
        ],
        seen(),
    )


def unusual_name(name: str, file_name: str) -> dict:
    """Row 739: a touched file with an unusual name is read by its real name."""
    return case(
        "integrate",
        f"a_touched_file_with_an_unusual_name_is_read_by_its_real_name_{name}",
        [*S0(), BEFORE, *MC({file_name: MARKED}), measure()],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1, "marked_files"), [file_name]), *BASE()],
        seen(),
    )


def dirty_tree(name: str, dirty: str) -> dict:
    """Row 837: the gate fails a finished merge with a dirty tree."""
    return case(
        "integrate",
        f"the_gate_fails_a_finished_merge_with_a_dirty_tree_{name}",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), write(f"{W}/{dirty}", "left behind by the resolver\n"), gate(RESOLVED, REC)],
        ["returned", "returned"],
        [
            *merged_cleanly(0),
            check(ret(1), "keys", value=["detail"]),
            contains(ret(1, "detail"), "not clean"),
            contains(ret(1, "detail"), dirty),
            lacks(ret(1, "detail"), "MERGE_HEAD"),
            *ROG(4),
            *BASE(),
        ],
        seen(),
    )


def other_failure(name: str, token: str, exit_code: int) -> dict:
    """Row 966: any other git failure propagates from the gate."""
    runner = git_runner(answers=(error_answer([token], "forced failure", exit_code),))
    return case(
        "integrate",
        f"any_other_git_failure_propagates_from_the_gate_{name}",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), gate(RESOLVED, runner)],
        ["returned", "raised:GitError"],
        [*merged_cleanly(0), contains(err(1, "attributes", "argv"), token), equals(err(1, "attributes", "exit_code"), exit_code), *BASE()],
        seen(),
    )


INTEGRATE_CASES: list[dict] = [
    *[bad_argument(name, override, needle) for name, override, needle in BAD_ARGUMENTS],
    case(
        "integrate",
        "a_fresh_branch_is_cut_from_the_local_base_when_there_is_no_origin",
        [*S0(), capture("main_sha", R, "rev-parse", "HEAD"), *tip("m5/story-a", {"a.js": "from story a\n"}, "tip"), BEFORE,
         M("m5/story-a"), *parents("p1", "p2")],
        ["returned"],
        [
            equals(ret(0, "created"), True),
            equals(obs("trees", W, "branch"), BRANCH),
            *two_parents(["add b.js", "work on m5/story-a"], "main_sha", "tip"),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_fresh_branch_is_cut_from_origin_base_when_origin_resolves",
        [
            *S0(),
            bare(ORIGIN),
            git(R, "remote", "add", "origin", ORIGIN),
            git(R, "push", "origin", "main"),
            *tip("ahead", {"remote-only.txt": "pushed elsewhere\n"}),
            git(R, "push", "origin", "ahead:main"),
            git(R, "branch", "-D", "ahead"),
            git(R, "fetch", "origin"),
            capture("origin_main", R, "rev-parse", "origin/main"),
            capture("head", R, "rev-parse", "HEAD"),
            *tip("m5/story-a", {"a.js": "from story a\n"}, "tip"),
            BEFORE,
            M("m5/story-a"),
            *parents("p1", "p2"),
        ],
        ["returned"],
        [
            check(obs("captured", "origin_main"), "differs_from", other=obs("captured", "head")),
            equals(ret(0, "created"), True),
            *two_parents(["work on ahead", "work on m5/story-a"], "origin_main", "tip"),
            equals(obs("exists", f"{W}/remote-only.txt"), True),
            same_as(obs("repos", R, "branches", "main", 0, "sha"), obs("captured", "main")),
            equals(obs("repos", R, "head"), "main"),
            equals(obs("trees", R, "status"), ""),
            check(obs("repos", R, "refs"), "has_item", where={"name": "refs/remotes/origin/main"},
                  where_same={"sha": obs("captured", "origin_main")}),
            check(obs("repos", ORIGIN, "branches"), "keys", value=["main"]),
            same_as(obs("repos", ORIGIN, "branches", "main", 0, "sha"), obs("captured", "origin_main")),
        ],
        {"trees": [R, W], "repos": [R, ORIGIN], "exists": [f"{W}/remote-only.txt"]},
    ),
    case(
        "integrate",
        "a_clean_merge_reports_what_was_merged",
        [*S0(), capture("main_sha", R, "rev-parse", "HEAD"), *tip("m5/story-a", {"a.js": "from story a\n"}, "tip"), BEFORE,
         M("m5/story-a"), *parents("p1", "p2")],
        ["returned"],
        [
            equals(ret(0), {"created": True, "conflict": False, "files": [], "merged": "m5/story-a", "already_merged": False,
                            "detail": ""}),
            *two_parents(["add b.js", "work on m5/story-a"], "main_sha", "tip"),
            equals(obs("files", f"{W}/a.js"), "from story a\n"),
            equals(obs("trees", W, "merge_head"), None),
            *BASE(),
        ],
        seen(files=[f"{W}/a.js"]),
    ),
    case(
        "integrate",
        "an_existing_branch_and_worktree_are_reused",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"b.js": "from story b\n"}, "tip_b"),
            BEFORE,
            M("m5/story-a"),
            capture("prior", W, "rev-parse", "HEAD"),
            M("m5/story-b", REC),
            *parents("p1", "p2"),
        ],
        ["returned", "returned"],
        [
            equals(ret(1, "created"), False),
            equals(ret(1, "merged"), "m5/story-b"),
            check(obs("all_git_calls"), "count_containing", value=["worktree", "add"], count=0),
            *two_parents(["Merge branch 'm5/story-a' into m5-integrate", "work on m5/story-b"], "prior", "tip_b"),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_removed_worktree_is_re_added_on_the_existing_branch_without_b",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"b.js": "from story b\n"}, "tip_b"),
            BEFORE,
            M("m5/story-a"),
            capture("prior", W, "rev-parse", "HEAD"),
            git(R, "worktree", "remove", W),
            M("m5/story-b", REC),
            *parents("p1", "p2"),
        ],
        ["returned", "returned"],
        [
            check(obs("all_git_calls"), "count_containing", value=["worktree", "add"], count=1),
            contains(obs("all_git_calls"), ["-C", R, "worktree", "add", W, BRANCH]),
            equals(ret(1, "created"), True),
            equals(ret(1, "merged"), "m5/story-b"),
            *two_parents(["Merge branch 'm5/story-a' into m5-integrate", "work on m5/story-b"], "prior", "tip_b"),
            equals(obs("files", f"{W}/a.js"), "from story a\n"),
            *BASE(),
        ],
        seen(files=[f"{W}/a.js"]),
    ),
    case(
        "integrate",
        "a_tip_given_as_a_commit_sha_is_merged_and_reported_as_given",
        [*S0(), capture("main_sha", R, "rev-parse", "HEAD"), *tip("m5/story-a", {"a.js": "from story a\n"}, "tip"), BEFORE,
         M("<captured:tip>"), *parents("p1", "p2")],
        ["returned"],
        [
            same_as(ret(0, "merged"), obs("captured", "tip")),
            equals(ret(0, "conflict"), False),
            *two_parents(["add b.js", "work on m5/story-a"], "main_sha", "tip"),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "an_already_merged_tip_is_a_stable_no_op",
        [*S0(), *tip("m5/story-a", {"a.js": "from story a\n"}), BEFORE, M("m5/story-a"), capture("head", W, "rev-parse", "HEAD"),
         M("m5/story-a"), M("m5/story-a")],
        ["returned"] * 3,
        [
            equals(ret(0, "already_merged"), False),
            equals(ret(1), no_merge_dict("m5/story-a")),
            equals(ret(2), no_merge_dict("m5/story-a")),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "an_already_merged_tip_never_reaches_git_merge",
        [*S0(), *tip("m5/story-a", {"a.js": "from story a\n"}), BEFORE, M("m5/story-a"), M("m5/story-a", REC)],
        ["returned", "returned"],
        [
            check(obs("all_git_calls"), "count_containing", value=["--is-ancestor"], count=1),
            check(obs("all_git_calls"), "count_containing", value=["merge"], count=0),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "git_saying_already_up_to_date_is_also_the_no_op",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            BEFORE,
            M("m5/story-a"),
            capture("head", W, "rev-parse", "HEAD"),
            M("m5/story-a", git_runner(answers=(error_answer(["--is-ancestor"], "forced: the ancestry probe answers no", 1),))),
        ],
        ["returned", "returned"],
        [
            equals(ret(1, "already_merged"), True),
            equals(ret(1, "merged"), "m5/story-a"),
            equals(ret(1, "conflict"), False),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_conflict_is_reported_and_left_in_progress",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"a.js": "from story b\n"}, "tip_b"),
            BEFORE,
            M("m5/story-a"),
            capture("head", W, "rev-parse", "HEAD"),
            M("m5/story-b", REC),
            capture("merge_head", W, "rev-parse", "MERGE_HEAD"),
        ],
        ["returned", "returned"],
        [
            equals(ret(1, "conflict"), True),
            equals(ret(1, "files"), ["a.js"]),
            equals(ret(1, "merged"), None),
            equals(ret(1, "already_merged"), False),
            equals(ret(1, "created"), False),
            check(ret(1, "detail"), "matches", value=r"(?s).*\S.*"),
            lacks(ret(1, "detail"), "\n"),
            same_as(obs("captured", "merge_head"), obs("captured", "tip_b")),
            contains(obs("files", f"{W}/a.js"), "<<<<<<<"),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            check(obs("all_git_calls"), "count_containing", value=["--abort"], count=0),
            *BASE(),
        ],
        seen(files=[f"{W}/a.js"]),
    ),
    case(
        "integrate",
        "a_conflict_across_several_files_lists_them_all",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "a from a\n", "b.js": "b from a\n"}),
            *tip("m5/story-b", {"a.js": "a from b\n", "b.js": "b from b\n"}),
            BEFORE,
            M("m5/story-a"),
            M("m5/story-b"),
        ],
        ["returned", "returned"],
        [equals(ret(1, "conflict"), True), equals(ret(1, "files"), ["a.js", "b.js"]), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_bad_tip_ref_raises_rather_than_reporting_a_conflict",
        [*S0(), BEFORE, M("m5/no-such-story")],
        ["raised:GitError"],
        [
            check(err(0, "attributes", "exit_code"), "differs", value=None),
            check(err(0, "attributes", "exit_code"), "differs", value=0),
            check(err(0, "attributes", "exit_code"), "differs", value=1),
            equals(obs("trees", W, "merge_head"), None),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "local_edits_the_merge_would_overwrite_raise_and_survive",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-c", {"b.js": "from story c\n"}),
            BEFORE,
            M("m5/story-a"),
            capture("head", W, "rev-parse", "HEAD"),
            write(f"{W}/b.js", "uncommitted edit\n"),
            M("m5/story-c"),
        ],
        ["returned", "raised:GitError"],
        [
            contains(err(1, "attributes", "argv"), "merge"),
            equals(obs("files", f"{W}/b.js"), "uncommitted edit\n"),
            equals(obs("trees", W, "merge_head"), None),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            *BASE(),
        ],
        seen(files=[f"{W}/b.js"]),
    ),
    case(
        "integrate",
        "a_merge_left_in_progress_refuses_the_next_call",
        [
            *S0(),
            *tip("m5/story-c", {"c.txt": "from story c\n"}),
            BEFORE,
            *LC(),
            capture("head", W, "rev-parse", "HEAD"),
            capture("status", W, "status", "--porcelain", raw=True),
            capture("marked", W, "hash-object", "a.js"),
            M("m5/story-c"),
            M("m5/story-b"),
            capture("merge_head", W, "rev-parse", "MERGE_HEAD"),
            capture("status_after", W, "status", "--porcelain", raw=True),
            capture("marked_after", W, "hash-object", "a.js"),
        ],
        ["returned", "returned", "raised:MergeInProgressError", "raised:MergeInProgressError"],
        [
            *left_a_conflict(1),
            *[
                item
                for index in (2, 3)
                for item in (
                    contains(err(index, "message"), "never resolved"),
                    contains(err(index, "message"), "already in progress"),
                    contains(err(index, "message"), W),
                    equals(err(index, "attributes", "worktree"), W),
                )
            ],
            same_as(obs("captured", "merge_head"), obs("captured", "tip_b")),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            same_as(obs("captured", "status_after"), obs("captured", "status")),
            same_as(obs("captured", "marked_after"), obs("captured", "marked")),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_differently_spelled_worktree_path_is_still_refused_mid_merge",
        [*S0(), BEFORE, *LC(), M("m5/story-b", worktree=f"{W}/./"), capture("merge_head", W, "rev-parse", "MERGE_HEAD")],
        ["returned", "returned", "raised:MergeInProgressError"],
        [*left_a_conflict(1), same_as(obs("captured", "merge_head"), obs("captured", "tip_b")), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_merge_head_probe_that_fails_otherwise_is_re_raised",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"b.js": "from story b\n"}),
            BEFORE,
            M("m5/story-a"),
            capture("head", W, "rev-parse", "HEAD"),
            M("m5/story-b", git_runner(answers=(error_answer(["MERGE_HEAD"], "forced: the probe itself broke", 128),))),
        ],
        ["returned", "raised:GitError"],
        [contains(err(1, "attributes", "argv"), "MERGE_HEAD"), same_as(obs("trees", W, "sha"), obs("captured", "head")), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_worktree_not_yet_registered_skips_the_probe",
        [*S0(), *tip("m5/story-a", {"a.js": "from story a\n"}), BEFORE, M("m5/story-a", REC)],
        ["returned"],
        [equals(ret(0, "created"), True), check(obs("all_git_calls"), "count_containing", value=["MERGE_HEAD"], count=0), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_conflict_a_human_resolved_and_committed_is_merged_on_relaunch",
        [
            *S0(),
            BEFORE,
            *LC(),
            write(f"{W}/a.js", "resolved by a human\n"),
            git(W, "add", "a.js"),
            git(W, "commit", "--no-edit"),
            capture("head", W, "rev-parse", "HEAD"),
            M("m5/story-a"),
            M("m5/story-b"),
        ],
        ["returned"] * 4,
        [
            *left_a_conflict(1),
            equals(ret(2), no_merge_dict("m5/story-a")),
            equals(ret(3), no_merge_dict("m5/story-b")),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            equals(obs("trees", W, "merge_head"), None),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "no_forbidden_git_operation_runs_on_any_path",
        [
            *S0(),
            *tip("m5/story-a", {"a.js": "from story a\n"}),
            *tip("m5/story-b", {"a.js": "from story b\n"}),
            *tip("m5/story-c", {"c.txt": "from story c\n"}),
            BEFORE,
            M("m5/story-a", REC),
            M("m5/story-a", REC),
            M("m5/story-b", REC),
            M("m5/story-c", REC),
        ],
        ["returned", "returned", "returned", "raised:MergeInProgressError"],
        [
            equals(ret(0, "created"), True),
            equals(ret(1, "already_merged"), True),
            equals(ret(2, "conflict"), True),
            *NO_FORBIDDEN(),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "measure_merge_reports_a_merge_left_in_progress",
        [*S0(), BEFORE, *LC(), measure(runner=REC)],
        ["returned", "returned", "returned"],
        [
            *left_a_conflict(1),
            check(ret(2), "keys", value=["marked_files", "merge_in_progress", "status"]),
            equals(ret(2, "merge_in_progress"), True),
            same_as(ret(2, "status"), obs("trees", W, "status")),
            equals(ret(2, "marked_files"), ["a.js"]),
            contains(ret(2, "status"), "a.js"),
            *ROG(4),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "measure_merge_reports_a_finished_merge",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), measure(path(W), REC)],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), {"merge_in_progress": False, "status": "", "marked_files": []}), *ROG(4), *BASE()],
        seen(),
    ),
    *[marked_body(name, body, marked) for name, body, marked in MARKER_BODIES],
    case(
        "integrate",
        "markers_in_a_file_the_merge_did_not_touch_are_ignored",
        [*S0(), commit(R, "legacy.md", MARKED), BEFORE, *MC({"a.js": "from story a\n"}), measure()],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(obs("files", f"{W}/legacy.md"), MARKED), equals(ret(1, "marked_files"), []), *BASE()],
        seen(files=[f"{W}/legacy.md"]),
    ),
    *[unusual_name(name, file_name) for name, file_name in UNUSUAL_NAMES],
    case(
        "integrate",
        "a_touched_binary_file_is_scanned_as_bytes",
        [
            *S0(),
            BEFORE,
            *MC({"a.js": "from story a\n"}),
            write_bytes(f"{W}/blob.bin", b"<<<<<<< \xff\xfe\n\x00\x80\n>>>>>>> \xfe\n".hex().upper()),
            git(W, "add", "blob.bin"),
            git(W, "commit", "-m", "add a binary"),
            measure(),
        ],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), {"merge_in_progress": False, "status": "", "marked_files": ["blob.bin"]}), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_touched_file_that_was_deleted_is_skipped",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), git(W, "rm", "-q", "b.js"), git(W, "commit", "-m", "drop b.js"), measure()],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), {"merge_in_progress": False, "status": "", "marked_files": []}), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_head_with_no_parent_has_nothing_touched",
        [
            mkdir(SOLO),
            git(SOLO, "init", "-q", "-b", "main"),
            git(SOLO, "config", "user.email", "tests@example.com"),
            git(SOLO, "config", "user.name", "agent-manager tests"),
            git(SOLO, "config", "commit.gpgsign", "false"),
            commit(SOLO, "notes.md", MARKED),
            measure(SOLO),
        ],
        ["returned"],
        [equals(ret(0), {"merge_in_progress": False, "status": "", "marked_files": []})],
    ),
    case(
        "integrate",
        "the_gate_passes_a_finished_merge",
        [*S0(), BEFORE, *MC({"a.js": "from story a\n"}), gate(RESOLVED, REC)],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), None), *ROG(4), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "the_gate_fails_a_merge_still_in_progress",
        [
            *S0(),
            BEFORE,
            *LC(),
            capture("head", W, "rev-parse", "HEAD"),
            gate(None, REC),
            capture("merge_head", W, "rev-parse", "MERGE_HEAD"),
        ],
        ["returned", "returned", "returned"],
        [
            *left_a_conflict(1),
            check(ret(2), "keys", value=["detail"]),
            contains(ret(2, "detail"), "MERGE_HEAD"),
            contains(ret(2, "detail"), "commit"),
            contains(ret(2, "detail"), "a.js"),
            same_as(obs("captured", "merge_head"), obs("captured", "tip_b")),
            same_as(obs("trees", W, "sha"), obs("captured", "head")),
            *ROG(4),
            *BASE(),
        ],
        seen(),
    ),
    *[dirty_tree(name, dirty) for name, dirty in DIRTY_PATHS],
    case(
        "integrate",
        "the_gate_fails_a_committed_resolution_that_kept_the_markers",
        [*S0(), BEFORE, *LC(), git(W, "add", "a.js"), git(W, "commit", "--no-edit"), gate(RESOLVED, REC)],
        ["returned", "returned", "returned"],
        [
            *left_a_conflict(1),
            contains(obs("files", f"{W}/a.js"), "<<<<<<< "),
            check(ret(2), "keys", value=["detail"]),
            contains(ret(2, "detail"), "Conflict markers remain in: a.js"),
            lacks(ret(2, "detail"), "MERGE_HEAD"),
            lacks(ret(2, "detail"), "not clean"),
            *ROG(4),
            *BASE(),
        ],
        seen(files=[f"{W}/a.js"]),
    ),
    case(
        "integrate",
        "the_gate_passes_a_touched_file_with_only_an_underline",
        [*S0(), BEFORE, *MC({"README.md": "Title\n=======\n\nBody.\n"}), gate(RESOLVED, REC)],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), None), *ROG(4), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "a_resolver_claiming_resolved_does_not_pass_an_unfinished_merge",
        [*S0(), BEFORE, *LC(), gate(RESOLVED, REC), gate({"resolved": False})],
        ["returned"] * 4,
        [
            *left_a_conflict(1),
            check(ret(2), "differs", value=None),
            contains(ret(2, "detail"), "MERGE_HEAD"),
            same_as(ret(2), ret(3)),
            *ROG(4),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "the_gate_ignores_markers_in_a_file_the_merge_did_not_touch",
        [*S0(), commit(R, "legacy.md", MARKED), BEFORE, *MC({"a.js": "from story a\n"}), gate(RESOLVED, REC)],
        ["returned", "returned"],
        [*merged_cleanly(0), equals(ret(1), None), *ROG(4), *BASE()],
        seen(),
    ),
    case(
        "integrate",
        "the_gate_names_every_failure_in_order",
        [*S0(), BEFORE, *LC(), write(f"{W}/scratch.txt", "left behind\n"), gate(RESOLVED)],
        ["returned"] * 3,
        [
            *left_a_conflict(1),
            check(ret(2, "detail"), "starts_with", value="The merge is not complete: "),
            check(ret(2, "detail"), "in_order",
                  value=["MERGE_HEAD", "Conflict markers remain in: a.js", "The working tree is not clean: "]),
            check(ret(2, "detail"), "in_order", value=["The working tree is not clean: ", "?? scratch.txt"]),
            check(ret(2, "detail"), "in_order", value=["The working tree is not clean: ", "a.js"]),
            lacks(ret(2, "detail"), "\n"),
            *BASE(),
        ],
        seen(),
    ),
    case(
        "integrate",
        "a_merge_head_probe_failing_otherwise_propagates_from_the_gate",
        [
            *S0(),
            BEFORE,
            *MC({"a.js": "from story a\n"}),
            gate(RESOLVED, git_runner(answers=(error_answer(["MERGE_HEAD"], "forced: the probe itself broke", 128),))),
        ],
        ["returned", "raised:GitError"],
        [*merged_cleanly(0), equals(err(1, "attributes", "exit_code"), 128), contains(err(1, "attributes", "argv"), "MERGE_HEAD"), *BASE()],
        seen(),
    ),
    *[other_failure(name, token, exit_code) for name, token, exit_code in OTHER_FAILURES],
    case(
        "integrate",
        "the_gate_raises_for_a_worktree_that_is_not_a_repository",
        [gate(RESOLVED, worktree=f"{CASE}/not-a-repo")],
        ["raised:GitError"],
        [
            check(err(0, "attributes", "exit_code"), "differs", value=None),
            check(err(0, "attributes", "exit_code"), "differs", value=0),
            check(err(0, "attributes", "exit_code"), "differs", value=1),
        ],
    ),
]
"""Every integrate case, in the order of `test_integrate.py`."""
