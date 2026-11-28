from unlit.modules.profile.domain.published import PHASE_KEY, PHASES, Key


def keys_named(keys: tuple[Key, ...], name: str) -> tuple[Key, ...]:
    prefix = PHASE_KEY.removesuffix("<phase>")
    if name.startswith(prefix) and name.removeprefix(prefix) in PHASES:
        name = PHASE_KEY
    return tuple(k for k in keys if k.name == name or k.name.startswith(name + "."))
