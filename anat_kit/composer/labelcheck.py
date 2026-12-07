"""Labels of a tube_into_body plan that would leave the composer's safe field, from the composer's own camera and landmarks (no render).

    COMPOSER_WORK=DIR python labelcheck.py PLAN.json     # prints a JSON list of messages, [] when every label run stays on the picture
"""
import json
import sys

import organs
import state

if __name__ == '__main__':
    plan = json.loads(open(sys.argv[1]).read())
    st = state.State(plan, organs.landmarks(plan))
    out = []
    labelled = [s['id'] for s in plan['steps'] if s.get('label')]
    for step, (a, b, text, point, side) in zip(labelled, st.callouts):
        off = [f for f in range(a, b + 1) if not state.in_field(*st.project(point, f))]
        if off:
            out.append(f"step {step}: the label {text!r} at {plan['steps'][[s['id'] for s in plan['steps']].index(step)]['label']['at']!r} is off the picture on {len(off)} of its {b - a + 1} frames (f{off[0]}-f{off[-1]}): the camera leaves the landmark; label a landmark the step's view stays on, or change the view")
    print(json.dumps(out, ensure_ascii=False))
