from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator
from .utils import require_not_empty_dict, wire

_NULL_DATE = "0001-01-01T00:00:00"


class WeekendData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True)

    first_day: int = wire("Day1")
    second_day: int = wire("Day2")
    school_start_day: int = wire("StartDay")

    @classmethod
    def from_dict(cls, data: dict) -> WeekendData:
        require_not_empty_dict(data, cls)
        return cls.model_validate(data)

    def is_weekend(self, dt: datetime) -> bool:
        return dt.isoweekday() in (self.first_day, self.second_day)


class WeekData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    term_number: int = wire("Term")
    week_number: int = Field(
        validation_alias = AliasChoices("TermWeek", "WeekNumber"),
        serialization_alias = "TermWeek",
    )
    start: datetime | None = wire("From", None)
    end: datetime | None = wire("To", None)
    academic_year: str | None = wire("AcademicYear", None)
    weekend: WeekendData | None = wire("Weekend", None)

    @field_validator("start", "end", mode="before")
    @classmethod
    def _treat_null_epoch_as_none(cls, value: Any) -> Any:
        if value == _NULL_DATE:
            return None
        return value

    @classmethod
    def from_allweeks_dict(cls, data: dict) -> WeekData:
        require_not_empty_dict(data, cls)
        return cls.model_validate(data)

    @classmethod
    def from_doc_dict(cls, data: dict) -> WeekData:
        require_not_empty_dict(data, cls)
        return cls.model_validate(data)

    def is_weekend(self, dt: datetime) -> bool | None:
        if self.weekend is not None:
            return self.weekend.is_weekend(dt)
        return None

    def __repr__(self) -> str:
        return f"Term {self.term_number} Week {self.week_number}"

    def has_new_fields(self, other: WeekData) -> list[str]:
        assert self.term_number == other.term_number and self.week_number == other.week_number

        return [
            field_name
            for field_name in type(other).model_fields
            if getattr(other, field_name) is not None and getattr(self, field_name) is None
        ]


class Week:
    """Identity registry for WeekData, keyed by (term, week) as before."""

    _all_weeks: ClassVar[dict[tuple[int, int], WeekData]] = {}

    @classmethod
    def _copy_good_data(cls, new_week_data: WeekData) -> WeekData:
        identifier = (new_week_data.term_number, new_week_data.week_number)

        if identifier not in cls._all_weeks:
            cls._all_weeks[identifier] = new_week_data
            return new_week_data

        current_week_data = cls._all_weeks[identifier]

        for field_name in current_week_data.has_new_fields(new_week_data):
            setattr(current_week_data, field_name, getattr(new_week_data, field_name))

        return current_week_data

    @classmethod
    def from_allweeks_dict(cls, data: dict) -> WeekData:
        return cls._copy_good_data(WeekData.from_allweeks_dict(data))

    @classmethod
    def from_doc_dict(cls, data: dict) -> WeekData:
        return cls._copy_good_data(WeekData.from_doc_dict(data))

    @classmethod
    def clear_cache(cls) -> None:
        cls._all_weeks.clear()

class SubSubject(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    name: str|None = wire("Name")
    id: int|None = wire("SubSubjectId")


class SubjectData(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    name: str = wire("Name")
    code: str = wire("Code")
    id: int | None = wire("CoreSubjectId", None)

    sub_subject: SubSubject | None = None

    @classmethod
    def from_document_dict(cls, data: dict) -> SubjectData:
        require_not_empty_dict(data, cls)
        sub_subject_id, sub_subject_name = data.get('SubSubjectId', None), data.get('Name', None)
        if sub_subject_id in [None, 0, ] or sub_subject_name in [None, '']:
            sub_subject = None
        else:
            sub_subject = SubSubject(id = sub_subject_id, name = sub_subject_name)

        subject = data.get("Subject")
        name, code, id = subject.get("Name"), subject.get("Code"), subject.get("CoreSubjectId", None)

        return cls(name = name, code = code, id = id, sub_subject = sub_subject)

    def has_new_fields(self, other: SubjectData) -> list[str]:
        assert self.code == other.code

        return [
            field_name
            for field_name in type(other).model_fields
            if getattr(other, field_name) is not None and getattr(self, field_name) is None
        ]


class Subject:
    """Identity registry for SubjectData, keyed by subject code as before."""

    _all_subjects: ClassVar[dict[str, SubjectData]] = {}

    @classmethod
    def _copy_good_data(cls, new_subject_data: SubjectData) -> SubjectData:
        sub_subject_id = new_subject_data.sub_subject.id if new_subject_data.sub_subject else None
        identifier = (new_subject_data.code, sub_subject_id)

        if identifier not in cls._all_subjects:
            cls._all_subjects[identifier] = new_subject_data
            return new_subject_data

        current_subject_data = cls._all_subjects[identifier]

        for field_name in current_subject_data.has_new_fields(new_subject_data):
            setattr(current_subject_data, field_name, getattr(new_subject_data, field_name))

        return current_subject_data

    @classmethod
    def from_document_dict(cls, data: dict) -> SubjectData:
        return cls._copy_good_data(SubjectData.from_document_dict(data))

    @classmethod
    def clear_cache(cls) -> None:
        cls._all_subjects.clear()
