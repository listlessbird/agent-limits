import { TaggedError } from "better-result";

export class CommandFailed extends TaggedError("CommandFailed")<{
  readonly command: string;
  readonly message: string;
  readonly cause?: unknown;
}> {}

export class StatusOutputMalformed extends TaggedError("StatusOutputMalformed")<{
  readonly message: string;
  readonly cause?: unknown;
}> {}

export type StatusError = CommandFailed | StatusOutputMalformed;
