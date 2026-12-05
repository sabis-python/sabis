from __future__ import annotations
import math
import re
from typing import Annotated, override

from bs4 import BeautifulSoup, Tag

from sabis.oop.typing import QuestionT
from sabis.quizzes.markdown_converter.converter import SABISMarkdownConverter

from .component import Component
from ..decode_utils import clean_text, collapes_spaces
from ...oop import wire, SABISBaseModel, QuerySet
from pydantic import BeforeValidator, Field

#============================== IT-OR =======================#

CLEANING_TABLE = {ord(x): ord(y) for x,y in zip("‘’´“”—–−-─﹣－",  "'''\"\"-------") }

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
    ignored_chars: list[str] = wire('P_IgnoreCharactersList')
    is_case_sensitive: bool = wire('P_AnswerIsCaseSensitive')
    correct_answers: list[str] = wire('P_Answers')

    response: str|None = None
    tag: Tag|None = None

    def is_valid_response(self, response: str) -> bool:
        return not (self.text_method.char_limit and len(response) > self.text_method.char_limit)

    def clean_tags(self, text: str, whitelist: tuple[str, ...] = ('sub', 'sup')) -> str:
        new_soup = BeautifulSoup(text, features="lxml")

        for tag in new_soup.find_all(True):
            if tag.name not in whitelist:
                tag.unwrap()
                continue
            text = tag.get_text()
            if text == "":
                tag.decompose()
                continue

            if text.startswith(" "):
                tag.insert_before(' ')
            if text.endswith(" "):
                tag.insert_after(' ')
            tag.string = text.strip()
        return str(new_soup)

    def fix_numbers(self, number: str) -> str:
        number = re.sub(r',(?=\d{3})', '', number)

        try:
            numberified_number: float = float(number)
        except ValueError:
            return number

        if not math.isfinite(numberified_number):
            return number

        converted_number = float(numberified_number) if numberified_number != int(numberified_number) else int(numberified_number)
        return str(converted_number)

    def clean_response(self, response: str):
        response = clean_text(response)
        response = response.translate(CLEANING_TABLE)
        response = collapes_spaces(response)

        # NormalizeAnswer always preserves sup,sub regardless of supportsScriptsToolbar
        response = self.clean_tags(response, ('sub', 'sup'))

        if not self.is_case_sensitive:
            response = response.lower()

        for ignored_char in sorted(self.ignored_chars, key=len, reverse=True):
            if ignored_char:
                target = ignored_char if self.is_case_sensitive else ignored_char.lower()
                response = response.replace(target, '')

        response = self.fix_numbers(response)
        return response

    def type(self, response: str):
        if not self.is_valid_response(response):
            raise ValueError("This response is too long.")

        self.response = self.clean_response(response)
        response_soup = BeautifulSoup(self.response, features='lxml').body
        if self.tag and response_soup:
            self.tag.clear()
            for node in list(response_soup.contents):
                self.tag.append(node)

        return response

    @property
    def is_correct(self):
        if self.response is None:
            return False
        return any(self.clean_response(answer) == self.response for answer in self.correct_answers)

class AnswerTextTag(Tag):
    def set_textbox(self, answer_textbox: AnswerTextbox):
        self.answer_textbox: AnswerTextbox = answer_textbox
        self.answer_textbox.tag = self

    def type(self, text: str):
        self.answer_textbox.type(text)
        return text

#============================== IT-DD ============================#
#

BLANKABLE_INT = Annotated[int|None, BeforeValidator(lambda x: int(x) if x else None)]

class DragDropToken(SABISBaseModel):
    id: str = wire('P_ID')
    type_name: str = wire('P_Type')
    type_code: str = wire('P_TypeCode')
    type_id: str = wire('P_TypeId')

    data_type: str = wire('P_DragDropType')
    content: str = wire('P_Content')
    image_path: str = wire('P_ImagePath')

    thumbnail_width: BLANKABLE_INT = wire('P_ThumbnailWidth')
    thumbnail_height: BLANKABLE_INT = wire('P_ThumbnailHeight')

    required_width: BLANKABLE_INT = wire('P_RequiredWidth')
    required_height: BLANKABLE_INT = wire('P_RequiredHeight')

    weight: float = wire('P_Weight')

    def get_image_size(self, field: str):
        if field == 'required':
            width = self.required_width if self.required_width else self.thumbnail_width
            height = self.required_height if self.required_height else self.thumbnail_height
        else:
            width = self.thumbnail_width if self.thumbnail_width else self.required_width
            height = self.thumbnail_height if self.thumbnail_height else self.required_height

        return width, height

    def to_html(self, image_field: str = 'required') -> str:
        if self.data_type == 'DDText':
            return self.content
        elif self.data_type == 'DDImage':
            width, height = self.get_image_size(image_field)
            return f'<img src="{self.image_path}" width="{width}" height="{height}"/>'
        else:
            raise ValueError(self.data_type)

    def to_tray_html(self):
        return f'<div id="drag_{self.id}">{self.to_html('thumbnail')}</div>'

def _dict_values_or_list(x):
    return list(x.values()) if isinstance(x, dict) else x

class DragDropCollection(SABISBaseModel):
    tokens: Annotated[QuerySet[DragDropToken], BeforeValidator(_dict_values_or_list)] = wire('P_DragDropObjects', default_factory = QuerySet)
    working_tray: Annotated[QuerySet[DragDropToken], BeforeValidator(_dict_values_or_list)] = wire('P_DragDropObjects', default_factory = QuerySet)
    tags: QuerySet[DragDropZoneTag] = Field(default_factory = QuerySet, exclude = True)

    use_once: bool = wire('P_UseOnce', False)

    @property
    def is_blank(self):
        return len(self.tokens) == 0

    @property
    def is_empty(self):
        return len(self.working_tray) == 0

    @override
    @classmethod
    def from_dict(cls, data: dict):
        obj = super().from_dict(data)
        obj.working_tray = QuerySet(obj.tokens)
        return obj

    def fill_tag(self, tag: DragDropZoneTag, token: int|DragDropToken):
        if isinstance(token, DragDropToken):
            index = self.working_tray.index(token)
        else:
            index = token

        if self.use_once:
            tag.selected_dragdrop = self.working_tray.pop(index)
        else:
            tag.selected_dragdrop = self.working_tray[index]

        tag['dropedObjectId'] = tag.selected_dragdrop.id
        contents = tag.selected_dragdrop.to_html('required')
        contents_soup = BeautifulSoup(contents, features='lxml').body

        tag.clear()
        if contents_soup:
            for node in list(contents_soup.contents):
                tag.append(node)
        return tag

    def reset(self):
        for tag in self.tags:
            tag.selected_dragdrop = None
            tag.attrs.pop('dropedObjectId', None)
            tag.clear()
        self.working_tray = QuerySet(self.tokens)

    def to_tray_html(self):
        return ' '.join(token.to_tray_html() for token in self.tokens)


class DragDropZoneTag(Tag):
    def set_dragdrop_collection(self, drag_dropcollection: DragDropCollection):
        self.dragdrop_collection: DragDropCollection = drag_dropcollection
        self.selected_dragdrop: None|DragDropToken = None
        drag_dropcollection.tags.append(self)

    def fill(self, token: int|DragDropToken):
        self.dragdrop_collection.fill_tag(self, token)

    @property
    def correct_token(self):
        target_id = self.get('objectid') or self.get('id')
        return self.dragdrop_collection.tokens.get(id = target_id)

    def reset(self):
        if self.selected_dragdrop is not None and self.dragdrop_collection.use_once:
            self.dragdrop_collection.working_tray.append(self.selected_dragdrop)
        self.selected_dragdrop = None
        self.attrs.pop('dropedObjectId', None)
        self.clear()

#====================================================================#


def parse_soup(html: str, textboxes: QuerySet[AnswerTextbox], dragdrop_collection: DragDropCollection):
    soup = BeautifulSoup(html, features='lxml').body
    if soup is None:
        soup = BeautifulSoup('', features='lxml')
    elif len(soup.contents) == 1 and isinstance(soup.contents[0], Tag):
        soup = soup.contents[0]

    for answer_tag in soup.find_all('span', class_='wi-response'):
        my_textbox = textboxes.get(id=answer_tag.get('id'))
        answer_tag.__class__ = AnswerTextTag
        answer_tag.set_textbox(my_textbox)

    for drag_drop_tag in soup.find_all('span', class_ = 'wi-dragdrop'):
        drag_drop_tag.__class__ = DragDropZoneTag
        drag_drop_tag.set_dragdrop_collection(dragdrop_collection)

    return soup

class InteractiveTextComponent(Component):
    given_content: Annotated[str, BeforeValidator(clean_text)] = wire('P_GivenContent')
    answer_content: Annotated[str, BeforeValidator(clean_text)] = wire('P_AnswerContent')
    content: Annotated[str, BeforeValidator(clean_text)] = wire('P_Content')

    textboxes: Annotated[QuerySet[AnswerTextbox], BeforeValidator(_dict_values_or_list)] = wire('P_OpenResponseCollection', default_factory=QuerySet)
    dragdrop_collection: DragDropCollection = wire('P_DragDropCollection')

    annotated_content: BeautifulSoup|None = None

    @property
    @override
    def supports_values(self):
        return True

    @property
    @override
    def max_weight(self) -> float:
        total = sum(float(tb.weight) for tb in self.textboxes)
        for tag in self.dragdrop_collection.tags:
            try:
                total += float(tag.correct_token.weight)
            except Exception:
                pass
        return total

    @classmethod
    @override
    def from_dict(cls, data: dict, parent_question: QuestionT):
        obj = super().from_dict(data, parent_question = parent_question)
        obj.annotated_content = parse_soup(obj.content, obj.textboxes, obj.dragdrop_collection)
        return obj

    @override
    def to_html(self):
        return self.to_internal_html() + str(self.annotated_content)

    def to_internal_html(self):
        return self.given_content + self.dragdrop_collection.to_tray_html()

    @override
    def to_markdown(self, show_answer_key: bool = True):
        converter = SABISMarkdownConverter(
            show_answer_key = show_answer_key,
            image_handler = self.markdown_image_handler
        )

        before_markdown = converter.convert(self.to_internal_html()).strip()
        annotated = converter.convert_soup(self.annotated_content).strip()
        return '\n\n'.join((before_markdown, annotated))
