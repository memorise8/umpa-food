import type { HouseholdResponse } from "@umpa-food/shared";

import { formatKrw } from "./formatters";

type LoadingSettingsState = {
      readonly kind: "loading";
      readonly message: "가족 설정을 불러오고 있어요.";
    };

type EmptySettingsState = {
      readonly kind: "empty";
      readonly message: "저장된 가족 설정이 없어요.";
    };

type ReadySettingsState = {
      readonly budgetLabel: string;
      readonly household: HouseholdResponse;
      readonly kind: "ready";
    };

type ErrorSettingsState = {
      readonly canRetry: true;
      readonly kind: "error";
      readonly message: "설정을 불러오지 못했어요.\n연결을 확인한 뒤 다시 시도해 주세요.";
    };

export type SettingsViewState =
  | LoadingSettingsState
  | EmptySettingsState
  | ReadySettingsState
  | ErrorSettingsState;

export const settingsLoadingState: LoadingSettingsState = {
  kind: "loading",
  message: "가족 설정을 불러오고 있어요.",
};

export const settingsEmptyState: EmptySettingsState = {
  kind: "empty",
  message: "저장된 가족 설정이 없어요.",
};

export const createReadySettingsState = (
  household: HouseholdResponse,
): ReadySettingsState => ({
  budgetLabel: formatKrw(household.monthly_budget_krw),
  household,
  kind: "ready",
});

export const toSettingsErrorState = (_error: unknown): ErrorSettingsState => ({
  canRetry: true,
  kind: "error",
  message: "설정을 불러오지 못했어요.\n연결을 확인한 뒤 다시 시도해 주세요.",
});
