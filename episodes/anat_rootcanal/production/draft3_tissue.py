"""Reconstruct a shallow photographed marrow face and the opened apical sac, in mm."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter
from sections import source, sdf_mesh, ell, marching_cubes, fast_simplification, trimesh

HERE = Path(__file__).resolve().parent
OUT = HERE / '.cache/d3'
REF = HERE.parent / 'lookdev/references/d3'
OUT.mkdir(parents=True, exist_ok=True)

def surface(name, field, axes, attributes, reduction):
    h = axes[0][1] - axes[0][0]
    for axis in range(3):
        for edge in (0,-1):
            s = [slice(None)] * 3
            s[axis] = edge
            field[tuple(s)] = -h
    verts, faces, *_ = marching_cubes(field, 0, spacing=(h,)*3, allow_degenerate=False)
    verts, faces = fast_simplification.simplify(verts, faces, target_reduction=reduction, agg=4)
    ijk = (verts / h).T
    verts += [a[0] for a in axes]
    mesh = trimesh.Trimesh(verts, faces, process=False)
    if mesh.volume < 0:
        mesh.invert()
    data = {k: map_coordinates(np.broadcast_to(v, field.shape), ijk, order=1, mode='nearest').astype('f') for k,v in attributes.items()}
    np.savez_compressed(OUT/(name+'.npz'), v=np.asarray(mesh.vertices,'f'), f=np.asarray(mesh.faces,'i'), **data)

def bone():
    h = .10
    axes = [np.arange(a,b,h,dtype='f') for a,b in [(-23,23),(-5.8,4),(-22,6)]]
    x,y,z = np.ix_(*axes)
    jaw = sdf_mesh(source(3289), axes)
    tooth = sdf_mesh(source(1254), axes)
    # Restore the alveolar socket where DBCLS stops short of the root.
    ridge = 1.02 + .36*np.sin(.61*x+.23*y) - z
    envelope = np.maximum(jaw, np.minimum(tooth+1.18, ridge))
    # Neighbouring crowns remain seated behind an intact buccal shelf as the
    # section plane curves forwards out of the main molar.
    neighbor = sdf_mesh(source(1257),axes)
    crest = .73+.21*np.sin(.54*x+.4*y)-z
    envelope = np.maximum(envelope,np.minimum(neighbor+1.25,crest))
    socket = np.minimum(-.15-tooth,-.09-neighbor)
    outline = np.minimum(envelope, socket)
    # Crop within the section of the femoral head; map its gross scale from the 1 cm bar.
    rgb = np.asarray(Image.open(REF/'bone.jpg').convert('RGB'), dtype='f') / 255
    pix_x = 855 + 42*x + 14*np.sin(z*.18) + 4*y
    pix_y = 355 - 42*(z+5) + 10*np.sin(.26*x) - 4*y
    def reflect(v,l,r):
        return r - np.abs(np.mod(v-l,2*(r-l))-(r-l))
    px,pz = reflect(pix_x,493,1203), reflect(pix_y,343,915)
    # Pack the exact same continuous image field for shader colour and local relief.
    # The atlas extends past the field of view so the cropped clinical image has no visible borders.
    w,htex=1840,1120
    xx,zz=np.meshgrid(np.linspace(-23,23,w),np.linspace(6,-22,htex))
    uv=np.stack((reflect(355-42*(zz+5)+10*np.sin(.26*xx),343,915),reflect(855+42*xx+14*np.sin(zz*.18),493,1203)))
    atlas=np.stack([map_coordinates(rgb[:,:,i],uv,order=1) for i in range(3)],axis=-1)
    Image.fromarray(np.uint8(np.clip(atlas*255,0,255))).save(OUT/'marrow-face.jpg',quality=96)
    np.save(OUT/'marrow-srgb.npy',np.asarray(Image.open(OUT/'marrow-face.jpg').convert('RGB')))
    uv3=np.broadcast_arrays(pz,px)
    relief=map_coordinates(gaussian_filter(rgb[:,:,1],1.15),uv3,order=1)
    relief=np.clip((relief-.23)/.46,0,1)
    cortical=np.clip((.34+.10*np.cos(x*.8+z*.41)-outline)/.19,0,1)
    face=-.93+.105*np.sin(x*.48)+.08*np.sin(z*.77+x*.23)
    side=np.clip((np.abs(x)-5.4)/2.6,0,1)
    face-=3.68*side**2*(3-2*side)
    base=ell(x-.24*(z+11.78),y,z,(-2.03,-.48,-11.84),(1.93,1.41,1.49))
    scallop=.11*np.sin(5.3*x+2*z)*np.cos(3.8*z+.73*y)+.048*np.sin(8.1*z-4.3*y)
    cavity=-base+scallop
    inflammation=np.exp(-np.maximum(cavity,0)**2/.56)
    # Shallow depressions are red-marrow-filled, with a thin glistening cut end on bony lamellae.
    depth=(1-cortical)*(.15*(1-relief)**1.7+.024*np.sin(z*8.8+x*5))
    face_field=y-face-depth + .030*np.sin(6*x+3*z)
    # Sparse anisotropic plates cross the wet section. The photographed marrow
    # still fills their interstices and supplies the fine-grained cut pattern.
    rng=np.random.default_rng(145)
    def band(sigma):
        v=gaussian_filter(rng.standard_normal(outline.shape,dtype='f'),sigma)
        return v/max(v.std(),1e-4)
    trab=.15*band((2.4,3.5,4.4))+.095*band((1.2,1.7,2.1))+.13*(relief-.64)-.095
    shallow=y-face
    floor=face_field-.083
    bridges=np.minimum(shallow-.012,trab)
    cortex_field=np.minimum(shallow,.27-outline)
    field=np.minimum(np.minimum(outline,cavity),np.maximum.reduce([floor,bridges,cortex_field]))
    strut=np.maximum(np.clip((.21-shallow)/.14,0,1)*np.clip((trab+.04)/.065,0,1),.43*relief)
    surface('alveolus',field,axes,{'cortex':cortical*(1-.86*inflammation),'congestion':inflammation,'strut':strut},.78)

def lesion():
    h=.034
    axes=[np.arange(a,b,h,dtype='f') for a,b in [(-2.45,2.45),(-2.1,1.9),(-1.95,2.1)]]
    x,y,z=np.ix_(*axes)
    rng=np.random.default_rng(41)
    shape=tuple(map(len,axes))
    def band(sig):
        u=gaussian_filter(rng.standard_normal(shape,dtype='f'),sig)
        return u/u.std()
    fold=.084*band((5.8,5.6,7.6))+.038*band((2.9,3.1,2.6))+.015*band((1.25,1.4,1.7))
    shell=ell(x-.31*z,y,z,(-.06,.08,-.06),(1.96,1.39,1.52))+.65*fold
    # A cut through the near side reveals the pocket. Its uneven lip is continuous with the wall.
    mouth=ell(x+.31*z,y,z+.32*x,(-.48,-1.09,-.19),(1.48,1.02,.89))
    opening=mouth+.074*band((6,5,7))+.14*np.sin(3.9*x+2.4*z)
    rind=np.minimum(shell,-opening)
    plane=-.95 + .17*x-.18*z+.038*band((9,7,8))+.008*band((3,3,2.9))
    fluid=np.minimum(np.minimum(shell-.105,opening+.034),y-plane)
    # A narrow neck blends the upper lesion wall into the attached apical tissue.
    neck=ell(x-.28*z,y,z,(.16,.05,1.01),(.74,.74,.77))+.4*fold
    rind=np.maximum(rind,neck)
    surface('granulation',rind,axes,{},.64)
    surface('exudate',fluid,axes,{'stained_margin':np.exp(-np.maximum(opening,0)*9)},.70)

if __name__=='__main__':
    outer=source(1254)
    np.savez_compressed(OUT/'molar-shell.npz',v=np.asarray(outer.vertices,'f'),f=np.asarray(outer.faces,'i'))
    bone()
    lesion()
