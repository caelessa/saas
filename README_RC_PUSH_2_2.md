# RC Push 2.2
Base: saas-main (20) + RC Push 2.1. Aplicar após 2.1.
- Service worker: foco, mensagem de navegação e tentativa de navegação direta, com fallback de abertura.
- Portal: recarrega ao retornar de segundo plano ou cache de navegação; aceita somente destinos locais autorizados.
- Resolver agora usa a mesma rota autenticada da notificação de quilometragem. WhatsApp permanece com link original.
- Sem alteração de banco ou VAPID.
Após deploy, abrir portal online, aguardar atualização do service worker, fechar e reabrir. Testar com nova notificação administrativa (não reutilizar notificação antiga). Se falhar, verificar logs e atualização do worker. Testes de sintaxe executados; iOS/Render não homologados.
