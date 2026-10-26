import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { SourceError } from './http.js';

export async function naverKeys({ platform = process.platform, run = promisify(execFile) } = {}) {
  async function get(service) {
    if (platform === 'darwin') {
      try { return (await run('security', ['find-generic-password', '-s', service, '-a', 'myeotnyeon', '-w'])).stdout.trim(); } catch { /* Never surface keychain output. */ }
    }
    return '';
  }
  const id = await get('myeotnyeon.naver.client_id');
  const secret = await get('myeotnyeon.naver.client_secret');
  if (!id || !secret) throw new SourceError('config', 'Naver credentials are unavailable');
  return { 'X-Naver-Client-Id': id, 'X-Naver-Client-Secret': secret };
}
