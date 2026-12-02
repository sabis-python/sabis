from __future__ import annotations
import json

from bs4 import BeautifulSoup
from dataclasses import dataclass

from sabis.quizzes.student_answer import StudentAnswer
from ..oop import QuerySet, QuestionT
from enum import StrEnum
from .components import component_factory, Component
from .decode_utils import clean_text

class Direction(StrEnum):
    LTR = "ltr"
    RTL = "rtl"

@dataclass(frozen = True)
class Version:
    number: int
    type: int

    folder_id: str
    title: str
    direction: Direction

    language_id: int
    language_name: str

    total_time: float
    parts_dependent: bool
    step_by_step: bool
    excluded_chars: str|None = None
    theme_id: bool|None = None


def decode_versions_xml(content: bytes) -> tuple[str, int, QuerySet[Version]]:
    text = content.decode("utf-8-sig")
    soup = BeautifulSoup(text, features = 'xml')

    header = soup.find('QuestionHeader')
    description = clean_text(header.find('qh_Description').string)
    question_type = int(header.find('qh_QuestionType').string)

    versions = []
    for version in soup.find_all('Version'):
        version_number = version.find('v_VersionNumber').string
        version_type = version.find('v_VersionType').string

        folder_id = version.find('v_FolderId').string
        version_title = version.find('v_VersionTitle').string
        version_direction = Direction(version.find('v_VersionDirection').string)
        language_id = int(version.find('v_LanguageId').string)
        language_name = version.find('v_LanguageDescription').string
        total_time = float(version.find('v_TotalTime').string)
        parts_dependent = (version.find('v_PartsDependent').string.lower()) == "true"
        step_by_step = version.find('v_StepByStep').string

        versions.append(Version(
            number = version_number,
            type = version_type,
            folder_id = folder_id,
            title = version_title,
            direction = version_direction,
            language_id = language_id,
            language_name = language_name,
            total_time = total_time,
            parts_dependent = parts_dependent,
            step_by_step = step_by_step
        ))
    return (description,question_type, QuerySet(versions))

def decode_content_xml(content: bytes, parent_question: QuestionT) -> QuerySet[Component]:
    text = content.decode()
    soup = BeautifulSoup(text, features = 'xml')
    student_answer = parent_question.student_answer

    components = []
    for component in soup.find_all('Component'):
        data = json.loads(component.find('c_ComponentObject').string)
        components.append(component_factory(data, parent_question = parent_question, student_answer = student_answer))

    return QuerySet(components)
