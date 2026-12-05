from __future__ import annotations
import json

from bs4 import BeautifulSoup
from dataclasses import dataclass

from ..oop import QuerySet, QuestionT
from enum import StrEnum
from .components import component_factory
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


def get_xml_tag_text(parent, tag_name: str, default: str | None = None) -> str | None:
    node = parent.find(tag_name)
    if node is None or node.string is None:
        return default
    return node.string


def _parse_xml_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() == "true"


def decode_versions_xml(content: bytes) -> tuple[str, int, QuerySet[Version]]:
    text = content.decode("utf-8-sig")
    soup = BeautifulSoup(text, features = 'xml')

    header = soup.find('QuestionHeader')
    description = clean_text(get_xml_tag_text(header, 'qh_Description', ''))
    question_type = int(get_xml_tag_text(header, 'qh_QuestionType', '0'))

    versions = []
    for version in soup.find_all('Version'):
        version_number = int(get_xml_tag_text(version, 'v_VersionNumber'))
        version_type = int(get_xml_tag_text(version, 'v_VersionType', '0'))

        folder_id = get_xml_tag_text(version, 'v_FolderId', 'QuestionFiles')
        version_title = get_xml_tag_text(version, 'v_VersionTitle', '')
        version_direction = Direction(get_xml_tag_text(version, 'v_VersionDirection', 'ltr'))
        language_id = int(get_xml_tag_text(version, 'v_LanguageId', '1'))
        language_name = get_xml_tag_text(version, 'v_LanguageDescription', '')
        total_time = float(get_xml_tag_text(version, 'v_TotalTime', '0'))
        parts_dependent = _parse_xml_bool(get_xml_tag_text(version, 'v_PartsDependent'), False)
        step_by_step = _parse_xml_bool(get_xml_tag_text(version, 'v_StepByStep'), False)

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
    text = content.decode("utf-8-sig")
    soup = BeautifulSoup(text, features = 'xml')
    student_answer = parent_question.student_answer

    components = []
    for component in soup.find_all('Component'):
        raw_obj = get_xml_tag_text(component, 'c_ComponentObject')
        if not raw_obj:
            continue
        data = json.loads(raw_obj)
        components.append(component_factory(data, parent_question = parent_question, student_answer = student_answer))

    return QuerySet(components)
