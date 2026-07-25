import { StyleSheet } from "react-native";

import { colors } from "./theme";

export const settingsFormStyles = StyleSheet.create({
  budget: {
    color: colors.textPrimary,
    fontSize: 32,
    fontWeight: "700",
    lineHeight: 40,
  },
  eyebrow: {
    color: colors.accentPrimary,
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 20,
  },
  feedback: {
    color: colors.textSecondary,
    fontSize: 14,
    lineHeight: 20,
    minHeight: 20,
  },
  field: { gap: 8 },
  formCard: {
    backgroundColor: colors.surfaceElevated,
    borderColor: colors.borderDefault,
    borderRadius: 24,
    borderWidth: 1,
    gap: 16,
    padding: 24,
  },
  helper: {
    color: colors.textSecondary,
    fontSize: 14,
    lineHeight: 20,
  },
  input: {
    backgroundColor: colors.surfacePrimary,
    borderColor: colors.borderDefault,
    borderRadius: 12,
    borderWidth: 1,
    color: colors.textPrimary,
    fontSize: 16,
    minHeight: 48,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  label: {
    color: colors.textPrimary,
    fontSize: 14,
    fontWeight: "600",
    lineHeight: 20,
  },
  pressed: { opacity: 0.8 },
  saveButton: {
    alignItems: "center",
    backgroundColor: colors.accentPrimary,
    borderRadius: 24,
    justifyContent: "center",
    minHeight: 48,
    paddingHorizontal: 16,
  },
  saveButtonText: {
    color: colors.surfaceElevated,
    fontSize: 16,
    fontWeight: "600",
    lineHeight: 24,
  },
  sectionTitle: {
    color: colors.textPrimary,
    fontSize: 16,
    fontWeight: "700",
    lineHeight: 24,
  },
  stack: { gap: 16 },
  summaryCard: {
    backgroundColor: colors.surfaceElevated,
    borderColor: colors.borderDefault,
    borderRadius: 24,
    borderWidth: 1,
    gap: 8,
    padding: 24,
  },
  switchCopy: { flex: 1, gap: 4 },
  switchRow: {
    alignItems: "center",
    flexDirection: "row",
    gap: 16,
    justifyContent: "space-between",
  },
});
