from __future__ import annotations
from collections.abc import Iterable
from typing import Annotated, Any, override

from ..markdown_converter import SABISMarkdownConverter

from ..student_answer import ComponentResults, ElementData, SubpartsData
from .component import Component, PartSettings
from ..decode_utils import clean_text
from ...oop import QuerySet, wire, SABISBaseModel
from pydantic import BeforeValidator, Field


def parse_float(value: Any) -> float:
    if value is None or value == "":
        return 0.0
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


class Choice(SABISBaseModel):
    html_id: str = wire('P_ID')
    correct: bool = wire('P_IsAnswerKey')
    content: Annotated[str, BeforeValidator(clean_text)] = wire('P_Content')
    weight: Annotated[float, BeforeValidator(parse_float)] = wire('P_Weight', 0.0)

    def to_html(self):
        return f'<div class="MCChoiceContentHolder" id="{self.html_id}">{self.content}</div>'

    def element_data(self, correct: bool | None = None, weight: int|float|None = None):
        is_correct = self.correct if correct is None else correct
        parsed_weight = (self.weight if is_correct else 0.0) if weight is None else float(weight)
        return ElementData(
            correct = is_correct,
            current_earned_weight = parsed_weight if is_correct else 0.0,
            disabled = False,
            earned_weight_at_original = parsed_weight if is_correct else 0.0,
            total_earned_weight = parsed_weight if is_correct else 0.0,
            type_code = "MC"
        )


class MultipleChoiceComponent(Component):
    given_content: Annotated[str, BeforeValidator(clean_text)] = wire('P_GivenContent')
    shuffled: bool = wire('P_ShuffleInPreview', False)
    choices: QuerySet[Choice] = wire('P_ChoicesCollection')
    part_settings: PartSettings = wire('PartSettings')
    correct_answer_indexes: set[int] = wire('P_AnswersList', default_factory=set)
    ordered_choice_indexes: list[int] = Field(validation_alias='OrderedChoicesCollection', default_factory=list)

    weight: Annotated[float, BeforeValidator(parse_float)] = wire('P_Weight', 0.0)
    answering_time: Annotated[float, BeforeValidator(parse_float)] = wire('P_AnsweringTime', 0.0)

    selected_indexes: set[int] = Field(default_factory=set, exclude=True)

    @override
    def parse(self):
        if not self.correct_answer_indexes:
            self.correct_answer_indexes = {
                idx for idx, choice in enumerate(self.choices) if choice.correct
            }

    @property
    @override
    def supports_values(self):
        return True

    @property
    @override
    def max_weight(self) -> float:
        if self.part_settings.correction_credit_rule == "full":
            return float(self.weight)
        return sum(float(choice.weight) for choice in self.choices if choice.correct)

    @property
    def is_answered(self):
        return len(self.selected_indexes) > 0

    @property
    def is_selectable(self):
        if len(self.selected_indexes) < len(self.correct_answer_indexes):
            return True
        return not self.part_settings.restricted_answer

    def select(self, choices: int|Iterable[int]|Choice|Iterable[Choice], auto_coerce: bool = True):
        if isinstance(choices, Choice):
            index = self.choices.index(choices)
            fixed_choice_indexes: list[int] = [index]
        elif isinstance(choices, int) and not isinstance(choices, bool):
            fixed_choice_indexes = [choices]
        elif isinstance(choices, Iterable) and not isinstance(choices, (str, bytes)):
            items = list(choices)
            if not items:
                return
            first = items[0]
            if isinstance(first, Choice):
                fixed_choice_indexes = [self.choices.index(choice) for choice in items]
            elif isinstance(first, int) and not isinstance(first, bool):
                fixed_choice_indexes = items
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
    def result(self):
        missing_answers = self.correct_answer_indexes.difference(self.selected_indexes)

        correct = (
            len(missing_answers) == 0
            and len(self.selected_indexes) == len(self.correct_answer_indexes)
        )

        if self.part_settings.correction_credit_rule == "full":
            earned_weight = float(self.weight) if correct else 0.0
            part_data = SubpartsData([
                ElementData(
                    correct = correct,
                    current_earned_weight = earned_weight,
                    earned_weight_at_original = earned_weight,
                    total_earned_weight = earned_weight,
                    disabled = False,
                    type_code = "MC"
                )
            ])
        else:
            part_data = SubpartsData([
                self.choices[index].element_data(correct = index in self.selected_indexes)
                for index in sorted(self.correct_answer_indexes)
            ])

        return ComponentResults(
            component_id = self.html_id,
            component_data = part_data,
            component_parent_id = self.parent_html_id,
            component_type = self.type_name,
            is_answered = self.is_answered,
            is_submitted = False,
            is_correct = int(correct),
            student_answer = {
                "studentSelection": sorted(self.selected_indexes),
                "OrderedChoices": self.ordered_choice_indexes,
            }
        )

    @override
    def to_html(self):
        choice_htmls = ''.join(choice.to_html() for choice in self.choices)
        return f'<div class="MCMain"><div class="MCParentHolder" id="{self.html_id}">{self.given_content}</div></div>{choice_htmls}'

    @override
    def to_markdown(self, show_answer_key: bool = True):
        htmls = f"{self.given_content}\n"

        for choice in self.choices:
            htmls += "["
            if choice.correct and show_answer_key:
                htmls += 'X'
            else:
                htmls += ' '
            htmls += '] '
            htmls += choice.to_html().strip() + "\n"

        return SABISMarkdownConverter(image_handler = self.markdown_image_handler).convert(htmls).strip()

    @override
    def set_result(self, initial_result: ComponentResults):
        student_answer = initial_result.student_answer
        if not student_answer:
            return

        student_selection = student_answer.get('studentSelection')
        if student_selection:
            self.selected_indexes.update(student_selection)
