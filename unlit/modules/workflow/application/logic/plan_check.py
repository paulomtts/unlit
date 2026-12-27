import hashlib
import re
from collections.abc import Mapping
from pathlib import Path

from unlit.kernel.logic.short_id import short_id

VALIDATED_MARKER = "<!-- task-pipeline: validated -->"
"""What Validate writes into a plan it has signed off. A plan holds it when its text contains it as a literal substring;
no pattern is matched."""

WRITTEN_PLANS = Path("docs") / "superpowers" / "plans"
"""Where the plan phase writes a card's plan, relative to its worktree."""

WRITTEN_SPECS = Path("docs") / "superpowers" / "specs"
"""Where the spec phase writes a card's spec, relative to its worktree."""

_MD = ".md"
_SHORT_ID = re.compile(r"[0-9a-f]{8}")
_CARD_TEXT_LINE = re.compile(r"<!-- task-pipeline: card-text ([0-9a-f]{8}) -->")
_DIGEST = re.compile(r"[0-9a-f]{8}")


def matches_card(filename: object, card: str) -> bool:
    """Whether `filename` is a plan of the short id `card`: a name ending `.md` whose stem's last `-`-separated segment is
    `card`. `None` reads as `""`, anything else as `str(filename)`."""
    name = "" if filename is None else str(filename)
    if not name.endswith(_MD):
        return False
    return name[: -len(_MD)].split("-")[-1] == card


def card_documents(listing: str, card: str) -> tuple[str, ...]:
    """The lines of `listing`, worktree-relative POSIX paths one per line, that name a file directly in `WRITTEN_PLANS`
    or `WRITTEN_SPECS` whose name `matches_card` holds for `card`; in listing order, blank lines skipped."""
    folders = {WRITTEN_PLANS.as_posix(), WRITTEN_SPECS.as_posix()}
    found = []
    for line in listing.splitlines():
        parent, _, name = line.strip().rpartition("/")
        if parent in folders and matches_card(name, card):
            found.append(line.strip())
    return tuple(found)


def pick_plan(filenames: object, card: str) -> str | None:
    """The lexicographically greatest name of `filenames` that `matches_card` holds for; `None` when none does or when
    `filenames` is `None`."""
    if filenames is None:
        return None
    hits = sorted(name for name in filenames if matches_card(name, card))
    return hits[-1] if hits else None


def card_short_id(card: object) -> str:
    """The card's eight-character short id. A `str` of exactly eight lowercase hex digits is returned as it is, any other
    `str` goes through `short_id`, a mapping's `id` key or any other object's `id` attribute goes through `short_id`;
    whatever `short_id` refuses raises its `ValueError("not a card id: <repr>")`."""
    if isinstance(card, str):
        if _SHORT_ID.fullmatch(card):
            return card
        return short_id(card)
    raw = card.get("id") if isinstance(card, Mapping) else getattr(card, "id", None)
    return short_id(raw)


def _text_field(card_details: object, name: str) -> str:
    raw = card_details.get(name) if isinstance(card_details, Mapping) else getattr(card_details, name, None)
    return "" if raw is None else str(raw)


def card_text_digest(card_details: object) -> str:
    """The first eight lowercase hex digits of the SHA-256 of the UTF-8 bytes of the card's title, a NUL, and its
    description. Each is the mapping key of that name when `card_details` is a mapping, else the attribute of that name;
    a missing or `None` value reads as `""`, any other as `str(value)`, nothing stripped."""
    text = f"{_text_field(card_details, 'title')}\0{_text_field(card_details, 'description')}"
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def card_text_of(text: str) -> str | None:
    """The eight hex digits of the last line of `text` that, stripped of surrounding whitespace, is exactly
    `<!-- task-pipeline: card-text <8 lowercase hex> -->`; `None` when no line is. `\\r\\n` line ends read as `\\n`."""
    found = None
    for line in text.splitlines():
        match = _CARD_TEXT_LINE.fullmatch(line.strip())
        if match:
            found = match.group(1)
    return found


def is_current(text: str, digest: str) -> bool:
    """Whether a plan holding `text` is signed off for the card text of `digest`: it holds `VALIDATED_MARKER` and either
    has no card-text line or its `card_text_of` is `digest`."""
    return VALIDATED_MARKER in text and card_text_of(text) in (None, digest)


def plans_directory(plans_dir: object | None, repo_dir: object | None, worktree: object | None = None) -> str:
    """The folder a card's plans are looked for in: `str(plans_dir)` when given, else `<worktree>/docs/superpowers/plans`
    (where the plan phase writes) when `worktree` is a non-blank value, else `<repo_dir>/.claude/plans`; a `ValueError`
    when none is given."""
    if plans_dir is not None:
        return str(plans_dir)
    if worktree is not None and str(worktree).strip() != "":
        return str(Path(str(worktree).strip()) / WRITTEN_PLANS)
    if repo_dir is None:
        raise ValueError("plan_check.find_validated_plan needs plans_dir or repo_dir, got neither")
    return str(Path(repo_dir) / ".claude" / "plans")


def has_validated_plan(result: object) -> bool:
    """Whether `result` is a mapping whose `found` and `validated` are both truthy; false for anything else."""
    if not isinstance(result, Mapping):
        return False
    return bool(result.get("found")) and bool(result.get("validated"))


def resolved_plan_path(plan_path: object, worktree: object | None) -> Path:
    """The plan file to sign off: `plan_path` stripped of surrounding whitespace, as it is when absolute, else rooted at
    `worktree` stripped. A `ValueError` when `plan_path` is `None` or blank, or when it is relative and `worktree` is
    `None` or blank."""
    text = "" if plan_path is None else str(plan_path).strip()
    if text == "":
        raise ValueError(f"plan_check.mark_validated needs a plan_path, got {plan_path!r}")
    path = Path(text)
    if path.is_absolute():
        return path
    root = "" if worktree is None else str(worktree).strip()
    if root == "":
        raise ValueError(
            f"plan_check.mark_validated got the relative plan_path {text!r} and no worktree to root it at "
            f"(worktree={worktree!r})"
        )
    return Path(root) / path


def marker_suffix(text: str, digest: str | None = None) -> str:
    """What to append to a plan holding `text` to sign it off: the `VALIDATED_MARKER` line unless `text` already holds the
    marker, then, when `digest` is given and `card_text_of(text)` is not `digest`, the line
    `<!-- task-pipeline: card-text <digest> -->`. Each appended line ends with a line break, and one line break goes
    before the first when `text` is not empty and does not end with one; `""` when nothing is appended. Appending the
    suffix and asking again gives `""`. A `ValueError` when `digest` is given and is not exactly eight lowercase hex
    digits."""
    if digest is not None and not (isinstance(digest, str) and _DIGEST.fullmatch(digest)):
        raise ValueError(f"plan_check.marker_suffix needs an 8-hex digest, got {digest!r}")
    lines = []
    if VALIDATED_MARKER not in text:
        lines.append(VALIDATED_MARKER)
    if digest is not None and card_text_of(text) != digest:
        lines.append(f"<!-- task-pipeline: card-text {digest} -->")
    if not lines:
        return ""
    separator = "\n" if text and not text.endswith("\n") else ""
    return separator + "".join(f"{line}\n" for line in lines)
