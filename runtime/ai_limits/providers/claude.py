from __future__ import annotations

import datetime
import json
import urllib.error
import urllib.request
from pathlib import Path

from ai_limits.models import LimitWindow, ProviderStatus, provider_error
from ai_limits.timeutils import (
    UTC,
    datetime_to_epoch,
    datetime_to_iso,
    now_utc,
    parse_iso8601,
)

USAGE_URL = "https://api.anthropic.com/api/oauth/usage"


def credentials_path() -> Path:
    return Path.home() / ".claude" / ".credentials.json"


def read_credentials() -> tuple[dict[str, object], Path]:
    path = credentials_path()
    if not path.exists():
        raise FileNotFoundError("Claude credentials not found")
    data = json.loads(path.read_text(encoding="utf-8"))
    inner = data.get("claudeAiOauth")
    return (inner if isinstance(inner, dict) else {}), path


def usage_percent(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)) or value == "":
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    if parsed <= 1.0:
        return round(parsed * 100)
    return round(parsed)


def _window(id: str, label: str, raw: dict[str, object]) -> LimitWindow:
    resets_at = raw.get("resets_at")
    reset_dt = parse_iso8601(resets_at if isinstance(resets_at, str) else None)
    return LimitWindow(
        id=id,
        label=label,
        used_percent=usage_percent(raw.get("utilization")),
        reset_at=datetime_to_epoch(reset_dt),
        reset_at_iso=datetime_to_iso(reset_dt),
    )


def parse_usage(data: dict[str, object]) -> ProviderStatus:
    five_hour = data.get("five_hour")
    seven_day = data.get("seven_day")
    five_hour = five_hour if isinstance(five_hour, dict) else {}
    seven_day = seven_day if isinstance(seven_day, dict) else {}
    windows = (
        _window("five_hour", "5h", five_hour),
        _window("weekly", "Weekly", seven_day),
    )
    ok = any(window.used_percent is not None for window in windows)
    if not ok:
        return provider_error("claude", "Claude", "Claude usage unavailable")
    return ProviderStatus(
        provider="claude",
        instance_id="claude",
        name="Claude",
        email=None,
        ok=True,
        windows=windows,
    )


def fetch_usage(access_token: str) -> dict[str, object]:
    req = urllib.request.Request(
        USAGE_URL,
        headers={
            "Authorization": f"Bearer {access_token}",
            "anthropic-beta": "oauth-2025-04-20",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_status() -> ProviderStatus:
    try:
        credentials, _ = read_credentials()
        access_token = credentials.get("accessToken")
        scopes = credentials.get("scopes")
        scopes = scopes if isinstance(scopes, list) else []
        expires_at = credentials.get("expiresAt")

        if not isinstance(access_token, str) or not access_token:
            return provider_error("claude", "Claude", "Claude access token missing")
        if "user:profile" not in scopes:
            return provider_error("claude", "Claude", "Claude token missing user:profile scope")
        if isinstance(expires_at, (int, float)) and expires_at > 0:
            expires = datetime.datetime.fromtimestamp(expires_at / 1000, tz=UTC)
            if now_utc() >= expires:
                return provider_error(
                    "claude", "Claude", "Claude token expired (run `claude login`)"
                )

        return parse_usage(fetch_usage(access_token))
    except FileNotFoundError:
        return provider_error(
            "claude", "Claude", "Claude credentials not found (run `claude login`)"
        )
    except urllib.error.HTTPError as exc:
        return provider_error("claude", "Claude", f"Claude HTTP error: {exc.code}")
    except (OSError, OverflowError, TypeError, ValueError, urllib.error.URLError) as exc:
        return provider_error("claude", "Claude", f"Claude error: {exc}")
