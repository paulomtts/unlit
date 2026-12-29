from collections.abc import Sequence

from unlit.modules.runs.domain.supervisor_plan import PlannedStory


def carried_levels(
    earlier: Sequence[Sequence[PlannedStory]], latest: Sequence[Sequence[PlannedStory]]
) -> list[list[PlannedStory]]:
    """Every story any plan held, once, at the level its newest plan gave it.

    A story is identified by `planned.story.id`. Its entry is `latest`'s when `latest` holds it, else `earlier`'s; the
    first, should one of them hold it twice. The entry is the `PlannedStory` object given, not a copy, and sits in the
    level its own `level` field names. The answer lists only the levels that hold an entry, in rising order of `level`.
    Within a level, the entries of `latest` come first in `latest`'s order (waves in order, then the order inside each
    wave), then the entries only `earlier` holds, in `earlier`'s order. With `earlier` empty and `latest` numbered from
    zero by wave with no empty wave, the answer equals `latest`. The inputs are not changed, and nothing is raised.
    """
    chosen: dict[str, PlannedStory] = {}
    for level in (*latest, *earlier):
        for planned in level:
            chosen.setdefault(planned.story.id, planned)
    by_level: dict[int, list[PlannedStory]] = {}
    for planned in chosen.values():
        by_level.setdefault(planned.level, []).append(planned)
    return [by_level[level] for level in sorted(by_level)]
