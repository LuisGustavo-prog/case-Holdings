from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.controllers.payment_controller import PaymentController
from app.database.session import get_db
from app.gateway.base import PaymentGateway


def get_gateway(request: Request) -> PaymentGateway:
    return request.app.state.gateway


def get_payment_controller(
    request: Request,
    session: Session = Depends(get_db),
    gateway: PaymentGateway = Depends(get_gateway),
) -> PaymentController:
    return PaymentController(session=session, gateway=gateway, settings=request.app.state.settings)
