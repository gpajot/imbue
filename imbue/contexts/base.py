from __future__ import annotations

from collections.abc import AsyncGenerator, Awaitable, Callable, Generator, Iterator
from contextlib import AsyncExitStack
from enum import IntEnum
from functools import partial
from typing import Any

import msgspec

from imbue.dependency import Dependency, Interface, SubDependency
from imbue.exceptions import DependencyError
from imbue.providers.abstract import Provider
from imbue.providers.common import get_provider
from imbue.providers.delegated import get_delegated_provider


class Context(IntEnum):
    """Supported contexts, lower have longer lifetime."""

    APPLICATION = 10  # Equivalent to singletons.
    THREAD = 20
    TASK = 30
    FACTORY = 40  # Never reused.


class ContextualizedDependency[T](msgspec.Struct, frozen=True):
    dependency: Dependency[T]
    context: Context | None = None
    eager: bool = False

    def get_provider(self) -> ContextualizedProvider[T]:
        return ContextualizedProvider.from_dependency(
            self.dependency,
            self.context,
            self.eager,
        )


class ContextualizedProvider[T](msgspec.Struct, frozen=True):
    """Wrap a provider to handle context and lifetime."""

    provider: Provider[T]
    context: Context | None
    eager: bool

    @classmethod
    def from_dependency(
        cls,
        dependency: Dependency[T],
        context: Context | None = None,
        eager: bool = False,
    ) -> ContextualizedProvider[T]:
        """In some cases, an interface yields multiple providers.
        Ex: a method yields a provider for a class and one for the method.
        """
        return cls(
            provider=get_provider(dependency),
            context=context,
            eager=eager,
        )

    @property
    def interface(self) -> Interface[T]:
        return self.provider.interface

    @property
    def sub_dependencies(self) -> Iterator[SubDependency]:
        yield from self.provider.sub_dependencies

    async def get(self, stack: AsyncExitStack, **dependencies: Any) -> T:
        return await self.provider.get(stack, **dependencies)

    def set_inferred_context(self, context: Context) -> None:
        if self.context is not None:
            raise DependencyError(f"context is already set on {self.provider!r}")
        msgspec.structs.force_setattr(self, "context", context)


class DelegatedProviderWrapper[T](msgspec.Struct, frozen=True):
    """Wrapper for delegated provider methods.
    Its purpose is to wait until we have an instance to pass to the method.
    """

    func: Callable[..., T | Awaitable[T] | Generator[T] | AsyncGenerator[T]]
    context: Context | None
    eager: bool

    def to_contextualized_provider(
        self,
        instance: Any,
    ) -> ContextualizedProvider[T]:
        """Get the provider from this wrapper."""
        return ContextualizedProvider(
            provider=get_delegated_provider(
                partial(self.func, self=instance),
            ),
            context=self.context,
            eager=self.eager,
        )


def make_context_decorator(context: Context | None):
    """Wrap a delegated function providing an interface to assign a context and handle eagerness."""

    def _wrapper(func: Callable | None = None, *, eager: bool = False):
        def wrap(fn: Callable) -> DelegatedProviderWrapper:
            return DelegatedProviderWrapper(func=fn, context=context, eager=eager)

        # Check if called like `@context` or `@context()`.
        if func is None:
            # Called with parentheses.
            return wrap
        # Called without parentheses.
        return wrap(func)

    return _wrapper


auto_context = make_context_decorator(None)
