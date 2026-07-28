import type {
  MealPlanChangeResponse,
  MealPlanResponse,
} from "@umpa-food/shared";
import { useRef, useState } from "react";
import { Pressable, Text, TextInput, View } from "react-native";

import type { ApiClient } from "./api";
import { formatKrw } from "./formatters";
import { slotLabels } from "./meal-plan-state";
import { workspaceStyles as styles } from "./workspace.styles";

type MealChangePanelProps = {
  readonly client: Pick<ApiClient, "changeMealPlan">;
  readonly onPlanChange: (plan: MealPlanResponse) => void;
  readonly plan: MealPlanResponse;
};

type ChangeState =
  | { readonly kind: "idle" }
  | { readonly kind: "submitting" }
  | { readonly kind: "success"; readonly response: MealPlanChangeResponse }
  | { readonly kind: "error"; readonly message: string };

export function MealChangePanel({
  client,
  onPlanChange,
  plan,
}: MealChangePanelProps): React.ReactElement {
  const [text, setText] = useState("");
  const [state, setState] = useState<ChangeState>({ kind: "idle" });
  const [inputFocused, setInputFocused] = useState(false);
  const [buttonPressed, setButtonPressed] = useState(false);
  const operationRef = useRef(false);

  const submit = (): void => {
    const requestText = text.trim();
    if (requestText.length === 0) {
      setState({
        kind: "error",
        message: "바꾸고 싶은 내용을 한국어로 입력해 주세요.",
      });
      return;
    }
    if (operationRef.current) return;
    operationRef.current = true;
    setState({ kind: "submitting" });
    void client
      .changeMealPlan(plan.id, requestText, plan)
      .then((response) => {
        setState({ kind: "success", response });
        if (response.applied) onPlanChange(response.after);
      })
      .catch(() => {
        setState({
          kind: "error",
          message: "요청을 적용하지 못했어요. 현재 식단은 그대로 유지했어요.",
        });
      })
      .finally(() => {
        operationRef.current = false;
      });
  };

  return (
    <View accessibilityLabel="자연어 식단 변경" style={styles.card}>
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>말로 식단 바꾸기</Text>
        <Text style={styles.description}>
          소고기 줄이기 · 양배추 활용{"\n"}순한 맛 · 15만원 예산 · 금요일
          닭고기{"\n"}30분 이내처럼 요청해 보세요.
        </Text>
        <Text style={styles.itemMeta}>AI 키를 앱에 넣지 않아도 돼요.</Text>
      </View>
      <View style={styles.field}>
        <Text style={styles.label}>변경 요청</Text>
        <TextInput
          accessibilityLabel="식단 변경 요청"
          editable={state.kind !== "submitting"}
          multiline
          onBlur={() => setInputFocused(false)}
          onChangeText={(value) => {
            setText(value);
            if (state.kind === "error") setState({ kind: "idle" });
          }}
          onFocus={() => setInputFocused(true)}
          placeholder="예: 소고기는 줄이고 양배추를 써줘"
          style={[styles.input, inputFocused ? styles.inputFocused : undefined]}
          value={text}
        />
      </View>
      <Pressable
        accessibilityLabel="자연어로 식단 변경"
        accessibilityRole="button"
        accessibilityState={{
          busy: state.kind === "submitting",
          disabled: state.kind === "submitting",
        }}
        disabled={state.kind === "submitting"}
        onPress={submit}
        onPressIn={() => setButtonPressed(true)}
        onPressOut={() => setButtonPressed(false)}
        style={({ pressed }) => [
          styles.button,
          state.kind === "submitting" ? styles.buttonDisabled : undefined,
          pressed || buttonPressed ? styles.pressed : undefined,
        ]}
      >
        <Text style={styles.buttonText}>
          {state.kind === "submitting" ? "안전한 변경 확인 중…" : "식단 변경하기"}
        </Text>
      </Pressable>
      {state.kind === "error" ? (
        <Text accessibilityLiveRegion="polite" style={styles.error}>
          {state.message}
        </Text>
      ) : null}
      {state.kind === "success" ? (
        <ChangeResult response={state.response} />
      ) : null}
    </View>
  );
}

function ChangeResult({
  response,
}: {
  readonly response: MealPlanChangeResponse;
}): React.ReactElement {
  return (
    <View accessibilityLiveRegion="polite" style={styles.section}>
      <Text style={styles.itemTitle}>{response.guidance_ko}</Text>
      <View style={styles.actionRow}>
        <View style={styles.fieldGrow}>
          <Text style={styles.label}>변경 전</Text>
          <Text style={styles.itemMeta}>
            예상 {formatKrw(response.before.summary.estimated_cost_krw)}
          </Text>
        </View>
        <View style={styles.fieldGrow}>
          <Text style={styles.label}>변경 후</Text>
          <Text style={styles.itemMeta}>
            예상 {formatKrw(response.after.summary.estimated_cost_krw)}
          </Text>
        </View>
      </View>
      {response.differences.length === 0 ? (
        <Text style={styles.description}>바뀐 식사는 없고 기존 계획을 유지했어요.</Text>
      ) : (
        response.differences.map((difference) => (
          <View key={difference.planned_meal_id} style={styles.field}>
            <Text style={styles.itemMeta}>
              {difference.plan_date} · {slotLabels[difference.slot]}
            </Text>
            <Text style={styles.description}>
              {difference.previous_recipe_name} → {difference.new_recipe_name}
            </Text>
          </View>
        ))
      )}
    </View>
  );
}
