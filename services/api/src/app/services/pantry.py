from http import HTTPStatus

from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException

from app.models import Household, Ingredient, PantryItem
from app.pantry_schemas import PantryItemCreate, PantryItemPatch
from app.services.units import IngredientUnitMetadata, Quantity, convert_quantity


def list_pantry_items(session: Session) -> list[PantryItem]:
    return list(session.scalars(select(PantryItem).order_by(PantryItem.id)).all())


def create_pantry_item(session: Session, payload: PantryItemCreate) -> PantryItem:
    ingredient = _get_ingredient(session, payload.ingredient_id)
    _require_household(session, payload.household_id)
    normalized = _normalize(ingredient, payload.quantity, payload.unit)
    item = PantryItem(
        household_id=payload.household_id,
        ingredient_id=payload.ingredient_id,
        quantity=payload.quantity,
        unit=payload.unit,
        normalized_quantity=normalized.value,
        normalized_unit=normalized.unit,
        storage_location=payload.storage_location,
        purchased_at=payload.purchased_at,
        expires_at=payload.expires_at,
        opened=payload.opened,
    )
    session.add(item)
    session.flush()
    return item


def patch_pantry_item(
    session: Session,
    item_id: str,
    payload: PantryItemPatch,
) -> PantryItem:
    item = _get_pantry_item(session, item_id)
    quantity = payload.quantity if payload.quantity is not None else item.quantity
    unit = payload.unit if payload.unit is not None else item.unit
    normalized = _normalize(item.ingredient, quantity, unit)

    item.quantity = quantity
    item.unit = unit
    item.normalized_quantity = normalized.value
    item.normalized_unit = normalized.unit
    if payload.storage_location is not None:
        item.storage_location = payload.storage_location
    if "purchased_at" in payload.model_fields_set:
        item.purchased_at = payload.purchased_at
    if "expires_at" in payload.model_fields_set:
        item.expires_at = payload.expires_at
    if payload.opened is not None:
        item.opened = payload.opened
    session.flush()
    return item


def delete_pantry_item(session: Session, item_id: str) -> None:
    session.delete(_get_pantry_item(session, item_id))


def _normalize(ingredient: Ingredient, quantity: float, unit: str) -> Quantity:
    return convert_quantity(
        Quantity(value=quantity, unit=unit),
        ingredient.default_unit,
        IngredientUnitMetadata(
            grams_per_piece=ingredient.grams_per_piece,
            grams_per_milliliter=None,
        ),
    )


def _get_pantry_item(session: Session, item_id: str) -> PantryItem:
    item = session.get(PantryItem, item_id)
    if item is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, "Pantry item not found")
    return item


def _get_ingredient(session: Session, ingredient_id: str) -> Ingredient:
    ingredient = session.get(Ingredient, ingredient_id)
    if ingredient is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, "Ingredient not found")
    return ingredient


def _require_household(session: Session, household_id: str) -> None:
    if session.get(Household, household_id) is None:
        raise HTTPException(HTTPStatus.NOT_FOUND, "Household not found")
