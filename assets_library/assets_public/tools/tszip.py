"""Fetch single members of the TotalSegmentator small zip by HTTP range (no login).
usage: python -I tszip.py list <prefix> | get <out_dir> <member>..."""
import sys, io, zipfile, urllib.request
URL = 'https://zenodo.org/records/10047263/files/Totalsegmentator_dataset_small_v201.zip'
class R(io.RawIOBase):
    def __init__(s):
        s.n = int(urllib.request.urlopen(urllib.request.Request(URL, method='HEAD')).headers['content-length']); s.p = 0
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o if w == 0 else s.p + o if w == 1 else s.n + o; return s.p
    def readinto(s, b):
        if s.p >= s.n: return 0
        end = min(s.p + len(b), s.n) - 1
        d = urllib.request.urlopen(urllib.request.Request(URL, headers={'Range': f'bytes={s.p}-{end}'})).read()
        b[:len(d)] = d; s.p += len(d); return len(d)
z = zipfile.ZipFile(io.BufferedReader(R(), 1 << 20))
if sys.argv[1] == 'list':
    for i in z.infolist():
        if sys.argv[2] in i.filename: print(i.filename, i.file_size)
else:
    import pathlib; out = pathlib.Path(sys.argv[2])
    for m in sys.argv[3:]:
        (out / m.replace('/', '__')).write_bytes(z.read(m)); print('got', m)
