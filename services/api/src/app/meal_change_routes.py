from uuid import UUID

from fastapi import APIRouter
from sqlalchemy.orm import Session, sessionmaker

from app.ai_schemas import IntentReason, NaturalLanguageCommandRequest
from app.config import get_settings
from app.meal_change_schemas import MealPlanChangeRequest, MealPlanChangeResponse
from app.services.ai_adapter import MEAL_CHANGE_INTENTS, OpenAIIntentAdapter
from app.services.meal_change import apply_meal_change


def create_meal_change_router(
    factory: sessionmaker[Session],
    intent_adapter: OpenAIIntentAdapter | None = None,
) -> APIRouter:
    router = APIRouter()
    adapter = intent_adapter or OpenAIIntentAdapter(get_settings())

    @router.post("/meal-plans/{meal_plan_id}/change")
    def post_change(
        meal_plan_id: UUID,
        payload: MealPlanChangeRequest,
    ) -> MealPlanChangeResponse:
        resolution = adapter.infer(
            NaturalLanguageCommandRequest(
                text=payload.text,
                allowed_intents=MEAL_CHANGE_INTENTS,
            )
        )
        execution = apply_meal_change(
            factory,
            str(meal_plan_id),
            resolution.intent,
            payload.expected_plan_signature,
        )
        guidance = execution.guidance_ko
        if resolution.reason is IntentReason.BACKEND_DISABLED:
            guidance = f"AI 연결 없이 안전한 규칙으로 요청을 확인했어요. {guidance}"
        return MealPlanChangeResponse(
            before=execution.before,
            after=execution.after,
            differences=execution.differences,
            applied=execution.applied,
            guidance_ko=guidance,
            resolution=resolution,
        )

    return router
