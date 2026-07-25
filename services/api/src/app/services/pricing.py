from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from enum import StrEnum

from app.services.units import (
    IngredientUnitMetadata,
    Quantity,
    convert_quantity,
)


class PriceSource(StrEnum):
    HOUSEHOLD_MEDIAN = "household_median"
    DEMO_MEDIAN = "demo_median"
    SEED = "seed"


class PriceObservationScope(StrEnum):
    HOUSEHOLD = "household"
    DEMO = "demo"


@dataclass(frozen=True, slots=True)
class PricingIngredient:
    seed_price_krw: int
    unit_metadata: IngredientUnitMetadata


@dataclass(frozen=True, slots=True)
class PriceObservation:
    price_krw: int
    package_size: float
    package_unit: str
    household_id: str | None
    observed_at: datetime
    scope: PriceObservationScope


@dataclass(frozen=True, slots=True)
class PriceEstimateRequest:
    ingredient: PricingIngredient
    required_quantity: Quantity
    household_id: str
    observations: Sequence[PriceObservation]
    as_of: datetime


@dataclass(frozen=True, slots=True)
class PriceEstimate:
    amount_krw: int
    source: PriceSource


_HISTORY_WINDOW = timedelta(days=90)


def estimate_price(request: PriceEstimateRequest) -> PriceEstimate:
    """Estimate one required ingredient quantity using deterministic source precedence."""
    household_costs = tuple(
        _observation_cost(observation, request)
        for observation in request.observations
        if (
            observation.scope is PriceObservationScope.HOUSEHOLD
            and observation.household_id == request.household_id
            and _is_recent(observation.observed_at, request.as_of)
        )
    )
    match household_costs:
        case ():
            return _estimate_from_demo(request)
        case _:
            return PriceEstimate(
                amount_krw=_round_krw(_median(household_costs)),
                source=PriceSource.HOUSEHOLD_MEDIAN,
            )


def _estimate_from_demo(request: PriceEstimateRequest) -> PriceEstimate:
    costs = tuple(
        _observation_cost(observation, request)
        for observation in request.observations
        if observation.scope is PriceObservationScope.DEMO
    )
    match costs:
        case ():
            return PriceEstimate(
                amount_krw=request.ingredient.seed_price_krw,
                source=PriceSource.SEED,
            )
        case _:
            return PriceEstimate(
                amount_krw=_round_krw(_median(costs)),
                source=PriceSource.DEMO_MEDIAN,
            )


def _is_recent(observed_at: datetime, as_of: datetime) -> bool:
    return as_of - _HISTORY_WINDOW <= observed_at <= as_of


def _observation_cost(observation: PriceObservation, request: PriceEstimateRequest) -> Decimal:
    package_quantity = convert_quantity(
        request.required_quantity,
        observation.package_unit,
        request.ingredient.unit_metadata,
    )
    return (
        Decimal(observation.price_krw)
        * Decimal(str(package_quantity.value))
        / Decimal(str(observation.package_size))
    )


def _median(values: Sequence[Decimal]) -> Decimal:
    ordered = sorted(values)
    middle = len(ordered) // 2
    match len(ordered) % 2:
        case 1:
            return ordered[middle]
        case 0:
            return (ordered[middle - 1] + ordered[middle]) / Decimal(2)
        case _:
            raise AssertionError


def _round_krw(value: Decimal) -> int:
    return int(value.quantize(Decimal(1), rounding=ROUND_HALF_UP))
