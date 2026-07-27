import { describe, expect, it } from "vitest";

import {
  apiErrorSchema,
  generateMealPlanRequestSchema,
  healthResponseSchema,
  purchaseCreateSchema,
  priceHistoryResponseSchema,
  shoppingListResponseSchema,
} from "../src/index";

describe("shared API contracts", () => {
  it("parses the health response used by the mobile shell", () => {
    // Given: the API health payload expected by the client
    const payload = {
      service: "umpa-food-api",
      status: "ok",
      version: "0.0.0",
    };

    // When: it crosses the API boundary
    const result = healthResponseSchema.safeParse(payload);

    // Then: the trusted health response is available to the client
    expect(result.success).toBe(true);
  });

  it("rejects an error envelope without a machine-readable code", () => {
    // Given: an invalid API error payload
    const payload = { error: { message: "잘못된 요청입니다." } };

    // When: it crosses the API boundary
    const result = apiErrorSchema.safeParse(payload);

    // Then: callers cannot treat malformed error data as a contract
    expect(result.success).toBe(false);
  });

  it("parses complete shopping quantity and package math", () => {
    // Given: the shopping-list payload returned by the planner API
    const payload = {
      created_at: "2026-07-26T12:00:00Z",
      household_id: "household-demo",
      id: "shopping-list",
      idempotency_key: "shopping-first",
      items: [
        {
          category: "채소",
          checked: false,
          estimated_price_krw: 5_000,
          excluded_keywords: ["고수"],
          id: "shopping-item",
          ingredient_id: "ingredient-onion",
          ingredient_name: "양파",
          package_count: 2,
          package_size: 500,
          package_unit: "g",
          pantry_quantity_used: 200,
          position: 0,
          price_source: "seed",
          purchase_quantity: 1_000,
          required_quantity: 900,
          required_unit: "g",
          shortage_quantity: 700,
          shortage_unit: "g",
        },
      ],
      meal_plan_id: "meal-plan",
      total_estimated_price_krw: 5_000,
    };

    // When: it crosses the shared client boundary
    const result = shoppingListResponseSchema.safeParse(payload);

    // Then: every value needed by the shopping UI remains typed
    expect(result.success).toBe(true);
  });

  it("rejects a negative actual purchase price", () => {
    // Given: a purchase command with an impossible negative KRW value
    const payload = {
      actual_price_krw: -1,
      idempotency_key: "purchase-first",
      purchased_at: "2026-07-26T13:00:00Z",
      quantity: 500,
      shopping_list_item_id: "shopping-item",
      unit: "g",
    };

    // When: it crosses the shared client boundary
    const result = purchaseCreateSchema.safeParse(payload);

    // Then: the malformed command cannot reach the API adapter
    expect(result.success).toBe(false);
  });

  it("rejects a future actual purchase timestamp", () => {
    // Given: a syntactically valid purchase record dated far in the future
    const payload = {
      actual_price_krw: 1_000,
      idempotency_key: "purchase-future",
      purchased_at: "2099-01-01T00:00:00Z",
      quantity: 1,
      shopping_list_item_id: "shopping-item",
      unit: "개",
    };

    // When: the record crosses the shared trust boundary
    const result = purchaseCreateSchema.safeParse(payload);

    // Then: the typed contract rejects it
    expect(result.success).toBe(false);
  });

  it("parses purchase history with deterministic pantry waste signals", () => {
    // Given: a price-history response with one expired pantry item
    const payload = {
      as_of: "2026-07-27T00:00:00Z",
      pantry_signals: [
        {
          expires_at: "2026-07-20T00:00:00Z",
          ingredient_id: "ingredient-onion",
          ingredient_name: "양파",
          item_id: "pantry-onion",
          quantity: 2,
          status: "expired",
          unit: "개",
        },
      ],
      purchases: [
        {
          actual_price_krw: 6_200,
          id: "purchase-onion",
          ingredient_id: "ingredient-onion",
          ingredient_name: "양파",
          purchased_at: "2026-07-26T13:00:00Z",
          quantity: 1_000,
          unit: "g",
        },
      ],
    };

    // When: the history response crosses the shared trust boundary
    const result = priceHistoryResponseSchema.safeParse(payload);

    // Then: purchase and waste signal fields remain typed
    expect(result.success).toBe(true);
  });

  it("accepts only one-week or four-week planning periods", () => {
    // Given: supported and malformed planning period requests
    const fourWeek = { period_weeks: 4, week_start: "2026-07-27" };
    const malformed = { period_weeks: 2, week_start: "2026-07-27" };

    // When: both requests cross the shared API boundary
    const supportedResult = generateMealPlanRequestSchema.safeParse(fourWeek);
    const malformedResult = generateMealPlanRequestSchema.safeParse(malformed);

    // Then: four weeks is typed and two weeks is rejected
    expect(supportedResult.success).toBe(true);
    expect(malformedResult.success).toBe(false);
  });
});
