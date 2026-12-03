from decimal import Decimal
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.exceptions import GatewayError, GatewayTimeoutError, PaymentNotFoundError
from app.database.models.payment import Payment
from app.database.repositories.payment_repository import PaymentRepository
from app.domain.payment_status import (
    InvalidPaymentTransitionError,
    PaymentStatus,
    validate_transition,
)
from app.gateway.base import PaymentGateway


class PaymentSimulationNotAllowedError(Exception):
    pass


class PaymentGatewayOperationError(Exception):
    def __init__(self, message: str, payment_id: str, timed_out: bool = False) -> None:
        super().__init__(message)
        self.payment_id = payment_id
        self.timed_out = timed_out


class PaymentController:
    def __init__(
        self,
        session: Session,
        gateway: PaymentGateway,
        settings: Settings | None = None,
    ) -> None:
        self.repository = PaymentRepository(session)
        self.gateway = gateway
        self.settings = settings or get_settings()

    def create_payment(
        self,
        amount: Decimal,
        description: str | None = None,
        customer_name: str | None = None,
        customer_email: str | None = None,
        simulate_status: str | None = None,
    ) -> Payment:
        if simulate_status is not None and not self.settings.allow_status_simulation:
            raise PaymentSimulationNotAllowedError("A simulação de status está desabilitada.")

        payment = Payment(
            id=str(uuid4()),
            amount_cents=int(amount * 100),
            currency="BRL",
            description=description,
            customer_name=customer_name,
            customer_email=customer_email,
            status=PaymentStatus.PENDING.value,
        )
        self.repository.add(payment)

        try:
            charge = self.gateway.create_pix_charge(
                amount=float(amount),
                reference=payment.id,
                description=description,
                name=customer_name,
                email=customer_email,
                status=simulate_status or PaymentStatus.PENDING.value,
            )
            target_status = PaymentStatus(charge.status)
            if target_status != PaymentStatus.PENDING:
                validate_transition(PaymentStatus.PENDING, target_status)
            payment.external_id = charge.external_id
            payment.pix_code = charge.pix_code
            payment.status = target_status.value
            return self.repository.save(payment)
        except GatewayTimeoutError as error:
            return self._fail_creation(payment, error, timed_out=True)
        except (GatewayError, ValueError) as error:
            return self._fail_creation(payment, error, timed_out=False)

    def get_payment(self, payment_id: str) -> Payment:
        payment = self.repository.get_by_id(payment_id)
        if payment is None:
            raise PaymentNotFoundError(f"Pagamento {payment_id} não encontrado.")
        return payment

    def list_payments(
        self,
        status: PaymentStatus | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Payment], int]:
        return self.repository.list(status.value if status else None, limit, offset)

    def cancel_payment(self, payment_id: str) -> Payment:
        payment = self.get_payment(payment_id)
        current_status = PaymentStatus(payment.status)
        validate_transition(current_status, PaymentStatus.CANCELLED)
        if payment.external_id:
            try:
                self.gateway.cancel_charge(payment.external_id)
            except GatewayTimeoutError as error:
                raise PaymentGatewayOperationError(str(error), payment.id, timed_out=True) from error
            except GatewayError as error:
                raise PaymentGatewayOperationError(str(error), payment.id) from error

        payment.status = PaymentStatus.CANCELLED.value
        return self.repository.save(payment)

    def _fail_creation(self, payment: Payment, error: Exception, timed_out: bool) -> Payment:
        validate_transition(PaymentStatus(payment.status), PaymentStatus.FAILED)
        payment.status = PaymentStatus.FAILED.value
        payment.error_message = str(error)
        self.repository.save(payment)
        raise PaymentGatewayOperationError(str(error), payment.id, timed_out=timed_out) from error
