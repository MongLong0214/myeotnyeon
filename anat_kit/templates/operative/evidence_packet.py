"""Summarize the evaluated geometry used by the cut for its independent reviewer."""
import shutil
from pathlib import Path

from recipe import DB, HERE, LIB, MUSIC, RECORDINGS, WISDOM, WORK, digest, options, read, save, stage_dentin


def recording_licences(ids):
    source=WISDOM/'LICENCE_AUDIT.md'
    if digest(source)!=LIB['archive']['LICENCE_AUDIT.md']:
        raise ValueError('Original recording audit changed')
    recording_rows=[]
    for ident in sorted(set(map(str,ids))):
        item=LIB['audio'][ident]
        lines=[line for line in source.read_text().splitlines() if line.startswith('|')
               and item['source'] in line.split('|')[1] and 'CC0' in line.split('|')[2]]
        if len(lines)!=1 or item['licence']!='CC0-1.0' or digest(RECORDINGS/(ident+'.mp3'))!=item['sha256']:
            raise ValueError('Unverified edition recording '+ident)
        recording_rows.append(lines[0])
    return recording_rows


def preflight_recipe(folder,case,rows,manifest):
    choices=options(case)
    if len(rows)!=len(choices) or any(row not in stage for row,stage in zip(rows,choices)):
        raise ValueError('Unregistered step, caption, target, thumbnail or clinical source')
    claims=[]
    for row in rows:
        source=LIB['sources'][row['pmid']]
        if not source['claim'] or source['url']!=f'https://pubmed.ncbi.nlm.nih.gov/{row["pmid"]}/':
            raise ValueError('Missing scope or primary source for '+row['step'])
        claims.append({'step':row['step'],'caption':row['caption'],**source})
    licences=recording_licences(cue[0] for row in rows for cue in LIB['steps'][row['step']]['sfx'])
    save(folder/'gates/recipe_preflight.json',dict(claims=claims,recorded_licences=licences,
         inputs=manifest,author_sha256=digest(folder/'author.json')))


def edition_sources(folder,tag):
    """Bind the claims and licence rows for the assets actually used by this cut."""
    episode=read(folder/'episode.json')
    mix=read(folder/'audio.json')
    source=WISDOM/'LICENCE_AUDIT.md'
    recording_rows=recording_licences(row['recording'] for row in mix['cues'])
    credits=read(folder/'assets.json')
    used=credits.get('attribution') or credits['derivations']
    if 'proof' in credits:
        archived=WISDOM/'SOURCES.md'
        if digest(archived)!='f9161e35afda1e962cca30d79d7a3c2069377ffb8974153c57414b9d0abd98d4':
            raise ValueError('The source edition of the surgery material credits changed')
        names=('Periosteal elevator and cheek retractor','Mucosal colour and stippling',
               'Tissue and cut hard surfaces','Steel and reflections','Clot')
        listed=archived.read_text().splitlines()
        for name in names:
            row,=[line for line in listed if line.startswith('| '+name+' |')]
            used+='\n'+row
    (folder/'LICENCE_AUDIT.md').write_text(
        'Licences for this edition\n\n'+used+'\nContinuous original Earshot score. '
        'https://github.com/Leonxlnx/earshot#licence\nThe following recorded cues appear in this mix. '
        'CC0 1.0. https://creativecommons.org/publicdomain/zero/1.0/\n'
        'Publisher audit SHA-256 '+digest(source)+'\n\n'+ '\n'.join(recording_rows)+'\n')
    if episode['id'] in LIB['cases']:
        from recipe import timeline
        cut=episode.get('timeline') or timeline(episode['id'],episode['steps'])
        topic=LIB['cases'][episode['id']]
        claims=[dict(caption=row['caption'],shot=row['step'],target=row['target'],pmid=row['pmid'],
                     scope=LIB['sources'][row['pmid']]['claim']) for row in episode['steps']]
        if (cut[0][0],cut[0][3])!=(cut[-1][0],cut[-1][3]) or cut[0][0]!=topic['hook_shot']:
            raise ValueError('The looped hook differs between the opening and closing shot')
        claims.insert(0,dict(shot=cut[0][0],caption=cut[0][3],target=episode['steps'][0]['target'],
                             pmid=episode['steps'][0]['pmid'],scope=topic['scope']))
        provenance=dict(anatomy=credits['anatomy_source'],instrument_source=credits['instruments'],
                        inputs=credits['inputs'],scene_import=credits['scene_import'])
    else:
        claims=[]
        for shot,_,_,caption,_ in episode['steps']:
            spec=(LIB['surgery_ranges']|LIB['surgery_root_insertions']|LIB.get('surgery_inserts',{})|{'locate_jaw':LIB['surgery_jaw_location']})[shot]
            if shot=='deliver_first_root':
                remaining = LIB['surgery_ranges']['deliver_root']
                if caption==remaining['window_edit']['caption']:
                    spec=remaining
            purchase=spec.get('purchase')
            if purchase and caption==purchase['caption']:
                spec=spec|purchase
            claims.append(dict(shot=shot,caption=caption,target=spec['target'],pmid=spec['pmid'],
                          url=f'https://pubmed.ncbi.nlm.nih.gov/{spec["pmid"]}/',
                          scope=spec.get('scope','One illustrated sectioned, impacted mandibular third molar.')))
        jaw_ids=('FJ1257','FJ1254','FJ1256','FJ1253')
        directory=DB/'obj/isa_BP3D_4.0_obj_99'
        provenance=dict(anatomy='Adjacent lower teeth and gingiva traced to the DBCLS 4.0 source records.',
            archive_source_sha256=digest(WISDOM/'SOURCES.md'),
            registered_objects={name:digest(directory/(name+'.obj')) for name in jaw_ids},
            rendered_exclusions=credits['excluded_geometry'],derivations=used,
            adapted_instrument_meshes=LIB['surgery_instrument_inputs'],
            geometry_evidence='Per-pose visibility mask and evaluated hard surfaces in the geometry receipt.')
        if credits.get('dentin_photograph'):
            photo,_=stage_dentin(folder.parent/'assets')
            if photo!=credits['dentin_photograph']:
                raise ValueError('Dentin source does not match the rendered edition')
            provenance['dentin_photograph']=photo
        if credits.get('clinical_cbct'):
            item=credits['clinical_cbct']
            if item!=LIB['clinical_cbct'] or digest(HERE/item['file'])!=item['sha256']:
                raise ValueError('Clinical CBCT differs from the verified patient crop')
            entry,=[p for p in credits['proof'] if p['shot']=='canal_scan']
            geom=read(Path(entry['geometry']))
            if geom['clinical_cbct']['derivative_sha256']!=item['sha256'] or len(geom['frames'])!=36:
                raise ValueError('Missing canal attachment in the clinical CT scan')
            provenance['clinical_cbct']=geom['clinical_cbct']
            for proof in credits['proof']:
                if proof['shot']=='nerve_section':
                    section=read(Path(proof['geometry']))['nerve_section']
                    if section['visible_native_nerve_poses']!=LIB['surgery_inserts']['nerve_section']['frames']:
                        raise ValueError('The illustrative nerve was not visible through the entire cutaway')
                    provenance['nerve_section']=section
            patient_roots={}
            for item in credits['proof']:
                spec=read(Path(item['geometry']).parent/'audit.json')
                if spec.get('root_density'):
                    patient_roots[item['shot']]=digest(Path(spec['root_density']))
            if patient_roots:
                if len(set(patient_roots.values()))!=1:
                    raise ValueError('The retrieved and seated molars have different attenuation fields')
                provenance['root_sections']=dict(source_case='DentVoxel v4 case 0008, FDI 38',
                    derivative_sha256=next(iter(patient_roots.values())),shots=sorted(patient_roots),
                    render='Registered CT attenuation and low-attenuation interior on the original fragment surfaces.')
        if credits.get('ct_mandible'):
            ct=LIB['ct_mandible']
            if credits['ct_mandible']!=ct or digest(HERE/ct['mesh'])!=ct['mesh_sha256']:
                raise ValueError('CT provenance does not match the registered mesh')
            proof,=[Path(r['geometry']) for r in credits['proof'] if r['shot']=='locate_jaw']
            inspected=read(proof)
            if (inspected.get('ct_mandible')!=ct['mesh_sha256'] or
                len(inspected['frames'])!=LIB['surgery_jaw_location']['frames'] or
                any(r['visible_samples'].get('Mandible • Abdi CT v2',0)<30 for r in inspected['frames'])):
                raise ValueError('The registered CT jaw was not visible throughout the location shot')
            banned={'Mandible','GumLayer','RimOut','RimRam','M2Septum','CanalPlug'}
            exclusions={}
            for item in credits['proof']:
                geom=read(Path(item['geometry']))
                if not banned.issubset(geom.get('excluded',())):
                    raise ValueError('Incomplete inherited-jaw exclusion in '+item['shot'])
                exclusions[item['shot']]=sorted(banned)
            if banned.intersection(inspected['visible_meshes']):
                raise ValueError('Inherited mesh present in the CT scene')
            provenance['inherited_jaw_exclusions_by_shot']=exclusions
            provenance['ct_mandible']=dict(ct,visible_frames=len(inspected['frames']),geometry_sha256=digest(proof))
    sha=read(folder/'gates'/(tag+'_assembly.json'))['sha256']
    sources=read(HERE/'evidence/clinical_sources.json')
    save(folder/'gates'/(tag+'_facts.json'),dict(movie_sha256=sha,claims=claims,
        source_passages={key:sources[key] for key in sorted({row['pmid'] for row in claims})}))
    provenance['rights_documents']={'edition':{name:digest(folder/name) for name in ('LICENCE_AUDIT.md','SOURCES_AUDIO.md')},
                                    'upstream':{name:LIB['archive'][name] for name in ('LICENCE_AUDIT.md','sfx_real/SOURCES_AUDIO.md')}}
    save(folder/'gates'/(tag+'_provenance.json'),dict(movie_sha256=sha,**provenance))


def copy_review_sources(folder, tag, packet):
    """Expose the registered source files used to make the picture and mix."""
    provenance=read(folder/'gates'/(tag+'_provenance.json'))
    credits=read(folder/'assets.json')
    mix=read(folder/'audio.json')
    if mix['music_sha256']!=LIB['music_sha256']:
        raise ValueError('The programme used a different music stem')
    sources={MUSIC:mix['music_sha256']}
    for ident in sorted({str(row['recording']) for row in mix['cues']}):
        sources[RECORDINGS/(ident+'.mp3')]=LIB['audio'][ident]['sha256']
    for name,sha in LIB['source_files'].items():
        if Path(name).suffix in ('.jpg','.png'):
            sources[WORK/name]=sha
    for name,sha in provenance.get('adapted_instrument_meshes',{}).items():
        sources[WISDOM/'astra_surgery/assets'/name]=sha
    atlas=DB/'obj/isa_BP3D_4.0_obj_99'
    for name,sha in provenance.get('registered_objects',{}).items():
        sources[atlas/(name+'.obj')]=sha
    for name,sha in credits.get('inputs',{}).items():
        path=Path(name)
        if path.parent==atlas and path.suffix=='.obj':
            sources[path]=sha
    if credits.get('ct_mandible'):
        ct=credits['ct_mandible']
        sources[HERE/ct['mesh']]=ct['mesh_sha256']
        sources[atlas/'FJ3289.obj']=ct['registration_reference_sha256']
        volume=folder.parent/'assets/g21-all.npy'
        if volume.is_file():
            sources[volume]=ct['source_sha256']
    if credits.get('clinical_cbct'):
        item=credits['clinical_cbct']
        sources[HERE/item['file']]=item['sha256']
        scan=provenance['clinical_cbct']
        for member in ('img0008.nii.gz','label0008.nii.gz'):
            sources[folder.parent/'dentvoxel'/member]=scan[member]
    if 'root_sections' in provenance:
        specimen=next(p for p in credits['proof'] if p['shot']=='specimen')
        spec=read(Path(specimen['geometry']).parent/'audit.json')
        sources[Path(spec['root_density'])]=provenance['root_sections']['derivative_sha256']
    if 'nerve_section' in provenance:
        proof,=[p for p in credits['proof'] if p['shot']=='nerve_section']
        spec=read(Path(proof['geometry']).parent/'audit.json')
        sources[Path(spec['section_asset'])]=provenance['nerve_section']['section_asset_sha256']
        fit=HERE/'evidence/mandibular_section_fit.json'
        sources[fit]=digest(fit)
    if credits.get('dentin_photograph'):
        photo,image=stage_dentin(folder.parent/'assets')
        sources[image]=photo['sha256']
        receipts=read(folder/'gates'/(tag+'_geometry.json'))['shots']
        native={p['shot']:Path(p['geometry']).parent for p in credits['proof']}
        for shot in receipts:
            if 'modelled_nerve' in shot:
                measured=shot['modelled_nerve']
                sources[native[shot['shot']]/measured['source_file']]=measured['sha256']
    target=packet/'source_inputs'
    target.mkdir(exist_ok=True)
    manifest={}
    for path,sha in sources.items():
        dest=target/path.name
        shutil.copyfile(path,dest)
        if digest(dest)!=sha:
            raise ValueError('Copied source differs from its registered edition: '+path.name)
        manifest[dest.name]=sha
    save(target/'sha256.json',manifest)


def contact_receipt(folder,tag):
    gates=folder/'gates'
    if not (folder/'assets.json').exists():
        return None
    assets=read(folder/'assets.json')
    ledger=read(gates/(tag+'_assembly.json'))
    keeps={}
    if 'proof' in assets:
        paths=[Path(entry['geometry']) for entry in assets['proof']]
        segments=read(folder/'episode.json')['steps']
        for entry,segment,chunk in zip(assets['proof'],segments,ledger['ranges'],strict=True):
            name,start,end=segment[:3]
            if (name!=entry['shot'] or name!=chunk['shot'] or start<0 or end<=start
                    or end-start!=chunk['frames']):
                raise ValueError('Geometry and assembled shot ranges disagree')
            keeps.setdefault(Path(entry['geometry']),[]).append((start,end))
    else:
        state=read(folder/'trial.json')
        draft=state['drafts'][-1]['tag'] if tag=='terminal' else tag
        paths=[Path(path) for path in read(gates/(draft+'_preflight.json'))['geometry']]
    shots=[]
    specimen_frames=set()
    for path in dict.fromkeys(paths):
        geometry=read(path)
        all_rows=geometry['frames']
        ranges=keeps.get(path,[(0,len(all_rows))])
        if any(end>len(all_rows) for _,end in ranges) or [r['f'] for r in all_rows]!=list(range(len(all_rows))):
            raise ValueError('Missing native pose in the edit')
        indices=sorted(i for start,end in ranges for i in range(start,end))
        rows=[all_rows[i] for i in indices]
        audit=read(path.with_name('audit.json'))
        shot=audit.get('catalog_shot',audit['shot'])
        if shot=='specimen':
            specimen_frames.update(row['original'] for row in rows)
        depths=[hit[-1] for row in rows for hit in row['depths']]
        gaps=[row['tissue_gap'] for row in rows if row['tissue_gap'] is not None]
        sampled=rows[-1:] if shot=='grasp' else rows
        jaws=[gap for row in sampled for gap in row['gaps']] if shot in (
            'grasp','luxate','deliver_whole','extraction_hook') else []
        shots.append(dict(shot=shot,poses=len(rows),maximum_penetration_mm=max(depths,default=0),
                     maximum_engaged_bur_gap_mm=max((r['bur_gap_mm'] for r in rows if 'bur_gap_mm' in r),default=None),
                     maximum_scalpel_gingiva_gap_mm=max(gaps,default=None),
                     maximum_forceps_tooth_gap_mm=max(jaws,default=None),
                     visible_enamel_leader_poses=sum(row['leader'] is not None for row in rows),
                     geometry_sha256=digest(path)))
        if assets.get('dentin_photograph') and shot in ('drill','suction','section','divide_roots'):
            from canal_clearance import receipt_for
            proof,measured=receipt_for(path,shot)
            archived=read(Path(audit['audit']))['frames']
            if len(measured['rows'])!=len(all_rows):
                raise ValueError('Incomplete nerve measurement in '+shot)
            selected=[measured['rows'][i] for i in indices]
            for i,r in zip(indices,selected,strict=True):
                if r['pose']!=i or r['source_frame']!=archived[all_rows[i]['original']-1]['source_frame']:
                    raise ValueError('Nerve measurement differs from the rendered pose')
            summary=dict(scope='Illustrated anatomy in the native scene. The authored inferior alveolar nerve follows the modelled canal.',
                reference=measured['nerve_object'],parts=measured['part_names'],poses=len(selected),
                source_file=proof.name,sha256=digest(proof),
                method='Bounds on the closest distance between evaluated triangle surfaces, in millimetres. The full file records each part and pose.')
            for key in ('tools','cut_surfaces'):
                bounds=[interval for row in selected for interval in row[key].values()]
                if bounds:
                    summary[key]=dict(poses=sum(bool(row[key]) for row in selected),
                                      minimum_separation_mm=[min(b[j] for b in bounds) for j in (0,1)])
            shots[-1]['modelled_nerve']=summary
        if path in keeps:
            shots[-1]['source_pose_ranges']=ranges
        if 'excised_tissue' in geometry:
            if shot=='incise' and (rows[0]['visible_collar_sections']==0 or rows[-1]['visible_collar_sections'] or
                                    rows[-1]['excision_progress']!=1 or rows[-1]['retrieval']!=1):
                raise ValueError('The excision must retrieve the released collar')
            shots[-1]['gingival_excision']=dict(tissue=geometry['excised_tissue'],cut_edge=geometry['remaining_edge'],
                tools=geometry['grasping_tools'],first_and_last_visible_sections=[rows[i]['visible_collar_sections'] for i in (0,-1)])
        if 'proof' in assets:
            track=next((p.get('leader_track') for p in assets['proof'] if p['geometry']==str(path)),None)
            if track:
                verified=read(Path(track))
                if verified['geometry']!=digest(path) or len(verified['markers'])!=len(all_rows):
                    raise ValueError('The crown track does not match the evaluated poses')
                shots[-1].update(visible_enamel_leader_poses=sum(verified['markers'][i] is not None for i in indices),
                                 dot_clearance_pixels=verified['clearance_pixels'],enamel_track_sha256=digest(Path(track)))
                working_end=verified.get('visible_bur_samples')
                if working_end:
                    if len(working_end)!=len(all_rows):
                        raise ValueError('Incomplete cutting-head visibility evidence')
                    together=sum(bool(verified['markers'][i] and working_end[i]) for i in indices)
                    if together<12:
                        raise ValueError('The cutting head and marked cusp must be visible together during sectioning')
                    shots[-1].update(visible_working_end_poses=sum(working_end[i]>0 for i in indices),
                                     working_end_and_cusp_poses=together,marked_material=verified['required_material'])
        if 'irrigation' in geometry:
            rinse=geometry['irrigation']
            shots[-1]['irrigation']=dict(liquid=rinse['liquid'],bed=rinse['bed'],
                overlay_removed=rinse['overlay_removed'],
                first_and_last_surface_elevation_mm=[rinse['surface_elevation_mm'][i] for i in (indices[0],indices[-1])],
                exposed_bed_and_fluid_poses=sum(bool(rinse['visible_samples'][i]['bed'] and rinse['visible_samples'][i]['liquid']) for i in indices))
        visible_bur=[r['visible_bur_gap_mm'] for r in rows if 'visible_bur_gap_mm' in r]
        if visible_bur:
            shots[-1]['maximum_bur_gap_to_visible_cortex_mm']=max(visible_bur)
        if 'elevator_purchase' in geometry:
            purchase=geometry['elevator_purchase']
            lo,hi=purchase['engaged_archive_frames']
            clocks=read(Path(geometry['pose_report']))['frames']
            engaged=[r['elevator_to_crown_mm'] for r in rows if lo<=clocks[r['original']-1]['source_frame']<=hi]
            shots[-1]['elevator_purchase']=dict(purchase,engaged_poses=len(engaged),
                                                maximum_engaged_surface_gap_mm=max(engaged,default=None))
        if 'molar_surfaces' in geometry:
            shots[-1]['molar_surfaces']=geometry['molar_surfaces']
        coolant=shot+'_coolant'
        if coolant in geometry:
            spray=geometry[coolant]
            shots[-1][coolant]=dict(port=spray['port'],droplets=spray['droplets'],
                largest_radius_mm=spray['largest_radius_mm'],diffuse_sheet_visible=spray['diffuse_sheet_visible'],
                withdrawal_flow=[spray['flow_per_pose'][i] for i in indices[-12:]])
        if 'mucosal_continuity' in geometry:
            continuity=geometry['mucosal_continuity']['poses']
            shots[-1]['mucosal_continuity']=dict(surface=geometry['mucosal_continuity']['surface'],
                checked_poses=len(indices),maximum_uncut_gap_mm=max(continuity[i]['maximum_uncut_gap_mm'] for i in indices),
                maximum_released_gap_mm=max(continuity[i]['maximum_released_gap_mm'] for i in indices))
        if 'aspiration' in geometry:
            shots[-1]['aspiration']=geometry['aspiration']
        if 'drill_aspiration' in geometry:
            flow=geometry['drill_aspiration']
            samples=[r for r in flow['samples'] if r['pose'] in indices]
            if samples:
                radii=[r['midstream_radius_mm'] for r in samples]
                shots[-1]['drill_aspiration']=dict(film=flow['film'],tissue=flow['tissue'],inlet=flow['inlet'],
                    active_poses=len(samples),midstream_radius_range_mm=[min(radii),max(radii)],
                    maximum_endpoint_errors_mm=[max(r['endpoint_errors_mm'][i] for r in samples) for i in (0,1)])
        if 'stationary_cortex' in geometry:
            shots[-1]['stationary_cortex']=geometry['stationary_cortex']
        if 'delivery_view' in geometry:
            view=geometry['delivery_view']
            shots[-1]['root_delivery']=dict(moving_root=view['moving_root'],
                floor_contact_poses=view['floor_contact_poses'],floor_contacts=view['floor_contacts'],
                final_pose=indices[-1],final_visible_surfaces=view['projected_hits'][str(indices[-1])])
        for field in ('cheek_window','tray_visibility','draining_inlet','attached_buccal_edge','exposed_socket_wall','carbide_sweep','clinical_cbct','nerve_section','root_section_materials','milled_cortex','distal_bur_stroke','grooving_elevator','reflection_field','fracture_margin','first_throw'):
            if field in geometry:
                shots[-1][field]=geometry[field]
        if 'wound_margin' in geometry:
            shots[-1]['wound_margin']=geometry['wound_margin']
        if 'suture_trim' in geometry:
            trim=geometry['suture_trim']
            if 'first_throw' in geometry:
                clocks=[geometry['first_throw']['samples'][i]['source_frame'] for i in indices]
            else:
                archive=read(Path(geometry['pose_report']))['frames']
                clocks=[archive[r['original']-1]['source_frame'] for r in rows]
            if min(clocks)<=trim['cut_source_frame']<max(clocks):
                shots[-1]['suture_trim']=trim
        if 'needle_bites' in geometry:
            bites=[row for row in geometry['needle_bites'] if row['pose'] in indices]
            if len(bites)!=len(geometry['needle_bites']):
                raise ValueError('Both needle bites must be shown before the suture pull')
            shots[-1]['needle_bites']={
                side:[r['pose'] for r in bites if r[f'signed_tip_to_{side}_mm']<0]
                for side in ('lingual','buccal')}
        if 'swaged_pass' in geometry:
            passed=geometry['swaged_pass']
            shown=set(indices)
            if any(f not in shown for surfaces in passed['crossings'].values() for poses in surfaces.values() for f in poses):
                raise ValueError('The cut skips a measured needle or swage crossing')
            shots[-1]['swaged_pass']=passed
        if 'suture_traction' in geometry:
            pull=geometry['suture_traction']
            samples=[r for r in pull['samples'] if r['pose'] in indices]
            if len(samples)!=pull['source_range'][1]-pull['source_range'][0]:
                raise ValueError('The continuous suture pull must be present in the edit')
            shots[-1]['suture_traction']=dict(poses=len(samples),
                maximum_attachment_error_mm=max(r['attachment_error_mm'] for r in samples),
                wound_gap_mm=[r['wound_gap_mm'] for r in (samples[0],samples[-1])],
                swage_to_bite_mm=[r['swage_to_bite_mm'] for r in (samples[0],samples[-1])])
        if 'withdrawal' in geometry:
            shots[-1]['needle_withdrawal']=geometry['withdrawal']
        if any('socket_surfaces' in row for row in rows):
            if geometry['inputs'].get('FJ3269')!=LIB['dbcls']['FJ3269'] or any(
                    min(row['socket_surfaces'].values())<=0 for row in rows):
                raise ValueError('The cavity, bone and blood must share the extraction payoff')
            shots[-1]['extraction_socket']=dict(maxilla=geometry['inputs']['FJ3269'],visible_poses=len(rows),
                minimum_first_hits={k:min(row['socket_surfaces'][k] for row in rows) for k in rows[0]['socket_surfaces']})
    if sum(s['poses'] for s in shots)!=ledger['frames'] or digest(folder/(tag+'.mp4'))!=ledger['sha256']:
        raise ValueError('Geometry evidence does not match the assembled cut')
    path=gates/(tag+'_geometry.json')
    result=dict(movie_sha256=ledger['sha256'],frames=ledger['frames'],hard_tissue_limit_mm=.2,shots=shots)
    if 'proof' in assets:
        registered=LIB['archive_instrument_contacts']
        contact=WISDOM/registered['path']
        if digest(contact)!=registered['sha256']:
            raise ValueError('Archived instrument contact data changed')
        forceps=read(contact)['forceps']
        lo,hi=forceps['held_frames']
        held=[v for v in forceps['samples'] if lo<=v[0]<=hi and v[0] in specimen_frames]
        if held:
            result['tray_forceps']=dict(registered_source_sha256=registered['sha256'],
                original_frames=[held[0][0],held[-1][0]],poses=len(held),
                maximum_left_gap_mm=max(v[1] for v in held),maximum_right_gap_mm=max(v[2] for v in held))
    save(path,result)
    return path
