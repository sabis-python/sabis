from typing import Any, ClassVar, Self
from pydantic import model_validator
from pydantic.functional_validators import ModelWrapValidatorHandler
from pydantic.fields import FieldInfo
from .utils import SABISBaseModel

class RegisteredModel(SABISBaseModel):
    # Class-level global registries per model type
    _registry: ClassVar[dict[Any, Any]] = {}
    registered_fields: ClassVar[None | list[str] | dict[str, FieldInfo]] = None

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
        return cls.register(handler(data))

    @classmethod
    def register(cls, instance: Self):
        key = cls.get_identifier(instance)
        if key is None:
            return instance

        if key not in instance._registry:
            instance._registry[key] = instance
            return instance

        if cls.registered_fields is None:
            cls.registered_fields = type(instance).model_fields

        # Merge new non-null fields into the existing cached instance
        existing = instance._registry[key]
        for field in cls.registered_fields:
            new_val = getattr(instance, field)
            if new_val is not None and getattr(existing, field) is None:
                setattr(existing, field, new_val)

        return existing

    @classmethod
    def clear_cache(cls) -> None:
        cls._registry.clear()
