import type { HouseholdResponse, MealPlanResponse } from "@umpa-food/shared";
import { act, create, type ReactTestInstance, type ReactTestRenderer } from "react-test-renderer";
import { describe, expect, it } from "vitest";

import { GenerationScreen } from "../src/generation-screen";

const household: HouseholdResponse = {
  allergies: [],
  breakfast_simple: true,
  disliked_ingredients: [],
  id: "household-demo",
  member_count: 4,
  members: [],
  monthly_budget_krw: 800_000,
  name: "엄마네",
  preferred_cuisines: ["한식"],
  weekday_max_cooking_minutes: 30,
  weekend_max_cooking_minutes: 60,
};

const slots = ["breakfast", "lunch", "dinner"] as const;
const recipeIds = ["recipe-breakfast", "recipe-lunch", "recipe-dinner"] as const;
const recipeNames = ["달걀 토스트", "김치볶음밥", "된장찌개"] as const;
const planDates = [
  "2026-07-27",
  "2026-07-28",
  "2026-07-29",
  "2026-07-30",
  "2026-07-31",
  "2026-08-01",
  "2026-08-02",
] as const;

const makePlan = (fridayLocked = false): MealPlanResponse => ({
  days: Array.from({ length: 7 }, (_, dayIndex) => ({
    id: `00000000-0000-4000-8000-0000000001${dayIndex}`,
    meals: slots.map((slot, slotIndex) => ({
      id: `00000000-0000-4000-8000-00000000${dayIndex}${slotIndex}0`,
      locked: fridayLocked && dayIndex === 4 && slot === "dinner",
      recipe_id: recipeIds[slotIndex],
      servings: 4,
      slot,
    })),
    plan_date: planDates[dayIndex] ?? "2026-07-27",
  })),
  household_id: household.id,
  id: "00000000-0000-4000-8000-000000000100",
  period_weeks: 1,
  summary: {
    estimated_cost_krw: 120_000,
    remaining_budget_krw: 80_000,
    weekly_budget_krw: 200_000,
  },
  week_start: "2026-07-27",
});

const recipes = recipeIds.map((id, index) => ({
  allergens: [],
  cooking_minutes: 10 + index * 10,
  cost_is_estimate: true,
  cuisine: "한식",
  difficulty: "쉬움",
  estimated_cost_krw: 5_000 + index * 1_000,
  id,
  meal_types: [slots[index]],
  name: recipeNames[index],
  servings: 4,
  tags: [],
}));

const recipeDetail = {
  ...recipes[2],
  ingredients: [
    {
      display_name_ko: "된장",
      ingredient_id: "ingredient-doenjang",
      note: null,
      position: 0,
      quantity: 2,
      unit: "큰술",
    },
  ],
  instructions: ["육수를 끓여요.", "재료를 넣고 익혀요."],
  nutrition_is_estimate: true,
  nutrition_per_serving: {
    calories_kcal: 320,
    carbs_g: 32,
    fat_g: 10,
    protein_g: 18,
    sodium_mg: 650,
  },
};

const button = (root: ReactTestInstance, label: string): ReactTestInstance =>
  root.find((node) => node.props.accessibilityLabel === label);

const renderGenerated = async (
  optimizeFails = false,
): Promise<ReactTestRenderer> => {
  const lockedMeal = makePlan(true).days[4]?.meals[2];
  if (lockedMeal === undefined) {
    throw new TypeError("Friday dinner fixture is missing");
  }
  const client = {
    changeMealPlan: async () => {
      throw new TypeError("not changed");
    },
    generateMealPlan: async () => makePlan(),
    getRecipe: async () => recipeDetail,
    listRecipes: async () => recipes,
    lockPlannedMeal: async () => lockedMeal,
    optimizeMealPlan: async () => {
      if (optimizeFails) {
        throw new TypeError("infeasible");
      }
      return { differences: [], meal_plan: makePlan(true) };
    },
    replacePlannedMeal: async (
      _id: string,
      input: { readonly recipe_id: string; readonly servings: number },
    ) => ({ ...lockedMeal, locked: false, recipe_id: input.recipe_id }),
  };
  let renderer: ReactTestRenderer | undefined;
  await act(async () => {
    renderer = create(
      <GenerationScreen
        client={client}
        household={household}
      />,
    );
  });
  if (renderer === undefined) {
    throw new TypeError("renderer was not created");
  }
  await act(async () => {
    button(renderer.root, "1주 식단 생성하기").props.onPress();
  });
  await act(async () => {
    button(renderer.root, "식단 생성 확인").props.onPress();
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();
    await Promise.resolve();
  });
  return renderer;
};

describe("weekly meal plan calendar", () => {
  it("renders all 21 breakfast, lunch, and dinner slots for seven days", async () => {
    // Given: a generated seven-day plan
    const renderer = await renderGenerated();

    // When: the calendar renders
    const renderedSlots = new Set(
      renderer.root
        .findAll(
          (node) => node.props.accessibilityRole === "button"
            && typeof node.props.accessibilityLabel === "string"
            && node.props.accessibilityLabel.startsWith("식사 상세 열기"),
        )
        .map((node) => node.props.accessibilityLabel),
    );
    // Then: every day exposes three selectable meal slots
    expect(renderedSlots).toHaveLength(21);
  });

  it("retains Friday dinner after locking and optimizing", async () => {
    // Given: Friday dinner is selected from a generated plan
    const renderer = await renderGenerated();
    await act(async () => {
      button(renderer.root, "식사 상세 열기 금요일 저녁 된장찌개").props.onPress();
    });

    // When: the meal is locked and the existing plan is optimized again
    await act(async () => {
      button(renderer.root, "금요일 저녁 잠그기").props.onPress();
    });
    await act(async () => {
      button(renderer.root, "잠금 유지하고 다시 최적화").props.onPress();
    });

    // Then: the same recipe remains visibly locked
    expect(
      button(renderer.root, "식사 상세 열기 금요일 저녁 된장찌개 잠금됨").props
        .accessibilityState,
    ).toEqual(expect.objectContaining({ selected: true }));
    expect(renderer.root.findAllByProps({ children: "잠금됨" }).length).toBeGreaterThan(0);
  });

  it("preserves the visible plan and offers Korean retry after optimization fails", async () => {
    // Given: the generated plan is visible and optimization is infeasible
    const renderer = await renderGenerated(true);
    const before = renderer.root.findAll(
      (node) => node.props.accessibilityLabel?.startsWith?.("식사 상세 열기"),
    ).length;

    // When: optimization fails
    await act(async () => {
      button(renderer.root, "잠금 유지하고 다시 최적화").props.onPress();
    });

    // Then: the plan remains and a localized retry action is available
    expect(
      renderer.root.findAll(
        (node) => node.props.accessibilityLabel?.startsWith?.("식사 상세 열기"),
      ),
    ).toHaveLength(before);
    expect(button(renderer.root, "식단 최적화 다시 시도")).toBeDefined();
  });
});
