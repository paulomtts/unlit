from dataclasses import dataclass
from typing import get_args

from unlit.modules.harness.domain.errors import UnsupportedLauncherError
from unlit.modules.harness.domain.published import LauncherMode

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

FORMS: dict[str, tuple[str, ...]] = {"direct": (), "bwrap": BWRAP_PREFIX, "unshare": UNSHARE_PREFIX}
"""The prefix of each implemented launcher mode, in `LauncherMode`'s order."""


def _listed(names: list[str]) -> str:
    """`names` as an English list: commas, and `and` before the last."""
    return f"{', '.join(names[:-1])} and {names[-1]}"


SEAM_REASON = f"is a seam, not an implementation -- the implemented modes are {_listed(list(FORMS))}"
"""Why a launcher mode with no form, `container`, cannot run: it is named but not built."""

UNKNOWN_REASON = f"not a launcher mode; the modes are {_listed(list(get_args(LauncherMode)))}"
"""Why a name that is not one of the launcher modes cannot run."""


@dataclass(frozen=True)
class LauncherForm:
    """The words a launcher mode puts before a command: `prefix`, empty for `direct`."""

    prefix: tuple[str, ...]

    @classmethod
    def of(cls, mode: str) -> "LauncherForm":
        """The form of `mode`: `direct`, `bwrap` or `unshare`. `container` raises `UnsupportedLauncherError` with
        `SEAM_REASON`; any other name raises it with `UNKNOWN_REASON`."""
        if mode in FORMS:
            return cls(FORMS[mode])
        if mode in get_args(LauncherMode):
            raise UnsupportedLauncherError(mode, reason=SEAM_REASON)
        raise UnsupportedLauncherError(mode, reason=UNKNOWN_REASON)

    def wrap(self, argv: list[str]) -> list[str]:
        """A new list: `prefix` followed by every element of `argv` as it is (no quoting, joining or splitting; an empty
        string stays an element). `argv` is not changed. An empty `argv` raises `ValueError`."""
        if not argv:
            raise ValueError("launcher argv is empty: there is no program to run")
        return [*self.prefix, *argv]
