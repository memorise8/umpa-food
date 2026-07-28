from enum import StrEnum
from functools import lru_cache
from ipaddress import IPv4Address
from typing import Annotated, assert_never
from urllib.parse import urlsplit, urlunsplit

from pydantic import AnyHttpUrl, BeforeValidator, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


def _empty_url_to_none(value: str | None) -> str | None:
    return value or None


OptionalHttpUrl = Annotated[AnyHttpUrl | None, BeforeValidator(_empty_url_to_none)]


class Environment(StrEnum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="API_",
        extra="ignore",
        frozen=True,
        populate_by_name=True,
    )

    environment: Environment = Environment.DEVELOPMENT
    database_url: str = "sqlite:///./data/umpa-food.db"
    cors_origins: tuple[str, ...] = ()
    openai_base_url: OptionalHttpUrl = Field(default=None, validation_alias="OPENAI_BASE_URL")
    openai_model: str = Field(default="gpt-5.6-terra", validation_alias="OPENAI_MODEL")
    openai_api_key: SecretStr | None = Field(
        default=None,
        validation_alias="OPENAI_API_KEY",
    )
    openai_timeout_seconds: float = Field(
        default=5.0,
        gt=0,
        le=30,
        validation_alias="OPENAI_TIMEOUT_SECONDS",
    )

    @property
    def allowed_cors_origins(self) -> tuple[str, ...]:
        match self.environment:
            case Environment.DEVELOPMENT:
                return (
                    "http://127.0.0.1:3000",
                    "http://127.0.0.1:8081",
                    "http://localhost:3000",
                    "http://localhost:8081",
                )
            case Environment.PRODUCTION:
                return self.cors_origins
            case unreachable:
                assert_never(unreachable)

    @property
    def ai_enabled(self) -> bool:
        return self.openai_base_url is not None and bool(self.openai_model.strip())

    @property
    def openai_client_base_url(self) -> str | None:
        if self.openai_base_url is None:
            return None
        configured_url = str(self.openai_base_url).rstrip("/")
        parsed_url = urlsplit(configured_url)
        hostname = parsed_url.hostname
        if hostname != IPv4Address(0).compressed:
            return configured_url
        client_netloc = parsed_url.netloc.replace(hostname, "127.0.0.1", 1)
        return urlunsplit(
            (
                parsed_url.scheme,
                client_netloc,
                parsed_url.path,
                parsed_url.query,
                parsed_url.fragment,
            )
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
