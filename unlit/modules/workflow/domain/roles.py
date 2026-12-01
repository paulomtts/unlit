"""A role's bundle as loaded: its policy, its vendored-methodology lock, and the checks that need no file system."""

import hashlib
import re
from collections.abc import Collection, Iterable, Mapping
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from unlit.modules.workflow.domain.errors import RoleBundleError

HARNESS_KEY = re.compile(r"^[a-z][a-z0-9_-]*$")


class _Model(BaseModel):
    """Every bundle record: frozen, and unknown keys are refused."""

    model_config = ConfigDict(extra="forbid", frozen=True)


def _is_plain_name(name: str) -> bool:
    return name not in {"", ".", ".."} and name == Path(name).name


class Policy(_Model):
    """`policy.toml`: the tools a role may use, its model per harness, its attempt budget and the capabilities it needs."""

    allowed_tools: list[str] = Field(min_length=1)
    default_model: dict[str, str] = Field(min_length=1)
    max_attempts: int = Field(gt=0, strict=True)
    required_capabilities: list[str] = Field(default_factory=list)

    @field_validator("allowed_tools", "required_capabilities")
    @classmethod
    def _entries_are_non_empty(cls, value: list[str]) -> list[str]:
        for entry in value:
            if not entry.strip():
                raise ValueError("entries must be non-empty strings")
        return value

    @field_validator("default_model")
    @classmethod
    def _harness_keys_are_well_shaped(cls, value: dict[str, str]) -> dict[str, str]:
        for harness, model in value.items():
            if not HARNESS_KEY.match(harness):
                raise ValueError(f"{harness!r} is not a harness name")
            if not model.strip():
                raise ValueError(f"default model for {harness!r} is empty")
        return value

    @classmethod
    def parse(cls, data: Mapping[str, object], *, role: str, path: Path) -> "Policy":
        """The policy in `data`, read from `path`; `RoleBundleError` when it breaks the schema."""
        try:
            return cls.model_validate(data)
        except ValidationError as error:
            raise RoleBundleError(f"policy.toml did not validate: {error}", role=role, path=path) from error


class VendoredFile(_Model):
    """One `[[vendored]]` entry of `VENDORED.lock`: a methodology file, where it came from, and the SHA-256 of its bytes."""

    file: str = Field(min_length=1)
    upstream: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    def check_unique(self, seen: Collection[str], *, role: str, lock_path: Path) -> None:
        """`RoleBundleError` when an earlier entry of the lock at `lock_path`, one of `seen`, names the same file."""
        if self.file in seen:
            raise RoleBundleError(f"VENDORED.lock has two entries for {self.file!r}", role=role, path=lock_path)

    def check_filename(self, *, role: str, lock_path: Path) -> None:
        """`RoleBundleError` when `file` is not a plain file name inside `methodology/`."""
        if not _is_plain_name(self.file):
            raise RoleBundleError(
                f"lock entry {self.file!r} is not a plain filename inside methodology/", role=role, path=lock_path
            )

    def check_digest(self, content: bytes, *, role: str, path: Path) -> None:
        """`RoleBundleError` when `content`, the bytes of the file at `path`, does not hash to `sha256`."""
        digest = hashlib.sha256(content).hexdigest()
        if digest != self.sha256:
            raise RoleBundleError(
                f"vendored {self.file!r} has drifted from {self.upstream}: "
                f"VENDORED.lock records {self.sha256}, the file hashes to "
                f"{digest} -- re-sync deliberately or restore the file",
                role=role,
                path=path,
            )


class VendorLock(_Model):
    """`VENDORED.lock`: every methodology file a bundle vendors; an empty list is a role that vendors nothing."""

    vendored: list[VendoredFile] = Field(default_factory=list)

    @classmethod
    def parse(cls, data: Mapping[str, object], *, role: str, path: Path) -> "VendorLock":
        """The lock in `data`, read from `path`; `RoleBundleError` when it breaks the schema."""
        try:
            return cls.model_validate(data)
        except ValidationError as error:
            raise RoleBundleError(f"VENDORED.lock did not validate: {error}", role=role, path=path) from error

    def check_no_orphans(self, present: Iterable[str], *, role: str, methodology_dir: Path) -> None:
        """`RoleBundleError` naming, sorted, every name in `present` that no entry locks."""
        locked = {entry.file for entry in self.vendored}
        orphans = sorted(name for name in present if name not in locked)
        if orphans:
            raise RoleBundleError(
                "methodology files with no VENDORED.lock entry: " + ", ".join(orphans), role=role, path=methodology_dir
            )


class RoleBundle(_Model):
    """One role, loaded whole: its standing instructions, its policy, and its methodology texts keyed by file name."""

    name: str = Field(min_length=1)
    system: str = Field(min_length=1)
    policy: Policy
    methodology: dict[str, str] = Field(default_factory=dict)

    @staticmethod
    def check_name(name: str, *, root: Path) -> None:
        """`RoleBundleError` when `name` is not a plain folder name under `root`."""
        if not _is_plain_name(name):
            raise RoleBundleError("not a role name", role=name, path=root)

    @staticmethod
    def check_system(text: str, *, role: str, path: Path) -> str:
        """`text`, the content of `system.md` at `path`; `RoleBundleError` when it is blank."""
        if not text.strip():
            raise RoleBundleError("system.md is empty", role=role, path=path)
        return text
