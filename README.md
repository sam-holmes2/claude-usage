# claude-usage

xbar plugin showing Claude.ai 5-hour and 7-day usage in the macOS menu bar (refreshes every minute).

<img width="447" height="37" alt="Screenshot 2026-06-04 at 11 23 48" src="https://github.com/user-attachments/assets/d981fc04-3a51-4108-9069-ffa1901f67b8" />

Colour: green below 50%, orange above 50%, red above 80% (based on 5-hour window).

Dropdown shows a usage bar for each limit plus time until reset and a link to the Claude usage page.

## Setup

1. Install xbar: https://xbarapp.com
2. Open xbar and open the plugins folder
3. Symlink or copy `claude_usage.py` into your xbar plugins folder:
   ```sh
   ln -s "$(pwd)/claude_usage.py" ~/Library/Application\ Support/xbar/plugins/claude_usage.1m.py
   ```
4. Make it executable:
   ```sh
   chmod +x claude_usage.py
   ```
5. Create `~/.claude-usage/config.json` from `config.example.json` and fill in your `orgId` (UUID from `claude.ai` settings/API requests). The file holds no secret.
6. Store your `claude.ai` session key in the macOS login Keychain. Copy the `sessionKey` cookie value from browser DevTools on `claude.ai`, then run this and paste the value when prompted (it is not echoed or saved to shell history):
   ```sh
   security add-generic-password -U -s claude-usage -a sessionKey -w
   ```
7. Refresh xbar. The first read may ask you to allow access to the Keychain item.

## Updating the session key

If the plugin shows a red warning (session expired), copy a fresh `sessionKey` cookie value from DevTools on `claude.ai` and run the same `security add-generic-password` command again. `-U` replaces the old item.

To remove the key: `security delete-generic-password -s claude-usage -a sessionKey`

## Risk

The session key is a live `claude.ai` login cookie: anyone who has it can use your account until it expires or you sign out. The plugin keeps it only in the Keychain, never writes it to disk or prints it, and sends it only to `claude.ai`. It calls an undocumented web endpoint that may change without notice. Signing out of `claude.ai` revokes the key.
