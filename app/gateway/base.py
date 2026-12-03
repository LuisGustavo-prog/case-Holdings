from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class GatewayCharge:
    external_id: str
    pix_code: str | None
    status: str


class PaymentGateway(Protocol):
    def create_pix_charge(
        self,
        amount: float,
        reference: str,
        description: str | None = None,
        name: str | None = None,
        email: str | None = None,
        status: str = "pending",
    ) -> GatewayCharge: ...

    def cancel_charge(self, external_id: str) -> None: ...
