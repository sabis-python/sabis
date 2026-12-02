from __future__ import annotations
from typing import Self

from ..oop import LazyQuerySet, wire, SABISBaseModel, SDPSessionT, QuizT
from .question import Question
from pydantic import Field
from datetime import datetime, timedelta

class QuizSession(SABISBaseModel):
    id: str = wire("SessionId")
    exceeded_attempts: bool = wire("IsNumberOfAttemptsExeeded", False)
    is_locked: bool = wire("IsSessionLocked", False)

    sdp_session: SDPSessionT = Field(repr=False, validation_alias='SDPSession')
    quiz: QuizT = Field(repr=False, validation_alias='Quiz')

    internal_name: str|None = wire('QuizName', None)

    initial_remaining_time: float|None = wire('RemainingTime', None)
    initial_elapsed_time: float|None = wire('ElapsedTime', None)
    initial_datetime: datetime = Field(default_factory=datetime.now)

    questions: LazyQuerySet[Question] = wire('Questions', [])
    current_question_index: int = wire('CurrentQuestionPosition', 0)

    total_exam_days: int|None = wire('DurationDay', None)
    total_exam_hours: int|None = wire('DurationHour', None)
    total_exam_mins: int|None = wire('DurationMin', None)

    session_type: int = wire('SessionType', 1)
    session_status: int = wire('SessionStatus', 1)
    access_key: str|None = wire('SessionAccessKey', None)

    question_access_key: str|None = wire('QuestionsAccessKey', None)

    is_submitted: bool = wire('IsSubmitted', False)
    has_ended: bool = wire('HasEnded', False)

    def load_questions(self):
        URL = "https://sdpsessionplayer.sabis.net/api/quizzes/quizQuestions?quizId={}&prepListId=-1&sessionId={}&sessionType={}"
        URL = URL.format(self.quiz.id, self.id, self.session_type)

        response = self.sdp_session.get_json(URL)
        questions = response.get('Questions')
        if questions:
            resultant_questions = [Question.from_dict(question, sdp_session = self.sdp_session, quiz_session = self) for question in questions]
            response['Questions'] = LazyQuerySet(resultant_questions)
        else:
            response['Questions'] = LazyQuerySet([])
        return response

    def load_question_player(self):
        URL = "https://sdpsessionplayer.sabis.net/api/quizzes/question-player"
        response = self.sdp_session.get_json(URL)
        return response

    def load(self):
        player = self.load_question_player()
        questions = self.load_questions()
        return {"player":player, "questions":questions}

    def parse(self, payloads: dict):
        player, questions = payloads["player"], payloads["questions"]

        questions_copy = questions.copy()
        if questions_copy.get('RemainingTime') == -1:
            questions_copy['DurationDay'], questions_copy['DurationHour'], questions_copy['DurationMin'] = None, None, None
            questions_copy['RemainingTime'] = None

        if questions_copy.get('ElapsedTime') == -1:
            questions_copy['ElapsedTime'] = None

        return {**player, **questions_copy}

    @classmethod
    def from_dict(cls, data: dict, *args, **kwargs) -> Self:
        """Session payload + one live questions fetch, merged once, built once."""
        obj = super().from_dict(data, *args, **kwargs)
        obj.update_with_data(obj.parse(obj.load()))
        return obj

    @property
    def exam_interval(self) -> timedelta | None:
        if self.total_exam_days is None:                      # untimed / practice
            return None
        else:
            return timedelta(
                days=self.total_exam_days,
                hours=self.total_exam_hours,
                minutes=self.total_exam_mins
            )

    def _countdown_active(self) -> bool:
        return self.initial_remaining_time is not None and self.initial_remaining_time >= 0 and self.exam_interval is not None

    @property
    def exam_start(self) -> datetime | None:
        if not self._countdown_active():
            return None
        passed = self.exam_interval - timedelta(milliseconds=self.initial_remaining_time)
        return self.initial_datetime - passed

    @property
    def exam_end(self) -> datetime | None:
        if not self._countdown_active():
            return None
        return self.initial_datetime + timedelta(milliseconds=self.initial_remaining_time)

    @property
    def exam_remaining_time(self) -> timedelta | None:
        """Gives the remaining time till the exam's end."""
        if self.exam_end is None or self.is_submitted or self.has_ended:
            return None
        return max(timedelta(0), self.exam_end - datetime.now())

    @property
    def session_start(self) -> datetime | None:
        if self.initial_elapsed_time is None:
            return None
        return self.initial_datetime - timedelta(milliseconds=self.initial_elapsed_time)

    @property
    def exam_time_passed(self) -> timedelta | None:
        """Gives time passed from the exam's start."""# window elapsed, clamped
        if self.exam_start is None:
            return None
        now = min(datetime.now(), self.exam_end) if self.exam_end else datetime.now()
        return now - self.exam_start

    @property
    def session_time_passed(self) -> timedelta | None:
        """Gives time spent from the user's start of using."""
        if self.session_start is None:
            return None
        return datetime.now() - self.session_start
