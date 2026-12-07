def assert_fresh_milestone_run(
    milestone: str | None, *, base_branch: str | None, branch_prefix: str | None, max_concurrent: int,
) -> None:
    """Refuse the arguments of a fresh milestone run, the first match winning: `ValueError("max_concurrent must be at
    least 1, got <n>")` for a `max_concurrent` below 1, then `ValueError("a fresh milestone run needs a milestone, a
    base branch and a branch prefix")` when any of the three is `None`."""
    if max_concurrent < 1:
        raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")
    if milestone is None or base_branch is None or branch_prefix is None:
        raise ValueError("a fresh milestone run needs a milestone, a base branch and a branch prefix")
