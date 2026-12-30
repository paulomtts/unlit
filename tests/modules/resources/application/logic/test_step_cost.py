"""Unit: the memory one step needs, and the cost of a class as the 90th percentile of its newest steps and the 95th of its long window."""
from unlit.modules.resources.application.logic.step_cost import class_cost, need_mb, settled_cost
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


def test_twenty_give_the_nineteenth_smallest():
    needs = (700, 1500, 100, 1900, 400, 1200, 900, 200, 1600, 600, 2000, 300, 1100, 800, 1800, 500, 1300, 1000, 1700, 1400)

    assert settled_cost(uses_of(*needs), 1024) == 1900


def test_five_hundred_give_the_four_hundred_and_seventy_fifth_smallest():
    assert settled_cost(uses_of(*range(500, 0, -1)), 1024) == 475


def test_fewer_than_the_minimum_give_the_default_for_the_long_window_too():
    assert settled_cost(uses_of(100, 200, 300, 400), 1024) == 1024


def test_five_give_the_largest_for_the_long_window_too():
    assert settled_cost(uses_of(300, 500, 100, 400, 200), 1024) == 500
