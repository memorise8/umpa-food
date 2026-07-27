import type {
  HouseholdResponse,
  MealPlanResponse,
  RecipeSummaryResponse,
} from "@umpa-food/shared";
import { useMemo, useState } from "react";
import { Pressable, Text, TextInput, View } from "react-native";

import { toPantryRequestError, type ApiClient } from "./api";
import { formatKrw } from "./formatters";
import { MealPlanCalendar } from "./meal-plan-calendar";
import type { MealPlanCalendarClient } from "./meal-plan-calendar";
import { ShoppingScreen, type ShoppingScreenClient } from "./shopping-screen";
import { workspaceStyles as styles } from "./workspace.styles";

type PlanningPeriodWeeks = 1 | 4;

const periodCopy = {
  1: {
    confirmation: "일주일 식단을 새로 생성할까요?",
    ready: "일주일 식단을 준비했어요.",
  },
  4: {
    confirmation: "4주 식단을 새로 생성할까요?",
    ready: "4주 식단을 준비했어요.",
  },
} as const;

type GenerationScreenProps = {
  readonly client: MealPlanCalendarClient & ShoppingScreenClient &
    Pick<ApiClient, "generateMealPlan" | "listRecipes">;
  readonly household: HouseholdResponse;
};

const nextMonday = (): string => {
  const date = new Date();
  const daysUntilMonday = ((8 - date.getUTCDay()) % 7) || 7;
  date.setUTCDate(date.getUTCDate() + daysUntilMonday);
  return date.toISOString().slice(0, 10);
};

export function GenerationScreen({
  client,
  household,
}: GenerationScreenProps): React.ReactElement {
  const initialWeek = useMemo(nextMonday, []);
  const [weekStart, setWeekStart] = useState(initialWeek);
  const [periodWeeks, setPeriodWeeks] = useState<PlanningPeriodWeeks>(1);
  const [isConfirming, setConfirming] = useState(false);
  const [isGenerating, setGenerating] = useState(false);
  const [plan, setPlan] = useState<MealPlanResponse | null>(null);
  const [recipes, setRecipes] = useState<readonly RecipeSummaryResponse[]>([]);
  const [message, setMessage] = useState<string | null>(null);

  const generate = (): void => {
    if (isGenerating) return;
    setConfirming(false);
    setGenerating(true);
    setMessage(null);
    void Promise.all([
      client.generateMealPlan({ period_weeks: periodWeeks, week_start: weekStart }),
      client.listRecipes(),
    ])
      .then(([generated, recipeCatalog]) => {
        setPlan(generated);
        setRecipes(recipeCatalog);
        setMessage(
          generated.days.length === 0
            ? "생성된 식사가 없어요. 조건을 조정한 뒤 다시 시도해 주세요."
            : periodCopy[periodWeeks].ready,
        );
      })
      .catch((error: unknown) => {
        setMessage(toPantryRequestError(error).message);
      })
      .finally(() => setGenerating(false));
  };

  return (
    <View style={styles.section}>
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>식단 조건</Text>
        <Text style={styles.description}>
          가족 설정과 팬트리로{"\n"}다음 1주 또는 4주를 준비해요.
        </Text>
      </View>
      <View style={styles.card}>
        <Text style={styles.itemTitle}>{household.name}</Text>
        <Text style={styles.itemMeta}>
          {household.member_count}명 · 월 예산 {formatKrw(household.monthly_budget_krw)}
        </Text>
        <Text style={styles.itemMeta}>
          선호 {household.preferred_cuisines.join(", ") || "미설정"} · 평일 조리{" "}
          {household.weekday_max_cooking_minutes}분 이내
        </Text>
      </View>
      <View style={styles.card}>
        <View style={styles.field}>
          <Text style={styles.label}>계획 기간</Text>
          <View style={styles.actionRow}>
            {([1, 4] as const).map((weeks) => {
              const selected = weeks === periodWeeks;
              return (
                <Pressable
                  accessibilityLabel={`${weeks}주 선택`}
                  accessibilityRole="button"
                  accessibilityState={{ selected }}
                  key={weeks}
                  onPress={() => setPeriodWeeks(weeks)}
                  style={[styles.choice, selected ? styles.choiceSelected : undefined]}
                >
                  <Text
                    style={[
                      styles.choiceText,
                      selected ? styles.choiceTextSelected : undefined,
                    ]}
                  >
                    {weeks}주
                  </Text>
                </Pressable>
              );
            })}
          </View>
        </View>
        <View style={styles.field}>
          <Text style={styles.label}>시작 월요일</Text>
          <TextInput
            accessibilityLabel="식단 시작 월요일"
            onChangeText={setWeekStart}
            placeholder="YYYY-MM-DD"
            style={styles.input}
            value={weekStart}
          />
        </View>
        <Pressable
          accessibilityLabel={`${periodWeeks}주 식단 생성하기`}
          accessibilityRole="button"
          disabled={isGenerating}
          onPress={() => setConfirming(true)}
          style={({ pressed }) => [
            styles.button,
            isGenerating ? styles.buttonDisabled : undefined,
            pressed ? styles.pressed : undefined,
          ]}
        >
          <Text style={styles.buttonText}>
            {isGenerating ? "식단 생성 중…" : `${periodWeeks}주 식단 생성하기`}
          </Text>
        </Pressable>
      </View>
      {isConfirming ? (
        <View accessibilityLiveRegion="polite" style={styles.card}>
          <Text style={styles.itemTitle}>{periodCopy[periodWeeks].confirmation}</Text>
          <Text style={styles.description}>
            {weekStart}부터 {periodWeeks * 7}일간의 추천을 만들어요.
          </Text>
          <View style={styles.actionRow}>
            <Pressable
              accessibilityLabel="식단 생성 확인"
              accessibilityRole="button"
              onPress={generate}
              style={styles.button}
            >
              <Text style={styles.buttonText}>생성 확인</Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              onPress={() => setConfirming(false)}
              style={[styles.button, styles.buttonOutline]}
            >
              <Text style={[styles.buttonText, styles.buttonTextOutline]}>취소</Text>
            </Pressable>
          </View>
        </View>
      ) : null}
      {message ? (
        <View accessibilityLiveRegion="polite" style={styles.card}>
          <Text style={plan === null ? styles.error : styles.itemTitle}>{message}</Text>
          {plan === null ? (
            <Pressable
              accessibilityRole="button"
              onPress={() => setConfirming(true)}
              style={[styles.button, styles.buttonOutline]}
            >
              <Text style={[styles.buttonText, styles.buttonTextOutline]}>다시 시도</Text>
            </Pressable>
          ) : null}
        </View>
      ) : null}
      {plan ? (
        <>
          <MealPlanCalendar
            client={client}
            onPlanChange={setPlan}
            plan={plan}
            recipes={recipes}
          />
          <ShoppingScreen client={client} plan={plan} />
        </>
      ) : null}
    </View>
  );
}
