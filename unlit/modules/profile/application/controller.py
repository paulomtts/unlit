from unlit.modules.profile.application.services.profile_service import ProfileService
from unlit.modules.profile.contract import (
    Checked,
    CheckProfile,
    CheckResult,
    Exists,
    Explained,
    ExplainProfile,
    ExplainResult,
    Invalid,
    NewProfile,
    NewResult,
    Refused,
    Unknown,
    Unreadable,
    Written,
)
from unlit.modules.profile.domain.errors import (
    ProfileExists,
    ProfileInvalid,
    ProfileUnreadable,
    ProfileUnwritable,
    UnknownKey,
)
from unlit.modules.profile.domain.published import KEYS


class ProfileController:
    def __init__(self, service: ProfileService) -> None:
        self._service = service

    def check(self, cmd: CheckProfile) -> CheckResult:
        try:
            profile, found = self._service.check(cmd.path)
        except ProfileInvalid as e:
            return Invalid(e.problems)
        except ProfileUnreadable as e:
            return Unreadable(e.reason)
        return Checked(profile, found)

    def explain(self, cmd: ExplainProfile) -> ExplainResult:
        try:
            keys = self._service.explain(cmd.key)
        except UnknownKey as e:
            return Unknown(e.name, tuple(k.name for k in KEYS))
        return Explained(keys)

    def new(self, cmd: NewProfile) -> NewResult:
        try:
            path = self._service.new(cmd.path)
        except ProfileExists as e:
            return Exists(e.path)
        except ProfileUnwritable as e:
            return Refused(e.reason)
        return Written(path)
