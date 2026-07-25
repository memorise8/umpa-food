from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Final

from app.errors import UnsupportedUnitConversionError


class Unit(StrEnum):
    GRAM = "g"
    KILOGRAM = "kg"
    MILLILITER = "ml"
    LITER = "L"
    PIECE = "개"
    BAG = "봉"
    PACK = "팩"
    TABLESPOON = "큰술"
    TEASPOON = "작은술"


class UnitDimension(StrEnum):
    MASS = "mass"
    VOLUME = "volume"
    DISCRETE = "discrete"


@dataclass(frozen=True, slots=True)
class Quantity:
    value: float
    unit: str


@dataclass(frozen=True, slots=True)
class IngredientUnitMetadata:
    grams_per_piece: float | None
    grams_per_milliliter: float | str | None


_MASS_IN_GRAMS: Final[dict[Unit, Decimal]] = {
    Unit.GRAM: Decimal(1),
    Unit.KILOGRAM: Decimal(1000),
}
_VOLUME_IN_MILLILITERS: Final[dict[Unit, Decimal]] = {
    Unit.MILLILITER: Decimal(1),
    Unit.LITER: Decimal(1000),
    Unit.TABLESPOON: Decimal(15),
    Unit.TEASPOON: Decimal(5),
}


def convert_quantity(
    quantity: Quantity,
    to_unit: str,
    metadata: IngredientUnitMetadata,
) -> Quantity:
    """Convert a quantity only where the ingredient metadata proves the conversion."""
    from_parsed = _parse_unit(quantity.unit, to_unit)
    to_parsed = _parse_unit(to_unit, quantity.unit)
    source_value = Decimal(str(quantity.value))

    match (from_parsed, to_parsed):
        case (same, same_target) if same == same_target:
            return Quantity(value=quantity.value, unit=to_parsed.value)
        case _:
            return _convert_distinct_units(
                source_value,
                from_parsed,
                to_parsed,
                metadata,
            )


def _parse_unit(raw_unit: str, other_unit: str) -> Unit:
    try:
        return Unit(raw_unit)
    except ValueError:
        raise UnsupportedUnitConversionError(from_unit=raw_unit, to_unit=other_unit) from None


def _convert_distinct_units(
    value: Decimal,
    from_unit: Unit,
    to_unit: Unit,
    metadata: IngredientUnitMetadata,
) -> Quantity:
    match (_dimension(from_unit), _dimension(to_unit)):
        case (UnitDimension.MASS, UnitDimension.MASS):
            converted = value * _MASS_IN_GRAMS[from_unit] / _MASS_IN_GRAMS[to_unit]
        case (UnitDimension.VOLUME, UnitDimension.VOLUME):
            converted = value * _VOLUME_IN_MILLILITERS[from_unit] / _VOLUME_IN_MILLILITERS[to_unit]
        case (UnitDimension.DISCRETE, UnitDimension.MASS) if from_unit is Unit.PIECE:
            converted = (
                value * _required_piece_mass(metadata, from_unit, to_unit) / _MASS_IN_GRAMS[to_unit]
            )
        case (UnitDimension.MASS, UnitDimension.DISCRETE) if to_unit is Unit.PIECE:
            converted = (
                value
                * _MASS_IN_GRAMS[from_unit]
                / _required_piece_mass(
                    metadata,
                    from_unit,
                    to_unit,
                )
            )
        case (UnitDimension.VOLUME, UnitDimension.MASS):
            converted = (
                value
                * _VOLUME_IN_MILLILITERS[from_unit]
                * _required_density(
                    metadata,
                    from_unit,
                    to_unit,
                )
                / _MASS_IN_GRAMS[to_unit]
            )
        case (UnitDimension.MASS, UnitDimension.VOLUME):
            converted = (
                value
                * _MASS_IN_GRAMS[from_unit]
                / _required_density(
                    metadata,
                    from_unit,
                    to_unit,
                )
                / _VOLUME_IN_MILLILITERS[to_unit]
            )
        case _:
            raise UnsupportedUnitConversionError(from_unit=from_unit.value, to_unit=to_unit.value)
    return Quantity(value=float(converted), unit=to_unit.value)


def _dimension(unit: Unit) -> UnitDimension:
    match unit:
        case Unit.GRAM | Unit.KILOGRAM:
            return UnitDimension.MASS
        case Unit.MILLILITER | Unit.LITER | Unit.TABLESPOON | Unit.TEASPOON:
            return UnitDimension.VOLUME
        case Unit.PIECE | Unit.BAG | Unit.PACK:
            return UnitDimension.DISCRETE


def _required_piece_mass(
    metadata: IngredientUnitMetadata,
    from_unit: Unit,
    to_unit: Unit,
) -> Decimal:
    match metadata.grams_per_piece:
        case value if value is not None and value > 0:
            return Decimal(str(value))
        case _:
            raise UnsupportedUnitConversionError(from_unit=from_unit.value, to_unit=to_unit.value)


def _required_density(
    metadata: IngredientUnitMetadata,
    from_unit: Unit,
    to_unit: Unit,
) -> Decimal:
    match _finite_positive_decimal(metadata.grams_per_milliliter):
        case Decimal() as value:
            return value
        case _:
            raise UnsupportedUnitConversionError(from_unit=from_unit.value, to_unit=to_unit.value)


def _finite_positive_decimal(value: float | str | None) -> Decimal | None:
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return None
    if parsed.is_finite() and parsed > 0:
        return parsed
    return None
