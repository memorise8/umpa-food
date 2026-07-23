from enum import StrEnum
from functools import lru_cache
from typing import assert_never

from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(StrEnum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="API_",
        extra="ignore",
        frozen=True,
    )

    environment: Environment = Environment.DEVELOPMENT
    database_url: str = "sqlite:///./data/umpa-food.db"
    cors_origins: tuple[str, ...] = ()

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


@lru_cache
def get_settings() -> Settings:
    return Settings()
