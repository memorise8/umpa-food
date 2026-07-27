from datetime import UTC, datetime, timedelta

import pytest

from app.errors import UnsupportedUnitConversionError
from app.services.pricing import (
    PriceEstimate,
    PriceEstimateRequest,
    PriceObservation,
    PriceObservationScope,
    PriceSource,
    PricingIngredient,
    estimate_price,
)
from app.services.units import IngredientUnitMetadata, Quantity, convert_quantity


@pytest.mark.parametrize(
    ("quantity", "to_unit", "expected"),
    [
        (Quantity(value=2, unit="kg"), "g", Quantity(value=2000, unit="g")),
        (Quantity(value=1500, unit="g"), "kg", Quantity(value=1.5, unit="kg")),
        (Quantity(value=2, unit="L"), "ml", Quantity(value=2000, unit="ml")),
        (Quantity(value=1, unit="큰술"), "작은술", Quantity(value=3, unit="작은술")),
        (Quantity(value=2, unit="작은술"), "큰술", Quantity(value=2 / 3, unit="큰술")),
        (Quantity(value=4, unit="개"), "개", Quantity(value=4, unit="개")),
        (Quantity(value=1, unit="봉"), "봉", Quantity(value=1, unit="봉")),
        (Quantity(value=2, unit="팩"), "팩", Quantity(value=2, unit="팩")),
    ],
)
def test_convert_quantity_converts_supported_units(
    quantity: Quantity,
    to_unit: str,
    expected: Quantity,
) -> None:
    # Given
    metadata = IngredientUnitMetadata(grams_per_piece=50, grams_per_milliliter=None)

    # When
    result = convert_quantity(quantity, to_unit, metadata)

    # Then
    assert result == expected


def test_convert_quantity_converts_piece_to_mass_when_piece_mass_is_known() -> None:
    # Given
    metadata = IngredientUnitMetadata(grams_per_piece=50, grams_per_milliliter=None)

    # When
    result = convert_quantity(Quantity(value=2, unit="개"), "g", metadata)

    # Then
    assert result == Quantity(value=100, unit="g")


def test_convert_quantity_converts_mass_to_piece_when_piece_mass_is_known() -> None:
    # Given
    metadata = IngredientUnitMetadata(grams_per_piece=50, grams_per_milliliter=None)

    # When
    result = convert_quantity(Quantity(value=0.1, unit="kg"), "개", metadata)

    # Then
    assert result == Quantity(value=2, unit="개")


def test_convert_quantity_rejects_piece_mass_conversion_when_piece_mass_is_missing() -> None:
    # Given
    metadata = IngredientUnitMetadata(grams_per_piece=None, grams_per_milliliter=None)

    # When / Then
    with pytest.raises(UnsupportedUnitConversionError) as exception_info:
        convert_quantity(Quantity(value=2, unit="개"), "g", metadata)
    assert exception_info.value.from_unit == "개"
    assert exception_info.value.to_unit == "g"


def test_convert_quantity_retains_spoon_seasoning_without_density() -> None:
    # Given
    metadata = IngredientUnitMetadata(grams_per_piece=None, grams_per_milliliter=None)

    # When
    retained = convert_quantity(Quantity(value=1, unit="큰술"), "큰술", metadata)

    # Then
    assert retained == Quantity(value=1, unit="큰술")
    with pytest.raises(UnsupportedUnitConversionError):
        convert_quantity(Quantity(value=1, unit="큰술"), "g", metadata)


def test_convert_quantity_uses_explicit_density_for_spoon_to_mass() -> None:
    # Given
    metadata = IngredientUnitMetadata(grams_per_piece=None, grams_per_milliliter=0.8)

    # When
    result = convert_quantity(Quantity(value=1, unit="큰술"), "g", metadata)

    # Then
    assert result == Quantity(value=12, unit="g")


@pytest.mark.parametrize("density", [float("inf"), "not-a-number"])
def test_convert_quantity_rejects_non_finite_or_nonnumeric_density(
    density: float | str,
) -> None:
    # Given
    metadata = IngredientUnitMetadata(grams_per_piece=None, grams_per_milliliter=density)

    # When / Then
    with pytest.raises(UnsupportedUnitConversionError) as exception_info:
        convert_quantity(Quantity(value=1, unit="큰술"), "g", metadata)
    assert exception_info.value.from_unit == "큰술"
    assert exception_info.value.to_unit == "g"


@pytest.mark.parametrize(
    ("from_unit", "to_unit"),
    [(" cup", "g"), ("cup", "g"), ("개", "봉"), ("그램", "g")],
)
def test_convert_quantity_rejects_malformed_or_unsupported_units(
    from_unit: str,
    to_unit: str,
) -> None:
    # Given
    metadata = IngredientUnitMetadata(grams_per_piece=None, grams_per_milliliter=None)

    # When / Then
    with pytest.raises(UnsupportedUnitConversionError) as exception_info:
        convert_quantity(Quantity(value=1, unit=from_unit), to_unit, metadata)
    assert exception_info.value.from_unit == from_unit
    assert exception_info.value.to_unit == to_unit


def test_estimate_price_prefers_recent_household_median_and_rounds_krw() -> None:
    # Given
    now = datetime(2026, 7, 23, tzinfo=UTC)
    request = PriceEstimateRequest(
        ingredient=PricingIngredient(
            seed_price_krw=9_999,
            unit_metadata=IngredientUnitMetadata(grams_per_piece=50, grams_per_milliliter=None),
        ),
        required_quantity=Quantity(value=5, unit="개"),
        household_id="home-1",
        observations=(
            PriceObservation(
                4_001,
                10,
                "개",
                "home-1",
                now - timedelta(days=1),
                PriceObservationScope.HOUSEHOLD,
            ),
            PriceObservation(
                6_001,
                10,
                "개",
                "home-1",
                now - timedelta(days=2),
                PriceObservationScope.HOUSEHOLD,
            ),
            PriceObservation(
                1_000,
                10,
                "개",
                None,
                now - timedelta(days=1),
                PriceObservationScope.DEMO,
            ),
        ),
        as_of=now,
    )

    # When
    result = estimate_price(request)

    # Then
    assert result == PriceEstimate(amount_krw=2_501, source=PriceSource.HOUSEHOLD_MEDIAN)


def test_estimate_price_uses_demo_median_without_other_household_prices() -> None:
    # Given
    now = datetime(2026, 7, 23, tzinfo=UTC)
    request = PriceEstimateRequest(
        ingredient=PricingIngredient(
            seed_price_krw=9_999,
            unit_metadata=IngredientUnitMetadata(grams_per_piece=None, grams_per_milliliter=None),
        ),
        required_quantity=Quantity(value=100, unit="g"),
        household_id="home-1",
        observations=(
            PriceObservation(
                1_001,
                100,
                "g",
                None,
                now - timedelta(days=1),
                PriceObservationScope.DEMO,
            ),
            PriceObservation(
                9_999,
                100,
                "g",
                "home-2",
                now - timedelta(days=2),
                PriceObservationScope.HOUSEHOLD,
            ),
        ),
        as_of=now,
    )

    # When
    result = estimate_price(request)

    # Then
    assert result == PriceEstimate(amount_krw=1_001, source=PriceSource.DEMO_MEDIAN)


def test_estimate_price_characterizes_demo_median_across_full_history() -> None:
    # Given: demo observations both inside and outside the household history window
    now = datetime(2026, 7, 23, tzinfo=UTC)
    request = PriceEstimateRequest(
        ingredient=PricingIngredient(
            seed_price_krw=9_999,
            unit_metadata=IngredientUnitMetadata(
                grams_per_piece=None,
                grams_per_milliliter=None,
            ),
        ),
        required_quantity=Quantity(value=100, unit="g"),
        household_id="home-1",
        observations=(
            PriceObservation(
                1_000,
                100,
                "g",
                None,
                now - timedelta(days=180),
                PriceObservationScope.DEMO,
            ),
            PriceObservation(
                3_000,
                100,
                "g",
                None,
                now - timedelta(days=1),
                PriceObservationScope.DEMO,
            ),
        ),
        as_of=now,
    )

    # When: the current fallback behavior estimates the required package
    result = estimate_price(request)

    # Then: the whole-demo median remains the characterized fallback
    assert result == PriceEstimate(amount_krw=2_000, source=PriceSource.DEMO_MEDIAN)


def test_estimate_price_uses_seed_price_when_demo_price_is_missing() -> None:
    # Given
    now = datetime(2026, 7, 23, tzinfo=UTC)
    request = PriceEstimateRequest(
        ingredient=PricingIngredient(
            seed_price_krw=1_235,
            unit_metadata=IngredientUnitMetadata(grams_per_piece=None, grams_per_milliliter=None),
        ),
        required_quantity=Quantity(value=100, unit="g"),
        household_id="home-1",
        observations=(
            PriceObservation(
                9_999,
                100,
                "g",
                "home-1",
                now - timedelta(days=91),
                PriceObservationScope.HOUSEHOLD,
            ),
        ),
        as_of=now,
    )

    # When
    result = estimate_price(request)

    # Then
    assert result == PriceEstimate(amount_krw=1_235, source=PriceSource.SEED)
