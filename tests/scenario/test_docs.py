"""The scenario folder's documents and the CI job that runs it, read as text."""

from pathlib import Path

SCENARIO_DIR = Path(__file__).parent
"""The folder of the scenario tests and their README."""

README = SCENARIO_DIR / "README.md"
"""The scenario folder's README."""


def test_the_readme_has_its_sections():
    text = README.read_text(encoding="utf-8")
    headings = [line[3:] for line in text.splitlines() if line.startswith("## ")]

    assert [
        name
        for name in ("Running the tests", "Recording", "Recording twice", "Changing a recording", "The test map")
        if name not in headings
    ] == []
    assert [words for words in ("UNLIT_PIN_AM", "git diff --exit-code", "pull request", "scenario` job", "brd") if words not in text] == []
