from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_gateway
from app.core.config import Settings
from app.core.exceptions import GatewayError, GatewayTimeoutError
from app.database.session import get_db
from app.gateway.base import GatewayCharge
from app.main import create_app


class ApiGateway:
    def __init__(self, status="pending", create_error=None, cancel_error=None):
        self.status = status
        self.create_error = create_error
        self.cancel_error = cancel_error

    def create_pix_charge(self, amount, reference, description=None, name=None, email=None, status="pending"):
        if self.create_error:
            raise self.create_error
        return GatewayCharge("external-api", "pix-api", self.status or status)

    def cancel_charge(self, external_id):
        if self.cancel_error:
            raise self.cancel_error


@pytest.fixture
def api_client(db_engine, db_session):
    app = create_app(db_engine, Settings())

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        set_gateway(app, ApiGateway())
        yield client, app


def set_gateway(app, gateway):
    app.dependency_overrides[get_gateway] = lambda: gateway


def test_create_payment_returns_201(api_client):
    client, _ = api_client
    response = client.post("/payments", json={"amount": 39.90, "customer_email": "maria@example.com"})
    assert response.status_code == 201
    assert response.json()["amount"] == "39.90"
    assert response.json()["status"] == "pending"
    assert response.json()["pix_code"] == "pix-api"


def test_create_payment_rejects_status_simulation_when_disabled(db_engine, db_session):
    app = create_app(db_engine, Settings(allow_status_simulation=False))

    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    with TestClient(app) as client:
        set_gateway(app, ApiGateway())
        response = client.post("/payments", json={"amount": 10, "simulate_status": "approved"})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "body",
    [
        {"amount": 0},
        {"amount": -1},
        {"amount": 1.001},
        {"amount": 10, "customer_email": "email-invalido"},
        {"amount": 10, "simulate_status": "cancelled"},
    ],
)
def test_create_payment_validates_request(api_client, body):
    client, _ = api_client
    assert client.post("/payments", json=body).status_code == 422


@pytest.mark.parametrize(
    ("gateway_error", "expected_status"),
    [(GatewayError("provedor indisponível"), 502), (GatewayTimeoutError("timeout"), 504)],
)
def test_provider_creation_error_includes_local_payment_id(api_client, gateway_error, expected_status):
    client, app = api_client
    set_gateway(app, ApiGateway(create_error=gateway_error))
    response = client.post("/payments", json={"amount": 10})
    assert response.status_code == expected_status
    assert response.json()["payment_id"]


def test_get_payment_returns_200_and_404(api_client):
    client, _ = api_client
    created = client.post("/payments", json={"amount": "10.25"}).json()
    assert client.get(f"/payments/{created['id']}").status_code == 200
    assert client.get("/payments/missing").status_code == 404


def test_list_payments_filters_and_paginates(api_client):
    client, app = api_client
    set_gateway(app, ApiGateway())
    client.post("/payments", json={"amount": 1})
    set_gateway(app, ApiGateway(status="approved"))
    client.post("/payments", json={"amount": 2})

    response = client.get("/payments", params={"status": "approved", "limit": 1, "offset": 0})
    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["status"] == "approved"


def test_cancel_pending_payment(api_client):
    client, _ = api_client
    created = client.post("/payments", json={"amount": 5}).json()
    response = client.post(f"/payments/{created['id']}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"


def test_cancel_approved_payment_returns_409(api_client):
    client, app = api_client
    set_gateway(app, ApiGateway(status="approved"))
    created = client.post("/payments", json={"amount": 5}).json()
    assert client.post(f"/payments/{created['id']}/cancel").status_code == 409


def test_cancel_provider_failure_keeps_payment_pending(api_client):
    client, app = api_client
    created = client.post("/payments", json={"amount": 5}).json()
    set_gateway(app, ApiGateway(cancel_error=GatewayError("indisponível")))
    response = client.post(f"/payments/{created['id']}/cancel")
    assert response.status_code == 502
    assert client.get(f"/payments/{created['id']}").json()["status"] == "pending"
