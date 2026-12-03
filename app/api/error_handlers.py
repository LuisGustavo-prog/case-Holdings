from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.controllers.payment_controller import (
    PaymentGatewayOperationError,
    PaymentSimulationNotAllowedError,
)
from app.core.exceptions import PaymentNotFoundError
from app.domain.payment_status import InvalidPaymentTransitionError


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(PaymentNotFoundError)
    async def payment_not_found_handler(request: Request, error: PaymentNotFoundError):
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(InvalidPaymentTransitionError)
    async def invalid_transition_handler(request: Request, error: InvalidPaymentTransitionError):
        return JSONResponse(status_code=409, content={"detail": str(error)})

    @app.exception_handler(PaymentSimulationNotAllowedError)
    async def simulation_not_allowed_handler(request: Request, error: PaymentSimulationNotAllowedError):
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.exception_handler(PaymentGatewayOperationError)
    async def gateway_error_handler(request: Request, error: PaymentGatewayOperationError):
        return JSONResponse(
            status_code=504 if error.timed_out else 502,
            content={"detail": str(error), "payment_id": error.payment_id},
        )
