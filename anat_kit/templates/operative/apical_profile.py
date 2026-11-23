"""Register the two posterior root outlines to the segmented DentVoxel third molar."""
import hashlib
import json
from pathlib import Path

import numpy as np

EVIDENCE = Path(__file__).resolve().parent/'evidence'
TABLE = EVIDENCE/'apical_profile_0008.npz'
NATIVE_SHA = '319a4f5853c3b4e08615da473b78a9704dc5955034f16b63fca7ff2193ba89f9'
PATIENT_SHA = 'b3093aba22881661126724e5b67974e340c2efa6ea21e3600ddd56bc63a115a2'


def rebuild(world, output=TABLE):
    """Use millimetre coordinates of the unmodified ThirdMolar at archive clock 471."""
    from scipy import ndimage
    if hashlib.sha256(world.astype('<f4').tobytes()).hexdigest()!=NATIVE_SHA:
        raise ValueError('Unknown seated molar')
    volume = EVIDENCE/'dentvoxel_0008_posterior.npz'
    if hashlib.sha256(volume.read_bytes()).hexdigest()!=PATIENT_SHA:
        raise ValueError('Unknown source CBCT')
    fit = json.loads((EVIDENCE/'mandibular_section_fit.json').read_text())
    spacing = .10
    xs,zs,ys = np.arange(23,37,spacing),np.arange(1524,1539,spacing),np.arange(-38,-25.4,.14)
    x,z,y = np.meshgrid(xs,zs,ys,indexing='ij')
    # Align the donor furcation to the inclined longitudinal cut on the operative tooth.
    native_cut = 1531.65-.05*(x-31)+.10*(y+32)
    registered = np.stack((x,y,z-(native_cut-1531.23)),axis=-1)
    patient = (registered-fit['translate'])/fit['scale']@np.array(fit['basis']).T+fit['center']
    with np.load(volume) as scan:
        inverse = np.linalg.inv(scan['affine'])
        coords = (patient@inverse[:3,:3].T+inverse[:3,3]).transpose(3,0,1,2)
        molar = ndimage.gaussian_filter((scan['labels']==26).astype('f4'),.60)
        donor = np.max(np.where(ndimage.map_coordinates(molar,coords,order=1)>.5,y,-1000),axis=2)
    source = np.full(donor.shape,-1000.)
    indices = np.rint((world[:,[0,2]]-[xs[0],zs[0]])/spacing).astype(int)
    np.maximum.at(source,tuple(indices.T),world[:,1])
    def envelope(surface):
        missing = surface < -80
        nearest = ndimage.distance_transform_edt(missing,return_distances=False,return_indices=True)
        return ndimage.gaussian_filter(np.where(missing,surface[tuple(nearest)],surface),1.45)
    source = envelope(ndimage.maximum_filter(source,3))
    anchor = -34.7
    delta = np.clip(np.maximum(anchor+.25,envelope(donor))-source,-4.35,0)
    np.savez_compressed(output,source=source,delta=delta,anchor=anchor,
                        origin_xz=[xs[0],zs[0]],spacing=spacing)


def deform(co,matrix,field):
    world = 1000*(co@matrix[:3,:3].T+matrix[:3,3])
    idx = (world[:,[0,2]]-field['origin_xz'])/field['spacing']
    idx = np.clip(idx,0,np.array(field['delta'].shape)-1.00001)
    lo = idx.astype(int)
    u,v = (idx-lo).T
    i,j = lo.T
    def sample(grid):
        return ((1-u)*((1-v)*grid[i,j]+v*grid[i,j+1])
                +u*((1-v)*grid[i+1,j]+v*grid[i+1,j+1]))
    length = sample(field['source'])-field['anchor']
    # Preserve the cervical purchase and the ordering of cross-sections along the root.
    shift = np.maximum(sample(field['delta']),-.76*np.maximum(length,0))
    shift *= np.clip((world[:,1]-field['anchor'])/np.maximum(length,.1),0,1)**1.12
    return co+shift[:,None]*np.linalg.inv(matrix[:3,:3])[:,1]*.001


def install():
    import bpy
    scene,objects = bpy.context.scene,bpy.data.objects
    scene.frame_set(471)
    matrix = np.asarray(objects['ThirdMolar'].matrix_world)
    native = np.array([v.co[:] for v in objects['ThirdMolar'].data.vertices])
    world = 1000*(native@matrix[:3,:3].T+matrix[:3,3])
    if hashlib.sha256(world.astype('<f4').tobytes()).hexdigest()!=NATIVE_SHA:
        raise ValueError('The registered operative molar has changed')
    with np.load(TABLE,allow_pickle=False) as data:
        field = dict(data)
    edited = set()
    for name in ('ThirdMolar','Crown','Root','Filler','Superior root segment','Inferior root segment',
                 'Retrieved crown','Retrieved superior root segment','Retrieved inferior root segment'):
        piece = objects[name]
        native = objects[name.removeprefix('Retrieved ').capitalize()] if name.startswith('Retrieved ') else piece
        mesh = piece.data
        if mesh.name in edited:
            continue
        edited.add(mesh.name)
        matrix = np.asarray(native.matrix_world)
        keys = mesh.shape_keys
        for points in ([key.data for key in keys.key_blocks] if keys else [mesh.vertices]):
            coords = np.empty(3*len(points),'f4')
            points.foreach_get('co',coords)
            result = deform(coords.reshape(-1,3),matrix,field)
            points.foreach_set('co',np.ascontiguousarray(result,'f4').ravel())
        mesh.update()
    for tuft in (ob for ob in scene.objects if ob.name.startswith('Periodontal tuft ')):
        parent = tuft.parent
        actor = objects[parent.name.removeprefix('Retrieved ').capitalize()] if parent.name.startswith('Retrieved ') else parent
        seated = actor.matrix_world@parent.matrix_world.inverted()@tuft.matrix_world
        points = tuft.data.splines[0].bezier_points
        for point in points:
            for prop in ('co','handle_left','handle_right'):
                original = np.asarray(getattr(point,prop))[None,:]
                setattr(point,prop,deform(original,np.asarray(seated),field)[0])
    bpy.context.view_layer.update()
