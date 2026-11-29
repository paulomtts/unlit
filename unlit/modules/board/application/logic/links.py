import re
import uuid
from collections.abc import Mapping
from dataclasses import dataclass

_LINK = re.compile(r"\[\[([^\[\]\n]+?)\]\]")
_INLINE_CODE = re.compile(r"`[^`\n]*`")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


@dataclass(frozen=True)
class LinkToken:
    """One `[[...]]` link of a text: its target, the part before the first `|` with everything from its first `#` on
    dropped, stripped; its alias, the part after the first `|`, stripped, `None` when there is none or it is empty; and
    where it starts and ends, `text[start:end]` being the whole link."""

    target: str
    alias: str | None
    start: int
    end: int


def parse_links(text: str | None) -> tuple[LinkToken, ...]:
    """The links of `text`, in order: each shortest `[[...]]` holding no `[`, `]` or newline whose target is not empty,
    unless it starts inside code: a fenced block (from a line opening with up to three spaces then three or more
    backticks or tildes, through the next line opening with a run of the same character at least as long, or else to
    the end) or, outside a fence, a span between two backticks on one line. `None` and `""` hold none."""
    if not text:
        return ()
    spans = _code_spans(text)
    kept = (match for match in _LINK.finditer(text) if not any(start <= match.start() < end for start, end in spans))
    tokens = (_token(match) for match in kept)
    return tuple(token for token in tokens if token is not None)


def entity_target(target: str) -> str | None:
    """The entity id a link target names: the canonical form (lower case, with dashes) of `target` when it reads as a
    UUID in any spelling Python's `uuid.UUID` accepts; `None` when it does not, the target then naming a document by
    its stem."""
    try:
        return str(uuid.UUID(target))
    except ValueError:
        return None


def stem_of(target: str) -> str:
    """The document stem a link target names: the part after its last `/`, a trailing `.md` in any case removed, then
    stripped."""
    name = target.rsplit("/", 1)[-1]
    return (name[:-3] if name.lower().endswith(".md") else name).strip()


def render_links(text: str | None, titles: Mapping[str, str]) -> str:
    """`text` with each of its links rewritten, everything else kept as it is, the links inside code included: a link
    whose target `titles` maps reads `[[alias]]`, or `[[title]]` when it has no alias; any other reads `[[alias]]
    (unresolved)`, or `[[target]] (unresolved)` when it has no alias. `None` and `""` read `""`."""
    if not text:
        return ""
    parts: list[str] = []
    position = 0
    for token in parse_links(text):
        title = titles.get(token.target)
        shown = f"[[{token.alias or token.target}]] (unresolved)" if title is None else f"[[{token.alias or title}]]"
        parts += [text[position:token.start], shown]
        position = token.end
    return "".join([*parts, text[position:]])


def _token(match: re.Match[str]) -> LinkToken | None:
    target, _, alias = match.group(1).partition("|")
    target = target.partition("#")[0].strip()
    if not target:
        return None
    return LinkToken(target, alias.strip() or None, match.start(), match.end())


def _code_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    offset, fence, fence_start = 0, None, 0
    for line in text.splitlines(keepends=True):
        match = _FENCE.match(line)
        if fence is None and match:
            fence, fence_start = match.group(1), offset
        elif fence is None:
            spans += [(offset + inline.start(), offset + inline.end()) for inline in _INLINE_CODE.finditer(line)]
        elif match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
            spans.append((fence_start, offset + len(line)))
            fence = None
        offset += len(line)
    return spans if fence is None else [*spans, (fence_start, len(text))]
