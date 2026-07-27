import { afterEach, describe, expect, it, vi } from "vitest";

import * as api from "../src/api";

const household = {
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

describe("pantry and one-week generation flow", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("persists onion, eggs, and kimchi before requesting a one-week plan", async () => {
    // Given: a loaded demo household and matching ingredient catalog
    const requests: Array<{ readonly path: string; readonly body: unknown }> = [];
    const ingredients = [
      { id: "onion", display_name_ko: "양파" },
      { id: "egg", display_name_ko: "달걀" },
      { id: "kimchi", display_name_ko: "김치" },
    ];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (request: Request) => {
        const body =
          request.method === "GET" ? undefined : await request.clone().json();
        requests.push({ body, path: new URL(request.url).pathname });
        const index = requests.filter(({ path }) => path === "/api/pantry").length;
        return Response.json(
          request.url.endsWith("/meal-plans/generate")
            ? {
                days: [],
                household_id: household.id,
                id: "plan-1",
                period_weeks: 1,
                summary: {
                  estimated_cost_krw: 120_000,
                  remaining_budget_krw: 80_000,
                  weekly_budget_krw: 200_000,
                },
                week_start: "2026-07-27",
              }
            : {
                expires_at: null,
                household_id: household.id,
                id: `pantry-${index}`,
                ingredient_id: ingredients[index - 1]?.id ?? "onion",
                normalized_quantity: 1,
                normalized_unit: "g",
                opened: false,
                purchased_at: null,
                quantity: 1,
                storage_location: "refrigerator",
                unit: "개",
              },
          { status: request.url.endsWith("/meal-plans/generate") ? 201 : 201 },
        );
      }),
    );
    const client = api.createApiClient({ baseUrl: "http://localhost:8999" });

    // When: the Web-style interaction adds three pantry rows and generates
    await client.createPantryItem({
      household_id: household.id,
      ingredient_id: "onion",
      quantity: 3,
      storage_location: "room",
      unit: "개",
    });
    await client.createPantryItem({
      household_id: household.id,
      ingredient_id: "egg",
      quantity: 10,
      storage_location: "refrigerator",
      unit: "개",
    });
    await client.createPantryItem({
      household_id: household.id,
      ingredient_id: "kimchi",
      quantity: 1,
      storage_location: "refrigerator",
      unit: "kg",
    });
    const plan = await client.generateMealPlan({ week_start: "2026-07-27" });

    // Then: all quantities precede the one-week generation request
    expect(requests.map(({ path }) => path)).toEqual([
      "/api/pantry",
      "/api/pantry",
      "/api/pantry",
      "/api/meal-plans/generate",
    ]);
    expect(requests.slice(0, 3).map(({ body }) => body)).toEqual([
      expect.objectContaining({ ingredient_id: "onion", quantity: 3, unit: "개" }),
      expect.objectContaining({ ingredient_id: "egg", quantity: 10, unit: "개" }),
      expect.objectContaining({ ingredient_id: "kimchi", quantity: 1, unit: "kg" }),
    ]);
    expect(plan.id).toBe("plan-1");
  });

  it("provides a Korean recovery state for an invalid quantity", () => {
    // Given: a pantry form draft with a negative quantity
    const invalidQuantity = "-3";

    // When: the form prepares its visible validation state
    const state = api.toPantryInputState(invalidQuantity);

    // Then: the user sees a localized correction instead of a request
    expect(state).toEqual({
      kind: "invalid",
      message: "수량은 0보다 큰 숫자로 입력해 주세요.",
    });
  });

  it("provides a Korean retry state when a pantry request is offline", () => {
    // Given: the browser cannot reach the pantry API
    const failure = new TypeError("Failed to fetch");

    // When: the pantry screen classifies the failure
    const state = api.toPantryRequestError(failure);

    // Then: the visible state offers an explicit retry
    expect(state).toEqual({
      kind: "offline",
      message: "인터넷 연결을 확인하고 다시 시도해 주세요.",
    });
  });
});
