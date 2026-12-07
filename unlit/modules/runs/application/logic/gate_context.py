from collections.abc import Sequence
from typing import Any


def gate_context(commands: Sequence[str], allow_no_verification: bool) -> dict[str, Any]:
    """The four gate parameters a walk binds, in this key order: `suite_cmds` (a new list of `commands`),
    `allow_no_verification` (a real `bool` of the argument), `caller_provided` (`False`) and `provided_verification`
    (`None`)."""
    return {
        "suite_cmds": list(commands),
        "allow_no_verification": bool(allow_no_verification),
        "caller_provided": False,
        "provided_verification": None,
    }
