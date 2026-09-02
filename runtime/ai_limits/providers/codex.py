from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.request
from collections.abc import Mapping
from pathlib import Path

from ai_limits.config import CodexAccount, read_codex_accounts
from ai_limits.models import LimitWindow, ProviderStatus, provider_error
from ai_limits.timeutils import epoch_to_iso, now_utc, parse_iso8601, to_epoch_seconds

AUTH_REFRESH_INTERVAL_SECONDS = 8 * 24 * 60 * 60
DEFAULT_USAGE_URL = "https://chatgpt.com/backend-api/wham/usage"
REFRESH_URL = "https://auth.openai.com/oauth/token"
REFRESH_CLIENT_ID = "app_EMoamEEZ73f0CkXaXp7hrann"


def read_auth(account: CodexAccount) -> tuple[dict[str, object], Path]:
    path = account.home / "auth.json"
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
    if isinstance(value, bool) or not isinstance(value, (int, float, str)) or value == "":
        return None
    try:
        return round(float(value))
    except ValueError:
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


def redact_email(email: str) -> str | None:
    local, separator, domain = email.strip().rpartition("@")
    if not separator or not local or not domain:
        return None
    visible = local[:2] if len(local) > 1 else local
    return f"{visible}**..*@{domain}"


def redacted_email_from_auth(auth: Mapping[str, object]) -> str | None:
    tokens = auth.get("tokens")
    tokens = tokens if isinstance(tokens, dict) else {}
    id_token = tokens.get("id_token")
    if not isinstance(id_token, str):
        return None
    parts = id_token.split(".")
    if len(parts) != 3 or not parts[1]:
        return None
    try:
        padding = "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + padding))
    except (ValueError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    email = payload.get("email")
    profile = payload.get("https://api.openai.com/profile")
    if not isinstance(email, str) and isinstance(profile, dict):
        email = profile.get("email")
    return redact_email(email) if isinstance(email, str) else None


def parse_usage(
    data: dict[str, object],
    instance_id: str = "codex",
    name: str = "Codex",
    email: str | None = None,
) -> ProviderStatus:
    rate_limit = data.get("rate_limit")
    if not isinstance(rate_limit, dict):
        return provider_error("codex", name, "Codex usage unavailable", instance_id, email)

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
        return provider_error("codex", name, "Codex usage unavailable", instance_id, email)
    return ProviderStatus(
        provider="codex",
        instance_id=instance_id,
        name=name,
        email=email,
        ok=True,
        windows=windows,
    )


def get_status(account: CodexAccount) -> ProviderStatus:
    email: str | None = None
    try:
        auth, path = read_auth(account)
        email = redacted_email_from_auth(auth)
        tokens = auth.get("tokens")
        tokens = tokens if isinstance(tokens, dict) else {}
        access_token = tokens.get("access_token")
        refresh_token = tokens.get("refresh_token")
        account_id = tokens.get("account_id")
        if not isinstance(access_token, str) or not access_token:
            return provider_error(
                "codex",
                account.name,
                "Codex auth.json missing access token",
                account.instance_id,
                email,
            )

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
            email = redacted_email_from_auth(auth)

        account_header = account_id if isinstance(account_id, str) else None
        return parse_usage(
            fetch_usage(str(access_token), account_header),
            instance_id=account.instance_id,
            name=account.name,
            email=email,
        )
    except FileNotFoundError:
        return provider_error(
            "codex",
            account.name,
            f"Codex auth.json not found at {account.home} (run `CODEX_HOME={account.home} codex login`)",
            account.instance_id,
            email,
        )
    except urllib.error.HTTPError as exc:
        return provider_error(
            "codex",
            account.name,
            f"Codex HTTP error: {exc.code}",
            account.instance_id,
            email,
        )
    except (OSError, TypeError, ValueError, urllib.error.URLError) as exc:
        return provider_error(
            "codex", account.name, f"Codex error: {exc}", account.instance_id, email
        )


def _account_id(account: CodexAccount) -> str | None:
    try:
        auth, _ = read_auth(account)
    except (OSError, TypeError, ValueError):
        return None
    tokens = auth.get("tokens")
    tokens = tokens if isinstance(tokens, dict) else {}
    account_id = tokens.get("account_id")
    return account_id if isinstance(account_id, str) and account_id else None


def get_statuses() -> tuple[ProviderStatus, ...]:
    try:
        accounts = read_codex_accounts()
    except (OSError, TypeError, ValueError) as exc:
        return (provider_error("codex", "Codex", f"AI Limits config error: {exc}"),)

    statuses: list[ProviderStatus] = []
    seen_account_ids: set[str] = set()
    for account in accounts:
        account_id = _account_id(account)
        if account_id is not None and account_id in seen_account_ids:
            continue
        if account_id is not None:
            seen_account_ids.add(account_id)
        statuses.append(get_status(account))
    return tuple(statuses)
