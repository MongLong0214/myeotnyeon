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
    within = lambda c, spans: any(span[0] <= c <= span[1] for span in spans)
    added = []
    for lo, hi, *own in slow:
        # An interval may carry its own number of samples per source frame as a third value.
        lo, hi = max(lo, clocks[0]), min(hi, clocks[-1])
        count = round((hi - lo) * (own[0] if own else samples))
        added += [round(lo + (hi - lo) * (i + .5) / count, 4) for i in range(count)]
    kept = [c for c in clocks if not within(c, slow)]
    spare = [c for c in kept[1:-1] if not within(c, keep)]
    surplus = len(kept) + len(added) - len(clocks)
    # At most two of every three spare poses are left out; they lie where little moves.
    if not 0 <= surplus <= 2 * len(spare) // 3:
        raise ValueError('The steady clock cannot keep the frame count of this shot')
    dropped = {spare[round((i + .5) * len(spare) / surplus - .5)] for i in range(surplus)}
    if len(dropped) < surplus:
        dropped = {spare[int((i + .5) * len(spare) / surplus)] for i in range(surplus)}
    out = sorted([c for c in kept if c not in dropped] + added)
    if len(out) != len(clocks) or any(b <= a for a, b in zip(out, out[1:])):
        raise ValueError('The steady clock does not advance')
    return out


def stretch(rows, start, count):
    """`count` rows over the same poses: the archive's own, and evenly spaced in-between clocks.

    A stretched shot shows its action at the archive's pace divided by count/len(rows). Each new row
    keeps the contact record of the archive pose nearest to it.
    """
    out = []
    for j in range(count):
        at = j * (len(rows) - 1) / (count - 1)
        low = int(at)
        high = min(low + 1, len(rows) - 1)
        clock = rows[low]['source_frame'] + (rows[high]['source_frame'] - rows[low]['source_frame']) * (at - low)
        out.append(dict(rows[round(at)], frame=start + j, source_frame=round(clock, 4)))
    return out


def clock_file(root, source, shot, start, count, archived=None):
    """The clock file for this shot and what to add to its cache identity; the source itself when nothing changes.

    `archived` is the shot's archive length when a case stretches it to `count` frames.
    """
    spec = read(SPEC)
    slow = spec['shots'].get(shot)
    if not slow and not archived:
        return source, None
    report = read(source)
    rows = report['frames'][start - 1:start - 1 + (archived or count)]
    if slow:
        for row, clock in zip(rows, retime([r['source_frame'] for r in rows], slow['slow'], slow.get('samples', spec['samples']), slow.get('keep', ())), strict=True):
            row['source_frame'] = clock
    if archived:
        rows = stretch(rows, start, count)
        report['frames'][start - 1:start - 1 + count] = rows
    identity = hashlib.sha256(json.dumps([shot, start, count, archived, slow, spec['samples'], [r['source_frame'] for r in rows]]).encode()).hexdigest()
    path = root / ('steady_clock-' + shot + '-' + identity[:16] + '.json')
    if not path.is_file():
        save(path, report)
    return path, 'steady-clock ' + identity
