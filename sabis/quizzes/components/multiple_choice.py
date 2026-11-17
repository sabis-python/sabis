from __future__ import annotations
from collections.abc import Iterable, Iterator
from typing import Annotated, override

from ..markdown_converter import SABISMarkdownConverter

from .component import Component, PartSettings
from ..student_answer import ComponentResults, SubpartsData, ElementData
from ..decode_utils import clean_text
from ...oop import QuerySet, wire, SABISBaseModel
from pydantic import BeforeValidator, Field

class Choice(SABISBaseModel):
    html_id: str = wire('P_ID')
    correct: bool = wire('P_IsAnswerKey')
    content: Annotated[str, BeforeValidator(clean_text)] = wire('P_Content')
    weight: float = wire('P_Weight')

    def to_html(self):
        return f'<div class="MCChoiceContentHolder" id="{self.html_id}">{self.content}</div>'

    def element_data(self, is_selected: bool = True):
        return ElementData(
            correct = self.correct,
            earned_weight_at_original = self.weight if is_selected else 0,
            current_earned_weight = self.weight if is_selected else 0,
            total_earned_weight = self.weight if is_selected else 0,
            disabled = False,
            type_code = "MC"
        )


class MultipleChoiceComponent(Component):
    given_content: Annotated[str, BeforeValidator(clean_text)] = wire('P_GivenContent')
    shuffled: bool = wire('P_ShuffleInPreview')
    choices: QuerySet[Choice] = wire('P_ChoicesCollection')
    part_settings: PartSettings = wire('PartSettings')
    correct_answer_indexes: set[int] = wire('P_AnswersList')
    ordered_choice_indexes: list[int] = Field(validation_alias='OrderedChoicesCollection', default_factory=list)

    weight: float = wire('P_Weight')
    answering_time: float = wire('P_AnsweringTime')

    selected_indexes: set[int] = Field(default_factory=set, exclude=True)

    @property
    def total_weight(self):
        """Returns the total_weight of the question (Mirroring SDP code)."""
        if self.part_settings.correction_credit_rule == "full":
            return self.weight
        return sum(choice.weight for choice in self.choices)

    @property
    def is_answered(self):
        return len(self.selected_indexes) > 0

    @property
    def is_selectable(self):
        if len(self.selected_indexes) < len(self.correct_answer_indexes):
            return True
        return not self.part_settings.restricted_answer

    def select(self, choices: int|Iterator[int]|Choice|Iterable[Choice], auto_coerce: bool = True):
        if isinstance(choices, Choice):
            index = self.choices.index(choices)
            fixed_choice_indexes: list[int] = [index]
        elif isinstance(choices, int):
            fixed_choice_indexes = [choices]
        elif isinstance(choices, Iterator) and len(choices) < 1:
            return
        elif isinstance(choices, Iterator):
            first = next(choices)

            if isinstance(first, Choice):
                fixed_choice_indexes = [self.choices.index(choice) for choice in choices]
            elif isinstance(first, int):
                fixed_choice_indexes = list(choices)
            else:
                raise TypeError(f"Don't know what to do with this: {choices}")
        else:
            raise TypeError(f"Don't know what to do with this: {choices}")

        if self.is_selectable:
            self.selected_indexes.update(fixed_choice_indexes)
            return

        # Coercion
        if len(self.selected_indexes) == 1 and len(fixed_choice_indexes) == 1 and auto_coerce:
            self.selected_indexes = set(fixed_choice_indexes)
            return
        elif auto_coerce:
            raise ValueError(f"Too many indexes for coersion: {choices}")
        else:
            raise ValueError(f"Incorrect choices: {choices}")

    def clear(self):
        """Deselect everything (player: Reset)."""
        self.selected_indexes.clear()

    @property
    @override
    def result(self) -> ComponentResults:
        return ComponentResults(
            component_id = self.html_id,
            component_parent_id = self.parent_html_id,
            component_type = self.type_name,
            is_answered = self.is_answered,
            is_submitted = False,
            student_answer = {
                "studentSelection": list(self.selected_indexes),
                "OrderedChoices": self.ordered_choice_indexes
            },
            component_data = SubpartsData([
                ElementData()
                for index in
            ]),
        )


    # def to_html(self):
    #     choice_htmls = ''.join(choice.to_html() for choice in self.choices)
    #     result = f'<div class="MCMain"><div class="MCParentHolder" id="{self.html_id}">{self.given_content}</div></div>{choice_htmls}'
    #     print(result)
    #     return result

    # def to_markdown(self, show_answer_key: bool = True):
    #     htmls = f"{self.given_content}\n"

    #     for choice in self.choices:
    #         htmls += "["
    #         if choice.correct and show_answer_key:
    #             htmls += 'X'
    #         else:
    #             htmls += ' '
    #         htmls += '] '
    #         htmls += choice.to_html().strip()

    #     return SABISMarkdownConverter(image_handler = self.markdown_image_handler).convert(htmls)
