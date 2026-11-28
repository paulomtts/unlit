from pathlib import PurePath


def candidate_roots(start: str) -> tuple[str, ...]:
    """`start` and each of its ancestors, nearest first, as strings: the roots a project holding `start` may have."""
    path = PurePath(start)
    return (str(path), *(str(parent) for parent in path.parents))
