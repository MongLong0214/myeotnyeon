# xb — X bookmark knowledge DB

```sh
xb search "<query>" [-n 8]   # one line per hit: date @author [tags] summary + URL
xb daily                     # fetch new bookmarks → classify locally → export notes
xb fetch [--full]            # incremental; stops at the first page with nothing new
xb classify [--all|--limit N]
xb export | xb stats | xb import <capture.json>
```

- Data stays out of git: `xb.sqlite` and `daily.log` in `research/x_bookmarks/` (gitignored, override with `XB_DATA`); one note per post in `~/Documents/Obsidian Vault/X Bookmarks` (`XB_VAULT`).
- Credentials: keychain `myeotnyeon.x.*`. Each fetch refreshes the OAuth2 token and writes the rotated refresh token back right away, because X invalidates the old one. If refresh fails, the app needs re-authorisation.
- Classification uses only the local Ollama (`XB_MODEL`, default `qwen3:14b`); the script refuses a non-local `XB_OLLAMA`.
- Schedule: launchd `ai.xb.daily` runs `xb-daily.sh` at 07:30. It starts `ollama serve` only if Ollama is not already running and stops only the server it started.
- The bookmarks endpoint returns only the most recent bookmarks (about 300 here), so older posts exist only in the DB.

`~/.local/bin/xb` is a symlink to `xb.sh`.
