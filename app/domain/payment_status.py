from enum import StrEnum


class PaymentStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    DECLINED = "declined"
    FAILED = "failed"
    CANCELLED = "cancelled"


class InvalidPaymentTransitionError(Exception):
    pass


def validate_transition(current: PaymentStatus, target: PaymentStatus) -> None:
    allowed_targets = {
        PaymentStatus.APPROVED,
        PaymentStatus.DECLINED,
        PaymentStatus.FAILED,
        PaymentStatus.CANCELLED,
    }
    if current != PaymentStatus.PENDING or target not in allowed_targets:
        raise InvalidPaymentTransitionError(
            f"Transição de {current.value} para {target.value} não é permitida."
        )
