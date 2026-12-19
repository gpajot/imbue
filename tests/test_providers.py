from contextlib import AsyncExitStack

import pytest

from imbue.dependency import SubDependency
from tests.conftest import (
    GenericDep,
    ImplementationDep,
    InterfaceDep,
    NestedDep,
    StandaloneDep,
)


@pytest.mark.parametrize(
    ("provider", "interface"),
    [
        ("standalone_provider", StandaloneDep),
        ("nested_provider", NestedDep),
        ("interfaced_instance_provider", InterfaceDep),
        ("nested_generator_provider", NestedDep),
        ("nested_async_generator_provider", NestedDep),
        ("nested_function_provider", NestedDep),
        ("nested_async_function_provider", NestedDep),
        ("generic_provider", GenericDep[str]),
    ],
)
def test_interface(provider, interface, request):
    assert request.getfixturevalue(provider).interface == interface


@pytest.mark.parametrize(
    ("provider", "dependencies"),
    [
        ("standalone_provider", ()),
        ("nested_provider", (SubDependency("standalone", StandaloneDep),)),
        (
            "interfaced_instance_provider",
            (SubDependency("standalone", StandaloneDep),),
        ),
        ("nested_generator_provider", (SubDependency("standalone", StandaloneDep),)),
        (
            "nested_async_generator_provider",
            (SubDependency("standalone", StandaloneDep),),
        ),
        ("nested_function_provider", (SubDependency("standalone", StandaloneDep),)),
        (
            "nested_async_function_provider",
            (SubDependency("standalone", StandaloneDep),),
        ),
    ],
)
def test_sub_dependencies(provider, dependencies, request):
    assert tuple(request.getfixturevalue(provider).sub_dependencies) == dependencies


async def test_get_nested_instance(nested_provider):
    standalone = StandaloneDep()
    result = await nested_provider.get(AsyncExitStack(), standalone=standalone)
    assert isinstance(result, NestedDep)
    assert result.standalone is standalone


async def test_get_interfaced_instance(interfaced_instance_provider):
    standalone = StandaloneDep()
    result = await interfaced_instance_provider.get(
        AsyncExitStack(), standalone=standalone
    )
    assert isinstance(result, ImplementationDep)
    assert result.standalone is standalone


async def test_get_nested_generator(nested_generator_provider):
    standalone = StandaloneDep()
    async with AsyncExitStack() as stack:
        result = await nested_generator_provider.get(stack, standalone=standalone)
        assert isinstance(result, NestedDep)
        assert result.standalone is standalone


async def test_get_nested_async_generator(nested_async_generator_provider):
    standalone = StandaloneDep()
    async with AsyncExitStack() as stack:
        result = await nested_async_generator_provider.get(stack, standalone=standalone)
        assert isinstance(result, NestedDep)
        assert result.standalone is standalone


async def test_get_nested_function(nested_function_provider):
    standalone = StandaloneDep()
    result = await nested_function_provider.get(AsyncExitStack(), standalone=standalone)
    assert isinstance(result, NestedDep)
    assert result.standalone is standalone


async def test_get_nested_async_function(nested_async_function_provider):
    standalone = StandaloneDep()
    result = await nested_async_function_provider.get(
        AsyncExitStack(), standalone=standalone
    )
    assert isinstance(result, NestedDep)
    assert result.standalone is standalone


async def test_generic_provider(generic_provider):
    standalone = StandaloneDep()
    result = await generic_provider.get(AsyncExitStack(), standalone=standalone)
    assert isinstance(result, GenericDep)
    assert result.standalone is standalone
