from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

from ai_limits.models import LimitWindow, ProviderStatus, provider_error
from ai_limits.timeutils import epoch_to_iso, now_utc, parse_iso8601, to_epoch_seconds

AUTH_REFRESH_INTERVAL_SECONDS = 8 * 24 * 60 * 60
DEFAULT_USAGE_URL = "https://chatgpt.com/backend-api/wham/usage"
REFRESH_URL = "https://auth.openai.com/oauth/token"
REFRESH_CLIENT_ID = "app_EMoamEEZ73f0CkXaXp7hrann"


def auth_path() -> Path:
    codex_home = os.environ.get("CODEX_HOME")
    if codex_home:
        return Path(codex_home) / "auth.json"
    return Path.home() / ".codex" / "auth.json"


def read_auth() -> tuple[dict[str, object], Path]:
    path = auth_path()
    if not path.exists():
        raise FileNotFoundError(f"auth.json not found at {path}")
    return json.loads(path.read_text(encoding="utf-8")), path


def write_auth(path: Path, data: dict[str, object]) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(path)


def needs_refresh(last_refresh: object) -> bool:
    parsed = parse_iso8601(last_refresh if isinstance(last_refresh, str) else None)
    if parsed is None:
        return True
    return (now_utc() - parsed).total_seconds() > AUTH_REFRESH_INTERVAL_SECONDS


def refresh_tokens(refresh_token: str) -> dict[str, object]:
    body = json.dumps(
        {
            "client_id": REFRESH_CLIENT_ID,
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "scope": "openid profile email",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        REFRESH_URL,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_usage(access_token: str, account_id: str | None = None) -> dict[str, object]:
    headers = {
        "Authorization": f"Bearer {access_token}",
        "User-Agent": "codex-cli",
        "Accept": "application/json",
    }
    if account_id:
        headers["ChatGPT-Account-Id"] = account_id
    req = urllib.request.Request(
        os.environ.get("CODEX_USAGE_URL", DEFAULT_USAGE_URL),
        headers=headers,
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _percent(value: object) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return None


def _window(id: str, label: str, raw: dict[str, object]) -> LimitWindow:
    reset_at = to_epoch_seconds(raw.get("reset_at"))
    return LimitWindow(
        id=id,
        label=label,
        used_percent=_percent(raw.get("used_percent")),
        reset_at=reset_at,
        reset_at_iso=epoch_to_iso(reset_at),
    )


def parse_usage(data: dict[str, object]) -> ProviderStatus:
    rate_limit = data.get("rate_limit")
    if not isinstance(rate_limit, dict):
        return provider_error("codex", "Codex", "Codex usage unavailable")

    primary = rate_limit.get("primary_window")
    secondary = rate_limit.get("secondary_window")
    primary = primary if isinstance(primary, dict) else {}
    secondary = secondary if isinstance(secondary, dict) else {}
    windows = (
        _window("five_hour", "5h", primary),
        _window("weekly", "Weekly", secondary),
    )
    ok = any(window.used_percent is not None for window in windows)
    if not ok:
        return provider_error("codex", "Codex", "Codex usage unavailable")
    return ProviderStatus(provider="codex", name="Codex", ok=True, windows=windows)


def get_status() -> ProviderStatus:
    try:
        auth, path = read_auth()
        tokens = auth.get("tokens")
        tokens = tokens if isinstance(tokens, dict) else {}
        access_token = tokens.get("access_token")
        refresh_token = tokens.get("refresh_token")
        account_id = tokens.get("account_id")
        if not isinstance(access_token, str) or not access_token:
            return provider_error("codex", "Codex", "Codex auth.json missing access token")

        if isinstance(refresh_token, str) and needs_refresh(auth.get("last_refresh")):
            refreshed = refresh_tokens(refresh_token)
            tokens["access_token"] = refreshed.get("access_token", access_token)
            tokens["refresh_token"] = refreshed.get("refresh_token", refresh_token)
            if refreshed.get("id_token"):
                tokens["id_token"] = refreshed.get("id_token")
            auth["tokens"] = tokens
            auth["last_refresh"] = now_utc().isoformat().replace("+00:00", "Z")
            write_auth(path, auth)
            access_token = tokens.get("access_token")

        account = account_id if isinstance(account_id, str) else None
        return parse_usage(fetch_usage(str(access_token), account))
    except FileNotFoundError:
        return provider_error("codex", "Codex", "Codex auth.json not found (run `codex login`)")
    except urllib.error.HTTPError as exc:
        return provider_error("codex", "Codex", f"Codex HTTP error: {exc.code}")
    except Exception as exc:
        return provider_error("codex", "Codex", f"Codex error: {exc}")
