"""Cache keys: each stage's key holds what that stage reads, discovered from the code's own imports and from the plan's own fields, never hand-listed.

geometry  the code that makes per-frame meshes (its import closure) + the plan's picture content
scene     geometry + the scene builder's closure
plates    the renderer's and builder's closures + settings (width, samples, tune, grade); NOT the plan: a plan edit costs only the shots it changed (step_keys)
audio     geometry + the sound code's closure
A caption, label, title, claim or source is read by compose.py alone, so editing one stales nothing that renders.
"""
import ast
import hashlib
import json
from pathlib import Path

COMPOSE_ONLY_TOP = ('title', 'claims', 'topic', 'notes', 'description', 'answer')
COMPOSE_ONLY_STEP = ('id', 'caption', 'keyword', 'label', 'claim', 'pmid', 'stage')


SKIP = ('proc', 'runstate')      # process and state plumbing: editing it changes no picture


def closure(entries, roots):
    """The files a program reads from this kit: its own file and, transitively, every module it imports that lives under `roots` (a package counts as all its files)."""
    seen, queue = {}, [Path(e) for e in entries]
    while queue:
        path = queue.pop()
        if path in seen or not path.is_file(): continue
        seen[path] = True
        if path.suffix != '.py': continue
        for node in ast.walk(ast.parse(path.read_text())):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module] if isinstance(node, ast.ImportFrom) and node.module and not node.level else []
            for name in names:
                head = name.split('.')[0]
                if head in SKIP: continue
                files = [r / f'{head}.py' for r in roots if (r / f'{head}.py').is_file()]      # a module file wins over a folder of the same name (anat_kit/warehouse/ is a folder, warehouse.py the module)
                packages = [r / head for r in roots if (r / head / '__init__.py').is_file()] if not files else []
                queue += files[:1] + [p for pkg in packages[:1] for p in pkg.rglob('*') if p.is_file() and p.suffix in ('.py', '.json')]
    return sorted(seen)


def picture(plan):
    """The plan's content that changes what is drawn: everything but the words, labels and sources compose.py alone reads."""
    top = {k: v for k, v in plan.items() if k not in COMPOSE_ONLY_TOP and k != 'steps'}
    return dict(top, steps=[{k: v for k, v in s.items() if k not in COMPOSE_ONLY_STEP} for s in plan['steps']])


def step_keys(plan):
    """One key per step: everything drawn up to and including it (actions accumulate, so an edit changes its own shot and every later one) and the next step's view (the camera eases toward it)."""
    p = picture(plan); steps = p['steps']; head = {k: v for k, v in p.items() if k != 'steps'}
    return [hashlib.sha256(json.dumps([head, steps[:i + 1], {k: steps[i + 1][k] for k in ('view', 'camera', 'mode', 'new_view', 'transition') if k in steps[i + 1]} if i + 1 < len(steps) else None], sort_keys=True).encode()).hexdigest() for i in range(len(steps))]


def stamps(plan, here, pipe, render=None):
    def digest(files):
        return [(str(p.resolve()), hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(set(files))]
    here = Path(here); kit = here.parent
    roots = [here, kit, kit / 'warehouse', kit / 'library', kit / 'layout']
    field = plan['subject']['kind'] == 'operative_field'
    geometry_code = closure([here / p for p in pipe['code']], roots)
    if field:
        geometry_code += [p for p in (kit / 'warehouse/fieldkit').rglob('*') if p.is_file() and p.suffix in ('.py', '.json', '.blend', '.png', '.jpg', '.hdr', '.exr')]
        import paths
        geometry_code += [p for p in (kit / 'library').glob('*.py')]
        geometry_code += [paths.SRC / 'anat_kit/library/v0.2.0/body_inside_library.blend', paths.SRC / 'anat_kit/assets/studio_small_09_2k.exr', paths.MESHES / 'FJ3182.obj']
    geometry = [digest(geometry_code), picture(plan)]
    build_code = closure([here / pipe['build'], here / 'mesh_files.py'], roots)
    scene = [geometry, digest(build_code), bool((render or {}).get('fast'))]      # a draft scene carries lighter skin meshes (parts.DRAFT_VERTS)
    render_code = closure([here / 'render.py', here / 'render_field.py'], roots)
    plates = [digest(geometry_code), digest(build_code), digest(render_code), plan.get('tune'), plan.get('grade'), render]
    audio = [geometry, digest(closure([here / p for p in ('audio.py', 'cue_audio.py', 'event_cues.py', 'soundcheck.py')], roots))]
    return {key: hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest() for key, value in dict(geometry=geometry, scene=scene, plates=plates, audio=audio).items()}
