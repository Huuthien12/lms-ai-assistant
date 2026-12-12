import 'server-only';
import { randomBytes } from 'node:crypto';

// Local demonstration only: sessions intentionally disappear when Next.js restarts.
type Entry = { token: string; expires: number };
const globalSessions = globalThis as typeof globalThis & { demoSessions?: Map<string, Entry> };
const sessions = globalSessions.demoSessions ??= new Map();
export const cookieName = 'deeptutor_session';
export function makeSession(token: string) {
  const id = randomBytes(32).toString('hex');
  sessions.set(id, { token, expires: Date.now() + 8 * 60 * 60 * 1000 });
  return id;
}
export function getToken(id?: string) {
  if (!id) return undefined;
  const entry = sessions.get(id);
  if (!entry || entry.expires < Date.now()) { sessions.delete(id); return undefined; }
  return entry.token;
}
export function deleteSession(id?: string) { if (id) sessions.delete(id); }
const configuredBackend = (process.env.LMS_FASTAPI_URL || 'http://127.0.0.1:8002').trim();
const parsedBackend = new URL(configuredBackend);
if (parsedBackend.protocol !== 'http:' || parsedBackend.hostname !== '127.0.0.1'
  || !['8001', '8002'].includes(parsedBackend.port) || parsedBackend.pathname !== '/'
  || parsedBackend.search || parsedBackend.hash || parsedBackend.username || parsedBackend.password) {
  throw new Error('LMS_FASTAPI_URL must target the approved loopback FastAPI port.');
}
export const backend = parsedBackend.origin;
export function sameOrigin(request: Request) {
  const origin = request.headers.get('origin');
  try { const parsed = new URL(origin ?? ''); return parsed.protocol === 'http:' && parsed.hostname === '127.0.0.1' && parsed.host === request.headers.get('host'); } catch { return false; }
}
