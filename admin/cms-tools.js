/* MaLab v1.2: shared, testable helpers; no credentials or write API calls. */
(function(root){
'use strict';
const normDOI=v=>String(v||'').trim().replace(/^https?:\/\/(?:dx\.)?doi\.org\/|^doi:\s*/i,'').toLowerCase();
const validDOI=v=>/^10\.\d{4,9}\/[^\s<>"{}]+$/.test(normDOI(v));
const normName=v=>String(v||'').normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
const normEmail=v=>String(v||'').trim().toLowerCase();
const blank=v=>v===null||v===undefined||String(v).trim()==='';
const student=d=>['phd','master'].includes(d.role);
function yearMode(key,d){if(key==='join_year')return student(d)?'required':'optional';if(key==='graduation_year')return d.status==='graduated'?'required':d.status==='departed'?'optional':'disabled';return d.status==='active'&&student(d)?'optional':'disabled';}
function yearError(key,d){const value=d[key],mode=yearMode(key,d);if(mode==='disabled')return blank(value)?'':'当前身份或状态不适用此年份，请清空。';if(blank(value))return mode==='required'?'此年份必填。':'';if(!/^\d{4}$/.test(String(value))||+value<1900||+value>2100)return '请输入 1900–2100 之间的四位年份。';if(key!=='join_year'&&!blank(d.join_year)&&+value<+d.join_year)return '毕业年份不能早于入组年份。';return '';}
function memberMatches(d,records){return (records||[]).filter(r=>String(r.id).toLowerCase()!==String(d.id||'').toLowerCase()&&(['name','name_zh'].some(k=>normName(d[k])&&normName(d[k])===normName(r[k]))||(normEmail(d.email)&&normEmail(d.email)===normEmail(r.email))));}
function doiMatches(d,records){return (records||[]).filter(r=>String(r.id).toLowerCase()!==String(d.id||'').toLowerCase()&&normDOI(d.doi)&&normDOI(d.doi)===normDOI(r.doi));}
function metadata(m,clean){const year=(m['published-print']||m.published||m['published-online']||{})['date-parts']?.[0]?.[0];return {doi:normDOI(m.DOI),title:clean(m.title?.[0]),authors:(m.author||[]).map(a=>[a.given,a.family].filter(Boolean).join(' ')||a.name).filter(Boolean).join('; '),journal:clean(m['container-title']?.[0]),year:Number.isInteger(year)?year:'',volume:String(m.volume||''),issue:String(m.issue||''),pages:String(m.page||m['article-number']||'')};}
async function lookupDOI(value){const doi=normDOI(value);if(!validDOI(doi))throw Error('DOI 格式不正确');const r=await fetch('https://api.crossref.org/works/'+encodeURIComponent(doi),{signal:AbortSignal.timeout(15000)});if(!r.ok)throw Error('Crossref HTTP '+r.status);const m=(await r.json()).message;if(!m||!m.DOI)throw Error('未返回文献信息');return metadata(m,s=>new DOMParser().parseFromString(String(s||''),'text/html').body.textContent.trim());}
function newPublicationURL(fields){const q=new URLSearchParams();for(const [k,v] of Object.entries(fields))if(!blank(v))q.set(k,String(v));return './#/collections/publications/new?'+q.toString();}
function photoName(uuid,ext){if(!/^[a-z0-9-]+$/i.test(uuid)||!['jpg','png','webp'].includes(ext))throw Error('Invalid photo filename');return 'portrait-'+uuid+'.'+ext;}
const api={normDOI,validDOI,normName,normEmail,blank,student,yearMode,yearError,memberMatches,doiMatches,metadata,lookupDOI,newPublicationURL,photoName};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.MaLabTools=api;
})(typeof window!=='undefined'?window:globalThis);
