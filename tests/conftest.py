from abc import ABCMeta
from collections.abc import AsyncGenerator, Generator

import msgspec
import pytest

from imbue.dependency import Interfaced
from imbue.providers.delegated import (
    AsyncContextManagerDelegatedProvider,
    AsyncDelegatedProvider,
    ContextManagerDelegatedProvider,
    DelegatedProvider,
)
from imbue.providers.instance import InstanceProvider, InterfacedInstanceProvider

# Dependencies.


class StandaloneDep: ...


class NestedDep(msgspec.Struct):
    standalone: StandaloneDep


class InterfaceMeta(msgspec.StructMeta, ABCMeta): ...


class InterfaceDep(metaclass=InterfaceMeta): ...


class ImplementationDep(msgspec.Struct, InterfaceDep):
    standalone: StandaloneDep


class GenericDep[T](msgspec.Struct):
    standalone: StandaloneDep
    value: T | None = None


# Providers.


@pytest.fixture
def standalone_provider():
    return InstanceProvider(interface=StandaloneDep)


@pytest.fixture
def nested_provider():
    return InstanceProvider(interface=NestedDep)


@pytest.fixture
def interfaced_instance_provider():
    return InterfacedInstanceProvider(Interfaced(InterfaceDep, ImplementationDep))


@pytest.fixture
def nested_generator_provider():
    def func(standalone: StandaloneDep) -> Generator[NestedDep]:
        try:
            yield NestedDep(standalone)
        finally:
            pass

    return ContextManagerDelegatedProvider(NestedDep, func)


@pytest.fixture
def nested_async_generator_provider():
    async def func(standalone: StandaloneDep) -> AsyncGenerator[NestedDep]:
        try:
            yield NestedDep(standalone)
        finally:
            pass

    return AsyncContextManagerDelegatedProvider(NestedDep, func)


@pytest.fixture
def nested_function_provider():
    def func(standalone: StandaloneDep) -> NestedDep:
        return NestedDep(standalone)

    return DelegatedProvider(NestedDep, func)


@pytest.fixture
def nested_async_function_provider():
    async def func(standalone: StandaloneDep) -> NestedDep:
        return NestedDep(standalone)

    return AsyncDelegatedProvider(NestedDep, func)


@pytest.fixture
def generic_provider():
    return InstanceProvider(interface=GenericDep[str])
