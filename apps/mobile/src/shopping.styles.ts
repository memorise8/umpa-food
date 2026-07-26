import { StyleSheet } from "react-native";

import { colors, radii, sizes, spacing, typography } from "./theme";

export const shoppingStyles = StyleSheet.create({
  actualPriceRow: {
    alignItems: "flex-end",
    flexDirection: "row",
    flexWrap: "wrap",
    gap: spacing.sm,
  },
  check: {
    alignItems: "center",
    borderColor: colors.borderDefault,
    borderRadius: radii.field,
    borderWidth: sizes.stroke,
    flexDirection: "row",
    gap: spacing.sm,
    minHeight: sizes.action,
    paddingHorizontal: spacing.md,
  },
  checkMark: {
    alignItems: "center",
    borderColor: colors.accentPrimary,
    borderRadius: radii.field,
    borderWidth: sizes.tabStroke,
    height: spacing.lg,
    justifyContent: "center",
    width: spacing.lg,
  },
  checkMarkActive: { backgroundColor: colors.accentPrimary },
  checkMarkText: { color: colors.surfaceElevated, ...typography.label },
  category: { gap: spacing.md },
  divider: {
    backgroundColor: colors.borderDefault,
    height: sizes.stroke,
  },
  estimate: {
    color: colors.accentPrimary,
    ...typography.itemTitle,
  },
  inputGrow: { flexBasis: sizes.fieldMinWidth, flexGrow: 1 },
  itemChecked: { borderColor: colors.accentPrimary },
  keywordPill: {
    alignSelf: "flex-start",
    backgroundColor: colors.surfacePrimary,
    borderRadius: radii.pill,
    paddingHorizontal: spacing.sm,
    paddingVertical: spacing.xs,
  },
  summaryRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: spacing.md,
    justifyContent: "space-between",
  },
  summaryValue: { color: colors.textPrimary, ...typography.itemTitle },
});
