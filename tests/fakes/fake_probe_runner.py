class FakeProbeRunner:
    """`ProbeRunner` over `answers`, keyed by a probe's first word (`bwrap` or `unshare`): `run(argv)` appends a copy of
    `argv` to `calls`, then, when `mutates`, appends `"--extra"` to the `argv` it was handed, then answers
    `answers[argv[0]]`, raising it when it is an exception. A first word it holds no answer for raises `KeyError`.
    `answers` may be changed between two calls."""

    def __init__(self, answers: dict[str, int | BaseException] | None = None, *, mutates: bool = False) -> None:
        self.answers = dict(answers or {})
        self.mutates = mutates
        self.calls: list[list[str]] = []

    def run(self, argv: list[str]) -> int:
        self.calls.append(list(argv))
        if self.mutates:
            argv.append("--extra")
        answer = self.answers[argv[0]]
        if isinstance(answer, BaseException):
            raise answer
        return answer
