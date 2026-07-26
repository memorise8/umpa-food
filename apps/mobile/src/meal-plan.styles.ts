import { StyleSheet } from "react-native";

import { colors, radii, sizes, spacing, typography } from "./theme";

export const mealPlanStyles = StyleSheet.create({
  calendar: { gap: spacing.sm },
  dayCard: {
    backgroundColor: colors.surfaceElevated,
    borderColor: colors.borderDefault,
    borderRadius: radii.field,
    borderWidth: sizes.stroke,
    gap: spacing.xs,
    padding: spacing.md,
  },
  dayHeader: {
    alignItems: "baseline",
    flexDirection: "row",
    gap: spacing.xs,
  },
  detailSection: { gap: spacing.xs },
  divider: {
    backgroundColor: colors.borderDefault,
    height: sizes.stroke,
  },
  lockBadge: {
    color: colors.accentPrimary,
    ...typography.label,
  },
  mealCopy: { flex: 1, gap: 4 },
  mealRow: {
    alignItems: "center",
    borderColor: colors.borderDefault,
    borderRadius: radii.field,
    borderWidth: sizes.stroke,
    flexDirection: "row",
    gap: spacing.sm,
    minHeight: sizes.action,
    paddingHorizontal: spacing.md,
    paddingVertical: spacing.xs,
  },
  mealRowSelected: {
    borderColor: colors.accentPrimary,
    borderWidth: sizes.tabStroke,
  },
  mealSlot: {
    color: colors.textSecondary,
    minWidth: 36,
    ...typography.label,
  },
  mealTitle: {
    color: colors.textPrimary,
    ...typography.label,
  },
  nutritionGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: spacing.sm,
  },
  nutritionItem: {
    backgroundColor: colors.surfacePrimary,
    borderRadius: radii.field,
    minWidth: 112,
    padding: spacing.sm,
  },
  orderedRow: { flexDirection: "row", gap: spacing.xs },
  summaryGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: spacing.sm,
  },
  summaryItem: {
    backgroundColor: colors.surfacePrimary,
    borderRadius: radii.field,
    flexBasis: 136,
    flexGrow: 1,
    gap: 4,
    padding: spacing.md,
  },
});
