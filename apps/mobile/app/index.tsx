import { StatusBar } from "expo-status-bar";
import { Link } from "expo-router";
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Pressable,
  StyleSheet,
  Text,
  View,
} from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import {
  checkingConnectionState,
  createApiClient,
  resolveApiConfig,
} from "../src/api";
import type { ApiConnectionState } from "../src/api";
import { formatKrw } from "../src/formatters";
import { colors } from "../src/theme";

const publicApiBaseUrl = process.env.EXPO_PUBLIC_API_BASE_URL;

const getStatusColor = (state: ApiConnectionState): string => {
  switch (state.kind) {
    case "checking":
    case "online":
      return colors.accentPrimary;
    case "configuration":
    case "offline":
    case "server":
      return colors.statusError;
  }
};

export default function IndexRoute(): React.ReactElement {
  const configuration = useMemo(
    () => resolveApiConfig(publicApiBaseUrl),
    [],
  );
  const [connectionState, setConnectionState] = useState<ApiConnectionState>(
    configuration.kind === "ready" ? checkingConnectionState : configuration,
  );
  const [isRetryPressed, setRetryPressed] = useState(false);

  const checkConnection = useCallback((): void => {
    if (configuration.kind !== "ready") {
      setConnectionState(configuration);
      return;
    }

    setConnectionState(checkingConnectionState);
    const client = createApiClient(configuration.config);
    void client.checkHealth().then(setConnectionState);
  }, [configuration]);

  useEffect(() => {
    checkConnection();
  }, [checkConnection]);

  const canRetry = connectionState.kind !== "checking" && connectionState.kind !== "online";

  return (
    <SafeAreaView style={styles.safeArea}>
      <StatusBar style="dark" />
      <View style={styles.page}>
        <View style={styles.introduction}>
          <Text style={styles.eyebrow}>엄마 푸드</Text>
          <Text accessibilityRole="header" style={styles.heading}>
            이번 주 식단을{`\n`}함께 준비해요
          </Text>
          <Text style={styles.description}>
            가족 식단과 장보기 목록을{"\n"}한곳에서 차분하게 관리해요.
          </Text>
        </View>

        <View accessibilityLiveRegion="polite" style={styles.statusCard}>
          <Text style={[styles.statusLabel, { color: getStatusColor(connectionState) }]}>
            {connectionState.kind === "online" ? "연결됨" : "연결 상태"}
          </Text>
          <Text style={styles.statusTitle}>{connectionState.title}</Text>
          <Text style={styles.statusDetail}>{connectionState.detail}</Text>
          {canRetry ? (
            <Pressable
              accessibilityLabel="서버 연결 다시 시도"
              onPress={checkConnection}
              onPressIn={() => setRetryPressed(true)}
              onPressOut={() => setRetryPressed(false)}
              style={[
                styles.retryButton,
                isRetryPressed ? styles.retryButtonPressed : undefined,
              ]}
            >
              <Text style={styles.retryButtonText}>다시 시도</Text>
            </Pressable>
          ) : null}
        </View>

        <Text style={styles.estimate}>이번 주 예상 식비 예시 {formatKrw(12345)}</Text>
        <Link href="/settings" asChild>
          <Pressable style={styles.settingsLink}>
            <Text style={styles.settingsLinkText}>가족 식단 설정 열기</Text>
          </Pressable>
        </Link>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  description: {
    color: colors.textSecondary,
    fontSize: 16,
    lineHeight: 24,
  },
  estimate: {
    color: colors.textSecondary,
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 20,
  },
  eyebrow: {
    color: colors.accentPrimary,
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 20,
  },
  heading: {
    color: colors.textPrimary,
    fontSize: 32,
    fontWeight: "700",
    letterSpacing: -0.6,
    lineHeight: 40,
  },
  introduction: {
    gap: 12,
  },
  page: {
    alignSelf: "center",
    flex: 1,
    gap: 48,
    maxWidth: 640,
    padding: 24,
    width: "100%",
  },
  retryButton: {
    alignItems: "center",
    alignSelf: "flex-start",
    backgroundColor: colors.accentPrimary,
    borderRadius: 24,
    minHeight: 44,
    justifyContent: "center",
    paddingHorizontal: 16,
  },
  retryButtonPressed: {
    opacity: 0.8,
  },
  retryButtonText: {
    color: colors.surfaceElevated,
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 20,
  },
  safeArea: {
    backgroundColor: colors.surfacePrimary,
    flex: 1,
  },
  settingsLink: {
    alignItems: "center",
    alignSelf: "flex-start",
    borderColor: colors.accentPrimary,
    borderRadius: 24,
    borderWidth: 1,
    justifyContent: "center",
    minHeight: 44,
    paddingHorizontal: 16,
  },
  settingsLinkText: {
    color: colors.accentPrimary,
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 20,
  },
  statusCard: {
    backgroundColor: colors.surfaceElevated,
    borderColor: colors.borderDefault,
    borderRadius: 24,
    borderWidth: 1,
    gap: 12,
    padding: 24,
  },
  statusDetail: {
    color: colors.textSecondary,
    fontSize: 16,
    lineHeight: 24,
  },
  statusLabel: {
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 20,
  },
  statusTitle: {
    color: colors.textPrimary,
    fontSize: 16,
    fontWeight: "600",
    lineHeight: 24,
  },
});
