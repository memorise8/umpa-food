import type { HouseholdResponse, MealPlanResponse } from "@umpa-food/shared";
import {
  act,
  create,
  type ReactTestInstance,
  type ReactTestRenderer,
} from "react-test-renderer";
import { describe, expect, it, vi } from "vitest";

import { GenerationScreen } from "../src/generation-screen";

const household: HouseholdResponse = {
  allergies: ["땅콩"],
  breakfast_simple: true,
  disliked_ingredients: ["고수"],
  id: "household-demo",
  member_count: 4,
  members: [],
  monthly_budget_krw: 800_000,
  name: "엄마네",
  preferred_cuisines: ["한식"],
  weekday_max_cooking_minutes: 30,
  weekend_max_cooking_minutes: 60,
};

const mealPlan: MealPlanResponse = {
  days: [],
  household_id: household.id,
  id: "00000000-0000-4000-8000-000000000100",
  period_weeks: 1,
  summary: {
    estimated_cost_krw: 120_000,
    remaining_budget_krw: 80_000,
    weekly_budget_krw: 200_000,
  },
  week_start: "2026-07-27",
};

const shoppingList = {
  created_at: "2026-07-26T12:00:00Z",
  household_id: household.id,
  id: "00000000-0000-4000-8000-000000000200",
  idempotency_key: "mobile-shopping-plan",
  items: [
    {
      category: "채소",
      checked: false,
      estimated_price_krw: 5_000,
      excluded_keywords: ["고수", "땅콩"],
      id: "00000000-0000-4000-8000-000000000300",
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
    {
      category: "단백질",
      checked: false,
      estimated_price_krw: 5_000,
      excluded_keywords: [],
      id: "00000000-0000-4000-8000-000000000301",
      ingredient_id: "ingredient-tofu",
      ingredient_name: "두부",
      package_count: 2,
      package_size: 300,
      package_unit: "g",
      pantry_quantity_used: 0,
      position: 1,
      price_source: "seed",
      purchase_quantity: 600,
      required_quantity: 600,
      required_unit: "g",
      shortage_quantity: 600,
      shortage_unit: "g",
    },
  ],
  meal_plan_id: mealPlan.id,
  total_estimated_price_krw: 10_000,
};

const button = (root: ReactTestInstance, label: string): ReactTestInstance =>
  root.find((node) => node.props.accessibilityLabel === label);

const visibleText = (node: ReactTestInstance): string =>
  node.children
    .map((child) =>
      typeof child === "string"
        ? child
        : typeof child === "number"
          ? String(child)
          : visibleText(child),
    )
    .join("");

const flush = async (): Promise<void> => {
  await Promise.resolve();
  await Promise.resolve();
  await Promise.resolve();
  await Promise.resolve();
};

const renderShopping = async (overrides: Record<string, unknown> = {}) => {
  const createShoppingList = vi.fn(async () => shoppingList);
  const getPriceHistory = vi.fn(async () => ({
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
        id: "00000000-0000-4000-8000-000000000400",
        ingredient_id: "ingredient-onion",
        ingredient_name: "양파",
        purchased_at: "2026-07-26T13:00:00Z",
        quantity: 1_000,
        unit: "g",
      },
    ],
  }));
  const getShoppingList = vi.fn(async () => ({
    ...shoppingList,
    items: shoppingList.items.map((item) => ({
      ...item,
      checked: item.id.endsWith("300"),
    })),
  }));
  const updateShoppingItem = vi.fn(async (id: string, checked: boolean) => ({
    ...shoppingList.items[0],
    checked,
    id,
  }));
  const recordPurchase = vi.fn(async () => ({
    actual_price_krw: 6_200,
    household_id: household.id,
    id: "00000000-0000-4000-8000-000000000400",
    idempotency_key: "mobile-purchase-item",
    ingredient_id: "ingredient-onion",
    purchased_at: "2026-07-26T13:00:00Z",
    quantity: 1_000,
    shopping_list_item_id: shoppingList.items[0]?.id ?? "",
    unit: "g",
  }));
  const client = {
    changeMealPlan: async () => {
      throw new TypeError("not changed");
    },
    createShoppingList,
    generateMealPlan: async () => mealPlan,
    getPriceHistory,
    getRecipe: async () => {
      throw new TypeError("unused");
    },
    getShoppingList,
    listRecipes: async () => [],
    lockPlannedMeal: async () => {
      throw new TypeError("unused");
    },
    optimizeMealPlan: async () => ({ differences: [], meal_plan: mealPlan }),
    recordPurchase,
    replacePlannedMeal: async () => {
      throw new TypeError("unused");
    },
    updateShoppingItem,
    ...overrides,
  };
  let renderer: ReactTestRenderer | undefined;
  await act(async () => {
    renderer = create(<GenerationScreen client={client} household={household} />);
  });
  if (renderer === undefined) throw new TypeError("renderer was not created");
  await act(async () => {
    button(renderer.root, "1주 식단 생성하기").props.onPress();
  });
  await act(async () => {
    button(renderer.root, "식단 생성 확인").props.onPress();
    await flush();
  });
  await act(async () => {
    button(renderer.root, "장보기 목록 만들기").props.onPress();
    await flush();
  });
  return {
    client: {
      createShoppingList,
      getPriceHistory,
      getShoppingList,
      recordPurchase,
      updateShoppingItem,
    },
    renderer,
  };
};

describe("shopping and actual-price flow", () => {
  it("renders category groups and complete purchase math", async () => {
    // Given: a generated plan with a server shopping list
    const { renderer } = await renderShopping();

    // When: the shopping list is shown
    const text = visibleText(renderer.root);

    // Then: category, pantry, package, exclusion, estimate, and budget data are visible
    expect(text).toContain("채소");
    expect(text).toContain("단백질");
    expect(text).toContain("팬트리 사용 200g");
    expect(text).toContain("필요 900g · 부족 700g");
    expect(text).toContain("500g × 2개 = 구매 1,000g");
    expect(text).toContain("제외 키워드 고수, 땅콩");
    expect(text).toContain("제외 키워드 없음");
    expect(text).toContain("예상 합계");
    expect(text).toContain("장보기 후 주간 예산");
  });

  it("persists a checked item and uses server readback", async () => {
    // Given: an unchecked shopping item
    const { client, renderer } = await renderShopping();

    // When: the caregiver checks it
    await act(async () => {
      button(renderer.root, "양파 구매 완료 표시").props.onPress();
      await flush();
    });

    // Then: the patch is followed by readback and the checked state is visible
    expect(client.updateShoppingItem).toHaveBeenCalledTimes(1);
    expect(client.getShoppingList).toHaveBeenCalledTimes(1);
    expect(button(renderer.root, "양파 구매 완료 해제").props.accessibilityState).toEqual(
      expect.objectContaining({ checked: true }),
    );
  });

  it("blocks an invalid actual price before submit", async () => {
    // Given: a shopping item with a negative actual-price draft
    const { client, renderer } = await renderShopping();
    await act(async () => {
      renderer.root
        .findByProps({ accessibilityLabel: "양파 실제 구매가" })
        .props.onChangeText("-1");
    });

    // When: the purchase editor validates the draft
    const submit = button(renderer.root, "양파 실제 구매가 반영");

    // Then: an error is visible, the action is disabled, and no request is sent
    expect(submit.props.accessibilityState).toEqual(
      expect.objectContaining({ disabled: true }),
    );
    expect(renderer.root.findByProps({ children: "0원 이상의 숫자를 입력해 주세요." })).toBeDefined();
    expect(client.recordPurchase).not.toHaveBeenCalled();
  });

  it("records once on double submit and reconciles forecast and budget", async () => {
    // Given: a valid actual price that differs from the estimate
    const { client, renderer } = await renderShopping();
    await act(async () => {
      renderer.root
        .findByProps({ accessibilityLabel: "양파 실제 구매가" })
        .props.onChangeText("6200");
    });

    // When: submit is pressed twice before the request settles
    await act(async () => {
      const submit = button(renderer.root, "양파 실제 구매가 반영");
      submit.props.onPress();
      submit.props.onPress();
      await flush();
    });

    // Then: one idempotent request updates the visible reconciled forecast
    expect(client.recordPurchase).toHaveBeenCalledTimes(1);
    expect(client.getPriceHistory).toHaveBeenCalledTimes(1);
    expect(renderer.root.findByProps({ children: "₩11,200" })).toBeDefined();
    expect(visibleText(renderer.root)).toContain("+₩188,800");
    expect(visibleText(renderer.root)).toContain("최근 실제 구매");
    expect(visibleText(renderer.root)).toContain("양파 · ₩6,200");
    expect(visibleText(renderer.root)).toContain("폐기 위험");
    expect(visibleText(renderer.root)).toContain("양파 2개 · 소비기한 지남");
  });

  it("keeps an offline shopping failure retryable", async () => {
    // Given: shopping-list creation fails once while offline
    const createShoppingList = vi
      .fn()
      .mockRejectedValueOnce(new TypeError("offline"))
      .mockResolvedValueOnce(shoppingList);
    const { renderer } = await renderShopping({ createShoppingList });

    // When: the caregiver retries
    await act(async () => {
      button(renderer.root, "장보기 목록 다시 시도").props.onPress();
      await flush();
    });

    // Then: the recovered list is visible and the same action was safely retried
    expect(createShoppingList).toHaveBeenCalledTimes(2);
    expect(renderer.root.findByProps({ children: "예상 합계" })).toBeDefined();
  });
});
