import type {
  HouseholdResponse,
  IngredientResponse,
  PantryItemResponse,
} from "@umpa-food/shared";
import { useState } from "react";
import { Pressable, Text, View } from "react-native";

import { toPantryRequestError, type ApiClient } from "./api";
import { formatSeoulDate } from "./formatters";
import { PantryForm } from "./pantry-form";
import { workspaceStyles as styles } from "./workspace.styles";

type PantryScreenProps = {
  readonly client: ApiClient;
  readonly household: HouseholdResponse;
  readonly ingredients: readonly IngredientResponse[];
  readonly initialItems: readonly PantryItemResponse[];
  readonly onReload: () => void;
};

const storageLabel = {
  freezer: "냉동",
  refrigerator: "냉장",
  room: "실온",
} as const;

const dateLabel = (value: string | null): string =>
  value === null ? "미입력" : formatSeoulDate(new Date(value));

export function PantryScreen({
  client,
  household,
  ingredients,
  initialItems,
  onReload,
}: PantryScreenProps): React.ReactElement {
  const [items, setItems] = useState(initialItems);
  const [editing, setEditing] = useState<PantryItemResponse | null>(null);
  const [isAdding, setAdding] = useState(false);
  const [deleteCandidate, setDeleteCandidate] =
    useState<PantryItemResponse | null>(null);
  const [isDeleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const ingredientName = (ingredientId: string): string =>
    ingredients.find(({ id }) => id === ingredientId)?.display_name_ko ??
    "알 수 없는 재료";

  const saveItem = (saved: PantryItemResponse): void => {
    setItems((current) => {
      const exists = current.some(({ id }) => id === saved.id);
      return exists
        ? current.map((item) => (item.id === saved.id ? saved : item))
        : [...current, saved];
    });
    setEditing(null);
    setAdding(false);
    setError(null);
  };

  const confirmDelete = (): void => {
    if (deleteCandidate === null || isDeleting) return;
    const deletingId = deleteCandidate.id;
    setDeleting(true);
    setError(null);
    void client
      .deletePantryItem(deletingId)
      .then(() => {
        setItems((current) => current.filter(({ id }) => id !== deletingId));
        setDeleteCandidate(null);
      })
      .catch((failure: unknown) => {
        setError(toPantryRequestError(failure).message);
      })
      .finally(() => setDeleting(false));
  };

  if (isAdding || editing !== null) {
    return (
      <PantryForm
        client={client}
        editing={editing}
        household={household}
        ingredients={ingredients}
        onCancel={() => {
          setAdding(false);
          setEditing(null);
        }}
        onSaved={saveItem}
      />
    );
  }

  return (
    <View style={styles.section}>
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>우리 집 팬트리</Text>
        <Text style={styles.description}>
          가진 재료를 적으면 추천이 더 정확해져요.
        </Text>
        <Pressable
          accessibilityRole="button"
          onPress={() => setAdding(true)}
          style={({ pressed }) => [
            styles.button,
            pressed ? styles.pressed : undefined,
          ]}
        >
          <Text style={styles.buttonText}>재료 추가하기</Text>
        </Pressable>
      </View>

      {items.length === 0 ? (
        <View accessibilityLiveRegion="polite" style={styles.card}>
          <Text style={styles.itemTitle}>아직 등록한 재료가 없어요</Text>
          <Text style={styles.description}>
            자주 쓰는 식재료부터 하나씩 추가해 보세요.
          </Text>
        </View>
      ) : (
        items.map((item) => (
          <View key={item.id} style={styles.card}>
            <View>
              <Text style={styles.itemTitle}>
                {ingredientName(item.ingredient_id)}
              </Text>
              <Text style={styles.itemMeta}>
                {item.quantity}
                {item.unit} · {storageLabel[item.storage_location]}
              </Text>
              <Text style={styles.itemMeta}>
                구매일 {dateLabel(item.purchased_at)} · 소비기한{" "}
                {dateLabel(item.expires_at)}
              </Text>
            </View>
            <View style={styles.actionRow}>
              <Pressable
                accessibilityRole="button"
                onPress={() => setEditing(item)}
                style={[styles.button, styles.buttonOutline]}
              >
                <Text style={[styles.buttonText, styles.buttonTextOutline]}>수정</Text>
              </Pressable>
              <Pressable
                accessibilityRole="button"
                onPress={() => setDeleteCandidate(item)}
                style={[styles.button, styles.buttonOutline]}
              >
                <Text style={[styles.buttonText, styles.buttonTextOutline]}>삭제</Text>
              </Pressable>
            </View>
          </View>
        ))
      )}

      {deleteCandidate ? (
        <View accessibilityLiveRegion="polite" style={styles.card}>
          <Text style={styles.itemTitle}>
            {ingredientName(deleteCandidate.ingredient_id)} 삭제할까요?
          </Text>
          <Text style={styles.description}>
            삭제하면 다음 식단 생성에서 이 재료를 사용할 수 없어요.
          </Text>
          <View style={styles.actionRow}>
            <Pressable
              accessibilityRole="button"
              disabled={isDeleting}
              onPress={confirmDelete}
              style={[styles.button, styles.buttonDanger]}
            >
              <Text style={styles.buttonText}>
                {isDeleting ? "삭제 중…" : "삭제하기"}
              </Text>
            </Pressable>
            <Pressable
              accessibilityRole="button"
              onPress={() => setDeleteCandidate(null)}
              style={[styles.button, styles.buttonOutline]}
            >
              <Text style={[styles.buttonText, styles.buttonTextOutline]}>취소</Text>
            </Pressable>
          </View>
        </View>
      ) : null}

      {error ? (
        <View accessibilityLiveRegion="polite" style={styles.card}>
          <Text style={styles.error}>{error}</Text>
          <Pressable
            accessibilityRole="button"
            onPress={onReload}
            style={[styles.button, styles.buttonOutline]}
          >
            <Text style={[styles.buttonText, styles.buttonTextOutline]}>다시 불러오기</Text>
          </Pressable>
        </View>
      ) : null}
    </View>
  );
}
