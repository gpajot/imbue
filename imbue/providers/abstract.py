from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from contextlib import (
    AsyncExitStack,
)
from typing import Any

from imbue.dependency import Interface, SubDependency
from imbue.utils import get_param_annotations, unwrap_alias, unwrap_generic


class Provider[T](ABC):
    """The foundation of dependency injection.
    The role of the provider is to expose sub dependencies and provide the dependencies given sub dependencies.
    """

    def __init__(
        self,
        *,
        interface: Interface[T],
        cls: type[T] | None = None,
        func: Callable | None = None,
    ):
        self.interface = interface
        self._cls: type[T] = cls or unwrap_generic(unwrap_alias(interface))
        self._func = func or self._cls

    @property
    def sub_dependencies(self) -> Iterator[SubDependency]:
        """Get the dependencies from the interface."""
        yield from get_param_annotations(self._func)

    @abstractmethod
    async def get(self, stack: AsyncExitStack, **dependencies: Any) -> T:
        """Provide the dependency for the interface."""

    def __repr__(self) -> str:
        return f"{type(self)}(interface={self.interface}, cls={self._cls})"
