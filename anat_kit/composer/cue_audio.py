"""Periodic recordings follow the visual master clock, even across unequal steps."""
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import find_peaks


def periodic(clip, st, f0, f1, period, phase, rate):
    """Time-warp one recorded cycle to visual peaks at phase + period/2 + k*period.

    A periodic cue declares its visual period in master frames. Resampling uses
    master_time at every output frame, so edits and stretched steps stay in sync.
    """
    envelope=uniform_filter1d(np.abs(clip.mean(axis=1)),max(1,round(.04*rate)))
    peaks,_=find_peaks(envelope,height=.5*envelope.max(),distance=round(.9*rate))
    if len(peaks)<2: raise ValueError('periodic cue recording has fewer than two identifiable beats')
    start=int(peaks[0]); length=int(peaks[1]-peaks[0])
    count=round((f1-f0)*rate/30)
    frames=np.arange(int(np.floor(f0)),int(np.ceil(f1))+2)
    clock=np.array([st.master_time(float(f)) for f in frames])
    master=np.interp(f0+np.arange(count)*30/rate,frames,clock)
    positions=start+np.mod((master-phase-period/2)/period,1)*length
    # Close the sampled cycle at its first peak, avoiding a seam between beats.
    cycle=clip[start:start+length+1].copy(); cycle[-1]=cycle[0]
    return np.column_stack([np.interp(positions-start,np.arange(len(cycle)),cycle[:,ch]) for ch in range(clip.shape[1])])
