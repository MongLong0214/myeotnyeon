"""Initialize a new episode and validate the fields Sonnet can author."""

import argparse
import copy
import json
import os
import shutil
import tempfile
from pathlib import Path

from jsonschema import Draft202012Validator

from render_ranges import KIT, digest

TEMPLATES = KIT / "templates"
NAMES = ("neck_v3", "wisdom")
SIDECARS = ["REFERENCES.txt", "SOURCES.md", "ABOUT_BLOCK.txt", "assets.json"]


def read(path):
    return json.loads(path.read_text())


def frozen_view(ep):
    ep = copy.deepcopy(ep)
    for k in ("title", "id"):
        ep.pop(k)
    for b in ep["beats"]:
        b.pop("cap")
    for row in ep["narration"]:
        row.pop("text")
    for label in ep["labels"]:
        # The diagram retains its actual landmarks, values, scale and timing.
        if label["kind"] == "callout":
            label.pop("text")
            label.pop("dx")
            label.pop("dy")
    return ep


def validate(folder, ep):
    schema = read(KIT / "schema/episode.schema.json")
    Draft202012Validator(schema).validate(ep)
    name = ep.get("template")
    if name not in NAMES:
        raise ValueError("new episodes require a registered neck_v3 or wisdom template")
    master = TEMPLATES / name
    base = read(master / "episode.json")
    if frozen_view(ep) != frozen_view(base):
        raise ValueError(
            "shot, study condition, geometry or evidence differs from the template"
        )
    for b in ep["beats"]:
        if not b["cap"] or any(
            not isinstance(s[0], str)
            or not s[0].strip()
            and len(b["cap"]) == 1
            or not isinstance(s[1], list)
            or len(s[1]) != 3
            or any(type(c) != int or not 0 <= c <= 255 for c in s[1])
            for s in b["cap"]
        ):
            raise ValueError("a caption needs text and RGB values")
    for label in ep["labels"]:
        if label["kind"] == "callout" and any(
            type(label[k]) != int or abs(label[k]) > 1080 for k in ("dx", "dy")
        ):
            raise ValueError("invalid label offset in band pixels")
    for f in SIDECARS:
        if (folder / f).read_bytes() != (master / f).read_bytes():
            raise ValueError(f"unreviewed template source or attribution: {f}")
    return name


def prepare(folder, ep):
    name = validate(folder, ep)
    master = TEMPLATES / name
    if name == "neck_v3":
        assets = (
            Path(
                os.environ.get(
                    "ANAT_EPISODES", "/Users/isaac/projects/verdict-kr/work/episodes"
                )
            )
            / "anat_neck_v3"
        )
        for filename, sha in read(master / "assets.lock.json").items():
            dst = folder / filename
            if dst.is_file() and digest(dst) == sha:
                continue
            with tempfile.NamedTemporaryFile(dir=folder, delete=False) as stream:
                pending = Path(stream.name)
            try:
                shutil.copyfile(assets / filename, pending)
                if digest(pending) != sha:
                    raise ValueError(f"source pack differs from locked {filename}")
                pending.replace(dst)
            finally:
                pending.unlink(missing_ok=True)
    return name


def initialize(folder, name):
    folder = folder.resolve()
    if folder.exists() and any(folder.iterdir()):
        raise ValueError("initialize an empty episode directory")
    folder.mkdir(parents=True, exist_ok=True)
    master = TEMPLATES / name
    for f in SIDECARS + ["episode.json"]:
        shutil.copyfile(master / f, folder / f)
    ep = read(folder / "episode.json")
    ep["id"] = folder.name
    (folder / "episode.json").write_text(
        json.dumps(ep, ensure_ascii=False, indent=2) + "\n"
    )
    if name == "neck_v3" and folder.name == "anat_neck_v3":
        shutil.copyfile(master / "thresholds.json", folder / "thresholds.json")
    validate(folder, ep)


def prepare_jaw(folder, cache):
    """Build the shared rig from the immutable recipe and install verified local copies."""
    import csv
    import fcntl
    import hashlib
    import subprocess
    from asset_paths import asset

    master = TEMPLATES / "wisdom"
    db = Path(
        os.environ.get(
            "BP3D_ROOT",
            "/Users/isaac/projects/verdict-kr/work/research/anatomy3d/bodyparts3d_4.0",
        )
    )
    index = db / "isa_element_parts.txt"
    inputs = [
        master / "build.py",
        master / "episode.json",
        KIT / "blender/kit.py",
        KIT / "blender/kit_astra.py",
        KIT / "asset_paths.py",
        index,
        Path(asset("astra_human/anchors.json")),
        Path(asset("astra_human/human_final.blend")),
        Path(asset("assets/studio_small_09_2k.exr")),
        Path(asset("assets/mocap/Texting While Standing.fbx")),
        Path(asset("assets/mocap/Looking Down.fbx")),
    ]
    with index.open() as stream:
        for _, name, file_id, *_ in csv.reader(stream, delimiter="\t"):
            if name in ("mandible", "gingiva of lower jaw") or (
                name.startswith(("left lower", "right lower"))
                and name.endswith("tooth")
            ):
                inputs.append(db / "obj/isa_BP3D_4.0_obj_99" / (file_id + ".obj"))
    key = hashlib.sha256("".join(digest(p) for p in inputs).encode()).hexdigest()
    pack = cache / "templates" / key
    pack.mkdir(parents=True, exist_ok=True)
    files = [
        "jaw.blend",
        "jaw_person.blend",
        "jaw_anatomy.blend",
        "pose_dump.json",
        "scene_dump.json",
        "bp3d_provenance.json",
    ]
    with (pack / "build.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        receipt = pack / "files.json"
        hashes = read(receipt) if receipt.is_file() else {}
        if not all(
            (pack / f).is_file() and hashes.get(f) == digest(pack / f) for f in files
        ):
            with tempfile.TemporaryDirectory(dir=pack) as tmp:
                dest = Path(tmp)
                shutil.copyfile(master / "episode.json", dest / "episode.json")
                with (pack / "build.log").open("w") as log:
                    subprocess.run(
                        [
                            KIT / "blender/launch.py",
                            "-b",
                            "--factory-startup",
                            "--python-exit-code",
                            "1",
                            "-P",
                            master / "build.py",
                        ],
                        cwd=dest,
                        env=dict(os.environ, ANAT_EPISODE=str(dest), ANAT_KIT=str(KIT)),
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        check=True,
                    )
                hashes = {f: digest(dest / f) for f in files}
                for f in files:
                    (dest / f).replace(pack / f)
                (dest / "files.json").write_text(json.dumps(hashes))
                (dest / "files.json").replace(receipt)
        for f in files:
            target = folder / f
            if not target.is_file() or digest(target) != hashes[f]:
                shutil.copyfile(pack / f, target)
    return key


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", choices=NAMES)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--prime",
        action="store_true",
        help="build and render the shared draft frames before assigning a topic",
    )
    args = parser.parse_args()
    initialize(args.folder, args.template)
    if args.prime:
        import time
        from render_ranges import render

        started = time.monotonic()
        folder = args.folder.resolve()
        ep = read(folder / "episode.json")
        cache = Path(
            os.environ.get("ANAT_FRAME_CACHE", KIT.parent / ".astra-work/frame-cache")
        ).resolve()
        prepare(folder, ep)
        if args.template == "wisdom":
            prepare_jaw(folder, cache)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            receipt = render(
                ep,
                folder / ep["scene"],
                range(round(ep["duration"] * ep["fps"])),
                "draft",
                Path(tmp) / "frames",
                cache,
                folder / "prime.log",
            )
            from sys import path

            path.insert(0, str(KIT / "gates"))
            from media_checks import speckle_frames

            receipt["speckle"] = speckle_frames(
                str(Path(tmp) / "frames"), range(receipt["frames"])
            )
        receipt["preparation_s"] = round(time.monotonic() - started, 2)
        (folder / "prime.json").write_text(json.dumps(receipt, indent=2))
        if not receipt["speckle"][0]:
            raise SystemExit("template draft failed the noise gate; see prime.json")
