"""Add digest-matched final audits to the production Opus examples and rolling agreement."""

import hashlib
import json
from pathlib import Path

import cv2

from improvement_log import ARCHIVE, KIT, atomic, digest, read, records

DYNAMIC = KIT / "gates/anchors/finals.json"


def audits():
    """Receipts to consider: operative terminal measurements, then published final audits."""
    roots = {
        path.parent.parent for path in ARCHIVE.glob("*/gates/final_fable_audit.json")
    }
    roots.update(Path(r["folder"]) for r in records() if r["source"] == "audit")
    # Diagnostic terminal cuts contribute scored picture anchors without
    # becoming approved production submissions or numerical Opus scores.
    measurements = {Path(r["ref"]) for r in records() if r["source"] == "operative_measurement"}
    return [(path, "measured") for path in sorted(measurements)] + [
        (folder / "gates/final_fable_audit.json", "reviewed") for folder in sorted(roots)
    ]


def anchor(path, done):
    """The anchor row for one finished audit. Raises when its movie or review cannot be matched."""
    audit = read(path)
    if audit["status"] != done:
        return None
    reviewer = path.stem.split("_")[1]
    if reviewer != "fable":
        # The anchors and the rolling agreement are on Fable's scale. A receipt from another
        # reviewer (measurement_astra.json) has no <tag>_review_fable.json to read.
        raise ValueError(f"reviewed by {reviewer}; only Fable audits are anchored")
    folder, gates, tag = path.parent.parent, path.parent, audit["tag"]
    movie = folder / (tag + ".mp4")
    sha = digest(movie)
    if sha != audit["movie_sha256"]:
        raise ValueError(f"final audit movie changed: {movie}")
    fable = read(gates / (tag + "_review_fable.json"))
    pair = gates / (tag + "_review_opus.json")
    opus = read(pair) if pair.is_file() else {}
    with movie.open("rb") as stream:
        md5 = hashlib.file_digest(stream, "md5").hexdigest()
    if (
        fable.get("_md5") != md5
        or fable.get("error")
        or audit["score"] != fable.get("final")
    ):
        raise ValueError(f"review/movie mismatch: {movie}")
    cap = cv2.VideoCapture(str(movie))
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    cap.release()
    if n < 2:
        raise ValueError(f"unreadable final: {movie}")
    frames = list(
        dict.fromkeys(
            [
                int(p["frame"])
                for p in fable.get("p0", []) + fable.get("p1", [])
                if 0 <= p["frame"] < n
            ]
            + [round(i * (n - 1) / 5) for i in range(6)]
        )
    )[:6]
    picture = fable.get("picture_axes", {})
    axes = [(name, item["score"], item["evidence"]) for name, item in picture.items()]
    if not axes:
        axes = [
            (name, fable["scores"][field])
            for name, field in [
                ("anatomy", "anatomy"),
                ("camera_motion", "motion"),
                ("hook", "hook"),
            ]
        ]
    measured = done == "measured"
    return dict(
        movie=str(movie),
        sha256=sha,
        sheet="final_" + sha + ".jpg",
        frames=frames,
        axes=axes,
        scope="Operative terminal measurement"
        if measured
        else audit.get("scope", "Fable final; only the listed picture axes were scored"),
        opus=opus.get("final")
        if opus.get("_md5") == md5 and not opus.get("error")
        else None,
        fable=fable["final"],
        audited_at=path.stat().st_mtime
        if measured
        else audit.get("reviewed_at") or path.stat().st_mtime,
    )


def update():
    """Returns anchors, agreeing pairs, window, whether agreement fell, and the audits left out with the reason."""
    rows = read(DYNAMIC) if DYNAMIC.is_file() else []
    skipped = []
    for path, done in audits():
        try:
            row = anchor(path, done)
        except (OSError, ValueError, KeyError) as problem:
            skipped.append(f"{path.parent.parent.name}: {problem}".replace("\n", " "))
            continue
        if row:
            rows = [r for r in rows if r["sha256"] != row["sha256"]] + [row]
    rows.sort(key=lambda r: (r["audited_at"], r["sha256"]))
    unique = {r["sha256"]: r for r in rows}
    atomic(
        DYNAMIC, json.dumps(list(unique.values()), indent=2, ensure_ascii=False) + "\n"
    )
    # The previous blind holdout contained 14 films, seven within half a point.
    # Replace its oldest observations as new audited pairs enter the same window.
    baseline = [r["within_half"] for r in read(KIT / "gates/anchors/agreement.json")]
    scores = baseline + [
        abs(r["opus"] - r["fable"]) <= 0.5
        for r in unique.values()
        if r["opus"] is not None
    ]
    window = len(baseline)
    current = sum(scores[-window:]) / window
    prior = max(sum(baseline), sum(scores[-window - 1 : -1])) / window
    return len(unique), sum(scores[-window:]), window, current < prior, skipped


SHEET_FIXTURES = KIT / "gates/sheet_defects_fixtures.json"
# class id -> (metric, a miss is a value below (floor) or above (ceiling) the limit)
SHEET_CLASSES = {
    "body-part-not-recognisable": ("recognisable", "floor"),
    "black-void-inside-subject": ("void", "ceiling"),
    "instrument-floats-or-backs-out": ("floating_mm", "ceiling"),
    "blood-not-visible": ("blood", "floor"),
}


def sheet_calibrate(measure=None):
    """Set each sheet_defects limit between its rejected fixtures and the approved masters: every bad fixture must fail and every master pass.
    A metric whose ranges overlap is recorded as unseparated and does not block (the limit is left open); the nightly lists it."""
    import sys
    sys.path.insert(0, str(KIT / "gates"))
    import sheet_defects as sd
    def default(f):
        row = sd.measure(f["movie"], composer=f.get("composer"))
        if row["blood"] is None and f.get("incision"):      # a master kept without its plan: the cut is under way after the first second
            row["blood"] = sd.blood(sd.decode(f["movie"]), 1.0)
        return row
    measure = measure or default
    spec = read(SHEET_FIXTURES)
    rows = {"bad": [], "good": []}
    for side in rows:
        for f in spec[side]:
            if not Path(f["movie"]).is_file():
                continue
            row = measure(f)
            if not f.get("incision", True):
                row["blood"] = None
            rows[side].append((f, row))
    limits, report = dict(sd.DEFAULT), {}
    for key, (metric, kind) in SHEET_CLASSES.items():
        bad = [r[metric] for f, r in rows["bad"] if key in f.get("classes", []) and r.get(metric) is not None]
        good = [r[metric] for f, r in rows["good"] if r.get(metric) is not None]
        if not bad or not good:
            report[key] = dict(status="unmeasured", bad=bad, good=good)
            continue
        if kind == "floor":
            separated, limit = max(bad) < min(good), (max(bad) + min(good)) / 2
        else:
            separated, limit = min(bad) > max(good), (min(bad) + max(good)) / 2
        report[key] = dict(status="separated" if separated else "unseparated", bad=[round(v, 4) for v in bad], good=[round(v, 4) for v in good])
        if separated:
            limits[metric] = round(limit, 4)
            report[key]["limit"] = limits[metric]
    atomic(sd.LIMITS, json.dumps(dict(limits, classes=report), indent=1) + "\n")
    return report
