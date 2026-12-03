from collections.abc import Mapping
from typing import Any

from unlit.modules.workflow.application.logic.binding import bind_arguments
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.gate_verdict import GateVerdict
from unlit.modules.workflow.domain.phases import AgentPhase, Step


class GateEvaluationService:
    """Runs a phase's gates and says what they concluded."""

    def evaluate(self, phase: Step | AgentPhase, values: Mapping[str, Any], warnings: list[str]) -> GateVerdict:
        """Run `phase.gates` in order, each bound by name from `values`, and say what they concluded.

        A gate is named by its `__name__`, or its `repr` when it has none. `None` passes on to the next gate. A mapping
        holding `warn` appends `phase '<p>' gate '<g>' warned: <warn>` to `warnings` and goes on. Any other mapping is
        `fail`, its message `phase '<p>' gate '<g>' failed: k=v, ...` with the keys sorted. A gate that raises an
        `Exception`, or returns anything that is not a mapping, is `broken`. Evaluation stops at the first `fail` or
        `broken`; warnings appended before it stay. Otherwise the verdict is `warn` when this pass appended a warning,
        else `pass`. The `EngineError` of a gate that cannot be bound propagates unchanged, and so does a
        `BaseException` that is not an `Exception`.
        """
        warned: list[str] = []
        for gate in phase.gates:
            name = getattr(gate, "__name__", repr(gate))
            kwargs = bind_arguments(gate, values, phase=phase.name, function=name)
            try:
                verdict = gate(**kwargs)
            except Exception as error:
                return GateVerdict("broken", {"gate": name, "reason": "raised", "error": error})
            if verdict is None:
                continue
            if not isinstance(verdict, Mapping):
                returned_type = type(verdict).__name__
                error = EngineError(
                    f"gate returned {returned_type}; a gate returns None to pass or a mapping verdict to fail, and "
                    "anything else would be read as a pass by accident",
                    phase=phase.name,
                    function=name,
                )
                return GateVerdict(
                    "broken", {"gate": name, "reason": "not_a_mapping", "error": error, "returned_type": returned_type}
                )
            if "warn" in verdict:
                message = f"phase {phase.name!r} gate {name!r} warned: {verdict['warn']}"
                warnings.append(message)
                warned.append(message)
                continue
            rendered = ", ".join(f"{key}={value}" for key, value in sorted(verdict.items()))
            return GateVerdict(
                "fail",
                {"gate": name, "verdict": verdict, "message": f"phase {phase.name!r} gate {name!r} failed: {rendered}"},
            )
        if warned:
            return GateVerdict("warn", {"warnings": warned})
        return GateVerdict("pass", None)
