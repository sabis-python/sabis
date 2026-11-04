from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict

from .utils import require_not_empty_dict, wire

_CONFIG = ConfigDict(
    extra="allow",
    frozen=True,
    populate_by_name=True,
    coerce_numbers_to_str=True,  # tolerate numeric StudentNumber etc.
)


class Name(BaseModel):
    model_config = _CONFIG

    title: str | None = None
    full: str
    first: str
    middle: str
    last: str


class Grade(BaseModel):
    model_config = _CONFIG

    number: str
    level: str
    section: str


class Gender(Enum):
    FEMALE = 1
    MALE = 2

    def __repr__(self) -> str:
        return self.name


class School(BaseModel):
    model_config = _CONFIG

    id: str = wire("SchoolId")
    code: str = wire("SchoolCode")
    long_name: str = wire("SchoolLongName", "")
    short_name: str = wire("SchoolShortName", "")

    @classmethod
    def from_dict(cls, data: dict) -> School:
        require_not_empty_dict(data, cls)
        return cls.model_validate(data)


class Identifiers(BaseModel):
    """These are technical identifiers that most people won't care about."""

    model_config = _CONFIG

    unique_id: str
    account_id: str
    mapped_account_id: str
    school_user_id: str


class SDPLaterData(BaseModel):
    """The /api/account payload, parsed the same way as the original dataclass."""

    model_config = _CONFIG

    username: str

    name: Name
    grade: Grade
    gender: Gender
    school: School
    identifier: Identifiers

    academic_year: str

    student_number: str
    parent_number: str
    email: str | None

    parent_name: str
    user_creator: str
    creation_time: datetime
    modification_time: datetime

    @classmethod
    def from_dict(cls, data: dict) -> SDPLaterData:
        require_not_empty_dict(data, cls)

        data_copy = dict(data)
        try:
            return cls(
                username = data_copy.pop('UserName'),
                name = Name(
                    title = data_copy.pop('Title', None),
                    full = data_copy.pop('FullName'),
                    first = data_copy.pop('FirstName'),
                    middle = data_copy.pop('MiddleName'),
                    last = data_copy.pop('FamilyName')
                ),
                grade = Grade(
                    number = data_copy.pop('StudentGrade'),
                    level = data_copy.pop('StudentLevel'),
                    section = data_copy.pop('StudentSection')
                ),
                gender = Gender(data_copy.pop('UserGender')),
                school = School.from_dict(data_copy.pop('School')),
                identifier = Identifiers(
                    unique_id = data_copy.pop('UniqueId'),
                    account_id = data_copy.pop('AccountId'),
                    mapped_account_id = data_copy.pop('MappedAccountId'),
                    school_user_id = data_copy.pop('SchoolUserId')
                ),
                academic_year = data_copy.pop('AcademicYear'),
                student_number = data_copy.pop('StudentNumber'),
                parent_number = data_copy.pop('ParentNumber'),
                parent_name = data_copy.pop('ParentName'),
                email = data_copy.pop('SabisEmail'),
                user_creator = data_copy.pop('CreatedUser'),
                creation_time = data_copy.pop('DateCreated'),
                modification_time = data_copy.pop('DateModified'),
                **data_copy
            )
        except KeyError as e:
            raise KeyError(f'{e.args} = remaining: {data_copy}') from None

    def to_dict(self) -> dict[str, Any]:
        """Plain json-mode dump for debugging (field names, not wire keys)."""
        return self.model_dump(mode="json")
