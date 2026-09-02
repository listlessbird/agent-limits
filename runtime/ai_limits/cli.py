from __future__ import annotations

import argparse
import json
import sys
from typing import Literal, TypedDict, overload

from ai_limits import __version__
from ai_limits.config import ensure_config
from ai_limits.models import ProviderStatusPayload
from ai_limits.status import PROVIDERS, ProviderGetter, get_all_status, get_provider_status
from ai_limits.timeutils import now_utc


def _updated_at() -> str:
    return now_utc().isoformat().replace("+00:00", "Z")


class StatusCollectionPayload(TypedDict):
    updated_at: str
    providers: list[ProviderStatusPayload]


@overload
def build_status_payload(
    provider: Literal["all"],
    getters: dict[str, ProviderGetter] | None = None,
) -> StatusCollectionPayload: ...


@overload
def build_status_payload(
    provider: str,
    getters: dict[str, ProviderGetter] | None = None,
) -> ProviderStatusPayload: ...


def build_status_payload(
    provider: str,
    getters: dict[str, ProviderGetter] | None = None,
) -> StatusCollectionPayload | ProviderStatusPayload:
    if provider == "all":
        return {
            "updated_at": _updated_at(),
            "providers": [status.to_dict() for status in get_all_status(getters)],
        }
    return get_provider_status(provider, getters).to_dict()


def _emit(payload: object) -> None:
    sys.stdout.write(json.dumps(payload, separators=(",", ":")))
    sys.stdout.flush()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai-limits")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    status_parser = subparsers.add_parser("status", help="emit raw provider status JSON")
    status_parser.add_argument("provider", choices=[*PROVIDERS.keys(), "all"])

    config_parser = subparsers.add_parser("config", help="manage account configuration")
    config_subparsers = config_parser.add_subparsers(dest="config_command", required=True)
    config_subparsers.add_parser("ensure", help="create the account config if missing")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "status":
        _emit(build_status_payload(args.provider))
        return 0
    if args.command == "config" and args.config_command == "ensure":
        sys.stdout.write(str(ensure_config()))
        sys.stdout.flush()
        return 0
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
