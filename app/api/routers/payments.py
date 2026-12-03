from typing import Annotated

from fastapi import APIRouter, Body, Depends, Query, status

from app.api.dependencies import get_payment_controller
from app.api.schemas.payment import PaymentCreate, PaymentList, PaymentRead
from app.controllers.payment_controller import PaymentController
from app.domain.payment_status import PaymentStatus

router = APIRouter(prefix="/payments", tags=["Pagamentos"])

PAYMENT_EXAMPLE = {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "amount": "39.90",
    "currency": "BRL",
    "description": "Pedido 123",
    "customer_name": "Maria da Silva",
    "customer_email": "maria@example.com",
    "status": "pending",
    "external_id": "mock-123",
    "pix_code": "000201-MOCK",
    "error_message": None,
    "created_at": "2026-01-01T12:00:00Z",
    "updated_at": "2026-01-01T12:00:00Z",
}
VALIDATION_ERROR_EXAMPLE = {
    "detail": [
        {
            "loc": ["body", "amount"],
            "msg": "Input should be greater than 0",
            "type": "greater_than",
        }
    ]
}


@router.post(
    "",
    response_model=PaymentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Criar cobrança Pix",
    description="Registra o pagamento local e solicita uma cobrança Pix ao provedor configurado.",
    responses={
        201: {"description": "Pagamento criado.", "content": {"application/json": {"example": PAYMENT_EXAMPLE}}},
        422: {"description": "Dados inválidos ou simulação desabilitada.", "content": {"application/json": {"example": VALIDATION_ERROR_EXAMPLE}}},
        502: {"description": "Falha do provedor.", "content": {"application/json": {"example": {"detail": "O provedor está indisponível.", "payment_id": "uuid"}}}},
        504: {"description": "Tempo limite do provedor excedido.", "content": {"application/json": {"example": {"detail": "O provedor demorou para responder.", "payment_id": "uuid"}}}},
    },
)
def create_payment(
    payload: Annotated[
        PaymentCreate,
        Body(
            openapi_examples={
                "cobranca": {
                    "summary": "Cobrança Pix",
                    "value": {
                        "amount": 39.90,
                        "description": "Pedido 123",
                        "customer_name": "Maria da Silva",
                        "customer_email": "maria@example.com",
                        "simulate_status": "pending",
                    },
                }
            }
        ),
    ],
    controller: PaymentController = Depends(get_payment_controller),
):
    return controller.create_payment(**payload.model_dump())


@router.get(
    "",
    response_model=PaymentList,
    summary="Listar pagamentos",
    description="Lista pagamentos mais recentes primeiro, com filtro opcional por status e paginação.",
    responses={
        200: {
            "description": "Lista de pagamentos.",
            "content": {"application/json": {"example": {"items": [PAYMENT_EXAMPLE], "total": 1, "limit": 20, "offset": 0}}},
        },
        422: {"description": "Parâmetros de consulta inválidos.", "content": {"application/json": {"example": VALIDATION_ERROR_EXAMPLE}}},
    },
)
def list_payments(
    status_filter: PaymentStatus | None = Query(default=None, alias="status", description="Filtra pelo status do pagamento."),
    limit: int = Query(default=20, ge=1, le=100, description="Quantidade máxima de itens (1 a 100)."),
    offset: int = Query(default=0, ge=0, description="Quantidade de itens a ignorar."),
    controller: PaymentController = Depends(get_payment_controller),
):
    items, total = controller.list_payments(status_filter, limit, offset)
    return {"items": items, "total": total, "limit": limit, "offset": offset}


@router.get(
    "/{payment_id}",
    response_model=PaymentRead,
    summary="Consultar pagamento",
    description="Consulta os dados do pagamento guardados no banco local.",
    responses={
        200: {"description": "Pagamento encontrado.", "content": {"application/json": {"example": PAYMENT_EXAMPLE}}},
        404: {"description": "Pagamento não encontrado.", "content": {"application/json": {"example": {"detail": "Pagamento não encontrado."}}}},
        422: {"description": "Identificador inválido.", "content": {"application/json": {"example": VALIDATION_ERROR_EXAMPLE}}},
    },
)
def get_payment(payment_id: str, controller: PaymentController = Depends(get_payment_controller)):
    return controller.get_payment(payment_id)


@router.post(
    "/{payment_id}/cancel",
    response_model=PaymentRead,
    summary="Cancelar pagamento",
    description="Cancela um pagamento pendente. Pagamentos em outros estados são finais.",
    responses={
        200: {"description": "Pagamento cancelado.", "content": {"application/json": {"example": PAYMENT_EXAMPLE | {"status": "cancelled"}}}},
        404: {"description": "Pagamento não encontrado."},
        409: {"description": "O pagamento não está pendente.", "content": {"application/json": {"example": {"detail": "Transição de approved para cancelled não é permitida."}}}},
        502: {"description": "Falha do provedor."},
        504: {"description": "Tempo limite do provedor excedido."},
        422: {"description": "Identificador inválido.", "content": {"application/json": {"example": VALIDATION_ERROR_EXAMPLE}}},
    },
)
def cancel_payment(payment_id: str, controller: PaymentController = Depends(get_payment_controller)):
    return controller.cancel_payment(payment_id)
