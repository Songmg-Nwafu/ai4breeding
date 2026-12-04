'use strict';
const current = location.pathname.replace(/index\.html$/, '').replace(/\/$/, '');
const nav = [...document.querySelectorAll('nav a')];
const matches = nav.filter(a => { const p = new URL(a.href).pathname.replace(/\/$/, ''); return p === current || (p && current.startsWith(p+'/')); });
if(matches.length) matches.sort((a,b)=>b.href.length-a.href.length)[0].setAttribute('aria-current','page');
for(const scope of document.querySelectorAll('[data-filter-scope]')){
 const controls=[...scope.querySelectorAll('[data-filter]')], records=[...scope.querySelectorAll('[data-record]')];
 const count=scope.querySelector('[data-count]'), empty=scope.querySelector('[data-empty]');
 function apply(){let n=0; for(const r of records){const ok=controls.every(c=>{const v=c.value.trim().toLowerCase(); if(!v)return true; if(c.dataset.filter==='search') return (r.dataset.search||r.textContent).toLowerCase().includes(v); return (r.getAttribute('data-'+c.dataset.filter)||'').toLowerCase().split('|').includes(v);});r.hidden=!ok;if(ok)n++;}
 for(const g of scope.querySelectorAll('[data-group]'))g.hidden=!g.querySelector('[data-record]:not([hidden])');
 if(count)count.textContent=`${n} ${n===1?'record':'records'}`;if(empty)empty.hidden=n!==0;}
 controls.forEach(c=>c.addEventListener(c.tagName==='SELECT'?'change':'input',apply));scope.querySelector('[data-reset]')?.addEventListener('click',()=>{controls.forEach(c=>c.value='');apply();});apply();
}
for(const b of document.querySelectorAll('[data-copy]')) b.addEventListener('click',async()=>{const t=document.getElementById(b.dataset.copy);try{await navigator.clipboard.writeText(t.textContent);b.textContent='Copied';}catch{b.textContent='Select and copy the citation above';}});
