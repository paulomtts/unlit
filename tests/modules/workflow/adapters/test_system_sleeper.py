from unlit.modules.workflow.adapters.system_sleeper import SystemSleeper


def test_a_sleep_is_forwarded_to_the_given_callable():
    slept: list[float] = []

    SystemSleeper(slept.append).sleep(2.5)

    assert slept == [2.5]
