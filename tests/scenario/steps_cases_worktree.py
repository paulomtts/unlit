"""The worktree group of the steps seam: one case per test of `am`'s `tests/steps/test_worktree.py` it can carry."""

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
    git,
    git_runner,
    holding,
    joined,
    mkdir,
    obs,
    remove,
    repo,
    ret,
    same_as,
    stdout_answer,
    threads,
    write,
)

R = f"{CASE}/repo"
"""The case's repository."""

W = f"{CASE}/wt"
"""The case's worktree."""

PRIOR = "work from before the rm -rf\n"
"""The text `RMRF` commits in `prior.txt`."""

KILLED = "work from a killed run\n"
"""The text a staging worktree commits in `prior.txt`."""


def E(**changes: object) -> dict:
    """`ensure(branch="m1/task-9", base="main", worktree=W, repo_dir=R)` with the named arguments (and `runner`) changed."""
    args: dict = {"branch": "m1/task-9", "base": "main", "worktree": W, "repo_dir": R}
    runner = changes.pop("runner", None)
    args.update(changes)
    return call("ensure", runner=runner, **args)


def lane(branch: str, worktree: str, runner: dict | None = None, repo_dir: str = R) -> dict:
    """`ensure` of `branch` at `worktree` from `main` in `repo_dir`."""
    return E(branch=branch, worktree=worktree, repo_dir=repo_dir, runner=runner)


def RMRF(branch: str) -> list[dict]:
    """`ensure` `branch` at W, commit `prior.txt` on it, capture its HEAD as `prior`, then delete W."""
    return [E(branch=branch), commit(W, "prior.txt", PRIOR), capture("prior", W, "rev-parse", "HEAD"), remove(W)]


def staged(branch: str) -> list[dict]:
    """A staging worktree cutting `branch`, a commit of `prior.txt` on it (HEAD captured as `prior`), then the worktree removed."""
    staging = f"{CASE}/staging-wt"
    return [
        git(R, "worktree", "add", staging, "-b", branch),
        commit(staging, "prior.txt", KILLED),
        capture("prior", staging, "rev-parse", "HEAD"),
        git(R, "worktree", "remove", staging),
    ]


FORBIDDEN = [
    check(obs("all_git_calls"), "each_lacks", value=["reset", "clean", "commit", "push", "prune"]),
    check(obs("all_git_calls"), "count_containing", value=["checkout", "-f"], count=0),
    check(obs("all_git_calls"), "count_containing", value=["worktree", "remove"], count=0),
]
"""No recorded git call resets, cleans, commits, pushes, prunes, force-checks-out or removes a worktree."""

NO_FORCE = check(obs("all_git_calls"), "each_lacks", value=["-f", "--force"])
"""No recorded git call carries `-f` or `--force`."""

ADD = ["worktree", "add"]
"""The tokens of a `worktree add` argv."""

LOCK_FREE = {"locks_free": [{"lock": "git", "path": R}]}
"""The observation of R's git lock."""


def lock_free() -> dict:
    """R's git lock is free."""
    return equals(obs("locks_free", f"git {R}"), True)


def added(at: list, argv: list[str]) -> list[dict]:
    """The calls at `at` hold exactly one `worktree add`, equal to `argv`."""
    return [check(at, "count_containing", value=ADD, count=1), contains(at, argv)]


def not_prunable(count: int) -> list[dict]:
    """R has `count` registered worktrees, none prunable."""
    return [check(obs("worktrees", R), "length", value=count)] + [equals(obs("worktrees", R, i, "prunable"), False) for i in range(count)]


def outcome(branch_existed: bool, worktree_existed: bool, created: bool, commit_count: int, worktree: str = W,
            branch: str = "m1/task-9") -> dict:
    """The dict `ensure` returns."""
    return {"branch": branch, "worktree": worktree, "branch_existed": branch_existed, "worktree_existed": worktree_existed,
            "created": created, "commit_count": commit_count}


BAD_ARGUMENTS = [
    ("empty_branch", {"branch": ""}, "branch"),
    ("blank_branch", {"branch": "   "}, "branch"),
    ("empty_base", {"base": ""}, "base"),
    ("blank_base", {"base": "   "}, "base"),
    ("relative_worktree", {"worktree": "relative/wt"}, "worktree"),
    ("empty_worktree", {"worktree": ""}, "worktree"),
    ("relative_repo_dir", {"repo_dir": "relative/repo"}, "repo_dir"),
    ("empty_repo_dir", {"repo_dir": ""}, "repo_dir"),
    ("none_branch", {"branch": None}, "branch"),
    ("none_base", {"base": None}, "base"),
    ("none_worktree", {"worktree": None}, "worktree"),
    ("non_path_repo_dir", {"repo_dir": 42}, "repo_dir"),
]
"""The pin's parametrize rows of bad `ensure` arguments: id, override, the field the error names."""


def bad_arguments(name: str, override: dict, field: str) -> dict:
    """The case of one bad-arguments row."""
    args = {"branch": "m1/task-9", "base": "main", "worktree": "/abs/wt", "repo_dir": "/abs/repo", **override}
    return case(
        "worktree", f"bad_arguments_{name}",
        [call("ensure", runner=git_runner(inner="empty", record=True), **args)],
        ["raised:ValueError"],
        [contains(err(0, "message"), field), check(obs("git_calls", "0"), "length", value=0)],
    )


PORCELAIN = joined(
    "worktree /abs/repo\nHEAD ", "1" * 20, "1" * 20, "\nbranch refs/heads/main\n\n",
    "worktree /abs/wt\nHEAD ", "2" * 20, "2" * 20, "\nbranch refs/heads/m1/task-9\n",
)
"""The pin's `git worktree list --porcelain` text, its 40-digit HEADs split so no mask rewrites them."""

LANES = range(8)
"""The eight parallel lanes."""

OVERLAP = git_runner(overlap={"when": ADD, "seconds": 0.05, "name": "add"})
"""The real runner, measuring how many `worktree add`s run at once."""


def after_reads(record: bool = False) -> dict:
    """The real runner, both threads meeting after their first `--verify` read."""
    return git_runner(record=record, barrier={"when": ["--verify"], "name": "after_reads", "parties": 2})


WORKTREE_CASES: list[dict] = [
    case("worktree", "worktree_paths_takes_only_the_worktree_lines", [call("worktree_paths", porcelain=PORCELAIN)],
         ["returned"], [equals(ret(0), ["/abs/repo", "/abs/wt"])]),
    case("worktree", "worktree_paths_of_empty_output_is_empty", [call("worktree_paths", porcelain="")],
         ["returned"], [equals(ret(0), [])]),
    case("worktree", "branch_exists_matches_a_whole_line_never_a_prefix",
         [call("branch_exists", ref_list="main\nm1/task-9\n", branch="m1/task-9"),
          call("branch_exists", ref_list="main\nm1/task-9\n", branch="m1/task-")],
         ["returned", "returned"], [equals(ret(0), True), equals(ret(1), False)]),
    case("worktree", "branch_exists_ignores_blank_and_padded_lines",
         [call("branch_exists", ref_list="main\n\n  m1/task-9  \n", branch="m1/task-9"),
          call("branch_exists", ref_list="main\n\n\n", branch="")],
         ["returned", "returned"], [equals(ret(0), True), equals(ret(1), False)]),
    case("worktree", "run_git_returns_stdout", [repo(R), call("run_git", argv=["-C", R, "rev-parse", "--abbrev-ref", "HEAD"])],
         ["returned"], [equals(ret(0), "main\n")]),
    case("worktree", "run_git_raises_git_error_carrying_argv_and_exit_code",
         [call("run_git", argv=["-C", CASE, "rev-parse", "--verify", "origin/nope"])],
         ["raised:GitError"],
         [equals(err(0, "attributes", "argv"), ["-C", CASE, "rev-parse", "--verify", "origin/nope"]),
          check(err(0, "attributes", "exit_code"), "differs", value=0), check(err(0, "attributes", "exit_code"), "differs", value=None)]),
    case("worktree", "a_missing_git_executable_becomes_a_git_error",
         [mkdir(f"{CASE}/no-git"), call("run_git", call_env={"PATH": f"{CASE}/no-git"}, argv=["-C", CASE, "rev-parse", "HEAD"])],
         ["raised:GitError"],
         [equals(err(0, "attributes", "argv"), ["-C", CASE, "rev-parse", "HEAD"]), equals(err(0, "attributes", "exit_code"), None),
          contains(err(0, "message"), "could not run git")]),
    *[bad_arguments(*row) for row in BAD_ARGUMENTS],
    case("worktree", "a_fresh_branch_and_missing_worktree_is_created", [repo(R), E()], ["returned"],
         [equals(obs("exists", W), True), equals(ret(0), outcome(False, False, True, 0)), equals(obs("trees", W, "branch"), "m1/task-9")],
         observe={"trees": [W], "exists": [W]}),
    case("worktree", "a_directory_that_is_not_a_registered_worktree_propagates_gits_failure",
         [repo(R), write(f"{W}/stray.txt", "not a worktree\n"), E()], ["raised:GitError"],
         [contains(err(0, "attributes", "argv"), "worktree"), contains(err(0, "attributes", "argv"), "add")]),
    case("worktree", "an_exact_branch_match_is_required_before_checking_out",
         [repo(R), git(R, "branch", "m1/task-9"), E(branch="m1/task-")], ["returned"],
         [equals(ret(0, "branch_existed"), False), equals(ret(0, "created"), True), equals(obs("trees", W, "branch"), "m1/task-")],
         observe={"trees": [W]}),
    case("worktree", "a_second_identical_call_is_a_no_op", [repo(R), E(), capture("before", W, "rev-parse", "HEAD"), E()],
         ["returned", "returned"],
         [equals(ret(1, "branch_existed"), True), equals(ret(1, "worktree_existed"), True), equals(ret(1, "created"), False),
          same_as(obs("trees", W, "sha"), obs("captured", "before"))],
         observe={"trees": [W]}),
    case("worktree", "an_existing_worktree_add_is_never_attempted_a_second_time", [repo(R), E(), E(runner=REC)],
         ["returned", "returned"], [check(obs("git_calls", "1"), "each_lacks", value=["add"])]),
    case("worktree", "uncommitted_local_changes_survive_untouched",
         [repo(R), E(), write(f"{W}/README.md", "edited by a killed run\n"), write(f"{W}/scratch.txt", "untracked work in progress\n"),
          capture("status", W, "status", "--porcelain", "--untracked-files=all", raw=True), E()],
         ["returned", "returned"],
         [equals(obs("files", f"{W}/README.md"), "edited by a killed run\n"),
          equals(obs("files", f"{W}/scratch.txt"), "untracked work in progress\n"),
          same_as(obs("trees", W, "status"), obs("captured", "status"))],
         observe={"trees": [W], "files": [f"{W}/README.md", f"{W}/scratch.txt"]}),
    case("worktree", "a_non_normalized_worktree_path_still_counts_as_existing", [repo(R), E(), E(worktree=f"{W}/./")],
         ["returned", "returned"], [equals(ret(1, "worktree_existed"), True), equals(ret(1, "created"), False)]),
    case("worktree", "a_sibling_worktree_at_another_path_does_not_count_as_this_one",
         [repo(R), git(R, "worktree", "add", f"{CASE}/sibling-wt", "-b", "m1/task-8"), E()], ["returned"],
         [equals(ret(0, "worktree_existed"), False), equals(ret(0, "created"), True), equals(obs("exists", f"{CASE}/sibling-wt"), True)],
         observe={"exists": [f"{CASE}/sibling-wt"]}),
    case("worktree", "an_existing_branchs_commits_survive_the_checkout_path", [repo(R), *staged("m1/task-9"), E()], ["returned"],
         [equals(ret(0, "branch_existed"), True), equals(ret(0, "created"), True), equals(ret(0, "commit_count"), 1),
          same_as(obs("trees", W, "sha"), obs("captured", "prior")), equals(obs("files", f"{W}/prior.txt"), KILLED)],
         observe={"trees": [W], "files": [f"{W}/prior.txt"]}),
    case("worktree", "commit_count_counts_only_the_commits_on_top_of_the_base",
         [repo(R), E(), commit(W, "one.txt", "1\n"), commit(W, "two.txt", "2\n"), E()], ["returned", "returned"],
         [equals(ret(1, "worktree_existed"), True), equals(ret(1, "created"), False), equals(ret(1, "commit_count"), 2)]),
    case("worktree", "an_unparseable_commit_count_is_zero_rather_than_a_crash",
         [repo(R), E(runner=git_runner(answers=(stdout_answer(["rev-list"], "\n"),)))], ["returned"],
         [equals(ret(0, "commit_count"), 0), equals(ret(0, "created"), True)]),
    case("worktree", "a_non_numeric_commit_count_is_zero_rather_than_a_crash",
         [repo(R), E(runner=git_runner(answers=(stdout_answer(["rev-list"], "fatal: bad revision\n"),)))], ["returned"],
         [equals(ret(0, "commit_count"), 0)]),
    case("worktree", "a_base_with_no_origin_falls_back_to_the_local_ref", [repo(R), capture("local", R, "rev-parse", "HEAD"), E()],
         ["returned"], [equals(ret(0, "created"), True), same_as(obs("trees", W, "sha"), obs("captured", "local"))],
         observe={"trees": [W]}),
    case("worktree", "origin_is_preferred_over_the_local_ref_when_it_resolves",
         [repo(R), bare(f"{CASE}/origin.git"), git(R, "remote", "add", "origin", f"{CASE}/origin.git"), git(R, "push", "origin", "main"),
          git(R, "fetch", "origin"), capture("origin", R, "rev-parse", "origin/main"), commit(R, "local-only.txt", "not pushed\n"),
          capture("local", R, "rev-parse", "HEAD"), E()],
         ["returned"],
         [check(obs("captured", "local"), "differs_from", other=obs("captured", "origin")), equals(ret(0, "created"), True),
          same_as(obs("trees", W, "sha"), obs("captured", "origin")), equals(obs("files", f"{W}/local-only.txt"), None)],
         observe={"trees": [W], "files": [f"{W}/local-only.txt"]}),
    case("worktree", "the_origin_probe_is_recorded_and_its_failure_is_not_an_error", [repo(R), E(runner=REC)], ["returned"],
         [check(obs("git_calls", "0", 2), "ends_with", value=["rev-parse", "--verify", "--quiet", "origin/main"]),
          equals(ret(0, "created"), True)]),
    case("worktree", "no_forbidden_git_operation_runs_on_any_path",
         [repo(R), *staged("m1/task-8"), lane("m1/task-9", f"{CASE}/wt-9", REC), lane("m1/task-8", f"{CASE}/wt-8", REC),
          lane("m1/task-8", f"{CASE}/wt-8", REC)],
         ["returned"] * 3,
         [equals(ret(0, "created"), True), equals(ret(1, "branch_existed"), True), equals(ret(2, "created"), False), *FORBIDDEN,
          equals(obs("files", f"{CASE}/wt-8/prior.txt"), KILLED), check(obs("all_git_calls"), "count_containing", value=ADD, count=2),
          NO_FORCE],
         observe={"files": [f"{CASE}/wt-8/prior.txt"]}),
    case("worktree", "eight_distinct_lanes_in_parallel_all_succeed",
         [repo(R), threads(*[[lane(f"m4/lane-{i}", f"{CASE}/wt-{i}", OVERLAP)] for i in LANES]), capture("main", R, "rev-parse", "main")],
         ["returned"] * 8,
         [*[equals(ret(i, "created"), True) for i in LANES], equals(obs("overlap_peak", "add"), 1),
          check(obs("worktrees", R), "length", value=9), equals(obs("find", f"{R}/.git **/*.lock"), []),
          *[equals(obs("trees", f"{CASE}/wt-{i}", "branch"), f"m4/lane-{i}") for i in LANES],
          *[same_as(obs("trees", f"{CASE}/wt-{i}", "sha"), obs("captured", "main")) for i in LANES]],
         observe={"worktrees": [R], "find": [{"root": f"{R}/.git", "pattern": "**/*.lock"}], "trees": [f"{CASE}/wt-{i}" for i in LANES]}),
    case("worktree", "two_threads_ensuring_the_same_worktree_both_succeed",
         [repo(R), threads(*[[lane("m4/same", W, after_reads())] for _ in range(2)], order="sorted")],
         ["returned"] * 2,
         [equals(ret(0, "created"), False), equals(ret(1, "created"), True), equals(ret(0, "worktree_existed"), True),
          check(obs("worktrees", R), "length", value=2), check(obs("worktrees", R), "has_item", where={"path": R}),
          check(obs("worktrees", R), "has_item", where={"path": W}), equals(obs("trees", W, "branch"), "m4/same")],
         observe={"worktrees": [R], "trees": [W]}),
    case("worktree", "a_failed_add_releases_the_repository_lock",
         [repo(R), write(f"{CASE}/stray/stray.txt", "not a worktree\n"), lane("m4/stray", f"{CASE}/stray"),
          lane("m4/after", f"{CASE}/wt-after")],
         ["raised:GitError", "returned"], [lock_free(), equals(ret(1, "created"), True)], observe=LOCK_FREE),
    case("worktree", "a_same_branch_at_a_different_path_surfaces_gits_error_and_frees_the_lock",
         [repo(R), lane("m4/shared", f"{CASE}/wt-one"), lane("m4/shared", f"{CASE}/wt-two")],
         ["returned", "raised:GitError"], [contains(err(1, "attributes", "argv"), "add"), lock_free()], observe=LOCK_FREE),
    case("worktree", "a_different_repository_is_never_blocked_by_this_ones_lock",
         [repo(R), repo(f"{CASE}/other-repo"), holding("git", R, [lane("m4/other", f"{CASE}/wt-other", repo_dir=f"{CASE}/other-repo")])],
         ["returned"], [equals(obs("finished", 0), True), equals(ret(0, "created"), True)]),
    case("worktree", "an_existing_worktree_takes_no_lock",
         [repo(R), lane("m4/resume", f"{CASE}/wt-resume"), holding("git", R, [lane("m4/resume", f"{CASE}/wt-resume")])],
         ["returned", "returned"], [equals(obs("finished", 0), True), equals(ret(1, "created"), False)]),
    case("worktree", "a_cleanly_removed_worktree_and_branch_take_the_plain_add",
         [repo(R), E(), git(R, "worktree", "remove", W), git(R, "branch", "-D", "m1/task-9"), E(runner=REC)],
         ["returned", "returned"],
         [equals(ret(1, "branch_existed"), False), equals(ret(1, "worktree_existed"), False), equals(ret(1, "created"), True),
          *added(obs("all_git_calls"), ["-C", R, "worktree", "add", W, "-b", "m1/task-9", "main"]), NO_FORCE,
          equals(obs("exists", W), True)],
         observe={"exists": [W]}),
    case("worktree", "an_rm_rf_worktree_whose_branch_survives_is_re_added_with_its_commits",
         [repo(R), *RMRF("m1/task-9"), E(runner=REC), E(runner=REC)],
         ["returned"] * 3,
         [equals(ret(1), outcome(True, False, True, 1)), equals(obs("exists", W), True),
          same_as(obs("trees", W, "sha"), obs("captured", "prior")),
          check(obs("repos", R, "branches", "m1/task-9"), "has_item", where={"message": "add prior.txt"}),
          equals(obs("files", f"{W}/prior.txt"), PRIOR),
          *added(obs("git_calls", "1"), ["-C", R, "worktree", "add", "-f", W, "m1/task-9"]), *not_prunable(2), *FORBIDDEN,
          equals(ret(2, "worktree_existed"), True), equals(ret(2, "created"), False),
          check(obs("git_calls", "2"), "count_containing", value=ADD, count=0)],
         observe={"trees": [W], "repos": [R], "files": [f"{W}/prior.txt"], "worktrees": [R], "exists": [W]}),
    case("worktree", "an_rm_rf_worktree_whose_branch_is_also_gone_is_re_cut_from_base",
         [repo(R), *RMRF("m1/task-9"), git(R, "branch", "-D", "m1/task-9", expect_failure=True),
          git(R, "update-ref", "-d", "refs/heads/m1/task-9"), E(runner=REC), capture("head", R, "rev-parse", "HEAD")],
         ["returned"] * 2,
         [equals(ret(1), outcome(False, False, True, 0)),
          *added(obs("all_git_calls"), ["-C", R, "worktree", "add", "-f", W, "-b", "m1/task-9", "main"]),
          same_as(obs("trees", W, "sha"), obs("captured", "head")), equals(obs("files", f"{W}/prior.txt"), None),
          equals(obs("trees", W, "branch"), "m1/task-9"), *not_prunable(2), *FORBIDDEN],
         observe={"trees": [W], "files": [f"{W}/prior.txt"], "worktrees": [R]}),
    case("worktree", "two_threads_recovering_the_same_rm_rf_worktree_both_succeed",
         [repo(R), *RMRF("m4/same"), threads(*[[lane("m4/same", W, after_reads(record=True))] for _ in range(2)], order="sorted")],
         ["returned"] * 3,
         [equals(ret(1, "created"), False), equals(ret(2, "created"), True), equals(ret(1, "worktree_existed"), True),
          *added(obs("all_git_calls"), ["-C", R, "worktree", "add", "-f", W, "m4/same"]),
          same_as(obs("trees", W, "sha"), obs("captured", "prior")),
          check(obs("worktrees", R), "length", value=2), check(obs("worktrees", R), "has_item", where={"path": R}),
          check(obs("worktrees", R), "has_item", where={"path": W})],
         observe={"trees": [W], "worktrees": [R]}),
    case("worktree", "a_stale_path_now_occupied_by_a_file_surfaces_gits_error_and_frees_the_lock",
         [repo(R), *RMRF("m4/occupied"), write(W, "someone else's file\n"), lane("m4/occupied", W)],
         ["returned", "raised:GitError"],
         [contains(err(1, "attributes", "argv"), "add"), contains(err(1, "attributes", "argv"), "-f"),
          equals(obs("files", W), "someone else's file\n"), lock_free()],
         observe={"files": [W], **LOCK_FREE}),
    case("worktree", "recovering_a_stale_worktree_leaves_every_other_worktree_registered",
         [repo(R), git(R, "worktree", "add", f"{CASE}/sibling-wt", "-b", "m1/task-8"),
          git(R, "worktree", "add", f"{CASE}/other-stale-wt", "-b", "m1/task-7"), remove(f"{CASE}/other-stale-wt"),
          *RMRF("m1/task-9"), E(runner=REC)],
         ["returned", "returned"],
         [equals(ret(1, "created"), True),
          check(obs("worktrees", R), "has_item", where={"path": f"{CASE}/sibling-wt", "exists": True}),
          check(obs("worktrees", R), "has_item", where={"path": f"{CASE}/other-stale-wt", "exists": False}),
          check(obs("worktrees", R), "has_item", where={"path": W, "exists": True}), *FORBIDDEN],
         observe={"worktrees": [R]}),
    case("worktree", "a_stale_path_never_forces_a_branch_already_live_at_another_path",
         [repo(R), *RMRF("m1/other"), git(R, "worktree", "add", f"{CASE}/live-wt", "-b", "m1/task-9"), E(runner=REC)],
         ["returned", "raised:GitError"],
         [contains(err(1, "attributes", "argv"), "add"), NO_FORCE, equals(obs("exists", W), False),
          check(obs("worktrees", R), "length", value=3), check(obs("worktrees", R), "has_item", where={"branch": "main"}),
          check(obs("worktrees", R), "has_item", where={"branch": "m1/other"}),
          check(obs("worktrees", R), "has_item", where={"branch": "m1/task-9"}), lock_free()],
         observe={"exists": [W], "worktrees": [R], **LOCK_FREE}),
]
"""Every worktree case, in the order of `test_worktree.py`."""
