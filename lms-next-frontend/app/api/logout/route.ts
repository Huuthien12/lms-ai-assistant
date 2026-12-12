import { NextResponse } from 'next/server';
import { cookieName, deleteSession, sameOrigin } from '../../../lib/session';
export async function POST(request: Request) {
  if (!sameOrigin(request)) return NextResponse.json({error:'Yêu cầu không hợp lệ'},{status:403});
  deleteSession(request.headers.get('cookie')?.match(/(?:^|;\s*)deeptutor_session=([^;]+)/)?.[1]);
  const response=NextResponse.json({ok:true}); response.cookies.delete(cookieName); return response;
}
