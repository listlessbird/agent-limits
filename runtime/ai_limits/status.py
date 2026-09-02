from __future__ import annotations

from collections.abc import Callable

from ai_limits.models import ProviderStatus
from ai_limits.providers.claude import get_status as get_claude_status
from ai_limits.providers.codex import get_status as get_codex_status

ProviderGetter = Callable[[], ProviderStatus]

PROVIDERS: dict[str, ProviderGetter] = {
    "codex": get_codex_status,
    "claude": get_claude_status,
}


def get_provider_status(provider: str, getters: dict[str, ProviderGetter] | None = None) -> ProviderStatus:
    active = getters or PROVIDERS
    if provider not in active:
        raise KeyError(provider)
    return active[provider]()


def get_all_status(getters: dict[str, ProviderGetter] | None = None) -> list[ProviderStatus]:
    active = getters or PROVIDERS
    return [active[name]() for name in active]
