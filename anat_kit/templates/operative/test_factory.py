import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
from recipe import LIB, options, resolve, timeline
from compose import assemble, geometry_errors
from quality import verified_reference


class OperativeRegression(unittest.TestCase):
    def test_nerve_clearance_replays_the_outer_milling_scene(self):
        from unittest.mock import patch
        from canal_clearance import inputs_for
        from recipe import HERE,digest
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            geometry=root/'geometry.json'
            geometry.write_text('{}')
            (root/'SOURCES.md').write_text('Registered scene')
            config=dict(catalog_shot='drill',audit=str(geometry),spray_base='cortical_margin.py')
            with patch('recipe.WISDOM',root):
                for additions,entry in (({},'section_spray.py'),({'cut_face_base':'section_spray.py'},'cortical_cut.py'),
                        ({'fluid_base':'cortical_cut.py'},'aspirated_margin.py'),
                        ({'scene_entry':'cortical_cut.py','scene_entry_sha256':digest(HERE/'cortical_cut.py')},'cortical_cut.py')):
                    (root/'audit.json').write_text(json.dumps(config|additions))
                    self.assertEqual(inputs_for(geometry,'drill')[1],entry)
                (root/'audit.json').write_text(json.dumps(config|dict(scene_entry='cortical_cut.py',scene_entry_sha256='wrong')))
                with self.assertRaises(ValueError):
                    inputs_for(geometry,'drill')

    def test_same_caption_keeps_its_clock_across_a_cut_and_the_loop(self):
        from compose import caption_spans
        steps=[
            ('fracture',24,60,'사랑니가|갈라진다',None),
            ('suture',63,73,'실을 당겨|잇몸을 모은다',[7,7,'봉합']),
            ('locking_stitch',0,12,'실을 당겨|잇몸을 모은다',[7,7,'봉합']),
            ('locking_stitch',12,38,'첫 매듭을|조인다',[7,7,'봉합']),
            ('fracture',0,24,'사랑니가|갈라진다',None)]
        spans=caption_spans(steps)
        self.assertEqual([s.get('caption_clock') for s in spans],
                         [(0,60),(-63,22),(10,22),None,(0,60)])

    def test_recorded_decay_continues_across_the_last_picture_frame(self):
        from unittest.mock import patch
        import numpy as np
        import soundfile as sf
        from compose import FPS, RATE, mix_audio
        samples_per_frame=RATE//FPS
        recording=np.linspace(.8,.1,3*samples_per_frame,dtype='f4')
        stereo=np.column_stack((recording,recording))
        segments=[('fracture',0,24,'',None)]
        step=dict(frames=24,sfx=[(574752,1.,0.,3/FPS)],wrap_recordings=[574752])
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            music=root/'bed.wav'
            sf.write(music,np.full((2*RATE,2),.05),RATE,subtype='FLOAT')
            with patch('compose.MUSIC',music),patch('compose.subprocess.check_output',return_value=stereo.tobytes()):
                report=mix_audio(root/'mix.wav',segments,{'fracture':step})
            pcm,_=sf.read(root/'mix.wav')
        cue,=report['cues']
        self.assertEqual((cue['frame'],cue['wrapped_samples']),(23,2*samples_per_frame))
        # The cue gain is fixed across the wrap. Only its natural end fades.
        self.assertAlmostEqual(pcm[0,0],pcm[-1,0],places=3)
        self.assertGreater(pcm[0,0],.16)
        self.assertGreater(pcm[samples_per_frame,0],.10)
        self.assertAlmostEqual(pcm[2*samples_per_frame,0],.05,places=5)

    def test_cusp_label_stays_in_its_lane_as_the_camera_moves(self):
        from PIL import Image
        from compose import STYLE
        for x in (126, 115, 111):
            layer=Image.new('RGBA',(540,960))
            STYLE.callout(layer,dict(label='치관',side='left',x=x,y=360,fixed_side=True))
            box=layer.getbbox()
            self.assertLess(box[0],32)
            self.assertLessEqual(box[2],x+7)

    def test_interrupted_geometry_does_not_replace_a_completed_audit(self):
        from certify import audited_range
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            (folder/'geometry.json').write_text(json.dumps({'frames':[{'f':0},{'f':1}]}))
            log=folder/'audit.log'
            log.write_text('Read blend: archive.blend\n')
            self.assertFalse(audited_range(folder,2))
            log.write_text('Read blend: archive.blend\nBlender quit\n')
            self.assertTrue(audited_range(folder,2))
            self.assertFalse(audited_range(folder,3))
            log.write_text('Read blend: archive.blend\nTraceback (most recent call last):\nBlender quit\n')
            self.assertFalse(audited_range(folder,2))

    def test_geometry_receipt_counts_both_retained_suture_ranges(self):
        from unittest.mock import patch
        import evidence_packet
        from recipe import save, read, digest
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            gates=folder/'gates'
            gates.mkdir()
            movie=folder/'surgery.mp4'
            movie.write_bytes(b'test movie')
            geometry=folder/'geometry.json'
            save(geometry,dict(frames=[dict(f=i,tissue_gap=None,depths=[],gaps=[],leader=None)
                                      for i in range(6)]))
            save(folder/'audit.json',dict(shot='suture'))
            save(folder/'episode.json',dict(steps=[['suture',0,2],['suture',4,6]]))
            save(folder/'assets.json',dict(proof=[dict(shot='suture',geometry=str(geometry))]*2))
            ledger=dict(frames=4,sha256=digest(movie),ranges=[dict(shot='suture',frames=2)]*2)
            save(gates/'surgery_assembly.json',ledger)
            archive=folder/'contact.json'
            save(archive,dict(forceps=dict(held_frames=[0,0],samples=[])))
            source=dict(path=archive.name,sha256=digest(archive))
            with patch.object(evidence_packet,'WISDOM',folder), patch.dict(LIB,archive_instrument_contacts=source):
                result=read(evidence_packet.contact_receipt(folder,'surgery'))
                self.assertEqual(result['shots'][0]['poses'],4)
                self.assertEqual(result['shots'][0]['source_pose_ranges'],[[0,2],[4,6]])
                save(folder/'episode.json',dict(steps=[['suture',0,2],['suture',5,7]]))
                with self.assertRaisesRegex(ValueError,'Missing native pose'):
                    evidence_packet.contact_receipt(folder,'surgery')

    def test_mux_keeps_the_final_audio_sample_on_the_picture_clock(self):
        import subprocess
        from types import SimpleNamespace
        import numpy as np
        import soundfile as sf
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            plates=folder/'plates'
            plates.mkdir()
            count=61   # a caption has to hold 1.5 s at full opacity, so a cut cannot be shorter than that
            for f in range(count):
                Image.new('RGB',(72,128),(72+f,45,31)).save(plates/f'{f:04}.png')
            sound=folder/'mix.wav'
            t=np.arange(count*1600)/48000
            sf.write(sound,.1*np.sin(2*np.pi*220*t),48000)
            shots=SimpleNamespace(size=(72,128),load=lambda *unused:(plates,0))
            plan=[('range',0,count,'잇몸',None,count,plates,[{'leader':None}]*count)]
            with self.assertRaisesRegex(ValueError,"caption '잇몸' holds 0.97 s"):
                assemble(folder,'short',[('range',0,37,'잇몸',None,37,plates,[{'leader':None}]*37)],shots,{},sound)
            twice=[{'leader':dict(label='신경',x=200,y=400,side='left')} if f<50 or f>=70 else {'leader':None} for f in range(122)]
            with self.assertRaisesRegex(ValueError,"label '신경' appears 2 times"):
                assemble(folder,'twice',[('range',0,61,'잇몸',None,122,plates,twice),('range',61,122,'치아',None,122,plates,twice)],shots,{},sound)
            movie=assemble(folder,'cut',plan,shots,{},sound)
            probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
                             'stream=duration,nb_frames','-of','json',movie]))['streams']
            self.assertEqual(int(probe[0]['nb_frames']),count)
            self.assertLess(abs(float(probe[1]['duration'])-count/30),.001)
            import hashlib
            declared=json.loads(movie.with_suffix('.cuts.json').read_text())
            self.assertEqual(declared['sha256'],hashlib.sha256(movie.read_bytes()).hexdigest())
            self.assertEqual(declared['frames'],[sum(end-start for _,start,end,*_ in plan[:i]) for i in range(1,len(plan))])

    def test_steady_clock_spreads_a_keyed_jump_and_keeps_the_shot(self):
        import tempfile
        from steady_clock import SPEC, clock_file, retime
        even=[200+i*1.02 for i in range(45)]
        slow=retime(even,[[208,209]],3,keep=[[230,240]])
        self.assertEqual((len(slow),slow[0],slow[-1]),(45,even[0],even[-1]))
        self.assertTrue(all(b>a for a,b in zip(slow,slow[1:])))
        # The archive's even clock crosses 208-209 in one step; the steady one shows it three times.
        inside=lambda clocks: sum(208<=c<=209 for c in clocks)
        self.assertLessEqual(inside(even),1)
        self.assertEqual(inside(slow),3)
        # Elsewhere only archive poses are shown, and none is left out of the kept span.
        self.assertTrue(all(c in even for c in slow if not 208<=c<=209))
        self.assertEqual([c for c in slow if 230<=c<=240],[c for c in even if 230<=c<=240])
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'report.json'
            source.write_text(json.dumps(dict(ok=True,frames=[dict(frame=i+1,source_frame=1+i*1.02) for i in range(700)])))
            listed=json.loads(SPEC.read_text())['shots']
            self.assertEqual(clock_file(Path(temp),source,'drill',226,91),(source,None))
            path,identity=clock_file(Path(temp),source,'reflect',200,45)
            rows,before=json.loads(path.read_text())['frames'],json.loads(source.read_text())['frames']
            self.assertTrue(identity.startswith('steady-clock '))
            self.assertEqual(rows[:199]+rows[244:],before[:199]+before[244:])
            self.assertNotEqual(rows[199:244],before[199:244])
            self.assertIn('divide_roots',listed)

    def test_only_permitted_tuple_at_each_stage(self):
        for case in LIB['cases']:
            choices=options(case)
            legal={'steps':[rows[-1] for rows in choices]}
            rows,repairs=resolve(case,legal)
            self.assertEqual(rows,legal['steps'])
            self.assertFalse(repairs)
            for field,value in [('pmid','wrong'),('tool','new'),('caption','freeform'),('thumbnail',-1),('code','run')]:
                bad=dict(legal,steps=[dict(rows[0],**{field:value}),*rows[1:]])
                output,repairs=resolve(case,bad)
                self.assertEqual(output[0],choices[0][0])
                self.assertTrue(repairs)
            shuffled={'steps':list(reversed(rows))}
            self.assertEqual(resolve(case,shuffled)[0],[r[0] for r in choices])

    def test_last_and_first_are_contiguous(self):
        for case in LIB['cases']:
            edit=timeline(case,resolve(case,{})[0])
            first,last=edit[0],edit[-1]
            self.assertEqual(last[2],first[1])
            self.assertEqual((last[0],last[3]),(first[0],first[3]))

    def test_penetration_and_missed_contact_block(self):
        row=dict(f=3,depths=[['tool','tooth',.201]],gaps=[.1,.22],tissue_gap=None)
        self.assertEqual(len(geometry_errors('luxate',[row])),2)
        fresh=dict(f=4,depths=[],gaps=[0],tissue_gap=.201)
        self.assertTrue(geometry_errors('incise',[fresh]))

    def test_failing_audit_cannot_certify_or_be_reused_for_another_movie(self):
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            movie=Path(d)/'cut.mp4'
            movie.write_bytes(b'cut A')
            path=Path(d)/'review.json'
            path.write_text(json.dumps(dict(_model='fable',stage='movie',runs=[{}],final=9.5,p0=['blocking'],
                          _md5=hashlib.md5(movie.read_bytes()).hexdigest(),**{'pass':False})))
            self.assertFalse(verified_reference(movie,path)['certified'])
            movie.write_bytes(b'cut B')
            with self.assertRaises(ValueError):
                verified_reference(movie,path)


    def test_legacy_review_and_uncorroborated_ct_cannot_certify_surgery(self):
        import hashlib
        from astra_reviewer import MODEL
        from recipe import save, digest
        from quality import surgery_reference
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)
            movie=folder/'surgery.mp4'
            movie.write_bytes(b'qualified test cut')
            verdict=dict(_model='fable',stage='movie',runs=[{}],final=9.5,p0=[],
                         _md5=hashlib.md5(movie.read_bytes()).hexdigest(),**{'pass':True})
            audit=folder/'audit.json'
            save(audit,verdict)
            self.assertFalse(verified_reference(movie,audit)['certified'])
            save(audit,dict(verdict,_model=MODEL))
            self.assertFalse(surgery_reference(movie,audit)['certified'])
            proof=folder/'gates/surgery_provenance.json'
            ct={'mesh_sha256':LIB['ct_mandible']['mesh_sha256'],'visible_frames':LIB['surgery_jaw_location']['frames']}
            save(proof,dict(movie_sha256=digest(movie),ct_mandible=ct))
            self.assertTrue(surgery_reference(movie,audit)['certified'])
            save(proof,dict(movie_sha256='another cut',ct_mandible=ct))
            self.assertFalse(surgery_reference(movie,audit)['certified'])

    def test_scalpel_end_flickering_through_the_morphed_margin_blocks(self):
        # Poses of the 7.0 crown-lengthening trial: programme f195 is incise f60.
        fixtures=Path(__file__).resolve().parents[2]/'gates/fixtures/occlusion'
        old=geometry_errors('incise',json.loads((fixtures/'incise_morphed_margin.json').read_text()))
        self.assertIn('incise f60: visible end of Gingival scalpel jumps and returns within one frame',old)
        self.assertEqual(geometry_errors('incise',json.loads((fixtures/'incise_excised_collar.json').read_text())),[])

    def test_steel_returning_beyond_crossing_tissue_blocks(self):
        from occlusion import errors
        rows=[dict(f=3,occlusion=[dict(tool='Gingival scalpel',returning_mm=.75,visible_end=[.5,.9])])]
        self.assertEqual(errors('incise',rows),['incise f3: Gingival scalpel shows 0.75 mm beyond tissue lying across it'])


if __name__=='__main__':
    unittest.main()
