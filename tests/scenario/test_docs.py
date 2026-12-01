"""The scenario folder's documents and the CI job that runs it, read as text."""

import re
from pathlib import Path

SCENARIO_DIR = Path(__file__).parent
"""The folder of the scenario tests and their README."""

CI = SCENARIO_DIR.parents[1] / ".github" / "workflows" / "ci.yml"
"""The repository's CI workflow."""

README = SCENARIO_DIR / "README.md"
"""The scenario folder's README."""


def _job(text, name):
    lines = text.splitlines()
    start = lines.index(f"  {name}:")
    end = next((index for index in range(start + 1, len(lines)) if re.match(r"^  \S", lines[index])), len(lines))
    return lines[start + 1 : end]


def test_the_ci_runs_the_scenarios_without_am():
    text = CI.read_text(encoding="utf-8")
    job = _job(text, "scenario")

    assert [line.strip() for line in job if line.strip().startswith("- run: uv run pytest tests/scenario")] == [
        "- run: uv run pytest tests/scenario -q"
    ]
    assert "      - run: uv tool install git+https://github.com/paulomtts/brd@v0.1.0" in job
    assert "    runs-on: ubuntu-latest" in job
    assert [line for line in job if line.strip().startswith("needs:")] == []
    assert [word for word in ("UNLIT_PIN_AM", "agent-manager") if word in text] == []
    assert [line for line in text.splitlines() if line.lstrip().startswith("#")] == []


def test_the_readme_has_its_sections():
    text = README.read_text(encoding="utf-8")
    headings = [line[3:] for line in text.splitlines() if line.startswith("## ")]

    assert [
        name
        for name in ("Running the tests", "Recording", "Recording twice", "Changing a recording", "The test map")
        if name not in headings
    ] == []
    assert [words for words in ("UNLIT_PIN_AM", "git diff --exit-code", "pull request", "scenario` job", "brd") if words not in text] == []
