"""Where a factory run writes what it learns: one directory outside the git tree, shared by every worktree, never reverted by a checkout.

    ANAT_STATE   the directory (default $ANAT_SHARED_WORK/anat_kit/state)
Files: episodes.jsonl (the ledger, append-only), kinds.json (topic kinds, a cache), refusal_rate.jsonl (append-only), render.lock (see proc.render_lock).
"""
import os
from pathlib import Path

SHARED = Path(os.environ.get('ANAT_SHARED_WORK', '/Users/isaac/projects/verdict-kr/work'))
DIR = Path(os.environ.get('ANAT_STATE', SHARED / 'anat_kit/state'))


def path(name):
    DIR.mkdir(parents=True, exist_ok=True)
    return DIR / name
