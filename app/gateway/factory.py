from app.core.config import Settings, get_settings
from app.gateway.base import PaymentGateway
from app.gateway.juntossefaz import JuntosSeFazGateway
from app.gateway.mock import MockPaymentGateway


def create_gateway(settings: Settings | None = None) -> PaymentGateway:
    current_settings = settings or get_settings()
    if current_settings.payment_provider == "mock":
        return MockPaymentGateway()
    if current_settings.payment_provider == "juntossefaz":
        if not current_settings.juntossefaz_token.get_secret_value():
            raise ValueError(
                "JUNTOSSEFAZ_TOKEN deve ser configurado quando PAYMENT_PROVIDER=juntossefaz."
            )
        return JuntosSeFazGateway(
            base_url=current_settings.juntossefaz_base_url,
            token=current_settings.juntossefaz_token,
            timeout_seconds=current_settings.gateway_timeout_seconds,
        )
    raise ValueError("PAYMENT_PROVIDER deve ser 'mock' ou 'juntossefaz'.")
