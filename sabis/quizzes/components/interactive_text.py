from __future__ import annotations
from typing import Annotated, override

from ..markdown_converter import convert_html_to_markdown
from bs4 import BeautifulSoup, Tag

from .component import Component
from ..decode_utils import clean_text
from ...oop import wire, SABISBaseModel, QuerySet
from pydantic import BeforeValidator

#============================== IT-OR =======================#

class TextMethod(SABISBaseModel):
    input_method: str = wire("InputMethod")
    allow_symbols: bool = wire("AllowSymbols")
    char_limit: int|None = wire("CharactersNbr")
    move_cursor: bool = wire("MoveCursor")

class AnswerTextbox(SABISBaseModel):
    id: str = wire('P_ID')
    weight: float = wire('P_Weight')
    answering_time: float = wire('P_AnsweringTime')

    text_method: TextMethod = wire('StudentTextInput')
    supports_script_toolbar: bool = wire('supportsScriptsToolbar')

    response: str|None = None

    def is_valid_response(self, response: str) -> bool:
        return not (self.text_method.char_limit and len(response) > self.text_method.char_limit)

    def type(self, response: str):
        if not self.is_valid_response(response):
            raise Exception("Not allowed response")
        self.response = response

class AnswerTextTag(Tag):
    @override
    def __init__(self, answer_textbox: AnswerTextbox, *args, **kwargs):
        self.answer_textbox: AnswerTextbox = answer_textbox
        super().__init__(*args, **kwargs)

    def type(self, text: str):
        return self.answer_textbox.type(text)


class InteractiveTextComponent(Component):
    given_content: Annotated[str, BeforeValidator(clean_text)] = wire('P_GivenContent')
    content: Annotated[str, BeforeValidator(clean_text)] = wire('P_Content')
    answer_content: Annotated[str, BeforeValidator(clean_text)] = wire('P_AnswerContent')

    text_boxes: QuerySet[AnswerTextbox] = wire('P_OpenResponseCollection')
