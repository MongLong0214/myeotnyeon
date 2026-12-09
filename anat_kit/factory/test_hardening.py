"""Regression cases from the independent 4b4c0592 factory review. No render/network."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

os.environ['ANAT_STATE'] = tempfile.mkdtemp()      # a test never waits on, or takes, the real render lock
ROOT = Path(__file__).resolve().parents[2]
for folder in ('planner', 'channel', 'anat_kit', 'anat_kit/factory', 'anat_kit/composer', 'anat_kit/warehouse', 'anat_kit/gates', 'anat_kit/layout'):
    sys.path.insert(0, str(ROOT / folder))
os.environ.setdefault('COMPOSER_PLAN', str(ROOT / 'anat_kit/composer/plans/subungual_hematoma.json'))
import plan
import make
import state
import fstate
import soundcheck
import day
import numpy as np


def fixture(name='ingrown_toenail'):
    return json.loads((ROOT / f'anat_kit/composer/plans/{name}.json').read_text())


class Hardening(unittest.TestCase):
    def test_01_planner_composer_day_dry_run(self):
        for name in ('ingrown_toenail', 'fishhook_fingertip'):
            for duration in (30, 120, 180):
                with self.subTest(name=name, duration=duration), tempfile.TemporaryDirectory() as d:
                    p = fixture(name); p['duration_s'] = duration
                    for s in p['steps']: s['frames'] *= duration // 30
                    path = Path(d) / 'plan.json'
                    from sources import load_sources
                    records={pmid:dict(row,abstract=' '.join(s['text'] for s in row['sentences'].values())) for pmid,row in load_sources().items() if pmid in {c['pmid'] for c in p['claims']}}
                    scout=dict(status='ok',reason='',slug='test',subject=p['subject'],queries=['fixture'])
                    with patch.object(plan,'sonnet',side_effect=[scout,dict(status='ok',plan=p)]), patch.object(plan,'search',return_value=list(records)), patch.object(plan,'records',return_value=records), patch.object(plan.time,'sleep'):
                        self.assertEqual(plan.write(p['topic'],path,log=lambda *_:None),path)
                    p=json.loads(path.read_text())
                    self.assertEqual(plan.problems(p, online=False), [])
                    self.assertEqual(make.refuse(p), [])
                    with patch.object(make, 'run', side_effect=AssertionError('dry run rendered')):
                        self.assertTrue(day.check_plan(path)['pass'])
                    self.assertEqual(day.shows(path), 'procedure')
        p = fixture(); p['duration_s'] = 9
        self.assertTrue(plan.problems(p, online=False))
        p = fixture(); p['steps'][0]['frames'] += 1
        self.assertTrue(make.refuse(p))

    def test_02_cues_follow_events_and_pass_before_render(self):
        for name in ('ingrown_toenail', 'fishhook_fingertip'):
            p = fixture(name)
            self.assertEqual(soundcheck.misses(soundcheck.log_of(state.State(p).sound_cues())), [], name)
        import pstate
        st = object.__new__(pstate.PartState); st.N = 900
        st.actions = [dict(family='incise', start=i*150, end=(i+1)*150, index=i, at=[0,0,0], target=0) for i in range(6)]
        self.assertLessEqual(len(st.sound_cues()), 6)
        self.assertEqual(soundcheck.misses(soundcheck.log_of(st.sound_cues())), [])
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'plan.json'; path.write_text(json.dumps(fixture()))
            with patch.object(fstate.FieldState, 'sound_cues', return_value=[(i*34,i*34+16,'wet') for i in range(30)]), patch.object(make, 'run') as render:
                result = make.make(path, Path(d)/'out', draft=True)
                self.assertFalse(result['pass']); self.assertIn('sound', str(result).lower()); render.assert_not_called()

    def test_03_titles_match_channel_formulas(self):
        import experiments
        for title in ('멀쩡한 다리뼈를 일부러 부러뜨린다고? #사지연장', '손끝을 다친 3일 뒤 벌어지는 일 #손끝', '발톱을 자르면 발가락에서 생기는 일 #발톱', '발톱 제거 과정 #발톱', '발톱의 모든 것 #발톱'):
            p = fixture(); p['title'] = title
            issues = [m for m in make.refuse(p) if m.startswith('title')]
            self.assertEqual(bool(issues), bool(experiments.title_problem(title)), title)

    def test_04_caption_checks_actual_visibility_whole_span(self):
        p = fixture('subungual_hematoma')
        wipe = next(s for s in p['steps'] if s['procedure'] == 'clean')
        wipe.update(mode='sect', new_view=True)
        self.assertTrue(any('cotton' in s for s in fstate.visibility_misses(p)))
        p = fixture('subungual_hematoma')
        burn = next(s for s in p['steps'] if s['procedure'] == 'burn')
        burn.update(caption=['바늘 끝으로 손톱을', '태우며 뚫는다'], keyword='태우며')
        self.assertTrue(any('scorch' in s for s in fstate.visibility_misses(p)))

    def test_05_claims_are_checked_against_the_cached_record_when_there_is_one(self):
        """Owner, 7 Dec 2026: a source is optional. A statement needs no reviewed mapping and a plan needs no claim; a pmid that is given is still a PubMed id, and a cached record must not be retracted or contradict the claim's source."""
        p = json.loads((ROOT / 'planner/plans/reflux.json').read_text())
        p['claims'][0]['statement_ko'] = '위산은 뼈를 자라게 한다'
        self.assertFalse(any('statement_ko' in s for s in plan.problems(p, online=False)))      # no reviewed mapping is required any more
        p = fixture(); p['claims'] = []
        for s in p['steps']: s.pop('claim', None); s.pop('pmid', None)
        self.assertFalse([m for m in make.refuse(p) if 'claim' in m or 'pmid' in m])
        p = fixture(); p['claims'][0]['pmid'] = '999999999'
        for s in p['steps']: s['pmid'] = '999999999'
        self.assertTrue(any('pmid' in s.lower() for s in make.refuse(p)))      # not a PubMed id
        p = fixture(); p['claims'][0]['source']['year'] = '1901'
        self.assertTrue(any('source year differs' in s for s in make.refuse(p)))      # the cached record says otherwise

    def test_06_cta_and_calm_topics_are_excluded(self):
        for phrase in ('다음 편에서 계속된다', '구독을 누른다', '좋아요 눌러 준다'):
            p = fixture(); p['steps'][0].update(caption=[phrase], keyword=phrase[:2])
            self.assertTrue(make.refuse(p), phrase)
        with patch.object(day, 'kinds', return_value={'잔잔': 'calm_procedure', '설명': 'explainer_only', '급성': 'acute_event'}), patch.object(day, 'weights', return_value={'calm_procedure': .5,'explainer_only': .3,'acute_event':1}):
            got = day.weigh([dict(topic=t, pred_views=v) for t,v in [('잔잔',10**9),('설명',10**9),('급성',1)]])
            self.assertEqual([e['topic'] for e in got], ['급성'])

    def test_07_mesh_io_failure_raises(self):
        import parts
        sections = types.SimpleNamespace(save=lambda *a: (_ for _ in ()).throw(OSError('disk full')))
        with patch.dict(sys.modules, sections=sections):
            with self.assertRaisesRegex(OSError, 'disk full'):
                parts.save('act0_final', np.ones((3,3,3)), [np.arange(3)]*3)
        import mesh_files
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileNotFoundError): mesh_files.read(Path(d),'act0_final')
            with patch.object(parts,'CACHE',Path(d)), patch.dict(sys.modules,sections=sections):
                self.assertFalse(parts.save('act0_final',-np.ones((3,3,3)),[np.arange(3)]*3))
            self.assertIsNone(mesh_files.read(Path(d),'act0_final'))

    def test_08_caption_boundary_does_not_hide_tissue_pop(self):
        import cv2, continuity, hashlib
        with tempfile.TemporaryDirectory() as d:
            for tissue in (False, True):
                movie=Path(d)/('tissue.avi' if tissue else 'caption.avi')
                out=cv2.VideoWriter(str(movie),cv2.VideoWriter_fourcc(*'MJPG'),30,(270,480))
                for f in range(24):
                    frame=np.full((480,270,3),90,np.uint8)
                    frame[55:85,70:200]=220 if f<12 else 30
                    if tissue: frame[260:310,80:160]=220 if f<12 else 90
                    out.write(frame)
                out.release()
                movie.with_suffix('.cuts.json').write_text(json.dumps(dict(sha256=hashlib.sha256(movie.read_bytes()).hexdigest(), frames=[], caption_changes=[dict(frame=12,boxes=[[70,55,200,85]])], width=270,height=480)))
                self.assertEqual(12 in continuity.undeclared(movie),tissue)
            import ast
            tree=ast.parse((ROOT/'anat_kit/composer/compose.py').read_text())
            whole=[n for n in ast.walk(tree) if isinstance(n,ast.keyword) and n.arg=='frames' and isinstance(n.value,ast.ListComp)]
            self.assertEqual(whole, [])

    def test_09_cache_tracks_tune_audio_and_field_dependencies(self):
        from cachekeys import stamps
        p=fixture(); a=stamps(p, make.HERE, make.PIPES['operative_field'])
        p['tune']={'travel':3}; b=stamps(p, make.HERE, make.PIPES['operative_field'])
        self.assertNotEqual(a['plates'],b['plates'])
        read=Path.read_bytes
        for suffix in ('audio.py','warehouse/fieldkit/hand_geo.py','warehouse/fieldkit/nail_operate.py','warehouse/fieldkit/timeline.py'):
            with patch.object(Path,'read_bytes',lambda path: read(path)+(b'\n#changed' if str(path).endswith(suffix) else b'')):
                c=stamps(fixture(),make.HERE,make.PIPES['operative_field'])
            self.assertNotEqual(a['audio'] if suffix=='audio.py' else a['plates'],c['audio'] if suffix=='audio.py' else c['plates'],suffix)

    def test_09b_the_quiet_pad_is_the_default_score(self):
        spec=importlib.util.spec_from_file_location('composer_audio_pad',ROOT/'anat_kit/composer/audio.py'); audio=importlib.util.module_from_spec(spec); spec.loader.exec_module(audio)
        self.assertEqual(audio.SCORE_KIND,'pad')      # a plan whose set names no score gets the pad, not the drone (owner, 8 Dec 2026)
        source=(ROOT/'anat_kit/composer/audio.py').read_text()
        self.assertIn("pad = SCORE_KIND != 'drone'",source)

    def test_10_heartbeat_tracks_stretched_and_uneven_clock(self):
        spec=importlib.util.spec_from_file_location('composer_audio_hardening',ROOT/'anat_kit/composer/audio.py'); audio=importlib.util.module_from_spec(spec); spec.loader.exec_module(audio)
        from scipy.signal import find_peaks
        rate=1200; t=np.arange(rate*20)/rate
        clip=sum(np.exp(-((t-(.95+1.5*k))/.035)**2) for k in range(13)); clip=np.column_stack([clip,clip])
        for duration in (30,120,180):
            p=fixture('subungual_hematoma'); p['duration_s']=duration
            for s in p['steps']: s['frames']*=duration//30
            if duration==180:
                p['steps'][0]['frames']+=60; p['steps'][1]['frames']-=60
            st=state.State(p)
            with patch.multiple(audio,ST=st,RATE=rate,N=st.N*rate//30,CUES=[(0,st.film_frame(484),'heart')]), patch.object(audio,'take',return_value=clip):
                bus,_=audio.effects()
            peaks,_=find_peaks(abs(bus[:,0]),height=np.max(abs(bus))*.45,distance=rate)
            expected=[st.film_frame(28.5+45*k) for k in range(10)]
            for frame in expected[1:8]: self.assertLess(min(abs(peaks*30/rate-frame)),2, (duration,frame))

    def test_11_nightly_failure_and_timeout_are_nonzero(self):
        import improve
        with self.assertRaises(subprocess.CalledProcessError):
            improve.run_job([sys.executable,'-c','raise SystemExit(2)'],timeout=3)
        for timeout in (False, True):
            with self.subTest(timeout=timeout), tempfile.TemporaryDirectory() as d:
                pidfile=Path(d)/'pid'
                code="import subprocess,sys,time; p=subprocess.Popen([sys.executable,'-c','import time; time.sleep(30)'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); open(sys.argv[1],'w').write(str(p.pid)); "
                code += 'time.sleep(30)' if timeout else 'raise SystemExit(2)'
                with self.assertRaises(subprocess.TimeoutExpired if timeout else subprocess.CalledProcessError):
                    improve.run_job([sys.executable,'-c',code,str(pidfile)],timeout=.5)
                pid=int(pidfile.read_text())
                status=subprocess.run(['ps','-o','stat=','-p',str(pid)],capture_output=True,text=True).stdout.strip()
                self.assertTrue(not status or status.startswith('Z'),status)

        # Exercise nightly itself: analytics and audits succeed, but the episode
        # failing or timing out must still produce a failing nightly exit.
        from contextlib import ExitStack, nullcontext
        import improve_calibration, improve_metrics
        sys.path.insert(0,str(ROOT/'channel/analytics'))
        import anatomy_perf
        for failure in (subprocess.CalledProcessError(2,['day']),subprocess.TimeoutExpired(['day'],1)):
            with self.subTest(failure=type(failure).__name__), ExitStack() as stack:
                for name,value in dict(locked=nullcontext(),records=[],classify={},calibration_line='',enforcement='',day_run_pause=None).items():
                    stack.enter_context(patch.object(improve,name,return_value=value))
                for name in ('append','escalate','save_registry','store','atomic'):
                    stack.enter_context(patch.object(improve,name))
                stack.enter_context(patch.object(improve,'REGISTRY',types.SimpleNamespace(read_text=lambda:'[]')))
                stack.enter_context(patch.object(improve_calibration,'update'))
                stack.enter_context(patch.object(improve_metrics,'ingest',return_value=[]))
                stack.enter_context(patch.object(improve_metrics,'experiment',return_value=''))
                stack.enter_context(patch.object(anatomy_perf,'load'))
                stack.enter_context(patch.object(anatomy_perf,'lines',return_value=[]))
                stack.enter_context(patch.object(subprocess,'run',return_value=subprocess.CompletedProcess([],0,'ok','')))
                stack.enter_context(patch.object(improve,'run_job',side_effect=failure))
                stack.enter_context(patch('builtins.print'))
                with self.assertRaises(SystemExit) as exit:
                    improve.nightly(pull=False)
                self.assertTrue(exit.exception.code)

    def test_12_refusal_comparison_requires_same_population(self):
        import daily
        a=dict(top=30,measured=30,rate=.567,topics=['a','b'],model='fixed-model',criteria='v1')
        b=dict(a,rate=.6)
        self.assertTrue(daily.refusal_regressed(a,b))
        for edit in (dict(topics=['a','c']),dict(model='other'),dict(criteria='v2')):
            self.assertFalse(daily.refusal_regressed(a,dict(b,**edit)))
        self.assertFalse(daily.refusal_regressed(dict(top=30,rate=.567),dict(top=30,rate=.6)))

    def test_preflight_runs_tests_after_gate_failure(self):
        import preflight, improve
        with patch.object(preflight,'plan_gates',return_value=['bad plan']), patch.object(preflight,'asset_gates',return_value=[]), patch.object(preflight,'movie_gates',return_value=[]), patch.object(improve,'run_job',side_effect=subprocess.CalledProcessError(1,['tests'],output='FAIL test')) as tests, patch('builtins.print'):
            reasons=preflight.run()
        tests.assert_called_once()
        self.assertIn('bad plan',reasons)
        self.assertTrue(any('test suite failed' in r for r in reasons))

    def test_13_music_uses_persistent_path_and_missing_is_clear(self):
        spec=importlib.util.spec_from_file_location('operative_recipe_hardening',ROOT/'anat_kit/templates/operative/recipe.py'); recipe=importlib.util.module_from_spec(spec); spec.loader.exec_module(recipe)
        self.assertNotIn('/tmp/',str(recipe.MUSIC)); self.assertNotIn('/private/tmp/',str(recipe.MUSIC))
        with patch.object(recipe,'MUSIC',ROOT/'.astra-work/nonexistent-music.wav'):
            with self.assertRaisesRegex(FileNotFoundError,'ANAT_OPERATIVE_MUSIC'):
                recipe.music_path()

    def test_14_master_render_timeout_follows_its_frames_and_drafts_keep_the_fixed_hour(self):
        import proc
        self.assertEqual(make.timeout_of(['blender','-P','render.py','--',0,150,'--res',270,'--fast'],'render_chunk'),proc.TIMEOUT['render_chunk'])
        self.assertEqual(make.timeout_of(['blender','-P','render.py','--',0,50,'--res',1080],'render_chunk'),proc.TIMEOUT['render_chunk'])
        self.assertEqual(make.timeout_of(['blender','-P','render.py','--',0,1530,'--res',1080],'render_chunk'),1530*proc.MASTER_FRAME_CEILING)
        self.assertGreater(make.timeout_of(['blender','-P','render.py','--',0,1,'--res',1080,'--only',*range(300),'--alt'],'render_chunk'),3600)
        self.assertEqual(make.timeout_of(['ffmpeg'],'ffmpeg'),proc.TIMEOUT['ffmpeg'])

    def test_15_day_py_without_jsonschema_reexecs_under_the_venv_or_says_why(self):
        with patch.dict(sys.modules,{'jsonschema':None}), patch.object(day.os,'execve') as ex, patch.object(day.os.path,'exists',return_value=True), patch.object(day.os.path,'realpath',side_effect=lambda x:x), patch.object(sys,'executable','/usr/bin/python3'):
            os.environ.pop('DAY_REEXEC',None)
            with self.assertRaises(SystemExit): day.ensure_deps()      # the mocked execve returns; a real one never does
        self.assertEqual(ex.call_args[0][0],day.VENV_PYTHON); self.assertEqual(ex.call_args[0][2]['DAY_REEXEC'],'1')
        with patch.dict(sys.modules,{'jsonschema':None}), patch.object(day.os.path,'exists',return_value=False):
            with self.assertRaisesRegex(SystemExit,'needs jsonschema'): day.ensure_deps()

    def test_16_a_master_retry_still_finds_the_approval_after_master_missed(self):
        old=day.LEDGER; day.LEDGER=Path(tempfile.mkdtemp())/'l.jsonl'
        try:
            day.record(date='2026-12-08',topic='t',status='draft_ready'); day.record(date='2026-12-08',topic='t',status='approved',work='w')
            day.record(date='2026-12-08',topic='t',status='master_missed')
            self.assertEqual(day.approval_of('2026-12-08')['work'],'w')
            day.record(date='2026-12-08',topic='t',status='rejected')
            self.assertIsNone(day.approval_of('2026-12-08'))
            day.record(date='2026-12-08',topic='t',status='draft_ready')
            self.assertIsNone(day.approval_of('2026-12-08'))
        finally: day.LEDGER=old

    def test_17_a_master_missed_only_for_an_undeclared_change_is_cleared_by_declaring_the_frame_without_a_render(self):
        import approved_bar
        work=Path(tempfile.mkdtemp()); movie=work/'master.mp4'; movie.write_bytes(b'x')
        movie.with_suffix('.cuts.json').write_text(json.dumps(dict(sha256='s',frames=[10])))
        old=day.LEDGER; day.LEDGER=Path(tempfile.mkdtemp())/'l.jsonl'
        try:
            day.record(date='2026-12-14',topic='t',status='approved',work=str(work))
            day.record(date='2026-12-14',topic='t',status='master_missed',reasons=['cuts: undeclared one-frame change at f343: x'])
            self.assertIsNone(day.rejudged('2026-12-14',work))      # nothing declared yet: the master is rendered as before
            (work/'declared_frames.json').write_text(json.dumps(dict(frames=[343])))
            seen=[]
            def judge(m,draft=False): seen.append(json.loads(m.with_suffix('.cuts.json').read_text())['frames']); return dict(row={},misses=[])
            import deliver_check      # the one-byte stand-in is no movie; the delivery check has its own tests (composer/test_deliver_guards.py)
            with patch.object(approved_bar,'judge',judge), patch.object(deliver_check,'check',lambda m: []):
                result=day.rejudged('2026-12-14',work)
            self.assertTrue(result['pass']); self.assertEqual(seen,[[10,343]])
            day.record(date='2026-12-14',topic='t',status='master_missed',reasons=['size: too small'])
            self.assertIsNone(day.rejudged('2026-12-14',work))      # any other miss still needs the render
        finally: day.LEDGER=old


if __name__ == '__main__': unittest.main()
