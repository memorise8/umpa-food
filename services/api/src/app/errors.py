from dataclasses import dataclass
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, JsonValue
from starlette.exceptions import HTTPException

type ErrorDetails = dict[str, JsonValue] | list[dict[str, JsonValue]]


class ErrorBody(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str
    message: str
    details: ErrorDetails


class ErrorEnvelope(BaseModel):
    model_config = ConfigDict(frozen=True)

    error: ErrorBody


@dataclass(frozen=True, slots=True)
class UnsupportedUnitConversionError(Exception):
    from_unit: str
    to_unit: str

    def __str__(self) -> str:
        return f"unsupported conversion from {self.from_unit} to {self.to_unit}"


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request,
        exception: RequestValidationError,
    ) -> JSONResponse:
        details: list[dict[str, JsonValue]] = [
            {
                "field": ".".join(str(segment) for segment in error["loc"]),
                "message": error["msg"],
                "type": error["type"],
            }
            for error in exception.errors()
        ]
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="VALIDATION_ERROR",
                message="Request validation failed",
                details=details,
            )
        )
        return JSONResponse(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            content=envelope.model_dump(),
        )

    @app.exception_handler(UnsupportedUnitConversionError)
    async def handle_unsupported_conversion(
        _request: Request,
        exception: UnsupportedUnitConversionError,
    ) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="INVALID_UNIT_CONVERSION",
                message="Unsupported unit conversion",
                details={
                    "from_unit": exception.from_unit,
                    "to_unit": exception.to_unit,
                },
            )
        )
        return JSONResponse(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            content=envelope.model_dump(),
        )

    @app.exception_handler(HTTPException)
    async def handle_http_error(_request: Request, exception: HTTPException) -> JSONResponse:
        code = "NOT_FOUND" if exception.status_code == HTTPStatus.NOT_FOUND else "HTTP_ERROR"
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code=code,
                message=str(exception.detail),
                details={"status_code": exception.status_code},
            )
        )
        return JSONResponse(status_code=exception.status_code, content=envelope.model_dump())

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, _exception: Exception) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="INTERNAL_SERVER_ERROR",
                message="Internal server error",
                details={},
            )
        )
        return JSONResponse(
            status_code=HTTPStatus.INTERNAL_SERVER_ERROR,
            content=envelope.model_dump(),
        )
