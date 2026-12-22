from unlit.modules.resources.domain.limits import Ceilings


def test_of_names_the_class():
    limits = Ceilings(agent=3, gate=1)

    assert (limits.of("agent"), limits.of("gate")) == (3, 1)
