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
    def result(self) -> ComponentResults | None:
        # Matches ContentBlock.GetStudentAnswer() -> null
        return None

    @property
    @override
    def supports_values(self):
        return True

    def parse(self):
        raw_content = getattr(self, 'P_Content', None)
        if isinstance(raw_content, str):
            if raw_content:
                self.content.append(f'<div>{clean_text(raw_content)}</div>')
        elif isinstance(raw_content, list):
            for content in raw_content:
                if isinstance(content, dict):
                    tab_id = content.get('id', '')
                    tab_html = clean_text(content.get('Content', ''))
                    self.content.append(f'<div id="{tab_id}">{tab_html}</div>')
                elif isinstance(content, str):
                    self.content.append(f'<div>{clean_text(content)}</div>')

    @override
    def to_html(self):
        return ''.join(self.content)
