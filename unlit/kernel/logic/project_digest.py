import hashlib
from pathlib import Path


def project_digest(resolved_root: Path) -> str:
    """The sha256 of `resolved_root`'s text, as 64 lowercase hex characters.

    The path is hashed as given, never resolved: the caller passes a path already resolved.
    """
    return hashlib.sha256(str(resolved_root).encode()).hexdigest()
