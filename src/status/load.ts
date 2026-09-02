import { Result } from "better-result";

import { runStatusCommand } from "./command.ts";
import type { StatusError } from "./errors.ts";
import type { StatusPayload } from "./models.ts";
import { parseStatusPayload } from "./parsing.ts";
import type { Result as ResultType } from "better-result";

/** Load and parse all provider limits from the helper packaged with the applet. */
export function loadStatus(executable: string): Promise<ResultType<StatusPayload, StatusError>> {
  return Result.gen(async function* () {
    const stdout = yield* Result.await(runStatusCommand(executable));
    return parseStatusPayload(stdout);
  });
}
