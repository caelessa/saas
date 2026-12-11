const destination = value => {
  try { const u=new URL(value,self.location.origin); if(u.origin===self.location.origin && !u.search && !u.hash && (/^\/portal-motorista\/push-painel(?:\/\d+)?$/.test(u.pathname)||['/portal-motorista','/portal-proprietario'].includes(u.pathname))) return u.href; } catch(e) {}
  return new URL('/portal-motorista',self.location.origin).href;
};
self.addEventListener('install',e=>e.waitUntil(self.skipWaiting()));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('push',e=>{let d={};try{d=e.data.json()||{}}catch{};e.waitUntil(self.registration.showNotification('Frota Fácil',{body:d.body||'Você tem uma notificação.',icon:'/static/pwa/motorista-192.png',data:{url:destination(d.url)}}));});
// RC 2.2: focus existing app first; message provides an independent navigation path.
self.addEventListener('notificationclick', event => {
  const url = destination(event.notification.data?.url);
  event.notification.close();
  event.waitUntil((async () => {
    const role = new URL(url).pathname.startsWith('/portal-proprietario') ? '/portal-proprietario' : '/portal-motorista';
    const windows = await self.clients.matchAll({type:'window', includeUncontrolled:true});
    const client = windows.find(c => {const u=new URL(c.url); return u.origin===self.location.origin && (u.pathname===role || u.pathname.startsWith(role+'/'));});
    if (client) {
      try { await client.focus(); } catch (_) {}
      // The page listener also handles Safari implementations where navigate fails.
      try { client.postMessage({type:'FF_PUSH_NAVIGATE',url}); } catch (_) {}
      try { const moved=await client.navigate(url); if(moved){await moved.focus();return;} } catch (_) {}
    }
    try { await self.clients.openWindow(url); } catch (_) {}
  })());
});
