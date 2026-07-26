import type {
  HouseholdResponse,
  IngredientResponse,
  PantryItemCreate,
  PantryItemResponse,
  StorageLocation,
} from "@umpa-food/shared";
import { useEffect, useState } from "react";
import { Pressable, Text, TextInput, View } from "react-native";

import {
  toPantryInputState,
  toPantryRequestError,
  type ApiClient,
} from "./api";
import { workspaceStyles as styles } from "./workspace.styles";

type PantryFormProps = {
  readonly client: ApiClient;
  readonly editing: PantryItemResponse | null;
  readonly household: HouseholdResponse;
  readonly ingredients: readonly IngredientResponse[];
  readonly onCancel: () => void;
  readonly onSaved: (item: PantryItemResponse) => void;
};

const storageOptions = [
  ["refrigerator", "냉장"],
  ["freezer", "냉동"],
  ["room", "실온"],
] as const satisfies readonly (readonly [StorageLocation, string])[];

const toApiDate = (value: string): string | null =>
  value.trim().length === 0
    ? null
    : new Date(`${value.trim()}T00:00:00+09:00`).toISOString();

export function PantryForm({
  client,
  editing,
  household,
  ingredients,
  onCancel,
  onSaved,
}: PantryFormProps): React.ReactElement {
  const currentIngredient = ingredients.find(
    ({ id }) => id === editing?.ingredient_id,
  );
  const [ingredientName, setIngredientName] = useState(
    currentIngredient?.display_name_ko ?? "",
  );
  const [quantity, setQuantity] = useState(editing ? String(editing.quantity) : "");
  const [unit, setUnit] = useState(editing?.unit ?? "개");
  const [storage, setStorage] = useState<StorageLocation>(
    editing?.storage_location ?? "refrigerator",
  );
  const [purchasedAt, setPurchasedAt] = useState(
    editing?.purchased_at?.slice(0, 10) ?? "",
  );
  const [expiresAt, setExpiresAt] = useState(
    editing?.expires_at?.slice(0, 10) ?? "",
  );
  const [message, setMessage] = useState<string | null>(null);
  const [isSaving, setSaving] = useState(false);

  useEffect(() => {
    setIngredientName(currentIngredient?.display_name_ko ?? "");
    setQuantity(editing ? String(editing.quantity) : "");
    setUnit(editing?.unit ?? "개");
    setStorage(editing?.storage_location ?? "refrigerator");
    setPurchasedAt(editing?.purchased_at?.slice(0, 10) ?? "");
    setExpiresAt(editing?.expires_at?.slice(0, 10) ?? "");
    setMessage(null);
  }, [currentIngredient?.display_name_ko, editing]);

  const save = (): void => {
    if (isSaving) return;
    const quantityState = toPantryInputState(quantity);
    if (quantityState.kind === "invalid") {
      setMessage(quantityState.message);
      return;
    }
    const ingredient = ingredients.find(
      ({ display_name_ko }) => display_name_ko === ingredientName.trim(),
    );
    if (ingredient === undefined) {
      setMessage("재료 이름을 목록과 같게 입력해 주세요.");
      return;
    }
    const input: PantryItemCreate = {
      expires_at: toApiDate(expiresAt),
      household_id: household.id,
      ingredient_id: ingredient.id,
      purchased_at: toApiDate(purchasedAt),
      quantity: quantityState.quantity,
      storage_location: storage,
      unit: unit.trim(),
    };
    setSaving(true);
    setMessage(null);
    const request =
      editing === null
        ? client.createPantryItem(input)
        : client.updatePantryItem(editing.id, {
            expires_at: input.expires_at,
            purchased_at: input.purchased_at,
            quantity: input.quantity,
            storage_location: input.storage_location,
            unit: input.unit,
          });
    void request
      .then(onSaved)
      .catch((error: unknown) => setMessage(toPantryRequestError(error).message))
      .finally(() => setSaving(false));
  };

  return (
    <View style={styles.card}>
      <Text style={styles.sectionTitle}>
        {editing === null ? "재료 추가" : "재료 수정"}
      </Text>
      <View style={styles.field}>
        <Text style={styles.label}>재료 이름</Text>
        <TextInput
          accessibilityLabel="재료 이름"
          onChangeText={setIngredientName}
          placeholder="예: 양파"
          style={styles.input}
          value={ingredientName}
        />
      </View>
      <View style={styles.fieldGrid}>
        <View style={[styles.field, styles.fieldGrow]}>
          <Text style={styles.label}>수량</Text>
          <TextInput
            accessibilityLabel="수량"
            inputMode="decimal"
            onChangeText={setQuantity}
            placeholder="0보다 큰 숫자"
            style={styles.input}
            value={quantity}
          />
        </View>
        <View style={[styles.field, styles.fieldGrow]}>
          <Text style={styles.label}>단위</Text>
          <TextInput
            accessibilityLabel="단위"
            onChangeText={setUnit}
            placeholder="개, g, kg"
            style={styles.input}
            value={unit}
          />
        </View>
      </View>
      <View style={styles.field}>
        <Text style={styles.label}>보관 위치</Text>
        <View style={styles.actionRow}>
          {storageOptions.map(([value, label]) => (
            <Pressable
              accessibilityRole="button"
              key={value}
              onPress={() => setStorage(value)}
              style={[styles.choice, storage === value ? styles.choiceSelected : undefined]}
            >
              <Text
                style={[
                  styles.choiceText,
                  storage === value ? styles.choiceTextSelected : undefined,
                ]}
              >
                {label}
              </Text>
            </Pressable>
          ))}
        </View>
      </View>
      <View style={styles.fieldGrid}>
        <View style={[styles.field, styles.fieldGrow]}>
          <Text style={styles.label}>구매일</Text>
          <TextInput
            accessibilityLabel="구매일"
            onChangeText={setPurchasedAt}
            placeholder="YYYY-MM-DD"
            style={styles.input}
            value={purchasedAt}
          />
        </View>
        <View style={[styles.field, styles.fieldGrow]}>
          <Text style={styles.label}>소비기한 (선택)</Text>
          <TextInput
            accessibilityLabel="소비기한"
            onChangeText={setExpiresAt}
            placeholder="YYYY-MM-DD"
            style={styles.input}
            value={expiresAt}
          />
        </View>
      </View>
      {message ? (
        <Text accessibilityLiveRegion="polite" style={styles.error}>
          {message}
        </Text>
      ) : null}
      <View style={styles.actionRow}>
        <Pressable
          accessibilityRole="button"
          disabled={isSaving}
          onPress={save}
          style={({ pressed }) => [
            styles.button,
            isSaving ? styles.buttonDisabled : undefined,
            pressed ? styles.pressed : undefined,
          ]}
        >
          <Text style={styles.buttonText}>{isSaving ? "저장 중…" : "저장하기"}</Text>
        </Pressable>
        <Pressable
          accessibilityRole="button"
          onPress={onCancel}
          style={[styles.button, styles.buttonOutline]}
        >
          <Text style={[styles.buttonText, styles.buttonTextOutline]}>취소</Text>
        </Pressable>
      </View>
    </View>
  );
}
