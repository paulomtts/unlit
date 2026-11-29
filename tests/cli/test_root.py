import re

import pytest


def _plain(output: str) -> str:
    return " ".join(re.sub(r"\x1b\[[0-9;]*m", "", output).replace("│", " ").split())


def test_the_version_is_shown(client):
    assert "1.2.3" in client(version="1.2.3")(["--version"]).output


@pytest.mark.parametrize("args, present, absent", [
    pytest.param(["--help"], ["unlit doc update <id>", "[[doc-stem]]", "[[<id>]]", "UNLIT_AUTHOR", "container", "unlit export",
                              "--pretty"], [],
                 id="the help carries the usage guidance"),
    pytest.param(["--help"], ["is authoritative", "other projects", "not-found", "unlit next", "can start now", "blocked_by",
                              "blockers", "released", "waits for all of its children"], [],
                 id="the help states the blocking contract"),
    pytest.param(["--help"], ["else $UNLIT_AUTHOR, else $BRD_AUTHOR, else the OS user", "agents should set UNLIT_AUTHOR"], [],
                 id="the help states the author order unlit reads"),
    pytest.param(["--help"], ["~/.local/share/unlit/"], ["~/.local/share/brd/"],
                 id="the help says the data lives under unlit's folder"),
    pytest.param(["--help"], [], ["brd ", "`brd"],
                 id="the help names no brd command"),
    pytest.param(["--help"], ["A dark software factory."], [],
                 id="the help keeps unlit's own description"),
    pytest.param([], ["A dark software factory.", "Cards are units of work."], ["Missing command"],
                 id="no arguments print the help, not a missing command error"),
    pytest.param(["doc", "--help"], [], ["Cards are units of work."],
                 id="subcommand help carries no guide"),
])
def test_the_help_shows(client, args, present, absent):
    shown = _plain(client()(args).output)
    assert ([text for text in present if text not in shown], [text for text in absent if text in shown]) == ([], [])


def test_the_help_names_every_releasing_status_in_its_blocking_section(client):
    shown = _plain(client()(["--help"]).output)
    section = shown[shown.find("Blocking:"):shown.find("Documents are registered")]
    assert [status for status in ["done", "merged", "canceled", "archived"] if status not in section] == []
