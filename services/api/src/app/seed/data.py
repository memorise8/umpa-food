from dataclasses import dataclass
from typing import Final

from app.models.recipe import NutritionPerServing


@dataclass(frozen=True, slots=True)
class IngredientSeed:
    canonical_name: str
    display_name_ko: str
    category: str
    unit: str
    price_krw: int
    allergens: tuple[str, ...] = ()
    grams_per_piece: float | None = None
    shelf_life_days: int | None = None
    storage_type: str = "pantry"
    default_package_size: float = 500.0
    default_package_unit: str | None = None


@dataclass(frozen=True, slots=True)
class RecipeIngredientSeed:
    canonical_name: str
    quantity: float
    unit: str


@dataclass(frozen=True, slots=True)
class RecipeSeed:
    name: str
    ingredients: tuple[RecipeIngredientSeed, ...]
    meal_types: tuple[str, ...]
    cooking_minutes: int
    difficulty: str
    nutrition_per_serving: NutritionPerServing
    estimated_cost_krw: int
    tags: tuple[str, ...]
    allergens: tuple[str, ...]
    instructions: tuple[str, ...]
    servings: int = 4


DEMO_OWNER_EMAIL: Final = "demo-family@umpa-food.local"
DEMO_OWNER_NAME: Final = "엄마"
DEMO_HOUSEHOLD_NAME: Final = "우리 가족"
REQUIRED_RECIPE_NAMES: Final[tuple[str, ...]] = (
    "김치볶음밥",
    "계란볶음밥",
    "야채볶음밥",
    "카레라이스",
    "짜장밥",
    "하이라이스",
    "참치마요덮밥",
    "소고기덮밥",
    "제육볶음",
    "돼지간장불고기",
    "소불고기",
    "닭볶음탕",
    "닭갈비",
    "안동찜닭",
    "고등어구이",
    "삼치구이",
    "김치찌개",
    "된장찌개",
    "순두부찌개",
    "소고기미역국",
    "소고기뭇국",
    "잔치국수",
    "비빔국수",
    "떡볶이",
    "돈가스",
    "토마토파스타",
    "두부김치",
    "떡만둣국",
    "유부초밥",
    "샌드위치",
)
INGREDIENTS: Final[tuple[IngredientSeed, ...]] = (
    IngredientSeed("rice", "밥", "곡류", "g", 3000),
    IngredientSeed(
        "egg",
        "달걀",
        "단백질",
        "개",
        6500,
        ("egg",),
        default_package_size=10.0,
    ),
    IngredientSeed(
        "onion",
        "양파",
        "채소",
        "개",
        1000,
        grams_per_piece=200.0,
        shelf_life_days=30,
        default_package_size=1.0,
        default_package_unit="개",
    ),
    IngredientSeed("kimchi", "김치", "반찬", "g", 12000),
    IngredientSeed("vegetables", "혼합 채소", "채소", "g", 4500),
    IngredientSeed("cabbage", "양배추", "채소", "g", 3000),
    IngredientSeed("beef", "소고기", "육류", "g", 16000),
    IngredientSeed("pork", "돼지고기", "육류", "g", 12000),
    IngredientSeed("chicken", "닭고기", "육류", "g", 11000),
    IngredientSeed("fish", "생선", "수산물", "g", 9000, ("fish",)),
    IngredientSeed(
        "tofu",
        "두부",
        "단백질",
        "모",
        2000,
        ("soy",),
        default_package_size=1.0,
    ),
    IngredientSeed("noodles", "면", "면류", "g", 3500, ("wheat",)),
    IngredientSeed("sauce", "한식 소스", "조미료", "g", 3500, ("soy", "wheat")),
    IngredientSeed("rice-cake", "떡", "곡류", "g", 3000),
    IngredientSeed(
        "bread",
        "식빵",
        "곡류",
        "장",
        3000,
        ("wheat", "milk", "egg"),
        default_package_size=10.0,
    ),
    IngredientSeed("tuna", "참치캔", "수산물", "g", 3600, ("fish",)),
    IngredientSeed("pasta", "파스타면", "면류", "g", 3800, ("wheat",)),
    IngredientSeed("tomato", "토마토소스", "소스", "g", 4000),
    IngredientSeed("dumpling", "만두", "냉동식품", "g", 6500, ("wheat", "soy", "egg")),
    IngredientSeed(
        "cheese",
        "치즈",
        "유제품",
        "장",
        4000,
        ("milk",),
        default_package_size=10.0,
    ),
    IngredientSeed("seaweed", "미역", "건어물", "g", 4500),
    IngredientSeed("fish-cake", "어묵", "수산물", "g", 3500, ("fish", "wheat")),
)
_CATALOG: Final = {item.canonical_name: item for item in INGREDIENTS}
_RECIPE_QUANTITY_BY_UNIT: Final = {"g": 200.0, "개": 4.0, "모": 2.0, "장": 4.0}


_BASES: Final = {
    "야채볶음밥": ("rice", "cabbage", "egg"),
    "제육볶음": ("pork", "vegetables", "sauce"),
    "돼지간장불고기": ("pork", "vegetables", "sauce"),
    "소불고기": ("beef", "vegetables", "sauce"),
    "닭볶음탕": ("chicken", "vegetables", "sauce"),
    "닭갈비": ("chicken", "rice-cake", "sauce"),
    "안동찜닭": ("chicken", "vegetables", "noodles"),
    "고등어구이": ("fish", "vegetables"),
    "삼치구이": ("fish", "vegetables"),
    "김치찌개": ("kimchi", "pork", "tofu"),
    "된장찌개": ("tofu", "vegetables", "sauce"),
    "순두부찌개": ("tofu", "egg", "vegetables"),
    "소고기미역국": ("beef", "seaweed", "vegetables"),
    "소고기뭇국": ("beef", "vegetables", "sauce"),
    "잔치국수": ("noodles", "vegetables", "egg"),
    "비빔국수": ("noodles", "sauce", "egg"),
    "떡볶이": ("rice-cake", "fish-cake", "sauce"),
    "돈가스": ("pork", "egg", "vegetables"),
    "토마토파스타": ("pasta", "tomato", "cheese"),
    "두부김치": ("tofu", "kimchi", "pork"),
    "떡만둣국": ("rice-cake", "dumpling", "egg"),
    "샌드위치": ("bread", "egg", "cheese"),
}


def _recipe(name: str, index: int) -> RecipeSeed:
    base = _BASES.get(name, ("rice", "vegetables", "egg"))
    allergens = tuple(sorted({tag for item in base for tag in _CATALOG[item].allergens}))
    meals = (
        ("breakfast", "lunch")
        if name in {"계란볶음밥", "소고기미역국", "소고기뭇국", "떡만둣국", "유부초밥", "샌드위치"}
        else ("lunch", "dinner")
    )
    return RecipeSeed(
        name,
        tuple(
            RecipeIngredientSeed(
                item,
                _RECIPE_QUANTITY_BY_UNIT[_CATALOG[item].unit],
                _CATALOG[item].unit,
            )
            for item in base
        ),
        meals,
        15 + index % 5 * 10,
        "easy",
        {
            "calories_kcal": float(360 + index * 7),
            "protein_g": float(14 + index % 21),
            "carbs_g": float(42 + index % 35),
            "fat_g": float(8 + index % 19),
            "sodium_mg": float(450 + index * 23),
        },
        6000 + index * 350,
        ("한식", "4인분", "추정치"),
        allergens,
        (f"{name} 재료를 손질한다.", f"재료를 익혀 {name}을 완성한다."),
    )


DEMO_RECIPES: Final[tuple[RecipeSeed, ...]] = tuple(
    _recipe(name, index) for index, name in enumerate(REQUIRED_RECIPE_NAMES)
)
