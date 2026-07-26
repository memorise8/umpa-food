import { describe, expect, it } from "vitest";

import {
  apiErrorSchema,
  healthResponseSchema,
  purchaseCreateSchema,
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
          price_source: "seed_estimate",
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
});
