import {
  generateMealPlanRequestSchema,
  healthResponseSchema,
  householdPatchSchema,
  householdResponseSchema,
  ingredientResponseSchema,
  mealPlanOptimizationResponseSchema,
  mealPlanChangeRequestSchema,
  mealPlanChangeResponseSchema,
  mealPlanSignature,
  mealPlanResponseSchema,
  pantryItemCreateSchema,
  pantryItemPatchSchema,
  pantryItemResponseSchema,
  plannedMealPatchSchema,
  plannedMealResponseSchema,
  priceHistoryResponseSchema,
  purchaseCreateSchema,
  purchaseRecordResponseSchema,
  recipeDetailResponseSchema,
  recipeSummaryResponseSchema,
  shoppingListCreateSchema,
  shoppingListItemPatchSchema,
  shoppingListItemResponseSchema,
  shoppingListResponseSchema,
} from "@umpa-food/shared";
import type {
  GenerateMealPlanRequest,
  HouseholdPatch,
  HouseholdResponse,
  IngredientResponse,
  MealPlanOptimizationResponse,
  MealPlanChangeResponse,
  MealPlanResponse,
  PantryItemCreate,
  PantryItemPatch,
  PantryItemResponse,
  PlannedMealPatch,
  PlannedMealResponse,
  PriceHistoryResponse,
  PurchaseCreate,
  PurchaseRecordResponse,
  RecipeDetailResponse,
  RecipeSummaryResponse,
  ShoppingListCreate,
  ShoppingListItemResponse,
  ShoppingListResponse,
} from "@umpa-food/shared";
import ky, { HTTPError, TimeoutError } from "ky";
import type { KyInstance } from "ky";
import { z } from "zod";

const apiBaseUrlSchema = z
  .url()
  .refine(
    (value) => {
      if (!URL.canParse(value)) {
        return false;
      }

      const protocol = new URL(value).protocol;
      return protocol === "http:" || protocol === "https:";
    },
    { message: "HTTP 또는 HTTPS 주소여야 합니다." },
  )
  .transform((value) => value.replace(/\/+$/, ""));

const defaultApiBaseUrl = "http://localhost:8000";

export type ApiConfiguration = {
  readonly baseUrl: string;
};

export type ApiConnectionState =
  | {
      readonly detail: "연결 상태를 확인하고 있어요.";
      readonly kind: "checking";
      readonly title: "서버 연결 확인 중";
    }
  | {
      readonly detail: string;
      readonly kind: "configuration";
      readonly title: "앱 연결 설정을 확인해 주세요";
    }
  | {
      readonly detail: "가족 식단 서버와 연결되었어요.";
      readonly kind: "online";
      readonly title: "식단 준비를 시작할 수 있어요";
    }
  | {
      readonly detail: "연결 상태를 확인한 뒤,\n다시 시도해 주세요.";
      readonly kind: "offline";
      readonly title: "서버에 연결할 수 없어요";
    }
  | {
      readonly detail: "서버 응답을 확인할 수 없어요. 잠시 후 다시 시도해 주세요.";
      readonly kind: "server";
      readonly title: "서버 응답에 문제가 있어요";
    };

export type ApiConfigResolution =
  | { readonly config: ApiConfiguration; readonly kind: "ready" }
  | Extract<ApiConnectionState, { readonly kind: "configuration" }>;

export type PantryInputState =
  | { readonly kind: "valid"; readonly quantity: number }
  | {
      readonly kind: "invalid";
      readonly message: "수량은 0보다 큰 숫자로 입력해 주세요.";
    };

export type PantryRequestError = {
  readonly kind: "offline" | "server";
  readonly message: string;
};

export const checkingConnectionState: ApiConnectionState = {
  detail: "연결 상태를 확인하고 있어요.",
  kind: "checking",
  title: "서버 연결 확인 중",
};

export const resolveApiConfig = (
  publicBaseUrl: string | undefined,
): ApiConfigResolution => {
  const result = apiBaseUrlSchema.safeParse(publicBaseUrl ?? defaultApiBaseUrl);

  if (result.success) {
    return { config: { baseUrl: result.data }, kind: "ready" };
  }

  return {
    detail: "EXPO_PUBLIC_API_BASE_URL에 올바른 서버 주소를 설정해 주세요.",
    kind: "configuration",
    title: "앱 연결 설정을 확인해 주세요",
  };
};

export const toApiConnectionState = (error: unknown): ApiConnectionState => {
  if (error instanceof HTTPError) {
    return {
      detail: "서버 응답을 확인할 수 없어요. 잠시 후 다시 시도해 주세요.",
      kind: "server",
      title: "서버 응답에 문제가 있어요",
    };
  }

  if (error instanceof TimeoutError || error instanceof TypeError) {
    return {
      detail: "연결 상태를 확인한 뒤,\n다시 시도해 주세요.",
      kind: "offline",
      title: "서버에 연결할 수 없어요",
    };
  }

  return {
      detail: "연결 상태를 확인한 뒤,\n다시 시도해 주세요.",
    kind: "offline",
    title: "서버에 연결할 수 없어요",
  };
};

export const toPantryInputState = (value: string): PantryInputState => {
  const quantity = Number(value.trim());
  if (Number.isFinite(quantity) && quantity > 0) {
    return { kind: "valid", quantity };
  }
  return {
    kind: "invalid",
    message: "수량은 0보다 큰 숫자로 입력해 주세요.",
  };
};

export const toPantryRequestError = (
  error: unknown,
): PantryRequestError => {
  if (error instanceof HTTPError) {
    return {
      kind: "server",
      message: "요청을 처리하지 못했어요. 입력 내용을 확인하고 다시 시도해 주세요.",
    };
  }
  return {
    kind: "offline",
    message: "인터넷 연결을 확인하고 다시 시도해 주세요.",
  };
};

export class ApiClient {
  public constructor(private readonly client: KyInstance) {}

  public checkHealth(): Promise<ApiConnectionState> {
    return this.client
      .get("health")
      .json<unknown>()
      .then((payload): ApiConnectionState => {
        const result = healthResponseSchema.safeParse(payload);

        if (!result.success) {
          return {
            detail: "서버 응답을 확인할 수 없어요. 잠시 후 다시 시도해 주세요.",
            kind: "server",
            title: "서버 응답에 문제가 있어요",
          };
        }

        return {
          detail: "가족 식단 서버와 연결되었어요.",
          kind: "online",
          title: "식단 준비를 시작할 수 있어요",
        };
      })
      .catch(toApiConnectionState);
  }

  public async getHousehold(): Promise<HouseholdResponse> {
    const payload = await this.client.get("api/household").json<unknown>();
    return householdResponseSchema.parse(payload);
  }

  public async updateHousehold(
    input: HouseholdPatch,
  ): Promise<HouseholdResponse> {
    const payload = await this.client
      .patch("api/household", { json: householdPatchSchema.parse(input) })
      .json<unknown>();
    return householdResponseSchema.parse(payload);
  }

  public async listIngredients(): Promise<readonly IngredientResponse[]> {
    const payload = await this.client.get("api/ingredients").json<unknown>();
    return ingredientResponseSchema.array().parse(payload);
  }

  public async getIngredient(id: string): Promise<IngredientResponse> {
    const payload = await this.client.get(`api/ingredients/${id}`).json<unknown>();
    return ingredientResponseSchema.parse(payload);
  }

  public async listPantryItems(): Promise<readonly PantryItemResponse[]> {
    const payload = await this.client.get("api/pantry").json<unknown>();
    return pantryItemResponseSchema.array().parse(payload);
  }

  public async createPantryItem(
    input: PantryItemCreate,
  ): Promise<PantryItemResponse> {
    const payload = await this.client
      .post("api/pantry", { json: pantryItemCreateSchema.parse(input) })
      .json<unknown>();
    return pantryItemResponseSchema.parse(payload);
  }

  public async updatePantryItem(
    id: string,
    input: PantryItemPatch,
  ): Promise<PantryItemResponse> {
    const payload = await this.client
      .patch(`api/pantry/${id}`, { json: pantryItemPatchSchema.parse(input) })
      .json<unknown>();
    return pantryItemResponseSchema.parse(payload);
  }

  public async deletePantryItem(id: string): Promise<void> {
    await this.client.delete(`api/pantry/${id}`);
  }

  public async generateMealPlan(
    input: GenerateMealPlanRequest,
  ): Promise<MealPlanResponse> {
    const payload = await this.client
      .post("api/meal-plans/generate", {
        json: generateMealPlanRequestSchema.parse(input),
      })
      .json<unknown>();
    return mealPlanResponseSchema.parse(payload);
  }

  public async getMealPlan(id: string): Promise<MealPlanResponse> {
    const payload = await this.client.get(`api/meal-plans/${id}`).json<unknown>();
    return mealPlanResponseSchema.parse(payload);
  }

  public async optimizeMealPlan(
    id: string,
  ): Promise<MealPlanOptimizationResponse> {
    const payload = await this.client
      .post(`api/meal-plans/${id}/optimize`, { json: {} })
      .json<unknown>();
    return mealPlanOptimizationResponseSchema.parse(payload);
  }

  public async changeMealPlan(
    id: string,
    text: string,
    plan: MealPlanResponse,
  ): Promise<MealPlanChangeResponse> {
    const payload = await this.client
      .post(`api/meal-plans/${id}/change`, {
        json: mealPlanChangeRequestSchema.parse({
          expected_plan_signature: mealPlanSignature(plan),
          text,
        }),
      })
      .json<unknown>();
    return mealPlanChangeResponseSchema.parse(payload);
  }

  public async lockPlannedMeal(id: string): Promise<PlannedMealResponse> {
    const payload = await this.client
      .post(`api/planned-meals/${id}/lock`)
      .json<unknown>();
    return plannedMealResponseSchema.parse(payload);
  }

  public async replacePlannedMeal(
    id: string,
    input: PlannedMealPatch,
  ): Promise<PlannedMealResponse> {
    const payload = await this.client
      .patch(`api/planned-meals/${id}`, {
        json: plannedMealPatchSchema.parse(input),
      })
      .json<unknown>();
    return plannedMealResponseSchema.parse(payload);
  }

  public async listRecipes(): Promise<readonly RecipeSummaryResponse[]> {
    const payload = await this.client.get("api/recipes").json<unknown>();
    return recipeSummaryResponseSchema.array().parse(payload);
  }

  public async getRecipe(id: string): Promise<RecipeDetailResponse> {
    const payload = await this.client.get(`api/recipes/${id}`).json<unknown>();
    return recipeDetailResponseSchema.parse(payload);
  }

  public async createShoppingList(
    mealPlanId: string,
    input: ShoppingListCreate,
  ): Promise<ShoppingListResponse> {
    const payload = await this.client
      .post(`api/meal-plans/${mealPlanId}/shopping-list`, {
        json: shoppingListCreateSchema.parse(input),
      })
      .json<unknown>();
    return shoppingListResponseSchema.parse(payload);
  }

  public async getShoppingList(id: string): Promise<ShoppingListResponse> {
    const payload = await this.client
      .get(`api/shopping-lists/${id}`)
      .json<unknown>();
    return shoppingListResponseSchema.parse(payload);
  }

  public async updateShoppingItem(
    id: string,
    checked: boolean,
  ): Promise<ShoppingListItemResponse> {
    const payload = await this.client
      .patch(`api/shopping-list-items/${id}`, {
        json: shoppingListItemPatchSchema.parse({ checked }),
      })
      .json<unknown>();
    return shoppingListItemResponseSchema.parse(payload);
  }

  public async recordPurchase(
    input: PurchaseCreate,
  ): Promise<PurchaseRecordResponse> {
    const payload = await this.client
      .post("api/purchases", { json: purchaseCreateSchema.parse(input) })
      .json<unknown>();
    return purchaseRecordResponseSchema.parse(payload);
  }

  public async getPriceHistory(asOf: string): Promise<PriceHistoryResponse> {
    const payload = await this.client
      .get("api/price-history", { searchParams: { as_of: asOf } })
      .json<unknown>();
    return priceHistoryResponseSchema.parse(payload);
  }
}

export const createApiClient = (configuration: ApiConfiguration): ApiClient =>
  new ApiClient(
    ky.create({
      prefixUrl: configuration.baseUrl,
      retry: 0,
      timeout: 5_000,
    }),
  );
