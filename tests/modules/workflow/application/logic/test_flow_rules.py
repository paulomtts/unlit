from unlit.modules.workflow.application.logic.flow_rules import STEP_NEEDS
from unlit.modules.workflow.domain.declaration import WORK_STEPS


def test_every_need_is_a_work_step():
    assert STEP_NEEDS == {"validate_spec": "spec", "validate_plan": "plan"}
    assert all(WORK_STEPS.index(need) < WORK_STEPS.index(step) for step, need in STEP_NEEDS.items())
