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
5. Create `~/.claude-usage/config.json` (with `chmod 600`) using `config.example.json` and fill in your `orgId` (UUID from `claude.ai` settings/API requests) and `sessionKey` cookie value (from browser DevTools on `claude.ai`).
6. Refresh xbar.

## Updating the session key

If the plugin shows a red warning (session expired):
1. Open your browser and go to `claude.ai`
2. DevTools > Storage > Cookies > `claude.ai`
3. Copy the value of `sessionKey`
4. Paste into `~/.claude-usage/config.json`
