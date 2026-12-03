class PaymentNotFoundError(Exception):
    pass


class InvalidPaymentTransitionError(Exception):
    pass


class GatewayError(Exception):
    pass


class GatewayTimeoutError(GatewayError):
    pass
