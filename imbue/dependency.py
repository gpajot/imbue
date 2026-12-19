import msgspec
from typing_extensions import TypeForm

type Interface[T] = TypeForm[T]


class SubDependency(msgspec.Struct, frozen=True):
    """Internally specify sub dependencies."""

    # The name of the dependency argument.
    name: str
    # The external interface of the dependency.
    interface: Interface
    # The dependency is required or optional.
    # If required it will have to be in the container.
    # If optional it will only be provided if in the container.
    # This means that the sub dependency needs a default value provided.
    # This is explicitly not named `optional` to avoid confusion with
    # `Optional` type annotation that means nullable.
    mandatory: bool = True


class Interfaced[T](msgspec.Struct, frozen=True):
    """Allows defining dependencies around interfaces.

    The exposed type will be the interface.
    The sub dependencies will the inferred from the implementation.
    The injected dependency will be the instantiated implementation.
    """

    # The external interface of the dependency.
    interface: Interface[T]
    # The internal implementation of the interface.
    implementation: type[T]


class Singleton[T](msgspec.Struct, frozen=True):
    value: T
    interface: Interface[T] | None = None


type Dependency[T] = Interface[T] | Interfaced[T] | Singleton[T]
