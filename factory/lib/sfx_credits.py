"""Attribution text for the bundled SFX (factory/assets/sfx/registry.json).

  python -m factory.lib.sfx_credits --all > factory/assets/sfx/CREDITS_YOUTUBE.md   # every CC-BY item
  python -m factory.lib.sfx_credits cues.json                                       # only the SFX a cue list uses

Only CC-BY items need a credit; CC0 items never appear. Output is plain text for a YouTube description.
Not called by any uploader: factory/ has no description builder, and upload/ is out of scope for this module.
"""
import json
import sys
from pathlib import Path

from .sfx_bank import load_registry

HEADER = 'Sound effects (CC BY):'
CHANGE = 'Format converted to Ogg Vorbis 48 kHz and edited for timing/gain in the video.'


def credits_for(sfx_ids=None):
    """Description-ready credit block for the given registry ids (None = all CC-BY items); '' if none need credit."""
    reg = load_registry()
    ids = sorted(reg) if sfx_ids is None else sorted(set(sfx_ids))
    unknown = [i for i in ids if i not in reg]
    if unknown:
        raise KeyError(f'unregistered sfx ids: {unknown}')
    lines = [reg[i]['attribution'].replace('\n', ' ') for i in ids if reg[i]['attribution']]
    return '' if not lines else '\n'.join([HEADER, *dict.fromkeys(lines), CHANGE]) + '\n'


def append_credits(description, cues):
    """description + credit block when the cues use any CC-BY SFX; the description unchanged otherwise."""
    block = credits_for(used_ids(cues))
    return description if not block or HEADER in description else description.rstrip('\n') + '\n\n' + block


def used_ids(cues):
    return [c['sfx'] for c in cues if c.get('sfx')]


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--append':  # --append cues.json; description on stdin
        sys.stdout.write(append_credits(sys.stdin.read(), json.loads(Path(sys.argv[2]).read_text())))
        sys.exit(0)
    arg = sys.argv[1] if len(sys.argv) > 1 else '--all'
    ids = None if arg == '--all' else used_ids(json.loads(Path(arg).read_text()))
    sys.stdout.write(credits_for(ids))
