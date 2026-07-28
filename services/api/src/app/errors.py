from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, JsonValue
from starlette.exceptions import HTTPException

from app.services.meal_change import StaleMealPlanError
from app.services.meal_plans import (
    HouseholdServingsMismatchError,
    LockedMealMutationError,
    MealPlanRegenerationBlockedError,
)
from app.services.planner_api import OverBudgetError, PlannerResourceNotFoundError

type ErrorDetails = dict[str, JsonValue] | list[dict[str, JsonValue]]


class ErrorBody(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str
    message: str
    details: ErrorDetails


class ErrorEnvelope(BaseModel):
    model_config = ConfigDict(frozen=True)

    error: ErrorBody


class UnsupportedUnitConversionError(Exception):
    __slots__ = ("from_unit", "to_unit")

    def __init__(self, from_unit: str, to_unit: str) -> None:
        self.from_unit = from_unit
        self.to_unit = to_unit
        super().__init__(from_unit, to_unit)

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

    @app.exception_handler(PlannerResourceNotFoundError)
    async def handle_resource_not_found(
        _request: Request,
        exception: PlannerResourceNotFoundError,
    ) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="NOT_FOUND",
                message="Resource not found",
                details={"reason": str(exception)},
            )
        )
        return JSONResponse(
            status_code=HTTPStatus.NOT_FOUND,
            content=envelope.model_dump(),
        )

    @app.exception_handler(LockedMealMutationError)
    async def handle_locked_meal(
        _request: Request,
        exception: LockedMealMutationError,
    ) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="LOCKED_MEAL",
                message="Locked meal cannot be replaced",
                details={"planned_meal_id": exception.planned_meal_id},
            )
        )
        return JSONResponse(
            status_code=HTTPStatus.CONFLICT,
            content=envelope.model_dump(),
        )

    @app.exception_handler(MealPlanRegenerationBlockedError)
    async def handle_regeneration_blocked(
        _request: Request,
        exception: MealPlanRegenerationBlockedError,
    ) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="MEAL_PLAN_REGENERATION_BLOCKED",
                message="Committed meal plan cannot be regenerated",
                details={
                    "meal_plan_id": exception.meal_plan_id,
                    "reason": exception.reason,
                },
            )
        )
        return JSONResponse(
            status_code=HTTPStatus.CONFLICT,
            content=envelope.model_dump(),
        )

    @app.exception_handler(OverBudgetError)
    async def handle_over_budget(
        _request: Request,
        exception: OverBudgetError,
    ) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="OVER_BUDGET",
                message="No feasible meal plan fits the weekly budget",
                details={"weekly_budget_krw": exception.weekly_budget_krw},
            )
        )
        return JSONResponse(
            status_code=HTTPStatus.UNPROCESSABLE_ENTITY,
            content=envelope.model_dump(),
        )

    @app.exception_handler(HouseholdServingsMismatchError)
    async def handle_servings_mismatch(
        _request: Request,
        exception: HouseholdServingsMismatchError,
    ) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="HOUSEHOLD_SERVINGS_MISMATCH",
                message="Servings must match household member count",
                details={
                    "expected_servings": exception.expected_servings,
                    "requested_servings": exception.requested_servings,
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

    _install_stale_meal_plan_handler(app)


def _install_stale_meal_plan_handler(app: FastAPI) -> None:
    @app.exception_handler(StaleMealPlanError)
    async def handle_stale_meal_plan(
        _request: Request,
        exception: StaleMealPlanError,
    ) -> JSONResponse:
        envelope = ErrorEnvelope(
            error=ErrorBody(
                code="STALE_MEAL_PLAN",
                message="Meal plan changed since it was displayed",
                details={"meal_plan_id": exception.meal_plan_id},
            )
        )
        return JSONResponse(
            status_code=HTTPStatus.CONFLICT,
            content=envelope.model_dump(),
        )
