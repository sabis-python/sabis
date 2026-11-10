from typing import Any

from ...oop import SABISBaseModel, wire
from pydantic import Field

class Component(SABISBaseModel):
    parent_question: Any = Field(repr = False)

    html_id: str = wire('P_ID')
    type_name: str = wire('P_Type')
    type_id: int = wire('P_TypeId')

    def convert_to_html(self):
        raise NotImplemented("To be implemented")
