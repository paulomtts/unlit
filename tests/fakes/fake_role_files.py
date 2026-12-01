from collections.abc import Mapping
from pathlib import Path

from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import RoleBundle


class FakeRoleFiles:
    def __init__(self, bundles: Mapping[str, RoleBundle | RoleBundleError] | None = None) -> None:
        self.bundles = dict(bundles or {})

    def names(self) -> list[str]:
        return sorted(self.bundles)

    def load(self, name: str) -> RoleBundle:
        if name not in self.bundles:
            raise RoleBundleError("no such role bundle", role=name, path=Path(name))
        held = self.bundles[name]
        if isinstance(held, RoleBundleError):
            raise held
        return held
