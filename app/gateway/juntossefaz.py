import httpx
from pydantic import SecretStr

from app.core.exceptions import GatewayError, GatewayTimeoutError
from app.gateway.base import GatewayCharge

VALID_STATUSES = {"pending", "approved", "declined", "failed"}


class JuntosSeFazGateway:
    def __init__(
        self,
        base_url: str,
        token: SecretStr | str,
        timeout_seconds: float = 10.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        secret = token.get_secret_value() if isinstance(token, SecretStr) else token
        self.client = httpx.Client(
            base_url=f"{base_url.rstrip('/')}/",
            headers={"Authorization": f"Bearer {secret}", "Content-Type": "application/json"},
            timeout=timeout_seconds,
            transport=transport,
        )

    def create_pix_charge(
        self,
        amount: float,
        reference: str,
        description: str | None = None,
        name: str | None = None,
        email: str | None = None,
        status: str = "pending",
    ) -> GatewayCharge:
        payload = {
            "amount": float(amount),
            "currency": "BRL",
            "method": "pix",
            "reference": reference,
            "status": status,
        }
        if description is not None:
            payload["description"] = description
        if name is not None:
            payload["name"] = name
        if email is not None:
            payload["email"] = email
        response = self._request("POST", "pix", json=payload)
        if response.status_code != 201:
            raise GatewayError(self._message_for_status(response.status_code))
        data = self._parse_response(response)
        external_id = data.get("id")
        result_status = data.get("status")
        if not isinstance(external_id, str) or not external_id:
            raise GatewayError("O provedor retornou uma resposta inválida.")
        if result_status not in VALID_STATUSES:
            raise GatewayError("O provedor retornou um status desconhecido.")
        pix_code = data.get("pix_code")
        return GatewayCharge(
            external_id=external_id,
            pix_code=pix_code if isinstance(pix_code, str) else None,
            status=result_status,
        )

    def cancel_charge(self, external_id: str) -> None:
        response = self._request("POST", f"pix/{external_id}/cancel")
        if response.status_code != 200:
            raise GatewayError(self._message_for_status(response.status_code))
        data = self._parse_response(response)
        if data.get("status") != "cancelled":
            raise GatewayError("O provedor retornou uma resposta inválida ao cancelar.")

    def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        try:
            return self.client.request(method, path, **kwargs)
        except httpx.TimeoutException as exc:
            raise GatewayTimeoutError("O provedor demorou para responder.") from exc
        except httpx.RequestError as exc:
            raise GatewayError("Não foi possível conectar ao provedor.") from exc

    @staticmethod
    def _parse_response(response: httpx.Response) -> dict:
        try:
            data = response.json()
        except ValueError as exc:
            raise GatewayError("O provedor retornou uma resposta inválida.") from exc
        if not isinstance(data, dict):
            raise GatewayError("O provedor retornou uma resposta inválida.")
        return data

    @staticmethod
    def _message_for_status(status_code: int) -> str:
        messages = {
            401: "Token de acesso ao provedor inválido.",
            422: "O provedor rejeitou os dados da cobrança.",
            429: "Limite de chamadas do provedor excedido.",
            503: "O provedor está temporariamente indisponível.",
        }
        if status_code >= 500:
            return "O provedor apresentou um erro interno."
        return messages.get(status_code, "O provedor não aceitou a solicitação.")
