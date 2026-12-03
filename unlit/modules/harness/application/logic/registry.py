"""Which adapter each harness name resolves to."""

from unlit.modules.harness.application.logic import claude
from unlit.modules.harness.domain.adapter import HarnessAdapter

DEFAULT_HARNESS = "claude"
"""The harness a role with no harness assignment is sent to."""


def default_adapters() -> dict[str, HarnessAdapter]:
    """Every adapter that ships, keyed by its own `name`: a new dict on every call."""
    return {claude.name: claude}
