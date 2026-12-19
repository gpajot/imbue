from __future__ import annotations

from abc import ABC
from contextlib import (
    AsyncExitStack,
)
from typing import Any, ClassVar

from imbue.abstract import InternalContainer
from imbue.contexts.base import Context, ContextualizedProvider
from imbue.dependency import Interface


class ContextualizedContainer(AsyncExitStack, ABC):
    """Wraps the container to support context handling.
    This will be responsible for storing already provided dependencies for a particular context.
    """

    CONTEXT: ClassVar[Context]

    def __init__(
        self,
        container: InternalContainer,
        contextualized: dict[Context, ContextualizedContainer],
    ):
        super().__init__()
        self._container = container
        self._contextualized = dict(contextualized)
        self._contextualized[self.CONTEXT] = self
        self._provided: dict[Interface, Any] = {}

    async def get[T](self, interface: Interface[T]) -> T:
        """Find the proper container based on context and provide."""
        provider = self._container.get_provider(interface)
        assert provider.context
        return await self._contextualized[provider.context]._get_or_provide(provider)

    async def _get_or_provide[T](self, provider: ContextualizedProvider[T]) -> T:
        """Get from already provided or provide the dependency."""
        if provided := self._provided.get(provider.interface):
            return provided
        provided = await self._provide(provider)
        self._provided[provider.interface] = provided
        return provided

    async def _provide[T](self, provider: ContextualizedProvider[T]) -> T:
        """Actually provide the dependency."""
        return await provider.get(
            self,
            **{
                s.name: await self.get(s.interface)
                for s in self._container.get_sub_dependencies(provider.interface)
            },
        )

    async def init(self) -> None:
        """Init eager dependencies."""
        for provider in self._container.get_eager_providers(self.CONTEXT):
            await self._get_or_provide(provider)

    async def __aenter__(self):
        await self.init()
        return self

    async def close(self) -> None:
        await self.__aexit__(None, None, None)
