"""Unit: the memory one step needs, and the cost of a class as the 90th percentile of its measured steps."""
from unlit.modules.resources.application.logic.step_cost import class_cost, need_mb
from unlit.modules.resources.domain.limits import StepUse


def uses_of(*needs_mb: int) -> list[StepUse]:
    """One step per need in MiB, in the order given, each running one process at a time."""
    return [StepUse(10.0, 10.0, need * 1024) for need in needs_mb]


def test_the_need_multiplies_the_peak_by_the_processes_at_once():
    assert need_mb(StepUse(100.0, 400.0, 819200)) == 3200


def test_a_cpu_time_below_the_wall_time_keeps_the_peak():
    assert need_mb(StepUse(100.0, 50.0, 819200)) == 800


def test_a_partial_mebibyte_and_a_partial_process_round_up():
    assert need_mb(StepUse(100.0, 101.0, 1025)) == 4


def test_fewer_than_the_minimum_give_the_default():
    assert class_cost(uses_of(100, 200, 300, 400), 1024) == 1024


def test_ten_give_the_ninth_smallest():
    assert class_cost(uses_of(700, 100, 1000, 400, 900, 200, 600, 300, 800, 500), 1024) == 900


def test_five_give_the_largest():
    assert class_cost(uses_of(300, 500, 100, 400, 200), 1024) == 500


def test_fifty_give_the_forty_fifth_smallest():
    assert class_cost(uses_of(*range(500, 0, -10)), 1024) == 450
