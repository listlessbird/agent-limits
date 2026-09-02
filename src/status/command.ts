import { Result, type Result as ResultType } from "better-result";

import { CommandFailed } from "./errors.ts";

interface CommandOutput {
  readonly successful: boolean;
  readonly stdout: string;
  readonly stderr: string;
}

/** Execute the packaged status helper and translate Gio failures into a typed error. */
export function runStatusCommand(executable: string): Promise<ResultType<string, CommandFailed>> {
  const argv = [executable, "status", "all"];
  return runHelperCommand(argv, "status");
}

/** Create the account config when needed and open it in the default editor. */
export function openConfigFile(executable: string): Promise<ResultType<void, CommandFailed>> {
  const argv = [executable, "config", "ensure"];
  return Result.gen(async function* () {
    const stdout = yield* Result.await(runHelperCommand(argv, "config"));
    const path = stdout.trim();
    if (!path) {
      return Result.err(commandFailed(argv, "Config helper returned an empty path"));
    }

    const Gio = imports.gi.Gio;
    return Result.try({
      try: () => {
        Gio.AppInfo.launch_default_for_uri(Gio.File.new_for_path(path).get_uri(), null);
      },
      catch: (cause) => commandFailed(argv, "Unable to open the account config", cause),
    });
  });
}

function runHelperCommand(
  argv: string[],
  label: string,
): Promise<ResultType<string, CommandFailed>> {
  const Gio = imports.gi.Gio;
  const processResult = Result.try({
    try: () =>
      Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE),
    catch: (cause) => commandFailed(argv, `Unable to start the ${label} helper`, cause),
  });

  if (processResult.isErr()) return Promise.resolve(processResult);

  return Result.tryPromise({
    try: () => communicate(processResult.value),
    catch: (cause) => commandFailed(argv, `Unable to read the ${label} helper`, cause),
  }).then((communicationResult) =>
    communicationResult.match({
      ok: (output) =>
        output.successful
          ? Result.ok(output.stdout)
          : Result.err(commandFailed(argv, output.stderr.trim() || `${label} helper failed`)),
      err: (error) => Result.err(error),
    }),
  );
}

function commandFailed(argv: readonly string[], message: string, cause?: unknown): CommandFailed {
  const command = argv.join(" ");
  if (cause === undefined) return new CommandFailed({ command, message });
  return new CommandFailed({ command, message, cause });
}

function communicate(process: CinnamonGio.Subprocess): Promise<CommandOutput> {
  return new Promise((resolve, reject) => {
    process.communicate_utf8_async(null, null, (source, result) => {
      try {
        const [success, stdout, stderr] = source.communicate_utf8_finish(result);
        resolve({ successful: success && source.get_successful(), stdout, stderr });
      } catch (error) {
        reject(error);
      }
    });
  });
}
