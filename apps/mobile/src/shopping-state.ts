import type {
  PantryWasteStatus,
  PriceSource,
  ShoppingListItemResponse,
  ShoppingListResponse,
} from "@umpa-food/shared";

export type ActualPriceState =
  | { readonly kind: "empty" }
  | { readonly kind: "invalid" }
  | { readonly kind: "valid"; readonly value: number };

export function parseActualPrice(value: string): ActualPriceState {
  const trimmed = value.trim();
  if (trimmed.length === 0) return { kind: "empty" };
  const parsed = Number(trimmed);
  if (!Number.isInteger(parsed) || parsed < 0) return { kind: "invalid" };
  return { kind: "valid", value: parsed };
}

export function categoryGroups(
  shoppingList: ShoppingListResponse,
): ReadonlyMap<string, readonly ShoppingListItemResponse[]> {
  const groups = new Map<string, ShoppingListItemResponse[]>();
  for (const item of shoppingList.items) {
    const group = groups.get(item.category);
    if (group === undefined) {
      groups.set(item.category, [item]);
    } else {
      group.push(item);
    }
  }
  return groups;
}

export function reconciledTotal(
  shoppingList: ShoppingListResponse,
  actualPrices: ReadonlyMap<string, number>,
): number {
  return shoppingList.items.reduce(
    (total, item) =>
      total
      + (actualPrices.get(item.id) ?? item.estimated_price_krw),
    0,
  );
}

export function replaceShoppingItem(
  shoppingList: ShoppingListResponse,
  replacement: ShoppingListItemResponse,
): ShoppingListResponse {
  return {
    ...shoppingList,
    items: shoppingList.items.map((item) =>
      item.id === replacement.id ? replacement : item,
    ),
  };
}

export function formatQuantity(value: number): string {
  return new Intl.NumberFormat("ko-KR", {
    maximumFractionDigits: 2,
  }).format(value);
}

export function priceSourceLabel(source: PriceSource): string {
  switch (source) {
    case "household_median":
      return "우리 집 최근 90일 중간값";
    case "demo_median":
      return "전체 데모 중간값";
    case "seed":
      return "초기 기준가";
    default:
      return assertNever(source);
  }
}

export function wasteStatusLabel(status: PantryWasteStatus): string {
  switch (status) {
    case "expired":
      return "소비기한 지남";
    case "expiring_soon":
      return "3일 안에 소비 권장";
    default:
      return assertNever(status);
  }
}

const assertNever = (value: never): never => {
  throw new TypeError(`Unexpected shopping history variant: ${String(value)}`);
};
