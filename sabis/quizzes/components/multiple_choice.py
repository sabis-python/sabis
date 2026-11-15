from __future__ import annotations
from typing import Annotated

from ..markdown_converter import SABISMarkdownConverter

from .component import Component
from ..decode_utils import clean_text
from ...oop import QuerySet, wire, SABISBaseModel
from pydantic import BeforeValidator


class Choice(SABISBaseModel):
    html_id: str = wire('P_ID')
    correct: bool = wire('P_IsAnswerKey')
    content: Annotated[str, BeforeValidator(clean_text)] = wire('P_Content')

    def to_html(self):
        return f'<div class="MCChoiceContentHolder" id="{self.html_id}">{self.content}</div>'


class MultipleChoiceComponent(Component):
    given_content: Annotated[str, BeforeValidator(clean_text)] = wire('P_GivenContent')
    shuffled: bool = wire('P_ShuffleInPreview')
    choices: QuerySet[Choice] = wire('P_ChoicesCollection')

    weight: float = wire('P_Weight')
    answering_time: float = wire('P_AnsweringTime')

    @property
    def supports_values(self):
        return True


    def to_html(self):
        choice_htmls = ''.join(choice.to_html() for choice in self.choices)
        result = f'<div class="MCMain"><div class="MCParentHolder" id="{self.html_id}">{self.given_content}</div></div>{choice_htmls}'
        print(result)
        return result

    def to_markdown(self, show_answer_key: bool = True):
        htmls = f"{self.given_content}\n"

        for choice in self.choices:
            htmls += "["
            if choice.correct and show_answer_key:
                htmls += 'X'
            else:
                htmls += ' '
            htmls += '] '
            htmls += choice.to_html().strip()

        return SABISMarkdownConverter(image_handler = self.markdown_image_handler).convert(htmls)
