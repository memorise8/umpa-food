import type {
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
