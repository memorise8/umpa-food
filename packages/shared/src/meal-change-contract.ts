import { z } from "zod";

import { mealPlanResponseSchema } from "./api-contract";

export const mealChangeIntentSchema = z.enum([
  "reduce_beef",
  "kid_friendly",
  "weekly_budget_150k",
  "use_cabbage",
  "friday_dinner_chicken",
  "max_30_minutes",
  "reduce_beef_use_cabbage",
  "unknown",
]);

export const mealPlanChangeRequestSchema = z.object({
  expected_plan_signature: z.string().min(1).max(10_000),
  text: z.string().trim().min(1).max(500),
});

const mealPlanNamedDifferenceSchema = z.object({
  new_recipe_id: z.string().min(1),
  new_recipe_name: z.string().min(1),
  plan_date: z.iso.date(),
  planned_meal_id: z.string().min(1),
  previous_recipe_id: z.string().min(1),
  previous_recipe_name: z.string().min(1),
  slot: z.enum(["breakfast", "lunch", "dinner"]),
});

export const mealPlanChangeResponseSchema = z.object({
  after: mealPlanResponseSchema,
  applied: z.boolean(),
  before: mealPlanResponseSchema,
  differences: z.array(mealPlanNamedDifferenceSchema),
  guidance_ko: z.string().min(1),
  resolution: z.object({
    attempts: z.number().int().min(0).max(2),
    intent: mealChangeIntentSchema,
    reason: z.enum([
      "accepted",
      "backend_disabled",
      "unsafe_input",
      "timeout",
      "transport_error",
      "invalid_output",
      "business_rule",
    ]),
    source: z.enum(["ai", "deterministic_fallback"]),
  }),
});

export const mealPlanSignature = (
  plan: z.infer<typeof mealPlanResponseSchema>,
): string =>
  plan.days
    .flatMap((day) =>
      day.meals.map(
        (meal) => `${meal.id}|${meal.recipe_id}|${meal.locked ? 1 : 0}`,
      ),
    )
    .join("\n");

export type MealPlanChangeRequest = z.infer<
  typeof mealPlanChangeRequestSchema
>;
export type MealPlanChangeResponse = z.infer<
  typeof mealPlanChangeResponseSchema
>;
