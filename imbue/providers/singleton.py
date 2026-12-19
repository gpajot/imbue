from collections.abc import Iterator
from contextlib import AsyncExitStack
from typing import Any

from imbue.dependency import Singleton, SubDependency
from imbue.providers.abstract import Provider


class SingletonProvider[T](Provider[T]):
    """Dependency is returned as is."""

    def __init__(self, dependency: Singleton[T]):
        super().__init__(
            interface=dependency.interface or type(dependency.value),
            func=lambda: None,
        )
        self.value = dependency.value

    @property
    def sub_dependencies(self) -> Iterator[SubDependency]:
        yield from ()

    async def get(self, stack: AsyncExitStack, **dependencies: Any) -> T:
        return self.value
