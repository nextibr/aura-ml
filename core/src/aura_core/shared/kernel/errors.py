"""Base class for domain errors."""


class DomainError(Exception):
    """Predictable business failure. `code` is stable and UPPER_SNAKE_CASE."""

    code: str = "DOMAIN_ERROR"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
