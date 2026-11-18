from ..student_answer import StudentAnswer

from .component import Component
from .content_block import ContentBlockComponent
from .multiple_choice import MultipleChoiceComponent
from .interactive_text import InteractiveTextComponent
from ...oop import QuestionT

COMPONENT_TABLE = {
    'ContentBlock': ContentBlockComponent,
    'MultipleChoice': MultipleChoiceComponent,
    'InteractiveText': InteractiveTextComponent
}

def component_factory(data: dict, parent_question: QuestionT, student_answer: StudentAnswer|None):
    type = data['P_Type']
    component_class = COMPONENT_TABLE.get(type, Component)
    obj = component_class.from_dict(data, parent_question=parent_question)

    if student_answer is not None:
        for result in student_answer.component_results:
            if result.component_id == obj.html_id:
                obj.set_result(result)
                break

    return obj


__all__ = ["Component", "component_factory"]
