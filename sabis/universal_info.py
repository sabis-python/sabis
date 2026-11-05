from __future__ import annotations

from datetime import datetime
from typing import Any, ClassVar, Self

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator
from .utils import require_not_empty_dict, wire

_NULL_DATE = "0001-01-01T00:00:00"

class RegisteredModel(BaseModel):
    # Class-level global registries per model type
    _registry: ClassVar[dict[Any, Any]] = {}
    registered_fields: ClassVar[None | list[str]] = None

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls._registry = {}

    @classmethod
    def get_identifier(cls, instance: Self) -> Any:
        """Override this in your models to return the unique key."""
        raise NotImplementedError

    @model_validator(mode='wrap')
    @classmethod
    def _auto_register(cls, data: Any, handler: ModelWrapValidatorHandler[Self]) -> Self:
        """Runs automatically after model_validate() or model_validate_json()."""
        self = handler(data)
        key = cls.get_identifier(self)
        if key is None:
            return self

        if key not in self._registry:
            self._registry[key] = self
            return self

        if self.__class__.registered_fields is None:
            self.__class__.registered_fields = type(self).model_fields

        # Merge new non-null fields into the existing cached instance
        existing = self._registry[key]
        for field in self.registered_fields:
            new_val = getattr(self, field)
            if new_val is not None and getattr(existing, field) is None:
                setattr(existing, field, new_val)

        return existing

    @classmethod
    def clear_cache(cls) -> None:
        cls._registry.clear()

    @classmethod
    def clear_cache(cls) -> None:
        cls._registry.clear()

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


class Week(RegisteredModel):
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
    def get_identifier(cls, instance: Self):
        return (instance.term_number, instance.week_number)

    @classmethod
    def from_dict(cls, data: dict) -> Week:
        require_not_empty_dict(data, cls)
        return cls.model_validate(data)

    def is_weekend(self, dt: datetime) -> bool | None:
        if self.weekend is not None:
            return self.weekend.is_weekend(dt)
        return None

    def __repr__(self) -> str:
        return f"Term {self.term_number} Week {self.week_number}"

class SubSubject(BaseModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    name: str|None = wire("Name")
    id: int|None = wire("SubSubjectId")


class Subject(RegisteredModel):
    model_config = ConfigDict(extra="allow", populate_by_name=True, validate_assignment=True)

    name: str = wire("Name")
    code: str = wire("Code")
    id: int | None = wire("CoreSubjectId", None)

    sub_subject: SubSubject | None = None

    @classmethod
    def from_document_dict(cls, data: dict) -> Subject:
        require_not_empty_dict(data, cls)
        sub_subject_id, sub_subject_name = data.get('SubSubjectId', None), data.get('Name', None)
        if sub_subject_id in [None, 0, ] or sub_subject_name in [None, '']:
            sub_subject = None
        else:
            sub_subject = SubSubject(id = sub_subject_id, name = sub_subject_name)

        subject = data.get("Subject")
        name, code, id = subject.get("Name"), subject.get("Code"), subject.get("CoreSubjectId", None)

        new_model = {"name": name, "code": code, "id": id, "sub_subject": sub_subject}
        return cls._auto_register(new_model, cls.model_validate)

    @classmethod
    def get_identifier(cls, instance: Self) -> Any:
        sub_subject_id = instance.sub_subject.id if instance.sub_subject else None
        return (instance.code, sub_subject_id)
