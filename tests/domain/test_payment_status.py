import pytest

from app.domain.payment_status import (
    InvalidPaymentTransitionError,
    PaymentStatus,
    validate_transition,
)


@pytest.mark.parametrize(
    "target",
    [PaymentStatus.APPROVED, PaymentStatus.DECLINED, PaymentStatus.FAILED, PaymentStatus.CANCELLED],
)
def test_pending_can_transition_to_final_status(target):
    validate_transition(PaymentStatus.PENDING, target)


@pytest.mark.parametrize("current", list(PaymentStatus)[1:])
def test_final_status_cannot_transition(current):
    with pytest.raises(InvalidPaymentTransitionError):
        validate_transition(current, PaymentStatus.PENDING)


def test_pending_cannot_transition_to_pending():
    with pytest.raises(InvalidPaymentTransitionError):
        validate_transition(PaymentStatus.PENDING, PaymentStatus.PENDING)
