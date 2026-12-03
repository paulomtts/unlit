from unlit.modules.harness.application.logic import claude, registry


def test_the_default_table_holds_the_claude_adapter_under_its_own_name():
    adapters = registry.default_adapters()

    assert set(adapters) == {"claude"}
    assert adapters["claude"] is claude
    assert adapters["claude"].name == "claude"


def test_the_default_harness_is_the_one_adapter_that_ships():
    assert registry.DEFAULT_HARNESS == "claude"
    assert registry.DEFAULT_HARNESS in registry.default_adapters()


def test_each_call_returns_a_fresh_table_nobody_else_can_poison():
    first = registry.default_adapters()
    first["claude"] = "not an adapter"

    second = registry.default_adapters()

    assert second is not first
    assert second["claude"] is claude
