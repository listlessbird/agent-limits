import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ai_limits.cli import build_status_payload, main
from ai_limits.models import LimitWindow, ProviderStatus, provider_error


def codex_status():
    return ProviderStatus(
        provider="codex",
        instance_id="codex",
        name="Codex",
        email="wo**..*@example.com",
        ok=True,
        windows=(
            LimitWindow("five_hour", "5h", 41, 1770202799, "2026-02-04T10:59:59Z"),
            LimitWindow("weekly", "Weekly", 9, 1770807599, "2026-02-11T10:59:59Z"),
        ),
    )


def personal_codex_status():
    return ProviderStatus(
        provider="codex",
        instance_id="personal",
        name="Codex Personal",
        email="pe**..*@example.com",
        ok=True,
        windows=(
            LimitWindow("five_hour", "5h", 12, 1770202799, "2026-02-04T10:59:59Z"),
            LimitWindow("weekly", "Weekly", 4, 1770807599, "2026-02-11T10:59:59Z"),
        ),
    )


def claude_error():
    return provider_error("claude", "Claude", "Claude credentials not found (run `claude login`)")


class CliTests(unittest.TestCase):
    def test_status_payload_supports_single_provider(self):
        payload = build_status_payload("codex", {"codex": lambda: (codex_status(),)})

        self.assertEqual(payload["provider"], "codex")
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["windows"][0]["reset_at_iso"], "2026-02-04T10:59:59Z")

    def test_status_payload_supports_all_providers_with_partial_error(self):
        payload = build_status_payload(
            "all",
            {
                "codex": lambda: (codex_status(),),
                "claude": lambda: (claude_error(),),
            },
        )

        self.assertIn("updated_at", payload)
        self.assertEqual(len(payload["providers"]), 2)
        self.assertTrue(payload["providers"][0]["ok"])
        self.assertFalse(payload["providers"][1]["ok"])
        self.assertEqual(
            payload["providers"][1]["error"], "Claude credentials not found (run `claude login`)"
        )

    def test_status_payload_flattens_multiple_provider_instances(self):
        payload = build_status_payload(
            "all",
            {
                "codex": lambda: (codex_status(), personal_codex_status()),
                "claude": lambda: (claude_error(),),
            },
        )

        self.assertEqual(
            [provider["instance_id"] for provider in payload["providers"]],
            ["codex", "personal", "claude"],
        )

    def test_invalid_cli_usage_is_nonzero(self):
        result = subprocess.run(
            [sys.executable, "runtime/bin/ai-limits", "nope"],
            cwd=".",
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)

    def test_config_ensure_creates_and_prints_the_config_path(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.jsonc"
            stdout = io.StringIO()
            with (
                patch.dict(os.environ, {"AI_LIMITS_CONFIG": str(config)}),
                contextlib.redirect_stdout(stdout),
            ):
                exit_code = main(["config", "ensure"])

            contents = config.read_text(encoding="utf-8")

        self.assertEqual(exit_code, 0)
        self.assertEqual(stdout.getvalue(), str(config))
        self.assertIn("To add another account", contents)


if __name__ == "__main__":
    unittest.main()
