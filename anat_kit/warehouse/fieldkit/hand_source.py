"""Regenerates hand_base.json, the one data file the hand part (hand.py) is built from. Run once, headless:

    Blender -b --factory-startup -P hand_source.py -- BUNDLE.blend OUT.json

Source: 'Hand - Realistic' of the Human Base Meshes bundle v1.4.1 (Blender Studio and community, all assets CC0 / public domain; https://studio.blender.org/ download page, the bundle's own
License text says "All provided assets are public domain under the CC0 license"). The multires level-1 surface is applied and written in millimetres with the scene's hand axes:
+X toward the thumb, +Y palmar (up when the hand lies palm up), +Z toward the elbow, fingertips toward -Z. Nothing else of the bundle is kept.
"""
import json
import sys
import bpy
import numpy as np

src, out = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.open_mainfile(filepath=src)
ob = bpy.data.objects['Hand  - Realistic']
dg = bpy.context.evaluated_depsgraph_get()
me = ob.evaluated_get(dg).to_mesh()
co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get('co', co)
V = co.reshape(-1, 3).astype(float)
M = np.array(ob.matrix_world)
V = V @ M[:3, :3].T + M[:3, 3]
V = V * 1000.
faces = [list(p.vertices) for p in me.polygons]
print('verts', len(V), 'faces', len(faces), 'sizes', sorted(set(map(len, faces))))
assert all(len(f) == 4 for f in faces)
json.dump(dict(source='Human Base Meshes bundle v1.4.1, Hand - Realistic, multires level 1 applied', licence='CC0 (public domain), Blender Studio and community',
               bundle_sha256='3c121505651140ceb4d69fd1d8923f7788ffadd81672f5be14845a5f2c75c137', unit='0.01 mm (integers)', V=np.round(V * 100).astype(int).ravel().tolist(),
               F=[i for f in faces for i in f]), open(out, 'w'), separators=(',', ':'))
