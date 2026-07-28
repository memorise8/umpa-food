import type { MealPlanChangeResponse, MealPlanResponse } from "@umpa-food/shared";
import {
  act,
  create,
  type ReactTestInstance,
  type ReactTestRenderer,
} from "react-test-renderer";
import { StyleSheet } from "react-native";
import { describe, expect, it, vi } from "vitest";

import { MealChangePanel } from "../src/meal-change-panel";

const plan: MealPlanResponse = {
  days: [
    {
      id: "day-1",
      meals: [
        {
          id: "meal-1",
          locked: true,
          recipe_id: "beef",
          servings: 4,
          slot: "dinner",
        },
      ],
      plan_date: "2026-07-31",
    },
  ],
  household_id: "household-1",
  id: "plan-1",
  period_weeks: 1,
  summary: {
    estimated_cost_krw: 100_000,
    remaining_budget_krw: 50_000,
    weekly_budget_krw: 150_000,
  },
  week_start: "2026-07-27",
};

const response: MealPlanChangeResponse = {
  after: plan,
  applied: false,
  before: plan,
  differences: [],
  guidance_ko: "AI 연결 없이 안전한 규칙으로 요청을 확인했어요.",
  resolution: {
    attempts: 0,
    intent: "reduce_beef",
    reason: "backend_disabled",
    source: "deterministic_fallback",
  },
};

const button = (root: ReactTestInstance, label: string): ReactTestInstance =>
  root.find((node) => node.props.accessibilityLabel === label);

describe("natural-language meal change", () => {
  it("uses the token focus border without the browser default outline", async () => {
    // Given
    let renderer: ReactTestRenderer | undefined;
    await act(async () => {
      renderer = create(
        <MealChangePanel
          client={{
            changeMealPlan: async () => response,
          }}
          onPlanChange={() => undefined}
          plan={plan}
        />,
      );
    });
    if (renderer === undefined) throw new TypeError("renderer was not created");
    const input = renderer.root.findByProps({ accessibilityLabel: "식단 변경 요청" });

    // When
    await act(async () => input.props.onFocus());

    // Then
    expect(StyleSheet.flatten(input.props.style)).toMatchObject({
      outlineWidth: 0,
    });
  });

  it("shows the no-key backend note and a Korean before/after result", async () => {
    // Given
    const changeMealPlan = vi.fn(async () => response);
    const client = { changeMealPlan };
    let renderer: ReactTestRenderer | undefined;
    await act(async () => {
      renderer = create(
        <MealChangePanel
          client={client}
          onPlanChange={() => undefined}
          plan={plan}
        />,
      );
    });
    if (renderer === undefined) throw new TypeError("renderer was not created");
    const input = renderer.root.findByProps({ accessibilityLabel: "식단 변경 요청" });

    // When
    await act(async () => {
      input.props.onChangeText("소고기를 줄여줘");
    });
    await act(async () => {
      button(renderer.root, "자연어로 식단 변경").props.onPress();
      await Promise.resolve();
      await Promise.resolve();
    });

    // Then
    expect(changeMealPlan).toHaveBeenCalledTimes(1);
    expect(
      renderer.root.findAllByProps({ children: "AI 키를 앱에 넣지 않아도 돼요." }),
    ).not.toHaveLength(0);
    expect(
      renderer.root.findAllByProps({
        children: "AI 연결 없이 안전한 규칙으로 요청을 확인했어요.",
      }),
    ).not.toHaveLength(0);
    expect(renderer.root.findAllByProps({ children: "변경 전" })).not.toHaveLength(0);
    expect(renderer.root.findAllByProps({ children: "변경 후" })).not.toHaveLength(0);
  });

  it("blocks rapid double submit and preserves the visible plan on failure", async () => {
    // Given
    let rejectRequest: ((error: TypeError) => void) | undefined;
    const changeMealPlan = vi.fn(
      () =>
        new Promise<MealPlanChangeResponse>((_resolve, reject) => {
          rejectRequest = reject;
        }),
    );
    const onPlanChange = vi.fn();
    let renderer: ReactTestRenderer | undefined;
    await act(async () => {
      renderer = create(
        <MealChangePanel
          client={{ changeMealPlan }}
          onPlanChange={onPlanChange}
          plan={plan}
        />,
      );
    });
    if (renderer === undefined) throw new TypeError("renderer was not created");
    const input = renderer.root.findByProps({ accessibilityLabel: "식단 변경 요청" });
    await act(async () => input.props.onChangeText("소고기를 줄여줘"));

    // When
    act(() => {
      button(renderer.root, "자연어로 식단 변경").props.onPress();
      button(renderer.root, "자연어로 식단 변경").props.onPress();
    });
    await act(async () => {
      rejectRequest?.(new TypeError("offline"));
      await Promise.resolve();
    });

    // Then
    expect(changeMealPlan).toHaveBeenCalledTimes(1);
    expect(onPlanChange).not.toHaveBeenCalled();
    expect(
      renderer.root.findAllByProps({
        children: "요청을 적용하지 못했어요. 현재 식단은 그대로 유지했어요.",
      }),
    ).not.toHaveLength(0);
  });
});
