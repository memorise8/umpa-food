from datetime import UTC, datetime

from app.models import Ingredient, IngredientPrice
from app.services.pricing import PriceObservation, PriceObservationScope
from app.services.units import IngredientUnitMetadata


def price_observations(
    prices: list[IngredientPrice],
    household_id: str,
) -> tuple[PriceObservation, ...]:
    return tuple(
        PriceObservation(
            price_krw=price.price_krw,
            package_size=price.package_size,
            package_unit=price.package_unit,
            household_id=price.household_id,
            observed_at=aware_datetime(price.observed_at),
            scope=(
                PriceObservationScope.HOUSEHOLD
                if price.household_id == household_id
                and price.source in {"actual_purchase", "household"}
                else PriceObservationScope.DEMO
            ),
        )
        for price in prices
    )


def unit_metadata(ingredient: Ingredient) -> IngredientUnitMetadata:
    return IngredientUnitMetadata(
        grams_per_piece=ingredient.grams_per_piece,
        grams_per_milliliter=None,
    )


def aware_datetime(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)
