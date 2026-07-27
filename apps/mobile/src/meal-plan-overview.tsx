import type { MealPlanResponse } from "@umpa-food/shared";
import { Pressable, Text, View } from "react-native";

import { formatKrw } from "./formatters";
import { mealPlanStyles as mealStyles } from "./meal-plan.styles";
import { MealPlanSummaryItem } from "./meal-plan-summary";
import { workspaceStyles as styles } from "./workspace.styles";

type MealPlanOverviewProps = {
  readonly busy: boolean;
  readonly onOptimize: () => void;
  readonly plan: MealPlanResponse;
  readonly totalCookingMinutes: number;
};

export function MealPlanOverview({
  busy,
  onOptimize,
  plan,
  totalCookingMinutes,
}: MealPlanOverviewProps): React.ReactElement {
  const periodWeeks = plan.period_weeks;
  return (
    <View
      accessibilityLabel={periodWeeks === 1 ? "주간 식단 요약" : "4주 식단 요약"}
      style={styles.card}
    >
      <Text style={styles.sectionTitle}>
        {periodWeeks === 1 ? "이번 주 식단" : "4주 식단"}
      </Text>
      <View style={mealStyles.summaryGrid}>
        <MealPlanSummaryItem label="총 조리 시간" value={`${totalCookingMinutes}분`} />
        <MealPlanSummaryItem
          label="예상 식비"
          value={formatKrw(plan.summary.estimated_cost_krw)}
        />
        <MealPlanSummaryItem
          label={periodWeeks === 1 ? "주간 예산" : "4주 예산"}
          value={formatKrw(plan.summary.weekly_budget_krw * periodWeeks)}
        />
        <MealPlanSummaryItem
          label="예산 차이"
          value={`${plan.summary.remaining_budget_krw >= 0 ? "+" : ""}${formatKrw(
            plan.summary.remaining_budget_krw,
          )}`}
        />
      </View>
      <Pressable
        accessibilityLabel="잠금 유지하고 다시 최적화"
        accessibilityRole="button"
        accessibilityState={{ busy, disabled: busy }}
        disabled={busy}
        onPress={onOptimize}
        style={[styles.button, busy ? styles.buttonDisabled : undefined]}
      >
        <Text style={styles.buttonText}>
          {busy ? "식단 최적화 중…" : "잠금 유지하고 다시 최적화"}
        </Text>
      </Pressable>
    </View>
  );
}
