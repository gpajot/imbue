import functools
import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import (
    Annotated,
    Any,
    get_origin,
    get_type_hints,
)

from imbue.exceptions import DependencyError


@dataclass(frozen=True)
class Annotation:
    annotation: Any
    # The original annotation as supplied to the function.
    orig: Any
    default: Any = inspect.Parameter.empty
    # Any metadata supplied using Annotated[T, metadata].
    metadata: tuple[Any, ...] | None = None

    @property
    def mandatory(self) -> bool:
        return self.default is inspect.Parameter.empty


def get_annotations(
    func: Callable,
    with_return: bool = True,
    with_instance: bool = True,
) -> dict[str, Annotation]:
    """Wrapper around signature and get_type_hints functions.
    Note: variadic and positional only parameters are excluded as those make injection risky.
    """
    hints = get_type_hints(func)
    signature = inspect.signature(func)
    annotations = {
        # Use annotations or default to signature annotation.
        # We still have to use the annotations since they are resolved if needed ("Cls" -> Cls).
        # Also, Annotated and the like are stripped and the underlying type is returned.
        p.name: Annotation(
            hints[p.name] if p.name in hints else p.annotation,
            orig=p.annotation,
            default=p.default,
            metadata=p.annotation.__metadata__
            if p.annotation is not p.empty and get_origin(p.annotation) is Annotated
            else None,
        )
        for p in signature.parameters.values()
        if p.kind
        not in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
            inspect.Parameter.VAR_POSITIONAL,
        )
        and (with_instance or p.name not in ("self", "cls"))
    }
    if with_return:
        annotations["return"] = Annotation(
            hints["return"] if "return" in hints else signature.return_annotation,
            orig=signature.return_annotation,
        )
    return annotations


def partial(func: Callable, **kwargs: Any) -> Callable:
    """Replacement of `functools.partial` to make it work with type hints.
    Note: this is just smoke to allow programmatically parsing the signature.
    """
    if inspect.iscoroutinefunction(func):

        @functools.wraps(func)
        async def _wrapper(*a, **kw):
            return await func(*a, **kwargs, **kw)

    else:

        @functools.wraps(func)
        def _wrapper(*a, **kw):
            return func(*a, **kwargs, **kw)

    # Update the annotations and signature of the function to remove injected arguments.
    _wrapper.__annotations__ = {
        k: v.orig for k, v in get_annotations(func).items() if k not in kwargs
    }
    signature = inspect.signature(func)
    _wrapper.__signature__ = signature.replace(  # ty: ignore[invalid-assignment]
        parameters=[p for p in signature.parameters.values() if p.name not in kwargs],
    )
    return _wrapper


def extend(
    func: Callable,
    remove_instance: bool = False,
    remove: set[str] | None = None,
) -> Callable:
    """Decorator to extend function in order to add parameters and fix signature.
    Note: this is just smoke to allow programmatically parsing the signature.
    Parameters should be added first, and have a name with no risk to collide with existing parameters.
    """
    remove_params: set[str] = remove or set()
    if remove_instance:
        remove_params.add("self")

    def _wrapper(wrapped: Callable) -> Callable:
        wrapped_hints = get_annotations(wrapped, with_return=False)
        _wrapped = functools.wraps(func)(wrapped)

        # Handle annotations.
        # Shallow copy to avoid altering original function.
        _wrapped.__annotations__ = dict(_wrapped.__annotations__)
        for name, ann in wrapped_hints.items():
            if name in _wrapped.__annotations__:
                raise DependencyError(
                    f"parameter {name} already declared in function {func!r}",
                )
            _wrapped.__annotations__[name] = ann.orig
        for name in remove_params:
            _wrapped.__annotations__.pop(name, None)

        signature = inspect.signature(func)
        _wrapped.__signature__ = signature.replace(  # ty: ignore[missing-attribute]
            parameters=[
                inspect.Parameter(
                    n,
                    inspect.Parameter.POSITIONAL_OR_KEYWORD,
                    annotation=a.orig,
                )
                for n, a in wrapped_hints.items()
            ]
            + [p for p in signature.parameters.values() if p.name not in remove_params],
        )
        return _wrapped

    return _wrapper
