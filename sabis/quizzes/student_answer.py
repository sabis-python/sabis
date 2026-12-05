from pydantic import Field, computed_field
from typing import Any, override

from ..oop import SABISBaseModel, wire
from dataclasses import dataclass
import json

WRONG_FEEDBACK = "<font color=Red>Incorrect Answer(s)! <span class='wrongMark'>✘</span></font>"
CORRECT_FEEDBACK = "<font color=Green> Correct Answer(s)!<span class='checkmark'>✔</span></font>"

@dataclass
class ElementData:
    correct: bool
    """Is element correct?"""

    current_earned_weight: float
    """Earned Weight in Current Phase (Original/Retake)"""

    total_earned_weight: float
    """Earned Weight in All Phases (Original + Retake(s))"""

    earned_weight_at_original: float
    """Earned Weight in Current Phase without Retake Multiplier"""

    disabled: bool
    """Is element disabled?"""

    type_code: str
    """The element's type code."""

    @property
    def correct_as_num(self):
        return int(self.correct)

@dataclass
class SubpartsData:
    _elements: list[ElementData]

    def get(self, attr: str, detailed: bool):
        if detailed:
            return [getattr(element, attr) for element in self._elements]

        if attr == "correct":
            return bool(self._elements) and all(getattr(element, attr) for element in self._elements)
        elif attr in ["current_earned_weight", "total_earned_weight", "earned_weight_at_original"]:
            return sum(getattr(element, attr) for element in self._elements)
        elif attr not in dir(ElementData):
            raise KeyError(f"This key doesn't exist: {attr}")
        else:
            raise Exception(f"This key doesn't support undetailed getting: {attr}")

    @property
    def feedback(self):
        return CORRECT_FEEDBACK if self.get('correct', detailed=False) else WRONG_FEEDBACK

@dataclass
class PartData(ElementData):
    def get(self, attr: str, detailed = None):
        return getattr(self, attr)

    @property
    def feedback(self):
        return CORRECT_FEEDBACK if self.correct else WRONG_FEEDBACK

# === === === === === === === # Parts Results # === === === === === === === === #
class ComponentResults(SABISBaseModel):
    component_id: str = wire('LoadedPart')
    component_type: str = wire('ComponentType')
    component_parent_id: str|None = wire('P_ParentComponentID', None, exclude_if = lambda x: x is None)

    is_submitted: bool = wire('Submitted')
    student_answer: Any = wire('StudentAnswer')

    component_data: PartData|SubpartsData|None = Field(exclude=True)

    retake_index: int = wire('PartRetakeIndex', -1)
    visited_retake_ids: list[str] = wire('VisitedRetakes', default_factory=list)
    retake_list_iteration: int = wire('RetakeListIteration', -1)
    retake_student_answer: list[Any] = wire('RetakeStudentAnswer', default_factory=list)

    is_answered: bool = wire('Answered')
    is_correct: int = wire('Correct')

    @override
    def to_dict(self, index: int):
        original = super().to_dict()
        original['Index'] = index
        return original

    @override
    @classmethod
    def from_dict(cls, data: dict, component_data: PartData|SubpartsData):
        return super().from_dict(data, component_data = component_data)
# === === === === === === === # Student Answer # === === === === === === === === #

def element_field(alias: str, attr: str, *, detailed: bool = False, return_type) -> Any:
    """Factory to generate a Pydantic computed_field forwarding to elements_get_attr."""
    @computed_field(alias=alias, return_type = return_type)
    @property
    def _prop(self):
        return self.elements_get_attr(attr, detailed=detailed)
    return _prop

class StudentAnswer(SABISBaseModel):
    """An object to represent StudentAnswer, an object returned from filepaths and filled with answers"""

    @computed_field(alias="Correct")
    @property
    def is_correct(self) -> bool:
        """ If all parts of the question were answered correctly (after or before retake)"""
        parts = self.undetailed_parts_correct
        return bool(parts) and sum(parts) == len(parts)

    @computed_field(alias="QuestionAnswered")
    @property
    def is_question_answered(self) -> bool:
        """ If any enabled part of the question was answered at all."""
        enabled = [result for result in self.component_results if not result.is_submitted]
        answered_enabled = sum(1 for result in enabled if result.is_answered)
        return self.component_count >= 1 and 0 < answered_enabled <= len(enabled)

    @computed_field(alias="HalfAnswered")
    @property
    def is_half_answered(self) -> bool:
        """ If any enabled part of the question was answered, as long as not all enabled parts were answered."""
        enabled = [result for result in self.component_results if not result.is_submitted]
        answered_enabled = sum(1 for result in enabled if result.is_answered)
        return self.component_count > 1 and 0 < answered_enabled < len(enabled)

    @property
    def is_partially_answered(self) -> bool:
        """Matches online-quiz-navigation.js PartiallyAnswered calculation."""
        if self.is_half_answered:
            return True
        if not self.is_question_answered or self.is_correct:
            return False
        for part in self.detailed_parts_correct:
            if isinstance(part, list):
                if any(item == 1 for item in part):
                    return True
            elif part == 1:
                return True
        return False

    component_count: int = wire("NumberOfParts")
    """ The Number of components in a question."""

    question_number: str = wire("_Number")
    """ The question's number. """

    component_results: list[ComponentResults] = Field(exclude=True)
    """Component Results with embedded partsdata and subpartsdata"""

    retakes_weight: list[dict[str, Any]] = wire("RetakesWeight", default_factory = list)

    @computed_field(alias="PartsResults")
    @property
    def parts_results(self) -> dict[str, Any]:
        """ The elements in question results."""
        return {component_result.component_id: component_result.to_dict(index) for index, component_result in enumerate(self.component_results)}


    @property
    def elements(self) -> list[PartData|SubpartsData]:
        """ The elements in question results."""
        return [component.component_data for component in self.component_results if component.component_data is not None]


    detailed_parts_correct = element_field("PartsDetailedCorrection", "correct_as_num", detailed=True, return_type=list[int|list[int]])

    undetailed_current_weight_at_original = element_field("PartsWeight", "earned_weight_at_original", return_type=list[float])
    detailed_current_weight_at_original = element_field("PartsDetailedWeight", "earned_weight_at_original", detailed=True, return_type=list[float|list[float]])

    undetailed_total_weight = element_field("PartsWeightCalculated", "total_earned_weight", return_type=list[float])
    detailed_total_weight = element_field("PartsDetailedWeightCalculated", "total_earned_weight", detailed=True, return_type=list[float|list[float]])

    undetailed_current_parts_weight = element_field("PartsPhaseWeight", "current_earned_weight", return_type=list[float])
    detailed_current_parts_weight = element_field("PartsDetailedPhaseWeight", "current_earned_weight", detailed=True, return_type=list[float|list[float]])

    disabled_parts = element_field("DisabledPartsDetailed", "disabled", detailed=True, return_type=list[bool|list[bool]])
    parts_type_code = element_field("PartsTypeCode", "type_code", detailed=True, return_type = list[str|list[str]])

    def elements_get_attr(self, attr: str, detailed: bool):
        return [element.get(attr, detailed = detailed) for element in self.elements]

    @computed_field(alias="TotalCorrectAnswersWeight")
    @property
    def current_answers_weight(self) -> float:
        return sum(self.undetailed_current_weight_at_original)

    @computed_field(alias="TotalCorrectAnswersWeightCalculated")
    @property
    def total_answers_weight(self) -> float:
        return sum(self.undetailed_total_weight)

    @computed_field(alias="Feedback")
    @property
    def feedback(self) -> str:
        if self.is_correct:
            return CORRECT_FEEDBACK
        has_any_correct = any(
            bool(element.get('correct', detailed=False))
            or (isinstance(element, SubpartsData) and any(el.correct for el in element._elements))
            for element in self.elements
        )
        if has_any_correct:
            return "<br/>".join(element.feedback for element in self.elements)
        return WRONG_FEEDBACK

    @computed_field(alias="PartsCorrection")
    @property
    def undetailed_parts_correct(self) -> list[int]:
        return [int(element.get('correct', detailed = False)) for element in self.elements]


    @classmethod
    def from_dict(cls, data: dict):

        parts_data = []
        for (corrects, current_weights_at_original, current_weights, total_weights, disableds, type_codes) in zip(
            data['PartsDetailedCorrection'], data['PartsDetailedWeight'], data['PartsDetailedPhaseWeight'], data['PartsDetailedWeightCalculated'],
            data['DisabledPartsDetailed'], data['PartsTypeCode']
        ):
            if isinstance(corrects, list):
                obj = SubpartsData([])
                for correct, current_weight_at_original, current_weight, total_weight, disabled, type_code in zip(
                    corrects, current_weights_at_original, current_weights, total_weights, disableds, type_codes
                ):
                    obj._elements.append(ElementData(
                        correct = bool(correct),
                        earned_weight_at_original = current_weight_at_original,
                        current_earned_weight = current_weight,
                        total_earned_weight = total_weight,
                        disabled = disabled == 1,
                        type_code = type_code,
                    ))

            else:
                obj = PartData(
                    correct = bool(corrects),
                    current_earned_weight = current_weights,
                    disabled = disableds == 1,
                    earned_weight_at_original = current_weights_at_original,
                    total_earned_weight = total_weights,
                    type_code = type_codes
                )

            parts_data.append(obj)

        results = []
        for (html_id, component_result), part_data in zip(data['PartsResults'].items(), parts_data, strict= True):
            obj = ComponentResults.from_dict(component_result, component_data = part_data)
            results.append(obj)

        return cls(
            component_count = data['NumberOfParts'],
            question_number = data['_Number'],
            retakes_weight = data['RetakesWeight'],
            component_results = results
        )

    @classmethod
    def from_json(cls, json_str: str):
        return cls.from_dict(json.loads(json_str))
