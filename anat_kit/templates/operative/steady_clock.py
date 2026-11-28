"""Give abrupt source poses more output frames, so an instrument travels instead of jumping.

The archived scene keys some instrument moves one frame apart. Shown at the archive's even clock
they land in a single output frame. Every script of a shot reads its poses from the clock file
named in its spec, so a shot listed in evidence/steady_clock.json gets a copy of that file whose
clock dwells in the listed intervals and leaves out some archive poses elsewhere. Blender interpolates
the keyed poses at the in-between clocks.
"""
import hashlib
import json

from recipe import HERE, read, save

SPEC = HERE / 'evidence/steady_clock.json'


def retime(clocks, slow, samples, keep=()):
    """The same number of clocks from the same first to the same last pose.

    Each source frame inside a `slow` interval is shown `samples` times at even in-between clocks.
    To make room, archive poses are left out at even spacing everywhere else except the first, the
    last and those inside `keep` (motion that is already fast). Outside the slow intervals only
    poses the archive itself shows are used: each was measured and rendered for the certified cut,
    and a new in-between clock at 206.49 gave a one-frame pop in the reflection.
    """
    within = lambda c, spans: any(lo <= c <= hi for lo, hi in spans)
    added = []
    for lo, hi in slow:
        lo, hi = max(lo, clocks[0]), min(hi, clocks[-1])
        count = round((hi - lo) * samples)
        added += [round(lo + (hi - lo) * (i + .5) / count, 4) for i in range(count)]
    kept = [c for c in clocks if not within(c, slow)]
    spare = [c for c in kept[1:-1] if not within(c, keep)]
    surplus = len(kept) + len(added) - len(clocks)
    if not 0 <= surplus <= len(spare) // 2:
        raise ValueError('The steady clock cannot keep the frame count of this shot')
    dropped = {spare[round((i + .5) * len(spare) / surplus - .5)] for i in range(surplus)}
    out = sorted([c for c in kept if c not in dropped] + added)
    if len(out) != len(clocks) or any(b <= a for a, b in zip(out, out[1:])):
        raise ValueError('The steady clock does not advance')
    return out


def clock_file(root, source, shot, start, count):
    """The clock file for this shot and what to add to its cache identity; the source itself when the shot is not listed."""
    spec = read(SPEC)
    slow = spec['shots'].get(shot)
    if not slow:
        return source, None
    report = read(source)
    rows = report['frames'][start - 1:start - 1 + count]
    for row, clock in zip(rows, retime([r['source_frame'] for r in rows], slow['slow'], slow.get('samples', spec['samples']), slow.get('keep', ())), strict=True):
        row['source_frame'] = clock
    identity = hashlib.sha256(json.dumps([shot, start, count, slow, slow.get('samples', spec['samples']), [r['source_frame'] for r in rows]]).encode()).hexdigest()
    path = root / ('steady_clock-' + shot + '-' + identity[:16] + '.json')
    if not path.is_file():
        save(path, report)
    return path, 'steady-clock ' + identity
