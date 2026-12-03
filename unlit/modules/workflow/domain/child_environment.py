"""The environment a verification command's child is given, and the two variables that tell it which run and card it
verifies."""

from collections.abc import Mapping

RUN_ID_ENV = "UNLIT_RUN_ID"
"""The variable a verification command reads to learn which run it verifies."""

CARD_ID_ENV = "UNLIT_CARD_ID"
"""The variable a verification command reads to learn which card it verifies."""


class ChildEnvironment:
    """The environment every verification command's child starts from: a copy, taken when it is built, of a parent
    environment less `UNLIT_RUN_ID` and `UNLIT_CARD_ID`. An id inherited from the parent never reaches a child, and no
    later change to the parent does."""

    def __init__(self, parent: Mapping[str, str]) -> None:
        self._base = {key: value for key, value in parent.items() if key not in (RUN_ID_ENV, CARD_ID_ENV)}

    def with_overlay(self, overlay: Mapping[str, str] | None) -> dict[str, str]:
        """A new environment: the base with `overlay` applied on top when it is not `None`. Only `overlay` can set an
        id; neither the base nor `overlay` is mutated."""
        child = dict(self._base)
        if overlay is not None:
            child.update(overlay)
        return child
