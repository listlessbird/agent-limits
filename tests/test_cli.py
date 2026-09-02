import subprocess
import sys
import unittest

from ai_limits.cli import build_status_payload
from ai_limits.models import LimitWindow, ProviderStatus, provider_error


def codex_status():
    return ProviderStatus(
        provider="codex",
        name="Codex",
        ok=True,
        windows=(
            LimitWindow("five_hour", "5h", 41, 1770202799, "2026-02-04T10:59:59Z"),
            LimitWindow("weekly", "Weekly", 9, 1770807599, "2026-02-11T10:59:59Z"),
        ),
    )


def claude_error():
    return provider_error("claude", "Claude", "Claude credentials not found (run `claude login`)")


class CliTests(unittest.TestCase):
    def test_status_payload_supports_single_provider(self):
        payload = build_status_payload("codex", {"codex": codex_status})

        self.assertEqual(payload["provider"], "codex")
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["windows"][0]["reset_at_iso"], "2026-02-04T10:59:59Z")

    def test_status_payload_supports_all_providers_with_partial_error(self):
        payload = build_status_payload("all", {"codex": codex_status, "claude": claude_error})

        self.assertIn("updated_at", payload)
        self.assertEqual(len(payload["providers"]), 2)
        self.assertTrue(payload["providers"][0]["ok"])
        self.assertFalse(payload["providers"][1]["ok"])
        self.assertEqual(payload["providers"][1]["error"], "Claude credentials not found (run `claude login`)")

    def test_invalid_cli_usage_is_nonzero(self):
        result = subprocess.run(
            [sys.executable, "runtime/bin/ai-limits", "nope"],
            cwd=".",
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )

        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
