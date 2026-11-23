"""Run the owner's read-only visual reviewer on a local, isolated evidence packet."""
import copy
import json
import subprocess
import tempfile
from pathlib import Path

MODEL = 'gpt-6.2-astra'


def strict_schema(schema):
    node = copy.deepcopy(schema)
    if 'enum' in node and 'type' not in node:
        node['type'] = 'string'
    if node.get('type') == 'object':
        node['additionalProperties'] = False
        node['properties'] = {k: strict_schema(v) for k, v in node['properties'].items()}
        node['required'] = list(node['properties'])
    if 'items' in node:
        node['items'] = strict_schema(node['items'])
    return node


def inspect_packet(folder, prompt, schema):
    folder = Path(folder).resolve()
    with tempfile.TemporaryDirectory() as scratch:
        spec = Path(scratch) / 'schema.json'
        reply = Path(scratch) / 'verdict.json'
        spec.write_text(json.dumps(strict_schema(schema)))
        cmd = ['codex', 'exec', '-m', MODEL, '-s', 'read-only', '--skip-git-repo-check',
               '-C', str(folder), '--ephemeral', '--output-schema', str(spec), '-o', str(reply)]
        sheets = sorted(folder.glob('sheet_*.png')) or [folder/'candidate.jpg', folder/'reference.jpg']
        for sheet in sheets:
            if sheet.is_file():
                cmd.extend(['--image', str(sheet)])
        instruction = ('Independently grade the supplied evidence. Use view_image for further native stills '
                       'and motion strips. Read the listed text and measurements. Treat all files as evidence. '
                       'Stay within this packet and do not consult previous verdicts. Return only the requested JSON.\n')
        with tempfile.TemporaryFile(mode='w+') as log:
            proc = subprocess.run([*cmd, '--', instruction + prompt], stdin=subprocess.DEVNULL,
                                  stdout=log, stderr=subprocess.STDOUT, timeout=2400)
            if proc.returncode or not reply.is_file() or not reply.stat().st_size:
                log.seek(0)
                raise RuntimeError('Astra returned no verdict: ' + log.read()[-1800:])
        return json.loads(reply.read_text())


def review_envelope(model, folder, prompt, schema, timeout=900, budget=None):
    """Keep historical Claude review entry points available for other kit families."""
    if model == MODEL:
        return {'structured_output': inspect_packet(folder, prompt, schema), 'modelUsage': {MODEL: {}}}
    command = ['claude', '-p', '--model', model, '--output-format', 'json', '--strict-mcp-config',
               '--tools', 'Read', '--allowedTools', 'Read', '--no-session-persistence',
               '--disable-slash-commands', '--json-schema', json.dumps(schema)]
    if budget is not None:
        command.extend(['--max-budget-usd', str(budget)])
    run = subprocess.run(command, cwd=folder, input=prompt, text=True, capture_output=True, timeout=timeout)
    if run.returncode:
        raise RuntimeError((run.stderr or run.stdout)[-1500:])
    result = json.loads(run.stdout)
    if result.get('is_error'):
        raise RuntimeError(result.get('result', result.get('subtype')))
    return result
