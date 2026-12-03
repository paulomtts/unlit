from collections.abc import Callable

from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan

Answer = SubtaskSummary | Exception | Callable[[WalkPlan], SubtaskSummary] | None


class FakeSubtaskEngine:
    """`SubtaskEngine` answering one scripted answer to every walk.

    Each walk appends its plan to `plans`, then returns `answer` when it is a summary (that very object), raises it when
    it is an exception, returns what it gives for the plan when it is a callable, and returns a new clean
    `SubtaskSummary()` when it is `None`.
    """

    def __init__(self, answer: Answer = None) -> None:
        self.answer = answer
        self.plans: list[WalkPlan] = []

    def walk(self, plan: WalkPlan) -> SubtaskSummary:
        self.plans.append(plan)
        if self.answer is None:
            return SubtaskSummary()
        if isinstance(self.answer, SubtaskSummary):
            return self.answer
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer(plan)
