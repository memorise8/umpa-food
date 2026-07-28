from importlib.metadata import version

from fastapi import FastAPI
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings
from app.cors import ErrorEnvelopeCORSMiddleware
from app.data_routes import create_data_router
from app.database import create_database_engine, create_session_factory
from app.errors import UnsupportedUnitConversionError, install_error_handlers
from app.schemas import HealthResponse, UnitConversionRequest
from app.services.ai_adapter import OpenAIIntentAdapter


def create_app(
    factory: sessionmaker[Session] | None = None,
    intent_adapter: OpenAIIntentAdapter | None = None,
) -> FastAPI:
    settings = get_settings()
    session_factory = factory or create_session_factory(create_database_engine(settings))
    application = FastAPI(title="Umpa Food API", version=version("umpa-food-api"))
    application.add_middleware(
        ErrorEnvelopeCORSMiddleware,
        allow_origins=list(settings.allowed_cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_error_handlers(application)
    application.include_router(create_data_router(session_factory, intent_adapter))

    @application.get("/health")
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service="umpa-food-api",
            version=version("umpa-food-api"),
        )

    @application.post("/units/convert")
    def reject_unsupported_conversion(payload: UnitConversionRequest) -> None:
        raise UnsupportedUnitConversionError(
            from_unit=payload.from_unit,
            to_unit=payload.to_unit,
        )

    return application


app = create_app()
