"""Domain errors of the anonymization module.

Errors carry a stable code and structural data only (sizes, indexes, reasons).
They never carry the text received.
"""

from aura_core.shared.kernel.errors import DomainError


class BatchTooLargeError(DomainError):
    code = "BATCH_TOO_LARGE"

    def __init__(self, message: str, *, size: int = 0, max_size: int = 0) -> None:
        super().__init__(message)
        self.size = size
        self.max_size = max_size


class InvalidRequestError(DomainError):
    code = "INVALID_REQUEST"

    def __init__(self, message: str, *, reason: str = "", index: int | None = None) -> None:
        super().__init__(message)
        self.reason = reason
        self.index = index


class AnonymizerNotReadyError(DomainError):
    code = "ANONYMIZER_UNAVAILABLE"
