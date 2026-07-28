import type { HouseholdResponse, MealPlanResponse } from "@umpa-food/shared";
import {
  act,
  create,
  type ReactTestInstance,
  type ReactTestRenderer,
} from "react-test-renderer";
import { describe, expect, it, vi } from "vitest";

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
const plan: MealPlanResponse = {
  days: Array.from({ length: 28 }, (_, dayIndex) => ({
    id: `day-${dayIndex}`,
    meals: slots.map((slot, slotIndex) => ({
      id: `meal-${dayIndex}-${slotIndex}`,
      locked: false,
      recipe_id: `recipe-${slotIndex}`,
      servings: 4,
      slot,
    })),
    plan_date: new Date(Date.UTC(2026, 6, 27 + dayIndex)).toISOString().slice(0, 10),
  })),
  household_id: household.id,
  id: "four-week-plan",
  period_weeks: 4,
  summary: {
    estimated_cost_krw: 480_000,
    remaining_budget_krw: 320_000,
    weekly_budget_krw: 200_000,
  },
  week_start: "2026-07-27",
};

const button = (root: ReactTestInstance, label: string): ReactTestInstance =>
  root.find((node) => node.props.accessibilityLabel === label);

describe("four-week meal plan navigation", () => {
  it("requests four weeks and navigates all four seven-day calendar pages", async () => {
    // Given: the caregiver selects the four-week planning period
    const generateMealPlan = vi.fn(async () => plan);
    const client = {
      changeMealPlan: async () => {
        throw new TypeError("not changed");
      },
      generateMealPlan,
      getRecipe: async () => {
        throw new TypeError("not opened");
      },
      listRecipes: async () => [],
      lockPlannedMeal: async () => {
        throw new TypeError("not opened");
      },
      optimizeMealPlan: async () => ({ differences: [], meal_plan: plan }),
      replacePlannedMeal: async () => {
        throw new TypeError("not opened");
      },
    };
    let renderer: ReactTestRenderer | undefined;
    await act(async () => {
      renderer = create(<GenerationScreen client={client} household={household} />);
    });
    if (renderer === undefined) {
      throw new TypeError("renderer was not created");
    }
    await act(async () => {
      button(renderer.root, "4주 선택").props.onPress();
    });
    await act(async () => {
      button(renderer.root, "4주 식단 생성하기").props.onPress();
    });

    // When: generation is confirmed and the fourth week is selected
    await act(async () => {
      button(renderer.root, "식단 생성 확인").props.onPress();
      await Promise.resolve();
      await Promise.resolve();
      await Promise.resolve();
    });
    await act(async () => {
      button(renderer.root, "다음 주 보기").props.onPress();
    });
    await act(async () => {
      button(renderer.root, "다음 주 보기").props.onPress();
    });
    await act(async () => {
      button(renderer.root, "다음 주 보기").props.onPress();
    });

    // Then: the API receives period four and only the fourth week's 21 slots are visible
    expect(generateMealPlan).toHaveBeenCalledWith(
      expect.objectContaining({ period_weeks: 4 }),
    );
    expect(renderer.root.findAllByProps({ accessibilityLabel: "4주차 / 4주" })).toHaveLength(1);
    const visibleSlots = new Set(
      renderer.root
        .findAll((node) =>
          node.props.accessibilityLabel?.startsWith?.("식사 상세 열기"),
        )
        .map((node) => node.props.accessibilityLabel),
    );
    expect(visibleSlots).toHaveLength(21);
    expect(button(renderer.root, "다음 주 보기").props.accessibilityState).toEqual(
      expect.objectContaining({ disabled: true }),
    );
  });
});
