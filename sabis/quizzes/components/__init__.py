from .component import Component
from .content_block import ContentBlockComponent
from ...oop import QuestionT

COMPONENT_TABLE = {
    'ContentBlock': ContentBlockComponent
}

def component_factory(data: dict, parent_question: QuestionT):
    type = data['P_Type']
    component_class = COMPONENT_TABLE.get(type, Component)
    return component_class.from_dict(data, parent_question=parent_question)
