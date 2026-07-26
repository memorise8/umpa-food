import type {
  MealPlanResponse,
  PlannedMealResponse,
} from "@umpa-food/shared";

export const slotLabels = {
  breakfast: "아침",
  dinner: "저녁",
  lunch: "점심",
} as const;

const weekdayLabels = ["일", "월", "화", "수", "목", "금", "토"] as const;

export type Meal = MealPlanResponse["days"][number]["meals"][number];

export function findMeal(
  plan: MealPlanResponse,
  mealId: string | null,
): Meal | null {
  if (mealId === null) return null;
  return plan.days.flatMap((day) => day.meals).find((meal) => meal.id === mealId) ?? null;
}

export function updateMeal(
  plan: MealPlanResponse,
  replacement: PlannedMealResponse,
): MealPlanResponse {
  return {
    ...plan,
    days: plan.days.map((day) => ({
      ...day,
      meals: day.meals.map((meal) =>
        meal.id === replacement.id ? replacement : meal,
      ),
    })),
  };
}

export function weekdayForMeal(plan: MealPlanResponse, meal: Meal): string {
  const day = plan.days.find((candidate) =>
    candidate.meals.some((item) => item.id === meal.id),
  );
  return day ? `${weekdayFor(day.plan_date)}요일` : "";
}

export function weekdayFor(planDate: string): string {
  return weekdayLabels[new Date(`${planDate}T00:00:00Z`).getUTCDay()] ?? "";
}
