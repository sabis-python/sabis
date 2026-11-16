from dataclasses import dataclass
from typing import Any

@dataclass
class PartResponse:
    weight: float
    type_code: str
    correct: bool

    disable: bool = False

@dataclass
class ComponentResponse:
    component_id: str
    component_typecode: str
    parent_id: str

    part_evaluation: list[PartResponse]|PartResponse
    student_answer: Any
