import { z } from "zod";

export const limitWindowSchema = z.object({
  id: z.enum(["five_hour", "weekly"]),
  label: z.string(),
  used_percent: z.number().int().nullable(),
  reset_at: z.number().int().nullable(),
  reset_at_iso: z.string().nullable(),
});

const redactedEmailSchema = z.string().regex(/^[^@\s]{1,2}\*\*\.\.\*@[^@\s]+$/);

const providerFields = {
  provider: z.enum(["codex", "claude"]),
  instance_id: z.string().min(1),
  name: z.string(),
  email: redactedEmailSchema.nullable(),
  windows: z.array(limitWindowSchema),
};

export const providerStatusSchema = z.discriminatedUnion("ok", [
  z.object({ ...providerFields, ok: z.literal(true), error: z.null() }),
  z.object({ ...providerFields, ok: z.literal(false), error: z.string() }),
]);

export const statusPayloadSchema = z.object({
  updated_at: z.string(),
  providers: z.array(providerStatusSchema).min(1),
});

export type LimitWindow = z.infer<typeof limitWindowSchema>;
export type ProviderStatus = z.infer<typeof providerStatusSchema>;
export type StatusPayload = z.infer<typeof statusPayloadSchema>;
