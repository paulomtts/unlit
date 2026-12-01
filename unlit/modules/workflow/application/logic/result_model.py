"""Resolving a phase's declared result name to the model that validates its result file."""

from collections.abc import Mapping

from unlit.modules.workflow.domain.errors import EngineError


def resolve_result_model[M](name: str, table: Mapping[str, M], *, phase: str) -> M:
    """The model class `name` names in `table`, or an `EngineError` naming the phase."""
    model = table.get(name)
    if model is None:
        raise EngineError(
            f"declares result {name!r}, which no result model is registered for "
            f"(registered: {', '.join(sorted(table)) or 'nothing'}); a result file "
            "cannot be validated against a model that does not exist",
            phase=phase,
        )
    return model
