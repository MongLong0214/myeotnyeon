"""Carry one coronal fracture from the second cut through retrieval and the tray."""
import json
import runpy
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix


def fracture_depth(x,z):
    radius=np.minimum(1.58,np.hypot((x-.18)/4.10,(z-1.50)/2.49))
    return (-3.84+1.47*radius**2.25+.12*x+.082*(z-1.3)
            +.10*np.sin(.78*x+.54*z)+.033*np.sin(2.1*x-.84*z))


def fracture_cutter(piece, dentin):
    mesh=piece.data
    xs=np.linspace(-4.9,5.25,37)
    zs=np.linspace(-1.6,5.1,28)
    nx,nz=len(xs),len(zs)
    vertices,faces=[],[]
    for side in (0,1):
        for j,z in enumerate(zs):
            for i,x in enumerate(xs):
                depth=fracture_depth(x,z)
                vertices.append((x*.001,(depth if side else -8.)*.001,z*.001))
                if i and j:
                    n=side*nx*nz+j*nx+i
                    face=(n-nx-1,n-nx,n,n-1)
                    faces.append(face[::-1] if side else face)
    perimeter=[*range(nx),
               *(j*nx+nx-1 for j in range(1,nz)),
               *range(nx*nz-2,(nz-1)*nx-1,-1),
               *range((nz-2)*nx,0,-nx)]
    count=nx*nz
    for i,a in enumerate(perimeter):
        b=perimeter[(i+1)%len(perimeter)]
        faces.append((a,a+count,b+count,b))
    cut=bpy.data.meshes.new('Curved coronal fracture at the superior dentin margin')
    cut.from_pydata(vertices,[],faces)
    cut.update()
    cut.materials.append(dentin)
    for face in cut.polygons:
        face.use_smooth=True
    # The moving fragment and the gauze copy share the source voxel chart.
    # Continue it across the fresh surface so the patient attenuation follows
    # the fragment even as it turns away from the elevator.
    name='Patient molar CBCT voxel'
    field=mesh.attributes[name]
    chart=np.asarray([v.vector[:] for v in field.data])
    points=np.asarray([v.co[:] for v in mesh.vertices])
    affine=np.linalg.lstsq(np.c_[points,np.ones(len(points))],chart,rcond=None)[0]
    cut_field=cut.attributes.new(name,'FLOAT_VECTOR','POINT')
    cut_field.data.foreach_set('vector',np.ascontiguousarray(np.c_[vertices,np.ones(len(vertices))]@affine,'f4').ravel())
    cutter=bpy.data.objects.new(cut.name,cut)
    bpy.context.scene.collection.objects.link(cutter)
    cutter.parent=piece
    cutter.matrix_parent_inverse=Matrix.Identity(4)
    cutter.hide_render=True
    cutter.display_type='WIRE'
    mod=piece.modifiers.new('Continuous coronal dentin within the cementum','BOOLEAN')
    mod.operation,mod.solver,mod.material_mode,mod.object='DIFFERENCE','EXACT','TRANSFER',cutter
    bevel=piece.modifiers.new('Chipped shoulder of the superior root','BEVEL')
    bevel.width,bevel.segments,bevel.limit_method,bevel.angle_limit=.00020,3,'ANGLE',.64
    return cutter


def main(spec):
    name='Retrieved superior root segment' if spec['catalog_shot']=='specimen' else 'Superior root segment'
    piece=bpy.data.objects[name]
    cutter=None
    removed=[]
    def dress(scene,*unused):
        nonlocal cutter
        dentin=next((m for m in piece.data.materials if m and m.name.startswith('Dentin • fresh fracture |')),None)
        if dentin is None or not piece.data.attributes.get('Patient molar CBCT voxel'):
            return
        # The swept section must be upstream of the final rounded shoulder.
        # Its operand is attached by the existing section-channel constructor.
        if spec['catalog_shot']!='specimen' and not piece.modifiers.get('Coronal section Superior root segment'):
            raise ValueError('Missing native coronal cut on the superior root')
        bpy.app.handlers.frame_change_post.remove(dress)
        cutter=fracture_cutter(piece,dentin)
        for strand in piece.children:
            if strand.type!='CURVE' or not strand.name.startswith('Periodontal tuft '):
                continue
            origin=strand.data.splines[0].bezier_points[0].co
            x,y,z=(piece.matrix_world.inverted() @ strand.matrix_world @ origin)*1000
            if y>=fracture_depth(x,z):
                continue
            # The cementum that supported this strand went with the cut.
            # Its animated visibility still belongs to the original delivery.
            for ray in ('camera','shadow','glossy','transmission','diffuse','volume_scatter'):
                setattr(strand,'visible_'+ray,False)
            removed.append(strand.name)
    bpy.app.handlers.frame_change_post.append(dress)
    runpy.run_path(str(Path(__file__).with_name(spec['superior_base'])),run_name='__main__')
    if cutter is None:
        raise ValueError('The superior root is missing its registered coronal fracture')
    if spec['mode']=='audit':
        evaluated=piece.evaluated_get(bpy.context.evaluated_depsgraph_get())
        faces=[face for face in evaluated.data.polygons
               if evaluated.data.materials[face.material_index].name.startswith('Dentin • fresh fracture |')]
        if not faces:
            raise ValueError('The coronal dentin disappeared from the delivered fragment')
        coords=1000*np.asarray([v.co[:] for v in evaluated.data.vertices])
        x,y,z=coords.T
        on_face=np.abs(y-fracture_depth(x,z))<.015
        if np.count_nonzero(on_face)<20:
            raise ValueError('The registered curved dentin is missing from the evaluated root')
        path=Path(spec['out'])/'geometry.json'

        result=json.loads(path.read_text())
        result['superior_fracture']=dict(root=name,resected_ligament_insertions=sorted(removed),coronal_dentin_faces=len(faces),
                                         vertices_on_curved_face=int(np.count_nonzero(on_face)),
                                         evaluated_vertices=len(evaluated.data.vertices))
        path.write_text(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    main(json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text()))
