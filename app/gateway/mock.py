from uuid import uuid4

from app.gateway.base import GatewayCharge


class MockPaymentGateway:
    def create_pix_charge(
        self,
        amount: float,
        reference: str,
        description: str | None = None,
        name: str | None = None,
        email: str | None = None,
        status: str = "pending",
    ) -> GatewayCharge:
        return GatewayCharge(
            external_id=f"mock-{uuid4()}",
            pix_code=f"000201-MOCK-{reference}",
            status=status,
        )

    def cancel_charge(self, external_id: str) -> None:
        return None
