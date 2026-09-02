from __future__ import annotations

from collections.abc import Callable

from ai_limits.models import ProviderStatus
from ai_limits.providers.claude import get_status as get_claude_status
from ai_limits.providers.codex import get_statuses as get_codex_statuses

ProviderGetter = Callable[[], tuple[ProviderStatus, ...]]


def get_claude_statuses() -> tuple[ProviderStatus, ...]:
    return (get_claude_status(),)


PROVIDERS: dict[str, ProviderGetter] = {
    "codex": get_codex_statuses,
    "claude": get_claude_statuses,
}


def get_provider_status(
    provider: str, getters: dict[str, ProviderGetter] | None = None
) -> ProviderStatus:
    active = getters or PROVIDERS
    if provider not in active:
        raise KeyError(provider)
    statuses = active[provider]()
    if not statuses:
        raise RuntimeError(f"provider returned no statuses: {provider}")
    return statuses[0]


def get_all_status(getters: dict[str, ProviderGetter] | None = None) -> list[ProviderStatus]:
    active = getters or PROVIDERS
    return [status for name in active for status in active[name]()]
