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
- Item title: 18px / 700 / 24px for ingredient and household names.
- Section title: 22px / 700 / 30px for pantry and generation sections.

## 4. Spacing & Layout

The 4px base is used through 8px, 12px, 16px, 24px, 32px, and 48px steps. The single-column shell has a 24px mobile gutter and a 640px readable Web maximum width.
Cards use a 24px radius and padding; pill actions use a 24px radius, fields use a 14px radius, and action/choice minimum heights are 48px/44px.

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

### Demo workspace navigation

- **Structure**: compact household identity, two-tab pantry/conditions navigation, and a secondary settings link.
- **States**: demo invitation, loading, ready, offline retry, and server recovery.
- **Actions**: 48px primary demo action and 44px tab targets; selected state uses `accentPrimary` plus explicit label weight.
- **Layout**: one document `ScrollView` owns scrolling; the readable Web maximum remains 640px.

### Pantry item and editor

- **Structure**: ingredient name, quantity/unit, storage and dates, followed by edit/delete actions.
- **States**: empty, list, add, edit, saving, validation error, request error, and delete confirmation/cancel.
- **Fields**: 48px labeled inputs; storage uses three explicit choice controls rather than a hidden picker.
- **Accessibility**: quantity error is visible Korean text and announced politely; destructive actions always open an inline confirmation before the API request.

### Planning-period generation panel

- **Structure**: one-week/four-week choice, Monday week start, household constraint summary, confirmation panel, loading state, and generated cost summary.
- **States**: ready, confirmation, generating, generated calendar, empty response, offline error, and server error.
- **Safety**: generation requires confirmation and the action is disabled while a request is active, preventing duplicate submission.
- **Scope**: four-week plans expose one seven-day page at a time; shopping and purchase behavior is unchanged.

### Meal calendar and recipe detail

- **Structure**: one cost/cooking summary followed by seven date cards; four-week plans add previous/next controls and a visible week position. Every date card exposes breakfast, lunch, and dinner as selectable 48px rows. Recipe detail appears inline below the calendar to preserve one document scroll owner.
- **States**: 21-slot visible page, four-week pages 1–4, detail loading, detail ready, locked, replacement confirmation/cancel, optimizing, optimized, and retryable optimization failure.
- **Summary**: total cooking minutes are derived from the visible recipe catalog; estimated cost, weekly budget, and signed budget variance remain grouped as one status region.
- **Safety**: lock and optimize actions are disabled while a request is active. A failed or infeasible optimization keeps the last visible plan intact and exposes a Korean retry action.
- **Accessibility**: every slot label names weekday, meal time, and recipe; selected/locked/busy states are programmatic; status and error regions announce politely; focus stays on the same document after inline state changes.

### Natural-language meal change

- **Structure**: one labeled multiline request field, a single submit action, server guidance, and a compact before/after cost and named-meal diff.
- **States**: empty guidance, submitting, applied diff, safe no-op, stale/offline failure, and malformed request recovery.
- **Safety**: the action is disabled while active, no AI key is collected on device, and any failure keeps the visible plan unchanged.
- **Accessibility**: the field and action have explicit Korean labels; busy and disabled states are programmatic; guidance and errors announce politely.

### Shopping category, item, and purchase editor

- **Structure**: one estimate/budget summary precedes category groups; each ingredient card names pantry use, required amount, shortage, package rounding, purchase amount, excluded keywords, and estimate before its check control and actual-price editor.
- **States**: create, loading, ready, checked readback, invalid actual price, purchase saving, purchased, price-history readback, pantry expiry risk, and retryable offline/server error.
- **Summary**: the immutable server estimate remains visible beside a clearly labeled actual-price forecast and signed weekly-budget delta.
- **History**: after an actual purchase, the same document shows recent Korean price records and deterministic expired/three-day pantry waste signals without retailer or live-price calls.
- **Safety**: shopping-list and purchase idempotency keys are stable per plan/item; request refs block rapid duplicate presses; invalid or negative KRW never reaches the API.
- **Scope**: no cart, order, retailer, or payment actions appear.
- **Accessibility**: category headings are real headers; check controls expose checked/busy/disabled state; actual-price fields use numeric input mode and visible Korean validation; live regions announce persistence and purchase outcomes.

## 6. Motion & Interaction

Retry is a native press interaction only. There are no non-essential animations, so reduced-motion users receive the same information without a transition.
Settings save and retry use native press feedback only; saving state changes the button copy and completion state is announced.
Pantry saves, delete confirmation, period choice, calendar navigation, and generation use the same opacity-only press feedback and live-region state announcements.
Shopping check-off and purchase submission use opacity-only press feedback; successful readback and reconciled forecast changes are announced without moving focus.

## 7. Depth & Surface

Tonal-shift with one thin `borderDefault` divider: the cool page surface recedes behind a white card. No shadows are used.

## 8. Accessibility Constraints & Accepted Debt

- **Constraints**: WCAG 2.2 AA contrast target; 16px body text; a native keyboard-reachable retry control; status copy does not rely on color alone.
- **Inclusive persona**: a busy caregiver using one hand must be able to update the budget without remembering prior values; persisted KRW appears before the form and all recovery copy names the next action.
- **Pantry constraint**: a caregiver can recover from a malformed quantity without losing other draft fields, and an offline response always preserves the retry path.
- **Shopping constraint**: a caregiver can see the original estimate while entering one actual price, and an invalid value never clears the draft or triggers a request.
- **Accepted debt**: Android emulator visual verification is deferred to the later Android MVP gate; this scoped shell validates the Android Expo configuration only.
