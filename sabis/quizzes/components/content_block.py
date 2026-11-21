from __future__ import annotations
from typing import Annotated, override

from pydantic import BeforeValidator

from sabis.oop import wire
from ..student_answer import ComponentResults

from .component import Component
from ..decode_utils import clean_text

def clean_content(texts: list[str]) -> list[str]:
    return [clean_text(i) for i in texts]

class ContentBlockComponent(Component):
    content: Annotated[list[str], BeforeValidator(clean_content)] = wire('Content', default_factory = list)

    @property
    @override
    def result(self) -> ComponentResults:
        return ComponentResults(
            component_data= None,
            component_id = self.html_id,
            component_type = self.type_name,
            is_answered = False,
            is_submitted = True,
            is_correct = True,
            student_answer = None
        )

    @property
    def supports_values(self):
        return True

    def parse(self):
        for content in self.P_Content:
            self.content.append(f'<div id="{content['id']}">{clean_text(content['Content'])}</div>')

    @override
    def to_html(self):
        return ''.join(self.content)
