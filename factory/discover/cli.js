import { mkdir, appendFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { createAdapters } from './adapters.js';

export async function main(args = process.argv.slice(2), { adapters = createAdapters(), log = console.log, output = 'local/discover' } = {}) {
  let date, dry = false, sources;
  for (let i = 0; i < args.length; i++) {
    if (args[i] === '--date') date = args[++i];
    else if (args[i] === '--sources') sources = args[++i]?.split(',');
    else if (args[i] === '--dry-run') dry = true;
    else throw new Error(`Unknown argument: ${args[i]}`);
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(date || '') || !Number.isFinite(Date.parse(date)) || new Date(date).toISOString().slice(0, 10) !== date) throw new Error('--date must be a valid YYYY-MM-DD');
  if (sources?.some(name => !adapters.some(a => a.source === name)) || sources?.length === 0) throw new Error('Unknown source');
  const results = [];
  for (const adapter of adapters.filter(a => !sources || sources.includes(a.source))) {
    let result;
    try { result = await adapter.run({ date }); }
    catch { result = { source: adapter.source, ok: false, rows: [], pages: 0, error: { kind: 'parse' } }; }
    results.push(result);
    log(`${result.source} ok=${result.ok} rows=${result.rows.length} pages=${result.pages} error=${result.error?.kind || '-'}`);
  }
  if (!dry) {
    await mkdir(output, { recursive: true });
    const rows = results.flatMap(r => r.rows);
    await appendFile(resolve(output, `${date}.jsonl`), rows.map(r => JSON.stringify(r) + '\n').join(''));
  }
  return results.some(r => r.ok) ? 0 : 1;
}
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main().then(code => { process.exitCode = code; }).catch(error => { console.error(error.message); process.exitCode = 1; });
}
