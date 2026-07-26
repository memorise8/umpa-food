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

export const storageLocationSchema = z.enum([
  "refrigerator",
  "freezer",
  "room",
]);

const pantryDateSchema = z.iso.datetime({ offset: true }).nullable();

export const pantryItemCreateSchema = z.object({
  expires_at: pantryDateSchema.optional(),
  household_id: z.string().min(1),
  ingredient_id: z.string().min(1),
  opened: z.boolean().optional(),
  purchased_at: pantryDateSchema.optional(),
  quantity: z.number().positive().finite(),
  storage_location: storageLocationSchema,
  unit: z.string().trim().min(1).max(20),
});

export const pantryItemPatchSchema = pantryItemCreateSchema
  .omit({ household_id: true, ingredient_id: true })
  .partial()
  .refine((value) => Object.keys(value).length > 0);

export const pantryItemResponseSchema = z.object({
  expires_at: pantryDateSchema,
  household_id: z.string().min(1),
  id: z.string().min(1),
  ingredient_id: z.string().min(1),
  normalized_quantity: z.number().positive(),
  normalized_unit: z.string().min(1),
  opened: z.boolean(),
  purchased_at: pantryDateSchema,
  quantity: z.number().positive(),
  storage_location: storageLocationSchema,
  unit: z.string().min(1),
});

export const generateMealPlanRequestSchema = z.object({
  week_start: z.iso.date(),
});

export const plannedMealResponseSchema = z.object({
  id: z.string().min(1),
  locked: z.boolean(),
  recipe_id: z.string().min(1),
  servings: z.number().int().positive(),
  slot: z.enum(["breakfast", "lunch", "dinner"]),
});

export const plannedMealPatchSchema = z.object({
  recipe_id: z.string().min(1),
  servings: z.number().int().positive().max(20),
});

export const mealPlanResponseSchema = z.object({
  days: z.array(
    z.object({
      id: z.string().min(1),
      meals: z.array(plannedMealResponseSchema),
      plan_date: z.iso.date(),
    }),
  ),
  household_id: z.string().min(1),
  id: z.string().min(1),
  summary: z.object({
    estimated_cost_krw: z.number().int().min(0),
    remaining_budget_krw: z.number().int(),
    weekly_budget_krw: z.number().int().min(0),
  }),
  week_start: z.iso.date(),
});

export const mealPlanOptimizationResponseSchema = z.object({
  differences: z.array(
    z.object({
      new_recipe_id: z.string().min(1),
      plan_date: z.iso.date(),
      planned_meal_id: z.string().min(1),
      previous_recipe_id: z.string().min(1),
      slot: z.enum(["breakfast", "lunch", "dinner"]),
    }),
  ),
  meal_plan: mealPlanResponseSchema,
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

const awareDateTimeSchema = z.iso.datetime({ offset: true });

export const shoppingListCreateSchema = z.object({
  as_of: awareDateTimeSchema,
  idempotency_key: z.string().trim().min(1).max(120),
});

export const shoppingListItemPatchSchema = z.object({
  checked: z.boolean(),
});

export const shoppingListItemResponseSchema = z.object({
  category: z.string().min(1),
  checked: z.boolean(),
  estimated_price_krw: z.number().int().min(0),
  excluded_keywords: z.array(z.string().min(1)),
  id: z.string().min(1),
  ingredient_id: z.string().min(1),
  ingredient_name: z.string().min(1),
  package_count: z.number().int().positive(),
  package_size: z.number().positive(),
  package_unit: z.string().min(1),
  pantry_quantity_used: z.number().min(0),
  position: z.number().int().min(0),
  price_source: z.string().min(1),
  purchase_quantity: z.number().positive(),
  required_quantity: z.number().positive(),
  required_unit: z.string().min(1),
  shortage_quantity: z.number().positive(),
  shortage_unit: z.string().min(1),
});

export const shoppingListResponseSchema = z.object({
  created_at: awareDateTimeSchema,
  household_id: z.string().min(1),
  id: z.string().min(1),
  idempotency_key: z.string().min(1),
  items: z.array(shoppingListItemResponseSchema),
  meal_plan_id: z.string().min(1),
  total_estimated_price_krw: z.number().int().min(0),
});

export const purchaseCreateSchema = z.object({
  actual_price_krw: z.number().int().min(0),
  idempotency_key: z.string().trim().min(1).max(120),
  purchased_at: awareDateTimeSchema,
  quantity: z.number().positive(),
  shopping_list_item_id: z.string().min(1),
  unit: z.string().trim().min(1).max(20),
});

export const purchaseRecordResponseSchema = purchaseCreateSchema.extend({
  household_id: z.string().min(1),
  id: z.string().min(1),
  ingredient_id: z.string().min(1),
});

export type ApiError = z.infer<typeof apiErrorSchema>;
export type HealthResponse = z.infer<typeof healthResponseSchema>;
export type HouseholdPatch = z.infer<typeof householdPatchSchema>;
export type HouseholdResponse = z.infer<typeof householdResponseSchema>;
export type IngredientResponse = z.infer<typeof ingredientResponseSchema>;
export type GenerateMealPlanRequest = z.infer<typeof generateMealPlanRequestSchema>;
export type MealPlanOptimizationResponse = z.infer<
  typeof mealPlanOptimizationResponseSchema
>;
export type MealPlanResponse = z.infer<typeof mealPlanResponseSchema>;
export type PantryItemCreate = z.infer<typeof pantryItemCreateSchema>;
export type PantryItemPatch = z.infer<typeof pantryItemPatchSchema>;
export type PantryItemResponse = z.infer<typeof pantryItemResponseSchema>;
export type PlannedMealPatch = z.infer<typeof plannedMealPatchSchema>;
export type PlannedMealResponse = z.infer<typeof plannedMealResponseSchema>;
export type RecipeDetailResponse = z.infer<typeof recipeDetailResponseSchema>;
export type RecipeSummaryResponse = z.infer<typeof recipeSummaryResponseSchema>;
export type PurchaseCreate = z.infer<typeof purchaseCreateSchema>;
export type PurchaseRecordResponse = z.infer<
  typeof purchaseRecordResponseSchema
>;
export type ShoppingListCreate = z.infer<typeof shoppingListCreateSchema>;
export type ShoppingListItemPatch = z.infer<
  typeof shoppingListItemPatchSchema
>;
export type ShoppingListItemResponse = z.infer<
  typeof shoppingListItemResponseSchema
>;
export type ShoppingListResponse = z.infer<typeof shoppingListResponseSchema>;
export type StorageLocation = z.infer<typeof storageLocationSchema>;
