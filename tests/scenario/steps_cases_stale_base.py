"""The stale_base group of the steps seam: a stale local base and a branch left over from an older plan, in real repos."""

import hashlib

from tests.scenario.steps_builders import (
    CASE,
    bare,
    call,
    capture,
    case,
    check,
    commit,
    equals,
    git,
    mkdir,
    namespace,
    obs,
    path,
    ret,
    same_as,
    write,
)

GROUP = "stale_base"
"""The group these cases belong to."""

PLAN = "docs/superpowers/plans/p.md"
"""The plan's path inside the worktree."""

SPEC = "docs/superpowers/specs/p.md"
"""The spec's path inside the worktree."""

OLD = "11111111"
"""The Plan-Hash of an older plan."""

DIGEST = hashlib.sha256(b"plan").hexdigest()[:8]
"""The Plan-Hash of the plan text `plan`."""

L = f"{CASE}/local"
"""The local clone, behind origin by one commit."""

R = f"{CASE}/repo"
"""The repository of the stale-branch cases, on `task-1`."""

W = f"{CASE}/wt"
"""The task's worktree."""


def configured(where: str) -> list[dict]:
    """The pin test's identity and signing settings for the repository at `where`."""
    return [git(where, "config", key, value) for key, value in (("user.email", "t@e.c"), ("user.name", "t"), ("commit.gpgsign", "false"))]


def init(where: str, *args: str) -> list[dict]:
    """`git init -q -b main [args] where`, then configured as the pin test does."""
    return [git(CASE, "init", "-q", "-b", "main", *args, where), *configured(where)]


def C(cwd: str, name: str, trailer: str | None = None) -> dict:
    """Commit the file `name` holding `name`, its message `name` with a `Plan-Hash: trailer` paragraph when given."""
    return commit(cwd, name, name, name if trailer is None else f"{name}\n\nPlan-Hash: {trailer}")


def CLONE() -> list[dict]:
    """The `clone` fixture: `L` cloned from origin, then origin one commit ahead and fetched into `L`."""
    seed = f"{CASE}/seed"
    origin = f"{CASE}/origin.git"
    return [
        bare(origin),
        *configured(origin),
        mkdir(seed),
        *init(seed),
        C(seed, "a"),
        git(seed, "remote", "add", "origin", origin),
        git(seed, "push", "-q", "origin", "main"),
        git(CASE, "clone", "-q", origin, L),
        *configured(L),
        C(seed, "upstream-only"),
        git(seed, "push", "-q", "origin", "main"),
        git(L, "fetch", "-q", "origin"),
    ]


def REPO() -> list[dict]:
    """The `repo` fixture: `R` with the commit `base` on `main`, switched to a new `task-1`."""
    return [*init(R), C(R, "base"), git(R, "switch", "-q", "-c", "task-1")]


def DOCS(where: str) -> list[dict]:
    """The pin's `_documents`: the plan `plan` and the spec `spec`, written and not committed."""
    return [write(f"{where}/{PLAN}", "plan"), write(f"{where}/{SPEC}", "spec")]


def E(worktree: str = W, **flags: bool) -> dict:
    """`worktree.ensure("task-1", "main", Path(worktree), Path(L), **flags)`."""
    return call("ensure", branch="task-1", base="main", worktree=path(worktree), repo_dir=path(L), **flags)


def DC(where: str) -> dict:
    """`docs_commit.commit_documents(SimpleNamespace(title="T"), SPEC, PLAN, Path(where), "main")`."""
    return call(
        "commit_documents", card_details=namespace(title="T"), spec_path=SPEC, plan_path=PLAN, worktree=path(where), base_branch="main",
    )


def tip(where: str, branch: str, back: int = 0) -> list:
    """The path to the sha `back` commits behind `branch`'s tip in the observed repository `where`."""
    return obs("repos", where, "branches", branch, back, "sha")


def has_commit(where: str, branch: str, name: str) -> dict:
    """Branch `branch` of `where` holds the commit captured under `name`."""
    return check(obs("repos", where, "branches", branch), "has_item", where_same={"sha": obs("captured", name)})


STALE_BASE_CASES: list[dict] = [
    case(
        GROUP, "a_stale_checked_out_base_is_fast_forwarded_and_the_worktree_matches",
        [*CLONE(), capture("upstream", L, "rev-parse", "origin/main"), capture("main", L, "rev-parse", "main"), E(fast_forward=True),
         capture("ahead", W, "rev-list", "--count", "main..HEAD")],
        ["returned"],
        [
            check(obs("captured", "main"), "differs_from", other=obs("captured", "upstream")),
            equals(ret(0, "base_fast_forwarded"), True),
            same_as(tip(L, "main"), obs("captured", "upstream")),
            same_as(obs("trees", W, "sha"), obs("captured", "upstream")),
            equals(obs("captured", "ahead"), "0"),
        ],
        observe={"repos": [L], "trees": [W]},
    ),
    case(
        GROUP, "a_base_that_is_not_checked_out_is_moved_by_update_ref",
        [*CLONE(), git(L, "switch", "-q", "-c", "other"), capture("upstream", L, "rev-parse", "origin/main"), E(fast_forward=True)],
        ["returned"],
        [same_as(tip(L, "main"), obs("captured", "upstream"))],
        observe={"repos": [L]},
    ),
    case(
        GROUP, "a_base_with_local_only_commits_is_never_touched",
        [*CLONE(), C(L, "local-only"), capture("mine", L, "rev-parse", "HEAD"), E(fast_forward=True)],
        ["returned"],
        [check(ret(0, "base_fast_forwarded"), "absent"), same_as(tip(L, "main"), obs("captured", "mine"))],
        observe={"repos": [L]},
    ),
    case(
        GROUP, "a_dirty_checked_out_base_is_left_alone",
        [*CLONE(), capture("before", L, "rev-parse", "main"), write(f"{L}/a", "edited"), E(fast_forward=True)],
        ["returned"],
        [
            check(ret(0, "base_fast_forwarded"), "absent"),
            same_as(tip(L, "main"), obs("captured", "before")),
            equals(obs("files", f"{L}/a"), "edited"),
        ],
        observe={"repos": [L], "files": [f"{L}/a"]},
    ),
    case(
        GROUP, "without_the_flag_the_base_never_moves",
        [*CLONE(), capture("before", L, "rev-parse", "main"), E()],
        ["returned"],
        [same_as(tip(L, "main"), obs("captured", "before"))],
        observe={"repos": [L]},
    ),
    case(
        GROUP, "a_branch_holding_only_an_older_plans_commits_is_preserved_and_recreated",
        [*REPO(), C(R, "old-work", OLD), capture("old_tip", R, "rev-parse", "HEAD"), *DOCS(R), DC(R)],
        ["returned"],
        [
            check(ret(0, "preserved_ref"), "starts_with", value="refs/am/stale/task-1/"),
            check(obs("repos", R, "refs"), "has_item", where={"named_by_sha": True},
                  where_same={"name": ret(0, "preserved_ref"), "sha": obs("captured", "old_tip")}),
            same_as(tip(R, "task-1", 1), tip(R, "main")),
            equals(obs("exists", f"{R}/old-work"), False),
            check(obs("repos", R, "branches", "task-1", 0, "message"), "ends_with", value=f"Plan-Hash: {DIGEST}"),
        ],
        observe={"repos": [R], "exists": [f"{R}/old-work"]},
    ),
    case(
        GROUP, "a_branch_with_some_commits_of_this_plan_resumes_untouched",
        [*REPO(), *DOCS(R), C(R, "old-work", OLD), C(R, "my-work", DIGEST), capture("mine", R, "rev-parse", "HEAD"), DC(R)],
        ["returned"],
        [
            check(ret(0, "preserved_ref"), "absent"),
            check(obs("trees", R, "sha"), "differs", value=""),
            equals(obs("exists", f"{R}/old-work"), True),
            equals(obs("exists", f"{R}/my-work"), True),
            has_commit(R, "task-1", "mine"),
        ],
        observe={"repos": [R], "trees": [R], "exists": [f"{R}/old-work", f"{R}/my-work"]},
    ),
    case(
        GROUP, "a_dirty_worktree_keeps_a_stale_branch_as_it_is",
        [*REPO(), C(R, "old-work", OLD), capture("old_tip", R, "rev-parse", "HEAD"), *DOCS(R), write(f"{R}/scratch.txt", "uncommitted"),
         DC(R)],
        ["returned"],
        [
            check(ret(0, "preserved_ref"), "absent"),
            equals(obs("exists", f"{R}/old-work"), True),
            has_commit(R, "task-1", "old_tip"),
            equals(obs("repos", R, "refs"), []),
        ],
        observe={"repos": [R], "exists": [f"{R}/old-work"]},
    ),
    case(
        GROUP, "a_stale_branch_is_recreated_on_the_fetched_base",
        [*CLONE(), git(L, "switch", "-q", "-c", "task-1", "main"), C(L, "old-work", OLD), *DOCS(L),
         capture("upstream", L, "rev-parse", "origin/main"), DC(L)],
        ["returned"],
        [check(ret(0, "preserved_ref"), "differs", value=None), same_as(tip(L, "task-1", 1), obs("captured", "upstream"))],
        observe={"repos": [L]},
    ),
]
"""Every stale_base case, in the order of `tests/steps/test_stale_base.py`."""
