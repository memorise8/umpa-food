import { describe, expect, it } from "vitest";

import { apiErrorSchema, healthResponseSchema } from "../src/index";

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
});
