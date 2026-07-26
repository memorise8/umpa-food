import type {
  MealPlanResponse,
  RecipeSummaryResponse,
} from "@umpa-food/shared";
import { Pressable, Text, View } from "react-native";

import { mealPlanStyles as mealStyles } from "./meal-plan.styles";
import {
  slotLabels,
  type Meal,
  weekdayFor,
} from "./meal-plan-state";
import { workspaceStyles as styles } from "./workspace.styles";

const slotOrder = { breakfast: 0, lunch: 1, dinner: 2 } as const;

type MealPlanDayProps = {
  readonly day: MealPlanResponse["days"][number];
  readonly onOpenMeal: (meal: Meal) => void;
  readonly recipeById: ReadonlyMap<string, RecipeSummaryResponse>;
  readonly selectedMealId: string | null;
};

export function MealPlanDay({
  day,
  onOpenMeal,
  recipeById,
  selectedMealId,
}: MealPlanDayProps): React.ReactElement {
  const weekday = weekdayFor(day.plan_date);
  const orderedMeals = [...day.meals].sort(
    (left, right) => slotOrder[left.slot] - slotOrder[right.slot],
  );
  return (
    <View style={mealStyles.dayCard}>
      <View style={mealStyles.dayHeader}>
        <Text style={styles.itemTitle}>{weekday}요일</Text>
        <Text style={styles.itemMeta}>{day.plan_date.slice(5)}</Text>
      </View>
      {orderedMeals.map((meal) => {
        const recipe = recipeById.get(meal.recipe_id);
        const recipeName = recipe?.name ?? "레시피 불러오는 중";
        const mealLabel = `${weekday}요일 ${slotLabels[meal.slot]}`;
        const selected = selectedMealId === meal.id;
        return (
          <Pressable
            accessibilityLabel={`식사 상세 열기 ${mealLabel} ${recipeName}${
              meal.locked ? " 잠금됨" : ""
            }`}
            accessibilityRole="button"
            accessibilityState={{ selected }}
            key={meal.id}
            onPress={() => onOpenMeal(meal)}
            style={[
              mealStyles.mealRow,
              selected ? mealStyles.mealRowSelected : undefined,
            ]}
          >
            <Text style={mealStyles.mealSlot}>{slotLabels[meal.slot]}</Text>
            <View style={mealStyles.mealCopy}>
              <Text style={mealStyles.mealTitle}>{recipeName}</Text>
              <Text style={styles.itemMeta}>
                {recipe?.cooking_minutes ?? 0}분 · {meal.servings}인분
              </Text>
            </View>
            {meal.locked ? <Text style={mealStyles.lockBadge}>잠금됨</Text> : null}
          </Pressable>
        );
      })}
    </View>
  );
}
