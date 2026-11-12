from __future__ import annotations
from typing import Annotated

from ..markdown_converter import convert_html_to_markdown

from .component import Component
from ..decode_utils import clean_text
from ...oop import wire, SABISBaseModel, QuerySet
from pydantic import BeforeValidator

class TextMethod(SABISBaseModel):
    input_method: str = wire("InputMethod")
    allow_symbols: bool = wire("AllowSymbols")
    char_limit: int|None = wire("CharactersNbr")
    move_cursor: bool = wire("MoveCursor")


class AnswerTextBox(SABISBaseModel):
    id: str = wire('P_ID')
    weight: float = wire('P_Weight')
    answering_time: float = wire('P_AnsweringTime')

    text_method: TextMethod = wire('StudentTextInput')
    supports_script_toolbar: bool = wire('supportsScriptsToolbar')

    def is_valid_response(self, response: text) -> bool:
        if self.text_method.char_limit and len(response) > self.text_method.char_limit:
            return False




class InteractiveTextComponent(Component):
    given_content: Annotated[str, BeforeValidator(clean_text)] = wire('P_GivenContent')
    content: Annotated[str, BeforeValidator(clean_text)] = wire('P_Content')
    answer_content: Annotated[str, BeforeValidator(clean_text)] = wire('P_AnswerContent')

    text_boxes: QuerySet[AnswerTextBox] = QuerySet()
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

        return convert_html_to_markdown(htmls, self.markdown_image_handler)
