from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

CONFIG_TEMPLATE = """{
  // Add one entry for each Codex account. Every home needs its own auth.json.
  "codex": [
    {
      "id": "default",
      "name": "Codex",
      "home": "~/.codex"
    },

    // To add another account:
    // 1. Run: mkdir -p ~/.codex_personal
    // 2. Run: CODEX_HOME=~/.codex_personal codex login
    // 3. Copy and uncomment this entry:
    // {
    //   "id": "personal",
    //   "name": "Codex Personal",
    //   "home": "~/.codex_personal"
    // },
  ]
}
"""


@dataclass(frozen=True)
class CodexAccount:
    instance_id: str
    name: str
    home: Path


def config_path() -> Path:
    override = os.environ.get("AI_LIMITS_CONFIG")
    if override:
        return Path(override).expanduser()
    config_home = os.environ.get("XDG_CONFIG_HOME")
    base = Path(config_home).expanduser() if config_home else Path.home() / ".config"
    directory = base / "ai-limits"
    jsonc_path = directory / "config.jsonc"
    legacy_path = directory / "config.json"
    return legacy_path if legacy_path.exists() and not jsonc_path.exists() else jsonc_path


def ensure_config(path: Path | None = None) -> Path:
    target = path or config_path()
    if target.exists():
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(CONFIG_TEMPLATE, encoding="utf-8")
    return target


def default_codex_account() -> CodexAccount:
    codex_home = os.environ.get("CODEX_HOME")
    home = Path(codex_home).expanduser() if codex_home else Path.home() / ".codex"
    return CodexAccount(instance_id="codex", name="Codex", home=home)


def _required_string(raw: dict[str, object], field: str, index: int) -> str:
    value = raw.get(field)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"codex[{index}].{field} must be a non-empty string")
    return value.strip()


def _strip_jsonc_comments(source: str) -> str:
    output: list[str] = []
    index = 0
    in_string = False
    escaped = False
    while index < len(source):
        char = source[index]
        next_char = source[index + 1] if index + 1 < len(source) else ""
        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            output.append(char)
            index += 1
            continue
        if char == "/" and next_char == "/":
            output.extend("  ")
            index += 2
            while index < len(source) and source[index] not in "\r\n":
                output.append(" ")
                index += 1
            continue
        if char == "/" and next_char == "*":
            output.extend("  ")
            index += 2
            while index < len(source):
                if source[index] == "*" and index + 1 < len(source) and source[index + 1] == "/":
                    output.extend("  ")
                    index += 2
                    break
                output.append("\n" if source[index] == "\n" else " ")
                index += 1
            continue
        output.append(char)
        index += 1
    return "".join(output)


def _strip_trailing_commas(source: str) -> str:
    output: list[str] = []
    in_string = False
    escaped = False
    for index, char in enumerate(source):
        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
            output.append(char)
            continue
        if char == ",":
            remainder = source[index + 1 :].lstrip()
            if remainder.startswith(("]", "}")):
                continue
        output.append(char)
    return "".join(output)


def parse_jsonc(source: str) -> object:
    return json.loads(_strip_trailing_commas(_strip_jsonc_comments(source)))


def read_codex_accounts(path: Path | None = None) -> tuple[CodexAccount, ...]:
    source = path or config_path()
    if not source.exists():
        return (default_codex_account(),)

    data = parse_jsonc(source.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("config root must be an object")
    raw_accounts = data.get("codex")
    if not isinstance(raw_accounts, list) or not raw_accounts:
        raise ValueError("config.codex must be a non-empty array")

    accounts: list[CodexAccount] = []
    instance_ids: set[str] = set()
    homes: set[Path] = set()
    for index, raw in enumerate(raw_accounts):
        if not isinstance(raw, dict):
            raise TypeError(f"codex[{index}] must be an object")
        instance_id = _required_string(raw, "id", index)
        name = _required_string(raw, "name", index)
        home = Path(_required_string(raw, "home", index)).expanduser().resolve()
        if instance_id in instance_ids:
            raise ValueError(f"duplicate Codex account id: {instance_id}")
        if home in homes:
            raise ValueError(f"duplicate Codex home: {home}")
        instance_ids.add(instance_id)
        homes.add(home)
        accounts.append(CodexAccount(instance_id=instance_id, name=name, home=home))
    return tuple(accounts)
