from __future__ import annotations
from typing import Any, Self

from ..oop import QuerySet, wire, SABISBaseModel
from pydantic import Field
from datetime import datetime, timedelta

class QuizSession(SABISBaseModel):
    id: str = wire("SessionId")
    exceeded_attempts: bool = wire("IsNumberOfAttemptsExeeded", False)
    is_locked: bool = wire("IsSessionLocked", False)

    sdp_session: Any = Field(repr=False, validation_alias='SDPSession')
    quiz: Any = Field(repr=False, validation_alias='Quiz')

    internal_name: str|None = wire('QuizName', None)

    initial_remaining_time: float|None = wire('RemainingTime', None)
    initial_elapsed_time: float|None = wire('ElapsedTime', -1)
    initial_datetime: datetime = Field(default_factory=datetime.now)

    questions: QuerySet = wire('Questions', [])
    current_question_index: int = wire('CurrentQuestionPosition', 0)

    total_exam_days: int|None = wire('DurationDay', None)
    total_exam_hours: int|None = wire('DurationHour', None)
    total_exam_mins: int|None = wire('DurationMin', None)

    session_type: int = wire('SessionType', 1)
    session_status: int = wire('SessionStatus', 1)

    def load_questions(self):
        URL = "https://sdpsessionplayer.sabis.net/api/quizzes/quizQuestions?quizId={}&prepListId=-1&sessionId={}&sessionType=1"
        URL = URL.format(self.quiz.id, self.id)

        response = self.sdp_session._get_request_with_scid(URL)

        if response.get('RemainingTime') == -1:
            response['DurationDay'], response['DurationHour'], response['DurationMin'] = None, None, None
            response['RemainingTime'] = None

        if response.get('ElapsedTime') == -1:
            response['ElapsedTime'] = None

        return response

    @classmethod
    def from_dict(cls, data: dict[str, Any], *args, **kwargs) -> Self:
        """Session payload + one live questions fetch, merged once, built once."""
        obj = super().from_dict(data, *args, **kwargs)
        loaded = obj.load_questions()       # the only network call
        return cls.model_validate({**loaded, **data})
