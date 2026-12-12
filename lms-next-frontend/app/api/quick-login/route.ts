import { execFile as execFileCallback } from 'node:child_process';
import { NextResponse } from 'next/server';
import { backend, cookieName, deleteSession, makeSession, sameOrigin } from '../../../lib/session';

export const runtime = 'nodejs';

const accounts = [
  { key: 'teacher-l', label: 'Giảng viên L', description: 'Quản lý và đồng bộ học liệu', icon: 'teacher' },
  { key: 'student-a', label: 'Sinh viên A', description: 'Hỏi đáp, luyện tập và ôn tập', icon: 'student' },
  { key: 'student-b', label: 'Sinh viên B', description: 'Học theo học phần được cấp quyền', icon: 'student' },
] as const;

function localDemoEnabled(request: Request) {
  const agentTest = process.env.DEEPTUTOR_AGENT_TEST === 'true';
  if (agentTest && backend !== 'http://127.0.0.1:8002') return false;
  const demoHost = agentTest || process.env.DEEPTUTOR_DEFENSE_DEMO === 'true'
    ? '127.0.0.1:3001'
    : '127.0.0.1:3000';
  return process.env.DEMO_QUICK_LOGIN_ENABLED === 'true' && request.headers.get('host') === demoHost;
}

function readToken(accountKey: string) {
  const python = process.env.DEMO_QUICK_LOGIN_PYTHON;
  const moduleDir = process.env.DEMO_QUICK_LOGIN_MODULE_DIR;
  if (!python || !moduleDir || !process.env.LOCALAPPDATA) throw new Error('Quick Login is not configured.');

  const source = "import os,sys;sys.path.insert(0,os.environ['DEMO_QUICK_LOGIN_MODULE_DIR']);from demo_quick_login import configured_accounts,load_account_token;account=next((item for item in configured_accounts() if item.key==sys.argv[1]),None);sys.stdout.write(load_account_token(account) if account is not None else '')";
  const env = {
    NODE_ENV: process.env.NODE_ENV || 'development',
    PATH: process.env.Path || process.env.PATH,
    SystemRoot: process.env.SystemRoot || process.env.SYSTEMROOT,
    ProgramFiles: process.env.ProgramFiles || process.env.PROGRAMFILES,
    LOCALAPPDATA: process.env.LOCALAPPDATA,
    DEMO_QUICK_LOGIN_ENABLED: 'true',
    DEMO_QUICK_LOGIN_MODULE_DIR: moduleDir,
    DEMO_DPAPI_SECRET_DIR: process.env.DEMO_DPAPI_SECRET_DIR,
    DEMO_QUICK_LOGIN_ACCOUNTS: process.env.DEMO_QUICK_LOGIN_ACCOUNTS,
    PYTHONUTF8: '1',
    PYTHONIOENCODING: 'utf-8',
  } as NodeJS.ProcessEnv;

  return new Promise<string>((resolve, reject) => {
    execFileCallback(python, ['-c', source, accountKey], {
      cwd: moduleDir, env, windowsHide: true, timeout: 8000, maxBuffer: 4096, encoding: 'utf8',
    }, (error, stdout) => {
      const token = String(stdout || '').trim();
      if (error || !token) reject(new Error('DPAPI credential unavailable.'));
      else resolve(token);
    });
  });
}

export async function GET(request: Request) {
  if (!localDemoEnabled(request)) return new Response(null, { status: 404, headers: { 'Cache-Control': 'no-store' } });
  return NextResponse.json({ accounts }, { headers: { 'Cache-Control': 'no-store' } });
}

export async function POST(request: Request) {
  if (!localDemoEnabled(request)) return NextResponse.json({ error: 'Không hỗ trợ đăng nhập nhanh.' }, { status: 404 });
  if (!sameOrigin(request)) return NextResponse.json({ error: 'Yêu cầu không hợp lệ.' }, { status: 403 });

  let accountKey: unknown;
  try { accountKey = (await request.json()).account_key; } catch { return NextResponse.json({ error: 'Dữ liệu không hợp lệ.' }, { status: 400 }); }
  if (typeof accountKey !== 'string' || !accounts.some(account => account.key === accountKey))
    return NextResponse.json({ error: 'Tài khoản demo không hợp lệ.' }, { status: 400 });

  let token = '';
  try { token = await readToken(accountKey); }
  catch {
    return NextResponse.json({ error: 'Chưa đọc được DPAPI của tài khoản này. Hãy dùng quy trình provisioning hiện có trên máy Windows.' }, { status: 503, headers: { 'Cache-Control': 'no-store' } });
  }

  try {
    const response = await fetch(backend + '/auth/me', {
      headers: { Authorization: 'Bearer ' + token }, cache: 'no-store', signal: AbortSignal.timeout(30000),
    });
    if (!response.ok) return NextResponse.json({ error: response.status === 401 ? 'Token Moodle của tài khoản demo không hợp lệ hoặc đã hết hạn.' : 'Không thể xác thực tài khoản với Moodle.' }, { status: response.status, headers: { 'Cache-Control': 'no-store' } });
    const identity = await response.json();
    if (!Array.isArray(identity?.courses)) return NextResponse.json({ error: 'Phản hồi xác thực Moodle không hợp lệ.' }, { status: 502 });

    const previous = request.headers.get('cookie')?.match(/(?:^|;\s*)deeptutor_session=([^;]+)/)?.[1];
    deleteSession(previous);
    const result = NextResponse.json({ courses: identity.courses, moodle_user_id: identity.moodle_user_id }, { headers: { 'Cache-Control': 'no-store' } });
    result.cookies.set(cookieName, makeSession(token), { httpOnly: true, sameSite: 'strict', path: '/', maxAge: 28800 });
    return result;
  } catch {
    return NextResponse.json({ error: 'Không kết nối được backend hoặc Moodle.' }, { status: 503, headers: { 'Cache-Control': 'no-store' } });
  }
}
