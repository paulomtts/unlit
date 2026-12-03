from dataclasses import dataclass

from unlit.modules.harness.domain.errors import UnsupportedLauncherError

BWRAP_PREFIX: tuple[str, ...] = (
    "bwrap",
    "--bind",
    "/",
    "/",
    "--dev-bind",
    "/dev",
    "/dev",
    "--proc",
    "/proc",
    "--unshare-pid",
    "--die-with-parent",
    "--new-session",
)
"""The `bwrap` form: the whole filesystem is bound read-write, so the process sees every file it would see uncontained;
only the PID namespace is new, and it dies with the process the launcher started."""

UNSHARE_PREFIX: tuple[str, ...] = (
    "unshare",
    "--user",
    "--map-root-user",
    "--pid",
    "--fork",
    "--mount-proc",
)
"""The `unshare` form: a user namespace mapping the caller to root, which lets an unprivileged user make the new PID
namespace."""

SEAM_REASON = "is a seam, not an implementation -- the implemented modes are direct, bwrap and unshare"
"""Why `container` cannot run: it is named but not built."""

UNKNOWN_REASON = "not a launcher mode; the modes are direct, bwrap, unshare and container"
"""Why a name that is not one of the four launcher modes cannot run."""


@dataclass(frozen=True)
class LauncherForm:
    """The words a launcher mode puts before a command: `prefix`, empty for `direct`."""

    prefix: tuple[str, ...]

    @classmethod
    def of(cls, mode: str) -> "LauncherForm":
        """The form of `mode`: `direct`, `bwrap` or `unshare`. `container` raises `UnsupportedLauncherError` with
        `SEAM_REASON`; any other name raises it with `UNKNOWN_REASON`."""
        if mode == "direct":
            return cls(())
        if mode == "bwrap":
            return cls(BWRAP_PREFIX)
        if mode == "unshare":
            return cls(UNSHARE_PREFIX)
        if mode == "container":
            raise UnsupportedLauncherError(mode, reason=SEAM_REASON)
        raise UnsupportedLauncherError(mode, reason=UNKNOWN_REASON)

    def wrap(self, argv: list[str]) -> list[str]:
        """A new list: `prefix` followed by every element of `argv` as it is (no quoting, joining or splitting; an empty
        string stays an element). `argv` is not changed. An empty `argv` raises `ValueError`."""
        if not argv:
            raise ValueError("launcher argv is empty: there is no program to run")
        return [*self.prefix, *argv]
