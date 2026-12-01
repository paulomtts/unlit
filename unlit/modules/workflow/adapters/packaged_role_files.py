import tomllib
from pathlib import Path
from typing import ClassVar

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import Policy, RoleBundle, VendorLock


class PackagedRoleFiles(RoleFiles):
    """The role bundles in a folder of the file system, by default the `bundles/` folder that ships beside this file."""

    BUNDLES: ClassVar[Path] = Path(__file__).parent / "bundles"

    def __init__(self, files: LocalFiles, root: Path | None = None) -> None:
        self._files = files
        self._root = self.BUNDLES if root is None else root

    def names(self) -> list[str]:
        """The sorted names of the root's sub-folders, those starting with `.` or `_` left out; `[]` when there is no root."""
        if not self._files.is_folder(self._root):
            return []
        return sorted(entry.name for entry in self._root.iterdir() if entry.is_dir() and not entry.name.startswith((".", "_")))

    def load(self, name: str) -> RoleBundle:
        """The bundle in the folder `name` under the root, read and checked whole; `RoleBundleError` on the first failure."""
        RoleBundle.check_name(name, root=self._root)
        folder = self._root / name
        if not self._files.is_folder(folder):
            raise RoleBundleError("no such role bundle", role=name, path=folder)
        system_path = folder / "system.md"
        system = RoleBundle.check_system(self._read(name, system_path), role=name, path=system_path)
        policy_path = folder / "policy.toml"
        policy = Policy.parse(self._read_toml(name, policy_path), role=name, path=policy_path)
        lock_path = folder / "VENDORED.lock"
        lock = VendorLock.parse(self._read_toml(name, lock_path), role=name, path=lock_path)
        methodology = self._read_methodology(name, folder / "methodology", lock, lock_path)
        return RoleBundle(name=name, system=system, policy=policy, methodology=methodology)

    def _read(self, role: str, path: Path) -> str:
        try:
            text = self._files.read_text(path)
        except UnicodeDecodeError as error:
            raise RoleBundleError("file is not valid UTF-8", role=role, path=path) from error
        except OSError as error:
            raise RoleBundleError(f"file is unreadable: {error.strerror}", role=role, path=path) from error
        if text is None:
            raise RoleBundleError("file is missing", role=role, path=path)
        return text

    def _read_toml(self, role: str, path: Path) -> dict[str, object]:
        text = self._read(role, path)
        try:
            return tomllib.loads(text)
        except tomllib.TOMLDecodeError as error:
            raise RoleBundleError(f"file is not valid TOML: {error}", role=role, path=path) from error

    def _read_methodology(self, role: str, folder: Path, lock: VendorLock, lock_path: Path) -> dict[str, str]:
        documents: dict[str, str] = {}
        for entry in lock.vendored:
            entry.check_unique(documents, role=role, lock_path=lock_path)
            entry.check_filename(role=role, lock_path=lock_path)
            path = folder / entry.file
            if not path.is_file():
                raise RoleBundleError(f"VENDORED.lock names {entry.file!r}, which does not exist", role=role, path=path)
            if not self._files.real_path(path).is_relative_to(self._files.real_path(folder)):
                raise RoleBundleError(f"methodology file {entry.file!r} resolves outside the bundle", role=role, path=path)
            text = self._read(role, path)
            entry.check_digest(self._files.read_bytes(path) or b"", role=role, path=path)
            documents[entry.file] = text
        if self._files.is_folder(folder):
            lock.check_no_orphans([path.name for path in folder.glob("*.md")], role=role, methodology_dir=folder)
        return documents
