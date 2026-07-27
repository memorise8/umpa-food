import type { PriceHistoryResponse } from "@umpa-food/shared";
import { Text, View } from "react-native";

import { formatKrw } from "./formatters";
import { formatQuantity, wasteStatusLabel } from "./shopping-state";
import { shoppingStyles } from "./shopping.styles";
import { workspaceStyles as styles } from "./workspace.styles";

type PriceHistoryCardProps = {
  readonly history: PriceHistoryResponse;
};

export function PriceHistoryCard({
  history,
}: PriceHistoryCardProps): React.ReactElement {
  return (
    <View accessibilityLabel="가격 기록과 폐기 위험" style={styles.card}>
      <Text accessibilityRole="header" style={styles.sectionTitle}>
        가격 기록
      </Text>
      <Text style={styles.label}>최근 실제 구매</Text>
      {history.purchases.length === 0 ? (
        <Text style={styles.itemMeta}>아직 기록된 실제 구매가 없어요.</Text>
      ) : (
        history.purchases.slice(0, 3).map((purchase) => (
          <Text key={purchase.id} style={styles.itemMeta}>
            {purchase.ingredient_name} · {formatKrw(purchase.actual_price_krw)} ·{" "}
            {purchase.purchased_at.slice(0, 10)}
          </Text>
        ))
      )}
      <View style={shoppingStyles.divider} />
      <Text style={styles.label}>폐기 위험</Text>
      {history.pantry_signals.length === 0 ? (
        <Text style={styles.itemMeta}>소비기한이 임박한 팬트리가 없어요.</Text>
      ) : (
        history.pantry_signals.slice(0, 3).map((signal) => (
          <Text key={signal.item_id} style={styles.itemMeta}>
            {signal.ingredient_name} {formatQuantity(signal.quantity)}
            {signal.unit} · {wasteStatusLabel(signal.status)}
          </Text>
        ))
      )}
    </View>
  );
}
