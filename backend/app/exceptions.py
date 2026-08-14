from __future__ import annotations


class MeetingNotFoundError(Exception):
    pass


class MeetingInstanceNotFoundError(Exception):
    pass


class SessionAlreadyActiveError(Exception):
    pass


class SessionNotActiveError(Exception):
    pass


class NoActiveLLMConfigError(Exception):
    pass


class NoActiveSTTConfigError(Exception):
    pass


class AudioDeviceError(Exception):
    pass


class SummarizationError(Exception):
    pass
