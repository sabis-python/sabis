from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from itertools import filterfalse
from typing import Any, Literal, Self, get_args, overload, Protocol, runtime_checkable, SupportsIndex
from collections.abc import Iterator
from pydantic_core import core_schema


class ObjectDoesNotExist(Exception):
    pass
class MultipleObjectsReturned(Exception):
    pass


_LOOKUPS: dict[str, Callable[[Any, Any], bool]] = {
    'exact': lambda obj_value, value: obj_value == value,
    'iexact': lambda obj_value, value: str(obj_value).lower() == str(value).lower(),
    'gt': lambda obj_value, value: obj_value > value,
    'gte': lambda obj_value, value: obj_value >= value,
    'lt': lambda obj_value, value: obj_value < value,
    'lte': lambda obj_value, value: obj_value <= value,
    'startswith': lambda obj_value, value: obj_value.startswith(value),
    'istartswith': lambda obj_value, value: obj_value.lower().startswith(value.lower()),
    'endswith': lambda obj_value, value: obj_value.endswith(value),
    'iendswith': lambda obj_value, value: obj_value.lower().endswith(value.lower()),
    'contains': lambda obj_value, value: value in obj_value,
    'icontains': lambda obj_value, value: value.lower() in obj_value.lower(),
    'not_equal_to': lambda obj_value, value: obj_value != value,
    'in': lambda obj_value, value: obj_value in value,
    'not_in': lambda obj_value, value: obj_value not in value,
    'range': lambda obj_value, range_values: range_values[0] <= obj_value <= range_values[1],
    'date_range': lambda obj_value, range_values: range_values[0].isoformat() <= obj_value.isoformat() <= range_values[1].isoformat(),
    'isnull': lambda obj_value, value: (obj_value is None) == bool(value),
    'regex': lambda obj_value, value: re.search(value, obj_value) is not None,
    'iregex': lambda obj_value, value: re.search(value, obj_value, re.IGNORECASE) is not None,
}


def lookups(lookup_name: str) -> Callable[[Any, Any], bool] | None:
    return _LOOKUPS.get(lookup_name)


def _get_single(obj: Any, key: str) -> Any:
    if obj is None:
        return None
    try:
        return getattr(obj, key)
    except AttributeError:
        pass
    try:
        return obj[key]
    except (KeyError, TypeError):
        return None


def _resolve_attr(obj: Any, path: str) -> Any:
    if '.' not in path:
        return _get_single(obj, path)

    current = obj
    for part in path.split('.'):
        current = _get_single(current, part)
        if current is None:
            return None
    return current

def _make_hashable(obj: Any) -> Any:
    """Recursively convert unhashable types (dicts, models, custom objects, lists) into hashable tuples."""
    try:
        hash(obj)
        return obj
    except TypeError:
        pass

    if isinstance(obj, dict):
        return tuple(sorted( (k, _make_hashable(v)) for k, v in obj.items() ))
    elif isinstance(obj, (list, tuple)):
        return tuple(sorted( _make_hashable(x) for x in obj ))
    elif isinstance(obj, set):
        return tuple(_make_hashable(x) for x in obj)

    # Support Pydantic models or objects with serialization methods
    for meth_name in ('model_dump', 'dict'):
        if hasattr(obj, meth_name) and callable(getattr(obj, meth_name)):
            try:
                return _make_hashable(getattr(obj, meth_name)())
            except Exception:
                pass

    # Support general custom objects via their __dict__ / vars()
    if hasattr(obj, '__dict__'):
        try:
            return tuple(sorted((k, _make_hashable(v)) for k, v in vars(obj).items()))
        except Exception:
            pass

    return obj


class QuerySet[T](list[T]):
    def __init__(self, queryset: Iterable[T] = ()) -> None:
        super().__init__(queryset)

    @overload
    def __getitem__(self, index: int) -> T: ...
    @overload
    def __getitem__(self, index: slice) -> Self: ...
    def __getitem__(self, index: int | slice) -> T | Self:
        if isinstance(index, slice):
            return self.__class__(super().__getitem__(index))
        return super().__getitem__(index)

    def __repr__(self) -> str:
        if not self:
            return '<QuerySet (empty)>'
        first = list.__getitem__(self, 0)
        return f'<QuerySet [{first.__class__.__name__}] x{len(self)}>'

    def __add__(self, other: Iterable[T]) -> Self:
        if not isinstance(other, Iterable):
            return NotImplemented
        return self._copy(list(self) + list(other))

    def __radd__(self, other: Iterable[T]) -> Self:
        if not isinstance(other, Iterable):
            return NotImplemented
        return self._copy(list(other) + list(self))

    def _copy(self, queryset: Iterable[T]) -> Self:
        return self.__class__(queryset)

    def first(self) -> T | None:
        return self[0] if self else None

    def last(self) -> T | None:
        return self[-1] if self else None

    def exists(self) -> bool:
        return bool(self)

    def count(self) -> int:
        return len(self)

    def all(self) -> Self:
        return self._copy(list(self))

    def none(self) -> Self:
        return self.__class__([])

    @classmethod
    def __get_pydantic_core_schema__(cls, source_type, handler):
        args = get_args(source_type)
        item = handler.generate_schema(list[args[0]] if args else list[Any])
        return core_schema.no_info_wrap_validator_function(cls._validate_pydantic, item)

    @classmethod
    def _validate_pydantic(cls, value: Any, handler: Callable[[Any], list[T]]) -> QuerySet[T]:
        if isinstance(value, QuerySet):
            return value
        return cls(handler(value))

    def order_by(self, *keys: str) -> Self:
        items = list(self)
        for key in reversed(keys):
            is_reverse = key.startswith('-')
            attr_path = key.lstrip('-').replace('__', '.')

            key_getter = lambda obj: _resolve_attr(obj, attr_path)
            items.sort(key=key_getter, reverse=is_reverse)
        return self._copy(items)

    def _compile_filter(self, **kwargs: Any) -> list[tuple[Callable[[Any, Any], bool] | None, str, Any]]:
        compiled: list[tuple[Callable[[Any, Any], bool] | None, str, Any]] = []

        for key, value in kwargs.items():
            parts = key.split('__')
            field_lookup = lookups(parts[-1])
            if field_lookup is not None:
                attr_path = '.'.join(parts[:-1])
            else:
                attr_path = key.replace('__', '.')
            compiled.append((field_lookup, attr_path, value))
        return compiled

    def _filter_or_exclude(self, **kwargs: Any) -> Callable[[Any], bool]:
        compiled = self._compile_filter(**kwargs)

        def _filter(obj: Any) -> bool:
            for field_lookup, attr_path, value in compiled:
                target = _resolve_attr(obj, attr_path)

                if callable(value):
                    if not value(target):
                        return False
                    continue
                if field_lookup is not None:
                    if not field_lookup(target, value):
                        return False
                elif target != value:
                    return False
            return True

        return _filter

    def filter(self, **kwargs: Any) -> Self:
        return self._copy(filter(self._filter_or_exclude(**kwargs), self))

    def exclude(self, **kwargs: Any) -> Self:
        return self._copy(filterfalse(self._filter_or_exclude(**kwargs), self))

    def _get_frozen_set(self) -> frozenset:
        return frozenset(_make_hashable(item) for item in self)

    def distinct(self) -> Self:
        seen: set[Any] = set()
        result: list[T] = []

        for item in self:
            try:
                hash(item)
                fingerprint = item
            except TypeError:
                fingerprint = _make_hashable(item)

            if fingerprint in seen:
                continue

            seen.add(fingerprint)
            result.append(item)

        return self._copy(result)

    def values(self, *fields: str) -> QuerySet[dict[str, Any]]:
        if not fields:
            return QuerySet([
                dict(item) if isinstance(item, dict) else dict(vars(item))
                for item in self
            ])
        resolved = [f.replace('__', '.') for f in fields]
        return QuerySet([
            {f: _resolve_attr(item, f) for f in resolved}
            for item in self
        ])

    @overload
    def values_list(self, *fields: str, flat: Literal[True]) -> QuerySet[Any]: ...
    @overload
    def values_list(self, *fields: str, flat: Literal[False] = False) -> QuerySet[tuple[Any, ...]]: ...
    def values_list(self, *fields: str, flat: bool = False) -> QuerySet[Any] | QuerySet[tuple[Any, ...]]:
        if flat:
            if len(fields) != 1:
                raise TypeError("'flat' is only valid when values_list is called with a single field.")
            f = fields[0].replace('__', '.')
            return QuerySet([_resolve_attr(item, f) for item in self])
        resolved = [f.replace('__', '.') for f in fields]
        return QuerySet([
            tuple(_resolve_attr(item, f) for f in resolved)
            for item in self
        ])

    def get(self, **kwargs: Any) -> T:
        clone = self.filter(**kwargs)
        num = len(clone)
        if num == 1:
            return clone[0]
        if num == 0:
            raise ObjectDoesNotExist("Matching query does not exist.")
        raise MultipleObjectsReturned(f"get() returned more than one -- it returned {num}!")

    def symmetric_difference(self, other: QuerySet):
        return self._get_frozen_set().symmetric_difference(other._get_frozen_set())

@runtime_checkable
class Loadable(Protocol):
    """Items a LazyQuerySet may prime on access. load() MUST be idempotent."""
    def load(self) -> None: ...

class LazyQuerySet[T](QuerySet[T]):
    """Primes items implementing Loadable on first touch. Opt-in, zero base-class changes."""
    def __iter__(self) -> Iterator[T]:
        for item in super().__iter__():
            if isinstance(item, Loadable):
                item.load()
            yield item

    def __getitem__(self, index: int | slice) -> T | Self:
        item = super().__getitem__(index)
        if isinstance(index, slice):
            return item                      # same objects; primed when accessed
        if isinstance(item, Loadable):
            item.load()
        return item

    def pop(self, index: int = -1) -> T:
        self[index]                          # prime before removal
        return super().pop(index)
