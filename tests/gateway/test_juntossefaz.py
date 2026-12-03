import json

import httpx
import pytest
from pydantic import SecretStr

from app.core.exceptions import GatewayError, GatewayTimeoutError
from app.core.config import Settings
from app.gateway.factory import create_gateway
from app.gateway.juntossefaz import JuntosSeFazGateway

BASE_URL = "https://sandbox.example/gateway/api/v1"


def make_gateway(handler):
    transport = httpx.MockTransport(handler)
    return JuntosSeFazGateway(BASE_URL, SecretStr("test-token"), transport=transport)


def test_create_charge_sends_contract_and_parses_response():
    def handler(request):
        assert request.method == "POST"
        assert str(request.url) == f"{BASE_URL}/pix"
        assert request.headers["Authorization"] == "Bearer test-token"
        payload = json.loads(request.content)
        assert payload == {
            "amount": 39.9,
            "currency": "BRL",
            "method": "pix",
            "reference": "local-id",
            "description": "Teste",
            "name": "Pessoa Teste",
            "email": "teste@example.com",
            "status": "approved",
        }
        return httpx.Response(201, json={"id": "ext-1", "status": "approved", "pix_code": "pix-test"})

    charge = make_gateway(handler).create_pix_charge(
        39.9, "local-id", "Teste", "Pessoa Teste", "teste@example.com", "approved"
    )
    assert (charge.external_id, charge.pix_code, charge.status) == ("ext-1", "pix-test", "approved")


def test_create_charge_omits_optional_fields_when_none():
    def handler(request):
        payload = json.loads(request.content)
        assert payload == {
            "amount": 39.9,
            "currency": "BRL",
            "method": "pix",
            "reference": "local-id",
            "status": "pending",
        }
        return httpx.Response(201, json={"id": "ext-1", "status": "pending"})

    make_gateway(handler).create_pix_charge(39.9, "local-id")


def test_cancel_charge_posts_to_provider_cancel_endpoint():
    def handler(request):
        assert request.method == "POST"
        assert str(request.url) == f"{BASE_URL}/pix/external-1/cancel"
        return httpx.Response(200, json={"status": "cancelled"})

    make_gateway(handler).cancel_charge("external-1")


def test_cancel_charge_rejects_non_cancelled_status():
    gateway = make_gateway(lambda request: httpx.Response(200, json={"status": "pending"}))

    with pytest.raises(GatewayError):
        gateway.cancel_charge("external-1")


def test_create_gateway_requires_token_for_juntossefaz():
    settings = Settings(payment_provider="juntossefaz", juntossefaz_token=SecretStr(""))

    with pytest.raises(ValueError):
        create_gateway(settings)


@pytest.mark.parametrize("status_code", [401, 422, 429, 503])
def test_provider_errors_are_safe(status_code):
    gateway = make_gateway(lambda request: httpx.Response(status_code, json={"error": "private detail"}))
    with pytest.raises(GatewayError) as error:
        gateway.create_pix_charge(1.0, "local-id")
    assert "private detail" not in str(error.value)
    assert "test-token" not in str(error.value)


def test_timeout_has_its_own_error():
    def timeout(request):
        raise httpx.ReadTimeout("raw timeout")

    with pytest.raises(GatewayTimeoutError):
        make_gateway(timeout).create_pix_charge(1.0, "local-id")


@pytest.mark.parametrize("body", [b"not-json", b"[]", b'{"status":"approved"}'])
def test_malformed_response_is_rejected(body):
    gateway = make_gateway(lambda request: httpx.Response(201, content=body))
    with pytest.raises(GatewayError):
        gateway.create_pix_charge(1.0, "local-id")
