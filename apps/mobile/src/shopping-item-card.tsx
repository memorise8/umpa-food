import type { ShoppingListItemResponse } from "@umpa-food/shared";
import { Pressable, Text, TextInput, View } from "react-native";

import { formatKrw } from "./formatters";
import {
  formatQuantity,
  parseActualPrice,
  priceSourceLabel,
} from "./shopping-state";
import { shoppingStyles } from "./shopping.styles";
import { workspaceStyles as styles } from "./workspace.styles";

type ShoppingItemCardProps = {
  readonly actualPrice: string;
  readonly busy: boolean;
  readonly checkedBusy: boolean;
  readonly item: ShoppingListItemResponse;
  readonly onActualPriceChange: (value: string) => void;
  readonly onPurchase: () => void;
  readonly onToggle: () => void;
  readonly purchased: boolean;
};

export function ShoppingItemCard({
  actualPrice,
  busy,
  checkedBusy,
  item,
  onActualPriceChange,
  onPurchase,
  onToggle,
  purchased,
}: ShoppingItemCardProps): React.ReactElement {
  const priceState = parseActualPrice(actualPrice);
  const invalid = priceState.kind === "invalid";
  const purchaseDisabled = priceState.kind !== "valid" || busy || purchased;
  const label = item.ingredient_name;

  return (
    <View style={[styles.card, item.checked ? shoppingStyles.itemChecked : undefined]}>
      <View>
        <Text style={styles.itemTitle}>{label}</Text>
        <Text style={shoppingStyles.estimate}>
          예상 {formatKrw(item.estimated_price_krw)}
        </Text>
        <Text style={styles.itemMeta}>
          가격 기준 {priceSourceLabel(item.price_source)}
        </Text>
      </View>
      <View style={shoppingStyles.divider} />
      <Text style={styles.itemMeta}>
        팬트리 사용 {formatQuantity(item.pantry_quantity_used)}
        {item.required_unit}
      </Text>
      <Text style={styles.itemMeta}>
        필요 {formatQuantity(item.required_quantity)}
        {item.required_unit} · 부족 {formatQuantity(item.shortage_quantity)}
        {item.shortage_unit}
      </Text>
      <Text style={styles.itemMeta}>
        {formatQuantity(item.package_size)}
        {item.package_unit} × {item.package_count}개 = 구매{" "}
        {formatQuantity(item.purchase_quantity)}
        {item.package_unit}
      </Text>
      <View style={shoppingStyles.keywordPill}>
        <Text style={styles.itemMeta}>
          제외 키워드 {item.excluded_keywords.join(", ") || "없음"}
        </Text>
      </View>
      <Pressable
        accessibilityLabel={`${label} 구매 완료 ${item.checked ? "해제" : "표시"}`}
        accessibilityRole="checkbox"
        accessibilityState={{
          busy: checkedBusy,
          checked: item.checked,
          disabled: checkedBusy,
        }}
        disabled={checkedBusy}
        onPress={onToggle}
        style={({ pressed }) => [
          shoppingStyles.check,
          pressed ? styles.pressed : undefined,
        ]}
      >
        <View
          style={[
            shoppingStyles.checkMark,
            item.checked ? shoppingStyles.checkMarkActive : undefined,
          ]}
        >
          <Text style={shoppingStyles.checkMarkText}>
            {item.checked ? "✓" : ""}
          </Text>
        </View>
        <Text style={styles.label}>
          {checkedBusy
            ? "저장 중…"
            : item.checked
              ? "구매 완료"
              : "구매 전"}
        </Text>
      </Pressable>
      <View style={shoppingStyles.actualPriceRow}>
        <View style={[styles.field, shoppingStyles.inputGrow]}>
          <Text style={styles.label}>실제 구매가</Text>
          <TextInput
            accessibilityLabel={`${label} 실제 구매가`}
            editable={!purchased}
            inputMode="numeric"
            onChangeText={onActualPriceChange}
            placeholder="예: 6200"
            style={styles.input}
            value={actualPrice}
          />
        </View>
        <Pressable
          accessibilityLabel={`${label} 실제 구매가 반영`}
          accessibilityRole="button"
          accessibilityState={{
            busy,
            disabled: purchaseDisabled,
          }}
          disabled={purchaseDisabled}
          onPress={onPurchase}
          style={[
            styles.button,
            purchaseDisabled ? styles.buttonDisabled : undefined,
          ]}
        >
          <Text style={styles.buttonText}>
            {purchased ? "반영 완료" : busy ? "반영 중…" : "가격 반영"}
          </Text>
        </Pressable>
      </View>
      {invalid ? (
        <Text accessibilityLiveRegion="polite" style={styles.error}>
          0원 이상의 숫자를 입력해 주세요.
        </Text>
      ) : null}
    </View>
  );
}
