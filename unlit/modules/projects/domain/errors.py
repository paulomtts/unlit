from unlit.modules.projects.domain.published import Project


class ProjectNotFound(Exception):
    def __init__(self, ref: str) -> None:
        super().__init__(ref)
        self.ref = ref


class ProjectRootTaken(Exception):
    def __init__(self, root_path: str, other: Project) -> None:
        super().__init__(root_path, other)
        self.root_path = root_path
        self.other = other


class ProjectNotRegisteredAt(Exception):
    def __init__(self, root_path: str) -> None:
        super().__init__(root_path)
        self.root_path = root_path


class NoProjectAbove(Exception):
    def __init__(self, start: str) -> None:
        super().__init__(start)
        self.start = start
