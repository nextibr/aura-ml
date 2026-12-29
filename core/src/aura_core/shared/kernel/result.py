"""Result type used to return predictable failures as values."""

from dataclasses import dataclass

from aura_core.shared.kernel.errors import DomainError


@dataclass(frozen=True, slots=True)
class Ok[T]:
    value: T


@dataclass(frozen=True, slots=True)
class Err[E: DomainError]:
    error: E


type Result[T, E: DomainError] = Ok[T] | Err[E]
