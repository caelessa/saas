// RC 2.2: navigation and fresh portal data, without logging out.
(() => {
  const role=location.pathname.startsWith('/portal-proprietario')?'/portal-proprietario':'/portal-motorista';
  let navigating=false, hidden=document.hidden;
  function go(value){
    try {
      const u=new URL(value,location.origin);
      if(u.origin!==location.origin || u.search || u.hash) return;
      if(u.pathname!==role && !(role==='/portal-motorista' && /^\/portal-motorista\/push-painel\/\d+$/.test(u.pathname))) return;
      navigating=true; location.assign(u.href);
    } catch (_) {}
  }
  if('serviceWorker' in navigator){
    navigator.serviceWorker.addEventListener('message',e=>{if(e.data?.type==='FF_PUSH_NAVIGATE')go(e.data.url);});
    navigator.serviceWorker.getRegistration('/').then(r=>r?.update()).catch(()=>{});
  }
  function refresh(){if(!navigating && location.pathname===role){navigating=true;location.reload();}}
  document.addEventListener('visibilitychange',()=>{if(document.hidden){hidden=true;}else if(hidden){hidden=false;refresh();}});
  window.addEventListener('pageshow',e=>{if(e.persisted)refresh();});
})();
