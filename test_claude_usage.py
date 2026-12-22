"""Tests for claude_usage.py. They never touch the real Keychain or network."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import claude_usage

FAKE_KEY = "sk-ant-sid02-FAKE-TEST-KEY-0123456789"
ORG = "11111111-2222-3333-4444-555555555555"


class FakeKeychain:
    """A stand-in for /usr/bin/security that records each call."""

    def __init__(self, secret=None, returncode=None):
        self.secret = secret
        self.returncode = returncode
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append(list(args))
        if self.returncode is not None:
            code = self.returncode
        else:
            code = 0 if self.secret is not None else 44
        out = (self.secret + "\n") if code == 0 else ""
        err = "" if code == 0 else f"security: leaked-detail {FAKE_KEY}\n"
        return claude_usage.subprocess.CompletedProcess(args, code, out, err)


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def usage_payload():
    return json.dumps({
        "five_hour": {"utilization": 12, "resets_at": None},
        "seven_day": {"utilization": 34, "resets_at": None},
    }).encode()


class PluginTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config = Path(self.tmp.name) / "config.json"
        patcher = mock.patch.object(claude_usage, "CONFIG_PATH", self.config)
        patcher.start()
        self.addCleanup(patcher.stop)

    def write_config(self, data):
        self.config.write_text(json.dumps(data), encoding="utf-8")

    def run_plugin(self, keychain, urlopen=None):
        out = io.StringIO()
        urlopen = urlopen or mock.Mock(return_value=FakeResponse(usage_payload()))
        with mock.patch.object(claude_usage.subprocess, "run", keychain), \
                mock.patch.object(claude_usage.urllib.request, "urlopen", urlopen), \
                contextlib.redirect_stdout(out):
            try:
                claude_usage.main()
            except SystemExit:
                pass
        return out.getvalue(), urlopen

    def test_session_key_comes_from_keychain_only(self):
        self.write_config({"orgId": ORG})
        keychain = FakeKeychain(secret=FAKE_KEY)
        output, urlopen = self.run_plugin(keychain)
        self.assertEqual(keychain.calls, [[
            "/usr/bin/security", "find-generic-password",
            "-s", claude_usage.KEYCHAIN_SERVICE, "-a", claude_usage.KEYCHAIN_ACCOUNT, "-w",
        ]])
        request = urlopen.call_args[0][0]
        self.assertEqual(request.get_header("Cookie"), f"sessionKey={FAKE_KEY}")
        self.assertIn("12%", output)
        self.assertNotIn(FAKE_KEY, output)

    def test_session_key_in_config_file_is_never_used(self):
        self.write_config({"orgId": ORG, "sessionKey": "sk-from-file"})
        keychain = FakeKeychain(secret=None)
        output, urlopen = self.run_plugin(keychain)
        urlopen.assert_not_called()
        self.assertNotIn("sk-from-file", output)
        self.assertIn("Remove sessionKey from", output)

    def test_missing_keychain_item_explains_setup_without_secrets(self):
        self.write_config({"orgId": ORG})
        output, urlopen = self.run_plugin(FakeKeychain(secret=None))
        urlopen.assert_not_called()
        self.assertIn("No session key in Keychain", output)
        self.assertIn("security add-generic-password", output)
        self.assertNotIn(FAKE_KEY, output)
        self.assertNotIn("leaked-detail", output)

    def test_other_keychain_failures_are_redacted(self):
        self.write_config({"orgId": ORG})
        output, urlopen = self.run_plugin(FakeKeychain(returncode=51))
        urlopen.assert_not_called()
        self.assertIn("Keychain read failed (code 51)", output)
        self.assertNotIn(FAKE_KEY, output)
        self.assertNotIn("leaked-detail", output)

    def test_keychain_timeout_is_handled(self):
        self.write_config({"orgId": ORG})

        def slow(args, **kwargs):
            raise claude_usage.subprocess.TimeoutExpired(args, 5)

        output, urlopen = self.run_plugin(slow)
        urlopen.assert_not_called()
        self.assertIn("Keychain read failed", output)

    def test_http_error_does_not_echo_key(self):
        self.write_config({"orgId": ORG})
        err = claude_usage.urllib.error.HTTPError("u", 401, "no", {}, None)
        output, _ = self.run_plugin(FakeKeychain(secret=FAKE_KEY), mock.Mock(side_effect=err))
        self.assertIn("Session expired", output)
        self.assertIn("Keychain", output)
        self.assertNotIn(FAKE_KEY, output)


class RepositoryTest(unittest.TestCase):
    root = Path(__file__).resolve().parent

    def test_example_config_has_no_session_secret(self):
        example = json.loads((self.root / "config.example.json").read_text(encoding="utf-8"))
        self.assertEqual(set(example), {"orgId"})

    def test_readme_never_tells_users_to_paste_cookie_into_file(self):
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("Paste into", readme)
        self.assertNotIn('"sessionKey"', readme)
        self.assertNotRegex(readme, r"sessionKey.{0,40}config\.json")
        self.assertIn("security add-generic-password", readme)
        self.assertIn("Risk", readme)


if __name__ == "__main__":
    unittest.main()
