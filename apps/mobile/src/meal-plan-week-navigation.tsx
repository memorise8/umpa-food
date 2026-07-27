import { Pressable, Text, View } from "react-native";

import { workspaceStyles as styles } from "./workspace.styles";

type MealPlanWeekNavigationProps = {
  readonly onNavigate: (weekIndex: number) => void;
  readonly weekIndex: number;
};

export function MealPlanWeekNavigation({
  onNavigate,
  weekIndex,
}: MealPlanWeekNavigationProps): React.ReactElement {
  return (
    <View accessibilityLabel="4주 식단 탐색" style={styles.card}>
      <Text
        accessibilityLabel={`${weekIndex + 1}주차 / 4주`}
        accessibilityLiveRegion="polite"
        style={styles.itemTitle}
      >
        {weekIndex + 1}주차 / 4주
      </Text>
      <View style={styles.actionRow}>
        <Pressable
          accessibilityLabel="이전 주 보기"
          accessibilityRole="button"
          accessibilityState={{ disabled: weekIndex === 0 }}
          disabled={weekIndex === 0}
          onPress={() => onNavigate(weekIndex - 1)}
          style={[
            styles.button,
            styles.buttonOutline,
            weekIndex === 0 ? styles.buttonDisabled : undefined,
          ]}
        >
          <Text style={[styles.buttonText, styles.buttonTextOutline]}>이전 주</Text>
        </Pressable>
        <Pressable
          accessibilityLabel="다음 주 보기"
          accessibilityRole="button"
          accessibilityState={{ disabled: weekIndex === 3 }}
          disabled={weekIndex === 3}
          onPress={() => onNavigate(weekIndex + 1)}
          style={[
            styles.button,
            styles.buttonOutline,
            weekIndex === 3 ? styles.buttonDisabled : undefined,
          ]}
        >
          <Text style={[styles.buttonText, styles.buttonTextOutline]}>다음 주</Text>
        </Pressable>
      </View>
    </View>
  );
}
