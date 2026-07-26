import { useMemo } from "react";
import { Pressable, Text, View } from "react-native";
import { SafeAreaView } from "react-native-safe-area-context";

import { createApiClient, resolveApiConfig } from "../src/api";
import { FamilyFoodApp } from "../src/family-food-app";
import { workspaceStyles as styles } from "../src/workspace.styles";

const publicApiBaseUrl = process.env.EXPO_PUBLIC_API_BASE_URL;

export default function IndexRoute(): React.ReactElement {
  const configuration = useMemo(
    () => resolveApiConfig(publicApiBaseUrl),
    [],
  );

  if (configuration.kind === "configuration") {
    return (
      <SafeAreaView style={styles.safeArea}>
        <View style={styles.scrollContent}>
          <View accessibilityLiveRegion="polite" style={styles.card}>
            <Text style={styles.error}>{configuration.title}</Text>
            <Text style={styles.description}>{configuration.detail}</Text>
            <Pressable
              accessibilityRole="button"
              onPress={(): void => undefined}
              style={styles.button}
            >
              <Text style={styles.buttonText}>다시 시도</Text>
            </Pressable>
          </View>
        </View>
      </SafeAreaView>
    );
  }

  return <FamilyFoodApp client={createApiClient(configuration.config)} />;
}
