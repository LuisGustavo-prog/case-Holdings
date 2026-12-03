from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.domain.payment_status import PaymentStatus


SimulationStatus = Literal["pending", "approved", "declined", "failed"]


class PaymentCreate(BaseModel):
    amount: Decimal = Field(
        gt=Decimal("0"),
        max_digits=12,
        decimal_places=2,
        examples=[39.90],
        description="Valor em reais, positivo e com até duas casas decimais.",
    )
    description: str | None = Field(default=None, max_length=255, examples=["Pedido 123"])
    customer_name: str | None = Field(default=None, examples=["Maria da Silva"])
    customer_email: EmailStr | None = Field(default=None, examples=["maria@example.com"])
    simulate_status: SimulationStatus | None = Field(
        default=None,
        examples=["approved"],
        description="Status simulado pelo provedor durante testes.",
    )


class PaymentRead(BaseModel):
    id: str
    amount: Decimal
    currency: str
    description: str | None
    customer_name: str | None
    customer_email: str | None
    status: PaymentStatus
    external_id: str | None
    pix_code: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @model_validator(mode="before")
    @classmethod
    def amount_from_cents(cls, value):
        if hasattr(value, "amount_cents"):
            value = {
                field: getattr(value, field)
                for field in (
                    "id", "currency", "description", "customer_name", "customer_email",
                    "status", "external_id", "pix_code", "error_message", "created_at", "updated_at",
                )
            } | {"amount": (Decimal(value.amount_cents) / Decimal(100)).quantize(Decimal("0.01"))}
        return value


class PaymentList(BaseModel):
    items: list[PaymentRead]
    total: int
    limit: int
    offset: int
