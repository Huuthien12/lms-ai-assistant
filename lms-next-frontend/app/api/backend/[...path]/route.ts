import { NextResponse } from 'next/server';
import { backend, getToken, sameOrigin } from '../../../../lib/session';
export const runtime='nodejs';
const allowed=/^\/(?:auth\/me|learning\/(?:courses\/[A-Za-z0-9_-]+\/(?:overview|documents(?:\/[A-Za-z0-9._:-]+\/(?:sync|file))?|resources|history|chat|quizzes|flashcards|flashcard-decks|progress|recommendations)|quizzes\/[A-Za-z0-9_-]+\/attempts|attempts\/[A-Za-z0-9_-]+\/(?:submit|review|review-flashcards)|flashcards\/[A-Za-z0-9_-]+\/reviews))$/;
const allowedDelete=/^\/learning\/courses\/[A-Za-z0-9_-]+\/history$/;
const allowedUnpublish=/^\/learning\/courses\/[A-Za-z0-9_-]+\/documents\/[A-Za-z0-9._:-]+$/;
const allowedAgentReads=/^\/learning\/courses\/[A-Za-z0-9_-]+\/agent\/(?:profile|wrong-answers|weak-topics|materials|plan)$/;
const allowedAgentWrites=/^\/learning\/courses\/[A-Za-z0-9_-]+\/agent\/(?:plan|plans\/[a-f0-9]{32}\/(?:evaluate|tasks\/[a-f0-9]{32}\/reviewed))$/;
async function proxy(request: Request, context: {params:Promise<{path:string[]}>}) {
  if (request.method !== 'GET' && !sameOrigin(request)) return NextResponse.json({error:'Yêu cầu không hợp lệ'},{status:403});
  const id=request.headers.get('cookie')?.match(/(?:^|;\s*)deeptutor_session=([^;]+)/)?.[1];
  const token=getToken(id); if(!token) return NextResponse.json({error:'Phiên đăng nhập đã hết hạn.'},{status:401});
  const parts=(await context.params).path;
  if(parts.some(p=>p.includes('/') || p.includes('\\'))) return NextResponse.json({error:'Đường dẫn không hợp lệ'},{status:400});
  const path='/'+parts.join('/');
  const agentAllowed=request.method==='GET' ? allowedAgentReads.test(path)
    : request.method==='POST' && allowedAgentWrites.test(path);
  if(request.method==='DELETE' ? (!allowedDelete.test(path) && !allowedUnpublish.test(path)) : !allowed.test(path) && !agentAllowed)
    return NextResponse.json({error:'Không hỗ trợ yêu cầu này'},{status:404});
  try {
    const headers:Record<string,string>={Authorization:'Bearer '+token};
    let body:string|undefined;
    if(request.method==='POST'){body=await request.text(); if(body.length>20000) return NextResponse.json({error:'Dữ liệu quá lớn'},{status:413}); if(body) headers['Content-Type']='application/json';}
    const r=await fetch(backend+path,{method:request.method,headers,body:body||undefined,cache:'no-store',redirect:'error',signal:AbortSignal.timeout(180000)});
    if(path.endsWith('/file')) {
      if(!r.ok) return new Response(await r.text(),{status:r.status,headers:{'content-type':'application/json','cache-control':'no-store'}});
      const headers=new Headers({'cache-control':'no-store','x-content-type-options':'nosniff'});
      for(const name of ['content-type','content-disposition']){const value=r.headers.get(name);if(value)headers.set(name,value)}
      return new Response(await r.arrayBuffer(),{status:r.status,headers});
    }
    const data=await r.text(); return new Response(data,{status:r.status,headers:{'content-type':'application/json','cache-control':'no-store'}});
  } catch {return NextResponse.json({error:'Không kết nối được backend DeepTutor.'},{status:503});}
}
export const GET=proxy; export const POST=proxy; export const DELETE=proxy;
