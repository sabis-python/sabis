from dataclasses import dataclass
from typing import Any

@dataclass
class PartResponse:
    weight: float
    type_code: str

    disable: bool = False

@dataclass
class ComponentResponse:
    answered: bool

    component_id: str
    component_type: str
    parent_id: str

    part_evaluation: list[PartResponse]
    student_answer: Any

    submitted: bool = False
