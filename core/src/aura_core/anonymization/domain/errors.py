"""Domain errors of the anonymization module."""

from aura_core.shared.kernel.errors import DomainError


class BatchTooLargeError(DomainError):
    code = "BATCH_TOO_LARGE"


class InvalidRequestError(DomainError):
    code = "INVALID_REQUEST"


class AnonymizerNotReadyError(DomainError):
    code = "ANONYMIZER_NOT_READY"
