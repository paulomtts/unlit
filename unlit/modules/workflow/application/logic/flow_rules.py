"""The rules a flow's composition is judged by."""

from collections.abc import Mapping

STEP_NEEDS: Mapping[str, str] = {"validate_spec": "spec", "validate_plan": "plan"}
"""The built-in steps that need another step before them, and that step."""
