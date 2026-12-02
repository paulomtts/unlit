from typing import Protocol

from unlit.modules.workflow.domain.roles import RoleBundle


class RoleFiles(Protocol):
    """Where the role bundles are read from."""

    def names(self) -> list[str]:
        """Every role there is, sorted."""
        ...

    def load(self, name: str) -> RoleBundle:
        """The bundle of the role `name`, loaded whole; `RoleBundleError` when it cannot be."""
        ...
