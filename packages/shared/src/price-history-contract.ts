import { z } from "zod";

const awareDateTimeSchema = z.iso.datetime({ offset: true });

export const priceSourceSchema = z.enum([
  "household_median",
  "demo_median",
  "seed",
]);

export const pantryWasteStatusSchema = z.enum(["expired", "expiring_soon"]);

export const purchaseCreateSchema = z.object({
  actual_price_krw: z.number().int().min(0),
  idempotency_key: z.string().trim().min(1).max(120),
  purchased_at: awareDateTimeSchema.refine(
    (value) => new Date(value).getTime() <= Date.now(),
    { message: "구매 시각은 미래일 수 없습니다." },
  ),
  quantity: z.number().positive(),
  shopping_list_item_id: z.string().min(1),
  unit: z.string().trim().min(1).max(20),
});

export const purchaseRecordResponseSchema = purchaseCreateSchema.extend({
  household_id: z.string().min(1),
  id: z.string().min(1),
  ingredient_id: z.string().min(1),
});

export const priceHistoryResponseSchema = z.object({
  as_of: awareDateTimeSchema,
  pantry_signals: z.array(
    z.object({
      expires_at: awareDateTimeSchema,
      ingredient_id: z.string().min(1),
      ingredient_name: z.string().min(1),
      item_id: z.string().min(1),
      quantity: z.number().positive(),
      status: pantryWasteStatusSchema,
      unit: z.string().min(1),
    }),
  ),
  purchases: z.array(
    z.object({
      actual_price_krw: z.number().int().min(0),
      id: z.string().min(1),
      ingredient_id: z.string().min(1),
      ingredient_name: z.string().min(1),
      purchased_at: awareDateTimeSchema,
      quantity: z.number().positive(),
      unit: z.string().min(1),
    }),
  ),
});

export type PantryWasteStatus = z.infer<typeof pantryWasteStatusSchema>;
export type PriceHistoryResponse = z.infer<typeof priceHistoryResponseSchema>;
export type PriceSource = z.infer<typeof priceSourceSchema>;
export type PurchaseCreate = z.infer<typeof purchaseCreateSchema>;
export type PurchaseRecordResponse = z.infer<
  typeof purchaseRecordResponseSchema
>;
