import hashlib
import re
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

from unlit.modules.workflow.application.logic.gates import is_plan_hash

_HASH_LENGTH = 8
"""How many hex characters of the SHA-256 a plan hash keeps."""

_TRAILER_LINE = re.compile(r"[A-Za-z0-9-]+: ")
"""A git trailer line's start: `Token: `."""

_PARAGRAPH_BREAK = re.compile(r"\n[ \t]*\n")
"""A blank or whitespace-only line between two paragraphs of a message."""

SUBJECT_TEMPLATE = "docs: add spec and plan for {title}"
"""The subject of the commit that adds the spec and the plan; `{title}` is the card's title as given."""

PLAN_SUBJECT_TEMPLATE = "docs: add plan for {title}"
"""The subject of the commit that adds a plan with no spec; `{title}` is the card's title as given."""

SPEC_SUBJECT_TEMPLATE = "docs: add spec for {title}"
"""The subject of the commit that adds a spec with no plan; `{title}` is the card's title as given."""

TRAILER_PREFIX = "Plan-Hash: "
"""The trailer that tags a commit with a plan, its trailing space included: a line `Plan-Hash: <hash>`."""

STALE_REF_PREFIX = "refs/unlit/stale/"
"""Where a retired branch's tip is preserved: `refs/unlit/stale/<branch>/<sha8>-<UTC stamp>`."""

BACKFILL_REFLOG = "docs_commit: backfill Plan-Hash {digest}"
"""The reflog message of the branch move that stamps a branch's commits; `{digest}` is the plan hash."""

_SIGNATURE_HEADERS = ("gpgsig", "gpgsig-sha256")
"""The commit headers that hold a signature; a rebuilt commit carries neither."""

_STAMP_FORMAT = "%Y%m%dT%H%M%SZ"
"""How a stale ref writes the time it was made."""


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


def required_relative_path(value: object, field: str, *, step: str = "commit_documents") -> str:
    """`value` as stripped text when it is a `str` or `Path` naming a non-empty relative path; otherwise a `ValueError`
    starting `docs_commit.<step>` and naming `field` and the value."""
    if not isinstance(value, (str, Path)):
        raise ValueError(f"docs_commit.{step} needs a path string for {field}, got {value!r}")
    text = str(value).strip()
    if text == "":
        raise ValueError(f"docs_commit.{step} needs a non-empty {field}, got {value!r}")
    if Path(text).is_absolute():
        raise ValueError(
            f"docs_commit.{step} needs a worktree-relative {field}, but {text!r} is absolute; "
            "`git add --` would stage a file outside the run"
        )
    return text


def discarded_paths(plan_check: object, *, step: str = "commit_documents") -> tuple[str, ...]:
    """The paths `plan_check["discarded"]` names, each as `required_relative_path` gives it, in the given order, each
    once. `()` when `plan_check` is not a mapping, holds no `discarded` key, or holds `None` there. A `discarded` that is
    not `None`, a `list` or a `tuple` is a `ValueError` starting `docs_commit.<step>` naming `discarded` and the value; an
    item `required_relative_path` refuses raises its `ValueError`, with the field name `discarded`."""
    if not isinstance(plan_check, Mapping):
        return ()
    value = plan_check.get("discarded")
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"docs_commit.{step} needs a list of worktree-relative paths for discarded, got {value!r}")
    return tuple(dict.fromkeys(required_relative_path(item, "discarded", step=step) for item in value))


def not_a_worktree(value: object, *, step: str = "commit_documents") -> ValueError:
    """The error, starting `docs_commit.<step>`, that refuses `value` as the worktree: not an existing absolute
    directory."""
    return ValueError(f"docs_commit.{step} needs an existing absolute worktree directory, got {value!r}")


def required_worktree(value: object, *, step: str = "commit_documents") -> str:
    """`value` as stripped text when it is a `str` or `Path` naming an absolute path; otherwise a `ValueError` starting
    `docs_commit.<step>`. Whether the folder exists is the caller's question."""
    if not isinstance(value, (str, Path)):
        raise ValueError(f"docs_commit.{step} needs an absolute worktree path, got {value!r}")
    text = str(value).strip()
    if text == "" or not Path(text).is_absolute():
        raise not_a_worktree(value, step=step)
    return text


def required_title(card_details: object, *, step: str = "commit_documents") -> str:
    """The `title` attribute of `card_details`, as given and not stripped, when it is a non-blank `str`; otherwise a
    `ValueError` starting `docs_commit.<step>`. `None`, a mapping or an object with no `title` is refused, never an
    `AttributeError`."""
    title = getattr(card_details, "title", None)
    if not isinstance(title, str) or title.strip() == "":
        raise ValueError(
            f"docs_commit.{step} needs card_details carrying a non-blank title for the commit subject, "
            f"got {card_details!r}"
        )
    return title


def required_base_branch(value: object, *, step: str = "commit_documents") -> str:
    """`value` stripped when it is a non-blank `str`; otherwise a `ValueError` starting `docs_commit.<step>`."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"docs_commit.{step} needs a non-empty base_branch, got {value!r}")
    return value.strip()


def required_inside(
    root: str, candidate: Path, real_root: Path, real_candidate: Path, field: str, *, step: str = "commit_documents",
) -> Path:
    """`real_candidate` when it is `real_root` or lies under it; otherwise a `ValueError` starting `docs_commit.<step>`
    and naming `field`, `candidate`, `real_candidate` and `root`. The real paths are the caller's."""
    if real_root != real_candidate and real_root not in real_candidate.parents:
        raise ValueError(
            f"docs_commit.{step} refuses {field} {str(candidate)!r}: it resolves to {str(real_candidate)!r}, "
            f"which is outside the worktree {root!r}"
        )
    return real_candidate


def missing_document(field: str, path: Path, *, step: str = "commit_documents") -> ValueError:
    """The error, starting `docs_commit.<step>`, that says no document named by `field` is at `path`, and which phase
    should have written it."""
    return ValueError(
        f"docs_commit.{step} cannot find the {field} document at {str(path)!r}; "
        f"the `{field.removesuffix('_path')}` phase was supposed to write it"
    )


def branch_carries(log: str, digest: str) -> bool:
    """Whether some line of `log`, stripped, is exactly `Plan-Hash: <digest>`; a longer line holding it never counts."""
    wanted = f"{TRAILER_PREFIX}{digest}"
    return any(line.strip() == wanted for line in log.splitlines())


def is_stamped(message: str) -> bool:
    """Whether some line of `message` starts `Plan-Hash: ` and the rest, right-stripped, is a well-formed plan hash; any
    plan's hash counts."""
    return any(
        line.startswith(TRAILER_PREFIX) and is_plan_hash(line[len(TRAILER_PREFIX):].rstrip()) for line in message.split("\n")
    )


def split_commit(raw: str) -> tuple[list[str], str]:
    """A raw commit object as its header lines and its message: `raw` split at its first blank line, the message kept
    whole; with no blank line the headers are all of `raw` and the message is `""`."""
    headers, _, message = raw.partition("\n\n")
    return headers.split("\n"), message


def rebuild_commit(headers: list[str], parent: str, message: str) -> str:
    """The raw text of a commit object: `headers` in order with each `parent` line naming `parent`, every `gpgsig` and
    `gpgsig-sha256` header dropped with its continuation lines, every other line kept byte for byte, then a blank line
    and `message` as given. No `parent` line is added when `headers` has none."""
    kept: list[str] = []
    dropping = False
    for line in headers:
        if line.startswith(" "):
            if not dropping:
                kept.append(line)
            continue
        key = line.split(" ", 1)[0]
        dropping = key in _SIGNATURE_HEADERS
        if dropping:
            continue
        kept.append(f"parent {parent}" if key == "parent" else line)
    return "\n".join(kept) + "\n\n" + message


def linear_range(listing: str) -> list[tuple[str, str]] | None:
    """The `(commit, parent)` pairs of a `git rev-list --parents` listing, in its order, blank lines skipped; `None` when
    a row holds other than two names (a merge or a root). An empty listing is `[]`."""
    rows = [line.split() for line in listing.splitlines() if line.strip()]
    if any(len(row) != 2 for row in rows):
        return None
    return [(row[0], row[1]) for row in rows]


def excluded_range(base: str, origin_resolves: bool, base_resolves: bool = True) -> list[str]:
    """The revisions a task branch's range leaves out: `^<base>` when that resolves, and `^origin/<base>` when that
    does."""
    local = [f"^{base}"] if base_resolves else []
    return [*local, f"^origin/{base}"] if origin_resolves else local


def branches_under_head_argv(worktree: str, excluded: list[str]) -> list[str]:
    """The git arguments listing, as full ref names, every local branch whose tip is on `HEAD` of `worktree` and on
    none of the revisions `excluded` (each written `^<revision>`) leaves out."""
    unmerged = [word for revision in excluded for word in ("--no-merged", revision.removeprefix("^"))]
    return ["-C", worktree, "for-each-ref", "--format=%(refname)", "--merged", "HEAD", *unmerged, "refs/heads/"]


def other_branches(listing: str, head_ref: str) -> list[str]:
    """The branch names of the full ref names in `listing`, one per line, but for `head_ref`'s, in order."""
    return [line.strip().removeprefix("refs/heads/") for line in listing.splitlines() if line.strip() not in ("", head_ref)]


def stale_ref(head_ref: str, tip: str, now: datetime) -> str:
    """The ref that preserves `tip` of the branch `head_ref`: `refs/unlit/stale/<branch>/<first 8 of tip>-<now as
    %Y%m%dT%H%M%SZ>`, `<branch>` being `head_ref` without `refs/heads/`. `now` is formatted as given."""
    return f"{STALE_REF_PREFIX}{head_ref.removeprefix('refs/heads/')}/{tip[:8]}-{now.strftime(_STAMP_FORMAT)}"
