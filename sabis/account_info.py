from __future__ import annotations

from binascii import Error as PaddingError
import base64, json
from datetime import datetime
from enum import Enum
from typing import Self, override

from .oop import wire, SABISBaseModel
from .exceptions import SDPDataMissing, JWTFormatError

class Name(SABISBaseModel):
    title: str | None = None
    full: str
    first: str
    middle: str
    last: str


class Grade(SABISBaseModel):
    number: str
    level: str
    section: str


class Gender(Enum):
    UNKNOWN = 0
    FEMALE = 1
    MALE = 2

    def __repr__(self) -> str:
        return self.name


class School(SABISBaseModel):
    id: str = wire("SchoolId")
    code: str = wire("SchoolCode")
    long_name: str = wire("SchoolLongName", "")
    short_name: str = wire("SchoolShortName", "")

class Identifiers(SABISBaseModel):
    """These are technical identifiers that most people won't care about."""
    unique_id: str
    account_id: str
    mapped_account_id: str
    school_user_id: str

class SDPData(SABISBaseModel):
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

class SDPInitialData(SDPData):
    """The User Data extracted out of the JWT cookie in a nice Pydantic Model."""
    expiry_date: datetime

    @override
    @classmethod
    def from_dict(cls, data: dict[str, str]) -> Self:
        """Forms an SDPInitialData object from a dictionary"""
        if not data:
            raise ValueError("Input Dictionary to School must not be blank!")

        data_copy: dict[str, str] = data.copy()
        try:
            return cls(
                expiry_date = datetime.fromtimestamp(data_copy.pop('exp')),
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
                gender = Gender(int(data_copy.pop('gn'))),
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
                email = data_copy.pop('em', None),
                **data_copy
            )
        except KeyError as exec:
            raise SDPDataMissing(f'{exec.args} = remaining: {data_copy}') from None


    @classmethod
    def from_jwt_key(cls, jwt_token: str) -> Self:
        """Forms SDP Initial Data from a JWT Token
        Keyword arguments:
        ==================
        :param jwt_token: The JWT token as a string
        """
        segments = jwt_token.split('.')
        if len(segments) < 2:
           raise JWTFormatError("Too few segments in JWT tokens: must be more than 2")

        actual_data: str = segments[1]
        actual_data += '=' * (-len(actual_data) % 4) # Padding till multiple of 4

        try:
            decoded_data = base64.urlsafe_b64decode(actual_data).decode('utf-8')
            decoded_json: dict[str, str] = json.loads(decoded_data)
        except PaddingError as exec:
            raise JWTFormatError("Something went wrong in padding for Base64 conversion.") from exec
        except UnicodeDecodeError as exec:
            raise JWTFormatError("The decoded base64 segment is not in UTF-8 or decode problem.") from exec
        except json.JSONDecodeError as exec:
            raise JWTFormatError("The decoded base64 segment does not seem to be valid JSON or is empty.") from exec

        return cls.from_dict(decoded_json)


class SDPLaterData(SABISBaseModel):
    """The User Data request from the Sabis API in a nice Pydantic Model."""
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

    @override
    @classmethod
    def from_dict(cls, data: dict[str, str]) -> SDPLaterData:
        """Forms an SDPLaterData object from a dictionary"""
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
            raise SDPDataMissing(f'{e.args} = remaining: {data_copy}') from None
