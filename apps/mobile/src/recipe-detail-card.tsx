import type {
  RecipeDetailResponse,
  RecipeSummaryResponse,
} from "@umpa-food/shared";
import { Pressable, Text, View } from "react-native";

import { formatKrw } from "./formatters";
import { mealPlanStyles as mealStyles } from "./meal-plan.styles";
import { workspaceStyles as styles } from "./workspace.styles";

const difficultyLabels: Readonly<Record<string, string>> = {
  easy: "쉬움",
  hard: "어려움",
  medium: "보통",
};

type RecipeDetailCardProps = {
  readonly busy: boolean;
  readonly detail: RecipeDetailResponse;
  readonly locked: boolean;
  readonly mealLabel: string;
  readonly onCancelReplacement: () => void;
  readonly onConfirmReplacement: (recipe: RecipeSummaryResponse) => void;
  readonly onLock: () => void;
  readonly onOpenReplacement: () => void;
  readonly replacementOpen: boolean;
  readonly replacements: readonly RecipeSummaryResponse[];
};

export function RecipeDetailCard({
  busy,
  detail,
  locked,
  mealLabel,
  onCancelReplacement,
  onConfirmReplacement,
  onLock,
  onOpenReplacement,
  replacementOpen,
  replacements,
}: RecipeDetailCardProps): React.ReactElement {
  return (
    <View accessibilityLabel={`${mealLabel} 레시피 상세`} style={styles.card}>
      <View style={mealStyles.detailSection}>
        <Text style={styles.eyebrow}>{mealLabel}</Text>
        <Text accessibilityRole="header" style={styles.sectionTitle}>
          {detail.name}
        </Text>
        <Text style={styles.itemMeta}>
          {detail.cuisine} · {difficultyLabels[detail.difficulty] ?? detail.difficulty} ·{" "}
          {detail.cooking_minutes}분 ·{" "}
          {formatKrw(detail.estimated_cost_krw)}
        </Text>
      </View>

      <View style={mealStyles.divider} />
      <View style={mealStyles.detailSection}>
        <Text style={styles.itemTitle}>재료</Text>
        {detail.ingredients.map((ingredient) => (
          <Text key={ingredient.ingredient_id} style={styles.description}>
            {ingredient.display_name_ko} {ingredient.quantity}
            {ingredient.unit}
            {ingredient.note ? ` · ${ingredient.note}` : ""}
          </Text>
        ))}
      </View>

      <View style={mealStyles.detailSection}>
        <Text style={styles.itemTitle}>조리 순서</Text>
        {detail.instructions.map((instruction, index) => (
          <View key={instruction} style={mealStyles.orderedRow}>
            <Text style={styles.label}>{index + 1}.</Text>
            <Text style={[styles.description, styles.fieldGrow]}>
              {instruction}
            </Text>
          </View>
        ))}
      </View>

      <View style={mealStyles.detailSection}>
        <Text style={styles.itemTitle}>
          1인분 영양 {detail.nutrition_is_estimate ? "추정치" : ""}
        </Text>
        <View style={mealStyles.nutritionGrid}>
          <Nutrition label="열량" value={`${detail.nutrition_per_serving.calories_kcal} kcal`} />
          <Nutrition label="단백질" value={`${detail.nutrition_per_serving.protein_g} g`} />
          <Nutrition label="탄수화물" value={`${detail.nutrition_per_serving.carbs_g} g`} />
          <Nutrition label="지방" value={`${detail.nutrition_per_serving.fat_g} g`} />
        </View>
      </View>

      <View style={styles.actionRow}>
        <Pressable
          accessibilityLabel={`${mealLabel} 잠그기`}
          accessibilityRole="button"
          accessibilityState={{ disabled: busy || locked }}
          disabled={busy || locked}
          onPress={onLock}
          style={[styles.button, busy || locked ? styles.buttonDisabled : undefined]}
        >
          <Text style={styles.buttonText}>{locked ? "잠금됨" : "이 식사 잠그기"}</Text>
        </Pressable>
        <Pressable
          accessibilityLabel={`${mealLabel} 다른 메뉴 찾기`}
          accessibilityRole="button"
          accessibilityState={{ disabled: busy || locked }}
          disabled={busy || locked}
          onPress={onOpenReplacement}
          style={[
            styles.button,
            styles.buttonOutline,
            busy || locked ? styles.buttonDisabled : undefined,
          ]}
        >
          <Text style={[styles.buttonText, styles.buttonTextOutline]}>
            다른 메뉴로 바꾸기
          </Text>
        </Pressable>
      </View>

      {locked ? (
        <Text accessibilityLiveRegion="polite" style={styles.itemMeta}>
          잠긴 식사는 최적화와 메뉴 변경에서 그대로 유지돼요.
        </Text>
      ) : null}

      {replacementOpen ? (
        <View accessibilityLiveRegion="polite" style={mealStyles.detailSection}>
          <Text style={styles.itemTitle}>바꿀 메뉴를 확인해 주세요</Text>
          {replacements.map((recipe) => (
            <View key={recipe.id} style={styles.card}>
              <Text style={styles.itemTitle}>{recipe.name}</Text>
              <Text style={styles.itemMeta}>
                {recipe.cooking_minutes}분 · {formatKrw(recipe.estimated_cost_krw)}
              </Text>
              <View style={styles.actionRow}>
                <Pressable
                  accessibilityLabel={`${recipe.name}으로 교체 확인`}
                  accessibilityRole="button"
                  disabled={busy}
                  onPress={() => onConfirmReplacement(recipe)}
                  style={styles.button}
                >
                  <Text style={styles.buttonText}>이 메뉴로 교체</Text>
                </Pressable>
              </View>
            </View>
          ))}
          <Pressable
            accessibilityLabel="메뉴 교체 취소"
            accessibilityRole="button"
            onPress={onCancelReplacement}
            style={[styles.button, styles.buttonOutline]}
          >
            <Text style={[styles.buttonText, styles.buttonTextOutline]}>취소</Text>
          </Pressable>
        </View>
      ) : null}
    </View>
  );
}

function Nutrition({
  label,
  value,
}: {
  readonly label: string;
  readonly value: string;
}): React.ReactElement {
  return (
    <View style={mealStyles.nutritionItem}>
      <Text style={styles.itemMeta}>{label}</Text>
      <Text style={styles.label}>{value}</Text>
    </View>
  );
}
