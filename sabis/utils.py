from datetime import datetime
from typing import Any, Annotated

from pydantic_core import PydanticUndefined
from pydantic import Field, ValidatorFunctionWrapHandler, WrapValidator, ConfigDict

_NULL_DATE = "0001-01-01T00:00:00"
CONFIG_DICT = ConfigDict(extra="allow", frozen=True, populate_by_name=True, coerce_numbers_to_str=True) # tolerate numeric StudentNumber etc.)

def wire(name: str, default: Any = PydanticUndefined) -> Any:
    """Field whose validation and serialization key are the same wire key."""
    return Field(default, validation_alias=name, serialization_alias=name)

def require_not_empty_dict(data: Any, cls: type) -> None:
    if not data:
        raise ValueError(f"Input Dictionary to {cls.__name__} must not be blank!")


def clean_datetime(value: Any, handler: ValidatorFunctionWrapHandler) -> str:
    if value is None:
        value = None
    elif isinstance(value, str):
        value = value if value not in [_NULL_DATE, ""] else None

    return handler(value)

NulledDatetime = Annotated[datetime|None, WrapValidator(clean_datetime)]
