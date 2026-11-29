#!/usr/bin/env python3
"""X bookmark knowledge DB: fetch, classify (local Ollama), export to Obsidian, search.

Data never lives in the repo: DB and raw pages go to $XB_DATA (default
research/x_bookmarks/, which is gitignored), notes go to $XB_VAULT.
Credentials are read from and rotated in the macOS keychain (myeotnyeon.x.*).
Bookmark text is only ever sent to the local Ollama server.
"""
import argparse
import base64
import fcntl
import datetime as dt
import json
import math
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

DATA = Path(os.environ.get("XB_DATA", Path.home() / "projects/verdict-kr/work/research/x_bookmarks"))
VAULT = Path(os.environ.get("XB_VAULT", Path.home() / "Documents/Obsidian Vault/X Bookmarks"))
DB = DATA / "xb.sqlite"
OLLAMA = os.environ.get("XB_OLLAMA", "http://127.0.0.1:11434")
MODEL = os.environ.get("XB_MODEL", "qwen3:32b")
KC_ACCOUNT = "monglong"
KC_PREFIX = "myeotnyeon.x."
API = "https://api.x.com/2"

TWEET_FIELDS = "created_at,author_id,entities,note_tweet,public_metrics,attachments,lang,conversation_id"
USER_FIELDS = "username,name"
MEDIA_FIELDS = "type,url,preview_image_url,variants"


# ---------- keychain ----------

def kc_get(name):
    r = subprocess.run(["security", "find-generic-password", "-s", KC_PREFIX + name, "-w"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"keychain item {KC_PREFIX}{name} missing")
    return r.stdout.strip()


def kc_set(name, value):
    # Fed through `security -i` on stdin so the secret never appears in argv/ps.
    if not re.fullmatch(r"[A-Za-z0-9._~\-]+", value):
        sys.exit(f"refusing to store unexpected token format for {name}")
    cmd = f"add-generic-password -U -a {KC_ACCOUNT} -s {KC_PREFIX}{name} -w {value}\n"
    r = subprocess.run(["security", "-i"], input=cmd, capture_output=True, text=True)
    if r.returncode != 0 or "error" in (r.stderr + r.stdout).lower():
        sys.exit(f"keychain write failed for {name}")


# ---------- X API ----------

def http(method, url, headers=None, data=None):
    req = urllib.request.Request(url, method=method, headers=headers or {}, data=data)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, dict(r.headers), json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        body = e.read()
        try:
            body = json.loads(body)
        except ValueError:
            body = {"raw": body[:300].decode("utf-8", "replace")}
        return e.code, dict(e.headers), body


def refresh_token():
    cid, secret = kc_get("client_id"), kc_get("client_secret")
    form = urllib.parse.urlencode({
        "grant_type": "refresh_token",
        "refresh_token": kc_get("user_refresh"),
        "client_id": cid,
    }).encode()
    basic = base64.b64encode(f"{cid}:{secret}".encode()).decode()
    status, _, body = http("POST", f"{API}/oauth2/token", {
        "Content-Type": "application/x-www-form-urlencoded",
        "Authorization": f"Basic {basic}",
    }, form)
    if status != 200 or "access_token" not in body:
        err = body.get("error_description") or body.get("error") or status
        sys.exit(f"token refresh failed ({status}: {err}) — re-authorisation needed")
    # The old refresh token is now dead; persist the new one before anything else.
    if body.get("refresh_token"):
        kc_set("user_refresh", body["refresh_token"])
    kc_set("user_access", body["access_token"])
    return body["access_token"]


def api_get(bearer, path, params):
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    for attempt in range(5):
        status, headers, body = http("GET", url, {"Authorization": f"Bearer {bearer}"})
        if status == 200:
            return body
        if status == 429:
            reset = int(headers.get("x-rate-limit-reset") or headers.get("X-Rate-Limit-Reset") or time.time() + 60)
            wait = max(5, min(reset - int(time.time()) + 2, 15 * 60))
            print(f"rate limited, waiting {wait}s", file=sys.stderr)
            time.sleep(wait)
            continue
        if status >= 500:
            time.sleep(5 * (attempt + 1))
            continue
        sys.exit(f"GET {path} failed {status}: {json.dumps(body)[:300]}")
    sys.exit(f"GET {path} gave up after retries")


# ---------- storage ----------

SCHEMA = """
CREATE TABLE IF NOT EXISTS tweets (
  id TEXT PRIMARY KEY,
  author_id TEXT, username TEXT, name TEXT,
  created_at TEXT, text TEXT, url TEXT,
  media TEXT, links TEXT, raw TEXT,
  first_seen TEXT,
  tags TEXT, summary TEXT, keywords TEXT, model TEXT, classified_at TEXT
);
CREATE TABLE IF NOT EXISTS runs (at TEXT, fetched INTEGER, new INTEGER, note TEXT);
"""


def db():
    DATA.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


def upsert_page(con, page):
    inc = page.get("includes", {})
    def keyed(v, k):  # API pages give lists; the 11-20 capture stored dicts keyed by id
        return v if isinstance(v, dict) else {x[k]: x for x in v}
    users = keyed(inc.get("users", []), "id")
    media = keyed(inc.get("media", []), "media_key")
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    new = 0
    for t in page.get("data", page.get("tweets", [])):
        u = users.get(t.get("author_id"), {})
        text = (t.get("note_tweet") or {}).get("text") or t.get("text", "")
        ms = []
        for k in (t.get("attachments") or {}).get("media_keys", []):
            m = media.get(k)
            if m:
                ms.append({"type": m.get("type"), "url": m.get("url") or m.get("preview_image_url")})
        links = [x.get("expanded_url") for x in (t.get("entities") or {}).get("urls", [])
                 if x.get("expanded_url") and "x.com/" not in x.get("expanded_url", "")
                 and "twitter.com/" not in x.get("expanded_url", "")]
        uname = u.get("username", "i")
        exists = con.execute("SELECT 1 FROM tweets WHERE id=?", (t["id"],)).fetchone()
        con.execute("""
          INSERT INTO tweets (id, author_id, username, name, created_at, text, url, media, links, raw, first_seen)
          VALUES (?,?,?,?,?,?,?,?,?,?,?)
          ON CONFLICT(id) DO UPDATE SET username=excluded.username, name=excluded.name,
            text=excluded.text, media=excluded.media, links=excluded.links, raw=excluded.raw
        """, (t["id"], t.get("author_id"), uname, u.get("name"), t.get("created_at"), text,
              f"https://x.com/{uname}/status/{t['id']}", json.dumps(ms), json.dumps(links),
              json.dumps(t, ensure_ascii=False), now))
        new += 0 if exists else 1
    con.commit()
    return new


def cmd_import(args):
    con = db()
    page = json.load(open(args.file))
    n = upsert_page(con, page)
    print(f"imported {n} new from {args.file}")


def cmd_fetch(args):
    con = db()
    bearer = refresh_token()
    me = api_get(bearer, "/users/me", {})["data"]["id"]
    params = {"max_results": 100, "expansions": "author_id,attachments.media_keys",
              "tweet.fields": TWEET_FIELDS, "user.fields": USER_FIELDS, "media.fields": MEDIA_FIELDS}
    fetched = new = 0
    pages = 0
    while True:
        page = api_get(bearer, f"/users/{me}/bookmarks", params)
        pages += 1
        got = page.get("data", [])
        fetched += len(got)
        page_new = upsert_page(con, page)
        new += page_new
        token_next = page.get("meta", {}).get("next_token")
        # Bookmarks come newest-saved first: a page with nothing new means we have caught up.
        if not got or not token_next or (page_new == 0 and not args.full):
            break
        params["pagination_token"] = token_next
    con.execute("INSERT INTO runs VALUES (?,?,?,?)",
                (dt.datetime.now().isoformat(timespec="seconds"), fetched, new, f"pages={pages}"))
    con.commit()
    total = con.execute("SELECT count(*) FROM tweets").fetchone()[0]
    print(f"fetched {fetched} in {pages} page(s), new {new}, total {total}")


# ---------- classification (local only) ----------

# Fixed top level so tags do not snowball: feeding back "existing tags" made the first
# tags (design-inspiration, ui-ux) stick to unrelated posts on the 32b trial run.
CATEGORY_DESC = {
    "ai-agents": "building or running AI agents: agent design, harnesses, memory, multi-agent, MCP, agent workflows",
    "coding-tools": "editors, coding assistants, CLIs, linters, libraries for writing code",
    "llm-research": "papers and findings about models: training, evaluation, reasoning, interpretability",
    "ml-engineering": "training, fine-tuning, serving and optimising models; GPUs, inference engines",
    "design-ui": "visual, web and product design, UI/UX, typography, design inspiration",
    "3d-graphics": "3D modelling, Blender, three.js, WebGL, rendering, shaders",
    "video-animation": "video production, motion graphics, animation tools, AI video, editing",
    "game-dev": "making games, game assets, game engines",
    "content-growth": "YouTube, shorts, social media, SEO, audience growth, marketing, copywriting",
    "business": "startups, strategy, sales, careers, management",
    "finance-crypto": "investing, trading, markets, crypto",
    "dev-infra": "backend, cloud, databases, CI/CD, testing, system design, observability",
    "security": "vulnerabilities, reverse engineering, privacy, exploits",
    "productivity": "personal workflows, note-taking, knowledge management, automation of daily work",
    "learning-resources": "courses, roadmaps, reading lists, cheat sheets, interview prep",
    "audio-music": "music, sound, voice synthesis, audio tools",
    "science-health": "science, psychology, health, the body and mind",
    "other": "only when nothing above fits: jokes, opinions, chit-chat",
}
CATEGORIES = list(CATEGORY_DESC)

PROMPT = """You categorise a saved X (Twitter) post for a personal knowledge base.
Return JSON only: {{"category": "...", "tags": [...], "summary": "...", "keywords": [...]}}
- category: exactly one key below. Judge by what the post is about, not by the author.
{categories}
- tags: lowercase kebab-case English tags for the specific tools, products, people or techniques the post is
  about (e.g. claude-code, blender, rag). Only tags that add something beyond the category; none is fine.
  Never pad, never repeat the category in other words. Prefer these when they mean the same thing: {known}
- summary: one Korean sentence (max 120 chars) saying what is useful in the post.
- keywords: 3-8 search keywords mixing Korean and English (tools, names, concepts).

Author: @{username}
Links: {links}
Post:
{text}
"""


def ollama(prompt):
    body = json.dumps({"model": MODEL, "prompt": prompt, "format": "json", "stream": False,
                       "think": False, "options": {"temperature": 0.2, "num_ctx": 8192}}).encode()
    req = urllib.request.Request(f"{OLLAMA}/api/generate", data=body,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(json.loads(r.read())["response"])


def cmd_classify(args):
    if not OLLAMA.startswith(("http://127.0.0.1", "http://localhost")):
        sys.exit("XB_OLLAMA must be a local server")
    con = db()
    q = "SELECT * FROM tweets" + ("" if args.all else " WHERE classified_at IS NULL") + " ORDER BY created_at"
    rows = con.execute(q).fetchall()
    done = 0
    for r in rows[: args.limit or None]:
        body_text = re.sub(r"https?://\S+", "", r["text"] or "").strip()
        if len(body_text) < 15 and not json.loads(r["links"] or "[]"):
            # Image/video-only post: the model has nothing to read and invents a summary.
            out = {"category": "other", "tags": ["media-only"],
                   "summary": "본문 없음(이미지·영상만) — 원문에서 확인", "keywords": []}
        else:
            try:
                out = ollama(PROMPT.format(categories="\n".join(f"  {k}: {v}" for k, v in CATEGORY_DESC.items()), known=", ".join(known_tags(con)) or "(none)",
                                           username=r["username"], links=r["links"], text=r["text"][:6000]))
            except Exception as e:  # keep going; unclassified rows retry next run
                print(f"{r['id']}: classify failed: {e}", file=sys.stderr)
                continue
        cat = str(out.get("category", "")).strip().lower()
        cat = cat if cat in CATEGORIES else "other"
        tags = normalize_tags(cat, out.get("tags", []))
        con.execute("UPDATE tweets SET tags=?, summary=?, keywords=?, model=?, classified_at=? WHERE id=?",
                    (json.dumps(tags), str(out.get("summary", ""))[:300],
                     json.dumps([str(k) for k in out.get("keywords", [])][:8], ensure_ascii=False),
                     MODEL, dt.datetime.now().isoformat(timespec="seconds"), r["id"]))
        con.commit()
        done += 1
    print(f"classified {done}/{len(rows)}")


# ---------- obsidian export ----------

def yaml_str(s):
    return json.dumps(s or "", ensure_ascii=False)


# Tags too generic to tell posts apart (agent-architecture had landed on 85 of 348), and synonyms.
# Category names are never free tags: the category already says it.
TAG_DROP = {"agent-architecture", "ai-tools", "llm", "machine-learning", "ai", "tooling", "software",
            "inspiration", "reference", "open-source-tools", "ai-projects", "time-saving", "memo"}
TAG_ALIAS = {"memory-model": "agent-memory", "memory-system": "agent-memory", "mcp-server": "mcp",
             "kurzgesagt-style": "kurzgesagt", "ai-animation": "ai-video", "ai-video-generation": "ai-video",
             "ai-illustrations": "ai-illustration", "coding-agent": "coding-agents", "ui-design": "ui-ux",
             "claude-opus": "claude"}


# When the model falls back to "other" but its own tags say otherwise (11-29 review: 4 of 19).
OTHER_HINT = {"ai-illustration": "design-ui", "comfyui": "design-ui", "awwwards": "design-ui", "web-design": "design-ui",
              "ai-video": "video-animation", "remotion": "video-animation", "motion-canvas": "video-animation",
              "e2e-testing": "dev-infra", "ci-cd": "dev-infra", "system-design": "dev-infra",
              "seo": "content-growth", "youtube-strategy": "content-growth", "blender": "3d-graphics"}


def normalize_tags(cat, raw):
    out = []
    for t in raw:
        t = re.sub(r"[^a-z0-9-]", "", str(t).lower().replace(" ", "-"))[:40].strip("-")
        t = TAG_ALIAS.get(t, t)
        if t and t not in TAG_DROP and t not in CATEGORY_DESC and t not in out:
            out.append(t)
    if cat == "other":
        cat = next((OTHER_HINT[t] for t in out if t in OTHER_HINT), cat)
    return [cat] + out[:5]  # tags[0] is always the category


CATEGORY_KO = {
    "ai-agents": "AI 에이전트", "coding-tools": "코딩 도구", "llm-research": "LLM 연구",
    "ml-engineering": "ML 엔지니어링", "design-ui": "디자인·UI", "3d-graphics": "3D 그래픽",
    "video-animation": "영상·애니메이션", "game-dev": "게임 개발", "content-growth": "콘텐츠·성장",
    "business": "비즈니스", "finance-crypto": "금융·크립토", "dev-infra": "개발 인프라",
    "security": "보안", "productivity": "생산성", "learning-resources": "학습 자료", "other": "기타",
    "audio-music": "오디오·음악", "science-health": "과학·건강",
    "unsorted": "미분류",
}
USER_SECTION = "## 메모"          # everything from here down belongs to 원일 and survives re-export
USER_KEYS = ("read", "rating")    # frontmatter keys the owner may set by hand
GENERATED_POST = re.compile(r"^\d{4}-\d{2}-\d{2}-.+-\d{6,}\.md$")


def vault_rel(p):
    """Path of p relative to the vault root (the nearest parent holding .obsidian)."""
    for parent in [p, *p.parents]:
        if (parent / ".obsidian").is_dir():
            return p.relative_to(parent).as_posix()
    return p.name


def write_if_changed(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text() == body:
        return 0
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(body)
    tmp.replace(path)
    return 1


def kept_user_parts(path):
    if not path.exists():
        return {}, ""
    old = path.read_text()
    keys = {}
    m = re.match(r"---\n(.*?)\n---\n", old, re.S)
    for line in (m.group(1).splitlines() if m else []):
        k, _, v = line.partition(":")
        if k in USER_KEYS:
            keys[k] = v.strip()
    i = old.find("\n" + USER_SECTION + "\n")
    return keys, (old[i + 1:] if i >= 0 else "")


def post_note(r, path):
    tags = json.loads(r["tags"] or "[]")
    cat, free = (tags[0], tags[1:]) if tags else ("unsorted", [])
    media = json.loads(r["media"] or "[]")
    links = json.loads(r["links"] or "[]")
    date = (r["created_at"] or "")[:10]
    saved = (r["first_seen"] or "")[:10]
    cover = next((m["url"] for m in media if m.get("url")), "")
    keys, memo = kept_user_parts(path)
    fm = [
        "---",
        f"title: {yaml_str(r['summary'] or re.sub(chr(10), ' ', r['text'] or '')[:80])}",
        f"author: {yaml_str('@' + (r['username'] or ''))}",
        f"author_name: {yaml_str(r['name'])}",
        f"date: {date}",
        f"saved: {saved}",
        f"category: {cat}",
        "tags:",
        *[f"  - {t}" for t in free],
        f"summary: {yaml_str(r['summary'])}",
        f"keywords: {json.dumps(json.loads(r['keywords'] or '[]'), ensure_ascii=False)}",
        f"url: {r['url']}",
        f"media: {len(media)}",
        f"cover: {yaml_str(cover)}",
        f"read: {keys.get('read', 'false')}",
    ]
    if "rating" in keys:
        fm.append(f"rating: {keys['rating']}")
    fm.append("---")
    body = [
        "",
        f"> [!abstract] {r['summary']}" if r["summary"] else "> [!warning] 아직 분류 전",
        "",
        r["text"] or "",
        "",
        f"[[categories/{cat}|{CATEGORY_KO.get(cat, cat)}]] · [원문]({r['url']}) · @{r['username']} · {date}",
    ]
    if links:
        body += ["", "## 링크"] + [f"- {u}" for u in links]
    if media:
        body += ["", "## 미디어"] + [
            (f"![]({m['url']})" if m.get("type") == "photo" else f"- {m['type']}: {m['url']}")
            for m in media if m.get("url")]
    body += ["", memo.rstrip("\n") if memo else USER_SECTION, ""]
    return "\n".join(fm + body) + "\n"


BASE_FILE = "X Bookmarks.base"


def base_yaml(posts_rel):
    return f"""filters:
  and:
    - file.inFolder("{posts_rel}")
properties:
  note.title:
    displayName: 요약
  note.category:
    displayName: 분류
  note.author:
    displayName: 작성자
  note.date:
    displayName: 작성일
  note.saved:
    displayName: 저장일
  note.read:
    displayName: 읽음
views:
  - type: table
    name: 최근 저장
    limit: 100
    sort:
      - property: saved
        direction: DESC
      - property: date
        direction: DESC
    order:
      - file.name
      - title
      - category
      - author
      - date
      - read
  - type: table
    name: 분류별
    groupBy:
      property: category
      direction: ASC
    sort:
      - property: date
        direction: DESC
    order:
      - file.name
      - title
      - author
      - date
  - type: table
    name: 안 읽음
    filters:
      and:
        - read != true
    sort:
      - property: saved
        direction: DESC
    order:
      - file.name
      - title
      - category
      - date
  - type: cards
    name: 카드
    image: note.cover
    sort:
      - property: saved
        direction: DESC
    order:
      - title
      - category
      - author
  - type: table
    name: 이 분류
    filters:
      and:
        - category == this.file.name
    sort:
      - property: date
        direction: DESC
    order:
      - file.name
      - title
      - author
      - date
      - read
"""


# ---------- vault settings & maintenance ----------
# Merged into the vault's .obsidian on every export, key by key, so 원일's own settings stay and
# anything Obsidian rewrites while open is put back on the next run. Never replaces a whole file.

GRAPH_COLORS = {  # category -> RGB int; the rest stay default grey
    "ai-agents": 0x7C5CFF, "coding-tools": 0x2EA8FF, "llm-research": 0x00B894, "ml-engineering": 0x55EFC4,
    "design-ui": 0xFF7EB6, "3d-graphics": 0xFDCB6E, "video-animation": 0xE17055, "game-dev": 0xA3CB38,
    "content-growth": 0xF368E0, "business": 0xB2BEC3, "finance-crypto": 0xFFC312, "dev-infra": 0x0984E3,
    "security": 0xD63031, "productivity": 0x00CEC9, "learning-resources": 0x6C5CE7,
    "audio-music": 0x1DD1A1, "science-health": 0xFF9F43,
}
PROPERTY_TYPES = {"date": "date", "saved": "date", "read": "checkbox", "rating": "number", "media": "number",
                  "keywords": "multitext", "aliases": "aliases", "tags": "tags", "category": "text",
                  "author": "text", "author_name": "text", "summary": "text", "title": "text",
                  "url": "text", "cover": "text", "count": "number", "cssclasses": "multitext"}
SNIPPET = "x-bookmarks"
SNIPPET_CSS = """/* managed by xb export — edits are overwritten */
.x-home .markdown-preview-view, .x-home.markdown-preview-view { --file-line-width: 1100px; }
.x-home table { width: 100%; }
.x-home h1 { font-size: 1.9em; margin-bottom: .2em; }
.x-home .callout[data-callout="info"] { font-size: .95em; }
.bases-cards-item img { object-fit: cover; }
"""


def vault_root():
    for parent in [VAULT, *VAULT.parents]:
        if (parent / ".obsidian").is_dir():
            return parent
    return None


def merge_json(path, update):
    cur = {}
    if path.exists():
        try:
            cur = json.loads(path.read_text() or "{}")
        except ValueError:
            return 0  # half-written by Obsidian; try again next run rather than clobber it
    new = update(json.loads(json.dumps(cur)))
    if new == cur:
        return 0
    return write_if_changed(path, json.dumps(new, ensure_ascii=False, indent=2) + "\n")


def ensure_vault_config(rel):
    root = vault_root()
    if not root:
        return 0
    cfg = root / ".obsidian"
    n = 0

    def core(d):
        for k in ("bases", "properties", "graph", "backlink", "outgoing-link", "tag-pane", "global-search",
                  "file-explorer", "page-preview", "bookmarks", "outline", "file-recovery", "switcher"):
            d[k] = True
        return d

    def types(d):
        d.setdefault("types", {})
        for k, v in PROPERTY_TYPES.items():
            d["types"].setdefault(k, v)  # never override a type 원일 set by hand
        return d

    def graph(d):
        ours = {f'path:"{rel}" [category:{c}]' for c in GRAPH_COLORS}
        groups = [g for g in d.get("colorGroups", []) if g.get("query") not in ours]
        groups += [{"query": f'path:"{rel}" [category:{c}]', "color": {"a": 1, "rgb": rgb}}
                   for c, rgb in GRAPH_COLORS.items()]
        d["colorGroups"] = groups
        d.setdefault("showTags", False)
        d["hideUnresolved"] = True
        return d

    def appearance(d):
        snips = d.setdefault("enabledCssSnippets", [])
        if SNIPPET not in snips:
            snips.append(SNIPPET)
        return d

    def app(d):
        d.setdefault("alwaysUpdateLinks", True)
        d.setdefault("showUnsupportedFiles", False)
        d.setdefault("propertiesInDocument", "visible")
        d.setdefault("readableLineLength", True)
        return d

    def bookmarks(d):
        items = d.setdefault("items", [])
        if not any(i.get("path") == f"{rel}/Home.md" for i in items):
            items.insert(0, {"type": "file", "ctime": int(time.time() * 1000), "path": f"{rel}/Home.md",
                             "title": "X 북마크"})
        return d

    for name, fn in (("core-plugins.json", core), ("types.json", types), ("graph.json", graph),
                     ("appearance.json", appearance), ("app.json", app), ("bookmarks.json", bookmarks)):
        n += merge_json(cfg / name, fn)
    n += write_if_changed(cfg / "snippets" / f"{SNIPPET}.css", SNIPPET_CSS)
    return n


WIKILINK = re.compile(r"!?\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")


def vault_check():
    """Problems in the managed folder: unresolved links, orphan posts, notes without a category,
    and leftover .tmp files. Returns a list of short lines; empty means clean."""
    root = vault_root() or VAULT
    files = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".obsidian" not in p.parts}
    stems = {f.rsplit(".", 1)[0] for f in files} | {f.rsplit("/", 1)[-1].rsplit(".", 1)[0] for f in files}
    incoming, problems = {}, []
    for p in VAULT.rglob("*.md"):
        src = p.relative_to(VAULT).as_posix()
        text = p.read_text()
        for target in WIKILINK.findall(text):
            t = target.strip().rstrip("\\")
            base = t[:-3] if t.endswith(".md") else t
            full = f"{vault_rel(VAULT)}/{base}"
            if not ({base, full, t, f"{vault_rel(VAULT)}/{t}"} & (stems | files)):
                problems.append(f"unresolved [[{t}]] in {src}")
            incoming[base.rsplit("/", 1)[-1]] = incoming.get(base.rsplit("/", 1)[-1], 0) + 1
        if src.startswith("posts/") and not re.search(r"^category: \S+", text, re.M):
            problems.append(f"no category: {src}")
    for p in (VAULT / "posts").glob("*.md"):
        if not incoming.get(p.stem):
            problems.append(f"orphan: posts/{p.name}")
    problems += [f"leftover temp file: {p.relative_to(VAULT)}" for p in VAULT.rglob("*.tmp")]
    return problems


def obsidian_cli(*args):
    """Official Obsidian CLI, if 원일 has it switched on; None when unavailable."""
    exe = "/Applications/Obsidian.app/Contents/MacOS/obsidian"
    if not os.path.exists(exe):
        return None
    try:
        r = subprocess.run([exe, *args], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.TimeoutExpired):
        return None
    out = (r.stdout + r.stderr).strip()
    return None if r.returncode or "not enabled" in out else out


def cmd_check(args):
    problems = vault_check()
    print("\n".join(problems[:40]) if problems else "vault clean")
    if len(problems) > 40:
        print(f"... {len(problems) - 40} more")
    cli = obsidian_cli("unresolved", "total")
    print(f"obsidian cli: unresolved={cli}" if cli is not None else "obsidian cli: off (Settings > General > Command line interface)")
    if problems and args.strict:
        sys.exit(1)


def cmd_export(args):
    con = db()
    posts = VAULT / "posts"
    rel = vault_rel(VAULT)
    n = 0
    by_cat = {}
    rows = con.execute("SELECT * FROM tweets ORDER BY created_at DESC").fetchall()
    for r in rows:
        tags = json.loads(r["tags"] or "[]")
        cat = tags[0] if tags else "unsorted"
        name = f"{(r['created_at'] or '')[:10]}-{r['username']}-{r['id']}.md"
        path = posts / name
        by_cat.setdefault(cat, []).append((name[:-3], r))
        n += write_if_changed(path, post_note(r, path))
    # The 11-29 first export wrote posts flat in the vault folder; those copies are superseded by posts/.
    # Notes under posts/ are never deleted: the DB keeps every bookmark, and they may hold 원일's 메모.
    stale = [p for p in VAULT.glob("*.md") if GENERATED_POST.match(p.name) and (posts / p.name).exists()]
    for p in stale:
        p.unlink()

    n += write_if_changed(VAULT / BASE_FILE, base_yaml(f"{rel}/posts"))
    for cat, items in by_cat.items():
        ko = CATEGORY_KO.get(cat, cat)
        lines = ["---", f"aliases: [{yaml_str(ko)}]", "tags: [x-category]", f"count: {len(items)}", "---", "",
                 f"# {ko} ({len(items)})", "", f"![[{BASE_FILE}#이 분류]]", "", "## 전체 목록", ""]
        lines += [f"- [[posts/{stem}|{(r['summary'] or r['text'] or '')[:70].replace(chr(10), ' ')}]] — @{r['username']}"
                  for stem, r in items]
        n += write_if_changed(VAULT / "categories" / f"{cat}.md", "\n".join(lines) + "\n")

    # A category that lost all its posts (e.g. "unsorted" once everything is classified) leaves an orphan MOC.
    for p in (VAULT / "categories").glob("*.md"):
        if p.stem not in by_cat and "tags: [x-category]" in p.read_text():
            p.unlink()
            stale.append(p)
    last = con.execute("SELECT at, new FROM runs ORDER BY at DESC LIMIT 1").fetchone()
    done = sum(1 for r in rows if r["classified_at"])
    cats = sorted(by_cat.items(), key=lambda x: -len(x[1]))
    home = ["---", "cssclasses: [x-home]", "---", "",
            f"> [!info] 총 **{len(rows)}**개 · 분류 {done}개 · 마지막 수집 {last['at'][:16].replace('T', ' ') if last else '-'}"
            f" (새 글 {last['new'] if last else 0}개)",
            "> 매일 07:30·19:30 자동 수집. 터미널 검색: `xb search \"<질의>\"`",
            "", "## 분류", "", "| 분류 | 개수 |", "|---|---|"]
    home += [f"| [[categories/{c}\\|{CATEGORY_KO.get(c, c)}]] | {len(v)} |" for c, v in cats]
    home += ["", "## 최근 저장", "", f"![[{BASE_FILE}#최근 저장]]", "", "## 안 읽음", "", f"![[{BASE_FILE}#안 읽음]]", ""]
    n += write_if_changed(VAULT / "Home.md", "\n".join(home) + "\n")
    n += ensure_vault_config(rel)
    print(f"exported {n} changed file(s) to {VAULT} ({len(rows)} posts, {len(by_cat)} categories, removed {len(stale)})")


# ---------- search ----------

KO_SUFFIX = ("에서는", "으로는", "에서", "으로", "에게", "까지", "부터", "처럼", "하고", "해줘", "해서", "하는", "했던",
             "을", "를", "이", "가", "은", "는", "에", "로", "와", "과", "의", "도", "만", "랑")
STOPWORDS = {"the", "and", "for", "with", "this", "that", "how", "what", "about", "please", "make", "use",
             "지금", "이거", "그거", "저거", "너가", "너는", "그리고", "해줘", "해봐", "확인", "작업", "다시", "어떻게",
             "무슨", "뭐야", "하는", "있는", "없는", "같은", "관련", "정도", "진짜", "그냥", "직접", "알아서"}


def query_terms(q):
    out = []
    for t in re.findall(r"[0-9A-Za-z가-힣][0-9A-Za-z가-힣.+#_-]*", q.lower()):
        if re.search(r"[가-힣]", t) and len(t) > 2:
            for suf in KO_SUFFIX:
                if t.endswith(suf) and len(t) - len(suf) >= 2:
                    t = t[: -len(suf)]
                    break
        if len(t) >= 2 and t not in STOPWORDS and t not in out:
            out.append(t)
    return out[:12]


def rank(con, query):
    """[(hit_terms, score, row)] best first. Tags/keywords weigh more than raw text."""
    terms = query_terms(query)
    scored = []
    for r in con.execute("SELECT * FROM tweets"):
        fields = (
            (" ".join(json.loads(r["tags"] or "[]")).replace("-", " "), 4),
            (" ".join(json.loads(r["keywords"] or "[]")).lower(), 3),
            ((r["summary"] or "").lower(), 2),
            (((r["text"] or "") + " " + (r["username"] or "") + " " + (r["links"] or "")).lower(), 1),
        )
        score = hit = 0
        for t in terms:
            s = sum(w * min(v.count(t), 3) for v, w in fields)
            score += s
            hit += s > 0
        if score:
            scored.append((hit, score, r))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return terms, scored


def fmt_hit(r, width=120):
    tags = ",".join(json.loads(r["tags"] or "[]"))
    gist = r["summary"] or re.sub(r"\s+", " ", r["text"] or "")[:width]
    return f"{(r['created_at'] or '')[:10]} @{r['username']} [{tags}] {gist}\n  {r['url']}"


def db_ro():
    """Read-only connection for search paths (MCP, CLI search): no schema init, no writes."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def search_text(query, n=8):
    con = db_ro()
    try:
        _, scored = rank(con, query)
    finally:
        con.close()
    return "\n".join(fmt_hit(r) for _, _, r in scored[:n]) if scored else "no matching bookmarks"


def cmd_search(args):
    print(search_text(args.query, args.n))


# ---- hook-only matching (UserPromptSubmit). Nothing here is used by search_text / xb search / xb_search. ----

HOOK_STOPWORDS = STOPWORDS | {
    "도구", "검증", "요청", "결과", "요약", "호출", "연결", "메시지", "정리", "사용", "방법", "기능", "설정",
    "파일", "코드", "보내", "다른", "실행", "만들", "수정", "추가", "문제", "상태", "보고", "남은", "한번",
    "같은", "스레드", "이벤트", "세션", "답해", "짧게", "하지", "그것", "이것", "여기", "거기"}


def hook_terms(q):
    out = []
    for t in re.findall(r"[0-9A-Za-z가-힣][0-9A-Za-z가-힣.+#_-]*", q.lower()):
        t = t.rstrip(".-_")
        if re.search(r"[가-힣]", t) and len(t) > 2:
            for suf in KO_SUFFIX:
                if t.endswith(suf) and len(t) - len(suf) >= 2:
                    t = t[: -len(suf)]
                    break
        latin = not re.search(r"[가-힣]", t)
        if len(t) >= (3 if latin else 2) and t not in HOOK_STOPWORDS and t not in out:
            out.append(t)
    return out[:12]


# Korean spellings of names the bookmarks mostly write in English (and the reverse is not needed:
# summaries/keywords are already Korean).
KO_EN = {"옵시디언": "obsidian", "블렌더": "blender", "리모션": "remotion", "클로드": "claude", "코덱스": "codex",
         "유튜브": "youtube", "에이전트": "agent", "노션": "notion", "피그마": "figma", "커서": "cursor",
         "제미나이": "gemini", "깃허브": "github", "쇼츠": "shorts", "프롬프트": "prompt", "스레드": "threads",
         "트위터": "twitter", "파이썬": "python", "타입스크립트": "typescript", "리액트": "react"}


def _matcher(t):
    """Latin terms match whole words (plural allowed): "cto" must not hit "vector" or "factory".
    Korean terms match as substrings, because particles attach to the word."""
    if re.search(r"[가-힣]", t):
        en = next((e for k, e in KO_EN.items() if t.startswith(k)), None)
        if en:
            rx_en = re.compile(r"(?<![a-z0-9])" + en + r"(?:s|es)?(?![a-z0-9])")
            return lambda v: min(v.count(t) + len(rx_en.findall(v)), 3)
        return lambda v: min(v.count(t), 3)
    rx = re.compile(r"(?<![a-z0-9])" + re.escape(t) + r"(?:s|es)?(?![a-z0-9])")
    return lambda v: min(len(rx.findall(v)), 3)


def hook_rank(con, query):
    """(terms, [(hit_terms, score, row, matched_terms)], df) best first; df = document frequency per term.
    Tags/keywords weigh more than raw text."""
    terms = hook_terms(query)
    match = {t: _matcher(t) for t in terms}
    df = dict.fromkeys(terms, 0)
    scored = []
    for r in con.execute("SELECT * FROM tweets"):
        fields = (
            (" ".join(json.loads(r["tags"] or "[]")).replace("-", " "), 4),
            (" ".join(json.loads(r["keywords"] or "[]")).lower(), 3),
            ((r["summary"] or "").lower(), 2),
            (((r["text"] or "") + " " + (r["username"] or "") + " " + (r["links"] or "")).lower(), 1),
        )
        score, matched = 0, {}
        for t in terms:
            sc = sum(w * match[t](v) for v, w in fields)
            if sc:
                score += sc
                matched[t] = sc
                df[t] += 1
        if score:
            scored.append((len(matched), score, r, matched))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return terms, scored, df


def hook_hits(con, prompt):
    """Bookmarks worth injecting. Words are weighted by rarity (idf) so common ones (도구, agent, claude)
    cannot carry a match alone, and the matched words must cover a fair share of the prompt, so one
    stray name in a long operational message does not pull in a post (11-30: an ACP relay prompt did)."""
    terms, scored, df = hook_rank(con, prompt)
    n = max(con.execute("SELECT count(*) FROM tweets").fetchone()[0], 1)
    idf = {t: math.log(n / max(d, 1)) for t, d in df.items()}
    total = sum(idf.values()) or 1
    need = 1 if len(terms) <= 2 else 2
    out = []
    for hit, score, r, matched in scored:
        m_idf = sum(idf[t] for t in matched)
        if (hit >= need and any(idf[t] >= 2.0 for t in matched) and m_idf >= 6.0
                and m_idf / total >= 0.2):
            out.append((sum(idf[t] * min(sc, 6) for t, sc in matched.items()), r))
    out.sort(key=lambda x: x[0], reverse=True)
    # How many: no fixed count. Keep posts whose weight is close to the best one, so a clear single
    # match attaches one post and several equally strong ones attach several; HOOK_MAX bounds context.
    keep = [x for x in out if x[0] >= HOOK_RELATIVE * out[0][0]][:HOOK_MAX] if out else []
    hook_hits.last = {"terms": len(terms), "passed": len(out), "kept": len(keep),
                      "weights": [round(w, 1) for w, _ in out[:HOOK_MAX + 2]]}
    return [r for _, r in keep]


HOOK_RELATIVE = float(os.environ.get("XB_HOOK_RELATIVE", "0.5"))  # share of the best weight a post must reach
HOOK_MAX = int(os.environ.get("XB_HOOK_MAX", "5"))
HOOK_LOG = DATA / "hook_log.jsonl"  # local only; ids and counts, never the prompt text


def log_hook(hits):
    try:
        rec = {"at": dt.datetime.now().isoformat(timespec="seconds"), **getattr(hook_hits, "last", {}),
               "ids": [r["id"] for r in hits]}
        with open(HOOK_LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")
    except OSError:
        pass


def cmd_hook(args):
    """UserPromptSubmit hook (same JSON on both CLIs that run it): add the relevant bookmarks, if any.
    Silent unless the match is solid, and never blocks or fails the prompt."""
    try:
        prompt = json.load(sys.stdin).get("prompt", "") or ""
        if len(prompt.strip()) < 6 or prompt.lstrip().startswith("<") or not DB.exists():
            return
        con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
        con.row_factory = sqlite3.Row
        hook_hits.last = {}
        hits = hook_hits(con, prompt)
        log_hook(hits)
        if not hits:
            return
        ctx = ("X 북마크 DB에서 이 지시와 관련된 글 (참고용, `xb search`로 더 찾기):\n"
               + "\n".join(fmt_hit(r, 90) for r in hits))
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ctx}},
                         ensure_ascii=False))
    except Exception:
        return


# ---------- MCP server (stdio, read-only) ----------

MCP_TOOL = {
    "name": "xb_search",
    "description": ("Search 원일's saved X bookmarks (local knowledge DB, ~350 posts on AI agents, coding tools, "
                    "content growth, video, 3D, design). Call it before starting a task to find relevant prior "
                    "research. Korean or English queries. Returns one line per post: date, author, tags, Korean "
                    "summary, URL."),
    "inputSchema": {"type": "object", "properties": {
        "query": {"type": "string", "description": "keywords, e.g. 'agent memory' or '블렌더 애니메이션'"},
        "n": {"type": "integer", "description": "max results (default 8, max 20)"}},
        "required": ["query"]},
}


def cmd_mcp(args):
    def send(obj):
        sys.stdout.write(json.dumps(obj, ensure_ascii=False) + "\n")
        sys.stdout.flush()

    for line in sys.stdin:
        try:
            msg = json.loads(line)
        except ValueError:
            continue
        mid, method = msg.get("id"), msg.get("method")
        if mid is None:
            continue  # notification
        if method == "initialize":
            ver = (msg.get("params") or {}).get("protocolVersion") or "2025-06-18"
            send({"jsonrpc": "2.0", "id": mid, "result": {
                "protocolVersion": ver, "capabilities": {"tools": {}},
                "serverInfo": {"name": "xb", "version": "1.0"}}})
        elif method == "tools/list":
            send({"jsonrpc": "2.0", "id": mid, "result": {"tools": [MCP_TOOL]}})
        elif method == "tools/call":
            p = msg.get("params") or {}
            a = p.get("arguments") or {}
            if p.get("name") != "xb_search" or not str(a.get("query", "")).strip():
                send({"jsonrpc": "2.0", "id": mid, "result": {
                    "isError": True, "content": [{"type": "text", "text": "xb_search needs a query"}]}})
                continue
            try:
                text = search_text(str(a["query"]), max(1, min(int(a.get("n") or 8), 20)))
                send({"jsonrpc": "2.0", "id": mid, "result": {"content": [{"type": "text", "text": text}]}})
            except Exception as e:
                send({"jsonrpc": "2.0", "id": mid, "result": {
                    "isError": True, "content": [{"type": "text", "text": f"search failed: {e}"}]}})
        elif method == "ping":
            send({"jsonrpc": "2.0", "id": mid, "result": {}})
        else:
            send({"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"unknown method {method}"}})


def tag_counts(con):
    c = {}
    for (tg,) in con.execute("SELECT tags FROM tweets WHERE tags IS NOT NULL"):
        for t in json.loads(tg)[1:]:  # skip the category
            c[t] = c.get(t, 0) + 1
    return c


def known_tags(con):
    # Only tags already used twice: specific enough to steer synonyms, too few to anchor everything.
    return sorted(t for t, n in tag_counts(con).items() if n >= 2)[:150]


def cmd_tags(args):
    con = db()
    if args.normalize:
        n = 0
        for r in con.execute("SELECT id, tags FROM tweets WHERE tags IS NOT NULL").fetchall():
            old = json.loads(r["tags"])
            new = normalize_tags(old[0], old[1:]) if old else old
            if new != old:
                con.execute("UPDATE tweets SET tags=? WHERE id=?", (json.dumps(new), r["id"]))
                n += 1
        con.commit()
        print(f"normalized tags in {n} post(s)")
        return
    if args.merge:
        old, new = args.merge
        n = 0
        for r in con.execute("SELECT id, tags FROM tweets WHERE tags LIKE ?", (f'%"{old}"%',)).fetchall():
            tags = json.loads(r["tags"])
            tags = list(dict.fromkeys(new if t == old else t for t in tags))
            con.execute("UPDATE tweets SET tags=? WHERE id=?", (json.dumps(tags), r["id"]))
            n += 1
        con.commit()
        print(f"merged {old} -> {new} in {n} post(s); run `xb export` to refresh notes")
        return
    cats = {}
    for (tg,) in con.execute("SELECT tags FROM tweets WHERE tags IS NOT NULL"):
        cats[json.loads(tg)[0]] = cats.get(json.loads(tg)[0], 0) + 1
    print("categories: " + ", ".join(f"{k} {v}" for k, v in sorted(cats.items(), key=lambda x: -x[1])))
    tc = sorted(tag_counts(con).items(), key=lambda x: -x[1])
    print(f"tags ({len(tc)}): " + ", ".join(f"{k} {v}" for k, v in tc[: args.n]))


def cmd_hook_review(args):
    """What the hook did in real use: how often it attached, how many, and how close the cut was.
    The numbers to retune HOOK_RELATIVE / HOOK_MAX and the gate from, instead of guessing."""
    if not HOOK_LOG.exists():
        print("no hook activity logged yet"); return
    rows = [json.loads(l) for l in HOOK_LOG.read_text().splitlines() if l.strip()][-args.n:]
    if not rows:
        print("no hook activity logged yet"); return
    fired = [r for r in rows if r.get("kept")]
    sizes = {}
    for r in fired:
        sizes[r["kept"]] = sizes.get(r["kept"], 0) + 1
    cut = sum(1 for r in fired if r.get("passed", 0) > r["kept"])
    seen = {}
    for r in fired:
        for i in r["ids"]:
            seen[i] = seen.get(i, 0) + 1
    print(f"prompts {len(rows)}, attached on {len(fired)} ({100 * len(fired) // len(rows)}%), "
          f"count distribution {dict(sorted(sizes.items()))}, trimmed by relative cut {cut}")
    repeat = sorted(((n, i) for i, n in seen.items() if n >= 3), reverse=True)[:5]
    if repeat:
        con = db_ro()
        for n, i in repeat:
            r = con.execute("SELECT username, summary FROM tweets WHERE id=?", (i,)).fetchone()
            print(f"  attached {n}x: @{r['username'] if r else '?'} {(r['summary'] if r else '')[:60]}")


def cmd_stats(args):
    con = db()
    total, done = con.execute("SELECT count(*), count(classified_at) FROM tweets").fetchone()
    last = con.execute("SELECT * FROM runs ORDER BY at DESC LIMIT 1").fetchone()
    print(f"total {total}, classified {done}, last run {dict(last) if last else None}")


def cmd_daily(args):
    cmd_fetch(argparse.Namespace(full=False))
    try:
        cmd_classify(argparse.Namespace(all=False, limit=0))
    except urllib.error.URLError as e:
        print(f"ollama unavailable, classification deferred: {e}", file=sys.stderr)
    cmd_export(args)
    problems = vault_check()
    print(f"vault check: {len(problems)} problem(s)" + (": " + "; ".join(problems[:5]) if problems else ""))
    try:
        cmd_hook_review(argparse.Namespace(n=500))
    except Exception as e:  # the review is a report; it never fails the sync
        print(f"hook review skipped: {e}", file=sys.stderr)


def single_run():
    """Writers (fetch/classify/export/daily) take an exclusive lock; a second one exits at once.
    Two classifiers once ran over the same queue (launchd 19:30 + a manual full run)."""
    DATA.mkdir(parents=True, exist_ok=True)
    fh = open(DATA / "xb.lock", "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("another xb run is in progress; skipping")
    return fh


def main():
    p = argparse.ArgumentParser(prog="xb")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("fetch"); s.add_argument("--full", action="store_true", help="walk every page"); s.set_defaults(f=cmd_fetch)
    s = sub.add_parser("import"); s.add_argument("file"); s.set_defaults(f=cmd_import)
    s = sub.add_parser("classify"); s.add_argument("--all", action="store_true"); s.add_argument("--limit", type=int, default=0); s.set_defaults(f=cmd_classify)
    s = sub.add_parser("export"); s.set_defaults(f=cmd_export)
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("-n", type=int, default=8); s.set_defaults(f=cmd_search)
    s = sub.add_parser("stats"); s.set_defaults(f=cmd_stats)
    s = sub.add_parser("hook", help="UserPromptSubmit hook: reads hook JSON on stdin"); s.set_defaults(f=cmd_hook)
    s = sub.add_parser("hook-review", help="summarize what the hook attached in real use")
    s.add_argument("-n", type=int, default=500); s.set_defaults(f=cmd_hook_review)
    s = sub.add_parser("mcp", help="stdio MCP server exposing xb_search"); s.set_defaults(f=cmd_mcp)
    s = sub.add_parser("check", help="vault health: unresolved links, orphans, missing categories")
    s.add_argument("--strict", action="store_true"); s.set_defaults(f=cmd_check)
    s = sub.add_parser("tags", help="category/tag counts, or --merge OLD NEW")
    s.add_argument("--merge", nargs=2, metavar=("OLD", "NEW")); s.add_argument("--normalize", action="store_true"); s.add_argument("-n", type=int, default=60); s.set_defaults(f=cmd_tags)
    s = sub.add_parser("daily"); s.set_defaults(f=cmd_daily)
    a = p.parse_args()
    if a.cmd in ("fetch", "import", "classify", "export", "daily") or (a.cmd == "tags" and (a.merge or a.normalize)):
        _lock = single_run()  # noqa: F841 — held until exit
    a.f(a)


if __name__ == "__main__":
    main()
