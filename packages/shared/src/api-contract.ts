import { z } from "zod";

export const apiErrorCodeSchema = z.string().min(1);

export const apiErrorSchema = z.object({
  error: z.object({
    code: apiErrorCodeSchema,
    details: z.unknown().optional(),
    message: z.string().min(1),
  }),
});

export const healthResponseSchema = z.object({
  service: z.literal("umpa-food-api"),
  status: z.literal("ok"),
  version: z.string().min(1),
});

const settingTextSchema = z.string().trim().min(1).max(120);
const settingListSchema = z.array(settingTextSchema).max(20);

export const householdMemberSchema = z.object({
  id: z.string().min(1),
  name: settingTextSchema,
});

export const householdResponseSchema = z.object({
  allergies: settingListSchema,
  breakfast_simple: z.boolean(),
  disliked_ingredients: settingListSchema,
  id: z.string().min(1),
  member_count: z.number().int().min(1).max(20),
  members: z.array(householdMemberSchema),
  monthly_budget_krw: z.number().int().min(0).max(100_000_000),
  name: settingTextSchema,
  preferred_cuisines: settingListSchema,
  weekday_max_cooking_minutes: z.number().int().min(1).max(240),
  weekend_max_cooking_minutes: z.number().int().min(1).max(360),
});

export const householdPatchSchema = householdResponseSchema
  .pick({
    allergies: true,
    breakfast_simple: true,
    disliked_ingredients: true,
    member_count: true,
    monthly_budget_krw: true,
    name: true,
    preferred_cuisines: true,
    weekday_max_cooking_minutes: true,
    weekend_max_cooking_minutes: true,
  })
  .extend({ members: z.array(settingTextSchema).max(20).optional() })
  .partial()
  .refine((value) => Object.keys(value).length > 0);

export const ingredientResponseSchema = z.object({
  aliases: z.array(z.string()),
  allergen_tags: z.array(z.string()),
  canonical_name: z.string().min(1),
  category: z.string().min(1),
  default_package_size: z.number().positive().nullable(),
  default_package_unit: z.string().min(1).nullable(),
  default_price_krw: z.number().int().min(0),
  default_unit: z.string().min(1),
  display_name_ko: z.string().min(1),
  grams_per_piece: z.number().positive().nullable(),
  id: z.string().min(1),
  shelf_life_days: z.number().int().positive().nullable(),
  storage_type: z.string().min(1),
});

export const recipeSummaryResponseSchema = z.object({
  allergens: z.array(z.string()),
  cooking_minutes: z.number().int().min(0),
  cost_is_estimate: z.boolean(),
  cuisine: z.string().min(1),
  difficulty: z.string().min(1),
  estimated_cost_krw: z.number().int().min(0),
  id: z.string().min(1),
  meal_types: z.array(z.string().min(1)),
  name: z.string().min(1),
  servings: z.number().int().positive(),
  tags: z.array(z.string()),
});

export const recipeDetailResponseSchema = recipeSummaryResponseSchema.extend({
  ingredients: z.array(
    z.object({
      display_name_ko: z.string().min(1),
      ingredient_id: z.string().min(1),
      note: z.string().nullable(),
      position: z.number().int().min(0),
      quantity: z.number().positive(),
      unit: z.string().min(1),
    }),
  ),
  instructions: z.array(z.string().min(1)),
  nutrition_is_estimate: z.boolean(),
  nutrition_per_serving: z.object({
    calories_kcal: z.number().min(0),
    carbs_g: z.number().min(0),
    fat_g: z.number().min(0),
    protein_g: z.number().min(0),
    sodium_mg: z.number().min(0).nullable().optional(),
  }),
});

export type ApiError = z.infer<typeof apiErrorSchema>;
export type HealthResponse = z.infer<typeof healthResponseSchema>;
export type HouseholdPatch = z.infer<typeof householdPatchSchema>;
export type HouseholdResponse = z.infer<typeof householdResponseSchema>;
export type IngredientResponse = z.infer<typeof ingredientResponseSchema>;
export type RecipeDetailResponse = z.infer<typeof recipeDetailResponseSchema>;
export type RecipeSummaryResponse = z.infer<typeof recipeSummaryResponseSchema>;
