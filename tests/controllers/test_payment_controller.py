from decimal import Decimal

import pytest

from app.controllers.payment_controller import (
    PaymentController,
    PaymentGatewayOperationError,
)
from app.core.config import Settings
from app.core.exceptions import GatewayError, GatewayTimeoutError, PaymentNotFoundError
from app.domain.payment_status import InvalidPaymentTransitionError, PaymentStatus
from app.gateway.base import GatewayCharge


class FakeGateway:
    def __init__(self, status=None, create_error=None, cancel_error=None):
        self.status = status
        self.create_error = create_error
        self.cancel_error = cancel_error
        self.cancelled_ids = []

    def create_pix_charge(self, amount, reference, description=None, name=None, email=None, status="pending"):
        if self.create_error:
            raise self.create_error
        return GatewayCharge("external-1", "pix-test", self.status or status)

    def cancel_charge(self, external_id):
        if self.cancel_error:
            raise self.cancel_error
        self.cancelled_ids.append(external_id)


def controller(session, gateway=None, allow_simulation=True):
    return PaymentController(
        session,
        gateway or FakeGateway(),
        Settings(allow_status_simulation=allow_simulation),
    )


def test_create_payment_stores_cents_and_provider_data(db_session):
    payment = controller(db_session).create_payment(Decimal("39.90"))
    assert payment.amount_cents == 3990
    assert payment.status == "pending"
    assert payment.external_id == "external-1"
    assert payment.pix_code == "pix-test"


@pytest.mark.parametrize(
    ("gateway_error", "timed_out"),
    [(GatewayError("falha segura"), False), (GatewayTimeoutError("timeout"), True)],
)
def test_provider_creation_failure_marks_payment_failed(db_session, gateway_error, timed_out):
    instance = controller(db_session, FakeGateway(create_error=gateway_error))
    with pytest.raises(PaymentGatewayOperationError) as error:
        instance.create_payment(Decimal("10.00"))

    saved_payment = instance.get_payment(error.value.payment_id)
    assert saved_payment.status == "failed"
    assert saved_payment.error_message
    assert error.value.timed_out is timed_out


def test_get_and_list_payments_with_status_filter_and_pagination(db_session):
    instance = controller(db_session)
    first = instance.create_payment(Decimal("1.00"))
    instance.create_payment(Decimal("2.00"), simulate_status="approved")
    assert instance.get_payment(first.id).id == first.id
    items, total = instance.list_payments(PaymentStatus.PENDING, limit=1, offset=0)
    assert total == 1
    assert [item.id for item in items] == [first.id]
    with pytest.raises(PaymentNotFoundError):
        instance.get_payment("missing")


def test_cancel_pending_payment(db_session):
    gateway = FakeGateway()
    instance = controller(db_session, gateway)
    payment = instance.create_payment(Decimal("1.00"))
    cancelled = instance.cancel_payment(payment.id)
    assert cancelled.status == "cancelled"
    assert gateway.cancelled_ids == ["external-1"]


def test_cannot_cancel_approved_payment(db_session):
    instance = controller(db_session, FakeGateway(status="approved"))
    payment = instance.create_payment(Decimal("1.00"))
    with pytest.raises(InvalidPaymentTransitionError):
        instance.cancel_payment(payment.id)


@pytest.mark.parametrize("gateway_error", [GatewayError("indisponível"), GatewayTimeoutError("timeout")])
def test_cancel_failure_keeps_payment_pending(db_session, gateway_error):
    instance = controller(db_session, FakeGateway(cancel_error=gateway_error))
    payment = instance.create_payment(Decimal("1.00"))
    with pytest.raises(PaymentGatewayOperationError):
        instance.cancel_payment(payment.id)
    assert instance.get_payment(payment.id).status == "pending"
