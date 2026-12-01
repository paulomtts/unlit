import re

_NUMERIC = re.compile(r"[0-9]+")


def title_match(title: str, wanted: str) -> bool:
    """Whether `wanted` is a usable substring of `title`, case-insensitively.

    A needle of ASCII digits only ("2") must not match a longer digit run it merely sits inside ("Milestone 12"): it
    matches only a digit run of its own length. Only the first occurrence is inspected, and the run is widened over
    ASCII `0`-`9` only. Any other needle matches wherever it is a substring.
    """
    lowered_title = title.lower()
    lowered = wanted.lower()
    start = lowered_title.find(lowered)
    if start == -1:
        return False
    if _NUMERIC.fullmatch(wanted) is None:
        return True
    end = start + len(lowered)
    while start > 0 and _is_digit(lowered_title[start - 1]):
        start -= 1
    while end < len(lowered_title) and _is_digit(lowered_title[end]):
        end += 1
    return end - start <= len(lowered)


def _is_digit(ch: str) -> bool:
    return "0" <= ch <= "9"
