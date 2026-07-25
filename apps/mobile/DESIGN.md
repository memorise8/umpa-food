# Umpa Food Mobile Design System

## 0. Research Log

- Embedded refs: shortlisted Expo, Notion, and Revolut → picked `taste-skill.md` + Expo because this cross-platform shell needs calm, legible status communication and a mobile-safe component grammar.
- Lazyweb: skipped — this task is a single offline-ready shell rather than a finished product surface; no external product layout is copied.
- Imagen drafts: skipped — no bitmap asset is needed for a functional app shell.

## 1. Atmosphere & Identity

A quiet family kitchen dashboard: cool paper surfaces, strong Korean text hierarchy, and a single blue connection signal. The memorable moment is the connection card changing from a neutral check to a clear, recoverable offline state.

## 2. Color

| Role | Token | Value | Usage |
| --- | --- | --- | --- |
| Surface/primary | surfacePrimary | #F0F0F3 | Page background |
| Surface/elevated | surfaceElevated | #FFFFFF | Status card |
| Text/primary | textPrimary | #1C2024 | Headlines |
| Text/secondary | textSecondary | #60646C | Explanatory text |
| Accent/primary | accentPrimary | #0D74CE | Retry and online state |
| Status/error | statusError | #B42318 | Offline state |
| Border/default | borderDefault | #E0E1E6 | Card separation |

Only these named tokens may be used in the shell.

## 3. Typography

- Primary: `system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`.
- Display: 32px / 700 / 40px for the shell heading.
- Body: 16px / 400 / 24px for status detail.
- Label: 14px / 600 / 20px for status and actions.

## 4. Spacing & Layout

The 4px base is used through 8px, 12px, 16px, 24px, 32px, and 48px steps. The single-column shell has a 24px mobile gutter and a 640px readable Web maximum width.

## 5. Components

### Connection card

- **Structure**: status label, title, detail, optional retry button.
- **Variants**: checking, online, offline, server error, configuration error.
- **Spacing**: 24px card padding; 12px internal stack gap.
- **States**: checking disables action; offline exposes retry; online has no action; all states remain readable at narrow widths.
- **Accessibility**: native `Pressable` button, text labels, visible high-contrast action.
- **Motion**: no decorative motion; state change is communicated by copy and color.
- **Layout**: stack owned by the document scroll container.

### Settings cards and fields

- **Structure**: one summary card followed by grouped family/budget, preference, and cooking-time cards.
- **Variants**: loading, empty, offline error with retry, ready, saving, saved, and validation error.
- **Fields**: 48px minimum text inputs and native switch; labels remain visible above values.
- **Actions**: 48px primary save button; pressed feedback uses opacity only.
- **Accessibility**: explicit Korean labels, polite live-region feedback, 44px minimum retry target, and no color-only status.
- **Layout**: one document `ScrollView` owns vertical scrolling; a 640px content limiter reflows to one column at 375px.

## 6. Motion & Interaction

Retry is a native press interaction only. There are no non-essential animations, so reduced-motion users receive the same information without a transition.
Settings save and retry use native press feedback only; saving state changes the button copy and completion state is announced.

## 7. Depth & Surface

Tonal-shift with one thin `borderDefault` divider: the cool page surface recedes behind a white card. No shadows are used.

## 8. Accessibility Constraints & Accepted Debt

- **Constraints**: WCAG 2.2 AA contrast target; 16px body text; a native keyboard-reachable retry control; status copy does not rely on color alone.
- **Inclusive persona**: a busy caregiver using one hand must be able to update the budget without remembering prior values; persisted KRW appears before the form and all recovery copy names the next action.
- **Accepted debt**: Android emulator visual verification is deferred to the later Android MVP gate; this scoped shell validates the Android Expo configuration only.
