import { z } from "zod";

export const apiErrorCodeSchema = z.string().min(1);

export const apiErrorSchema = z.object({
  error: z.object({
    code: apiErrorCodeSchema,
    details: z.unknown().optional(),
    message: z.string().min(1),
  }),
});

export const healthResponseSchema = z.object({
  service: z.literal("umpa-food-api"),
  status: z.literal("ok"),
  version: z.string().min(1),
});

export type ApiError = z.infer<typeof apiErrorSchema>;
export type HealthResponse = z.infer<typeof healthResponseSchema>;
