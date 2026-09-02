import base64
import json
import tempfile
import unittest
from pathlib import Path

from ai_limits.config import CodexAccount, ensure_config, read_codex_accounts
from ai_limits.providers.claude import parse_usage as parse_claude_usage
from ai_limits.providers.codex import get_status as get_codex_status
from ai_limits.providers.codex import parse_usage as parse_codex_usage
from ai_limits.providers.codex import redact_email, redacted_email_from_auth


class AccountConfigTests(unittest.TestCase):
    def test_reads_named_codex_accounts(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.json"
            config.write_text(
                json.dumps(
                    {
                        "codex": [
                            {"id": "work", "name": "Codex Work", "home": str(root / "work")},
                            {
                                "id": "personal",
                                "name": "Codex Personal",
                                "home": str(root / "personal"),
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            accounts = read_codex_accounts(config)

        self.assertEqual([account.instance_id for account in accounts], ["work", "personal"])
        self.assertEqual(accounts[1].name, "Codex Personal")

    def test_rejects_duplicate_codex_homes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.json"
            config.write_text(
                json.dumps(
                    {
                        "codex": [
                            {"id": "work", "name": "Codex Work", "home": str(root / "codex")},
                            {
                                "id": "personal",
                                "name": "Codex Personal",
                                "home": str(root / "codex"),
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "duplicate Codex home"):
                read_codex_accounts(config)

    def test_reads_jsonc_comments_and_trailing_commas(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = root / "config.jsonc"
            config.write_text(
                f'''{{
                  // URLs and comment markers inside strings stay intact.
                  "codex": [
                    {{
                      "id": "work",
                      "name": "Codex // Work",
                      "home": "{root / "work"}",
                    }},
                  ],
                }}''',
                encoding="utf-8",
            )

            accounts = read_codex_accounts(config)

        self.assertEqual(accounts[0].name, "Codex // Work")

    def test_ensure_config_creates_an_instructional_jsonc_file(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "ai-limits" / "config.jsonc"

            created = ensure_config(config)
            accounts = read_codex_accounts(created)
            instructions = created.read_text(encoding="utf-8")

        self.assertEqual(created, config)
        self.assertEqual(accounts[0].home, Path.home() / ".codex")
        self.assertIn("To add another account", instructions)


class CodexProviderTests(unittest.TestCase):
    def test_redacts_email_for_account_identity(self):
        self.assertEqual(redact_email("user.name@gmail.com"), "us**..*@gmail.com")
        self.assertEqual(redact_email("a@example.com"), "a**..*@example.com")
        self.assertIsNone(redact_email("not-an-email"))

    def test_reads_and_redacts_email_from_id_token(self):
        payload = (
            base64.urlsafe_b64encode(
                json.dumps(
                    {"https://api.openai.com/profile": {"email": "user.name@gmail.com"}}
                ).encode("utf-8")
            )
            .decode("ascii")
            .rstrip("=")
        )
        auth = {"tokens": {"id_token": f"header.{payload}.signature"}}

        self.assertEqual(redacted_email_from_auth(auth), "us**..*@gmail.com")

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

    def test_missing_account_auth_keeps_instance_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            account = CodexAccount(
                instance_id="personal",
                name="Codex Personal",
                home=Path(directory),
            )

            status = get_codex_status(account)

        self.assertFalse(status.ok)
        self.assertEqual(status.instance_id, "personal")
        self.assertEqual(status.name, "Codex Personal")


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
