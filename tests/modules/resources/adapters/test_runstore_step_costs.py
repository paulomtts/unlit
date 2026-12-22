"""Unit: `RunstoreStepCosts` asks `runstore` for the newest step costs of a class and turns a refusal into no steps."""
from unlit.modules.resources.adapters.runstore_step_costs import RunstoreStepCosts
from unlit.modules.resources.domain.limits import StepUse
from unlit.modules.runstore.contract import (
    ShowStepCosts,
    ShowStepCostsResult,
    StepCostEntry,
    StepCostsRefused,
    StepCostsShown,
)


class _Answering:
    def __init__(self, result: ShowStepCostsResult) -> None:
        self.result = result
        self.asked: list[ShowStepCosts] = []

    def show_step_costs(self, cmd: ShowStepCosts) -> ShowStepCostsResult:
        self.asked.append(cmd)
        return self.result


def test_shown_costs_are_the_steps_newest_first():
    runstore = _Answering(StepCostsShown((StepCostEntry("gate", 2.0, 1.0, 4096), StepCostEntry("gate", 3.0, 6.0, 8192))))

    recent = RunstoreStepCosts(runstore).recent("gate")

    assert (recent, runstore.asked) == ((StepUse(2.0, 1.0, 4096), StepUse(3.0, 6.0, 8192)), [ShowStepCosts("gate", 50)])


def test_the_class_asked_is_the_class_sent():
    runstore = _Answering(StepCostsShown(()))

    recent = RunstoreStepCosts(runstore).recent("agent")

    assert (recent, runstore.asked) == ((), [ShowStepCosts("agent", 50)])


def test_a_refused_store_gives_no_steps():
    runstore = _Answering(StepCostsRefused("StoreSchemaError", "newer"))

    assert RunstoreStepCosts(runstore).recent("gate") == ()
