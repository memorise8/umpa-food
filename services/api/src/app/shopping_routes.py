from datetime import UTC, datetime
from http import HTTPStatus
from uuid import UUID

from fastapi import APIRouter
from pydantic import AwareDatetime
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from app.models import PurchaseRecord, ShoppingList, ShoppingListItem
from app.planner_schemas import ShoppingListCreateRequest, ShoppingListItemPatch
from app.services.planner_api import (
    PlannerResourceNotFoundError,
    demo_household,
    owned_plan,
)
from app.services.price_history import get_price_history
from app.services.shopping import create_shopping_list, record_purchase
from app.shopping_schemas import (
    PriceHistoryResponse,
    PurchaseCommand,
    PurchaseRecordResponse,
    ShoppingListCommand,
    ShoppingListItemResponse,
    ShoppingListResponse,
)


def create_shopping_router(factory: sessionmaker[Session]) -> APIRouter:
    router = APIRouter()

    @router.post(
        "/meal-plans/{meal_plan_id}/shopping-list",
        status_code=HTTPStatus.CREATED,
    )
    def post_shopping_list(
        meal_plan_id: UUID,
        payload: ShoppingListCreateRequest,
    ) -> ShoppingListResponse:
        plan_id = str(meal_plan_id)
        with factory() as session:
            household, _preference = demo_household(session)
            owned_plan(session, household.id, plan_id)
        created = create_shopping_list(
            factory,
            ShoppingListCommand(
                meal_plan_id=plan_id,
                idempotency_key=payload.idempotency_key,
                as_of=payload.as_of,
            ),
        )
        return _shopping_response(created)

    @router.get(
        "/shopping-lists/{shopping_list_id}",
    )
    def get_shopping_list(shopping_list_id: UUID) -> ShoppingListResponse:
        with factory() as session:
            shopping_list = _owned_shopping_list(session, str(shopping_list_id))
            return _shopping_response(shopping_list)

    @router.patch(
        "/shopping-list-items/{shopping_list_item_id}",
    )
    def patch_shopping_item(
        shopping_list_item_id: UUID,
        payload: ShoppingListItemPatch,
    ) -> ShoppingListItemResponse:
        with factory.begin() as session:
            item = _owned_shopping_item(session, str(shopping_list_item_id))
            item.checked = payload.checked
            session.flush()
            return ShoppingListItemResponse.model_validate(item)

    @router.post(
        "/purchases",
        status_code=HTTPStatus.CREATED,
    )
    def post_purchase(payload: PurchaseCommand) -> PurchaseRecordResponse:
        with factory() as session:
            _owned_shopping_item(session, payload.shopping_list_item_id)
        return _purchase_response(record_purchase(factory, payload))

    @router.get(
        "/purchases/history",
    )
    def get_purchase_history() -> list[PurchaseRecordResponse]:
        with factory() as session:
            household, _preference = demo_household(session)
            purchases = session.scalars(
                select(PurchaseRecord)
                .where(PurchaseRecord.household_id == household.id)
                .order_by(PurchaseRecord.purchased_at.desc(), PurchaseRecord.id.desc())
            ).all()
            return [_purchase_response(purchase) for purchase in purchases]

    @router.get("/price-history")
    def get_household_price_history(as_of: AwareDatetime) -> PriceHistoryResponse:
        with factory() as session:
            household, _preference = demo_household(session)
            return get_price_history(session, household.id, as_of)

    return router


def _owned_shopping_list(session: Session, shopping_list_id: str) -> ShoppingList:
    household, _preference = demo_household(session)
    shopping_list = session.scalar(
        select(ShoppingList)
        .where(
            ShoppingList.id == shopping_list_id,
            ShoppingList.household_id == household.id,
        )
        .options(selectinload(ShoppingList.items))
    )
    if shopping_list is None:
        raise PlannerResourceNotFoundError.shopping_list(shopping_list_id)
    return shopping_list


def _owned_shopping_item(session: Session, item_id: str) -> ShoppingListItem:
    household, _preference = demo_household(session)
    item = session.scalar(
        select(ShoppingListItem)
        .join(ShoppingList)
        .where(
            ShoppingListItem.id == item_id,
            ShoppingList.household_id == household.id,
        )
    )
    if item is None:
        raise PlannerResourceNotFoundError.shopping_list_item(item_id)
    return item


def _shopping_response(shopping_list: ShoppingList) -> ShoppingListResponse:
    return ShoppingListResponse.model_validate(shopping_list).model_copy(
        update={"created_at": _as_utc(shopping_list.created_at)}
    )


def _purchase_response(purchase: PurchaseRecord) -> PurchaseRecordResponse:
    return PurchaseRecordResponse.model_validate(purchase).model_copy(
        update={"purchased_at": _as_utc(purchase.purchased_at)}
    )


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value
