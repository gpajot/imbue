from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterator
from typing import cast

import msgspec

from imbue.abstract import InternalContainer
from imbue.contexts.application import ApplicationContainer
from imbue.contexts.base import (
    Context,
    ContextualizedDependency,
    ContextualizedProvider,
)
from imbue.dependency import Dependency, Interface, SubDependency
from imbue.exceptions import DependencyError, DependencyResolutionError
from imbue.package import Package
from imbue.providers.singleton import SingletonProvider


class DependencyChain(msgspec.Struct, frozen=True):
    """Dependency chain, representing the graph of dependencies.
    Its role is to check whether there are no cycles nor context issues.
    """

    chain: list[ContextualizedProvider]

    def add(self, provider: ContextualizedProvider) -> DependencyChain:
        """Create a new chain, adding the provider at the end."""
        chain = DependencyChain([*self.chain, provider])
        # Check for cycles.
        if provider in self.chain:
            raise DependencyResolutionError(f"circular dependency found:\n{chain}")
        return chain

    def check(self) -> None:
        if self.last.context is None:
            raise DependencyResolutionError(
                f"provider {self.last} does not have a context set"
            )
        # If previous context is not set, it will be done automatically so no check is required.
        if len(self.chain) < 2 or self.chain[-2].context is None:
            return
        # The deeper the chain, the lower the context must be.
        # App dependencies cannot have task dependencies but the inverse is possible.
        if self.last.context > self.chain[-2].context:
            raise DependencyResolutionError(f"context error:\n{self}")

    @property
    def last(self) -> ContextualizedProvider:
        """Get the last provider in the chain."""
        return self.chain[-1]

    def __str__(self) -> str:
        return "\n".join(
            (
                f"{' ' * i}-> {p.interface} ({p.context})"
                for i, p in enumerate(self.chain)
            ),
        )


class Container(InternalContainer):
    def __init__(
        self,
        *dependencies_or_packages: Dependency | ContextualizedDependency | Package,
    ):
        # The link between an interface and its provider.
        self._providers: dict[Interface, ContextualizedProvider] = {}
        # Cache sub dependencies for each interface.
        self._sub_dependencies: dict[Interface, list[SubDependency]] = {}
        # All providers that should be eager inited.
        self._by_context_eager_providers: dict[
            Context, list[ContextualizedProvider]
        ] = defaultdict(
            list,
        )

        # Add all dependencies.
        for dep_or_pkg in dependencies_or_packages:
            match dep_or_pkg:
                case Package():
                    providers = dep_or_pkg.get_providers()
                case ContextualizedDependency():
                    providers = (dep_or_pkg.get_provider(),)
                case _:
                    providers = (ContextualizedProvider.from_dependency(dep_or_pkg),)
            for provider in providers:
                if provider.interface in self._providers:
                    raise DependencyResolutionError(
                        "multiple providers found for the same type: "
                        f"{self._providers[provider.interface]!r}, {provider!r}",
                    )
                self._providers[provider.interface] = provider
        # Resolve the graph.
        for provider in self._providers.values():
            self._resolve(DependencyChain([provider]))

    def _resolve(self, chain: DependencyChain) -> None:
        """Construct the graph of sub dependencies."""
        provider = chain.last
        if provider.interface in self._sub_dependencies:
            # Already handled, we just need to check the full chain.
            chain.check()
            return
        dependencies: list[SubDependency] = []
        sub_providers: list[ContextualizedProvider] = []
        for sub_dependency in provider.sub_dependencies:
            if (
                not sub_dependency.mandatory
                and sub_dependency.interface not in self._providers
            ):
                continue
            if sub_dependency.interface not in self._providers:
                raise DependencyResolutionError(
                    f"no provider found for {sub_dependency.interface}, from provider {provider!r}",
                )
            sub_provider = self._providers[sub_dependency.interface]
            sub_providers.append(sub_provider)
            self._resolve(chain.add(sub_provider))
            dependencies.append(sub_dependency)
        # Set the context automatically based on dependencies if not set.
        # We want to set the lowest context possible.
        if provider.context is None:
            provider.set_inferred_context(
                max(cast(Context, s.context) for s in sub_providers)
                if sub_providers
                else Context.APPLICATION
            )
        assert provider.context
        chain.check()
        self._sub_dependencies[provider.interface] = dependencies
        if provider.eager:
            self._by_context_eager_providers[provider.context].append(provider)

    async def get_singleton[T](self, interface: Interface[T]) -> T:
        provider = self.get_provider(interface)
        if not isinstance(provider.provider, SingletonProvider):
            raise DependencyError(
                f"interface {interface} does not represent a singleton"
            )
        return provider.provider.value

    def get_provider[T](self, interface: Interface[T]) -> ContextualizedProvider[T]:
        """Get the provider for an interface."""
        if interface not in self._providers:
            raise DependencyResolutionError(f"unknow interface {interface}")
        return self._providers[interface]

    def get_sub_dependencies(self, interface: Interface) -> Iterator[SubDependency]:
        """Get all sub dependencies for an interface."""
        yield from self._sub_dependencies[interface]

    def get_eager_providers(self, context: Context) -> Iterator[ContextualizedProvider]:
        """Get all providers that should be eager inited for a context."""
        return iter(self._by_context_eager_providers[context])

    def application_context(self) -> ApplicationContainer:
        """Spawns the first contextualized container on the application level."""
        return ApplicationContainer(self, {})
