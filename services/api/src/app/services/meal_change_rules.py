from dataclasses import dataclass, replace
from typing import Final, Literal, assert_never

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_schemas import CommandIntent
from app.meal_plan_schemas import MealSlot
from app.models import PlannedMeal, Recipe
from app.services.optimization import LockedMeal, OptimizationRequest

_FIXED_WEEKLY_BUDGET_KRW: Final = 150_000
_MAX_COOKING_MINUTES: Final = 30
_INTENT_SCORE: Final = 1_000_000
_FRIDAY_INDEX: Final = 4
_SPICY_RECIPE_NAMES: Final = frozenset(
    ("김치볶음밥", "제육볶음", "닭볶음탕", "닭갈비", "김치찌개", "비빔국수", "떡볶이", "두부김치")
)


@dataclass(frozen=True, slots=True)
class PreparedChange:
    request: OptimizationRequest
    weekly_budget_krw: int | None
    guidance_ko: str


@dataclass(frozen=True, slots=True)
class UnavailableChange:
    guidance_ko: str


type ChangePreparation = PreparedChange | UnavailableChange
type RemainingIntent = Literal[
    CommandIntent.FRIDAY_DINNER_CHICKEN,
    CommandIntent.MAX_30_MINUTES,
    CommandIntent.REDUCE_BEEF_USE_CABBAGE,
    CommandIntent.UNKNOWN,
    CommandIntent.GENERATE_MEAL_PLAN,
    CommandIntent.CREATE_SHOPPING_LIST,
    CommandIntent.ADD_PANTRY_ITEM,
]


def prepare_change(
    session: Session,
    request: OptimizationRequest,
    intent: CommandIntent,
    meals: list[PlannedMeal],
) -> ChangePreparation:
    match intent:
        case CommandIntent.REDUCE_BEEF:
            return PreparedChange(_score_beef(request), None, "소고기 사용을 줄여 다시 구성했어요.")
        case CommandIntent.KID_FRIENDLY:
            return PreparedChange(
                _score_spicy(request),
                None,
                "매운 메뉴의 우선순위를 낮춰 아이와 먹기 편하게 구성했어요.",
            )
        case CommandIntent.WEEKLY_BUDGET_150K:
            return PreparedChange(
                replace(
                    request,
                    weekly_budget_krw=max(
                        request.weekly_budget_krw,
                        _FIXED_WEEKLY_BUDGET_KRW,
                    ),
                ),
                _FIXED_WEEKLY_BUDGET_KRW,
                "주간 예산 15만원을 목표로 비용이 낮은 구성을 다시 확인했어요.",
            )
        case CommandIntent.USE_CABBAGE:
            return _cabbage_change(request)
        case (
            CommandIntent.FRIDAY_DINNER_CHICKEN
            | CommandIntent.MAX_30_MINUTES
            | CommandIntent.REDUCE_BEEF_USE_CABBAGE
            | CommandIntent.UNKNOWN
            | CommandIntent.GENERATE_MEAL_PLAN
            | CommandIntent.CREATE_SHOPPING_LIST
            | CommandIntent.ADD_PANTRY_ITEM
        ):
            return _prepare_remaining_change(session, request, intent, meals)
        case unreachable:
            assert_never(unreachable)


def _prepare_remaining_change(
    session: Session,
    request: OptimizationRequest,
    intent: RemainingIntent,
    meals: list[PlannedMeal],
) -> ChangePreparation:
    match intent:
        case CommandIntent.FRIDAY_DINNER_CHICKEN:
            return _friday_chicken_change(session, request, meals)
        case CommandIntent.MAX_30_MINUTES:
            preferences = replace(
                request.preferences,
                weekday_max_cooking_minutes=min(
                    request.preferences.weekday_max_cooking_minutes,
                    _MAX_COOKING_MINUTES,
                ),
                weekend_max_cooking_minutes=min(
                    request.preferences.weekend_max_cooking_minutes,
                    _MAX_COOKING_MINUTES,
                ),
            )
            return PreparedChange(
                replace(request, preferences=preferences),
                None,
                "잠그지 않은 식사는 30분 이내 메뉴로 다시 구성했어요.",
            )
        case CommandIntent.REDUCE_BEEF_USE_CABBAGE:
            cabbage = _cabbage_change(_score_beef(request))
            match cabbage:
                case PreparedChange(request=changed):
                    return PreparedChange(
                        changed,
                        None,
                        "소고기를 줄였어요.\n양배추 메뉴를 우선했어요.",
                    )
                case UnavailableChange():
                    return cabbage
                case unreachable:
                    assert_never(unreachable)
        case (
            CommandIntent.UNKNOWN
            | CommandIntent.GENERATE_MEAL_PLAN
            | CommandIntent.CREATE_SHOPPING_LIST
            | CommandIntent.ADD_PANTRY_ITEM
        ):
            return UnavailableChange("지원하지 않는 요청이라 기존 식단을 유지했어요.")
        case unreachable:
            assert_never(unreachable)


def _score_beef(request: OptimizationRequest) -> OptimizationRequest:
    return replace(
        request,
        candidates=tuple(
            replace(
                candidate,
                waste_score=candidate.waste_score
                + (_INTENT_SCORE if "beef" in candidate.recipe.ingredient_names else 0),
            )
            for candidate in request.candidates
        ),
    )


def _score_spicy(request: OptimizationRequest) -> OptimizationRequest:
    return replace(
        request,
        candidates=tuple(
            replace(
                candidate,
                waste_score=candidate.waste_score
                + (_INTENT_SCORE if candidate.recipe.catalog_key in _SPICY_RECIPE_NAMES else 0),
            )
            for candidate in request.candidates
        ),
    )


def _cabbage_change(request: OptimizationRequest) -> ChangePreparation:
    if not any("cabbage" in item.recipe.ingredient_names for item in request.candidates):
        return UnavailableChange(
            "양배추가 들어간 레시피가 없어 기존 식단을 유지했어요. "
            "양배추 레시피를 추가한 뒤 다시 요청해 주세요."
        )
    return PreparedChange(
        replace(
            request,
            candidates=tuple(
                replace(
                    candidate,
                    inventory_score=candidate.inventory_score
                    + (_INTENT_SCORE if "cabbage" in candidate.recipe.ingredient_names else 0),
                )
                for candidate in request.candidates
            ),
        ),
        None,
        "양배추 메뉴를 우선했어요.",
    )


def _friday_chicken_change(
    session: Session,
    request: OptimizationRequest,
    meals: list[PlannedMeal],
) -> ChangePreparation:
    friday = next(
        (
            meal
            for meal in meals
            if meal.day.plan_date.weekday() == _FRIDAY_INDEX and meal.slot == MealSlot.DINNER.value
        ),
        None,
    )
    if friday is None:
        return UnavailableChange("금요일 저녁 식사를 찾지 못해 기존 식단을 유지했어요.")
    if friday.locked:
        return UnavailableChange(
            "금요일 저녁이 잠겨 있어 변경하지 않았어요. 잠금을 유지한 기존 식단이에요."
        )
    chicken_ids = {
        candidate.recipe.recipe_id
        for candidate in request.candidates
        if "chicken" in candidate.recipe.ingredient_names
        and MealSlot.DINNER in candidate.recipe.meal_types
    }
    recipe = session.scalar(
        select(Recipe)
        .where(Recipe.id.in_(chicken_ids))
        .order_by(Recipe.estimated_cost_krw, Recipe.cooking_minutes, Recipe.name)
        .limit(1)
    )
    if recipe is None:
        return UnavailableChange("닭고기 저녁 레시피가 없어 기존 식단을 유지했어요.")
    return PreparedChange(
        replace(
            request,
            locked_meals=(
                *request.locked_meals,
                LockedMeal(
                    plan_date=friday.day.plan_date,
                    slot=MealSlot.DINNER,
                    recipe_id=recipe.id,
                ),
            ),
        ),
        None,
        "금요일 저녁을 닭고기 메뉴로 바꿔 다시 구성했어요.",
    )
