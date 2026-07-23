from importlib.metadata import version

from fastapi import FastAPI

from app.config import get_settings
from app.cors import ErrorEnvelopeCORSMiddleware
from app.errors import UnsupportedUnitConversionError, install_error_handlers
from app.schemas import HealthResponse, UnitConversionRequest


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(title="Umpa Food API", version=version("umpa-food-api"))
    application.add_middleware(
        ErrorEnvelopeCORSMiddleware,
        allow_origins=list(settings.allowed_cors_origins),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    install_error_handlers(application)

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
