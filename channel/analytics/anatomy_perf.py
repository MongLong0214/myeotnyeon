"""Body Inside per-video performance from the newest analytics pull. Standard library only.

load() returns every channel video joined to its analytics row, or raises Unusable.
A missing, old, failed or incomplete pull is a failure here, never an empty result.

  python anatomy_perf.py [daily_dir]    print the report lines; exit 1 when the data is unusable
"""

import datetime as dt
import json
import os
import sys
from pathlib import Path

DAILY = Path(
    os.environ.get(
        "ANAT_ANALYTICS", "/Users/isaac/projects/verdict-kr/work/channel/analytics/daily"
    )
)
MAX_PULL_AGE_H = 13  # ai.myeotnyeon.analytics-pull runs every 6 h; two missed runs fail
MAX_LAG_DAYS = 4  # YouTube Analytics trailed the pull by 3 days on 2026-11-28
ENGAGED_LINE = 0.5  # channel KPI recorded 2026-11-15: engaged views / views >= 50%


class Unusable(RuntimeError):
    pass


def table(data, name, need):
    block = data.get(name)
    if not isinstance(block, dict) or "columnHeaders" not in block:
        reason = block.get("error", "no table") if isinstance(block, dict) else "absent"
        raise Unusable(f"{name}: {str(reason)[:160]}")
    cols = [c["name"] for c in block["columnHeaders"]]
    missing = [c for c in need if c not in cols]
    if missing:
        raise Unusable(f"{name}: pull has no {', '.join(missing)} column")
    return [dict(zip(cols, row)) for row in block.get("rows", [])]


def load(daily=None, now=None):
    daily = Path(daily or DAILY)
    now = now or dt.datetime.now(dt.timezone.utc)
    files = sorted(daily.glob("api_*_anatomy.json"))
    if not files:
        raise Unusable(f"no api_*_anatomy.json in {daily}")
    path = files[-1]
    pulled = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.timezone.utc)
    age_h = (now - pulled).total_seconds() / 3600
    if age_h > MAX_PULL_AGE_H:
        raise Unusable(
            f"{path.name} is {age_h:.0f} h old (limit {MAX_PULL_AGE_H} h); "
            "check ai.myeotnyeon.analytics-pull and channel/analytics/pull.log"
        )
    try:
        data = json.loads(path.read_text())
    except ValueError as ex:
        raise Unusable(f"{path.name}: not JSON ({ex})") from None
    per = {
        r["video"]: r
        for r in table(
            data,
            "per_video",
            ("views", "averageViewDuration", "averageViewPercentage", "subscribersGained", "subscribersLost"),
        )
    }
    swipe = {r["video"]: r for r in table(data, "shorts_swipe", ("views", "engagedViews"))}
    days = table(data, "daily", ("day",))
    listed = data.get("videos")
    if not isinstance(listed, list) or not listed:
        reason = listed.get("error", "empty") if isinstance(listed, dict) else "absent"
        raise Unusable(f"videos: channel video list {str(reason)[:160]}")
    through = max((r["day"] for r in days), default=None)
    public = [v for v in listed if v["privacy"] == "public"]
    waited = [
        v
        for v in public
        if (now - dt.datetime.fromisoformat(v["publish_at"].replace("Z", "+00:00"))).days >= MAX_LAG_DAYS
    ]
    if waited and (
        through is None
        or (pulled.date() - dt.date.fromisoformat(through)).days > MAX_LAG_DAYS
    ):
        raise Unusable(
            f"{path.name}: analytics ends {through or 'nowhere'}, more than {MAX_LAG_DAYS} days before the pull"
        )
    rows = []
    for v in sorted(listed, key=lambda v: v["publish_at"]):
        row = dict(v, measured=False)
        a, s = per.get(v["id"]), swipe.get(v["id"])
        if a and s and a["views"]:
            row.update(
                measured=True,
                views=a["views"],
                engaged_views=s["engagedViews"],
                engaged_share=s["engagedViews"] / s["views"] if s["views"] else None,
                avg_view_pct=a["averageViewPercentage"],
                avg_view_s=a["averageViewDuration"],
                subs_gained=a["subscribersGained"],
                subs_lost=a["subscribersLost"],
                subs_per_1k=1000 * (a["subscribersGained"] - a["subscribersLost"]) / a["views"],
                likes=a.get("likes"),
                shares=a.get("shares"),
                comments=a.get("comments"),
            )
        elif v in public and through and v["publish_at"][:10] < through:
            raise Unusable(
                f"{path.name}: {v['id']} has been public since {v['publish_at'][:10]} "
                f"and analytics runs to {through}, but it has no row"
            )
        rows.append(row)
    return dict(file=path.name, pulled_at=pulled.isoformat(timespec="minutes"), through=through, videos=rows)


def lines(perf):
    """The audience section of the nightly log: one line per video, then what the numbers single out."""
    public = [v for v in perf["videos"] if v["privacy"] == "public"]
    meas = [v for v in public if v["measured"]]
    out = [
        f"Audience: analytics through {perf['through']} ({perf['file']}), "
        f"{len(meas)} of {len(public)} public videos measured."
    ]
    for v in public:
        head = f"- {v['id']} {v['title'][:28]} {v['duration_s']} s: "
        if v["measured"]:
            out.append(
                head
                + f"{v['views']} views ({v['views_now']} now), engaged {v['engaged_share']:.1%}, "
                f"viewed {v['avg_view_pct']:.1f}%, subscribers {v['subs_gained'] - v['subs_lost']:+d} "
                f"({v['subs_per_1k']:.2f} per 1k views)."
            )
        else:
            out.append(
                head + f"{v['views_now']} views now, public since {v['publish_at'][:10]}, not in analytics yet."
            )
    if not meas:
        return out
    eng = [v["engaged_share"] for v in meas]
    pct = [v["avg_view_pct"] for v in meas]
    note = f"n={len(meas)}: engaged {min(eng):.1%}-{max(eng):.1%}, viewed {min(pct):.1f}-{max(pct):.1f}%."
    if max(eng) < ENGAGED_LINE:
        note += f" Every video is under the {ENGAGED_LINE:.0%} engaged line: change only the opening next."
    elif len(meas) > 1:
        low = min(meas, key=lambda v: v["engaged_share"])
        note += f" Lowest engaged share: {low['id']}."
    if len(meas) > 1:
        top = max(meas, key=lambda v: v["avg_view_pct"])
        note += f" Most watched through: {top['id']} ({top['duration_s']} s)."
    out.append(note)
    return out


if __name__ == "__main__":
    try:
        print("\n".join(lines(load(*sys.argv[1:2]))))
    except Unusable as ex:
        sys.exit(f"ANALYTICS FAILURE: {ex}")
