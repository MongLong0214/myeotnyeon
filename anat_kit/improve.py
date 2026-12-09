"""Capture one anatomy finding or run the nightly classify, escalate and calibrate loop."""

import argparse
import os
import re
import shutil
import subprocess
import signal
import tempfile
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import yaml

from improvement_log import (
    ARCHIVE,
    FACTORY,
    KIT,
    append,
    atomic,
    digest,
    finding,
    locked,
    read,
    records,
    store,
)

REGISTRY = KIT / "defects.yaml"
FIXTURES = KIT / "gates/fixtures"
FIXTURE_ARCHIVE = Path(
    os.environ.get("ANAT_FIXTURE_ARCHIVE", ARCHIVE.parent / "fixture_media/anat_kit")
)
STOP = set(
    "a an the at by in out over from of on or and with to as it is when this has too appears frame frames still shot shows visible the fix".split()
)


def words(s):
    return set(re.findall(r"[^\W\d_]{3,}", s.lower())) - STOP


def match(row, classes, known):
    if row.get("classes"):
        if any(c not in classes for c in row["classes"]):
            raise ValueError(f"unknown class for {row['ref']}: {row['classes']}")
        return row["classes"]
    description = row["description"].lower().strip()
    if description in known:
        return known[description]
    for key, entry in classes.items():
        if (
            key in description
            or entry.get("enforcement", {}).get("check") == description.split(" ", 1)[0]
        ):
            return [key]
        if any(phrase in description for phrase in entry.get("match", [])):
            return [key]
    description_words = words(description)
    overlaps = []
    for key, entry in classes.items():
        title = words(key)
        if len(title & description_words) >= 2 and title <= description_words:
            overlaps.append((len(title), key))
    if overlaps:
        return [max(overlaps)[1]]
    return []


def evidence(row, key, still_only=False, expected=None):
    """Cut the cited bad still, sequence or audio directly from its reviewed edition."""
    if not row.get("media"):
        return None
    src = ARCHIVE / row["media"]
    if row["media"].startswith(".astra-work/"):
        src = KIT.parent / row["media"]
    if not src.is_file() or (
        row.get("media_sha256") and digest(src) != row["media_sha256"]
    ):
        return None
    directory = FIXTURES / key
    directory.mkdir(exist_ok=True)
    loc = row["location"]
    frame = re.search(r"\bf(\d+)(?:\s*[-–]\s*f?(\d+))?", loc)
    seconds = re.search(r"(\d+(?:\.\d+)?)(?:\s*[-–]\s*(\d+(?:\.\d+)?))?\s*s\b", loc)
    sound = row.get("medium") == "audio" or re.search(
        r"audio|narration|speech|pronunciation", key
    )
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        if src.suffix.lower() in (".png", ".jpg", ".jpeg"):
            output = Path(tmp) / ("bad" + src.suffix.lower())
            shutil.copyfile(src, output)
        else:
            fps_text = subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-select_streams",
                    "v:0",
                    "-show_entries",
                    "stream=r_frame_rate",
                    "-of",
                    "csv=p=0",
                    src,
                ],
                text=True,
            ).strip()
            fps = 1
            if fps_text:
                n, d = map(int, fps_text.split("/"))
                fps = n / d
            elif frame:
                spec = (
                    Path(row.get("folder") or ARCHIVE / row["episode"]) / "episode.json"
                )
                if not spec.is_file():
                    raise ValueError(
                        "an audio-only source needs timestamps or its episode frame rate"
                    )
                fps = read(spec)["fps"]
            start = (
                int(frame[1]) / fps if frame else float(seconds[1]) if seconds else 0
            )
            duration = (
                max(1 / fps, (int(frame[2]) - int(frame[1]) + 1) / fps)
                if frame and frame[2]
                else (
                    max(0.01, float(seconds[2]) - start)
                    if seconds and seconds[2]
                    else None
                )
            )
            cmd = ["ffmpeg", "-v", "error", "-nostdin"]
            if sound or not frame:
                cmd += ["-ss", f"{start:.8f}"]
            cmd += ["-i", src]
            trim = (
                f"trim=start_frame={frame[1]}"
                + (f":end_frame={int(frame[2]) + 1}" if frame[2] else "")
                + ",setpts=PTS-STARTPTS,"
                if frame
                else ""
            )
            if sound:
                output = Path(tmp) / "bad.flac"
                if duration or frame or seconds:
                    cmd += ["-t", str(max(duration or 2, 1))]
                cmd += ["-vn", "-ac", "1", "-ar", "16000"]
            elif not still_only and (duration or not (frame or seconds)):
                output = Path(tmp) / "bad.mp4"
                if duration:
                    cmd += ["-t", str(duration)]
                cmd += [
                    "-an",
                    "-vf",
                    trim + "scale=-2:min(480\\,ih)",
                    "-c:v",
                    "libx264",
                    "-crf",
                    "22",
                ]
            else:
                output = Path(tmp) / "bad.jpg"
                cmd += [
                    "-vf",
                    trim + "scale=-2:min(640\\,ih)",
                    "-frames:v",
                    "1",
                    "-q:v",
                    "2",
                ]
            subprocess.run(cmd + [output], check=True, capture_output=True)
        if not output.is_file() or not output.stat().st_size:
            raise ValueError(f"no evidence at {row['ref']} {loc}")
        if expected and digest(output) != expected:
            raise ValueError(
                "recovered fixture differs from the reviewed pixels or audio"
            )
        target = directory / output.name
        output.replace(target)
    return dict(
        file=str(target.relative_to(FIXTURES)),
        finding=row["id"],
        sha256=digest(target),
        source_sha256=row.get("media_sha256") or digest(src),
        location=loc,
    )


def classify(rows, classes):
    known = {
        r["description"].lower().strip(): r["classes"] for r in rows if r.get("classes")
    }
    for row in rows:
        if row.get("kind") in ("directive", "observation") or row["source"] not in (
            "owner",
            "ceo",
            "opus",
            "fable",
            "astra",
            "gate",
            "cto",
            "tool",
        ):
            continue
        ids = match(row, classes, known)
        if not ids:
            slug = (
                "-".join(re.findall(r"[^\W_]+", row["description"].lower())[:7])[
                    :65
                ].strip("-")
                or "finding"
            )
            key = f"{slug}-{row['id'][:6]}"
            classes[key] = dict(
                id=key,
                description=row["description"],
                sources=[row["ref"]],
                enforcement={"type": "unenforced"},
            )
            ids = [key]
        row["classes"] = known[row["description"].lower().strip()] = ids
    by_class = defaultdict(list)
    for row in rows:
        if row.get("kind") not in ("directive", "observation"):
            for key in row.get("classes", []):
                alias = classes[key].get("enforcement", {})
                by_class[alias.get("of", key)].append(row)
    return by_class


def escalate(groups, classes):
    for key, entry in classes.items():
        rows = groups.get(key, [])
        episodes = list(dict.fromkeys(r.get("source_episode",r["episode"]) for r in rows))
        if len(episodes) < 2:
            entry.pop("recurrence", None)
        if (
            "evidence" in entry
            and rows
            and entry["evidence"]["finding"] not in {r["id"] for r in rows}
        ):
            entry.pop("evidence")
        mode = entry["enforcement"]["type"]
        if sample := entry.get("evidence"):
            target = FIXTURES / sample["file"]
            if not target.is_file():
                archived = FIXTURE_ARCHIVE / sample["file"]
                target.parent.mkdir(parents=True, exist_ok=True)
                if archived.is_file() and digest(archived) == sample["sha256"]:
                    shutil.copyfile(archived, target)
                else:
                    source = next(
                        (r for r in rows if r["id"] == sample["finding"]), None
                    )
                    if source:
                        evidence(
                            source,
                            key,
                            still_only=target.suffix == ".jpg",
                            expected=sample["sha256"],
                        )
        if (
            mode == "unenforced" or len(episodes) >= 2 and mode == "review"
        ) and not entry.get("evidence"):
            located = sorted(
                rows,
                key=lambda r: (
                    not r.get("media"),
                    r["location"] == "episode",
                    not r.get("location", "").startswith("f"),
                ),
            )
            for r in located:
                try:
                    sample = evidence(r, key, still_only=mode == "review")
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    print(f"Pending fixture for {key}: {exc}", file=sys.stderr)
                    continue
                if sample:
                    entry["evidence"] = sample
                    break
        if len(episodes) >= 2:
            entry["recurrence"] = dict(
                episodes=episodes,
                preflight=entry["enforcement"].get("check") or "visual_review",
                template_fix="required" if len(episodes) >= 3 else "not due",
            )


def save_registry(original, classes):
    # Retain hand-written comments, citations, quoting and unrelated formatting.
    blocks = re.split(r"(?m)(?=^- id: )", original)
    existing = set()
    for i, block in enumerate(blocks[1:], 1):
        current = yaml.safe_load(block)[0]
        key = current["id"]
        existing.add(key)
        row = classes[key]
        if row == current:
            continue
        body = re.sub(
            r"(?ms)^  (recurrence|evidence):.*?(?=^  [^ \n]|^#|\Z)", "", block
        )
        extras = {k: row[k] for k in ("evidence", "recurrence") if k in row}
        insert = (
            "".join(
                "  " + line + "\n"
                for line in yaml.safe_dump(
                    extras, sort_keys=False, allow_unicode=True
                ).splitlines()
            )
            if extras
            else ""
        )
        head, sep, tail = body.partition("\n#")
        blocks[i] = head.rstrip() + "\n" + insert + (sep + tail if sep else "")
    new = [row for key, row in classes.items() if key not in existing]
    if new:
        blocks.append(
            yaml.safe_dump(new, allow_unicode=True, sort_keys=False, width=120)
        )
    atomic(REGISTRY, "".join(blocks))


def enforcement(classes):
    """How the registry's classes are held today. An alias counts as its target does."""
    kinds = Counter(r["enforcement"]["type"] for r in classes.values())
    pending = [r for r in classes.values() if r["enforcement"]["type"] == "unenforced"]
    asked = sum(r.get("recurrence", {}).get("preflight") == "visual_review" for r in pending)
    waiting = sum(
        not (FIXTURES / r.get("evidence", {}).get("file", "")).is_file() for r in pending
    )
    return (
        f"{len(pending)} unenforced classes. {waiting} await reviewed media. "
        f"{kinds['gate']} classes are held by a measurement and {kinds['review']} by the visual review; "
        f"{kinds['alias']} are recorded as cases of those. "
        f"{asked} of the unenforced recur and are asked in the visual review."
    )


def calibration_line(update):
    try:
        finals, correct, total, recalibrate, skipped = update()
    except (OSError, ValueError, KeyError) as ex:
        return f"Calibration failed: {ex}".replace("\n", " ")
    line = (
        f"{finals} final audits in the historical anchors. Rolling agreement {correct}/{total}. "
        + ("Recalibration required." if recalibrate else "At or above baseline.")
    )
    if skipped:
        reasons = Counter(s.split(": ", 1)[1] for s in skipped)
        reason, count = reasons.most_common(1)[0]
        line += f" {len(skipped)} audits are not anchored ({count}: {reason})."
    return line


GUARD_LOG = Path(os.environ.get("HEAVY_GUARD_LOG", Path.home() / ".claude/state/heavy/guard.log"))


def capture(episode, text, frames="episode", source="cto", severity="blocking", media=None, class_id=None, audio=False, directive=False):
    """Append one finding with its evidence; the media defaults to the movie the episode folder holds."""
    folder = Path(episode)
    extra = {}
    if folder.is_dir():
        extra["folder"] = str(folder.resolve())
        media = media or next((folder / n for n in ("draft_send.mp4", "draft.mp4", "master.mp4") if (folder / n).is_file()), None)
    if directive:
        extra["kind"] = "directive"
    if media:
        media = Path(media)
        if not media.is_file():
            raise ValueError(f"no media at {media}")
        extra.update(media=str(media.resolve()), media_sha256=digest(media))
    if class_id:
        if class_id not in {r["id"] for r in yaml.safe_load(REGISTRY.read_text())}:
            raise ValueError("unknown class id")
        extra["classes"] = [class_id]
    if audio:
        extra["medium"] = "audio"
    row = finding(folder.name or str(episode), source, text, severity, frames, f"{source} {frames}", **extra)
    append([row])
    return row


def guard_kills(log=GUARD_LOG):
    """Every mem-guard kill of a job run from a verdict-kr worktree, as a tool finding (the line is its evidence)."""
    if not log.is_file():
        return []
    out = []
    for line in log.read_text(errors="replace").splitlines():
        m = re.match(r"(\S+ \S+) KILLED mem-guard killed (\S+) pid=\d+ rss=([\d.]+GB) cwd=(\S+).*?cmd=(.*)", line)
        if not m or "verdict-kr" not in m[4]:
            continue
        script = next((Path(w).name for w in m[5].split() if w.endswith(".py")), m[2])
        out.append(finding(Path(m[4]).name, "tool", f"tool: {script} killed by the memory guard", "blocking", "episode",
                           f"guard.log {m[1]}", rss=m[3], line=line[:400]))
    return out


def open_classes(classes, groups, calibration=None):
    """Classes the machine does not hold yet: no detector (unenforced), a detector with no fixture pair, or recurring. A class that recurs
    while unenforced comes first."""
    def unheld(e):
        return e["enforcement"]["type"] == "unenforced"
    calibration = calibration or {}
    def uncalibrated(e):
        enf = e["enforcement"]
        return enf["type"] == "gate" and (enf.get("calibration") == "unseparated" or calibration.get(e.get("id"), {}).get("status") in ("unseparated", "unmeasured"))
    recurring = [k for k, e in classes.items() if "recurrence" in e]
    top = [k for k in recurring if unheld(classes[k])]
    seen = [k for k in groups if k in classes and unheld(classes[k]) and k not in top]
    loose = [k for k, e in classes.items() if uncalibrated(e)]
    lines = [f"Unenforced and recurring ({len(top)}): " + (", ".join(sorted(top)) or "none") + "."]
    lines.append(f"Unenforced, seen once ({len(seen)}): " + (", ".join(sorted(seen)[:12]) + (" ..." if len(seen) > 12 else "") or "none") + ".")
    lines.append(f"Detector cannot separate its fixtures ({len(loose)}): " + (", ".join(sorted(loose)) or "none") + ".")
    lines.append(f"Recurring ({len(recurring)}): " + (", ".join(sorted(recurring)[:12]) + (" ..." if len(recurring) > 12 else "") or "none") + ".")
    return lines


BUZZ_CHANNEL = "be82cbde-f6b5-48f9-9386-1de7cf995e40"


def post_gaps(lines):
    """Post the open-class list to Buzz once, only when it differs from the last one posted (factory/open_classes.txt)."""
    text = "\n".join(lines)
    last = FACTORY / "open_classes.txt"
    if last.exists() and last.read_text() == text:
        return
    try:
        subprocess.run([shutil.which("buzz") or str(Path.home() / ".local/bin/buzz"), "messages", "send", "--channel", BUZZ_CHANNEL, "--content", "Anatomy factory, classes not yet held by a machine check:\n" + text],
                       env=dict(os.environ, BUZZ_IDENTITY="cto-myeotnyeon"), check=True, capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as ex:
        print(f"Buzz post failed: {ex}", file=sys.stderr)
        return
    atomic(last, text)


class _Paused(Exception):
    pass


def day_run_pause():
    """The reason the nightly's day.py run is paused, or None. The file is factory/DAY_RUN_PAUSED.txt; deleting it resumes the run. Nothing else in the nightly reads it."""
    marker = KIT / "factory/DAY_RUN_PAUSED.txt"
    return ((marker.read_text().strip().splitlines() or ["no reason recorded"])[0]) if marker.exists() else None


def run_job(cmd, timeout):
    """Own a process group; kill remaining children on failure or timeout."""
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, start_new_session=True)
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
    except (subprocess.TimeoutExpired, KeyboardInterrupt):
        try: os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        proc.communicate()
        raise
    result = subprocess.CompletedProcess(cmd, proc.returncode, stdout, stderr)
    if proc.returncode:
        try: os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError: pass
    result.check_returncode()
    return result


def nightly(pull=True):
    from improve_calibration import update
    from improve_metrics import ingest, experiment

    metric_error = ""
    try:
        if pull:
            subprocess.run(
                [
                    sys.executable,
                    KIT.parent / "channel/analytics/api_pull.py",
                    "--anatomy-48h",
                ],
                check=True,
            )
        else:
            metric_error = " First-48 h pull skipped (--offline)."
    except (OSError, subprocess.SubprocessError) as ex:
        metric_error = f" Pull pending ({ex})."
    try:
        append(ingest())
    except (OSError, ValueError, KeyError) as ex:
        metric_error += f" Join pending ({ex})."
    sys.path.insert(0, str(KIT.parent / "channel/analytics"))
    import anatomy_perf

    # Stale or missing audience data is written into the log and fails the run after the log is saved.
    try:
        audience, failure = anatomy_perf.lines(anatomy_perf.load()), None
    except (anatomy_perf.Unusable, OSError, KeyError) as ex:
        failure = f"ANALYTICS FAILURE: {type(ex).__name__}: {ex}"
        audience = [failure]
    try:
        append(guard_kills())
    except OSError as ex:
        metric_error += f" Guard log unread ({ex})."
    with locked():
        rows = records()
        original = REGISTRY.read_text()
        classes = {r["id"]: r for r in yaml.safe_load(original)}
        groups = classify(rows, classes)
        escalate(groups, classes)
        for r in rows:
            if r["source"] == "promotion" and r.get("defect") in classes:
                entry = classes[r["defect"]].get("recurrence")
                if entry is not None:
                    entry["last_promotion"] = {
                        "status": r["status"],
                        "finding": r["id"],
                        "template": r["episode"],
                    }
                    if r["status"] == "promoted":
                        entry["template_fix"] = r["episode"] + "/" + r["version"]
        save_registry(original, classes)
        store(rows)
        calibration = calibration_line(update)
        try:
            from improve_calibration import sheet_calibrate
            sheet = sheet_calibrate()
        except Exception as ex:      # a moved fixture film must not stop the nightly; the classes then read as uncalibrated
            sheet = {k: dict(status="unmeasured") for k in ("body-part-not-recognisable", "black-void-inside-subject", "instrument-floats-or-backs-out", "blood-not-visible")}
            calibration += f" Sheet calibration failed ({type(ex).__name__}: {ex})."
        repeat = [r["recurrence"] for r in classes.values() if "recurrence" in r]
        promotions = [r for r in rows if r["source"] == "promotion"]
        metrics = [r for r in rows if r["source"] == "metric"]
        lines = [
            f"# Anatomy factory · {datetime.now().astimezone():%Y-%m-%d}",
            f"{len(rows)} records in findings.jsonl.",
            f"{len(groups)} defect classes observed across {len({r['episode'] for v in groups.values() for r in v})} episodes.",
            enforcement(classes),
            f"{len(repeat)} classes reached the second episode.",
            f"{sum(len(r['episodes']) >= 3 for r in repeat)} classes reached the template-fix step.",
            "Latest promotion decision — "
            + (promotions[-1]["description"] if promotions else "none."),
            calibration,
            f"{len(metrics)} published episode measurements." + metric_error,
            experiment(metrics),
            *audience,
            *(gaps := open_classes(classes, groups, sheet)),
        ]
        post_gaps(gaps)
        bar = subprocess.run([sys.executable, KIT / "gates/approved_bar.py", "sync"], capture_output=True, text=True)
        if bar.returncode: failure = failure or "Approved bar sync failed"
        lines.append(bar.stdout.strip().splitlines()[-1] if bar.returncode == 0 and bar.stdout.strip()
                     else "Approved bar: sync failed (" + (bar.stderr.strip().splitlines() or ["no output"])[-1] + ").")
        shelf = subprocess.run([sys.executable, KIT / "warehouse/daily.py"], capture_output=True, text=True)  # exit 3: refusal rate rose or an owner line has no test
        if shelf.returncode: failure = failure or "Parts warehouse failed"
        lines.append("Parts warehouse: " + ((shelf.stdout.strip().splitlines() or ["no output"])[-1] if shelf.returncode in (0, 3)
                                            else "run failed (" + (shelf.stderr.strip().splitlines() or ["no output"])[-1] + ")"))
        # The day's episode: a judged draft for the day after tomorrow, on whatever topic the ranking and the shelf allow (factory/day.py).
        # Paused while factory/DAY_RUN_PAUSED.txt exists (owner, 30 Nov): the generic path must first reproduce the approved 내성발톱 master. Only this call is paused.
        try:
            if day_run_pause():
                lines.append("Episode: paused (" + day_run_pause()[:200] + ").")
                raise _Paused
            made = run_job([sys.executable, KIT / "factory/day.py", "run", "--tries", "2"], timeout=4 * 3600)
            lines.append("Episode: " + ((made.stdout.strip().splitlines() or ["no output"])[-1][:300] if made.returncode in (0, 2)
                                        else "run failed (" + (made.stderr.strip().splitlines() or ["no output"])[-1][:200] + ")"))
        except _Paused:
            pass
        except subprocess.TimeoutExpired:
            failure = failure or "Episode timed out"
            lines.append("Episode: run stopped after four hours; its process group was killed.")
        except (subprocess.CalledProcessError, OSError) as error:
            failure = failure or f"Episode failed: {type(error).__name__}"
            lines.append(f"Episode: failed ({type(error).__name__}; exit {getattr(error, 'returncode', 'n/a')}).")
        atomic(FACTORY / "IMPROVE_LOG.md", "\n".join(lines) + "\n")
    print("\n".join(lines))
    if failure:
        sys.exit(failure)


def install():
    """Install this worktree's nightly job in the current macOS login session."""
    import plistlib

    label = "kr.verdict.anatomy-improve"
    domain = f"gui/{os.getuid()}"
    target = Path.home() / "Library/LaunchAgents" / (label + ".plist")
    target.parent.mkdir(parents=True, exist_ok=True)
    config = dict(
        Label=label,
        ProgramArguments=[sys.executable, str(KIT / "improve.py"), "nightly"],
        WorkingDirectory=str(KIT.parent),
        StartCalendarInterval=dict(Hour=2, Minute=15),
        Nice=15,
        EnvironmentVariables=dict(
            PATH="/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
            PYTHONPATH=str(KIT.parent / ".astra-work/factory/deps"),
        ),
        StandardErrorPath=str(Path.home() / "Library/Logs/anatomy-improve.log"),
    )
    active = (
        subprocess.run(
            ["launchctl", "print", domain + "/" + label], capture_output=True
        ).returncode
        == 0
    )
    if target.exists() and plistlib.loads(target.read_bytes()) == config and active:
        print(f"Already installed at {target}")
        return
    atomic(target, plistlib.dumps(config).decode())
    if active:
        subprocess.run(["launchctl", "bootout", domain + "/" + label], check=True)
    subprocess.run(["launchctl", "bootstrap", domain, target], check=True)
    print(target)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="cmd", required=True)
    subs.add_parser("nightly").add_argument(
        "--offline", action="store_true", help="skip the analytics pull; everything else runs"
    )
    subs.add_parser("install")
    c = subs.add_parser("capture", help='one finding: improve.py capture --episode E --frames f120-f180 --text "..." [--source owner] [--media STILL]')
    c.add_argument("--episode", required=True, help="the work folder (or its name) the finding is about")
    c.add_argument("--frames", default="episode", help="f123, f123-f130, 2.4-3.0s, or episode")
    c.add_argument("--text", required=True)
    c.add_argument("--source", default="cto", choices=["owner", "ceo", "cto", "opus", "fable", "gate", "tool"])
    c.add_argument("--severity", default="blocking")
    c.add_argument("--media", type=Path, help="a still or clip; default: the episode's draft_send.mp4, draft.mp4 or master.mp4")
    c.add_argument("--audio", action="store_true")
    c.add_argument("--directive", action="store_true")
    c.add_argument("--class-id")
    a = p.parse_args()
    if a.cmd == "nightly":
        nightly(pull=not a.offline)
    elif a.cmd == "install":
        install()
    else:
        try:
            row = capture(a.episode, a.text, a.frames, a.source, a.severity, a.media, a.class_id, a.audio, a.directive)
        except ValueError as ex:
            p.error(str(ex))
        print(row["id"], row["location"], row.get("media", "no media"))
