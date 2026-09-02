# Architecture

AI Limits is one Cinnamon applet package with two runtime layers.

- TypeScript owns the Cinnamon lifecycle, Gio subprocess boundary, JSON
  parsing, and UI.
- Python owns provider credentials, token refresh, HTTP requests, and response
  normalization.

Vite compiles `src/applet.ts` and copies `packaging/` into
`files/ai-limits@local/`. The Cinnamon package plugin then adds `runtime/` to
that directory. The applet starts
`<metadata.path>/runtime/bin/ai-limits status all`, so normal and development
UUIDs use their own packaged helper.

## Failure handling

The subprocess and JSON boundaries return Better Result values. Gio failures
become `CommandFailed`; invalid JSON or a response outside the Zod schema
becomes `StatusOutputMalformed`. The applet matches that union at the UI
boundary.

The helper intentionally returns provider failures as data. A failed Claude
request does not prevent Codex usage from rendering, and vice versa.

## Provider instances

The provider registry returns one or more status records for each provider
kind. Codex account configuration lives in
`~/.config/ai-limits/config.jsonc`; each configured home supplies one isolated
`auth.json`. The status protocol identifies records by `instance_id`, while
`provider` still selects the shared icon and limit parser.

Codex email claims are redacted inside the Python provider before status data
crosses the subprocess boundary. TypeScript receives only the redacted value.

## Install modes

`pnpm build` and `pnpm dev` only write to `files/`. `pnpm install:local` copies
the finished package to `ai-limits@local`. `pnpm dev:install` copies it to
`devtest-ai-limits@local` and rewrites the installed metadata without changing
the build output.
