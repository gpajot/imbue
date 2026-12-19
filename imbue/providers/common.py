import inspect

from imbue.dependency import Dependency, Interfaced, Singleton
from imbue.exceptions import UnsupportedDependencyInterfaceError
from imbue.providers.abstract import Provider
from imbue.providers.instance import (
    InstanceProvider,
    InterfacedInstanceProvider,
)
from imbue.providers.singleton import SingletonProvider
from imbue.utils import unwrap_alias, unwrap_generic


def get_provider[T](dependency: Dependency[T]) -> Provider[T]:
    """Get the providers or raise if incorrect type."""
    if isinstance(dependency, Interfaced):
        return InterfacedInstanceProvider(dependency)
    if isinstance(dependency, Singleton):
        return SingletonProvider(dependency)
    unwrapped = unwrap_alias(dependency)
    if inspect.isclass(unwrap_generic(unwrapped)):
        return InstanceProvider(interface=unwrapped)
    raise UnsupportedDependencyInterfaceError(
        f"{dependency} must be a class",
    )
