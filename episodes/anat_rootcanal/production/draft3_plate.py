"""Project the original photographed marrow detail at native sampling density."""
import ctypes
import os
import struct
import subprocess
import zlib
from pathlib import Path
import bpy
import numpy as np

P=Path(__file__).resolve().parent;C=P/'.cache/d3'
surface_pass = bool(os.getenv('D3_SURFACE_PASS'))
out=C/('specimen-surfaces' if surface_pass else 'marrow-detail');out.mkdir(exist_ok=True)
lib=C/'marrow-raster.dylib'
if not lib.exists() or lib.stat().st_mtime<(P/'draft3_plate.c').stat().st_mtime:
    subprocess.run(['cc','-O3','-dynamiclib',str(P/'draft3_plate.c'),'-o',str(lib)],check=True)
draw=ctypes.CDLL(str(lib)).raster
ptr=ctypes.c_void_p
draw.argtypes=[ctypes.c_int,ptr,ctypes.c_int,ptr,ptr,ptr,ptr];draw.restype=None
S=bpy.context.scene;camera=S.camera
jaw=S.objects['Mandible • cortical socket and marrow']
mesh=jaw.data
vertices=np.empty(len(mesh.vertices)*3,'f')
mesh.vertices.foreach_get('co',vertices)
vertices=vertices.reshape(-1,3)
def mask_field(name):
    v=np.empty(len(vertices),'f');mesh.attributes[name].data.foreach_get('value',v)
    return v
alpha=(1-.97*mask_field('cortex'))*(1-.34*mask_field('congestion'))*(1-.45*mask_field('strut'))
attrs=np.ascontiguousarray(np.column_stack(((vertices[:,0]+23)/46,(6-vertices[:,2])/28,alpha)),'f')
static={}
def geometry(o,ev,frame):
    keys=getattr(o.data,'shape_keys',None)
    dynamic = (keys is not None or (o.type == 'CURVE' and o.data.animation_data)
               or any(mod.type == 'BOOLEAN' for mod in o.modifiers))
    if not dynamic and o.name in static:return static[o.name]
    mesh=ev.to_mesh()
    try:
        mesh.calc_loop_triangles()
        v=np.empty(len(mesh.vertices)*3,'f');mesh.vertices.foreach_get('co',v)
        fs=np.empty(len(mesh.loop_triangles)*3,'i');mesh.loop_triangles.foreach_get('vertices',fs)
        result=(v.reshape(-1,3),fs)
    finally:ev.to_mesh_clear()
    if not dynamic:static[o.name]=result
    return result

def rgba_png(path,a):
    def chunk(kind,data):
        return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
    lines=b''.join(b'\0'+row.tobytes() for row in a)
    raw=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',540,960,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(lines,2))+chunk(b'IEND',b'')
    temp=path.with_suffix('.writing');temp.write_bytes(raw);temp.replace(path)
if (C/'marrow-srgb.npy').exists():
    tex=np.load(C/'marrow-srgb.npy')
else:
    # The standalone .blend also contains the original projected colour atlas.
    im=bpy.data.images['marrow-face.jpg'];w,h=im.size
    values=np.empty(w*h*4,'f');im.pixels.foreach_get(values)
    linear=values.reshape(h,w,4)[::-1,:,:3]
    tex=np.uint8(np.clip(np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)*255+.5,0,255))

ids=list(map(int,os.environ['D3_FRAMES'].split(','))) if 'D3_FRAMES' in os.environ else [*range(0,150),*range(166,529),*range(559,750),*range(915,930)]
for f in ids:
    dest=out/f'{f:04}.png'
    if dest.exists() and not os.getenv('D3_REDO'):continue
    S.frame_set(f)
    graph=bpy.context.evaluated_depsgraph_get()
    cam=camera.evaluated_get(graph)
    vp=np.asarray(cam.calc_matrix_camera(graph,x=540,y=960)@cam.matrix_world.inverted())
    zbuf=np.full((960,540),4,'f');mapping=np.zeros((960,540,3),'f')
    # Only the cut bone writes colour. Everything nearer writes an occlusion mask.
    obs=[jaw]+[o for o in S.objects if o!=jaw and not o.hide_render and o.type in ('MESH','CURVE') and o.name not in ('Buccal background fold','Posterior fold')]
    for o in obs:
        ev=o.evaluated_get(graph)
        mat=vp@np.asarray(ev.matrix_world)
        bb=np.asarray(ev.bound_box)
        b=bb@mat[:,:3].T+mat[:,3]
        if any(np.all(b[:,ax]*sgn>b[:,3]) for ax in [0,1] for sgn in [-1,1]):continue
        v,faces=geometry(o,ev,f)
        if not len(faces):continue
        clip=np.ascontiguousarray(v@mat[:,:3].astype('f').T+mat[:,3].astype('f'),'f')
        fields = attrs if o==jaw else None
        if surface_pass:
            fields = None
            if o.name == 'Apical pocket • exposed fluid':
                fields = np.ascontiguousarray(np.column_stack(((v[:,0]+2.1)/4.2,(v[:,2]+1.5)/3,np.ones(len(v)))),dtype='f')
            elif o.name.startswith('Section •'):
                fields = np.ascontiguousarray(np.column_stack(((v[:,0]+6.6)/13.2,(9-v[:,2])/21.5,np.full(len(v),.5))),dtype='f')
            elif o.name=='Chamber • wet tissue':
                fields = np.ascontiguousarray(np.column_stack(((v[:,0]+6.6)/13.2,(9-v[:,2])/21.5,np.full(len(v),.75))),dtype='f')
        draw(len(faces)//3,faces.ctypes.data,len(v),clip.ctypes.data,fields.ctypes.data if fields is not None else None,zbuf.ctypes.data,mapping.ctypes.data)
    if surface_pass:
        # Subpixel coverage and lens blur are applied by the compositor to the masks.
        a=np.uint8(np.clip(mapping,0,1)*255+.5)
        extra=np.full((960,540),255,'uint8')
        tooth=(a[:,:,2]==128)|(a[:,:,2]==191)
        # Preserve subpixel position in the photographed saw marks at macro magnification.
        uv=np.uint16(np.clip(mapping[tooth,:2],0,1)*4095+.5)
        a[tooth,:2]=uv>>4
        extra[tooth]=((uv[:,0]&15)<<4)|(uv[:,1]&15)
        rgba_png(dest,np.dstack((a,extra)))
        continue
    h,w=tex.shape[:2]
    # Bilinear sample before compositing. Across a foreground boundary the
    # compositor erodes the matte by one pixel to preserve rendered defocus.
    a=np.zeros((960,540,4),dtype=np.uint8);mask=mapping[:,:,2]>.008
    uv=mapping[mask];x=np.clip(uv[:,0]*(w-1),0,w-1.001);y=np.clip(uv[:,1]*(h-1),0,h-1.001)
    i=x.astype(int);j=y.astype(int);x=(x-i)[:,None];y=(y-j)[:,None]
    a[mask,:3]=(1-y)*((1-x)*tex[j,i]+x*tex[j,i+1])+y*((1-x)*tex[j+1,i]+x*tex[j+1,i+1])
    a[mask,3]=np.uint8(255*np.clip(uv[:,2],0,1))
    rgba_png(dest,a)
    if f%60==0:print('marrow detail',f,flush=True)
