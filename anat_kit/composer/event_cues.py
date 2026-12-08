"""SFX windows for continuous, visible actions; never fill quiet time with a loop."""
from soundcheck import MAX_CUE_SECONDS, TRAIN

ACTION_SOUND = dict(incise='slice', excise='slice', rupture='pop', bore='drill', ablate='sizzle',
                    insert='wet', suture='fibres', staple='tick', deploy='tick', flow='rush',
                    erode='fizz', deposit='tick', trephine='drill', thread='tick', shatter='pop')


CONTACT_FRAMES = 12      # frames into a step at which its tool is on the work (pstate.tool_pose brings it in over the first 14)
HOLD_S = dict(slice=1.4, sizzle=3.0, drill=3.0, wet=.7, dab=.5, pierce=.4, tick=.25, snap=.3, pop=.5, fibres=1.2, rush=2.0, fizz=1.5)      # seconds each contact sounds


def action_cues(actions, n):
    events = []
    for a in sorted(actions, key=lambda a: a['start']):
        cue = ACTION_SOUND.get(a['family'])
        if a['family'] == 'insert': cue = 'snap' if 'implant' in (a.get('instrument') or '') else 'pierce' if 'needle' in (a.get('instrument') or '') else 'slice' if 'scalpel' in (a.get('instrument') or '') else cue      # an implant clicks into its seat, a needle touches: one recording for one kind of event
        if not cue: continue  # swelling/colour alone has no recorded contact sound
        lo, hi = max(0, a['start']), min(n - 1, a['end'] - 1)
        if hi <= lo: continue
        identity = (a['family'], a.get('target'), a.get('instrument'), tuple(a.get('at', ())))
        # One uninterrupted action can span several caption steps: it sounds once, where it begins, and is not retriggered at caption boundaries.
        if events and events[-1][3] == identity and lo <= events[-1][4] + 1:
            events[-1][4] = hi; continue
        # A contact sounds for as long as a contact does, not for the whole step: held for 8 to 26 s, the wet recordings (slice, wet, dab) lay under the film as a
        # squelching bed (owner, 8 Dec 2026, brain-implant draft: "저그 해처리 같은 사운드 안나게 해"). The tool reaches the work over the first 12 frames of a step;
        # the first step's action is already under way at frame 0.
        first = lo if lo == 0 else min(hi - 1, lo + CONTACT_FRAMES)
        if a['family'] == 'shatter': first = min(hi - 1, lo + round(.3 * (hi - lo)))      # nothing touches the stone: the one sound is the crack, when the pulses break it (pstate.progress)
        events.append([first, min(hi, first + round(HOLD_S.get(cue, 1.2) * 30)), cue, identity, hi])
    return [(a, b, c) for a, b, c, _, _ in events]


def field_cues(st):
    events = getattr(st.T, 'SOUND_EVENTS', None)
    if events is None:
        raise ValueError(f'{st.field}: timeline must declare SOUND_EVENTS for visible events')
    result = []
    # Intersect the event with each procedure actually selected by the plan.
    # No fallback scaling can invent a sound for an omitted procedure.
    for a, b, cue in events:
        spans=[]
        for i,x in enumerate(st.steps):
            lo,hi=st.windows[x['procedure']]; left,right=max(a,lo),min(b,hi)
            if right <= left: continue
            scale=(st.ends[i]-st.starts[i])/(hi-lo)
            spans.append((st.starts[i]+(left-lo)*scale,st.starts[i]+(right-lo)*scale))
        merged=[]
        for lo,hi in sorted(spans):
            if merged and lo <= merged[-1][1]: merged[-1][1]=max(hi,merged[-1][1])
            else: merged.append([lo,hi])
        result.extend((max(0,round(lo)), min(st.N-1,round(hi),max(0,round(lo))+(round(MAX_CUE_SECONDS*30) if cue not in TRAIN else st.N)),cue) for lo,hi in merged if hi>lo)      # no recording sounds for more than MAX_CUE_SECONDS at a time
    return sorted(result)


def tube_events(plan):
    from state import film_frames
    n=film_frames(plan); start=0; events=[]
    for i,step in enumerate(plan['steps']):
        for a in step.get('actions',[]):
            if a['do']!='surge': continue
            times=int(a.get('times',1)); span=step['frames']/times
            for k in range(times):
                lo=start+round(k*span)+(6 if i or k else -14)
                end=min(start+round((k+1)*span)-8,n-34)
                events.append((lo,lo+min(46,round(.36*(end-lo))),end,float(a.get('height_mm',60))))
        start+=step['frames']
    return events


FALL_MM_PER_FRAME=3.6   # meshcheck on the reflux hook's geometry: a 60 mm surge falling in 17 frames (3.5 mm/frame) and 64 mm (3.8) show no lurch, 67 mm (3.9) lurches at f95 and 70 mm (4.1) too, 7 Dec 2026


def fall_misses(plan):
    """Surges whose column would have to fall faster than the mesh can show: the fall is the part of an episode after its rise, less the 12 frames the sphincter takes to close (state.climb)."""
    if plan.get('subject',{}).get('kind')!='tube_into_body': return []
    out=[]; events=tube_events(plan); k=0
    for step in plan['steps']:
        for a in step.get('actions',[]):
            if a['do']!='surge': continue
            for _ in range(int(a.get('times',1))):
                lo,peak,end,height=events[k]; k+=1
                fall=max(1,end-12-peak)
                if height/fall>FALL_MM_PER_FRAME:
                    out.append(f"step {step['id']}: a {height:g} mm surge falls {height/fall:.1f} mm/frame over {fall} frames (at most {FALL_MM_PER_FRAME}); use fewer times, a lower height_mm or more frames")
                    break
    return out


def tube_cues(events,n):
    """Accent the first rise, strongest later rise, and final retreat; quiet between."""
    if not events: return []
    first=events[0]; out=[(max(0,first[0]),min(n-1,first[1]+8),'rush')]
    if len(events)>1:
        strongest=max(events[1:],key=lambda e:e[3])
        out.append((max(0,strongest[0]),min(n-1,strongest[1]+8),'gurgle'))
    last=events[-1]; out.append((max(0,last[1]),min(n-1,last[2]),'fizz'))
    return sorted(out)


def plan_cues(plan):
    """Same cues as the rendered state, with no geometry or disk cache needed."""
    from state import film_frames
    kind=plan['subject']['kind']; n=film_frames(plan)
    if kind=='operative_field':
        from fstate import FieldState
        return FieldState(plan).sound_cues()
    if kind=='tube_into_body': return tube_cues(tube_events(plan),n)
    from pstate import shelf
    held=shelf()[1]; start=0; actions=[]
    for step in plan['steps']:
        for a in step['actions']:
            actions.append(dict(family=held[a['do']]['family'],start=start,end=start+step['frames'],
                                target=a.get('at') or (a.get('from'),a.get('to')),instrument=a.get('instrument')))
        start+=step['frames']
    return action_cues(actions,n)
