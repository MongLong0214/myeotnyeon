"""Build the repaired surgery reference on verified source poses and audit it once."""
import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image
from recipe import DB, HERE, KIT, LIB, RECORDINGS, SCENE, WISDOM, assets, digest, read, save, stage_dentin
from compose import assemble, caption_spans, paint_frame, mix_audio
from render import intact
from trial import audit_once
from quality import playback, reference, surgery_reference

# Native plate numbering starts at one; each selected pose occupies one output frame.
CUT = {name:(item['source_start'],item['frames'],item['camera'],item['caption'],item['stage'],item['sfx'])
       for name,item in LIB['surgery_ranges'].items()}
CHANNEL_SHOTS={'fracture','section','separate','elevate','divide_roots','deliver_first_root','deliver_root','specimen'}
CORONAL_ELEVATOR_SHOTS={'fracture','separate','elevate','divide_roots'}
STAGES=['마취','절개','골 삭제','분할','발치','세척','봉합']


def audited_range(folder,count):
    try:
        rows=read(folder/'geometry.json')['frames']
        if [row['f'] for row in rows]!=list(range(count)):
            return False
        # Earlier cache editions wrote preliminary geometry before their last
        # check. Their completed Blender log distinguishes a finished range.
        log=(folder/'audit.log').read_text(errors='replace')
        last=log.rsplit('Starting registered geometry audit',1)[-1].rsplit('Read blend:',1)[-1]
        return last.rstrip().endswith('Blender quit') and 'Traceback' not in last
    except (OSError,ValueError,KeyError,TypeError):
        return False


def review_regions(segments,rinse=False,closure=False,trim=False,matched=False,clinical_detail=False,swaged_needle=False,clinical_surfaces=False):
    # Use local poses so a longer preceding take shifts the crop with the edit.
    points={}
    if rinse:
        points['irrigate']=[(15,'Cannula and socket rim',[0,505,1079,1505]),
                            (40,'Socket bed after drainage',[0,505,1079,1505])]
    if closure:
        points['section']=[(f,'Section label at bur withdrawal',[45,567,519,883]) for f in (59,60,62,64)]
        points['suture']=[(f,'Needle holder and suture ends',[0,565,1030,1020]) for f in (42,43,44,46)]
        points['fracture']=[(f,'Elevator and crown on returning shot',[52,580,510,875]) for f in (0,1)]
    if trim:
        points.setdefault('suture',[]).extend((f,'Suture ends and scissor bite',[160,635,1000,1080]) for f in (59,76,88,101,105,117))
    if matched:
        points['section']=[(f,'Bur, retrieved cusp and enamel marker',[0,475,1079,1270]) for f in (8,32,59,60,62,64)]
        points['separate']=[(f,'Tooth exterior as the elevator opens the groove',[35,483,1079,1260]) for f in (15,16)]
        points['fracture'].extend((f,'Tooth surface through the return cut',[0,420,1079,1250]) for f in (14,15))
        points['elevate']=[(f,'Crown leaving the retained roots',[0,416,1079,1340]) for f in (20,35)]
        points['suction']=[(f,'Suction inlet and retiring bur',[0,384,1079,1320]) for f in (0,1,11,18)]
        points['suture'].extend((f,'Needle placement and secured stitch',[0,460,1079,1200]) for f in (22,23,80))
    if clinical_detail:
        points.setdefault('suture',[]).extend((f,'Curved needle entering and emerging from the gum',[60,480,1000,1260])
                                               for f in (11,12,16,24,31,32,33,35,36))
        points.setdefault('suction',[]).extend((f,'Wet gingival cuff, cortical rim and bevel',[0,500,1079,1600]) for f in (8,16))
        points['deliver_first_root']=[(f,'First root clears and the remaining root stays visible',[0,500,1079,1510])
                                      for f in (36,56,66,71)]
        points['deliver_root']=[(f,'Last root clears the recessed bed',[0,550,1079,1510]) for f in (41,49,52)]
        points['specimen']=[(f,'Three specimen outlines at and after release',[0,455,1079,1520]) for f in (24,39,54)]
    if clinical_surfaces:
        points['deliver_first_root'].extend((f,'Cheek beside the retrieved first root',[730,1370,1079,1900])
                                            for f in (27,56,66))
        points['irrigate'].append((49,'Attached buccal flap after drainage',[0,1275,1079,1730]))
    if any(shot in ('tie_stitch','locking_stitch') for shot,*_ in segments):
        points['tie_stitch']=[(f,'Both tissue bites, instrument tie and visible scissor contact',[0,420,1079,1450])
                              for f in (0,12,24,33,43,46,65,67,70)]
        points['canal_scan']=[(f,'Same-patient oblique CBCT through the molars and mandibular canal',[0,480,1079,1450])
                              for f in (0,17,35)]
        points['deliver_first_root'].extend((f,'Socket wall on the adjacent molar side',[45,624,273,935])
                                             for f in (27,65,68))
    if any(shot=='locking_stitch' for shot,*_ in segments):
        points['locking_stitch']=[(f,'First crossing, reversed working ends, securing crossing and trim',[0,420,1079,1450])
                                  for f in (14,25,34,43,50,55,62,68,79,99,100,105,115)]
        points['nerve_section']=[(f,'Operative nerve in its bony canal beneath the third molar',[0,480,1079,1435]) for f in (0,15,31)]
        points['reflect']=[(17,'Covered surgical field above the reflected flap',[860,0,1079,460])]
        points['suction'].extend((f,'Bur shank withdrawing across the wound lip',[0,480,680,1190]) for f in (2,3,4))
        points['specimen'].append((28,'Underside of the first root on the gauze',[274,1240,842,1800]))
    if swaged_needle:
        points['suture'].extend((f,'Holder regrasp and swage through both tissue margins',[0,350,1079,1460])
                                for f in (34,39,42,46,53,58,69))
    cursor=0
    result=[]
    for shot,start,end,*_ in segments:
        result.extend(dict(id=name,frame=cursor+pose-start,box=box) for pose,name,box in points.get(shot,())
                      if start<=pose<end)
        cursor+=end-start
    return result


# Sensor width multiplier for every archived camera, and fixed cameras shared by groups of steps
# (shot -> archived camera, archive row whose pose it takes, field). A case sets both before building.
FIELD_OF_VIEW=1
GROUP_CAMERAS={}
# Shots a case shows more slowly: shot -> factor on its frame count (steady_clock.stretch).
STRETCH={}


class ArchiveShots:
    size=(360,640)

    def __init__(self,root,cortical_window=False,finish_surfaces=False,section_detail=False,ct_jaw=False,socket_wash=False,tracked_closure=False,wound_surfaces=False,trim_stitch=False,blend_cortex=False,swept_section=False,wet_detail=False,intact_mucosa=False,matched_surfaces=False,visible_pull=False,fixed_cortex=False,clinical_detail=False,swaged_needle=False,clinical_surfaces=False,posterior_field=False,clinical_finish=False):
        self.root=root
        self.cortical_window=cortical_window
        self.finish_surfaces=finish_surfaces
        self.section_detail=section_detail
        self.socket_wash=socket_wash
        self.tracked_closure=tracked_closure
        self.wound_surfaces=wound_surfaces
        self.trim_stitch=trim_stitch
        self.blend_cortex=blend_cortex
        self.swept_section=swept_section
        self.wet_detail=wet_detail
        self.intact_mucosa=intact_mucosa
        self.matched_surfaces=matched_surfaces
        self.visible_pull=visible_pull
        self.fixed_cortex=fixed_cortex
        self.clinical_detail=clinical_detail
        self.swaged_needle=swaged_needle
        self.clinical_finish=clinical_finish
        if clinical_finish and not posterior_field:
            raise ValueError('The securing throw and native nerve section require the registered posterior field')
        self.posterior_field=posterior_field
        if posterior_field and not (ct_jaw and clinical_surfaces):
            raise ValueError('Posterior access uses the CT orientation and the registered surface scene')
        self.clinical_surfaces=clinical_surfaces
        if clinical_surfaces and not swaged_needle:
            raise ValueError('The clinical field edit requires the continuous swaged-needle passage')
        if clinical_surfaces:
            self.dentin,self.dentin_image=stage_dentin(root.parent/'assets')
        if swaged_needle and not (clinical_detail and visible_pull and trim_stitch):
            raise ValueError('The swaged needle uses the registered clinical closure and trim')
        if clinical_detail and not fixed_cortex:
            raise ValueError('The finished operative field requires a stationary post-drill cortex')
        if fixed_cortex and not matched_surfaces:
            raise ValueError('Fixing the cortical pose requires the matched drill and suction ranges')
        if visible_pull and not matched_surfaces:
            raise ValueError('The traction insert requires the matched operative edit')
        if matched_surfaces and not (swept_section and wet_detail and trim_stitch):
            raise ValueError('Surface matching requires the swept channel, fluid detail and timed suture trim')
        if wet_detail and not (socket_wash and wound_surfaces):
            raise ValueError('Wet detail requires the verified FLIP rinse, wall and socket floor')
        self.cut=CUT.copy()
        if ct_jaw:
            from prepare_mandible import ensure_registered
            ensure_registered(root.parent/'assets',DB/'obj/isa_BP3D_4.0_obj_99/FJ3289.obj')
        if cortical_window:
            ordered={}
            for shot,item in LIB['surgery_ranges'].items():
                if ct_jaw and shot=='inject':
                    ordered['locate_jaw']=LIB['surgery_jaw_location']
                    if posterior_field:
                        ordered['canal_scan']=LIB['surgery_inserts']['canal_scan']
                        if clinical_finish:
                            ordered['nerve_section']=LIB['surgery_inserts']['nerve_section']
                if shot=='deliver_root':
                    ordered.update(LIB['surgery_root_insertions'])
                ordered[shot]=item|item.get('window_edit',{})
                if posterior_field and shot=='suture':
                    stitch='locking_stitch' if clinical_finish else 'tie_stitch'
                    ordered[stitch]=LIB['surgery_inserts'][stitch]
                if finish_surfaces or (tracked_closure and shot=='suture'):
                    ordered[shot].update(item.get('finish_edit',{}))
            if matched_surfaces:
                # The bur is still touching cortex through archive pose 352.
                # Keep that interval on the milling camera and its motor cue.
                ordered['drill']['frames']=353-ordered['drill']['source_start']
                end=ordered['suction']['source_start']+ordered['suction']['frames']
                ordered['suction'].update(source_start=353,frames=end-353)
            if trim_stitch:
                if not tracked_closure:
                    raise ValueError('Showing the final scissor bite requires the continuous withdrawal')
                ordered['suture']['frames']=119
            self.cut={shot:(item['source_start'],item['frames'],item['camera'],item['caption'],item['stage'],item['sfx'])
                      for shot,item in ordered.items()}
        self.archived={}
        for shot,factor in STRETCH.items():
            start,frames,*rest=self.cut[shot]
            self.archived[shot]=frames
            self.cut[shot]=(start,round(frames*factor),*rest)
        self.root.mkdir(parents=True,exist_ok=True)
        self.audit=WISDOM/'penetration_report.json'
        self.inputs={}
        for name,expected in LIB['archive'].items():
            path=WISDOM/name
            if digest(path)!=expected:
                raise ValueError('Source drift: '+name)
            self.inputs[name]=expected
        if not read(self.audit)['ok']:
            raise ValueError('Source contact gate failed')

    def load(self,shot,count,mode,frames,base=False):
        if mode=='render' and self.size==(1080,1920) and len(frames)>12:
            ordered=list(frames)
            rendered=0
            for i in range(0,len(ordered),12):
                path,added=self.load(shot,count,mode,ordered[i:i+12],base)
                rendered+=added
            return path,rendered
        if shot=='canal_scan':
            from canal_scan import load_range
            return load_range(self.root,mode,frames,self.size)
        start,expected,camera,*_=self.cut[shot]
        delivery_range=shot in ('deliver_first_root','deliver_root') or (self.clinical_finish and shot=='divide_roots')
        if count!=expected:
            raise ValueError('Unexpected registered range')
        script=HERE/'archive_scene.py'
        original=CUT.get(shot)
        pose_range=original if original and original[:3]==self.cut[shot][:3] else self.cut[shot]
        identity=[shot,pose_range,self.inputs,digest(script),digest(HERE/'contact.py')]
        if self.cortical_window and not base:
            if shot in ('deliver_first_root','deliver_root') and not self.clinical_detail:
                original,rendered=self.load(shot,count,mode,frames,base=True)
                out=self.root/(original.name+'-root-crop-072')
                out.mkdir(exist_ok=True)
                if mode=='audit':
                    info=read(original/'geometry.json')
                    if any(r['leader'] for r in info['frames']):
                        raise ValueError('The delivery reframe requires unlabelled footage')
                    info['crop_xywh']=[.14,.015,.72,.72]
                    save(out/'geometry.json',info)
                    save(out/'audit.json',dict(read(original/'audit.json'),catalog_shot=shot))
                else:
                    for f in frames:
                        path=out/f'{f:04}.png'
                        if not intact(path,self.size):
                            with Image.open(original/path.name) as im:
                                w,h=im.size
                                bounds=tuple(round(x) for x in (.14*w,.015*h,.86*w,.735*h))
                                im.crop(bounds).resize(im.size,Image.Resampling.LANCZOS).save(path)
                return out,rendered
            if shot in ('reflect','drill','suction'):
                script=HERE/'cortical_window.py'
                identity.append(digest(script))
        if self.finish_surfaces and shot in ('fracture','reflect','drill','suction','section','separate','elevate',
                                             'divide_roots','deliver_first_root','deliver_root','irrigate','specimen','suture'):
            script=HERE/'finish_surfaces.py'
            identity.extend((digest(script),digest(HERE/'alveolar_support.py')))
        if self.section_detail:
            script=HERE/'section_detail.py'
            identity.extend((digest(script),digest(HERE/'gingival_collar.py')))
            if shot in ('fracture','drill'):
                script=HERE/'shot_camera.py'
                identity.append(digest(script))
        if self.swept_section and shot in CHANNEL_SHOTS:
            script=HERE/'section_channel.py'
            identity.extend((digest(script),digest(HERE/'root_surface.py')))
            if self.matched_surfaces:
                script=HERE/'tooth_continuity.py'
                identity.extend((digest(script),digest(HERE/'wound_fold.py'),digest(HERE/'wound_film.py')))
                if shot=='section':
                    script=HERE/'section_spray.py'
                    identity.extend((digest(HERE/'cusp_view.py'),digest(script)))
        if shot=='locate_jaw':
            script=HERE/'ct_location.py'
            identity=[shot,self.cut[shot][:3],self.inputs,digest(script),LIB['ct_mandible']]
        scene_base=script.name
        if shot=='irrigate' and self.socket_wash:
            script=HERE/'socket_irrigation.py'
            identity.extend((scene_base,digest(script)))
        if shot=='suture' and self.tracked_closure:
            if scene_base=='archive_scene.py':
                scene_base='finish_surfaces.py'
            script=HERE/'needle_withdrawal.py'
            identity.extend((scene_base,digest(HERE/scene_base),digest(script)))
        stitch_base=None
        draw_base=None
        settled_geometry=None
        if shot=='suture' and self.trim_stitch:
            stitch_base=scene_base
            scene_base='tied_stitch.py'
            identity.extend((scene_base,digest(HERE/scene_base)))
            if self.visible_pull and not base:
                draw_base=stitch_base
                if self.swaged_needle:
                    stitch_base='needle_pass.py'
                    identity.extend((digest(HERE/stitch_base),digest(HERE/'suture_thread.py')))
                else:
                    settled,_=self.load(shot,count,'audit',[],base=True)
                    settled_geometry=settled/'geometry.json'
                    stitch_base='draw_suture.py'
                    identity.extend((digest(HERE/stitch_base),digest(settled_geometry)))
        wound_base=None
        if self.wound_surfaces and (delivery_range or shot=='irrigate'):
            if shot=='irrigate' and not self.socket_wash:
                raise ValueError('Repairing the socket floor requires the registered simulated rinse')
            wound_base=scene_base
            identity.extend((wound_base,digest(HERE/'wound_surface.py'),digest(HERE/'wound_film.py')))
            if self.clinical_finish:
                identity.extend((digest(HERE/'retrieval_margin.py'),digest(HERE/'lingual_attachment.py')))
                if self.posterior_field:
                    identity.extend((digest(HERE/'retromolar_fold.py'),digest(HERE/'evidence/released_lingual_edge.json'),
                                     digest(HERE/'marginal_blood.py')))
            if shot=='irrigate':
                scene_base='wound_surface.py'
            else:
                script=HERE/'wound_surface.py'
        optics_base=None
        if self.wet_detail and shot=='irrigate':
            optics_base=wound_base
            wound_base='rinse_optics.py'
            identity.extend((wound_base,digest(HERE/wound_base)))
            if self.clinical_finish:
                identity.extend((digest(HERE/'released_socket.py'),digest(HERE/'evidence/seated_root_underside.json'),
                                 digest(HERE/'vestibular_attachment.py'),digest(HERE/'buccal_cuff.py'),
                                 digest(HERE/'evidence/released_buccal_edge.json'),digest(HERE/'evidence/folded_mucosa_fit.json')))
        fold_base=None
        # The preparation range already folds the flap in tooth_continuity.py.
        if self.wet_detail and (shot in ('deliver_first_root','deliver_root') or self.intact_mucosa and shot=='irrigate'):
            fold_base=wound_base
            wound_base='wound_fold.py'
            identity.extend((wound_base,digest(HERE/wound_base)))
        cortex_base=None
        if self.blend_cortex and shot in ('reflect','drill','suction'):
            cortex_base=script.name
            script=HERE/'cortical_margin.py'
            identity.extend((cortex_base,digest(script)))
        if self.matched_surfaces and shot=='reflect':
            script=HERE/'flap_view.py'
            identity.append(digest(script))
        mucosa_base=None
        if self.intact_mucosa and shot in ('inject','incise_wisdom'):
            if not self.section_detail:
                raise ValueError('The continuous mucosa requires the registered instrument view')
            mucosa_base=script.name
            script=HERE/'intact_mucosa.py'
            identity.extend((mucosa_base,digest(script)))
            if shot=='incise_wisdom':
                script=HERE/'blade_grind.py'
                identity.append(digest(script))
        aspiration_base=None
        if self.wet_detail and shot=='suction':
            aspiration_base=script.name
            script=HERE/'aspiration_view.py'
            identity.extend((aspiration_base,digest(script)))
            if self.matched_surfaces:
                script=HERE/'aspirator_clearance.py'
                identity.append(digest(script))
        if self.fixed_cortex and shot=='suction':
            script=HERE/'stationary_cortex.py'
            identity.extend((digest(script),digest(HERE/'wound_fold.py'),digest(HERE/'wound_film.py')))
        if self.clinical_detail and self.visible_pull and shot=='suture' and not base:
            identity.append('continuous-needle-bites')
            if self.swaged_needle and not self.clinical_finish:
                identity.append('seven-frame-needle-regrasp')
        if self.clinical_detail and shot in CHANNEL_SHOTS:
            identity.append(digest(HERE/'dentin_texture.py'))
        if self.clinical_detail and shot=='suction':
            identity.append(digest(HERE/'marginal_blood.py'))
        if self.clinical_detail and shot=='drill':
            script=HERE/'section_spray.py'
            identity.extend(('osseous-coolant',digest(script)))
        cut_face=self.clinical_finish and shot in ('reflect','drill','suction')
        if cut_face and shot=='drill':
            identity.append(digest(HERE/'aspirated_margin.py'))
        if cut_face:
            identity.extend((digest(HERE/'cortical_cut.py'),LIB['clinical_cbct']['sha256'],
                             digest(HERE/'evidence/mandibular_section_fit.json')))
        if self.clinical_finish and shot=='elevate':
            identity.append(digest(HERE/'crown_release.py'))
        if self.clinical_finish and shot=='divide_roots':
            identity.append(digest(HERE/'groove_entry.py'))
        if self.clinical_finish and shot=='deliver_first_root':
            identity.append(digest(HERE/'lateral_root.py'))
        if self.clinical_finish and shot in ('deliver_first_root','deliver_root'):
            identity.extend((digest(HERE/'release_wall.py'),digest(HERE/'vestibular_attachment.py'),digest(HERE/'buccal_cuff.py'),
                             digest(HERE/'evidence/released_buccal_edge.json'),digest(HERE/'evidence/folded_mucosa_fit.json')))
        if self.clinical_finish and shot in ('deliver_first_root','specimen'):
            identity.append(digest(HERE/'superior_fracture.py'))
        if self.clinical_finish and shot in ('deliver_root','specimen'):
            identity.append(digest(HERE/'fracture_margin.py'))
        if cut_face and shot in ('drill','suction'):
            identity.extend((digest(HERE/'osseous_stroke.py'),digest(HERE/'evidence/osseous_bur_stroke.json'),
                             digest(HERE/'milled_margin.py'),digest(HERE/'evidence/lateral_cortical_margin.json')))
        if self.clinical_detail and delivery_range:
            script=HERE/'root_delivery.py'
            identity.append(digest(script))
            if self.clinical_finish:
                identity.append(digest(HERE/'delivery_handoff.py'))
        surfaced=self.clinical_surfaces and shot in CHANNEL_SHOTS|{'irrigate','suction'}
        posterior=self.posterior_field and shot in CHANNEL_SHOTS|{'irrigate'}
        root_density=None
        if self.clinical_finish and posterior:
            identity.append(digest(HERE/'clinical_field.py'))
            if shot=='specimen':
                identity.append(digest(HERE/'specimen_pose.py'))
            if shot in CHANNEL_SHOTS:
                from radicular_signal import prepare
                root_density=prepare(self.root)
                identity.extend((digest(root_density),digest(HERE/'root_section_material.py'),digest(HERE/'occlusal_enamel.py'),digest(HERE/'evidence/mandibular_section_fit.json')))
            if shot in CORONAL_ELEVATOR_SHOTS:
                identity.append(digest(HERE/'evidence/finished_elevator_path.json'))
        if posterior:
            identity.extend((digest(HERE/'posterior_field.py'),digest(HERE/'bur_sweep.py')))
            if shot in CORONAL_ELEVATOR_SHOTS:
                identity.extend((digest(HERE/'elevator_purchase.py'),digest(HERE/'evidence/coronal_elevator_path.json')))
        if surfaced:
            if shot!='suction':
                identity.extend((digest(HERE/'surface_scene.py'),digest(HERE/'field_surfaces.py')))
            if shot in CHANNEL_SHOTS:
                identity.extend((self.dentin,digest(HERE/'photographic_dentin.py')))
            if delivery_range or shot=='irrigate':
                identity.append(digest(HERE/'marginal_blood.py'))
            if shot in ('specimen','deliver_first_root'):
                identity.append(digest(HERE/'field_visibility.py'))
            if shot=='suction':
                identity.extend((digest(HERE/'suction_bevel.py'),digest(HERE/'suction_meniscus.py')))
        if shot=='nerve_section':
            from mandibular_section import prepared
            section_asset=prepared(self.root)
            script=HERE/'nerve_section_scene.py'
            identity=[shot,self.cut[shot],self.inputs,digest(section_asset),digest(script),digest(HERE/'evidence/mandibular_section_fit.json')]
        profile = self.clinical_finish and (shot in CHANNEL_SHOTS or shot=='nerve_section')
        if profile:
            from prepare_apices import prepared as prepared_apices
            identity.extend((digest(HERE/'apical_profile.py'),digest(prepared_apices(self.root))))
        if shot in ('tie_stitch','locking_stitch'):
            base_path,_=self.load('suture',119,'audit',[])
            script=HERE/'first_throw.py'
            identity=[shot,self.cut[shot],base_path.name,digest(base_path/'geometry.json'),digest(script)]
        if shot=='locking_stitch':
            identity.append(digest(HERE/'locking_throw.py'))
        if FIELD_OF_VIEW!=1 and shot!='locate_jaw':
            identity.append(['field-of-view',FIELD_OF_VIEW,digest(HERE/'field_of_view.py')])
        if shot in GROUP_CAMERAS:
            identity.append(['group-camera',GROUP_CAMERAS[shot],digest(HERE/'field_of_view.py')])
        from steady_clock import clock_file
        audit,steady=clock_file(self.root,self.audit,shot,start,count,self.archived.get(shot))
        if steady:
            identity.append(steady)
        key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()
        out=self.root/key
        out.mkdir(exist_ok=True)
        geometry=out/'geometry.json'
        native=mode=='render' and self.size!=(360,640)
        if native:
            out=self.root/(key+'-1080p-'+digest(HERE/'native_scene.py')[:16])
            out.mkdir(exist_ok=True)
        if mode=='audit' and audited_range(out,count):
            return out,0
        if mode=='render' and all(intact(out/f'{f:04}.png',self.size) for f in frames):
            return out,0
        # The dedicated CT scene uses one CPU thread. Other ranges share Metal.
        cache_lock=out/'range.lock' if shot=='locate_jaw' else self.root/'blender.lock'
        with cache_lock.open('a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            if mode=='audit':
                missing=[] if audited_range(out,count) else list(range(count))
            else:
                missing=[]
                rows=read(geometry)['frames']
                for f in frames:
                    path=out/f'{f:04}.png'
                    if intact(path,self.size):
                        continue
                    if rows[f]['can_reuse'] and not native:
                        original=SCENE.parent/'renders'/f'f_{start+f:04}.png'
                        with Image.open(original) as image:
                            image.convert('RGB').resize(self.size,Image.Resampling.LANCZOS).save(path)
                    else:
                        missing.append(f)
            if missing:
                source_shot='deliver_root' if shot in LIB['surgery_root_insertions'] else shot
                spec=dict(shot=source_shot,catalog_shot=shot,start=start,out=str(out),audit=str(audit),
                          camera='Macro '+camera,frames=missing,mode=mode)
                if FIELD_OF_VIEW!=1 and shot!='locate_jaw':
                    spec['field_of_view']=FIELD_OF_VIEW
                if shot in GROUP_CAMERAS:
                    held=GROUP_CAMERAS[shot]
                    spec['group_camera']=(dict(pose=held['pose'],field=held['field'],shift_y=held.get('shift_y',0)) if 'pose' in held else
                                          dict(camera=held['camera'],field=held['field'],shift_y=held.get('shift_y',0),
                                               clock=read(self.audit)['frames'][held['row']-1]['source_frame']))
                if profile:
                    spec['apical_profile']=True
                if shot=='nerve_section':
                    spec.update(count=count,section_asset=str(section_asset),section_sha256=digest(section_asset))
                if shot=='locking_stitch':
                    spec['locking_throw']=True
                if self.clinical_finish and shot in ('suture','locking_stitch'):
                    spec['unhurried_regrasp']=True
                if script.name in ('socket_irrigation.py','needle_withdrawal.py'):
                    spec['scene_base']=scene_base
                if self.matched_surfaces and shot in CHANNEL_SHOTS:
                    spec.update(milling_travel_mm=2.65,fresh_dentin=True)
                if script.name in ('flap_view.py','section_spray.py'):
                    spec['count']=count
                if self.clinical_detail and shot in CHANNEL_SHOTS:
                    spec['clinical_detail']=True
                if self.clinical_detail and shot=='suction':
                    spec['wet_cuff']=True
                if self.clinical_detail and shot=='drill':
                    spec.update(spray_base='cortical_margin.py',count=count)
                if self.clinical_detail and delivery_range:
                    spec.update(exposed_socket=True,count=count)
                if mucosa_base:
                    spec['mucosa_base']=mucosa_base
                if aspiration_base:
                    spec.update(aspiration_base=aspiration_base,count=count)
                if cortex_base:
                    spec['cortex_base']=cortex_base
                if stitch_base:
                    spec['stitch_base']=stitch_base
                if draw_base:
                    if self.clinical_detail:
                        spec['follow_bite']=True
                    spec['draw_base']=draw_base
                    if settled_geometry:
                        spec['settled_geometry']=str(settled_geometry)
                if wound_base:
                    spec['wound_base']=wound_base
                if fold_base:
                    spec['fold_base']=fold_base
                if optics_base:
                    spec.update(optics_base=optics_base,measured_geometry=str(geometry))
                if surfaced:
                    if shot!='suction':
                        spec['surface_base']=script.name
                        script=HERE/'surface_scene.py'
                        if posterior:
                            spec['posterior_field']=True
                            spec['clinical_finish']=self.clinical_finish
                            if root_density:
                                spec['root_density']=str(root_density)
                            script=HERE/'posterior_field.py'
                            if self.clinical_finish and shot=='specimen':
                                script=HERE/'specimen_pose.py'
                            if shot in CORONAL_ELEVATOR_SHOTS:
                                spec['coronal_purchase']=True
                                script=HERE/'elevator_purchase.py'
                    if shot in CHANNEL_SHOTS:
                        spec['dentin_image']=str(self.dentin_image.resolve())
                    if shot=='suction':
                        spec['visible_lumen']=True
                if self.clinical_finish and shot=='elevate':
                    script=HERE/'crown_release.py'
                if self.clinical_finish and shot=='divide_roots':
                    spec['groove_entry']=True
                    script=HERE/'groove_entry.py'
                if self.clinical_finish and shot in ('deliver_root','specimen'):
                    spec['fracture_base']=script.name
                    script=HERE/('release_wall.py' if shot=='deliver_root' else 'fracture_margin.py')
                if self.clinical_finish and shot=='deliver_first_root':
                    spec['release_base']=script.name
                    script=HERE/'release_wall.py'
                if self.clinical_finish and shot in ('deliver_first_root','specimen'):
                    spec['superior_base']=script.name
                    script=HERE/'superior_fracture.py'
                if cut_face:
                    spec['cut_face_base']=script.name
                    script=HERE/'cortical_cut.py'
                    if shot=='drill':
                        spec['fluid_base']=script.name
                        script=HERE/'aspirated_margin.py'
                if native:
                    spec.update(size=list(self.size),samples=16,entry=script.name)
                    script=HERE/'native_scene.py'
                if mode=='audit':
                    spec.update(scene_entry=script.name,scene_entry_sha256=digest(script))
                save(out/(mode+'.json'),spec)
                with tempfile.TemporaryDirectory(dir=out) as temp:
                    destination=Path(temp) if mode=='audit' else out
                    config=destination/(mode+'.json')
                    if mode=='audit':
                        save(config,dict(spec,out=str(destination)))
                    with (out/(mode+'.log')).open('a') as log:
                        if mode=='audit':
                            print('Starting registered geometry audit',file=log,flush=True)
                        launcher=[KIT/'blender/launch.py']
                        threads='4'
                        if shot=='locate_jaw':
                            binary=os.environ.get('BLENDER','/Applications/Blender.app/Contents/MacOS/Blender')
                            launcher=['/usr/bin/nice','-n','15',binary]
                            threads='1'
                        source_scene=[] if shot=='locate_jaw' else [SCENE]
                        widen=['-P',HERE/'field_of_view.py'] if spec.get('field_of_view') or spec.get('group_camera') else []
                        subprocess.run([*launcher,'-b','--factory-startup',*source_scene,'-t',threads,
                                        '--python-exit-code','1',*widen,'-P',script,'--',config],
                                       stdout=log,stderr=subprocess.STDOUT,check=True)
                    if mode=='audit':
                        completed=destination/'geometry.json'
                        if [r['f'] for r in read(completed)['frames']]!=list(range(count)):
                            raise ValueError('Incomplete archived geometry for '+shot)
                        if shot=='locate_jaw':
                            preview=destination/'0019.png'
                            if not intact(preview):
                                raise ValueError('Missing CT preflight still')
                            preview.replace(out/preview.name)
                        completed.replace(geometry)
            return out,len(missing)


def specimen_thumbnail(folder):
    """Use the three-piece reveal after the forceps leaves the gauze."""
    offset=0
    for shot in read(folder/'gates/surgery_assembly.json')['ranges']:
        offset+=shot['frames']
        if shot['shot']=='specimen':
            frame=offset-min(4,shot['frames'])
            break
    else:
        raise ValueError('The surgery cut is missing its specimen reveal')
    target=folder/'thumbnail.jpg'
    with tempfile.TemporaryDirectory(dir=folder) as work:
        image=Path(work)/target.name
        subprocess.run(['ffmpeg','-v','error','-i',folder/'surgery.mp4','-vf',f'select=eq(n\\,{frame})',
                        '-frames:v','1','-q:v','2',image],check=True)
        with Image.open(image) as decoded:
            decoded.verify()
        image.replace(target)


def build(root,edition,cortical_window=False,finish_surfaces=False,section_detail=False,stills_only=False,ct_jaw=False,socket_wash=False,tracked_closure=False,wound_surfaces=False,trim_stitch=False,blend_cortex=False,swept_section=False,delivery=False,secured_knot=False,wet_detail=False,intact_mucosa=False,matched_surfaces=False,visible_pull=False,fixed_cortex=False,clinical_detail=False,swaged_needle=False,clinical_surfaces=False,posterior_field=False,clinical_finish=False,omit=(),picture=None):
    folder=root/edition
    gates=folder/'gates'
    gates.mkdir(parents=True,exist_ok=True)
    receipt=gates/'measurement_astra.json'
    if receipt.is_file():
        movie=folder/'surgery.mp4'
        if not movie.is_file() or digest(movie)!=read(receipt)['movie_sha256']:
            raise ValueError('The previously submitted operative movie has changed')
        if delivery:
            size=subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries',
                 'stream=width,height','-of','csv=p=0:s=x',movie],text=True).strip()
            if size!='1080x1920':
                raise ValueError('Use a separate edition for the 1080 × 1920 master of this measured cut')
        if stills_only:
            return read(gates/'preflight.json')
        if not (folder/'thumbnail.jpg').is_file():
            specimen_thumbnail(folder)
        verdict=gates/'surgery_review_astra.json'
        if read(receipt).get('status')!='measured' or not verdict.is_file():
            audit_once(folder,'surgery')
        return surgery_reference(movie,verdict)
    shots=ArchiveShots(root/'cache',cortical_window or finish_surfaces or section_detail or ct_jaw,
                       finish_surfaces or section_detail,section_detail,ct_jaw,socket_wash,tracked_closure,wound_surfaces,trim_stitch,blend_cortex,swept_section,wet_detail,intact_mucosa,matched_surfaces,visible_pull,fixed_cortex,clinical_detail,swaged_needle,clinical_surfaces,posterior_field,clinical_finish)
    assets('crown_lengthening')
    specs={k:dict(frames=v[1],sfx=v[-1]) for k,v in shots.cut.items()}
    if tracked_closure:
        # Keep the pull-through recording. The second metallic transient has
        # no corresponding metal contact after the holder withdraws.
        specs['suture']['sfx']=[cue for cue in specs['suture']['sfx'] if cue[0]!=155913]
    if trim_stitch:
        # Carry the licensed motor through the cut, then release into suction.
        drill=specs['drill']
        drill['sfx']=[[i,phase,offset,(drill['frames']-round(phase*(drill['frames']-1)))/30 if i==728347 else duration]
                      for i,phase,offset,duration in drill['sfx']]
        # The recorded metal contact is synchronized with the visible scissor bite.
        specs['suture']['sfx'].append([155913,101/118,2.89,.13])
    if clinical_surfaces:
        # A sustained contact-mic syringe take stays audible beneath the
        # motor, from the first developed spray to its final two falling beads.
        drill=specs['drill']
        drill['sfx']=[[ident,4/(drill['frames']-1),220.60,(drill['frames']-6)/30] if ident==680616
                      else [ident,phase,offset,duration] for ident,phase,offset,duration in drill['sfx']]
    if swaged_needle:
        specs['suture']['sfx']=[[ident,12/118 if ident==456772 else phase,offset,duration]
                                for ident,phase,offset,duration in specs['suture']['sfx']]
    if clinical_finish:
        fracture=specs['fracture']
        # The visible fissure crosses the crown at native pose 15 on the return.
        fracture['sfx']=[[ident,15/(fracture['frames']-1),4.645,.46] if ident==574752
                         else [ident,phase,offset,duration] for ident,phase,offset,duration in fracture['sfx']]
        fracture['wrap_recordings']=[574752]
        # Use sustained contacts from the same CC0 knife and pin recordings.
        for shot,recording,source_in in [('incise_wisdom',593682,.08),('suture',456772,6.36),
                                       ('elevate',211605,4.52),('deliver_first_root',211605,1.18)]:
            specs[shot]['sfx']=[[ident,phase,source_in if ident==recording else offset,duration]
                                for ident,phase,offset,duration in specs[shot]['sfx']]
        # The final tray cut opens after the forceps have withdrawn.
        specs['specimen']['sfx'] = [cue for cue in specs['specimen']['sfx'] if cue[0]!=155913]
        for shot in ('elevate','deliver_first_root'):
            specs[shot]['release_duck_db']={211605:4.5}
    if socket_wash:
        # The recording ends with its visible aspirator. Keep the original picture cache.
        suction=specs['suction']
        frames=suction['frames']
        suction['sfx']=[[ident,phase,offset,min(duration,(frames-round(phase*(frames-1)))/30)]
                        for ident,phase,offset,duration in suction['sfx']]
    for v in specs.values():
        for i,*_ in v['sfx']:
            if digest(RECORDINGS/f'{i}.mp3')!=LIB['audio'][str(i)]['sha256']:
                raise ValueError('Unaudited recording')
    segments=[]
    for k,(_,n,_,caption,stage,_) in shots.cut.items():
        if k=='divide_roots':
            caption=LIB['surgery_root_insertions'][k]['purchase']['caption']
        badge=(stage,7,STAGES[stage-1]) if stage else None
        if k=='suture' and secured_knot:
            if not trim_stitch:
                raise ValueError('The secured knot insert requires the timed scissor bite')
            if visible_pull:
                bite_end,bite_caption=(36,'봉합 바늘이|잇몸을 통과한다') if clinical_detail else (24,'봉합 바늘을|댄다')
                pull_start=63 if clinical_finish else 42 if swaged_needle else 36
                if swaged_needle:
                    bite_end=pull_start
                segments.extend([(k,0,bite_end,bite_caption,badge),(k,pull_start,73,'실을 당겨|잇몸을 모은다',badge)])
                if not posterior_field:
                    segments.append((k,80,n,'묶은 실끝을|자른다',badge))
            elif matched_surfaces:
                segments.extend([(k,0,24,'봉합 바늘을|댄다',badge),(k,80,n,'봉합을 마치고|실끝을 자른다',badge)])
            else:
                segments.extend([(k,0,49,'실을|통과시킨다',badge),(k,80,n,'묶은 실끝을|자른다',badge)])
        elif k=='locking_stitch':
            segments.extend([(k,0,12,'실을 당겨|잇몸을 모은다',badge),(k,12,38,caption,badge),
                             (k,38,79,'반대로|한 번 더 묶는다',badge),(k,79,n,'묶은 실끝을|자른다',badge)])
        elif k=='tie_stitch':
            segments.extend([(k,0,46,caption,badge),(k,46,n,'묶은 실끝을|자른다',badge)])
        elif clinical_finish and k=='deliver_first_root':
            # The superior root exits at local pose 57 as the elevator returns.
            segments.extend([(k,0,57,caption,badge),(k,57,n,shots.cut['deliver_root'][3],badge)])
        elif clinical_finish and k=='specimen':
            # The last exposed corner of the forceps clears the gauze at pose 27.
            segments.append((k,28,n,caption,badge))
        elif clinical_detail and k=='specimen':
            # Start on the recorded contact, then retain the full withdrawal and reveal.
            tap=next(phase for ident,phase,*_ in specs[k]['sfx'] if ident==155913)
            segments.append((k,round(tap*(n-1)),n,caption,badge))
        else:
            segments.append((k,24 if k=='fracture' else 0,n,caption,badge))
    segments.append(('fracture',0,24,CUT['fracture'][3],None))
    # A case may leave out whole shots so that the remaining steps are not broken up by inserts.
    segments=[s for s in segments if s[0] not in omit]
    if socket_wash or tracked_closure:
        save(folder/'items.json',review_regions(segments,socket_wash,tracked_closure,trim_stitch,matched_surfaces,clinical_detail,swaged_needle,clinical_surfaces))
    plan=[]
    errors=[]
    settings={'_audio':{'phase_lock':True}}
    if posterior_field:
        settings['suction']={'camera_crop':[.104,.132,.738] if clinical_finish else [.08,.16,.82]}
    if clinical_finish:
        for shot in ('divide_roots','deliver_first_root','deliver_root'):
            settings[shot]={'camera_crop':[.015,.075,.88]}
    if secured_knot:
        settings['suture']={'secured_knot':dict(start=80,crop=[.16,.12,.76])}
    tracks={}
    preflight_frames={}
    for name,start,end,*_ in segments:
        preflight_frames.setdefault(name,set()).add((start+end)//2)
    for (shot,start,end,caption,stage),span in zip(segments,caption_spans(segments),strict=True):
        count=specs[shot]['frames']
        path,_=shots.load(shot,count,'audit',[])
        rows=read(path/'geometry.json')['frames']
        if tracked_closure and shot in ('fracture','section','elevate','specimen'):
            from landmark_track import project_range
            base='section_detail.py' if section_detail else ('finish_surfaces.py' if finish_surfaces else 'archive_scene.py')
            if swept_section and shot in CHANNEL_SHOTS:
                base='tooth_continuity.py' if matched_surfaces else 'section_channel.py'
            if matched_surfaces and shot=='section':
                base='section_spray.py'
            if clinical_surfaces:
                base='posterior_field.py' if posterior_field else 'surface_scene.py'
                if posterior_field and shot in CORONAL_ELEVATOR_SHOTS:
                    base='elevator_purchase.py'
            track,rows=project_range(path,shot,rows,base)
            if matched_surfaces and shot=='section' and sum(bool(r['leader']) for r in rows)<12:
                raise ValueError('The visible section callout must identify the cusp of the retrieved crown')
            tracks[shot]=str(track)
            settings[shot]={'enamel_track':digest(track)}
        if len(rows)!=count:
            raise ValueError('Incomplete repaired geometry')
        errors.extend([dict(shot=shot,frame=r['original'],hits=r['depths']) for r in rows[start:end]
                       if any(d[-1]>.2 for d in r['depths'])])
        errors.extend([dict(shot=shot,frame=r['original'],bur_clearance_mm=r['bur_gap_mm'])
                       for r in rows[start:end] if r.get('bur_gap_mm',0)>.2])
        f=(start+end)//2
        if shot in preflight_frames:
            shots.load(shot,count,'render',sorted(preflight_frames.pop(shot)))
        still='secured_knot' if secured_knot and shot=='suture' and start==80 else shot
        if shot=='tie_stitch' and start>0:
            still='trim_tied_suture'
        if shot=='locking_stitch':
            still={0:'suture_draw_complete',12:'first_throw',38:'securing_throw',79:'trim_tied_suture'}[start]
        if visible_pull and shot=='suture' and start in (36,42,63):
            still='suture_traction'
        if still=='secured_knot' and any(max(r['posterior_opening_weights'])>.016 for r in rows[start:end]):
            raise ValueError('The knot insert begins before the wound edges have settled')
        paint_frame(path,f,count,caption,stage,rows[f]['leader'],settings.get(shot,{})|span).save(gates/(still+'.jpg'))
        plan.append((shot,start,end,caption,stage,count,path,rows))
    preflight=dict(tag='surgery',errors=errors,pass_stills=not errors,
                   frames=sum(end-start for _,start,end,*_ in plan))
    save(gates/'preflight.json',preflight)
    if tracked_closure and not any(any(row['leader'] for row in step[-1]) for step in plan if step[0] in ('elevate','specimen')):
        raise ValueError('No verified enamel landmark during crown delivery or on the tray')
    if errors:
        raise ValueError(f'{len(errors)} repaired poses failed penetration; see preflight')
    if stills_only:
        return preflight
    audio=folder/'mix.wav'
    mix=mix_audio(audio,segments,specs)
    save(folder/'audio.json',mix)
    if any(cue.get('wrapped_samples') for cue in mix['cues']):
        settings['_audio']['loop_shoulder_samples']=640
    render_plan=plan
    if delivery:
        # Reuse the verified physical poses and normalized landmarks. Rebuild
        # every master plate from the native scene, including archived plates.
        shots.size=(1080,1920)
        render_plan=[]
        for shot,start,end,caption,stage,count,_,rows in plan:
            plates,_=shots.load(shot,count,'render',[])
            render_plan.append((shot,start,end,caption,stage,count,plates,rows))
    if picture:
        settings['_picture']=picture
    movie=assemble(folder,'surgery',render_plan,shots,settings,audio)
    specimen_thumbnail(folder)
    coverage=sum(s[2]-s[1] for s in segments)
    decoded=playback(movie,coverage)
    save(gates/'surgery_audio.json',dict(**read(folder/'audio.json'),**decoded))
    if not all(decoded[k] for k in ('seam_ok','continuous','peak_ok')):
        raise ValueError('Repaired reference failed decoded audio checks')
    save(folder/'episode.json',dict(id='wisdom_operative',fps=30,duration=sum(s[2]-s[1] for s in segments)/30,
         layout=dict(band_y=0,band_h=1920),steps=segments))
    credits=('BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International. '
             'Adjacent teeth and gingiva registered and surfaced. Project-authored third molar, instruments, '
             'mucosal flap, radial socket bed, cortical cover and fluid effects. Studio Small 09, Leather Red 02 '
             'and Coral Gravel (Poly Haven CC0), Metal 032 (ambientCG CC0), gingival texture by Mohamed Hamze '
             '(public domain), clot material by Paco Salas (Blendkit Royalty Free), Black Han Sans and Pretendard (OFL). '
             'Freesound CC0 recordings and Earshot score. Original 3D-COSI instrument adaptations as credited below.\n')
    if ct_jaw:
        credits+=('Mandibles segmented from CT, Amir Abdi (2019), Mendeley Data v2, CC BY 4.0. '
                  'https://doi.org/10.17632/vb9ggffgdp.2 . Smoothed and registered to the DBCLS atlas, '
                  'shown in isolation with a marker on the posterior mandibular cortex. Direct DBCLS dental and authored operative tissues '
                  'remain visible in the following soft-tissue shots.\n')
    if posterior_field:
        credits+=('Clinical oblique CBCT and left mandibular canal annotation from DentVoxel v4, case 0008, '
                  'You Zhou, Yan Xu and Mihai-Adrian Tarce, CC BY 4.0. '
                  'https://doi.org/10.6084/m9.figshare.31239889.v4 . '
                  'Cropped and reformatted in physical coordinates with the original canal segmentation. '
                  'This separate case shows the canal on imaging. The nerve in the surgical scene is illustrative.\n')
    if clinical_finish:
        section_path=next((row[-2] for row in plan if row[0]=='nerve_section'),None)
        if section_path is not None:
            relief=read(section_path/'geometry.json')['nerve_section']['external_sheath_relief_bound_mm']
            credits+=(f'The illustrated nerve follows the original registered centreline with up to {relief:g} mm of external sheath relief. '
                      'The arrangement of fascicles within a common nerve trunk is described by Lee et al. '
                      'https://pubmed.ncbi.nlm.nih.gov/26433190/\n')
        credits+=('The two root outlines follow the registered DentVoxel case 0008 third molar label. The longitudinal '
                  'bone section uses the DentVoxel case 0008 mandibular label and CT attenuation, registered '
                  'to the illustrated molar and nerve. Two 7.7 by 15.5 mm sections from the same posterior mandibular '
                  'body supply the horizontal and upright texture inside the illustrated cortical trough. The handpiece follows its bevel. The source molar attenuation also modulates the fracture faces of '
                  'the moving and retrieved native fragments. https://pubmed.ncbi.nlm.nih.gov/36164406/\n')
    if clinical_surfaces:
        photo=shots.dentin
        credits+=(f"{photo['title']} by {photo['author']}, {photo['licence']}. "
                  f"Photographic dentin cropped and remapped to color and surface relief. {photo['source_url']} "
                  f"{photo['licence_url']}\n")
    references=('Instrument scans by Gijs Luijten and colleagues, 3D-COSI v1.1. '
                'Changes made by us include simplifying the Willinger raspatory and small Langenbeck retractor, '
                'registering the working ends, applying a steel finish, and animation. '
                'https://doi.org/10.5281/zenodo.10091715\nhttps://creativecommons.org/licenses/by/4.0/')
    clinical=('이 사례에서는 매복된 아래 사랑니를 분할해 발치합니다.\n'
              'https://pubmed.ncbi.nlm.nih.gov/36508551/\nhttps://pubmed.ncbi.nlm.nih.gov/33854724/\n')
    if 'divide_roots' in shots.cut:
        clinical+='https://pubmed.ncbi.nlm.nih.gov/23502599/\n'
    for name in ('description.txt','SOURCES.md'):
        (folder/name).write_text(clinical+credits+references+'\nhttps://dbarchive.biosciencedbc.jp/en/bodyparts3d/lic.html\n')
    from description_gate import check_description
    ok,details=check_description(folder/'description.txt',narrated=False)
    if not ok:
        raise ValueError(details)
    shutil.copyfile(WISDOM/'LICENCE_AUDIT.md',folder/'LICENCE_AUDIT.md')
    (folder/'SOURCES_AUDIO.md').write_text('\n'.join(str(LIB['audio'][str(i)]) for i in sorted({
        i for step in specs.values() for i,*_ in step['sfx']}))+'\nContinuous Earshot D minor score.\n')
    save(folder/'assets.json',dict(movie=movie.name,movie_sha256=digest(movie),
         **({'clinical_cbct':LIB['clinical_cbct']} if posterior_field else {}),
         **({'dentin_photograph':shots.dentin} if clinical_surfaces else {}),
         archive_inputs=shots.inputs,derivations=credits,ct_mandible=LIB['ct_mandible'] if ct_jaw else None,
         excluded_geometry=read(plan[0][-2]/'geometry.json')['excluded'],
         cortical_cover=('Original shell fitted continuously to the registered socket, removed in eight '
                         'overlapping bands behind the audited bur sweep' if cortical_window or ct_jaw else
                         'Original cortical underside extended to the registered socket'),
         proof=[dict(shot=r[0],geometry=str(r[-2]/'geometry.json'),leader_track=tracks.get(r[0])) for r in plan]))
    audit_once(folder,'surgery')
    return surgery_reference(movie,gates/'surgery_review_astra.json')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work',type=Path,default=Path('.astra-work/operative'))
    parser.add_argument('--edition',default='surgery_ct_registered')
    parser.add_argument('--ct-jaw',action='store_true',help='Include the isolated G21 mandibular locator')
    parser.add_argument('--socket-wash',action='store_true',help='Show the simulated irrigation inside the exposed socket')
    parser.add_argument('--clinical-detail',action='store_true',help='Show the machined dentin, dispersed cortical coolant and exposed root sockets')
    parser.add_argument('--swaged-needle',action='store_true',help='Show the holder regrasp the needle and the swage follow its point through the gum')
    parser.add_argument('--fixed-cortex',action='store_true',help='Hold the last milled cortical surface through suction')
    parser.add_argument('--visible-pull',action='store_true',help='Show the connected suture drawing the two native gingival margins together')
    parser.add_argument('--matched-surfaces',action='store_true',help='Keep the tooth surface continuous through separation and track the retrieved cusp')
    parser.add_argument('--intact-mucosa',action='store_true',help='Keep the injection field intact and open tissue only behind the blade')
    parser.add_argument('--wet-detail',action='store_true',help='Show the Frazier inlet, reflected wound margin and draining meniscus')
    parser.add_argument('--secured-knot',action='store_true',help='Show needle withdrawal, then cut to the already secured knot and its visible trim')
    parser.add_argument('--delivery',action='store_true',help='Render the verification cut at 1080 × 1920 from the native 3-D scene')
    parser.add_argument('--swept-section',action='store_true',help='Follow the same swept bur channel from the intact tooth to the retrieved pieces')
    parser.add_argument('--blend-cortex',action='store_true',help='Continue the original alveolar tissue field across the fitted cortical shoulder')
    parser.add_argument('--trim-stitch',action='store_true',help='Keep two continuous suture ends through visible scissor closure')
    parser.add_argument('--wound-surfaces',action='store_true',help='Conform simulated marginal bleeding to the flap and expose an irregular vascular socket floor')
    parser.add_argument('--tracked-closure',action='store_true',help='Use a stable visible enamel patch throughout each crown callout and show the holder withdrawal')
    parser.add_argument('--cortical-window',action='store_true',
                        help='Use the socket-fitted, progressively milled cortex and reframed delivery')
    parser.add_argument('--finish-surfaces',action='store_true',
                        help='Also match root materials, settle the tied wound and hold the clear specimen tray')
    parser.add_argument('--section-detail',action='store_true',
                        help='Also track the opening tools, separate cut-face shading and reseat the upper specimen')
    parser.add_argument('--stills-only',action='store_true',help='Stop after every range passes its still and geometry checks')
    parser.add_argument('--clinical-finish',action='store_true',
                        help='Show the native nerve section, opposite instrument throws and measured terminal tissue')
    parser.add_argument('--posterior-field',action='store_true',
                        help='Expose the native socket through the lingual wound margin')
    parser.add_argument('--clinical-surfaces',action='store_true',
                        help='Use the photographic dentin, continuous cheek, relaxed flap and clear specimen release')
    args=parser.parse_args()
    root=args.work.resolve()
    args.section_detail |= args.swept_section
    result=build(root,args.edition,args.cortical_window or args.finish_surfaces or args.section_detail,
                 args.finish_surfaces or args.section_detail,args.section_detail,args.stills_only,
                 args.ct_jaw or args.edition=='surgery_ct_registered',args.socket_wash,args.tracked_closure,args.wound_surfaces,args.trim_stitch,args.blend_cortex,args.swept_section,args.delivery,args.secured_knot,args.wet_detail,args.intact_mucosa,args.matched_surfaces,args.visible_pull,args.fixed_cortex,args.clinical_detail,args.swaged_needle,args.clinical_surfaces,args.posterior_field,args.clinical_finish)
    if args.stills_only:
        print(result)
        sys.exit(0)
    save(root/args.edition/'reference.json',result)
    with (root/'reference.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        current=reference(root)
        if (result['certified'],result['score'])>(current['certified'],current['score']):
            save(root/'comparison_reference.json',result)
    print(result)
