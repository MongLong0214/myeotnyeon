#!/usr/bin/env python3
"""X bookmark knowledge DB: fetch, classify (local Ollama), export to Obsidian, search.

Data never lives in the repo: DB and raw pages go to $XB_DATA (default
research/x_bookmarks/, which is gitignored), notes go to $XB_VAULT.
Credentials are read from and rotated in the macOS keychain (myeotnyeon.x.*).
Bookmark text is only ever sent to the local Ollama server.
"""
import argparse
import base64
import datetime as dt
import json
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
MODEL = os.environ.get("XB_MODEL", "qwen3:14b")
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

PROMPT = """You categorise a saved X (Twitter) post for a personal knowledge base.
Return JSON only: {{"tags": [...], "summary": "...", "keywords": [...]}}
- tags: 1-4 lowercase kebab-case English topic tags. Reuse existing tags when they fit: {existing}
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
        existing = sorted({t for (tg,) in con.execute("SELECT tags FROM tweets WHERE tags IS NOT NULL")
                           for t in json.loads(tg)})
        try:
            out = ollama(PROMPT.format(existing=", ".join(existing[:80]) or "(none yet)",
                                       username=r["username"], links=r["links"], text=r["text"][:6000]))
        except Exception as e:  # keep going; unclassified rows retry next run
            print(f"{r['id']}: classify failed: {e}", file=sys.stderr)
            continue
        tags = [re.sub(r"[^a-z0-9-]", "", str(t).lower().replace(" ", "-"))[:40] for t in out.get("tags", [])]
        tags = [t for t in tags if t][:4]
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


def cmd_export(args):
    con = db()
    VAULT.mkdir(parents=True, exist_ok=True)
    n = 0
    for r in con.execute("SELECT * FROM tweets"):
        tags = json.loads(r["tags"] or "[]")
        media = json.loads(r["media"] or "[]")
        links = json.loads(r["links"] or "[]")
        date = (r["created_at"] or "")[:10]
        lines = [
            "---",
            f"id: {yaml_str(r['id'])}",
            f"author: {yaml_str('@' + (r['username'] or ''))}",
            f"name: {yaml_str(r['name'])}",
            f"date: {date}",
            f"url: {r['url']}",
            "tags: [" + ", ".join(["x-bookmark"] + tags) + "]",
            f"summary: {yaml_str(r['summary'])}",
            f"keywords: {json.dumps(json.loads(r['keywords'] or '[]'), ensure_ascii=False)}",
            "---",
            "",
            f"> {r['summary']}" if r["summary"] else "",
            "",
            r["text"] or "",
            "",
            f"[원문]({r['url']}) · @{r['username']} · {date}",
        ]
        if links:
            lines += ["", "## Links"] + [f"- {u}" for u in links]
        if media:
            lines += ["", "## Media"] + [f"- {m['type']}: {m['url']}" for m in media if m.get("url")]
        path = VAULT / f"{date}-{r['username']}-{r['id']}.md"
        body = "\n".join(lines) + "\n"
        if not path.exists() or path.read_text() != body:
            path.write_text(body)
            n += 1
    print(f"exported {n} changed note(s) to {VAULT}")


# ---------- search ----------

def cmd_search(args):
    con = db()
    terms = [t.lower() for t in args.query.split() if t.strip()]
    scored = []
    for r in con.execute("SELECT * FROM tweets"):
        fields = {
            "tags": (" ".join(json.loads(r["tags"] or "[]")).replace("-", " "), 4),
            "keywords": (" ".join(json.loads(r["keywords"] or "[]")), 3),
            "summary": (r["summary"] or "", 2),
            "text": ((r["text"] or "") + " " + (r["username"] or "") + " " + (r["links"] or ""), 1),
        }
        score = 0
        hit_terms = 0
        for t in terms:
            s = sum(w * min(v.lower().count(t), 3) for v, w in fields.values())
            score += s
            hit_terms += s > 0
        if score:
            scored.append((hit_terms, score, r))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    if not scored:
        print("no matching bookmarks")
        return
    for _, _, r in scored[: args.n]:
        tags = ",".join(json.loads(r["tags"] or "[]"))
        gist = r["summary"] or re.sub(r"\s+", " ", r["text"] or "")[:120]
        print(f"{(r['created_at'] or '')[:10]} @{r['username']} [{tags}] {gist}\n  {r['url']}")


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


def main():
    p = argparse.ArgumentParser(prog="xb")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("fetch"); s.add_argument("--full", action="store_true", help="walk every page"); s.set_defaults(f=cmd_fetch)
    s = sub.add_parser("import"); s.add_argument("file"); s.set_defaults(f=cmd_import)
    s = sub.add_parser("classify"); s.add_argument("--all", action="store_true"); s.add_argument("--limit", type=int, default=0); s.set_defaults(f=cmd_classify)
    s = sub.add_parser("export"); s.set_defaults(f=cmd_export)
    s = sub.add_parser("search"); s.add_argument("query"); s.add_argument("-n", type=int, default=8); s.set_defaults(f=cmd_search)
    s = sub.add_parser("stats"); s.set_defaults(f=cmd_stats)
    s = sub.add_parser("daily"); s.set_defaults(f=cmd_daily)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
