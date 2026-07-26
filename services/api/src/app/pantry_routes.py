from datetime import UTC, datetime
from http import HTTPStatus

from fastapi import APIRouter, Response
from sqlalchemy.orm import Session, sessionmaker

from app.models import PantryItem
from app.pantry_schemas import PantryItemCreate, PantryItemPatch, PantryItemResponse
from app.services.pantry import (
    create_pantry_item,
    delete_pantry_item,
    list_pantry_items,
    patch_pantry_item,
)


def create_pantry_router(factory: sessionmaker[Session]) -> APIRouter:
    router = APIRouter()

    @router.get("/pantry")
    def get_pantry() -> list[PantryItemResponse]:
        with factory() as session:
            return [_pantry_response(item) for item in list_pantry_items(session)]

    @router.post("/pantry", status_code=HTTPStatus.CREATED)
    def post_pantry(payload: PantryItemCreate) -> PantryItemResponse:
        with factory.begin() as session:
            item = create_pantry_item(session, payload)
            return _pantry_response(item)

    @router.patch("/pantry/{item_id}")
    def patch_pantry(item_id: str, payload: PantryItemPatch) -> PantryItemResponse:
        with factory.begin() as session:
            item = patch_pantry_item(session, item_id, payload)
            return _pantry_response(item)

    @router.delete("/pantry/{item_id}", status_code=HTTPStatus.NO_CONTENT)
    def delete_pantry(item_id: str) -> Response:
        with factory.begin() as session:
            delete_pantry_item(session, item_id)
        return Response(status_code=HTTPStatus.NO_CONTENT)

    return router


def _pantry_response(item: PantryItem) -> PantryItemResponse:
    return PantryItemResponse.model_validate(item).model_copy(
        update={
            "purchased_at": _as_utc(item.purchased_at),
            "expires_at": _as_utc(item.expires_at),
        }
    )


def _as_utc(value: datetime | None) -> datetime | None:
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value
