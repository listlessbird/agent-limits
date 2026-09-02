import unittest

from ai_limits.providers.claude import parse_usage as parse_claude_usage
from ai_limits.providers.codex import parse_usage as parse_codex_usage


class CodexProviderTests(unittest.TestCase):
    def test_parse_usage_normalizes_windows(self):
        status = parse_codex_usage(
            {
                "rate_limit": {
                    "primary_window": {"used_percent": 42.4, "reset_at": 1770202799},
                    "secondary_window": {"used_percent": 12, "reset_at": "1770807599"},
                }
            }
        )

        self.assertTrue(status.ok)
        self.assertEqual(status.provider, "codex")
        self.assertIsNone(status.error)
        windows = [window.to_dict() for window in status.windows]
        self.assertEqual(windows[0]["id"], "five_hour")
        self.assertEqual(windows[0]["used_percent"], 42)
        self.assertEqual(windows[0]["reset_at"], 1770202799)
        self.assertEqual(windows[0]["reset_at_iso"], "2026-02-04T10:59:59Z")
        self.assertEqual(windows[1]["id"], "weekly")
        self.assertEqual(windows[1]["used_percent"], 12)

    def test_parse_usage_returns_error_when_windows_are_missing(self):
        status = parse_codex_usage({"rate_limit": {}})

        self.assertFalse(status.ok)
        self.assertEqual(status.error, "Codex usage unavailable")
        self.assertEqual(status.windows, ())


class ClaudeProviderTests(unittest.TestCase):
    def test_parse_usage_normalizes_utilization_ratios_and_reset_strings(self):
        status = parse_claude_usage(
            {
                "five_hour": {
                    "utilization": 0.375,
                    "resets_at": "2026-02-04T10:59:59.868195+00:00",
                },
                "seven_day": {
                    "utilization": 82,
                    "resets_at": "2026-02-11T10:59:59Z",
                },
            }
        )

        self.assertTrue(status.ok)
        self.assertEqual(status.provider, "claude")
        windows = [window.to_dict() for window in status.windows]
        self.assertEqual(windows[0]["used_percent"], 38)
        self.assertEqual(windows[0]["reset_at"], 1770202799)
        self.assertEqual(windows[0]["reset_at_iso"], "2026-02-04T10:59:59.868195Z")
        self.assertEqual(windows[1]["used_percent"], 82)

    def test_parse_usage_returns_error_when_utilization_is_missing(self):
        status = parse_claude_usage({"five_hour": {}, "seven_day": {}})

        self.assertFalse(status.ok)
        self.assertEqual(status.error, "Claude usage unavailable")
        self.assertEqual(status.windows, ())


if __name__ == "__main__":
    unittest.main()
