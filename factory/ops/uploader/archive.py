"""archive.py <video_id> <file>: keep the exact uploaded file as upload/archive/<video_id>.mp4 (git-ignored).

The ledger row for <video_id> must already exist and must carry the uploaded file's SHA256 (64 hex, in its
evidence or note, as queue.py record --evidence writes it). The file is copied, the copy is hashed, and both the
source and the copy must equal that SHA; then the row gets archive_path and archive_sha256 (atomic ledger write).
Exit 1 on any mismatch, leaving no partial archive behind. Run it right after queue.py record for every upload."""
import hashlib, importlib.util, pathlib, re, shutil, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
ARCHIVE = ROOT / 'upload' / 'archive'
spec = importlib.util.spec_from_file_location('fq', ROOT / 'factory/ops/queue.py')
fq = importlib.util.module_from_spec(spec); spec.loader.exec_module(fq)


def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def ledger_sha(e):
    text = ' '.join(e.get('evidence') or []) + ' ' + str(e.get('note') or '')
    found = set(re.findall(r'\b[0-9a-f]{64}\b', text))
    return found.pop() if len(found) == 1 else None


def main(vid, src):
    led = fq.ledger()
    rows = [e for e in led['entries'] if e.get('video_id') == vid]
    if len(rows) != 1:
        sys.exit(f'{vid}: expected one ledger row, found {len(rows)}')
    want = ledger_sha(rows[0])
    if not want:
        sys.exit(f'{vid}: ledger row has no single SHA256 to check against')
    got = sha256(src)
    if got != want:
        sys.exit(f'{vid}: source {src} sha256 {got} != ledger {want}')
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    dst = ARCHIVE / f'{vid}.mp4'
    tmp = dst.with_suffix('.mp4.part')
    shutil.copyfile(src, tmp)
    if sha256(tmp) != want:
        tmp.unlink()
        sys.exit(f'{vid}: copy hash mismatch; nothing archived')
    tmp.replace(dst)
    rows[0]['archive_path'] = str(dst.relative_to(ROOT))
    rows[0]['archive_sha256'] = want
    fq.write_ledger(led)
    print(f'{vid} archived {rows[0]["archive_path"]} sha256 {want}')


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
