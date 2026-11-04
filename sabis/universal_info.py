"""Pydantic drop-in replacement for universal_info.py.

Public surface is unchanged: WeekendData, WeekData, Week (registry) with the
same field names, classmethods and call signatures. Differences are internal:
pydantic validation, no manual dict copying, and two-way JSON
(from_dict(to_dict(x)) == x) via to_dict()/model_dump_json().
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator

_NULL_DATE = "0001-01-01T00:00:00"


def _require_dict(data: Any, cls: type) -> None:
    if not data:
        raise ValueError(f"Input Dictionary to {cls.__name__} must not be blank!")


def _split_known(data: dict, known: set[str]) -> tuple[dict, dict]:
    """Return (known keys, leftover keys) without mutating the input."""
    return (
        {k: v for k, v in data.items() if k in known},
        {k: v for k, v in data.items() if k not in known},
    )


class WeekendData(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")

    first_day: int = Field(validation_alias=AliasChoices("Day1"), serialization_alias="Day1")
    second_day: int = Field(validation_alias=AliasChoices("Day2"), serialization_alias="Day2")
    school_start_day: int = Field(
        validation_alias=AliasChoices("StartDay"), serialization_alias="StartDay"
    )

    @classmethod
    def from_dict(cls, data: dict) -> WeekendData:
        _require_dict(data, cls)
        return cls.model_validate(data)

    def is_weekend(self, dt: datetime) -> bool:
        return dt.isoweekday() in (self.first_day, self.second_day)

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(by_alias=True, mode="json")


class WeekData(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore", validate_assignment=True)

    term_number: int = Field(validation_alias=AliasChoices("Term"), serialization_alias="Term")
    week_number: int = Field(
        validation_alias=AliasChoices("TermWeek", "WeekNumber"),
        serialization_alias="TermWeek",
    )
    start: datetime | None = Field(
        None, validation_alias=AliasChoices("From"), serialization_alias="From"
    )
    end: datetime | None = Field(
        None, validation_alias=AliasChoices("To"), serialization_alias="To"
    )
    academic_year: str | None = Field(
        None, validation_alias=AliasChoices("AcademicYear"), serialization_alias="AcademicYear"
    )
    weekend: WeekendData | None = Field(
        None, validation_alias=AliasChoices("Weekend"), serialization_alias="Weekend"
    )
    extra_info: dict[str, Any] = Field(default_factory=dict, exclude=True, repr=False)

    @field_validator("start", "end", mode="before")
    @classmethod
    def _treat_null_epoch_as_none(cls, value: Any) -> Any:
        if value == _NULL_DATE:
            return None
        return value

    @classmethod
    def from_allweeks_dict(cls, data: dict) -> WeekData:
        _require_dict(data, cls)
        payload, extra = _split_known(
            data, {"From", "To", "Weekend", "AcademicYear", "Term", "TermWeek"}
        )
        return cls.model_validate({**payload, "extra_info": extra})

    @classmethod
    def from_doc_dict(cls, data: dict) -> WeekData:
        _require_dict(data, cls)
        payload, extra = _split_known(data, {"Term", "WeekNumber"})
        return cls.model_validate({**payload, "extra_info": extra})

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
            if field_name != "extra_info"
            and getattr(other, field_name) is not None
            and getattr(self, field_name) is None
        ]

    def to_dict(self) -> dict[str, Any]:
        data = self.model_dump(by_alias=True, mode="json")
        data.update(self.extra_info)
        return data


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


class SubjectData(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore", validate_assignment=True)

    name: str = Field(validation_alias=AliasChoices("Name"), serialization_alias="Name")
    code: str = Field(validation_alias=AliasChoices("Code"), serialization_alias="Code")
    id: int | None = Field(
        None,
        validation_alias=AliasChoices("CoreSubjectId"),
        serialization_alias="CoreSubjectId",
    )

    @classmethod
    def from_document_dict(cls, data: dict) -> SubjectData:
        _require_dict(data, cls)
        return cls.model_validate(data)

    def has_new_fields(self, other: SubjectData) -> list[str]:
        assert self.code == other.code

        return [
            field_name
            for field_name in type(other).model_fields
            if getattr(other, field_name) is not None and getattr(self, field_name) is None
        ]

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(by_alias=True, mode="json")


class Subject:
    """Identity registry for SubjectData, keyed by subject code as before."""

    _all_subjects: ClassVar[dict[str, SubjectData]] = {}

    @classmethod
    def _copy_good_data(cls, new_subject_data: SubjectData) -> SubjectData:
        identifier = new_subject_data.code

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
