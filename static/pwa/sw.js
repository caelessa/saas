const destination = value => {
  try { const u=new URL(value,self.location.origin); if(u.origin===self.location.origin && !u.search && !u.hash && (/^\/portal-motorista\/push-painel(?:\/\d+)?$/.test(u.pathname)||['/portal-motorista','/portal-proprietario'].includes(u.pathname))) return u.href; } catch(e) {}
  return new URL('/portal-motorista',self.location.origin).href;
};
self.addEventListener('install',e=>e.waitUntil(self.skipWaiting()));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('push',e=>{let d={};try{d=e.data.json()||{}}catch{};e.waitUntil(self.registration.showNotification('Frota Fácil',{body:d.body||'Você tem uma notificação.',icon:'/static/pwa/motorista-192.png',data:{url:destination(d.url)}}));});
self.addEventListener('notificationclick',e=>{e.notification.close();const url=destination(e.notification.data?.url);e.waitUntil((async()=>{const path=new URL(url).pathname;const role=path.startsWith('/portal-proprietario')?'/portal-proprietario':'/portal-motorista';const windows=await self.clients.matchAll({type:'window',includeUncontrolled:true});for(const c of windows){if(new URL(c.url).origin!==self.location.origin||!new URL(c.url).pathname.startsWith(role))continue;try{const moved=await c.navigate(url);if(moved){await moved.focus();return;}}catch{} }await self.clients.openWindow(url);})());});
