"""An empty mesh is explicit; a missing mesh is a failed build."""
import numpy as np


def read(cache, key):
    path = cache / (key + '.npz')
    if not path.exists():
        if path.with_suffix('.empty').is_file(): return None
        raise FileNotFoundError(f'Required mesh missing: {path}; rebuild geometry')
    with np.load(path) as data:
        return data['v'].copy(), data['f'].copy()
