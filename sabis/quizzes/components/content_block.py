from __future__ import annotations
from typing import TYPE_CHECKING, Any

from .component import Component
from ..decode_utils import clean_text
from ..markdown_converter import convert_html_to_markdown

if TYPE_CHECKING:
    from ..quiz_info import Quiz

    QuizT = Quiz
else:
    QuizT = Any


class ContentBlockComponent(Component):
    content: list[str] = []

    @classmethod
    def from_dict(cls, data: dict, parent_question: QuizT):
        obj = super().from_dict(data, parent_question=parent_question)
        for content in obj.P_Content:
            obj.content.append(f'<div id="{content['id']}">{clean_text(content['Content'])}</div>')
        return obj

    def to_html(self):
        return ''.join(self.content)

    def to_markdown(self):
        return convert_html_to_markdown(self.to_html(), self.parent_question.image_url_handler)
