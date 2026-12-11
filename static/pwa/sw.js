// RC 2.3: local diagnostic trace, bounded and without credentials.
async function trace(event,detail='') {
 try { const c=await caches.open('ff-push-diagnostic-23'); const time=new Date().toISOString(); const key=new URL('/__ff_diag/'+Date.now()+'-'+Math.random().toString(36).slice(2),self.location.origin); await c.put(key.href,new Response(JSON.stringify({time,event,detail}),{headers:{'Content-Type':'application/json'}})); const keys=await c.keys(); await Promise.all(keys.slice(0,Math.max(0,keys.length-40)).map(k=>c.delete(k))); } catch(_) {}
}
const destination = value => {
  try { const u=new URL(value,self.location.origin); if(u.origin===self.location.origin && !u.search && !u.hash && (/^\/portal-motorista\/push-painel(?:\/\d+)?$/.test(u.pathname)||['/portal-motorista','/portal-proprietario'].includes(u.pathname))) return u.href; } catch(e) {}
  return new URL('/portal-motorista',self.location.origin).href;
};
self.addEventListener('install',e=>e.waitUntil(self.skipWaiting()));
self.addEventListener('activate',e=>e.waitUntil(Promise.all([self.clients.claim(),trace("activate","RC 2.3")])));
self.addEventListener('push',e=>{let d={};try{d=e.data.json()||{}}catch{};e.waitUntil(Promise.all([trace('push',new URL(destination(d.url)).pathname),self.registration.showNotification('Frota Fácil',{body:d.body||'Você tem uma notificação.',icon:'/static/pwa/motorista-192.png',data:{url:destination(d.url)}})]));});
// RC 2.2: focus existing app first; message provides an independent navigation path.
self.addEventListener('notificationclick', event => {
  const url = destination(event.notification.data?.url);
  event.notification.close();
  event.waitUntil((async () => {
    const logs=[trace('notificationclick',new URL(url).pathname)];
    try {
    const role = new URL(url).pathname.startsWith('/portal-proprietario') ? '/portal-proprietario' : '/portal-motorista';
    const windows = await self.clients.matchAll({type:'window', includeUncontrolled:true});
    const client = windows.find(c => {const u=new URL(c.url); return u.origin===self.location.origin && (u.pathname===role || u.pathname.startsWith(role+'/'));});
    logs.push(trace('windows',String(windows.length)+'; match='+Boolean(client)));
    if (client) {
      try { await client.focus(); logs.push(trace('focus','ok')); } catch (e) { logs.push(trace('focus error',e.name)); }
      // The page listener also handles Safari implementations where navigate fails.
      try { client.postMessage({type:'FF_PUSH_NAVIGATE',url}); logs.push(trace('postMessage','sent')); } catch (e) {logs.push(trace('postMessage error',e.name));}
      try { const moved=await client.navigate(url); logs.push(trace('navigate',moved?'client returned':'null')); if(moved){await moved.focus();return;} } catch (e) {logs.push(trace('navigate error',e.name));}
    }
    try { const opened=await self.clients.openWindow(url); logs.push(trace('openWindow',opened?'client returned':'null')); } catch (e) {logs.push(trace('openWindow error',e.name));}
    } catch(e){logs.push(trace('click error',e.name));} finally {await Promise.all(logs);}
  })());
});
