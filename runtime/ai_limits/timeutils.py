from __future__ import annotations

import datetime

UTC = datetime.timezone.utc


def now_utc() -> datetime.datetime:
    return datetime.datetime.now(UTC)


def parse_iso8601(value: str | None) -> datetime.datetime | None:
    if not value:
        return None
    try:
        if value.endswith("Z"):
            value = value[:-1] + "+00:00"
        parsed = datetime.datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def epoch_to_iso(value: object) -> str | None:
    epoch = to_epoch_seconds(value)
    if epoch is None:
        return None
    return datetime.datetime.fromtimestamp(epoch, tz=UTC).isoformat().replace("+00:00", "Z")


def datetime_to_epoch(value: datetime.datetime | None) -> int | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return int(value.astimezone(UTC).timestamp())


def datetime_to_iso(value: datetime.datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def to_epoch_seconds(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)) or value == "":
        return None
    try:
        return int(float(value))
    except ValueError:
        return None


def format_local(epoch: int | None) -> str:
    if epoch is None:
        return "unknown"
    try:
        dt = datetime.datetime.fromtimestamp(epoch, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return "unknown"
    return dt.astimezone().strftime("%Y-%m-%d %H:%M")


def format_eta(epoch: int | None) -> str:
    if epoch is None:
        return "unknown"
    try:
        target = datetime.datetime.fromtimestamp(epoch, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return "unknown"
    total = int((target - now_utc()).total_seconds())
    if total <= 0:
        return "now"
    hours = total // 3600
    minutes = (total % 3600) // 60
    return f"{hours}h {minutes}m"
