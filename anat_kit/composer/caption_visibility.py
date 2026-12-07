"""Check caption spans against the frame clock and the modes actually rendered."""
# A caption can name an object outside its usual procedure, too.
WORDS = {'cotton': ('솜',), 'scorched spot': ('태우', '태워', '그을'),
         'wire': ('바늘',), 'heated tip': ('달군',), 'hole': ('구멍',),
         'syringe': ('주사',), 'cutter': ('절단기',), 'hook': ('낚싯바늘',)}


def misses(st):
    table = getattr(st.T, 'SHOWN', None)
    if not table: return []
    out = []; cues = [c[0] for c in st.cues]
    rules = {row[0]: row for rows in table.values() for row in rows}
    for i, step in enumerate(st.steps):
        text = ''.join(step['caption'])
        selected = {r[0]: r for r in table.get(step['procedure'], [])}
        # Scorching is a stronger statement than an instrument pressing on the nail.
        if 'scorched spot' in selected and not any(w in text for w in WORDS['scorched spot']):
            selected.pop('scorched spot')
        for name, words in WORDS.items():
            if name in rules and any(w in text for w in words): selected[name] = rules[name]
        for name, predicate, strict, share in selected.values():
            on = []
            # The caption's own window when the plan gives one (caption_window), else from its cue to the next.
            a, b = st.caption_spans[i] if hasattr(st, 'caption_spans') else (cues[i], cues[i+1])
            for f in range(max(0,a), min(st.N,b)):
                layers = [st.shot_of(f)]
                if any(a <= f < b for a,b in st.dissolves): layers.append(st.shot_of(f,alt=True))
                def visible(layer):
                    shot,t = layer; clock = st.master_time(t); mode = st.modes[shot]
                    actual = getattr(st.T, 'visible', None)
                    if not (actual(name,clock,mode) if actual else predicate(clock)): return False
                    point = getattr(st.T, 'visible_point', None)
                    if point is None: return True
                    import numpy as np
                    aim, direction, height = st.camera(shot,t)
                    forward=-direction; right=np.cross(forward,st.basis[2]); right/=np.linalg.norm(right); up=np.cross(right,forward)
                    dist = st.distance(height) if hasattr(st, 'distance') else st.dist      # the renderer's camera distance (the whole hand backs off)
                    v=np.asarray(point(name,clock,mode))-aim-dist*direction; depth=float(v@forward)
                    if depth<=0: return False
                    x=270+960*float(v@right)/(depth*height/dist); y=480-960*float(v@up)/(depth*height/dist)
                    return 0<=x<=540 and 0<=y<=960
                # Dissolve carries both pictures. A caption may refer to its incoming
                # picture, but a mode which hides the named object cannot pass.
                on.append(any(visible(layer) for layer in layers))
            needed = 1.0 if strict else share
            if not on or sum(on) < needed * len(on):
                out.append(f"step {step['id']}: {name} visible on {sum(on)}/{len(on)} caption frames (needs {needed:.0%})")
    for (a,b,text,*_), step in zip(st.callouts,[s for s in st.steps if s.get('label')]):
        event = getattr(st.T,'EVENTS',{}).get(step['label']['at'])
        if event is not None and a < st.film_frame(event): out.append(f'label {text!r} starts before its landmark exists')
    return out
