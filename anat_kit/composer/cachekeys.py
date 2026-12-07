"""Cache dependency closure. Field modules and data are discovered, never hand-listed."""
import hashlib
import json


def stamps(plan, here, pipe, render=None):
    def digest(files):
        return [(str(p.resolve()),hashlib.sha256(p.read_bytes()).hexdigest()) for p in sorted(set(files))]
    field = plan['subject']['kind'] == 'operative_field'
    dependencies = [here / p for p in pipe['code']]
    dependencies += [p for p in here.glob('*.py') if not p.name.startswith('test_')]
    if field:
        dependencies += [p for p in (here.parent/'warehouse/fieldkit').rglob('*') if p.is_file() and p.suffix in ('.py','.json','.blend','.png','.jpg','.hdr','.exr')]
        import paths
        dependencies += [p for p in (here.parent/'library').glob('*.py')]
        dependencies += [paths.SRC/'anat_kit/library/v0.2.0/body_inside_library.blend', paths.SRC/'anat_kit/assets/studio_small_09_2k.exr', paths.MESHES/'FJ3182.obj']
    geometry = [digest(dependencies),plan]
    scene = [geometry,digest([here/pipe['build'],here/'mesh_files.py'])]
    plates = [scene,digest([here/'render.py',here/'render_field.py',here/'probe.py']),plan.get('tune'),plan.get('grade'),render]
    audio = [geometry,digest([here/p for p in ('audio.py','cue_audio.py','event_cues.py','soundcheck.py')])]
    return {key:hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest() for key,value in dict(geometry=geometry,scene=scene,plates=plates,audio=audio).items()}
