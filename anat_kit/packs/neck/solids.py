# Stage B (slow, run once): remesh every bone into ONE closed solid, cut it once at the sagittal plane, build discs from the real endplates.
# usage: Blender -b base.blend -P solids.py   -> neck_solids.blend
import sys
sys.path.insert(0, '/Users/isaac/projects/verdict-kr/work/anat_kit/blender')
import bpy, bmesh, math, json, time, builtins
_t0 = time.time()
_p = builtins.print
def print(*a, **k): _p('[%4.0fs]' % (time.time() - _t0), *a, flush=True, **k)
from mathutils.bvhtree import BVHTree
from kit import *; from kit_spine import *
X_CUT = 0.001                    # sagittal cut plane (everything on x < X_CUT is removed; the camera looks from -x)
mT = trabecular_material(); mC = cortex_material(); mAnn, mNuc = disc_materials()
mBone = bone_material('BoneBase')[0]
import copy
mAnnCut = mAnn.copy(); mAnnCut.name = 'AnnulusCut'; mNucCut = mNuc.copy(); mNucCut.name = 'NucleusCut'
def slot0(o, m): o.data.materials.clear(); o.data.materials.append(m)
VERT = ['Vertebra T4', 'Vertebra T3', 'Vertebra T2', 'Vertebra T1', 'Vertebra C7', 'Vertebra C6', 'Vertebra C5', 'Vertebra C4', 'Vertebra C3', 'Axis (C2)', 'Atlas (C1)']
print('start')
for n in VERT: smooth_solid(D.objects[n], 0.0004, subsurf=1, smooth_iter=6); slot0(D.objects[n], mBone)
print('vertebrae remeshed')
bvh = {n: BVHTree.FromObject(D.objects[n], bpy.context.evaluated_depsgraph_get()) for n in VERT}   # uncut solids: discs are fitted to these
# skull = union of every cranial bone, remeshed into one solid
SKB = [o for o in D.objects if o.name.startswith('Skull')]
print('skull parts', [o.name for o in SKB])
bpy.ops.object.select_all(action='DESELECT')
for o in SKB: o.select_set(True)
_src = ' | '.join(o.get('src', '') for o in SKB); bpy.context.view_layer.objects.active = SKB[0]; bpy.ops.object.join(); SK = bpy.context.active_object; SK.name = 'Skull'; SK['src'] = _src
smooth_solid(SK, 0.001, subsurf=0, smooth_iter=4); slot0(SK, mBone); print('skull verts', len(SK.data.vertices))
print('skull done')
MD = D.objects['Mandible']; smooth_solid(MD, 0.0006, subsurf=1, smooth_iter=4); slot0(MD, mBone)
print('mandible done')
# ---- discs (before the vertebrae are cut)
PAIRS = [('Axis (C2)', 'Vertebra C3', 'C2C3'), ('Vertebra C3', 'Vertebra C4', 'C3C4'), ('Vertebra C4', 'Vertebra C5', 'C4C5'), ('Vertebra C5', 'Vertebra C6', 'C5C6'), ('Vertebra C6', 'Vertebra C7', 'C6C7'), ('Vertebra C7', 'Vertebra T1', 'C7T1')]
INFO = {}
for up, lo, tag in PAIRS:
    L = D.objects[lo]; _v = [v.co for v in L.data.vertices if abs(v.co.x) < 0.012 and v.co.y < 0.02]; _zt = max(c.z for c in _v)
    ymin = min(c.y for c in _v if c.z > _zt - 0.004)
    probe = ymin + 0.005
    ann, info = disc_between('Disc_' + tag, bvh[up], bvh[lo], probe, mAnn)
    nuc = nucleus_from(info, ann, 'Nuc_' + tag, mNuc)
    for _o in (ann, nuc):
        _b = bmesh.new(); _b.from_mesh(_o.data); print('CHK', _o.name, 'verts', len(_b.verts), 'nonmanifold', sum(1 for e in _b.edges if not e.is_manifold), 'vol_mm3', round(_b.calc_volume(signed=True) * 1e9, 1)); _b.free()
    INFO[tag] = info; print('DISC', tag, 'gap_mm', info['gap_mm'], 'yc', round(info['yc'], 4), 'r mm', round(min(info['rb']) * 1000, 1), round(max(info['rb']) * 1000, 1))
print('discs done')
# ---- one smooth cut each
for n in VERT + ['Skull', 'Mandible']:
    o = D.objects[n]; cut_half(o, X_CUT, True, mT); flatten_cut(o, 'Trabecular', X_CUT); print('cut', n)
for tag in INFO:   # discs are simple closed meshes: bisect + fill (robust); the gel section sits 0.05 mm in front of the annulus section (no coplanar z-fight)
    for pre, cutmat, dx in (('Disc_', mAnnCut, 0.0), ('Nuc_', mNucCut, 0.00005)):
        src = D.objects[pre + tag]; src.data.materials.append(cutmat)
        new = split_by_plane(src, pre + tag + '_cut', (X_CUT - dx, 0, 0), (1, 0, 0), cap_mat_index=1)
        D.objects.remove(src); new.name = pre + tag
        for pg in new.data.polygons: pg.use_smooth = (pg.material_index == 0)
# ---- cortical rim tubes on the cut faces
for n in VERT + ['Skull', 'Mandible']:
    o = D.objects[n]; cortical_rim(o, 'Trabecular', mC, 0.00017 if n not in ('Skull', 'Mandible') else 0.0003, 'Rim_' + n.replace(' ', '_'))
cord, roots_, gang_ = cord_and_roots(INFO, ['C2C3', 'C3C4', 'C4C5', 'C5C6', 'C6C7', 'C7T1'])
for o in D.objects:
    if o.name.startswith(('Disc_', 'Nuc_')): o['src'] = 'own'
    if o.name.startswith('Rim_'):
        par = [x for x in D.objects if x.name.replace(' ', '_') == o.name[4:]]; o['src'] = (par[0].get('src', 'own') if par else 'own') + ' (derived)'
KEEP = ('Vertebra', 'Axis', 'Atlas', 'Skull', 'Mandible', 'Rim_', 'Disc_', 'Nuc_', 'SpinalCord', 'SpinalRoots', 'SpinalGanglia', 'Splenius', 'Semispinalis', 'Levator', 'Descending part', 'Longus colli', 'Sternocleido')
for o in list(D.objects):
    if not o.name.startswith(KEEP): print('drop stray', o.name); D.objects.remove(o)   # leftovers of the skull join (face plates) would render as grey scraps
json.dump(INFO, open(bpy.path.abspath('//disc_info.json'), 'w'))
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath('//neck_solids.blend')); print('SOLIDS SAVED')
