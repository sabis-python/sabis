from ...oop import SABISBaseModel, wire, QuestionT
from pydantic import Field

class Component(SABISBaseModel):
    parent_question: QuestionT = Field(repr = False)

    html_id: str = wire('P_ID')
    type_name: str = wire('P_Type')
    type_id: int = wire('P_TypeId')

    def convert_to_html(self):
        raise NotImplementedError("To be implemented")
