from typing import Any

from .component import Component
from .content_block import ContentBlockComponent

COMPONENT_TABLE = {
    'ContentBlock': ContentBlockComponent
}

def component_factory(data: dict, parent_question: Any):
    type = data['P_Type']
    component_class = COMPONENT_TABLE.get(type, Component)
    return component_class.from_dict(data, parent_question=parent_question)
