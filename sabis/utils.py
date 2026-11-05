from typing import Any

from pydantic_core import PydanticUndefined
from pydantic import Field

def wire(name: str, default: Any = PydanticUndefined) -> Any:
    """Field whose validation and serialization key are the same wire key."""
    return Field(default, validation_alias=name, serialization_alias=name)

def require_not_empty_dict(data: Any, cls: type) -> None:
    if not data:
        raise ValueError(f"Input Dictionary to {cls.__name__} must not be blank!")
