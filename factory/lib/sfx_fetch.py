"""Fetch the bundled SFX audio (local-only; repo_check accepts text files only).

  python -m factory.lib.sfx_fetch        # fresh clone: restores factory/assets/sfx/*.ogg

Shallow-clones the pinned source repo into a temp dir, verifies every item's source_sha256, then copies (.ogg) or
converts (wav/flac/mp3 -> Ogg Vorbis 48 kHz q5) exactly the registered items. Idempotent: a file already present
with the registered output hash (file_sha256) is skipped. The clone is data only; nothing in it is executed.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .sfx_bank import SFX_DIR, load_registry

REPO = 'https://github.com/kaomei/stickman-video-director'
REVISION = '8ef02ec'
LIB = 'skills/directing-stickman-videos/assets/b-audio-library'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify_source(src, item):
    """True when the source file's hash equals the registered source_sha256."""
    return Path(src).is_file() and sha256(src) == item['source_sha256']


def present(item, out_dir=SFX_DIR):
    f = Path(out_dir) / item['file']
    return f.is_file() and sha256(f) == item.get('file_sha256')


def install(item, src, out_dir=SFX_DIR):
    """Verify then copy/convert one item; raises ValueError on a source hash mismatch."""
    if not verify_source(src, item):
        raise ValueError(f"source hash mismatch: {item['id']}")
    dst = Path(out_dir) / item['file']
    if Path(src).suffix.lower() == '.ogg':
        shutil.copyfile(src, dst)
    else:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(src), '-ar', '48000', '-c:a', 'libvorbis', '-q:a', '5', str(dst)], check=True)


def main():
    reg = load_registry()
    todo = [i for i in reg.values() if not present(i)]
    print(f'{len(reg) - len(todo)} present, {len(todo)} to fetch')
    if not todo:
        return 0
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['git', 'clone', '-q', '--depth', '1', REPO, tmp + '/src'], check=True)
        head = subprocess.run(['git', '-C', tmp + '/src', 'rev-parse', 'HEAD'], capture_output=True, text=True, check=True).stdout.strip()
        if not head.startswith(REVISION):
            subprocess.run(['git', '-C', tmp + '/src', 'fetch', '-q', '--depth', '1', 'origin', REVISION], check=True)
            subprocess.run(['git', '-C', tmp + '/src', 'checkout', '-q', 'FETCH_HEAD'], check=True)
        catalog = {a['id']: a for a in json.loads((Path(tmp) / 'src' / LIB / 'catalog.json').read_text())['assets']}
        bad = 0
        for item in todo:
            try:
                install(item, Path(tmp) / 'src' / LIB / catalog[item['id']]['path'])
            except (ValueError, KeyError) as e:
                bad += 1
                print('FAIL', item['id'], e, file=sys.stderr)
    print(f'done, {bad} failed')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
