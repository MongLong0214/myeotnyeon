#!/usr/bin/env python3
"""One command per draft/final:  python anat_kit/run.py EPISODE_DIR TAG [--draft|--final|--final-fast] [--from STAGE]
Stages: build -> render -> labelpos -> labels -> compose -> sfx -> assemble -> sheet -> gates.
Outputs in EPISODE_DIR: frames_<TAG>_raw/, frames_<TAG>/, <TAG>.mp4, sheet_<TAG>.png, gates/<TAG>_gates.json.
Needs episode.json (anat_kit/schema/episode.schema.json), build.py (stage C) and the region pack blend (solids.py output)."""
import sys, os, subprocess, json, time, shutil
KIT = os.path.dirname(os.path.abspath(__file__)); E = os.path.abspath(sys.argv[1]); TAG = sys.argv[2]
mode = [a for a in sys.argv[3:] if a.startswith('--') and a != '--from']; mode = mode[0] if mode else '--draft'
start = sys.argv[sys.argv.index('--from') + 1] if '--from' in sys.argv else 'build'
B = '/Applications/Blender.app/Contents/MacOS/Blender'; PY = '/Users/isaac/projects/verdict-kr/work/.venv/bin/python'; PYSCI = '/Users/isaac/projects/verdict-kr/work/research/tts_bakeoff/venvs/melo/bin/python'
STAGES = ['build', 'render', 'labelpos', 'labels', 'compose', 'sfx', 'narration', 'assemble', 'sheet', 'gates']   # gates also run provenance_gate.py and credit_ui_check.py
def sh(cmd, **kw):
    t = time.time(); r = subprocess.run(cmd, cwd=E, **kw); print('  %.0fs' % (time.time() - t), ' '.join(map(str, cmd))[:110], flush=True); return r
def ep_has_narration(): return bool(json.load(open(E + '/episode.json')).get('narration'))
def go(s): return STAGES.index(s) >= STAGES.index(start)
raw, fin = f'frames_{TAG}_raw', f'frames_{TAG}'
if go('build'): sh([B, '-b', 'neck_solids.blend', '-P', 'build.py'], stdout=open(f'build_{TAG}.log', 'w'), stderr=subprocess.STDOUT)
if go('render'):
    while subprocess.run(['pgrep', '-x', 'Blender'], capture_output=True).stdout.strip(): print('another Blender job is running; waiting', flush=True); time.sleep(20)
    shutil.rmtree(raw, ignore_errors=True); os.makedirs(raw)
    sh([B, '-b', 'neck.blend', '-P', KIT + '/blender/rset.py', '-a', '--', f'//{raw}/f_', mode], stdout=open(f'render_{TAG}.log', 'w'), stderr=subprocess.STDOUT)
if go('labelpos'): sh([B, '-b', 'neck.blend', '-P', KIT + '/blender/labelpos.py', '--', E], stdout=subprocess.DEVNULL)
if go('labels') and json.load(open(E + '/episode.json')).get('xfades'): sh([PY, KIT + '/layout/xfade.py', E, raw], stdout=subprocess.DEVNULL)   # compositing crossfades between shots
if go('labels'): sh([PY, '-I', KIT + '/layout/labels2d.py', E, raw, fin], stdout=subprocess.DEVNULL)
if go('compose'): sh([PY, KIT + '/layout/compose.py', E], stdout=subprocess.DEVNULL)
if go('sfx'): sh([PY, KIT + '/layout/sfx_earshot.py', E], stdout=subprocess.DEVNULL)   # ALL sound from earshot (numpy sfx.py retired)
if go('narration') and ep_has_narration(): sh([PYSCI.replace('melo', 'mlx'), KIT + '/layout/narration.py', E], stdout=open('narration.log', 'w'), stderr=subprocess.STDOUT)   # Qwen3-TTS Sohee + SFX ducking
if go('assemble'): sh([PY, KIT + '/layout/assemble.py', E, f'{fin}/f_%04d.png', f'{TAG}.mp4'])
if go('sheet'): sh(['ffmpeg', '-v', 'error', '-y', '-i', f'{TAG}.mp4', '-vf', 'fps=0.5,scale=216:384,tile=11x2', '-frames:v', '1', '-update', '1', f'sheet_{TAG}.png'])
if go('gates'):
    os.makedirs(E + '/gates', exist_ok=True)
    r = sh([PY, KIT + '/gates/video_gates.py', f'{TAG}.mp4', fin, E + '/gates/layout.json'] + (['--draft'] if mode == '--draft' else []), stdout=open(f'gates/{TAG}_gates.json', 'w'), stderr=subprocess.DEVNULL)
    print('video_gates exit', r.returncode)
    sh([B, '-b', 'neck.blend', '-P', KIT + '/gates/provenance_gate.py', '--', f'gates/{TAG}_provenance.json'], stdout=subprocess.DEVNULL)
    sh([PY, KIT + '/gates/facts_gate.py', E], stdout=open(f'gates/{TAG}_facts.json', 'w'))
    m = sh([PY, KIT + '/gates/defects_meta.py'], stdout=open(f'gates/{TAG}_defects_meta.json', 'w')); print('defects_meta exit', m.returncode)   # the build fails if a defect class lacks enforcement or a failing fixture
    sh([B, '-b', 'neck.blend', '-P', KIT + '/gates/human_gate.py', '--', 'gates/human_dump.json'], stdout=subprocess.DEVNULL)   # person-reads-as-human measurements (checks.human_reads_as_human)
    c = sh([PY, KIT + '/gates/checks.py', 'all', E, TAG], stdout=open(f'gates/{TAG}_checks.json', 'w')); print('checks exit', c.returncode)
    sh([B, '-b', 'neck.blend', '-P', KIT + '/gates/penetration_gate.py', '--', f'gates/{TAG}_penetration.json'], stdout=subprocess.DEVNULL)
    au = sh([PY, KIT + '/gates/audio_gate.py', E, f'{TAG}.mp4'], stdout=open(f'gates/{TAG}_audio.json', 'w')); print('audio exit', au.returncode)
    if ep_has_narration(): nr = sh([PY, KIT + '/gates/narration_gate.py', E, f'{TAG}.mp4'], stdout=open(f'gates/{TAG}_narration.json', 'w')); print('narration exit', nr.returncode)
    sh([PY, KIT + '/layout/make_description.py', E], stdout=subprocess.DEVNULL); dg = sh([PY, KIT + '/gates/description_gate.py', E], stdout=open(f'gates/{TAG}_description.json', 'w')); print('description exit', dg.returncode)
    r2 = sh([PY, KIT + '/gates/credit_ui_check.py', f'{TAG}.mp4', E, f'gates/{TAG}_credit_ui.png'], stdout=open(f'gates/{TAG}_credit_ui.json', 'w')); print('credit_ui exit', r2.returncode)
