import re

_NON_SLUG = re.compile(r"[^a-z0-9]+")


def slugify(title: object, max: int = 24) -> str:
    """Lowercase dash-joined slug of a title, at most `max` long, cut at a word boundary, never ending in `-`.

    `None` reads as the empty string. A slug longer than `max` is cut back to its last `-` within `max`, or hard cut
    when there is none.
    """
    flat = _NON_SLUG.sub("-", str("" if title is None else title).lower()).strip("-")
    if len(flat) <= max:
        return flat
    cut = flat[:max]
    last_dash = cut.rfind("-")
    kept = cut[:last_dash] if last_dash > 0 else cut
    return kept.rstrip("-")
