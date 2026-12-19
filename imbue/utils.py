import inspect
from collections.abc import Callable, Iterator
from types import GenericAlias
from typing import (
    Any,
    TypeAliasType,
    _GenericAlias,  # ty: ignore[missing-module-member]
    get_origin,
)

from typing_extensions import TypeForm

from imbue.dependency import SubDependency


def unwrap_alias(tp: Any) -> Any:
    return tp.__value__ if type(tp) is TypeAliasType else tp


def unwrap_generic(tp: Any) -> Any:
    return get_origin(tp) if type(tp) in {GenericAlias, _GenericAlias} else tp


def get_return_annotation[T](func: Callable[..., T]) -> TypeForm[T]:
    return inspect.signature(func).return_annotation


def get_param_annotations(func: Callable) -> Iterator[SubDependency]:
    for name, param in inspect.signature(func).parameters.items():
        if name == "self":
            continue
        yield SubDependency(name, param.annotation, param.default is param.empty)
