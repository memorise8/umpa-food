import type {
  MealPlanResponse,
  RecipeDetailResponse,
  RecipeSummaryResponse,
} from "@umpa-food/shared";
import { useMemo, useRef, useState } from "react";
import { Pressable, Text, View } from "react-native";

import { toPantryRequestError, type ApiClient } from "./api";
import { formatKrw } from "./formatters";
import { MealPlanDay } from "./meal-plan-day";
import {
  findMeal,
  slotLabels,
  type Meal,
  updateMeal,
  weekdayForMeal,
} from "./meal-plan-state";
import { mealPlanStyles as mealStyles } from "./meal-plan.styles";
import { MealPlanSummaryItem } from "./meal-plan-summary";
import { RecipeDetailCard } from "./recipe-detail-card";
import { workspaceStyles as styles } from "./workspace.styles";

type MealPlanCalendarProps = {
  readonly client: MealPlanCalendarClient;
  readonly onPlanChange: (plan: MealPlanResponse) => void;
  readonly plan: MealPlanResponse;
  readonly recipes: readonly RecipeSummaryResponse[];
};

export type MealPlanCalendarClient = Pick<
  ApiClient,
  | "getRecipe"
  | "lockPlannedMeal"
  | "optimizeMealPlan"
  | "replacePlannedMeal"
>;

type DetailState =
  | { readonly kind: "closed" }
  | { readonly kind: "loading"; readonly mealId: string }
  | {
      readonly detail: RecipeDetailResponse;
      readonly kind: "ready";
      readonly mealId: string;
    }
  | { readonly kind: "error"; readonly mealId: string; readonly message: string };

export function MealPlanCalendar({
  client,
  onPlanChange,
  plan,
  recipes,
}: MealPlanCalendarProps): React.ReactElement {
  const [detailState, setDetailState] = useState<DetailState>({ kind: "closed" });
  const [replacementOpen, setReplacementOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const operationRef = useRef(false);
  const [optimizationError, setOptimizationError] = useState<string | null>(null);
  const recipeById = useMemo(
    () => new Map(recipes.map((recipe) => [recipe.id, recipe])),
    [recipes],
  );
  const selectedMeal = findMeal(plan, detailState.kind === "closed" ? null : detailState.mealId);
  const totalCookingMinutes = plan.days.reduce(
    (total, day) =>
      total
      + day.meals.reduce(
        (dayTotal, meal) =>
          dayTotal + (recipeById.get(meal.recipe_id)?.cooking_minutes ?? 0),
        0,
      ),
    0,
  );

  const openDetail = (meal: Meal): void => {
    setReplacementOpen(false);
    setDetailState({ kind: "loading", mealId: meal.id });
    void client
      .getRecipe(meal.recipe_id)
      .then((detail) => setDetailState({ detail, kind: "ready", mealId: meal.id }))
      .catch((error: unknown) =>
        setDetailState({
          kind: "error",
          mealId: meal.id,
          message: toPantryRequestError(error).message,
        }),
      );
  };

  const lockSelected = (): void => {
    if (selectedMeal === null || operationRef.current) return;
    operationRef.current = true;
    setBusy(true);
    void client
      .lockPlannedMeal(selectedMeal.id)
      .then((locked) => onPlanChange(updateMeal(plan, locked)))
      .catch((error: unknown) =>
        setOptimizationError(
          `${toPantryRequestError(error).message} 현재 식단은 그대로 유지했어요.`,
        ),
      )
      .finally(() => {
        operationRef.current = false;
        setBusy(false);
      });
  };

  const optimize = (): void => {
    if (operationRef.current) return;
    operationRef.current = true;
    setBusy(true);
    setOptimizationError(null);
    void client
      .optimizeMealPlan(plan.id)
      .then((response) => onPlanChange(response.meal_plan))
      .catch(() =>
        setOptimizationError(
          "조건에 맞는 식단을 만들지 못했어요.\n기존 계획을 유지했어요.",
        ),
      )
      .finally(() => {
        operationRef.current = false;
        setBusy(false);
      });
  };

  const replaceSelected = (recipe: RecipeSummaryResponse): void => {
    if (selectedMeal === null || selectedMeal.locked || operationRef.current) return;
    operationRef.current = true;
    setBusy(true);
    void client
      .replacePlannedMeal(selectedMeal.id, {
        recipe_id: recipe.id,
        servings: selectedMeal.servings,
      })
      .then((replacement) => {
        onPlanChange(updateMeal(plan, replacement));
        setReplacementOpen(false);
        openDetail({ ...selectedMeal, ...replacement });
      })
      .catch((error: unknown) =>
        setOptimizationError(
          `${toPantryRequestError(error).message} 현재 식단은 그대로 유지했어요.`,
        ),
      )
      .finally(() => {
        operationRef.current = false;
        setBusy(false);
      });
  };

  return (
    <View style={styles.section}>
      <View accessibilityLabel="주간 식단 요약" style={styles.card}>
        <Text style={styles.sectionTitle}>이번 주 식단</Text>
        <View style={mealStyles.summaryGrid}>
          <MealPlanSummaryItem label="총 조리 시간" value={`${totalCookingMinutes}분`} />
          <MealPlanSummaryItem
            label="예상 식비"
            value={formatKrw(plan.summary.estimated_cost_krw)}
          />
          <MealPlanSummaryItem
            label="주간 예산"
            value={formatKrw(plan.summary.weekly_budget_krw)}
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
          onPress={optimize}
          style={[styles.button, busy ? styles.buttonDisabled : undefined]}
        >
          <Text style={styles.buttonText}>
            {busy ? "식단 최적화 중…" : "잠금 유지하고 다시 최적화"}
          </Text>
        </Pressable>
      </View>

      {optimizationError ? (
        <View accessibilityLiveRegion="polite" style={styles.card}>
          <Text style={styles.error}>{optimizationError}</Text>
          <Pressable
            accessibilityLabel="식단 최적화 다시 시도"
            accessibilityRole="button"
            onPress={optimize}
            style={[styles.button, styles.buttonOutline]}
          >
            <Text style={[styles.buttonText, styles.buttonTextOutline]}>
              다시 시도
            </Text>
          </Pressable>
        </View>
      ) : null}

      <View accessibilityLabel="7일 식단 달력" style={mealStyles.calendar}>
        {plan.days.map((day) => (
          <MealPlanDay
            day={day}
            key={day.id}
            onOpenMeal={openDetail}
            recipeById={recipeById}
            selectedMealId={
              detailState.kind === "closed" ? null : detailState.mealId
            }
          />
        ))}
      </View>

      {detailState.kind === "loading" ? (
        <View accessibilityLiveRegion="polite" style={styles.card}>
          <Text style={styles.itemTitle}>레시피를 불러오는 중이에요</Text>
        </View>
      ) : null}
      {detailState.kind === "error" ? (
        <View accessibilityLiveRegion="polite" style={styles.card}>
          <Text style={styles.error}>{detailState.message}</Text>
        </View>
      ) : null}
      {detailState.kind === "ready" && selectedMeal ? (
        <RecipeDetailCard
          busy={busy}
          detail={detailState.detail}
          locked={selectedMeal.locked}
          mealLabel={`${weekdayForMeal(plan, selectedMeal)} ${slotLabels[selectedMeal.slot]}`}
          onCancelReplacement={() => setReplacementOpen(false)}
          onConfirmReplacement={replaceSelected}
          onLock={lockSelected}
          onOpenReplacement={() => setReplacementOpen(true)}
          replacementOpen={replacementOpen}
          replacements={recipes.filter(
            (recipe) =>
              recipe.id !== selectedMeal.recipe_id
              && recipe.meal_types.includes(selectedMeal.slot),
          )}
        />
      ) : null}
    </View>
  );
}
