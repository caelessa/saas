# Changelog

## 0.9.2A — Contratos: numeração, status e auditoria
- Número único no padrão `CTR-AAAA-000001`.
- Status: Rascunho, Gerado, Assinado e Cancelado.
- Registro do usuário e data de criação.
- Histórico de eventos por contrato.
- Serviço `services/contract_service.py`.
- Migração automática e numeração de contratos antigos.
- Telas de lista e detalhes atualizadas.


RC PUSH EXPERIMENTAL — primeira notificação de teste
Base: saas-main (16).zip. Copie os arquivos mantendo os caminhos.
1. Faça backup e implante primeiro em homologação. Instale requirements.
2. Execute python scripts/generate_vapid.py localmente (uma única vez). Configure VAPID_PRIVATE_KEY, VAPID_PUBLIC_KEY e VAPID_SUBJECT=mailto:seu-email-real no Render. Não publique a chave privada.
3. O seed cria ff_push_device; não é necessário SQL manual se o usuário do banco puder criar tabelas.
4. Abra portal motorista ou proprietário, no iPhone iOS 16.4+ instale via Safari na tela inicial. Ative e envie teste. Aguarde 60 segundos entre testes. Desative antes de trocar de conta.
5. Confirme recebimento com app fechado. Teste isolamento entre contas e locadoras. Aceite pelo provedor não comprova entrega.
Apenas teste manual implementado; não há scheduler, alertas automáticos, histórico completo ou central administrativa. Não alteramos repasses nem ROI. Minuta Locadrivers não é mais instalada automaticamente; modelos existentes e instalação manual permanecem. PWA assets estavam ausentes do ZIP e foram recriados.


Hotfix — 11/12/2026: corrigida a conversão dos IDs de motorista, veículo e modelo de contrato nos formulários, incluindo seleção manual de motorista para KM e veículo para vistoria. Sem mudança no fluxo de uso, banco ou push.


RC Estabilidade — 11/12/2026
Registro de manutenção: selecione um veículo válido da locadora. Cadastro e edição de veículos: proprietário opcional, mas quando informado deve pertencer à mesma locadora. IDs são convertidos para inteiro antes das consultas. Não altera push, contratos ou repasses.
