import dataclasses

import pytest

from unlit.kernel.usage import ResourceUse


def test_resource_use_keeps_its_fields_in_order():
    use = ResourceUse(1.5, 2048, 7.5)

    assert [field.name for field in dataclasses.fields(use)] == ["cpu_seconds", "peak_rss_kb", "wall_seconds"]
    assert (use.cpu_seconds, use.peak_rss_kb, use.wall_seconds) == (1.5, 2048, 7.5)


def test_resource_use_cannot_be_changed():
    use = ResourceUse(cpu_seconds=1.5, peak_rss_kb=2048, wall_seconds=7.5)

    with pytest.raises(dataclasses.FrozenInstanceError):
        use.cpu_seconds = 2.0


def test_equal_resource_uses_are_equal_and_hash_equal():
    one = ResourceUse(1.5, 2048, 7.5)
    other = ResourceUse(cpu_seconds=1.5, peak_rss_kb=2048, wall_seconds=7.5)

    assert (one == other, hash(one) == hash(other), one == ResourceUse(1.5, 2049, 7.5)) == (True, True, False)
