// Cloudflare Worker: GitHub OAuth bridge for Decap CMS, no persistent token storage.
const COOKIE='__Host-malab-oauth';
const noStore={'Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff'};
const text=(s,status=400,headers={})=>new Response(s,{status,headers:{...noStore,'Content-Type':'text/plain; charset=utf-8',...headers}});
const setCookie=(v,age)=>`${COOKIE}=${v}; Path=/; Max-Age=${age}; Secure; HttpOnly; SameSite=Lax`;
const random=()=>Array.from(crypto.getRandomValues(new Uint8Array(32)),b=>b.toString(16).padStart(2,'0')).join('');
const js=v=>JSON.stringify(v).replace(/</g,'\\u003c').replace(/>/g,'\\u003e').replace(/&/g,'\\u0026');
function popup(origin,success,payload){
 const nonce=random();const msg=`authorization:github:${success?'success':'error'}:${JSON.stringify(payload)}`;
 const body=`<!doctype html><meta charset="utf-8"><title>MaLab authentication</title><p>${success?'Authentication complete. Return to the editor.':'Authentication failed. Close this window and try again.'}</p><script nonce="${nonce}">const target=${js(origin)}, message=${js(msg)}; const parent=window.opener; if(parent){let done=false; const receive=e=>{if(!done && e.source===parent && e.origin===target && e.data==='authorizing:github'){done=true;parent.postMessage(message,target);window.removeEventListener('message',receive);}};window.addEventListener('message',receive);parent.postMessage('authorizing:github',target);}</script>`;
 return new Response(body,{headers:{...noStore,'Content-Type':'text/html; charset=utf-8','Content-Security-Policy':`default-src 'none'; script-src 'nonce-${nonce}'; base-uri 'none'; frame-ancestors 'none'`,'Set-Cookie':setCookie('',0)}});
}
export default {async fetch(request,env){
 const u=new URL(request.url);let origin;
 try{origin=new URL(env.SITE_ORIGIN).origin;if(!origin.startsWith('https://')||env.SITE_ORIGIN!==origin||!/^[-\w.]+\/[-\w.]+$/.test(env.REPO||'')||!env.GITHUB_CLIENT_ID||!env.GITHUB_CLIENT_SECRET)throw Error();}catch{return text('OAuth configuration incomplete',503)}
 if(request.method!=='GET')return text('Method not allowed',405);
 const redirect=u.origin+'/callback';
 if(u.pathname==='/auth'){
  if(u.searchParams.get('provider') && u.searchParams.get('provider')!=='github')return text('Unsupported provider');
  const state=random(), auth=new URL('https://github.com/login/oauth/authorize');
  auth.search=new URLSearchParams({client_id:env.GITHUB_CLIENT_ID,redirect_uri:redirect,scope:'public_repo',state}).toString();
  return new Response(null,{status:302,headers:{...noStore,Location:auth.href,'Set-Cookie':setCookie(state,600)}});
 }
 if(u.pathname!=='/callback')return text('Not found',404);
 const state=u.searchParams.get('state'), expected=(request.headers.get('Cookie')||'').split(';').map(x=>x.trim()).find(x=>x.startsWith(COOKIE+'='))?.slice(COOKIE.length+1);
 if(!state||!expected||!/^[a-f0-9]{64}$/.test(state)||state!==expected)return popup(origin,false,{message:'Invalid OAuth state'});
 const code=u.searchParams.get('code');if(!code)return popup(origin,false,{message:'Authorization was declined'});
 try{
  const res=await fetch('https://github.com/login/oauth/access_token',{method:'POST',headers:{Accept:'application/json','Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({client_id:env.GITHUB_CLIENT_ID,client_secret:env.GITHUB_CLIENT_SECRET,code,redirect_uri:redirect})});
  const token=(await res.json()).access_token;if(!res.ok||!token)return popup(origin,false,{message:'GitHub token exchange failed'});
  const repo=await fetch('https://api.github.com/repos/'+env.REPO,{headers:{Authorization:'Bearer '+token,Accept:'application/vnd.github+json','User-Agent':'MaLab-CMS-OAuth','X-GitHub-Api-Version':'2022-11-28'}});
  const info=await repo.json();if(!repo.ok||!info.permissions?.push||info.private)return popup(origin,false,{message:'Public repository write permission required'});
  return popup(origin,true,{token,provider:'github'});
 }catch{return popup(origin,false,{message:'OAuth request failed'})}
}};
