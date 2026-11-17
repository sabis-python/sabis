from datetime import datetime
from typing import Any, Annotated, Self

from pydantic_core import PydanticUndefined
from pydantic import Field, ValidatorFunctionWrapHandler, WrapValidator, ConfigDict, BaseModel
from pydantic.fields import FieldInfo

_NULL_DATE = "0001-01-01T00:00:00"
CONFIG_DICT = ConfigDict(extra="allow", populate_by_name=True, coerce_numbers_to_str=True) # tolerate numeric StudentNumber etc.)

class SABISBaseModel(BaseModel):
    """Shared config + generic context-injecting from_dict."""
    model_config = CONFIG_DICT

    @classmethod
    def from_dict(cls, data: dict, /, **context: Any) -> Self:
        return cls.model_validate({**data, **context})

    def to_dict(self):
        return self.model_dump(by_alias=True)

    def get_by_field(self, alias_or_name: str) -> tuple[str, FieldInfo|None]:
        model_fields = self.__class__.model_fields
        for name, info in model_fields.items():
            if alias_or_name in (name, info.alias, info.validation_alias, info.serialization_alias):
                return name, info
        return (alias_or_name,None)

    def update_with_data(self, data: dict) -> None:
        for data_name, value in data.items():
            field_name, field = self.get_by_field(data_name)
            if field:
                setattr(self, field_name, value)
            else:
                setattr(self, data_name, value)

    def extra_keys(self) -> dict[str, Any]:
        """Unmapped wire fields retained by extra='allow'."""
        return dict(self.__pydantic_extra__ or {})

    def get_extra(self, key: str, default: Any = None) -> Any:
        return (self.__pydantic_extra__ or {}).get(key, default)

    def __repr__(self) -> str:
        base = super().__repr__()
        n = len(self.__pydantic_extra__ or {})
        return f"{base[:-1]} +{n} extras)" if n else base



def wire(name: str, default: Any = PydanticUndefined, **kwargs) -> Any:
    """Field whose validation and serialization key are the same wire key."""
    return Field(default, validation_alias=name, serialization_alias=name, **kwargs)

def clean_datetime(value: Any, handler: ValidatorFunctionWrapHandler) -> str:
    if value is None:
        value = None
    elif isinstance(value, str):
        value = value if value not in [_NULL_DATE, ""] else None

    return handler(value)

NulledDatetime = Annotated[datetime|None, WrapValidator(clean_datetime)]
