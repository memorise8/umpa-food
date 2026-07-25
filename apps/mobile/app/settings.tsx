import { HTTPError } from "ky";
import { StatusBar } from "expo-status-bar";
import type { HouseholdResponse } from "@umpa-food/shared";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { createApiClient, resolveApiConfig } from "../src/api";
import type { ApiClient } from "../src/api";
import { SettingsForm } from "../src/settings-form";
import {
  createReadySettingsState,
  settingsEmptyState,
  settingsLoadingState,
  toSettingsErrorState,
} from "../src/settings";
import type { SettingsViewState } from "../src/settings";
import { colors } from "../src/theme";

const publicApiBaseUrl = process.env.EXPO_PUBLIC_API_BASE_URL;

export default function SettingsRoute(): React.ReactElement {
  const scrollViewRef = useRef<ScrollView>(null);
  const configuration = useMemo(
    () => resolveApiConfig(publicApiBaseUrl),
    [],
  );
  const client = useMemo<ApiClient | null>(
    () =>
      configuration.kind === "ready"
        ? createApiClient(configuration.config)
        : null,
    [configuration],
  );
  const [state, setState] =
    useState<SettingsViewState>(settingsLoadingState);

  const loadSettings = useCallback((): void => {
    if (client === null) {
      setState(toSettingsErrorState(configuration));
      return;
    }

    setState(settingsLoadingState);
    void client
      .getHousehold()
      .then((household) => setState(createReadySettingsState(household)))
      .catch((error: unknown) => {
        if (error instanceof HTTPError && error.response.status === 404) {
          setState(settingsEmptyState);
          return;
        }
        setState(toSettingsErrorState(error));
      });
  }, [client, configuration]);

  useEffect(() => {
    loadSettings();
  }, [loadSettings]);

  useEffect(() => {
    if (state.kind !== "ready") {
      scrollViewRef.current?.scrollTo({ animated: false, y: 0 });
    }
  }, [state.kind]);

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar style="dark" />
      <ScrollView
        contentContainerStyle={styles.scrollContent}
        ref={scrollViewRef}
      >
        <View style={styles.page}>
          <View style={styles.header}>
            <Text style={styles.eyebrow}>엄마 푸드</Text>
            <Text accessibilityRole="header" style={styles.heading}>
              가족 식단 설정
            </Text>
            <Text style={styles.description}>
              가족 예산과 식사 취향을 한곳에서 관리해요.
            </Text>
          </View>
          <SettingsContent
            client={client}
            onRetry={loadSettings}
            onSaved={(household) =>
              setState(createReadySettingsState(household))
            }
            state={state}
          />
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

type SettingsContentProps = {
  readonly client: ApiClient | null;
  readonly onRetry: () => void;
  readonly onSaved: (household: HouseholdResponse) => void;
  readonly state: SettingsViewState;
};

function SettingsContent({
  client,
  onRetry,
  onSaved,
  state,
}: SettingsContentProps): React.ReactElement {
  switch (state.kind) {
    case "loading":
    case "empty":
      return (
        <View accessibilityLiveRegion="polite" style={styles.stateCard}>
          <Text style={styles.stateTitle}>{state.message}</Text>
        </View>
      );
    case "error":
      return (
        <View accessibilityLiveRegion="polite" style={styles.stateCard}>
          <Text style={styles.errorTitle}>{state.message}</Text>
          <Pressable
            accessibilityRole="button"
            onPress={onRetry}
            style={({ pressed }) => [
              styles.retryButton,
              pressed ? styles.pressed : undefined,
            ]}
          >
            <Text style={styles.retryText}>다시 시도</Text>
          </Pressable>
        </View>
      );
    case "ready":
      if (client === null) {
        return (
          <View style={styles.stateCard}>
            <Text style={styles.errorTitle}>API 연결 설정을 확인해 주세요.</Text>
          </View>
        );
      }
      return (
        <SettingsForm
          budgetLabel={state.budgetLabel}
          client={client}
          household={state.household}
          onSaved={onSaved}
        />
      );
  }
}

const styles = StyleSheet.create({
  description: {
    color: colors.textSecondary,
    fontSize: 16,
    lineHeight: 24,
  },
  errorTitle: {
    color: colors.statusError,
    fontSize: 16,
    fontWeight: "600",
    lineHeight: 24,
  },
  eyebrow: {
    color: colors.accentPrimary,
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 20,
  },
  header: { gap: 12 },
  heading: {
    color: colors.textPrimary,
    fontSize: 32,
    fontWeight: "700",
    letterSpacing: -0.6,
    lineHeight: 40,
  },
  page: {
    alignSelf: "center",
    gap: 32,
    maxWidth: 640,
    width: "100%",
  },
  pressed: { opacity: 0.8 },
  retryButton: {
    alignItems: "center",
    alignSelf: "flex-start",
    backgroundColor: colors.accentPrimary,
    borderRadius: 24,
    justifyContent: "center",
    minHeight: 44,
    paddingHorizontal: 16,
  },
  retryText: {
    color: colors.surfaceElevated,
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 20,
  },
  safeArea: { backgroundColor: colors.surfacePrimary, flex: 1 },
  scrollContent: {
    flexGrow: 1,
    padding: 24,
  },
  stateCard: {
    backgroundColor: colors.surfaceElevated,
    borderColor: colors.borderDefault,
    borderRadius: 24,
    borderWidth: 1,
    gap: 16,
    padding: 24,
  },
  stateTitle: {
    color: colors.textPrimary,
    fontSize: 16,
    fontWeight: "600",
    lineHeight: 24,
  },
});
