import inspect
from collections.abc import AsyncGenerator, Awaitable, Callable, Generator
from contextlib import (
    AbstractAsyncContextManager,
    AbstractContextManager,
    AsyncExitStack,
    asynccontextmanager,
    contextmanager,
)
from typing import Any, cast, get_args

from imbue.dependency import Interface
from imbue.providers.abstract import Provider
from imbue.utils import get_return_annotation


class DelegatedProvider[T](Provider[T]):
    def __init__(self, interface: Interface[T], func: Callable[..., T]):
        self._func: Callable[..., T]
        super().__init__(interface=interface, func=func)

    async def get(self, stack: AsyncExitStack, **dependencies: Any) -> T:
        return self._func(**dependencies)


class AsyncDelegatedProvider[T](Provider[T]):
    def __init__(self, interface: Interface[T], func: Callable[..., Awaitable[T]]):
        self._func: Callable[..., Awaitable[T]]
        super().__init__(interface=interface, func=func)

    async def get(self, stack: AsyncExitStack, **dependencies: Any) -> T:
        return await self._func(**dependencies)


class ContextManagerDelegatedProvider[T](Provider[T]):
    def __init__(self, interface: Interface[T], func: Callable[..., Generator[T]]):
        self._func: Callable[..., AbstractContextManager[T]]
        super().__init__(interface=interface, func=contextmanager(func))

    async def get(self, stack: AsyncExitStack, **dependencies: Any) -> T:
        return stack.enter_context(self._func(**dependencies))


class AsyncContextManagerDelegatedProvider[T](Provider[T]):
    def __init__(self, interface: Interface[T], func: Callable[..., AsyncGenerator[T]]):
        self._func: Callable[..., AbstractAsyncContextManager[T]]
        super().__init__(interface=interface, func=asynccontextmanager(func))

    async def get(self, stack: AsyncExitStack, **dependencies: Any) -> T:
        return await stack.enter_async_context(self._func(**dependencies))


def get_delegated_provider[T](
    func: Callable[..., T | Awaitable[T] | Generator[T] | AsyncGenerator[T]],
) -> Provider[T]:
    return_annotation = get_return_annotation(func)
    if inspect.isgeneratorfunction(func):
        interface, *_ = get_args(return_annotation)
        return ContextManagerDelegatedProvider(interface, func)
    if inspect.isasyncgenfunction(func):
        interface, *_ = get_args(return_annotation)
        return AsyncContextManagerDelegatedProvider(interface, func)
    if inspect.iscoroutinefunction(func):
        return cast(Provider[T], AsyncDelegatedProvider(return_annotation, func))
    return cast(Provider[T], DelegatedProvider(return_annotation, func))
