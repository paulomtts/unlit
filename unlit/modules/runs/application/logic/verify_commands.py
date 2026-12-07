import json
from collections.abc import Sequence

from unlit.modules.runs.domain.errors import RunFlagError

VERIFY_VARIABLE = "UNLIT_VERIFY_JSON"
"""The environment variable `--verify-from-env` reads the suite from, as a JSON list of strings."""

FROM_ENV_OPTION = "--verify-from-env"
"""The option hint every `--verify-from-env` refusal names."""


def verify_commands(verify: Sequence[str], *, from_env: bool, raw: str | None) -> tuple[str, ...]:
    """The suite `run` or `resume` drives: `tuple(verify)` without `from_env`, `raw` not read whatever it holds; with
    `from_env`, the JSON list of strings `raw` holds, the empty list included.

    Refused, each as `RunFlagError(FROM_ENV_OPTION, message)` and in this order: `from_env` with a non-empty `verify`;
    `from_env` with `raw` `None`; a `raw` that is not JSON, not a list, or holds an item that is not a string. No
    message contains `raw`.
    """
    if not from_env:
        return tuple(verify)
    if verify:
        raise RunFlagError(FROM_ENV_OPTION, "--verify and --verify-from-env are exclusive")
    if raw is None:
        raise RunFlagError(FROM_ENV_OPTION, f"--verify-from-env needs {VERIFY_VARIABLE}, and it is unset")
    try:
        value = json.loads(raw)
    except ValueError:
        value = None
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise RunFlagError(FROM_ENV_OPTION, f"{VERIFY_VARIABLE} is not a JSON list of strings")
    return tuple(value)
