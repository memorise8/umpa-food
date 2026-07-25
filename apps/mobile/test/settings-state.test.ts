import { describe, expect, it } from "vitest";

import {
  createReadySettingsState,
  settingsEmptyState,
  settingsLoadingState,
  toSettingsErrorState,
} from "../src/settings";

describe("settings presentation state", () => {
  it("shows the persisted household budget in Korean won", () => {
    // Given: the household returned after a successful PATCH
    const household = {
      allergies: [],
      breakfast_simple: true,
      disliked_ingredients: [],
      id: "household-1",
      member_count: 4,
      members: [],
      monthly_budget_krw: 850_000,
      name: "우리 가족",
      preferred_cuisines: ["한식"],
      weekday_max_cooking_minutes: 40,
      weekend_max_cooking_minutes: 70,
    };

    // When: the settings screen prepares its visible state
    const state = createReadySettingsState(household);

    // Then: the persisted value is rendered in KRW
    expect(state.budgetLabel).toBe("₩850,000");
  });

  it("provides Korean loading and empty settings states", () => {
    // Given: no household response has arrived
    // When: the screen selects its initial and empty states
    // Then: both states are distinct and localized
    expect(settingsLoadingState.kind).toBe("loading");
    expect(settingsEmptyState.kind).toBe("empty");
    expect(settingsLoadingState.message).toMatch(/[가-힣]/);
    expect(settingsEmptyState.message).toMatch(/[가-힣]/);
  });

  it("provides a recoverable Korean error when the API is offline", () => {
    // Given: the browser cannot reach the API
    const failure = new TypeError("Failed to fetch");

    // When: the settings screen classifies the failure
    const state = toSettingsErrorState(failure);

    // Then: the error remains retryable and localized
    expect(state.kind).toBe("error");
    expect(state.canRetry).toBe(true);
    expect(state.message).toMatch(/[가-힣]/);
  });
});
