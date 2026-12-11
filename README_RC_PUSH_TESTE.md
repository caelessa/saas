RC PUSH EXPERIMENTAL — primeira notificação de teste
Base: saas-main (16).zip. Copie os arquivos mantendo os caminhos.
1. Faça backup e implante primeiro em homologação. Instale requirements.
2. Execute python scripts/generate_vapid.py localmente (uma única vez). Configure VAPID_PRIVATE_KEY, VAPID_PUBLIC_KEY e VAPID_SUBJECT=mailto:seu-email-real no Render. Não publique a chave privada.
3. O seed cria ff_push_device; não é necessário SQL manual se o usuário do banco puder criar tabelas.
4. Abra portal motorista ou proprietário, no iPhone iOS 16.4+ instale via Safari na tela inicial. Ative e envie teste. Aguarde 60 segundos entre testes. Desative antes de trocar de conta.
5. Confirme recebimento com app fechado. Teste isolamento entre contas e locadoras. Aceite pelo provedor não comprova entrega.
Apenas teste manual implementado; não há scheduler, alertas automáticos, histórico completo ou central administrativa. Não alteramos repasses nem ROI. Minuta Locadrivers não é mais instalada automaticamente; modelos existentes e instalação manual permanecem. PWA assets estavam ausentes do ZIP e foram recriados.
