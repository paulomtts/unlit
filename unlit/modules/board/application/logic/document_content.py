import hashlib


def content_hash(data: bytes) -> str:
    """The SHA-256 of `data`, in lowercase hex."""
    return hashlib.sha256(data).hexdigest()


def decoded(data: bytes) -> str:
    """`data` read as UTF-8, each invalid sequence replaced by U+FFFD."""
    return data.decode("utf-8", errors="replace")
