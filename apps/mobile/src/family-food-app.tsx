import type {
  HouseholdResponse,
  IngredientResponse,
  PantryItemResponse,
} from "@umpa-food/shared";
import { Link } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useState } from "react";
import { Pressable, ScrollView, StyleSheet, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { toPantryRequestError, type ApiClient } from "./api";
import { GenerationScreen } from "./generation-screen";
import { PantryScreen } from "./pantry-screen";
import { workspaceStyles as styles } from "./workspace.styles";

type WorkspaceData = {
  readonly household: HouseholdResponse;
  readonly ingredients: readonly IngredientResponse[];
  readonly pantryItems: readonly PantryItemResponse[];
};

type WorkspaceState =
  | { readonly kind: "invitation" }
  | { readonly kind: "loading" }
  | { readonly data: WorkspaceData; readonly kind: "ready" }
  | { readonly kind: "error"; readonly message: string };

type FamilyFoodAppProps = {
  readonly client: ApiClient;
};

export function FamilyFoodApp({
  client,
}: FamilyFoodAppProps): React.ReactElement {
  const [state, setState] = useState<WorkspaceState>({ kind: "invitation" });
  const [tab, setTab] = useState<"pantry" | "generation">("pantry");

  const load = (): void => {
    setState({ kind: "loading" });
    void Promise.all([
      client.getHousehold(),
      client.listIngredients(),
      client.listPantryItems(),
    ])
      .then(([household, ingredients, pantryItems]) => {
        setState({
          data: { household, ingredients, pantryItems },
          kind: "ready",
        });
      })
      .catch((error: unknown) => {
        setState({
          kind: "error",
          message: toPantryRequestError(error).message,
        });
      });
  };

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar style="dark" />
      <ScrollView contentContainerStyle={styles.scrollContent}>
        <View style={styles.page}>
          <View style={styles.section}>
            <Text style={styles.eyebrow}>엄마 푸드</Text>
            <Text accessibilityRole="header" style={styles.heading}>
              이번 주 집밥을{"\n"}가볍게 준비해요
            </Text>
            <Text style={styles.description}>
              팬트리와 가족 취향으로 일주일 식단을 만들어요.
            </Text>
          </View>

          {state.kind === "invitation" ? (
            <View style={styles.card}>
              <Text style={styles.itemTitle}>준비된 데모 가족으로 시작해 보세요</Text>
              <Text style={styles.description}>
                팬트리와 식단을 체험해 보세요.
              </Text>
              <Pressable
                accessibilityRole="button"
                onPress={load}
                style={({ pressed }) => [
                  styles.button,
                  pressed ? styles.pressed : undefined,
                ]}
              >
                <Text style={styles.buttonText}>데모 시작하기</Text>
              </Pressable>
            </View>
          ) : null}

          {state.kind === "loading" ? (
            <View accessibilityLiveRegion="polite" style={styles.card}>
              <Text style={styles.itemTitle}>가족과 팬트리를 불러오는 중이에요</Text>
            </View>
          ) : null}

          {state.kind === "error" ? (
            <View accessibilityLiveRegion="polite" style={styles.card}>
              <Text style={styles.error}>{state.message}</Text>
              <Pressable
                accessibilityRole="button"
                onPress={load}
                style={styles.button}
              >
                <Text style={styles.buttonText}>다시 시도</Text>
              </Pressable>
            </View>
          ) : null}

          {state.kind === "ready" ? (
            <>
              <View style={styles.card}>
                <Text style={styles.eyebrow}>데모 가족 불러옴</Text>
                <Text style={styles.itemTitle}>{state.data.household.name}</Text>
                <Text style={styles.itemMeta}>
                  {state.data.household.member_count}명이 함께 먹는 식단
                </Text>
              </View>
              <View accessibilityRole="tablist" style={styles.tabRow}>
                <Pressable
                  accessibilityRole="tab"
                  accessibilityState={{ selected: tab === "pantry" }}
                  onPress={() => setTab("pantry")}
                  style={[styles.tab, tab === "pantry" ? styles.tabActive : undefined]}
                >
                  <Text
                    style={[
                      styles.tabText,
                      tab === "pantry" ? styles.tabTextActive : undefined,
                    ]}
                  >
                    팬트리
                  </Text>
                </Pressable>
                <Pressable
                  accessibilityRole="tab"
                  accessibilityState={{ selected: tab === "generation" }}
                  onPress={() => setTab("generation")}
                  style={[
                    styles.tab,
                    tab === "generation" ? styles.tabActive : undefined,
                  ]}
                >
                  <Text
                    style={[
                      styles.tabText,
                      tab === "generation" ? styles.tabTextActive : undefined,
                    ]}
                  >
                    식단 조건
                  </Text>
                </Pressable>
              </View>
              {tab === "pantry" ? (
                <PantryScreen
                  client={client}
                  household={state.data.household}
                  ingredients={state.data.ingredients}
                  initialItems={state.data.pantryItems}
                  onReload={load}
                />
              ) : (
                <GenerationScreen
                  client={client}
                  household={state.data.household}
                />
              )}
            </>
          ) : null}

          <Link href="/settings" asChild>
            <Pressable
              style={StyleSheet.flatten([styles.button, styles.buttonOutline])}
            >
              <Text style={[styles.buttonText, styles.buttonTextOutline]}>
                가족 식단 설정 열기
              </Text>
            </Pressable>
          </Link>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}
