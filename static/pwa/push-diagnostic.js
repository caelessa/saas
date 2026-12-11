/* RC 2.3: local, bounded diagnostics; no tokens or subscription data. */
(() => {
 const panel=document.querySelector('[data-ff-push]'); if(!panel || !navigator.serviceWorker) return;
 const details=document.createElement('details'); const summary=document.createElement('summary'); summary.textContent='Diagnóstico push RC 2.3'; details.append(summary);
 const pre=document.createElement('pre'); pre.style.cssText='white-space:pre-wrap;overflow-wrap:anywhere;font-size:12px'; details.append(pre); panel.append(details);
 const cache='ff-push-diagnostic-23';
 async function read(){try {const c=await caches.open(cache); const keys=await c.keys(); const rows=await Promise.all(keys.map(async k=>(await c.match(k)).json())); rows.sort((a,b)=>a.time.localeCompare(b.time)); const reg=await navigator.serviceWorker.getRegistration('/'); pre.textContent='Worker: '+(reg?.active?.scriptURL||'ausente')+'\nControlador: '+(navigator.serviceWorker.controller?'sim':'não')+'\n'+rows.slice(-25).map(x=>x.time.slice(11,23)+' '+x.event+' '+x.detail).join('\n');}catch(e){pre.textContent='Diagnóstico indisponível: '+e.name;}}
 const button=document.createElement('button'); button.type='button'; button.textContent='Atualizar diagnóstico'; button.addEventListener('click',read); details.append(button);
 details.addEventListener('toggle',()=>{if(details.open)read()}); document.addEventListener('visibilitychange',()=>{if(!document.hidden)read()}); read();
})();
