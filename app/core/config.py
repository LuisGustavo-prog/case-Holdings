from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    payment_provider: str = "mock"
    juntossefaz_base_url: str = "https://www.juntosefaz.com.br/gateway/api/v1"
    juntossefaz_token: SecretStr = SecretStr("")
    gateway_timeout_seconds: float = 10.0
    database_url: str = "sqlite:///./data/payments.db"
    allow_status_simulation: bool = True

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
