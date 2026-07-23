import { healthResponseSchema } from "@umpa-food/shared";
import ky, { HTTPError, TimeoutError } from "ky";
import type { KyInstance } from "ky";
import { z } from "zod";

const apiBaseUrlSchema = z
  .string()
  .url()
  .refine(
    (value) => {
      if (!URL.canParse(value)) {
        return false;
      }

      const protocol = new URL(value).protocol;
      return protocol === "http:" || protocol === "https:";
    },
    { message: "HTTP 또는 HTTPS 주소여야 합니다." },
  )
  .transform((value) => value.replace(/\/+$/, ""));

const defaultApiBaseUrl = "http://localhost:8000";

export type ApiConfiguration = {
  readonly baseUrl: string;
};

export type ApiConnectionState =
  | {
      readonly detail: "연결 상태를 확인하고 있어요.";
      readonly kind: "checking";
      readonly title: "서버 연결 확인 중";
    }
  | {
      readonly detail: string;
      readonly kind: "configuration";
      readonly title: "앱 연결 설정을 확인해 주세요";
    }
  | {
      readonly detail: "가족 식단 서버와 연결되었어요.";
      readonly kind: "online";
      readonly title: "식단 준비를 시작할 수 있어요";
    }
  | {
      readonly detail: "연결 상태를 확인한 뒤,\n다시 시도해 주세요.";
      readonly kind: "offline";
      readonly title: "서버에 연결할 수 없어요";
    }
  | {
      readonly detail: "서버 응답을 확인할 수 없어요. 잠시 후 다시 시도해 주세요.";
      readonly kind: "server";
      readonly title: "서버 응답에 문제가 있어요";
    };

export type ApiConfigResolution =
  | { readonly config: ApiConfiguration; readonly kind: "ready" }
  | Extract<ApiConnectionState, { readonly kind: "configuration" }>;

export const checkingConnectionState: ApiConnectionState = {
  detail: "연결 상태를 확인하고 있어요.",
  kind: "checking",
  title: "서버 연결 확인 중",
};

export const resolveApiConfig = (
  publicBaseUrl: string | undefined,
): ApiConfigResolution => {
  const result = apiBaseUrlSchema.safeParse(publicBaseUrl ?? defaultApiBaseUrl);

  if (result.success) {
    return { config: { baseUrl: result.data }, kind: "ready" };
  }

  return {
    detail: "EXPO_PUBLIC_API_BASE_URL에 올바른 서버 주소를 설정해 주세요.",
    kind: "configuration",
    title: "앱 연결 설정을 확인해 주세요",
  };
};

export const toApiConnectionState = (error: unknown): ApiConnectionState => {
  if (error instanceof HTTPError) {
    return {
      detail: "서버 응답을 확인할 수 없어요. 잠시 후 다시 시도해 주세요.",
      kind: "server",
      title: "서버 응답에 문제가 있어요",
    };
  }

  if (error instanceof TimeoutError || error instanceof TypeError) {
    return {
      detail: "연결 상태를 확인한 뒤,\n다시 시도해 주세요.",
      kind: "offline",
      title: "서버에 연결할 수 없어요",
    };
  }

  return {
      detail: "연결 상태를 확인한 뒤,\n다시 시도해 주세요.",
    kind: "offline",
    title: "서버에 연결할 수 없어요",
  };
};

export class ApiClient {
  public constructor(private readonly client: KyInstance) {}

  public checkHealth(): Promise<ApiConnectionState> {
    return this.client
      .get("health")
      .json<unknown>()
      .then((payload): ApiConnectionState => {
        const result = healthResponseSchema.safeParse(payload);

        if (!result.success) {
          return {
            detail: "서버 응답을 확인할 수 없어요. 잠시 후 다시 시도해 주세요.",
            kind: "server",
            title: "서버 응답에 문제가 있어요",
          };
        }

        return {
          detail: "가족 식단 서버와 연결되었어요.",
          kind: "online",
          title: "식단 준비를 시작할 수 있어요",
        };
      })
      .catch(toApiConnectionState);
  }
}

export const createApiClient = (configuration: ApiConfiguration): ApiClient =>
  new ApiClient(
    ky.create({
      prefixUrl: configuration.baseUrl,
      retry: 0,
      timeout: 5_000,
    }),
  );
