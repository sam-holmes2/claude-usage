#!/usr/bin/env python3
# <xbar.title>Claude Usage</xbar.title>
# <xbar.version>v1.3</xbar.version>
# <xbar.author>Sam Holmes</xbar.author>
# <xbar.desc>Shows Claude.ai 5-hour and 7-day usage from menu bar</xbar.desc>
# <xbar.schedule>* * * * *</xbar.schedule>
# <xbar.refreshOnOpen>true</xbar.refreshOnOpen>

import json
import re
import subprocess
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

CONFIG_PATH = Path.home() / ".claude-usage" / "config.json"
# The session key lives only in the login Keychain, never in a file.
SECURITY_BIN = "/usr/bin/security"
KEYCHAIN_SERVICE = "claude-usage"
KEYCHAIN_ACCOUNT = "sessionKey"
KEYCHAIN_NOT_FOUND = 44
ADD_COMMAND = (
    f"security add-generic-password -U -s {KEYCHAIN_SERVICE} -a {KEYCHAIN_ACCOUNT} -w"
)
UUID_RE = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$"
)


def load_config():
    if not CONFIG_PATH.exists():
        print("Claude | color=red")
        print("---")
        print("config.json not found")
        print(f"Create it at: {CONFIG_PATH}")
        raise SystemExit(0)
    with open(CONFIG_PATH, encoding="utf-8") as f:
        return json.load(f)


def warn(title_color, *lines):
    print(f"Claude ⚠ | color={title_color}")
    print("---")
    for line in lines:
        print(line)


class KeychainError(Exception):
    pass


def read_session_key():
    """Return the session key from the Keychain. Never logs the key or tool output."""
    try:
        result = subprocess.run(
            [SECURITY_BIN, "find-generic-password",
             "-s", KEYCHAIN_SERVICE, "-a", KEYCHAIN_ACCOUNT, "-w"],
            capture_output=True, text=True, timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise KeychainError("Keychain read failed") from None
    if result.returncode == KEYCHAIN_NOT_FOUND:
        return None
    if result.returncode != 0:
        raise KeychainError(f"Keychain read failed (code {result.returncode})")
    return result.stdout.strip() or None


def format_reset(iso_str):
    dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    now = datetime.now(timezone.utc)
    diff = dt - now
    total_secs = max(0, int(diff.total_seconds()))
    hours = total_secs // 3600
    mins = (total_secs % 3600) // 60
    if hours >= 24:
        days = hours // 24
        return f"{days}d"
    if hours > 0:
        return f"{hours}h {mins}m"
    return f"{mins}m"


def usage_bar(pct, width=10):
    filled = round(pct / 100 * width)
    return "█" * filled + "░" * (width - filled)


def main():
    config = load_config()
    org_id = str(config.get("orgId", "")).strip()

    if "sessionKey" in config:
        warn("red",
             f"Remove sessionKey from {CONFIG_PATH} | color=red",
             "The key is read from the Keychain only.",
             f"Store it with: {ADD_COMMAND}")
        return
    if not UUID_RE.match(org_id):
        warn("red", "Set a valid orgId (UUID) in config.json | color=red")
        return
    try:
        session_key = read_session_key()
    except KeychainError as e:
        warn("orange", f"{e} | color=orange")
        return
    if not session_key:
        warn("red",
             "No session key in Keychain | color=red",
             f"Run in Terminal: {ADD_COMMAND}")
        return

    url = f"https://claude.ai/api/organizations/{org_id}/usage"
    headers = {
        "Cookie": f"sessionKey={session_key}",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:151.0) Gecko/20100101 Firefox/151.0",
        "anthropic-client-platform": "web_claude_ai",
        "content-type": "application/json",
    }

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            warn("red",
                 "Session expired. Update the key in Keychain | color=red",
                 f"Run in Terminal: {ADD_COMMAND}")
        else:
            print("Claude ⚠ | color=orange")
            print("---")
            print(f"HTTP error {e.code}")
        return
    except Exception:
        print("Claude ⚠ | color=orange")
        print("---")
        print("Usage request failed")
        return

    five = data.get("five_hour", {})
    seven = data.get("seven_day", {})

    five_pct = five.get("utilization") or 0
    seven_pct = seven.get("utilization") or 0
    five_reset = format_reset(five["resets_at"]) if five.get("resets_at") else "?"
    seven_reset = format_reset(seven["resets_at"]) if seven.get("resets_at") else "?"

    if five_pct >= 80:
        color = "color=red"
    elif five_pct >= 50:
        color = "color=orange"
    else:
        color = "color=#00FF41"

    print(f"⚡ {five_pct:.0f}% ({five_reset}) · {seven_pct:.0f}% ({seven_reset}) | {color}")
    print("---")
    print(f"5-hour:  {usage_bar(five_pct)} {five_pct:.0f}%  (resets in {five_reset})")
    print(f"7-day:   {usage_bar(seven_pct)} {seven_pct:.0f}%  (resets in {seven_reset})")
    print("---")
    print("Open Claude Usage Page | href=https://claude.ai/settings/billing")
    print("Refresh | refresh=true")


if __name__ == "__main__":
    main()
