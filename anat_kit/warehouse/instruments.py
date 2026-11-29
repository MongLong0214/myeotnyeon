"""Instruments built here from published nominal dimensions: procedural geometry, no third-party mesh, licence 'original'.

    build(name) -> (vertices mm, faces, record)     find(words) -> name or None

Every size is in DIMS with where it comes from. None was checked against a maker's drawing in this build, so each source
is recorded verified: false, the same way anat_kit/library/catalog.json records nominal pattern sizes. Shapes are the
plain outline of the tool (shaft, tip, thread, ring); maker-specific detail is not imitated.
"""
import numpy as np


def _tm():
    import trimesh
    return trimesh


def rod(profile, sides=24):
    """Surface of revolution about z from [(z, radius), ...]."""
    tm = _tm()
    return tm.creation.revolve(np.array([(max(r, 1e-4), z) for z, r in profile]), sections=sides)


def tube(path, radius, sides=10):
    """A round wire along a polyline; radius may be one number or one per point."""
    tm = _tm()
    path = np.asarray(path, float); radii = np.broadcast_to(np.asarray(radius, float), (len(path),))
    tangent = np.gradient(path, axis=0); tangent /= np.linalg.norm(tangent, axis=1)[:, None] + 1e-12
    normal = np.cross(tangent[0], [0, 0, 1.0]); normal = normal if np.linalg.norm(normal) > 1e-6 else np.array([1.0, 0, 0])
    rings = []
    for p, t, r in zip(path, tangent, radii):
        normal = normal - t * (normal @ t); normal /= np.linalg.norm(normal) + 1e-12
        other = np.cross(t, normal); a = np.linspace(0, 2 * np.pi, sides, endpoint=False)
        rings.append(p + r * (np.cos(a)[:, None] * normal + np.sin(a)[:, None] * other))
    v = np.concatenate(rings); f = []
    for i in range(len(path) - 1):
        for k in range(sides):
            a, b = i * sides + k, i * sides + (k + 1) % sides
            f += [(a, b, a + sides), (b, b + sides, a + sides)]
    return tm.Trimesh(v, np.array(f), process=False)


def join(*parts):
    return _tm().util.concatenate([p for p in parts if p is not None])


def helix(radius, pitch, length, start=0.0, steps=24):
    t = np.linspace(0, length / pitch * 2 * np.pi, int(length / pitch * steps) + 2)
    return np.stack([radius * np.cos(t), radius * np.sin(t), start + pitch * t / (2 * np.pi)], 1)


def arc(radius, degrees, steps=40, plane='xz'):
    a = np.radians(np.linspace(0, degrees, steps)); zero = np.zeros_like(a)
    return np.stack([radius * np.cos(a), zero, radius * np.sin(a)] if plane == 'xz' else [radius * np.cos(a), radius * np.sin(a), zero], 1)


def box(size, at=(0, 0, 0)):
    made = _tm().creation.box(extents=size); made.apply_translation(at); return made


def scope(od, shown, bend=60.0):
    """Insertion tube of a scope: straight run, then the bending section, with a flat distal face."""
    straight = np.stack([np.zeros(20), np.zeros(20), np.linspace(0, shown * .75, 20)], 1)
    r = shown * .25 / np.radians(bend); a = np.radians(np.linspace(0, bend, 16))
    bent = np.stack([r * (1 - np.cos(a)), np.zeros(16), shown * .75 + r * np.sin(a)], 1)
    return tube(np.concatenate([straight, bent[1:]]), od / 2, 16)


def _scope(od, shown=220, bend=60.0):
    return lambda: scope(od, shown, bend)


def _implant():
    body = rod([(0, 1.6), (1, 1.9), (10, 2.05), (10, 0)])
    thread = tube(helix(2.05, 0.8, 8.5, 0.8), 0.18, 6)
    abutment = rod([(10, 1.75), (10.8, 2.3), (12, 2.0), (15.5, 1.6), (15.5, 0)])
    return join(body, thread, abutment)


def _valve():
    ring = tube(arc(12.5, 360, 60, 'xy'), 2.0, 12); housing = tube(arc(10.5, 360, 60, 'xy'), 0.9, 10)
    tm = _tm(); leaves = []
    for side in (-1, 1):
        a = np.radians(np.linspace(-90, 90, 24)); edge = np.stack([side * 9.8 * np.cos(a), 9.8 * np.sin(a)], 1)
        leaf = tm.creation.extrude_polygon(__import__('shapely.geometry', fromlist=['Polygon']).Polygon(np.vstack([edge, [[side * .4, 9.8], [side * .4, -9.8]]])), 0.9)
        leaf.apply_transform(tm.transformations.rotation_matrix(np.radians(side * 55), [0, 1, 0])); leaves.append(leaf)
    return join(ring, housing, *leaves)


def _scaler():
    handle = rod([(0, 0), (0, 4.75), (100, 4.75), (118, 1.2)])
    tip = arc(9, 100, 24); tip = tip - tip[0] + [0, 0, 118]
    return join(handle, tube(tip, np.linspace(1.2, 0.15, 24), 8))


def _needle():
    radius = 19 / (2 * np.sin(np.radians(67.5)))                       # 3/8 circle with a 19 mm chord
    curve = arc(radius, 135, 50)
    thread = np.stack([radius + 6 * np.sin(np.linspace(0, 3, 60)), np.zeros(60), -np.linspace(0, 90, 60)], 1)
    return join(tube(curve, np.linspace(0.3, 0.03, 50), 8), tube(thread, 0.115, 6))


def _catheter(od, balloon=None, shown=180):
    def make():
        shaft = rod([(0, od / 2), (shown - 4, od / 2), (shown, od / 4), (shown, 0)], 16)
        return join(shaft, rod([(shown - 32, od / 2), (shown - 29, balloon / 2), (shown - 11, balloon / 2), (shown - 8, od / 2)], 20) if balloon else None)
    return make


def _stent():
    rings = []
    for k in range(12):
        a = np.linspace(0, 2 * np.pi, 97); z = 1.5 * k + 0.6 * np.sin(8 * a)
        rings.append(tube(np.stack([1.5 * np.cos(a), 1.5 * np.sin(a), z], 1), 0.04, 5))
    links = [tube([(1.5 * np.cos(b), 1.5 * np.sin(b), 1.5 * k + .6), (1.5 * np.cos(b), 1.5 * np.sin(b), 1.5 * k + .9)], 0.04, 5) for k in range(11) for b in (k % 2 * .39 + np.arange(4) * np.pi / 2)]
    return join(*rings, *links)


def _trocar():
    return join(rod([(0, 6.0), (100, 6.0)], 24), rod([(100, 6.0), (102, 15), (125, 15), (125, 0)], 24), rod([(0, 5.4), (-14, 0.2)], 24))


def _stapler():
    return join(box((10, 8, 60), (0, 5, 30)), box((10, 6, 60), (0, -4.5, 30)), rod([(60, 6), (260, 6), (260, 0)], 20))


def _drill():
    return join(rod([(0, 0), (1.2, 1.1), (16, 1.1), (16, 1.17), (34, 1.17), (34, 0)], 16), tube(helix(1.1, 6, 15, .8), 0.12, 5))


def _blade(width, thick, length, handle=(6, 120)):
    return lambda: join(box((width, thick, length), (0, 0, length / 2)), rod([(length, handle[0]), (length + handle[1], handle[0]), (length + handle[1], 0)], 16))


def _phaco():
    return join(rod([(0, 0.45), (20, 0.45), (22, 6), (120, 6), (120, 0)], 20))


def _iol():
    optic = rod([(-0.35, 0), (-0.15, 2.4), (0, 3.0), (0.15, 2.4), (0.35, 0)], 40)
    loops = []
    for side in (1, -1):
        a = np.radians(np.linspace(0, 150, 30)); loops.append(tube(np.stack([side * (3.0 + 3.5 * np.sin(a) * .0 + 3.5 * (1 - np.cos(a)) * .5), side * 3.5 * np.sin(a) * 1.0, np.zeros(30)], 1), 0.075, 6))
    return join(optic, *loops)


def _punch(od, bore_len, handle_d=6.0, handle_len=90):
    return lambda: join(rod([(0, od / 2), (bore_len, od / 2), (bore_len + 6, handle_d / 2), (bore_len + handle_len, handle_d / 2), (bore_len + handle_len, 0)], 20))


def _hip():
    tm = _tm(); head = tm.creation.icosphere(3, 16.0); head.apply_translation([0, 0, 0])
    neck = tube([(0, 0, 0), (-18, 0, -22)], [6.5, 7.5], 16)
    stem = tube([(-18, 0, -22), (-24, 0, -60), (-25, 0, -170)], [9, 8, 4], 16)
    cup = tm.creation.icosphere(3, 26.0); keep = cup.triangles_center[:, 2] > 4; cup.update_faces(keep); cup.remove_unreferenced_vertices()
    return join(head, neck, stem, cup)


def _screw():
    return join(rod([(0, 0), (2, 1.2), (30, 1.2), (30, 3.0), (32.5, 3.0), (32.5, 0)], 16), tube(helix(1.45, 1.25, 26, 1.5), 0.3, 6), box((11, 3.5, 60), (0, 8, 15)))


def _loop(ring, wire, shaft_d, shaft_len):
    def make():
        circle = arc(ring / 2, 360, 40, 'xz') + [0, 0, shaft_len + ring / 2]
        return join(rod([(0, 0), (0, shaft_d / 2), (shaft_len, shaft_d / 2), (shaft_len, 0)], 12), tube(circle, wire / 2, 6))
    return make


def _basket():
    wires = []
    for k in range(4):
        t = np.linspace(0, np.pi, 30); b = k * np.pi / 2 + t * .5
        wires.append(tube(np.stack([5 * np.sin(t) * np.cos(b), 5 * np.sin(t) * np.sin(b), 12 * t / np.pi], 1), 0.1, 5))
    return join(rod([(-120, 0.5), (0, 0.5)], 10), *wires)


def _clip():
    a = np.radians(np.linspace(-90, 90, 20)); bend = np.stack([1.2 * np.cos(a) - 8, np.zeros(20), 1.2 * np.sin(a)], 1)[::-1]
    return tube(np.concatenate([[(0, 0, 1.2)], bend, [(0, 0, -1.2)]]), 0.4, 8)


def _pencil():
    return join(rod([(0, 0), (0, 6), (150, 6), (158, 2), (158, 0)], 16), box((2.5, 0.4, 25), (0, 0, 170)))


def _mesh_patch():
    return join(*[tube([(x, 0, -50), (x, 0, 50)], 0.25, 4) for x in np.arange(-75, 76, 5)], *[tube([(-75, 0, z), (75, 0, z)], 0.25, 4) for z in np.arange(-50, 51, 5)])


def _forceps():
    return join(box((1.2, 9, 120), (-2.2, 0, 60)), box((1.2, 9, 120), (2.2, 0, 60)), box((5.6, 9, 12), (0, 0, 114)))


N = 'nominal size from the cited class of product; not checked against a maker drawing in this build'
DIMS = {
    'bronchoscope': (_scope(5.0), ['bronchoscope', 'flexible bronchoscope'], {'insertion tube OD 5.0 mm': 'flexible bronchoscopes are sold with 4.9-6.0 mm insertion tubes (maker catalogues)', 'shown length 220 of a 600 mm working length': N}),
    'colonoscope': (_scope(12.8, 300, 90), ['colonoscope', 'colonoscopy scope', 'sigmoidoscope'], {'insertion tube OD 12.8 mm': 'adult colonoscopes are sold at 12.8-13.2 mm (maker catalogues)', 'shown length 300 of 1330-1680 mm': N}),
    'gastroscope': (_scope(9.8, 260, 90), ['gastroscope', 'endoscope', 'upper endoscope', 'flexible endoscope'], {'insertion tube OD 9.8 mm': 'standard gastroscopes are sold at 9.2-9.9 mm (maker catalogues)'}),
    'ureteroscope': (_scope(2.8, 200, 120), ['ureteroscope', 'flexible ureteroscope'], {'shaft 8.4 Fr = 2.8 mm': '1 Fr = 1/3 mm; flexible ureteroscopes are sold at 7.5-9 Fr'}),
    'cystoscope': (_scope(8.7, 200, 0.01), ['cystoscope', 'resectoscope'], {'sheath 26 Fr = 8.7 mm': '1 Fr = 1/3 mm; resectoscope sheaths are 24-27 Fr'}),
    'arthroscope': (_scope(4.0, 160, 0.01), ['arthroscope'], {'rod 4.0 mm, 160 mm': 'the standard large-joint arthroscope is 4 mm'}),
    'laparoscope': (_scope(10.0, 330, 0.01), ['laparoscope'], {'rod 10 mm, 330 mm': 'standard adult laparoscope'}),
    'dental_implant': (_implant, ['dental implant', 'implant fixture', 'implant body', 'titanium implant', 'implant abutment', 'implant'], {'body 4.1 x 10 mm, thread pitch 0.8 mm': 'regular-diameter two-piece implants (maker catalogues)', 'abutment height 5.5 mm': N}),
    'prosthetic_heart_valve': (_valve, ['prosthetic heart valve', 'prosthetic valve', 'artificial heart valve', 'mechanical valve', 'valve prosthesis'], {'size 23: orifice 21 mm, sewing ring OD 29 mm, two leaflets': 'bileaflet mechanical valves are labelled 19-31 mm by tissue annulus', 'leaflet opening 55 degrees here': 'published opening angles are 75-90 degrees; drawn half open'}),
    'dental_scaler': (_scaler, ['dental scaler', 'scaler', 'ultrasonic scaler', 'hand scaler', 'curette scaler'], {'handle 9.5 mm': 'hand instrument handles are sold at 8-10 mm', 'sickle tip 9 mm radius': N}),
    'suture_needle': (_needle, ['suture', 'suture needle', 'surgical suture', 'needle and thread', 'surgical needle'], {'3/8 circle, 19 mm chord, 0.6 mm wire': 'common skin needle pattern', 'thread 0.23 mm': 'USP 3-0 is 0.20-0.249 mm (USP <861>)'}),
    'catheter': (_catheter(2.0), ['catheter', 'guide catheter', 'vascular catheter'], {'6 Fr = 2.0 mm': '1 Fr = 1/3 mm'}),
    'balloon_catheter': (_catheter(0.9, 3.0), ['balloon catheter', 'angioplasty balloon', 'balloon'], {'balloon 3.0 x 18 mm on a 0.9 mm shaft': 'coronary balloons are labelled by inflated diameter x length'}),
    'urinary_catheter': (_catheter(5.3, 30.0, 120), ['urinary catheter', 'foley catheter'], {'16 Fr = 5.3 mm': '1 Fr = 1/3 mm', 'balloon 30 mm': 'a 10 mL retention balloon is about 27-30 mm'}),
    'stent': (_stent, ['stent', 'coronary stent', 'vascular stent'], {'3.0 x 18 mm, struts 0.08 mm': 'drug-eluting stents are labelled by diameter x length; struts 60-90 micrometres'}),
    'laser_fibre': (lambda: rod([(0, 0.136), (2, 0.136), (2, 0.21), (150, 0.21), (150, 0)], 12), ['laser fibre', 'laser fiber', 'holmium laser'], {'core 272 micrometres, jacket 0.42 mm': 'holmium fibres are sold as 200, 272 and 365 micrometre cores'}),
    'trocar': (_trocar, ['trocar', 'laparoscopic port', 'cannula port'], {'12 mm cannula, 100 mm long': 'ports are sold as 5, 10 and 12 mm'}),
    'surgical_stapler': (_stapler, ['stapler', 'surgical stapler', 'linear stapler', 'linear cutter'], {'60 mm jaws on a 12 mm shaft': 'endoscopic linear cutters are sold with 45 and 60 mm reloads for 12 mm ports'}),
    'ligation_clip': (_clip, ['clip', 'ligation clip', 'surgical clip', 'hemoclip'], {'8 mm legs, 0.8 mm wire': 'medium-large titanium ligation clip'}),
    'bone_drill': (_drill, ['drill', 'bone drill', 'implant drill', 'pilot drill', 'surgical drill', 'craniotome'], {'2.2 mm pilot drill, 34 mm': 'first drill of two-piece implant kits'}),
    'osteotome': (_blade(8, 1.5, 60), ['osteotome', 'chisel', 'bone chisel'], {'8 mm blade': 'osteotomes are sold 2-20 mm wide'}),
    'bone_rasp': (_blade(8, 2.5, 50), ['rasp', 'bone rasp', 'nasal rasp', 'bone file'], {'8 x 50 mm working end': N}),
    'bone_saw': (_blade(20, 0.9, 70, (10, 130)), ['saw', 'bone saw', 'oscillating saw'], {'20 mm blade, 0.9 mm thick': 'sagittal saw blades are sold 0.6-1.3 mm thick'}),
    'phaco_tip': (_phaco, ['phaco tip', 'phacoemulsification probe', 'phaco probe', 'phaco handpiece'], {'needle OD 0.9 mm': 'a 20 gauge phaco needle is 0.9 mm'}),
    'intraocular_lens': (_iol, ['intraocular lens', 'iol', 'artificial lens'], {'optic 6.0 mm, overall 13.0 mm': 'the usual single-piece lens size'}),
    'hair_punch': (_punch(1.1, 5), ['punch', 'fue punch', 'hair punch', 'follicle punch'], {'punch 0.9 mm bore, 1.1 mm outside': 'follicular unit punches are sold 0.8-1.0 mm'}),
    'liposuction_cannula': (_punch(4.0, 250, 14, 110), ['liposuction cannula', 'suction cannula', 'cannula'], {'4 mm x 250 mm': 'body cannulas are sold 3-5 mm'}),
    'suction_tip': (_punch(4.0, 150, 8, 60), ['suction tip', 'suction', 'aspirator'], {'12 Fr = 4.0 mm': '1 Fr = 1/3 mm'}),
    'hypodermic_needle': (_punch(1.27, 38, 6, 60), ['needle', 'syringe', 'injection needle', 'hypodermic needle'], {'18 gauge = 1.27 mm, 38 mm': 'ISO 9626 gauge table'}),
    'guidewire': (lambda: rod([(0, 0.445), (200, 0.445), (200, 0)], 10), ['guidewire', 'guide wire'], {'0.035 inch = 0.89 mm': 'the standard peripheral guidewire'}),
    'hip_prosthesis': (_hip, ['hip prosthesis', 'joint prosthesis', 'artificial joint', 'hip implant', 'femoral stem', 'prosthesis'], {'head 32 mm, cup 52 mm, stem 150 mm': 'heads are sold 28, 32 and 36 mm; cups 44-66 mm'}),
    'bone_screw_plate': (_screw, ['bone screw', 'screw', 'bone plate', 'plate and screw', 'fixation plate', 'anchor'], {'3.5 mm cortical screw, pitch 1.25 mm': 'ISO 5835 HA 3.5', 'plate 11 x 3.5 mm': 'small-fragment plate section'}),
    'ear_curette': (_loop(3, 0.5, 2, 150), ['ear curette', 'curette', 'cerumen loop'], {'3 mm loop on a 2 mm shaft': N}),
    'polypectomy_snare': (_loop(15, 0.4, 2.3, 120), ['snare', 'polypectomy snare', 'wire loop'], {'15 mm loop, 2.3 mm sheath': 'snares are sold 10-30 mm for a 2.8 mm channel'}),
    'stone_basket': (_basket, ['stone basket', 'basket', 'retrieval basket'], {'10 mm basket of 0.2 mm wire on a 3 Fr sheath': N}),
    'electrocautery_pencil': (_pencil, ['electrocautery', 'cautery', 'electrosurgical pencil', 'bovie', 'radiofrequency probe', 'ablation probe'], {'blade electrode 2.5 x 25 mm': 'the standard blade electrode'}),
    'hernia_mesh': (_mesh_patch, ['hernia mesh', 'surgical mesh', 'mesh patch'], {'150 x 100 mm, 5 mm cells': 'flat meshes are sold 6 x 11 to 30 x 30 cm; cells drawn coarse'}),
    'tissue_forceps': (_forceps, ['forceps', 'tissue forceps', 'grasper', 'tweezers'], {'120 mm': 'Adson pattern length'}),
}


def find(words):
    """The instrument whose alias is wholly inside the need's words; the longest alias wins."""
    held = [(len(alias.split()), name) for name, (_, aliases, _) in DIMS.items() for alias in aliases + [name.replace('_', ' ')] if set(alias.split()) <= set(words)]
    return max(held)[1] if held else None


def build(name):
    make, aliases, dims = DIMS[name]
    made = make()
    return np.asarray(made.vertices, 'f'), np.asarray(made.faces, 'i'), [dict(what=k, source=v, verified=False) for k, v in dims.items()]
