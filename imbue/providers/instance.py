from contextlib import AsyncExitStack
from typing import Any

from imbue.dependency import Interfaced
from imbue.providers.abstract import Provider


class InstanceProvider[T](Provider[T]):
    """Create instances, filling in dependencies."""

    async def get(self, stack: AsyncExitStack, **dependencies: Any) -> T:
        return self._cls(**dependencies)


class InterfacedInstanceProvider[T](Provider[T]):
    """Create instances, using an interface as the dependency type, filling in dependencies."""

    def __init__(self, dependency: Interfaced[T]):
        super().__init__(interface=dependency.interface, cls=dependency.implementation)

    async def get(self, stack: AsyncExitStack, **dependencies: Any) -> T:
        return self._cls(**dependencies)
