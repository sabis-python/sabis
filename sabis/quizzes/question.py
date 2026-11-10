from __future__ import annotations
from datetime import datetime
from typing import Any, Self

from ..oop import QuerySet, wire, SABISBaseModel, NulledDatetime
from pydantic import Field

class Question(SABISBaseModel):
    number: str = wire('QuestionNumber')
    version: str = wire('QuestionVersion')
    id: str = wire('QuestionId')
    is_retake: bool = wire('IsAnsweredInRetake')

    quiz_question_id: str = wire('QuizQuestionId')

    sdp_session: Any = wire('SDPSession')
    quiz_session: Any = wire('QuizSession')
    modified_date: datetime = wire('QuestionModifiedDate')
