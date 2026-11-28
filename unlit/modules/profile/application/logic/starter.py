def starter_text() -> str:
    return """version = 1

[run]
max_concurrent = 4
isolation = "auto"

[verify]
# the commands a run must pass, in order
commands = []

[docs]
specs = "docs/superpowers/specs"
plans = "docs/superpowers/plans"
"""
