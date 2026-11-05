from __future__ import annotations

from datetime import datetime
from typing import Any, Self

from pydantic import AliasChoices, BaseModel, Field
from .oop import NulledDatetime, wire, RegisteredModel, SABISBaseModel


class WeekendData(SABISBaseModel):
    first_day: int = wire("Day1")
    second_day: int = wire("Day2")
    school_start_day: int = wire("StartDay")

    def is_weekend(self, dt: datetime) -> bool:
        return dt.isoweekday() in (self.first_day, self.second_day)


class Week(RegisteredModel):
    term_number: int = wire("Term")
    week_number: int = Field(
        validation_alias = AliasChoices("TermWeek", "WeekNumber"),
        serialization_alias = "TermWeek",
    )
    start: NulledDatetime = wire("From", None)
    end: NulledDatetime = wire("To", None)
    academic_year: str | None = wire("AcademicYear", None)
    weekend: WeekendData | None = wire("Weekend", None)

    @classmethod
    def get_identifier(cls, instance: Self):
        return (instance.term_number, instance.week_number)

    def is_weekend(self, dt: datetime) -> bool | None:
        if self.weekend is not None:
            return self.weekend.is_weekend(dt)
        return None

    def __repr__(self) -> str:
        return f"<Term {self.term_number} Week {self.week_number}>"

class SubSubject(SABISBaseModel):
    name: str|None = wire("Name")
    id: int|None = wire("SubSubjectId")


class Subject(RegisteredModel):
    name: str = wire("Name")
    code: str = wire("Code")
    id: int | None = wire("CoreSubjectId", None)

    sub_subject: SubSubject | None = None

    @classmethod
    def from_document_dict(cls, data: dict) -> Subject:
        sub_subject_id, sub_subject_name = data.get('SubSubjectId', None), data.get('Name', None)
        if sub_subject_id in [None, 0, ] or sub_subject_name in [None, '']:
            sub_subject = None
        else:
            sub_subject = SubSubject(id = sub_subject_id, name = sub_subject_name)

        subject = data.get("Subject")
        name, code, id = subject.get("Name"), subject.get("Code"), subject.get("CoreSubjectId", None)

        new_model = cls.model_validate({"name": name, "code": code, "id": id, "sub_subject": sub_subject})
        return cls.register(new_model)

    @classmethod
    def get_identifier(cls, instance: Self) -> Any:
        sub_subject_id = instance.sub_subject.id if instance.sub_subject else None
        return (instance.code, sub_subject_id)
