export const colors = {
  accentPrimary: "#0D74CE",
  borderDefault: "#E0E1E6",
  statusError: "#B42318",
  surfaceElevated: "#FFFFFF",
  surfacePrimary: "#F0F0F3",
  textPrimary: "#1C2024",
  textSecondary: "#60646C",
} as const;

export const spacing = {
  xs: 8,
  sm: 12,
  md: 16,
  lg: 24,
  xl: 32,
  xxl: 48,
} as const;

export const typography = {
  action: { fontSize: 16, fontWeight: "700", lineHeight: 24 },
  body: { fontSize: 16, fontWeight: "400", lineHeight: 24 },
  display: {
    fontSize: 32,
    fontWeight: "700",
    letterSpacing: -0.6,
    lineHeight: 40,
  },
  itemTitle: { fontSize: 18, fontWeight: "700", lineHeight: 24 },
  label: { fontSize: 14, fontWeight: "600", lineHeight: 20 },
  sectionTitle: { fontSize: 22, fontWeight: "700", lineHeight: 30 },
} as const;

export const radii = {
  card: 24,
  field: 14,
  pill: 24,
} as const;

export const sizes = {
  action: 48,
  choice: 44,
  contentMaxWidth: 640,
  fieldMinWidth: 160,
  stroke: 1,
  tabStroke: 2,
} as const;

export const interaction = {
  disabledOpacity: 0.55,
  pressedOpacity: 0.8,
} as const;
