"""The host files and the machine file of a governed `wired_app()`, written under its host root and config folder."""
from tests.fakes.edges import SANDBOX

BROKEN = 'version = 1\n[resources]\ngates_max = "two"\n'
"""A machine file whose `resources.gates_max` breaks a rule."""

_PSI = "some avg10=0.00 avg60=0.00 avg300=0.00 total=0\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=0\n"
_CALM = {
    "sys/devices/system/cpu/online": "0-3\n",
    "proc/meminfo": "MemTotal: 16777216 kB\nMemAvailable: 8388608 kB\nSwapTotal: 4194304 kB\nSwapFree: 4194304 kB\n",
    "proc/loadavg": "0.50 0.40 0.30 1/200 300\n",
    "proc/pressure/cpu": _PSI,
    "proc/pressure/memory": _PSI,
    "proc/pressure/io": _PSI,
}


def write_machine(config: str) -> None:
    """Write the host files of a calm machine of four CPUs (half its memory free, a low load, no pressure) under
    `SANDBOX / "host"`, and `config` as the machine file `SANDBOX / "config" / "config.toml"`, making the folders."""
    files = {SANDBOX / "host" / relative: text for relative, text in _CALM.items()}
    for path, text in (files | {SANDBOX / "config" / "config.toml": config}).items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def fixed(agents: int, gates: int) -> str:
    """A machine file of `fixed` mode whose ceilings are `agents` agents and `gates` gates."""
    return f'version = 1\n[resources]\nmode = "fixed"\nagents_max = {agents}\ngates_max = {gates}\n'


def adaptive() -> str:
    """A machine file of `adaptive` mode whose ceilings are 4 agents and 4 gates."""
    return 'version = 1\n[resources]\nmode = "adaptive"\nagents_max = 4\ngates_max = 4\n'
