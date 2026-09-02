from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict


class LimitWindowPayload(TypedDict):
    id: str
    label: str
    used_percent: int | None
    reset_at: int | None
    reset_at_iso: str | None


class ProviderStatusPayload(TypedDict):
    provider: str
    instance_id: str
    name: str
    email: str | None
    ok: bool
    error: str | None
    windows: list[LimitWindowPayload]


@dataclass(frozen=True)
class LimitWindow:
    id: str
    label: str
    used_percent: int | None
    reset_at: int | None
    reset_at_iso: str | None

    def to_dict(self) -> LimitWindowPayload:
        return {
            "id": self.id,
            "label": self.label,
            "used_percent": self.used_percent,
            "reset_at": self.reset_at,
            "reset_at_iso": self.reset_at_iso,
        }


@dataclass(frozen=True)
class ProviderStatus:
    provider: str
    instance_id: str
    name: str
    email: str | None
    ok: bool
    windows: tuple[LimitWindow, ...]
    error: str | None = None

    def to_dict(self) -> ProviderStatusPayload:
        return {
            "provider": self.provider,
            "instance_id": self.instance_id,
            "name": self.name,
            "email": self.email,
            "ok": self.ok,
            "error": self.error,
            "windows": [window.to_dict() for window in self.windows],
        }


def provider_error(
    provider: str,
    name: str,
    message: str,
    instance_id: str | None = None,
    email: str | None = None,
) -> ProviderStatus:
    return ProviderStatus(
        provider=provider,
        instance_id=instance_id or provider,
        name=name,
        email=email,
        ok=False,
        windows=(),
        error=message,
    )
