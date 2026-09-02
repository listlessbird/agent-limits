# AI Limits Cinnamon Applet

AI Limits shows Codex and Claude usage limits in the Cinnamon panel. The applet
ships its status helper inside the finished package, so it has no separate
runtime install step.

![AI Limits panel applet](assets/ai-limits-panel.png)

## Build

Install dependencies and produce the Cinnamon package:

```bash
pnpm install
pnpm build
```

The generated package is written to `files/ai-limits@local/`.

## Install locally

Install the applet for the current user:

```bash
pnpm install:local
```

This copies the finished package to
`~/.local/share/cinnamon/applets/ai-limits@local/` and asks Cinnamon to reload
it. Add "AI Limits" to a panel through Cinnamon's Applets settings.

## Development install

Install an isolated development copy:

```bash
pnpm dev:install
```

This uses the `devtest-ai-limits@local` UUID, so it does not overwrite the
normal installation. The development metadata changes only in the installed
copy.

To rebuild on source changes without installing:

```bash
pnpm dev
```

Normal `pnpm build` and `pnpm dev` write only to `files/`. Only the explicit
install commands write to the user's Cinnamon applet directory.

## Provider login

- Codex reads `~/.codex/auth.json`, created by `codex login`.
- Claude reads `~/.claude/.credentials.json`, created by `claude login`.

One provider can fail without hiding the other. The applet shows the provider
error in its menu.

### Multiple Codex accounts

Each Codex account needs its own `CODEX_HOME`:

```bash
mkdir -p ~/.codex_personal
CODEX_HOME=~/.codex_personal codex login
```

Select **Open account config** at the bottom of the applet menu. AI Limits
creates `~/.config/ai-limits/config.jsonc` with instructions and opens it in
your default editor. You can also create it yourself:

```bash
mkdir -p ~/.config/ai-limits
```

```jsonc
{
  "codex": [
    { "id": "work", "name": "Codex Work", "home": "~/.codex" },
    {
      "id": "personal",
      "name": "Codex Personal",
      "home": "~/.codex_personal",
    },
  ],
}
```

JSONC comments and trailing commas are supported. Existing `config.json` files
continue to work. Without either file, AI Limits keeps using `CODEX_HOME` or
`~/.codex` as before.

The popup shows a redacted account email, such as `us**..*@gmail.com`, when the
Codex ID token contains one. The unredacted address never leaves the helper.

## Checks

```bash
pnpm test
pnpm check
```

The test command runs the TypeScript protocol tests and the Python provider
tests.
