"""Measure the distance between the native cutting surfaces and the modelled nerve."""
import fcntl
import hashlib
import inspect
import json
import math
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np


def interval(points,faces,nerv):
    # Distance between two enclosing boxes bounds the surface separation from
    # below. Per-triangle boxes along the curved nerve retain its physical path.
    nerve_tris=nerv.points[nerv.faces]
    nlo,nhi=nerve_tris.min(axis=1),nerve_tris.max(axis=1)
    def lower(lo,hi):
        gap=np.maximum(0,np.maximum(lo-nhi,nlo-hi))
        return float(np.sqrt(np.min(np.einsum('ij,ij->i',gap,gap))))
    edges=points[faces]
    lo,hi=edges.min(axis=1),edges.max(axis=1)
    # Split long cut surfaces along their own extents; each group is an
    # enclosure. A positive result conservatively excludes any intersection.
    groups=[np.arange(len(faces))]
    for _ in range(3):
        children=[]
        for idx in groups:
            if len(idx)<8:
                children.append(idx);continue
            centres=(lo[idx]+hi[idx])/2
            dim=int(np.argmax(np.ptp(centres,axis=0)))
            children.extend(np.array_split(idx[np.argsort(centres[:,dim])],2))
        groups=children
    bound=min(lower(lo[idx].min(axis=0),hi[idx].max(axis=0)) for idx in groups)
    vertices=np.unique(faces)
    samples=points[vertices[::max(1,len(vertices)//72)]]
    upper=min(nerv.tree.find_nearest(pt.tolist())[3] for pt in samples)
    return [math.floor(bound*10000)/10000,math.ceil(upper*10000)/10000]


def measure_scene():
    import bpy
    here=Path(__file__).resolve().parent
    spec=json.loads(Path(sys.argv[sys.argv.index('--')+1]).read_text())
    runpy.run_path(str(here/spec['clearance_entry']),run_name='__main__')
    s=bpy.context.scene
    objects=bpy.data.objects
    from contact import MeshCache, use_render_modifiers
    archive=json.loads(Path(spec['audit']).read_text())
    source=archive['frames'][spec['start']-1:spec['start']-1+spec['count']]
    nerve=objects['Nerve2']
    parts=[objects[n] for n in archive['tools'] if n=='Round cutting bur' or n.startswith(('Cutting flute','Polished cutting land'))]
    use_render_modifiers(parts+[nerve])
    cache=MeshCache()

    rows=[]
    for i,original in enumerate(source):
        clock=original['source_frame'];s.frame_set(math.floor(clock),subframe=clock%1)
        dg=bpy.context.evaluated_depsgraph_get()
        for n in ('Mandible','RimOut','RimRam','M2Septum','GumLayer','CanalPlug'):
            if objects.get(n):objects[n].hide_render=True
        nr=cache.get(nerve,dg,clock)
        if nr is None:raise ValueError('Modelled nerve lacks evaluated volume')
        active={archive['tools'][j] for j in original['tools']}
        tools={}
        for ob in parts:
            if ob.name not in active or ob.hide_render:continue
            surf=cache.get(ob,dg,clock)
            tools[ob.name]=interval(surf.points,surf.faces,nr)
        cuts={}
        if spec['catalog_shot'] in ('drill','suction'):
            ob=objects['Buccal cortical bone to be removed']
            if not ob.hide_render:
                surf=cache.get(ob,dg,clock)
                if surf:cuts[ob.name]=interval(surf.points,surf.faces,nr)
        else:
            for name in ('ThirdMolar','Crown','Root','Superior root segment','Inferior root segment'):
                ob=objects[name]
                if ob.hide_render:continue
                ev=ob.evaluated_get(dg);mesh=ev.to_mesh()
                try:
                    indices={j for j,m in enumerate(mesh.materials) if m and ('dentin' in m.name.casefold() or 'fracture' in m.name.casefold())}
                    mesh.calc_loop_triangles()
                    triangles=np.array([t.vertices[:] for t in mesh.loop_triangles if t.material_index in indices],dtype=int)
                    if not len(triangles):continue
                    local=np.empty(len(mesh.vertices)*3,np.float32);mesh.vertices.foreach_get('co',local)
                    mx=np.asarray(ev.matrix_world);points=(local.reshape(-1,3)@mx[:3,:3].T+mx[:3,3])*1000
                    cuts[name]=interval(points,triangles,nr)
                finally:ev.to_mesh_clear()
        rows.append(dict(pose=i,source_frame=clock,tools=tools,cut_surfaces=cuts))
    active=[v[0] for row in rows for v in row['tools'].values()]
    if not active:
        raise ValueError('No active bur in the configured range')
    receipt=dict(input_hashes=spec['clearance_inputs'],nerve_object=nerve.name, evaluated_vertices=len(nr.points),
                 evaluated_triangles=len(nr.faces),part_names=[part.name for part in parts],rows=rows)
    out=Path(spec['out'])
    (out/'distances.json').write_text(json.dumps(receipt,ensure_ascii=False))
    print('Active bur poses',sum(bool(r['tools']) for r in rows),'conservative clearance mm',min(active),flush=True)


def inputs_for(geometry,shot):
    from recipe import LIB,WISDOM,digest,read
    config=read(geometry.with_name('audit.json'))
    if config.get('catalog_shot')!=shot:
        raise ValueError('The nerve and contact receipts must use the same native shot')
    if config.get('scene_entry'):
        entry=config['scene_entry']
        if Path(entry).name!=entry or Path(entry).suffix!='.py' or digest(Path(__file__).with_name(entry))!=config['scene_entry_sha256']:
            raise ValueError('The evaluated scene entry differs from the contact audit')
    elif config.get('fluid_base'):
        entry='aspirated_margin.py'
    elif config.get('cut_face_base'):
        entry='cortical_cut.py'
    elif config.get('surface_base'):
        entry='posterior_field.py' if config.get('posterior_field') else 'surface_scene.py'
        if config.get('coronal_purchase'):
            entry='elevator_purchase.py'
    elif config.get('visible_lumen'):
        entry='stationary_cortex.py'
    elif config.get('spray_base') and shot=='drill':
        entry='section_spray.py'
    else:
        raise ValueError('Missing registered geometry entry for '+shot)
    name='astra_surgery/draft5/surgery_draft5.blend'
    hashes=dict(scene=LIB['archive'][name],native_range=geometry.parent.name,
                contact_sha256=digest(geometry),poses_sha256=digest(Path(config['audit'])),
                measurement_sha256=digest(Path(__file__)),archive_source_note=digest(WISDOM/'SOURCES.md'))
    return config,entry,hashes


def receipt_for(geometry,shot):
    from recipe import KIT,SCENE,digest,read,save
    config,entry,hashes=inputs_for(geometry,shot)
    legacy=geometry.parent/('canal_clearance_'+shot+'.json')
    if legacy.is_file() and not (config.get('cut_face_base') or config.get('scene_entry')):
        previous=read(legacy)
        recorded=previous.get('input_hashes',{})
        method='\n'.join(inspect.getsource(fn).rstrip() for fn in (interval,measure_scene))
        same_method=hashlib.sha256(method.encode()).hexdigest()=='dcd5fb763ea3cd46c7bbec5d81d278b48d247eae1cda07019445a1ad660fee7b'
        same_inputs=all(recorded.get(k)==v for k,v in hashes.items() if k!='measurement_sha256')
        if same_method and same_inputs:
            if recorded.get('measurement_sha256')=='5a94cfc0b6bedfac33a8426733ea45870aedac6cf079acf25a5d7c62147a833c':
                return legacy,previous
            if shot in ('drill','suction') and not config.get('posterior_field'):
                evidence=read(Path(__file__).with_name('evidence')/'clinical_surface_geometry.json')['nerve']['shots'][shot]
                if digest(legacy)==evidence['measurement_file_sha256']:
                    return legacy,previous
    # Keep the archived measurements addressable. A later CT milling path
    # can reposition the handpiece after the earlier camera and spray setup.
    hashes['scene_entry']=entry
    key=hashlib.sha256(json.dumps(hashes,sort_keys=True).encode()).hexdigest()[:16]
    path=legacy.with_name(legacy.stem+'_'+key+'.json')
    with path.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        measured=read(path) if path.is_file() else {}
        if measured.get('input_hashes')!=hashes:
            if digest(SCENE)!=hashes['scene']:
                raise ValueError('Surgery scene differs from the registered nerve source')
            with tempfile.TemporaryDirectory(dir=geometry.parent) as tmp:
                work=Path(tmp)
                spec=work/'config.json'
                # The cortical shelf and its held final pose initialize during the
                # first native frame change after the scene scripts attach their handlers.
                initial=[0] if shot in ('drill','suction') else []
                save(spec,dict(config,count=len(read(geometry)['frames']),mode='render',out=str(work),frames=initial,
                               clearance_entry=entry,clearance_inputs=hashes))
                with path.with_suffix('.log').open('w') as log:
                    subprocess.run([KIT/'blender/launch.py','-b','--factory-startup',SCENE,'-t','4',
                                    '--python-exit-code','1','-P',Path(__file__).resolve(),'--',spec],
                                   stdout=log,stderr=subprocess.STDOUT,check=True)
                measured=read(work/'distances.json')
                if measured['input_hashes']!=hashes:
                    raise ValueError('Mismatched native nerve measurement')
                save(path,measured)
    return path,measured


if __name__=='__main__':
    measure_scene()
