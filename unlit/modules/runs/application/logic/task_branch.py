from unlit.kernel.logic.task_stem import task_stem


def task_branch(prefix: str, card: object) -> str:
    """Branch name for one card's task worktree: `<prefix>/task-<task_stem(card)>`."""
    return f"{prefix}/task-{task_stem(card)}"
