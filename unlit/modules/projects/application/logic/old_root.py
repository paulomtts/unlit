import os.path


def old_root(root: str, ref: str) -> str | None:
    """The root path `ref` names, taken from `root` when relative, with `.`, `..` and trailing slashes folded; no
    root for an empty `ref`."""
    if not ref:
        return None
    return os.path.normpath(os.path.join(root, ref))
