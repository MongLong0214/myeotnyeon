"""Seat the reflected lingual margin against the native molar and retromolar pad."""
import math

import bpy
import numpy as np
from mathutils import Vector


def ease(value):
    value = max(0., min(1., value))
    return value * value * (3 - 2 * value)


def seat_neighbour(bank, molar):
    # Fit the near end of the cut to the lingual side of successive native
    # molar sections. The opening softens toward the retained distal attachment.
    molar_points = np.asarray([molar.matrix_world @ v.co for v in molar.data.vertices])
    low, high = molar_points[:, 1].min(), molar_points[:, 1].max()
    keys = bank.data.shape_keys
    shape = keys.key_blocks['Lingual margin in the open socket']

    def coordinates(key):
        points = np.empty(len(key.data) * 3, dtype=np.float32)
        key.data.foreach_get('co', points)
        return points.reshape(-1, 3).astype(float)

    values = coordinates(keys.reference_key)
    for layer in list(keys.key_blocks)[1:]:
        if abs(layer.value) > 1e-5:
            values += layer.value * (coordinates(layer) - coordinates(layer.relative_key))
    matrix = np.asarray(bank.matrix_world)
    world = values @ matrix[:3, :3].T + matrix[:3, 3]
    inverse = bank.matrix_world.inverted().to_3x3()
    for row in range(30):
        for station in range(52):
            index = 89 * row + station
            x, y, z = world[index]
            u, s = row / 32, station / 88
            weight = (ease((y - low + .0022) / .0021) * ease((high + .0022 - y) / .0052)
                      * ease((.57 - s) / .16) * ease((.93 - u) / .32))
            if not weight:
                continue
            section_y = min(high - .0002, max(low + .0002, y))
            section = molar_points[abs(molar_points[:, 1] - section_y) < .0007]
            if len(section) < 3:
                continue
            lingual = np.percentile(section[:, 0], 4) - .00038
            cervix = np.percentile(section[:, 2], 95) - .0038
            shift = Vector((-max(0., x - lingual), 0., -max(0., z - cervix)))
            shape.data[index].co += inverse @ (shift * weight)


def seat_margin(bank, bed):
    shape = bank.data.shape_keys.key_blocks['Lingual margin in the open socket']
    matrix = bank.matrix_world.copy()
    inverse = matrix.inverted()
    graph = bpy.context.evaluated_depsgraph_get()
    floor = bed.evaluated_get(graph)
    to_floor = floor.matrix_world.inverted()
    vertical = to_floor.to_3x3() @ Vector((0, 0, -1))
    thickness = bank.vertex_groups['Taper at the exposed lingual edge']
    molar = bpy.data.objects['Lower second molar tooth.l'].evaluated_get(graph)
    to_molar = molar.matrix_world.inverted()
    toward_molar = to_molar.to_3x3() @ Vector((1, 0, 0))

    for station in range(1, 89):
        s = station / 88
        distal = ease((s - .60) / .38)
        exposed = ease((s - .06) / .24)
        mesial = math.exp(-((s - .23) / .125) ** 2)
        foot = ease((s - .66) / .29)
        for row in range(19):
            u = row / 32
            free = (1 - ease(u / .57)) * exposed
            index = 89 * row + station
            point = matrix @ shape.data[index].co
            point.x -= (.0010 + .0017 * distal + .00038 * math.sin(9 * s)) * free
            point.y -= .00235 * distal * free
            # Fit the folded lip to the lingual face of the adjacent second molar.
            if mesial > .01:
                point.z -= .00155 * mesial * free
                lingual = point - Vector((.022, 0, 0))
                hit, on_tooth, _, _ = molar.ray_cast(to_molar @ lingual, toward_molar)
                if hit:
                    limit = (molar.matrix_world @ on_tooth).x - .00012
                    point.x -= max(0., point.x - limit) * min(1., 1.75 * mesial) * free

            hit, support, _, _ = floor.ray_cast(to_floor @ (point + Vector((0, 0, .024))), vertical)
            if not hit:
                continue
            rim = (floor.matrix_world @ support).z
            # Roll the free edge above its support and taper the distal edge into it.
            arch = .0008 * math.exp(-((u - .19) / .11) ** 2) * (.60 + .40 * math.sin(8 * s + .2))
            attachment = ease((s - .72) / .24) * (1 - ease((u - .40) / .22))
            rise = arch * (1 - attachment) + .00008 - .00062 * attachment
            point.z += (rim + rise - point.z) * max(attachment, min(1., free * (.46 + .54 * foot)))
            shape.data[index].co = inverse @ point
            taper = (1 - free * (.12 + .40 * foot)) * (1 - .63 * attachment)
            thickness.add([index], thickness.weight(index) * taper, 'REPLACE')
    seat_neighbour(bank, molar)
    bank.data.update()
