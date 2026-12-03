import hashlib
import re
from pathlib import Path

_HASH_LENGTH = 8
"""How many hex characters of the SHA-256 a plan hash keeps."""

_TRAILER_LINE = re.compile(r"[A-Za-z0-9-]+: ")
"""A git trailer line's start: `Token: `."""

_PARAGRAPH_BREAK = re.compile(r"\n[ \t]*\n")
"""A blank or whitespace-only line between two paragraphs of a message."""

SUBJECT_TEMPLATE = "docs: add spec and plan for {title}"
"""The subject of the commit that adds the spec and the plan; `{title}` is the card's title as given."""

TRAILER_PREFIX = "Plan-Hash: "
"""The trailer that tags a commit with a plan, its trailing space included: a line `Plan-Hash: <hash>`."""


def plan_hash(content: bytes) -> str:
    """The first 8 lowercase hex characters of the SHA-256 of `content`; always a value `gates.is_plan_hash` accepts."""
    return hashlib.sha256(content).hexdigest()[:_HASH_LENGTH]


def with_trailer(message: str, digest: str) -> str:
    """`message` with `Plan-Hash: <digest>` appended as a git trailer, ended by one newline.

    Trailing newlines of `message` are dropped first. When the message has more than one paragraph and every line of
    its last paragraph starts `Token: `, the trailer joins that paragraph on the next line; otherwise it starts a new
    paragraph after a blank line."""
    body = message.rstrip("\n")
    paragraphs = _PARAGRAPH_BREAK.split(body)
    joins_block = len(paragraphs) > 1 and all(_TRAILER_LINE.match(line) for line in paragraphs[-1].split("\n"))
    separator = "\n" if joins_block else "\n\n"
    return f"{body}{separator}{TRAILER_PREFIX}{digest}\n"


def required_relative_path(value: object, field: str) -> str:
    """`value` as stripped text when it is a `str` or `Path` naming a non-empty relative path; otherwise a `ValueError`
    naming `field` and the value."""
    if not isinstance(value, (str, Path)):
        raise ValueError(f"docs_commit.commit_documents needs a path string for {field}, got {value!r}")
    text = str(value).strip()
    if text == "":
        raise ValueError(f"docs_commit.commit_documents needs a non-empty {field}, got {value!r}")
    if Path(text).is_absolute():
        raise ValueError(
            f"docs_commit.commit_documents needs a worktree-relative {field}, but {text!r} is absolute; "
            "`git add --` would stage a file outside the run"
        )
    return text


def not_a_worktree(value: object) -> ValueError:
    """The error that refuses `value` as the worktree: not an existing absolute directory."""
    return ValueError(f"docs_commit.commit_documents needs an existing absolute worktree directory, got {value!r}")


def required_worktree(value: object) -> str:
    """`value` as stripped text when it is a `str` or `Path` naming an absolute path; otherwise a `ValueError`. Whether
    the folder exists is the caller's question."""
    if not isinstance(value, (str, Path)):
        raise ValueError(f"docs_commit.commit_documents needs an absolute worktree path, got {value!r}")
    text = str(value).strip()
    if text == "" or not Path(text).is_absolute():
        raise not_a_worktree(value)
    return text


def required_title(card_details: object) -> str:
    """The `title` attribute of `card_details`, as given and not stripped, when it is a non-blank `str`; otherwise a
    `ValueError`. `None`, a mapping or an object with no `title` is refused, never an `AttributeError`."""
    title = getattr(card_details, "title", None)
    if not isinstance(title, str) or title.strip() == "":
        raise ValueError(
            "docs_commit.commit_documents needs card_details carrying a non-blank title for the commit subject, "
            f"got {card_details!r}"
        )
    return title


def required_base_branch(value: object) -> str:
    """`value` stripped when it is a non-blank `str`; otherwise a `ValueError`."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"docs_commit.commit_documents needs a non-empty base_branch, got {value!r}")
    return value.strip()


def required_inside(root: str, candidate: Path, real_root: Path, real_candidate: Path, field: str) -> Path:
    """`real_candidate` when it is `real_root` or lies under it; otherwise a `ValueError` naming `field`, `candidate`,
    `real_candidate` and `root`. The real paths are the caller's."""
    if real_root != real_candidate and real_root not in real_candidate.parents:
        raise ValueError(
            f"docs_commit.commit_documents refuses {field} {str(candidate)!r}: it resolves to {str(real_candidate)!r}, "
            f"which is outside the worktree {root!r}"
        )
    return real_candidate


def missing_document(field: str, path: Path) -> ValueError:
    """The error that says no document named by `field` is at `path`, and which phase should have written it."""
    return ValueError(
        f"docs_commit.commit_documents cannot find the {field} document at {str(path)!r}; "
        f"the `{field.removesuffix('_path')}` phase was supposed to write it"
    )


def branch_carries(log: str, digest: str) -> bool:
    """Whether some line of `log`, stripped, is exactly `Plan-Hash: <digest>`; a longer line holding it never counts."""
    wanted = f"{TRAILER_PREFIX}{digest}"
    return any(line.strip() == wanted for line in log.splitlines())
