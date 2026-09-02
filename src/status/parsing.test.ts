import assert from "node:assert/strict";
import test from "node:test";

import { parseStatusPayload } from "./parsing.ts";

const validPayload = {
  updated_at: "2026-09-02T08:00:00Z",
  providers: [
    {
      provider: "codex",
      name: "Codex",
      ok: true,
      error: null,
      windows: [
        {
          id: "five_hour",
          label: "5h",
          used_percent: 41,
          reset_at: 1_770_202_799,
          reset_at_iso: "2026-02-04T10:59:59Z",
        },
      ],
    },
  ],
};

test("parses a valid status payload", () => {
  const result = parseStatusPayload(JSON.stringify(validPayload));

  assert.equal(result.status, "ok");
  if (result.status === "ok") assert.equal(result.value.providers[0]?.provider, "codex");
});

test("rejects invalid JSON", () => {
  const result = parseStatusPayload("not json");

  assert.equal(result.status, "error");
  if (result.status === "error") assert.equal(result.error._tag, "StatusOutputMalformed");
});

test("rejects values outside the status protocol", () => {
  const result = parseStatusPayload('{"updated_at":"now","providers":[]}');

  assert.equal(result.status, "error");
  if (result.status === "error") {
    assert.equal(result.error.message, "Status helper returned an unsupported response");
  }
});

test("accepts a provider failure alongside usable status data", () => {
  const result = parseStatusPayload(
    JSON.stringify({
      ...validPayload,
      providers: [
        ...validPayload.providers,
        {
          provider: "claude",
          name: "Claude",
          ok: false,
          error: "Claude credentials not found",
          windows: [],
        },
      ],
    }),
  );

  assert.equal(result.status, "ok");
  if (result.status === "ok") assert.equal(result.value.providers[1]?.ok, false);
});
