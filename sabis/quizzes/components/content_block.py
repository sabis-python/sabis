from __future__ import annotations
from .component import Component
from ..decode_utils import clean_text

class ContentBlockComponent(Component):
    content: list[str] = []

    @classmethod
    def from_dict(cls, data: dict, parent_question: Quiz):
        obj = super().from_dict(data, parent_question=parent_question)
        for content in obj.P_Content:
            obj.content.append(f'<div id="{content['id']}">{clean_text(content['Content'])}</div>')
        return obj

    def to_html(self):
        return ''.join(self.content)
