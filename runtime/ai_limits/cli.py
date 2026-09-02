from __future__ import annotations

import argparse
import json
import sys

from ai_limits import __version__
from ai_limits.status import PROVIDERS, ProviderGetter, get_all_status, get_provider_status
from ai_limits.timeutils import now_utc


def _updated_at() -> str:
    return now_utc().isoformat().replace("+00:00", "Z")


def build_status_payload(
    provider: str,
    getters: dict[str, ProviderGetter] | None = None,
) -> dict[str, object]:
    if provider == "all":
        return {
            "updated_at": _updated_at(),
            "providers": [status.to_dict() for status in get_all_status(getters)],
        }
    return get_provider_status(provider, getters).to_dict()


def _emit(payload: dict[str, object]) -> None:
    sys.stdout.write(json.dumps(payload, separators=(",", ":")))
    sys.stdout.flush()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ai-limits")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    status_parser = subparsers.add_parser("status", help="emit raw provider status JSON")
    status_parser.add_argument("provider", choices=[*PROVIDERS.keys(), "all"])

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "status":
        _emit(build_status_payload(args.provider))
        return 0
    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
