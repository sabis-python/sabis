from __future__ import annotations
from collections.abc import Iterable, Iterator
from typing import Annotated

from ..markdown_converter import SABISMarkdownConverter

from .component import Component, PartSettings
from .response import ComponentResponse, PartResponse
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
        if self.part_settings.correction_credit_rule == "full":
            return self.weight
        else:
            return sum(choice.weight for choice in self.choices)

    @property
    def is_answered(self):
        return len(self.selected_indexes) > 0

    @property
    def is_selectable(self):
        if len(self.selected_indexes) < len(self.correct_answer_indexes):
            return True

        # Selected answers <= Correct answers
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

    @property
    def component_result(self):
        wrong_or_missing_answers = self.correct_answer_indexes.symmetric_difference(self.selected_indexes)
        missing_answers = self.correct_answer_indexes.difference(self.selected_indexes)
        selected_correct_answers = self.correct_answer_indexes.intersection(self.selected_indexes)
        if self.part_settings.correction_credit_rule == "full":
            correct = len(wrong_or_missing_answers) == 0
            correct_weight = self.total_weight
        else: # Partial
            correct = len(missing_answers) == 0
            correct_weight = sum(self.choices[index].weight for index in selected_correct_answers)

        return ComponentResponse(
            component_id = self.html_id,
            component_typecode = self.type_code,
            parent_id = self.parent_html_id,
            part_evaluation = [PartResponse(weight = correct_weight, correct = correct, type_code = self.type_code, disable = False)],
            student_answer = {
                "ComponentType": self.type_name,
                "Correct": int(correct),
                "Submitted": False,
                "LoadedPart": self.html_id,
                "Answered": self.is_answered,
                "PartRetakeIndex": -1,
                "RetakeListIteration": 0,
                "StudentAnswer": {
                    "studentSelection" : list(self.selected_indexes),
                    "OrderedChoices": self.ordered_choice_indexes,
                },
                "VisitedRetakes": [],
                "RetakeStudentAnswer": [],
            },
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
