# xb — X bookmark knowledge DB

```sh
xb search "<query>" [-n 8]   # one line per hit: date @author [tags] summary + URL
xb daily                     # fetch new bookmarks → classify locally → export notes
xb fetch [--full]            # incremental; stops at the first page with nothing new
xb classify [--all|--limit N]
xb export | xb check | xb stats | xb import <capture.json>
xb hook-review [-n 500]      # what the prompt hook attached in real use (local log, no prompt text)
xb tags [--merge OLD NEW]    # category/tag counts; fold a duplicate tag into another
```

- Vault layout (`$XB_VAULT`): `Home.md` dashboard, `X Bookmarks.base` (views: 최근 저장, 분류별, 안 읽음, 카드, 이 분류), `categories/<category>.md` one MOC per category, `posts/` one note per bookmark. Everything below `## 메모` in a post, and its `read`/`rating` properties, belong to the owner and survive re-export.
- `xb export` also merges vault settings key by key (core plugins, property types, graph colours per category, the `x-bookmarks` CSS snippet, a bookmark to Home). It never replaces a settings file, and it re-applies anything Obsidian rewrote while open. `xb check` lists unresolved links, orphan posts and posts with no category, and also asks the official Obsidian CLI (enabled 2026-11-29) for its unresolved count. Category notes that lose all their posts are deleted. `xb hook` (UserPromptSubmit; injects only when rare query words cover ≥20% of the prompt, Latin words matched whole-word) and `xb mcp` (stdio MCP, tool `xb_search`) are the lookup paths agents use. `daily` runs the check after every sync.
- Classification: one fixed category per post (`tags[0]`) plus however many specific tags are useful (none is fine). Image-only posts skip the model.
- Writers take `xb.lock`; a second fetch/classify/export exits at once.
- Data stays out of git: `xb.sqlite` and `daily.log` in `research/x_bookmarks/` (gitignored, override with `XB_DATA`); one note per post in `~/Documents/Obsidian Vault/X Bookmarks` (`XB_VAULT`).
- Credentials: keychain `myeotnyeon.x.*`. Each fetch refreshes the OAuth2 token and writes the rotated refresh token back right away, because X invalidates the old one. If refresh fails, the app needs re-authorisation.
- Classification uses only the local Ollama (`XB_MODEL`, default `qwen3:32b`); the script refuses a non-local `XB_OLLAMA`.
- Schedule: launchd `ai.xb.daily` runs `xb-daily.sh` at 07:30 and 19:30 (every 12 h). It starts `ollama serve` only if Ollama is not already running and stops only the server it started.
- The bookmarks endpoint returns only the most recent bookmarks (about 300 here), so older posts exist only in the DB.

`~/.local/bin/xb` is a symlink to `xb.sh`.
