import { Text, View } from "react-native";

import { mealPlanStyles as mealStyles } from "./meal-plan.styles";
import { workspaceStyles as styles } from "./workspace.styles";

type MealPlanSummaryItemProps = {
  readonly label: string;
  readonly value: string;
};

export function MealPlanSummaryItem({
  label,
  value,
}: MealPlanSummaryItemProps): React.ReactElement {
  return (
    <View style={mealStyles.summaryItem}>
      <Text style={styles.itemMeta}>{label}</Text>
      <Text style={styles.itemTitle}>{value}</Text>
    </View>
  );
}
