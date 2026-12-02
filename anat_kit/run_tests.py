"""Run every test file under anat_kit, each in its own directory with the kit's folders on the path. Exit 1 if any file fails.

    /Users/isaac/projects/verdict-kr/work/.venv/bin/python anat_kit/run_tests.py

A file with unittest cases runs through unittest; a file of bare `test_` functions runs as a script (its __main__ calls them). test_noise_gate.py is a measurement
that needs a frames directory argument, not a unit test, and is listed as skipped. jsonschema comes from .astra-work/kit-deps (RUNBOOK) when the environment lacks it.
"""
import os
import subprocess
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parent
NEEDS_ARGUMENTS = {'test_noise_gate.py'}
failed = []
tests = [*KIT.rglob('test_*.py'), *(KIT.parent/'planner').glob('test_*.py'), *(KIT.parent/'channel').glob('test_*.py')]
for test in sorted(tests):
    if '.astra-work' in test.parts: continue
    if test.name in NEEDS_ARGUMENTS: print('skip  ' + str(test.relative_to(KIT.parent)) + '  needs a frames directory argument'); continue
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(KIT), str(KIT / 'gates'), str(KIT / 'composer'), str(KIT / 'warehouse'), str(KIT / 'layout'), str(KIT / 'library'), str(KIT.parent / '.astra-work/kit-deps'), os.environ.get('PYTHONPATH', '')]))
    cases = 'unittest' in test.read_text() and 'TestCase' in test.read_text()
    run = subprocess.run([sys.executable, '-m', 'unittest', test.stem] if cases else [sys.executable, test.name], cwd=test.parent, env=env, capture_output=True, text=True)
    last = ((run.stderr if cases else run.stdout).strip().splitlines() or ['no output'])[-1]
    print(('ok    ' if run.returncode == 0 else 'FAIL  ') + str(test.relative_to(KIT.parent)) + '  ' + last, flush=True)
    if run.returncode: failed.append(test); print(run.stderr[-1500:])
sys.exit(1 if failed else 0)
