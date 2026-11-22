"""Anatomy window used by the channel playbook: publish day and the next Pacific day."""

import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]


def collect(channel, analytics, entries, now):
    rows = []
    for r in entries:
        if r.get("channel") != channel or r.get("state") != "published":
            continue
        at = dt.datetime.fromisoformat(r["publish_at"])
        if now - at < dt.timedelta(hours=48):
            continue
        day = at.astimezone(ZoneInfo("America/Los_Angeles")).date()
        last = day + dt.timedelta(days=1)
        result = (
            analytics.reports()
            .query(
                ids="channel==MINE",
                startDate=str(day),
                endDate=str(last),
                filters="video==" + r["video_id"],
                metrics="views,engagedViews,averageViewPercentage,subscribersGained,subscribersLost",
            )
            .execute()
        )
        if not result.get("rows"):
            continue
        values = dict(
            zip(
                (col["name"] for col in result["columnHeaders"]),
                result["rows"][0],
                strict=True,
            )
        )
        rows.append(
            dict(
                video_id=r["video_id"],
                start=str(day),
                end=str(last),
                published_at=at.isoformat(),
                **values,
            )
        )
    return rows


def run():
    work = Path(
        os.environ.get(
            "ANAT_EPISODES", "/Users/isaac/projects/verdict-kr/work/episodes"
        )
    ).parent
    ledger = Path(os.environ.get("FACTORY_LEDGER", work / "upload/ledger.json"))
    entries = json.loads(ledger.read_text())["entries"] if ledger.is_file() else []
    now = dt.datetime.now(dt.timezone.utc)
    if not any(
        r.get("channel") == "anatomy"
        and r.get("state") in ("published", "scheduled")
        and now - dt.datetime.fromisoformat(r["publish_at"]) >= dt.timedelta(hours=48)
        for r in entries
    ):
        return
    spec = importlib.util.spec_from_file_location(
        "channel_queue", ROOT / "factory/ops/queue.py"
    )
    queue = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(queue)
    from googleapiclient.discovery import build

    creds = queue.credentials("anatomy")
    if not creds:
        raise RuntimeError("anatomy channel analytics credentials unavailable")
    scheduled = {
        r["video_id"]: r
        for r in entries
        if r.get("channel") == "anatomy"
        and r.get("state") == "scheduled"
        and now - dt.datetime.fromisoformat(r["publish_at"]) >= dt.timedelta(hours=48)
    }
    if scheduled:
        yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
        ids = list(scheduled)
        for i in range(0, len(ids), 50):
            response = (
                yt.videos()
                .list(id=",".join(ids[i : i + 50]), part="status,snippet")
                .execute()
            )
            for video in response.get("items", []):
                if video["status"]["privacyStatus"] == "public":
                    scheduled[video["id"]].update(
                        state="published", publish_at=video["snippet"]["publishedAt"]
                    )
    reports = collect(
        "anatomy", build("youtubeAnalytics", "v2", credentials=creds), entries, now
    )
    folder = Path(os.environ.get("ANAT_ANALYTICS", work / "channel/analytics/daily"))
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / f"api_{now.date()}_anatomy_48h.json"
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as stream:
        json.dump({"first_48h": reports}, stream)
    os.replace(stream.name, path)
