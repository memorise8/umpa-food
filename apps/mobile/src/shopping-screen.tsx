import type {
  MealPlanResponse,
  PriceHistoryResponse,
  ShoppingListResponse,
} from "@umpa-food/shared";
import { useRef, useState } from "react";
import { Pressable, Text, View } from "react-native";

import { toPantryRequestError, type ApiClient } from "./api";
import { formatKrw } from "./formatters";
import { PriceHistoryCard } from "./price-history-card";
import { ShoppingItemCard } from "./shopping-item-card";
import {
  categoryGroups,
  parseActualPrice,
  reconciledTotal,
} from "./shopping-state";
import { shoppingStyles } from "./shopping.styles";
import { workspaceStyles as styles } from "./workspace.styles";

export type ShoppingScreenClient = Pick<
  ApiClient,
  | "createShoppingList"
  | "getPriceHistory"
  | "getShoppingList"
  | "recordPurchase"
  | "updateShoppingItem"
>;

type ShoppingScreenProps = {
  readonly client: ShoppingScreenClient;
  readonly plan: MealPlanResponse;
};

type ShoppingState =
  | { readonly kind: "idle" }
  | { readonly kind: "loading" }
  | { readonly kind: "error"; readonly message: string }
  | { readonly kind: "ready"; readonly list: ShoppingListResponse };

export function ShoppingScreen({
  client,
  plan,
}: ShoppingScreenProps): React.ReactElement {
  const [state, setState] = useState<ShoppingState>({ kind: "idle" });
  const [actualDrafts, setActualDrafts] = useState<ReadonlyMap<string, string>>(
    new Map(),
  );
  const [actualPrices, setActualPrices] = useState<ReadonlyMap<string, number>>(
    new Map(),
  );
  const [checkBusyId, setCheckBusyId] = useState<string | null>(null);
  const [purchaseBusyId, setPurchaseBusyId] = useState<string | null>(null);
  const [priceHistory, setPriceHistory] = useState<PriceHistoryResponse | null>(
    null,
  );
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const createBusyRef = useRef(false);
  const checkBusyRef = useRef(new Set<string>());
  const purchaseBusyRef = useRef(new Set<string>());

  const createList = (): void => {
    if (createBusyRef.current) return;
    createBusyRef.current = true;
    setState({ kind: "loading" });
    setStatusMessage(null);
    void client
      .createShoppingList(plan.id, {
        as_of: new Date().toISOString(),
        idempotency_key: `mobile-shopping-${plan.id}`,
      })
      .then((list) => setState({ kind: "ready", list }))
      .catch((error: unknown) =>
        setState({
          kind: "error",
          message: toPantryRequestError(error).message,
        }),
      )
      .finally(() => {
        createBusyRef.current = false;
      });
  };

  const toggleItem = (
    list: ShoppingListResponse,
    itemId: string,
    checked: boolean,
  ): void => {
    if (checkBusyRef.current.has(itemId)) return;
    checkBusyRef.current.add(itemId);
    setCheckBusyId(itemId);
    setStatusMessage(null);
    void client
      .updateShoppingItem(itemId, checked)
      .then(() => client.getShoppingList(list.id))
      .then((readback) => {
        setState({ kind: "ready", list: readback });
        setStatusMessage("구매 상태를 저장했어요.");
      })
      .catch((error: unknown) =>
        setStatusMessage(toPantryRequestError(error).message),
      )
      .finally(() => {
        checkBusyRef.current.delete(itemId);
        setCheckBusyId(null);
      });
  };

  const recordActualPrice = (
    list: ShoppingListResponse,
    itemId: string,
  ): void => {
    const item = list.items.find((candidate) => candidate.id === itemId);
    const price = parseActualPrice(actualDrafts.get(itemId) ?? "");
    if (item === undefined || price.kind !== "valid") return;
    if (purchaseBusyRef.current.has(itemId)) return;
    purchaseBusyRef.current.add(itemId);
    setPurchaseBusyId(itemId);
    setStatusMessage(null);
    void client
      .recordPurchase({
        actual_price_krw: price.value,
        idempotency_key: `mobile-purchase-${item.id}`,
        purchased_at: new Date().toISOString(),
        quantity: item.purchase_quantity,
        shopping_list_item_id: item.id,
        unit: item.package_unit,
      })
      .then((purchase) => {
        setActualPrices((current) => {
          const next = new Map(current);
          next.set(item.id, purchase.actual_price_krw);
          return next;
        });
        setStatusMessage("실제 구매가를 예상 합계에 반영했어요.");
        return client
          .getPriceHistory(new Date().toISOString())
          .then(setPriceHistory)
          .catch((error: unknown) => {
            const requestError = toPantryRequestError(error);
            setStatusMessage(
              `실제 구매가는 반영했지만 가격 기록을 불러오지 못했어요. ${requestError.message}`,
            );
          });
      })
      .catch((error: unknown) =>
        setStatusMessage(toPantryRequestError(error).message),
      )
      .finally(() => {
        purchaseBusyRef.current.delete(itemId);
        setPurchaseBusyId(null);
      });
  };

  if (state.kind === "idle") {
    return (
      <Pressable
        accessibilityLabel="장보기 목록 만들기"
        accessibilityRole="button"
        onPress={createList}
        style={styles.button}
      >
        <Text style={styles.buttonText}>장보기 목록 만들기</Text>
      </Pressable>
    );
  }

  if (state.kind === "loading") {
    return (
      <View accessibilityLiveRegion="polite" style={styles.card}>
        <Text style={styles.itemTitle}>장보기 수량을 계산하고 있어요</Text>
      </View>
    );
  }

  if (state.kind === "error") {
    return (
      <View accessibilityLiveRegion="polite" style={styles.card}>
        <Text style={styles.error}>{state.message}</Text>
        <Pressable
          accessibilityLabel="장보기 목록 다시 시도"
          accessibilityRole="button"
          onPress={createList}
          style={styles.button}
        >
          <Text style={styles.buttonText}>다시 시도</Text>
        </Pressable>
      </View>
    );
  }

  const forecast = reconciledTotal(state.list, actualPrices);
  const budgetDelta = plan.summary.weekly_budget_krw - forecast;

  return (
    <View style={styles.section}>
      <View accessibilityLabel="장보기 비용 요약" style={styles.card}>
        <Text style={styles.sectionTitle}>이번 주 장보기</Text>
        <View style={shoppingStyles.summaryRow}>
          <View>
            <Text style={styles.itemMeta}>예상 합계</Text>
            <Text style={shoppingStyles.summaryValue}>
              {formatKrw(state.list.total_estimated_price_krw)}
            </Text>
          </View>
          <View>
            <Text style={styles.itemMeta}>실구매 반영 예상 합계</Text>
            <Text style={shoppingStyles.summaryValue}>{formatKrw(forecast)}</Text>
          </View>
          <View>
            <Text style={styles.itemMeta}>장보기 후 주간 예산</Text>
            <Text style={shoppingStyles.summaryValue}>
              {budgetDelta >= 0 ? "+" : ""}
              {formatKrw(budgetDelta)}
            </Text>
          </View>
        </View>
      </View>
      {statusMessage ? (
        <Text accessibilityLiveRegion="polite" style={styles.itemMeta}>
          {statusMessage}
        </Text>
      ) : null}
      {priceHistory ? <PriceHistoryCard history={priceHistory} /> : null}
      {Array.from(categoryGroups(state.list)).map(([category, items]) => (
        <View key={category} style={shoppingStyles.category}>
          <Text accessibilityRole="header" style={styles.sectionTitle}>
            {category}
          </Text>
          {items.map((item) => (
            <ShoppingItemCard
              actualPrice={actualDrafts.get(item.id) ?? ""}
              busy={purchaseBusyId === item.id}
              checkedBusy={checkBusyId === item.id}
              item={item}
              key={item.id}
              onActualPriceChange={(value) =>
                setActualDrafts((current) => {
                  const next = new Map(current);
                  next.set(item.id, value);
                  return next;
                })
              }
              onPurchase={() => recordActualPrice(state.list, item.id)}
              onToggle={() => toggleItem(state.list, item.id, !item.checked)}
              purchased={actualPrices.has(item.id)}
            />
          ))}
        </View>
      ))}
    </View>
  );
}
