from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


@dataclass(frozen = True, kw_only = True)
class Name:
    title: str|None = None

    full: str
    first: str
    middle: str
    last: str


@dataclass(frozen = True)
class Grade:
    number: str
    level: str
    section: str

class Gender(Enum):
    FEMALE = 1
    MALE = 2

    def __repr__(self):
        return self.name

@dataclass(frozen = True, kw_only = True)
class School:
    id: str
    code: str

    long_name: str|None = None
    short_name: str|None = None

    extra_info: dict[str, Any] = field(default_factory = dict, repr = False)

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            raise ValueError("Input Dictionary to School must not be blank!")

        data_copy = data.copy()

        return cls(
            id=data_copy.pop("SchoolId", None),
            code=data_copy.pop("SchoolCode", None),
            long_name=data_copy.pop("SchoolLongName", ""),
            short_name=data_copy.pop("SchoolShortName", ""),
            extra_info=data_copy
        )

@dataclass(frozen=True)
class Identifiers:
    """These are technical identifiers that most people won't care about."""
    unique_id: str
    account_id: str
    mapped_account_id: str
    school_user_id: str

@dataclass(frozen = True, kw_only = True)
class SDPData:
    username: str

    name: Name
    grade: Grade
    gender: Gender
    school: School
    identifier: Identifiers

    academic_year: str

    student_number: str
    parent_number: str
    email: str|None

    extra_info: dict[str, Any] = field(default_factory = dict, repr = False)

@dataclass(frozen = True)
class SDPInitialData(SDPData):
    expiry_date: datetime
    not_valid_before: datetime

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            raise ValueError("Input Dictionary to School must not be blank!")

        data_copy: dict = data.copy()

        return cls(
            expiry_date = datetime.fromtimestamp(data_copy.pop('exp')),
            not_valid_before = datetime.fromtimestamp(data_copy.pop('nbf')),
            username = data_copy.pop('name'),
            name = Name(
                title = '',
                full = data_copy.pop('fn'),
                first = data_copy.pop('fin'),
                middle = data_copy.pop('mn'),
                last = data_copy.pop('ln')
            ),
            grade = Grade(
                number = data_copy.pop('sg'),
                level = data_copy.pop('sl'),
                section = data_copy.pop('ss')
            ),
            gender = Gender(data_copy.pop('UserGender')),
            school = School(
                id = data_copy.pop('scid'),
                code = data_copy.pop('sc'),
            ),
            identifier = Identifiers(
                unique_id = data_copy.pop('sub'),
                account_id = data_copy.pop('aid'),
                mapped_account_id = data_copy.pop('maid'),
                school_user_id = data_copy.pop('scuid')
            ),
            academic_year = data_copy.pop('ay'),
            student_number = str(data_copy.pop('sn')),
            parent_number = data_copy.pop('pn'),
            email = data_copy.pop('em'),
            extra_info = data_copy
        )

@dataclass(frozen = True)
class SDPLaterData(SDPData):
    parent_name: str
    user_creator: str

    creation_time: datetime
    modification_time: datetime

    @classmethod
    def from_dict(cls, data: dict):
        if not data:
            raise ValueError("Input Dictionary to School must not be blank!")

        data_copy: dict = data.copy()
        try:
            return cls(
                username = data_copy.pop('UserName'),
                name = Name(
                    title = data_copy.pop('Title'),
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
                creation_time = datetime.fromisoformat(data_copy.pop('DateCreated')),
                modification_time = datetime.fromisoformat(data_copy.pop('DateModified')),
                extra_info = data_copy
            )
        except KeyError as e:
            raise KeyError(f'{e.args} = data_copy: {data_copy}')
    def to_dict(self):
        data = {
            'UserName': self.username,
            'Title': self.name.title, 'FullName': self.name.full, 'FirstName': self.name.first, 'MiddleName': self.name.middle, 'FamilyName': self.name.last,
            'StudentGrade': self.grade.number, 'StudentLevel': self.grade.level, 'StudentSection': self.grade.section,
            'UserGender': self.gender, 'School': self.school,
            'UniqueId': self.identifier.unique_id, 'AccountId': self.identifier.account_id, 'MappedAccountId': self.identifier.mapped_account_id,
            'SchoolUserId': self.identifier.school_user_id,
            'AcademicYear': self.academic_year, 'StudentNumber': self.student_number, 'SabisEmail': self.email, 'CreatedUser': self.user_creator,
            'ParentNumber': self.parent_number, 'ParentName': self.parent_name,
            'DateCreated': self.creation_time.isoformat('T', 'seconds'),
            'DateModified': self.modification_time.isoformat('T', 'seconds')
        }

        data.update(self.extra_info)
        return data
