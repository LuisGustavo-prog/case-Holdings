from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.models.payment import Payment


class PaymentRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def add(self, payment: Payment) -> Payment:
        self.session.add(payment)
        self.session.commit()
        self.session.refresh(payment)
        return payment

    def save(self, payment: Payment) -> Payment:
        self.session.commit()
        self.session.refresh(payment)
        return payment

    def get_by_id(self, payment_id: str) -> Payment | None:
        return self.session.get(Payment, payment_id)

    def list(self, status: str | None, limit: int, offset: int) -> tuple[list[Payment], int]:
        statement = select(Payment)
        count_statement = select(func.count()).select_from(Payment)
        if status is not None:
            statement = statement.where(Payment.status == status)
            count_statement = count_statement.where(Payment.status == status)

        items = self.session.scalars(
            statement.order_by(Payment.created_at.desc(), Payment.id.desc())
            .limit(limit)
            .offset(offset)
        ).all()
        total = self.session.scalar(count_statement) or 0
        return list(items), total
