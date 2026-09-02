import { Result, type Result as ResultType } from "better-result";

import { StatusOutputMalformed } from "./errors.ts";
import { statusPayloadSchema, type StatusPayload } from "./models.ts";

/** Parse the helper's untrusted JSON output into the applet's status model. */
export function parseStatusPayload(
  stdout: string,
): ResultType<StatusPayload, StatusOutputMalformed> {
  const parsingResult = Result.try({
    try: () => statusPayloadSchema.safeParse(JSON.parse(stdout)),
    catch: (cause) =>
      new StatusOutputMalformed({ message: "Status helper returned invalid JSON", cause }),
  });
  if (parsingResult.isErr()) return parsingResult;

  const parsed = parsingResult.value;
  if (!parsed.success) {
    return Result.err(
      new StatusOutputMalformed({
        message: "Status helper returned an unsupported response",
        cause: parsed.error,
      }),
    );
  }
  return Result.ok(parsed.data);
}
