import { describe, expect, it } from "vitest";

import {
  formatKrw,
  formatSeoulDate,
  resolveApiConfig,
  toApiConnectionState,
} from "../src/index";

describe("mobile client shell", () => {
  it("formats an estimated cost in Korean won", () => {
    // Given: a fractional estimate from a pricing API
    const estimate = 12345.4;

    // When: it is formatted for the Korean client
    const result = formatKrw(estimate);

    // Then: Korean won has no fractional subunit
    expect(result).toBe("₩12,345");
  });

  it("formats a UTC instant using the Asia/Seoul calendar", () => {
    // Given: an instant that is the following date in Seoul
    const instant = new Date("2026-07-23T16:00:00.000Z");

    // When: it is shown in the client
    const result = formatSeoulDate(instant);

    // Then: the date and weekday use Korea's timezone
    expect(result).toBe("2026년 7월 24일 (금)");
  });

  it("shows a Korean retry state when the API is offline", () => {
    // Given: a browser network failure
    const failure = new TypeError("Failed to fetch");

    // When: the API client classifies the failure
    const result = toApiConnectionState(failure);

    // Then: the shell exposes a retryable offline state
    expect(result.kind).toBe("offline");
  });

  it("rejects a malformed public API URL before sending a request", () => {
    // Given: a malformed public build configuration
    const publicUrl = "not a URL";

    // When: the app starts
    const result = resolveApiConfig(publicUrl);

    // Then: the visible configuration error is selected
    expect(result.kind).toBe("configuration");
  });
});
