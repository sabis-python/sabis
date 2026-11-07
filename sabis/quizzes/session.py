from __future__ import annotations
from typing import Any

from ..oop import QuerySet, wire, SABISBaseModel

class QuizSession(SABISBaseModel):
    id: str = wire("SessionId")
    exceededAttempts: bool = wire("IsNumberOfAttemptsExeeded", False)
    isLocked: bool = wire("IsSessionLocked", False)

    sdp_session: Any = wire('SDPSession')
