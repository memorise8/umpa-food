import type { HouseholdPatch, HouseholdResponse } from "@umpa-food/shared";
import { useState } from "react";
import {
  Pressable,
  Switch,
  Text,
  TextInput,
  View,
} from "react-native";

import type { ApiClient } from "./api";
import { settingsFormStyles as styles } from "./settings-form.styles";
import { colors } from "./theme";

type SettingsFormProps = {
  readonly budgetLabel: string;
  readonly client: ApiClient;
  readonly household: HouseholdResponse;
  readonly onSaved: (household: HouseholdResponse) => void;
};

const toSettingList = (value: string): readonly string[] =>
  value
    .split(",")
    .map((item) => item.trim())
    .filter((item) => item.length > 0);

export function SettingsForm({
  budgetLabel,
  client,
  household,
  onSaved,
}: SettingsFormProps): React.ReactElement {
  const [memberCount, setMemberCount] = useState(String(household.member_count));
  const [members, setMembers] = useState(() =>
    household.members.map((member) => member.name).join(", "),
  );
  const [budget, setBudget] = useState(String(household.monthly_budget_krw));
  const [allergies, setAllergies] = useState(() =>
    household.allergies.join(", "),
  );
  const [dislikes, setDislikes] = useState(() =>
    household.disliked_ingredients.join(", "),
  );
  const [cuisines, setCuisines] = useState(() =>
    household.preferred_cuisines.join(", "),
  );
  const [weekdayLimit, setWeekdayLimit] = useState(
    String(household.weekday_max_cooking_minutes),
  );
  const [weekendLimit, setWeekendLimit] = useState(
    String(household.weekend_max_cooking_minutes),
  );
  const [breakfastSimple, setBreakfastSimple] = useState(
    () => household.breakfast_simple,
  );
  const [saveStatus, setSaveStatus] = useState<
    "idle" | "saving" | "saved" | "error"
  >("idle");

  const save = (): void => {
    const patch: HouseholdPatch = {
      allergies: [...toSettingList(allergies)],
      breakfast_simple: breakfastSimple,
      disliked_ingredients: [...toSettingList(dislikes)],
      member_count: Number(memberCount),
      members: [...toSettingList(members)],
      monthly_budget_krw: Number(budget),
      preferred_cuisines: [...toSettingList(cuisines)],
      weekday_max_cooking_minutes: Number(weekdayLimit),
      weekend_max_cooking_minutes: Number(weekendLimit),
    };

    setSaveStatus("saving");
    void client
      .updateHousehold(patch)
      .then((updatedHousehold) => {
        onSaved(updatedHousehold);
        setSaveStatus("saved");
      })
      .catch(() => setSaveStatus("error"));
  };

  return (
    <View style={styles.stack}>
      <View style={styles.summaryCard}>
        <Text style={styles.eyebrow}>현재 월 식비 예산</Text>
        <Text testID="persisted-budget" style={styles.budget}>
          {budgetLabel}
        </Text>
        <Text style={styles.helper}>저장 후 새로고침해도 같은 금액이 유지돼요.</Text>
      </View>

      <View style={styles.formCard}>
        <Text style={styles.sectionTitle}>가족과 예산</Text>
        <SettingInput
          label="구성원 이름 (쉼표로 구분)"
          onChangeText={setMembers}
          value={members}
        />
        <SettingInput
          keyboardType="numeric"
          label="가족 구성원 수"
          onChangeText={setMemberCount}
          value={memberCount}
        />
        <SettingInput
          keyboardType="numeric"
          label="월 식비 예산 (원)"
          onChangeText={setBudget}
          testID="budget-input"
          value={budget}
        />
      </View>

      <View style={styles.formCard}>
        <Text style={styles.sectionTitle}>식사 취향과 제한</Text>
        <SettingInput
          label="알레르기 (쉼표로 구분)"
          onChangeText={setAllergies}
          value={allergies}
        />
        <SettingInput
          label="싫어하는 재료 (쉼표로 구분)"
          onChangeText={setDislikes}
          value={dislikes}
        />
        <SettingInput
          label="선호 요리 (쉼표로 구분)"
          onChangeText={setCuisines}
          value={cuisines}
        />
      </View>

      <View style={styles.formCard}>
        <Text style={styles.sectionTitle}>조리 시간</Text>
        <SettingInput
          keyboardType="numeric"
          label="평일 최대 조리 시간 (분)"
          onChangeText={setWeekdayLimit}
          value={weekdayLimit}
        />
        <SettingInput
          keyboardType="numeric"
          label="주말 최대 조리 시간 (분)"
          onChangeText={setWeekendLimit}
          value={weekendLimit}
        />
        <View style={styles.switchRow}>
          <View style={styles.switchCopy}>
            <Text style={styles.label}>간단한 아침 선호</Text>
            <Text style={styles.helper}>빠르게 준비할 메뉴를 우선해요.</Text>
          </View>
          <Switch
            accessibilityLabel="간단한 아침 선호"
            onValueChange={setBreakfastSimple}
            trackColor={{
              false: colors.borderDefault,
              true: colors.accentPrimary,
            }}
            value={breakfastSimple}
          />
        </View>
      </View>

      <Pressable
        accessibilityRole="button"
        disabled={saveStatus === "saving"}
        onPress={save}
        style={({ pressed }) => [
          styles.saveButton,
          pressed ? styles.pressed : undefined,
        ]}
        testID="save-settings"
      >
        <Text style={styles.saveButtonText}>
          {saveStatus === "saving" ? "저장 중…" : "설정 저장"}
        </Text>
      </Pressable>
      <Text accessibilityLiveRegion="polite" style={styles.feedback}>
        {saveStatus === "saved"
          ? "설정을 저장했어요."
          : saveStatus === "error"
            ? "저장하지 못했어요. 입력값을 확인해 주세요."
            : ""}
      </Text>
    </View>
  );
}

type SettingInputProps = {
  readonly keyboardType?: "default" | "numeric";
  readonly label: string;
  readonly onChangeText: (value: string) => void;
  readonly testID?: string;
  readonly value: string;
};

function SettingInput({
  keyboardType = "default",
  label,
  onChangeText,
  testID,
  value,
}: SettingInputProps): React.ReactElement {
  return (
    <View style={styles.field}>
      <Text style={styles.label}>{label}</Text>
      <TextInput
        accessibilityLabel={label}
        inputMode={keyboardType === "numeric" ? "numeric" : "text"}
        onChangeText={onChangeText}
        style={styles.input}
        testID={testID}
        value={value}
      />
    </View>
  );
}
