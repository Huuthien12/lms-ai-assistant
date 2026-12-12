import { NextResponse } from 'next/server';
import { backend, cookieName, deleteSession, makeSession, sameOrigin } from '../../../lib/session';
export const runtime = 'nodejs';
export async function POST(request: Request) {
  if (!sameOrigin(request)) return NextResponse.json({error:'Yêu cầu không hợp lệ'}, {status:403});
  let token: unknown;
  try { token = (await request.json()).token; } catch { return NextResponse.json({error:'Dữ liệu không hợp lệ'}, {status:400}); }
  if (typeof token !== 'string' || !token.trim() || token.length > 512 || /[\r\n]/.test(token)) return NextResponse.json({error:'Vui lòng nhập token Moodle'}, {status:400});
  try {
    const response = await fetch(backend+'/auth/me', {headers:{Authorization:'Bearer '+token.trim()},cache:'no-store',signal:AbortSignal.timeout(30000)});
    if (!response.ok) return NextResponse.json({error:response.status === 401 ? 'Token không hợp lệ hoặc đã hết hạn.' : 'Không thể xác thực với Moodle.'},{status:response.status});
    const identity = await response.json();
    const previous = request.headers.get('cookie')?.match(/(?:^|;\s*)deeptutor_session=([^;]+)/)?.[1];
    deleteSession(previous);
    const result = NextResponse.json({courses:identity.courses});
    result.cookies.set(cookieName,makeSession(token.trim()),{httpOnly:true,sameSite:'strict',path:'/',maxAge:28800});
    result.headers.set('Cache-Control','no-store');
    return result;
  } catch { return NextResponse.json({error:'Không kết nối được backend DeepTutor.'},{status:503}); }
}
