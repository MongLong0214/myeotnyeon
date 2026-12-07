"""What a plan will put on the screen, from the plan alone: the composer's own timeline, landmarks and camera, no mesh per frame and no render (seconds).

    COMPOSER_WORK=DIR python simulate.py PLAN.json     # prints a JSON list of messages, [] when every label run stays inside the safe field

Labels: for each labelled step the run (state._callouts) is projected frame by frame; a frame outside the safe field is what stops the probe with 'anchor outside the safe field'.
Works for tube_into_body (organs.landmarks), part_set (parts.frame) and operative_field (fstate); the plan's other plan-time checks are in planner/plan.py and event_cues.fall_misses.
"""
import json
import sys

import state


def timeline(plan):
    kind = plan['subject']['kind']
    if kind == 'tube_into_body':
        import organs
        return state.State(plan, organs.landmarks(plan))
    if kind == 'part_set':
        import parts
        import pstate
        return pstate.PartState(plan, parts.frame(plan))
    import fstate
    return fstate.FieldState(plan)


def label_findings(plan):
    st = timeline(plan)
    steps = {s['id']: s for s in plan['steps']}
    out = []
    for step, (a, b, text, point, side) in zip([s['id'] for s in plan['steps'] if s.get('label')], st.callouts):
        off = [f for f in range(a, b + 1) if not state.in_field(*st.project(point, f))]
        if off:
            out.append(f"step {step}: the label {text!r} at {steps[step]['label']['at']!r} is off the picture on {len(off)} of its {b - a + 1} frames (f{off[0]}-f{off[-1]}): the camera leaves the landmark; label a landmark the step's view stays on, or change the view")
    return out


if __name__ == '__main__':
    print(json.dumps(label_findings(json.loads(open(sys.argv[1]).read())), ensure_ascii=False))
