"""Trace each instrument's working end against the soft tissue it touches.

Seen from the camera, steel may run from the handle into tissue once. Steel that
comes back into view beyond tissue lying across it reads as an instrument showing
through intact tissue, and a visible end that jumps back and forth reads as a
flickering tip. `trace` runs inside Blender; `errors` judges the recorded rows.
"""
import math

REACH, STEP, NEAR = 8.0, .25, 1.2          # mm along the tool, bin size, tissue counted as crossing
REEMERGE, FLICKER = .5, .02                # mm of returning steel; fraction of frame width


def trace(tool, tissues, cam, scene, graph):
    from bpy_extras.object_utils import world_to_camera_view
    body = tool.evaluated_get(graph)
    world = tool.matrix_world
    eye = cam.matrix_world.translation
    points = [v.co for v in body.data.vertices]
    low = min(p.z for p in points)
    bins = {}
    solids = [(t.evaluated_get(graph), t.matrix_world.inverted()) for t in tissues if not t.hide_render]
    for p in points:
        if p.z - low > REACH:
            continue
        at = world @ p
        span = (at - eye).length
        state = 'seen'
        for solid, inverse in solids:
            start = inverse @ eye
            way = (inverse @ at - start).normalized()
            hit, where, _, _ = solid.ray_cast(start, way, distance=span - .03)
            if hit:
                gap = (solid.matrix_world @ where - at).length
                state = 'crossed' if gap < NEAR else 'staged'
                if state == 'crossed':
                    break
        bins.setdefault(int((p.z - low) / STEP), []).append((state, at))
    order = []
    for index in sorted(bins, reverse=True):          # handle towards tip
        states = [s for s, _ in bins[index] if s != 'staged']
        if not states:
            continue
        seen = states.count('seen') / len(states)
        order.append((index, 'seen' if seen >= .5 else 'crossed' if seen <= .1 else 'edge'))
    entered, returning, longest = False, 0, 0
    for index, state in order:
        if state == 'crossed':
            entered, returning = True, 0
        elif state == 'seen' and entered:
            returning += 1
            longest = max(longest, returning)
        elif state == 'edge':
            returning = 0
    end = None
    visible = [index for index, state in order if state == 'seen']
    if visible:
        spots = [at for s, at in bins[min(visible)] if s == 'seen']
        centre = sum(spots, spots[0] * 0) / len(spots)
        xy = world_to_camera_view(scene, cam, centre)
        end = [round(xy.x, 5), round(xy.y * scene.render.resolution_y / scene.render.resolution_x, 5)]
    return dict(tool=tool.name, returning_mm=round(longest * STEP, 3), visible_end=end)


def errors(shot, rows):
    found = []
    tracks = {}
    for row in rows:
        for item in row.get('occlusion') or []:
            if item['returning_mm'] >= REEMERGE:
                found.append(f"{shot} f{row['f']}: {item['tool']} shows {item['returning_mm']} mm beyond tissue lying across it")
            tracks.setdefault(item['tool'], {})[row['f']] = item['visible_end']
    for tool, track in tracks.items():
        for f in sorted(track):
            a, b, c = track.get(f - 1), track.get(f), track.get(f + 1)
            if not (a and b and c):
                continue
            out, back = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
            if out[0] * back[0] + out[1] * back[1] < 0 and min(math.hypot(*out), math.hypot(*back)) > FLICKER:
                found.append(f'{shot} f{f}: visible end of {tool} jumps and returns within one frame')
    return found
