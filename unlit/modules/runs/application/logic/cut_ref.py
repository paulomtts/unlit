def origin_of(base_branch: str) -> str:
    """The remote-tracking name of `base_branch` that a run probes: `origin/<base_branch>`."""
    return f"origin/{base_branch}"


def cut_ref(base_branch: str, *, fetched: bool) -> str:
    """The ref a story's branch is cut from: `origin_of(base_branch)` when `fetched` (that ref resolves), else
    `base_branch`."""
    return origin_of(base_branch) if fetched else base_branch
