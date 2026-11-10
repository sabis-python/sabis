from typing import TYPE_CHECKING, Any

from ...oop import SABISBaseModel, wire
from pydantic import Field

if TYPE_CHECKING:
    from ..question import Question

    QuestionT = Question
else:
    QuestionT = Any


class Component(SABISBaseModel):
    parent_question: QuestionT = Field(repr = False)

    html_id: str = wire('P_ID')
    type_name: str = wire('P_Type')
    type_id: int = wire('P_TypeId')

    def convert_to_html(self):
        raise NotImplementedError("To be implemented")
