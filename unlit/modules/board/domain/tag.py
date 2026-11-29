import re
from dataclasses import dataclass

from unlit.modules.board.domain.errors import InvalidTag

_SHAPE = re.compile(r"^[a-z0-9][a-z0-9_/-]*$")


@dataclass(frozen=True)
class Tag:
    """A tag as it is stored: `raw` stripped of surrounding whitespace, then of one leading `#`, then lower-cased by
    `str.lower`; the result must start with a lowercase ASCII letter or a digit and hold only those, `_`, `/` and `-`,
    else construction raises `InvalidTag` carrying `raw` as given."""

    raw: str

    def __post_init__(self) -> None:
        if not _SHAPE.match(self.value):
            raise InvalidTag(self.raw)

    @property
    def value(self) -> str:
        return self.raw.strip().removeprefix("#").lower()
