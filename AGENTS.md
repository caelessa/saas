# Frota Fácil — orientações para agentes de código
Leia docs/RC_2_6B_STATUS.md, docs/Manual_Tecnico_Frota_Facil.md e docs/Inventario_Codigo_Frota_Facil.md antes de alterar código. Documentos históricos podem divergir do app.py; confirme no código e registre divergências.
Flask/SQLAlchemy, Render, Neon PostgreSQL, armazenamento R2. Preserve tenant_id em consultas e autorizações, inclusive URLs diretas e tarefas sem sessão. Não exponha credenciais, dados pessoais ou uploads em patches. Não executar migrações destrutivas. Preserve snapshots financeiros e deduplicação de cobranças; previsão não é recebimento. Teste em ambiente separado com dois tenants. Atualize documentação, checklist e changelog em cada etapa; distinga testes estáticos, unitários e homologação real. Não substituir arquivos de produção sem conferir a versão base. Não enviar mensagens reais em testes automatizados.

- Consultar docs/RC_2_6B_STATUS.md antes de alterar repasses ou manutenção. Classificação não equivale a reembolso efetivo; preservar snapshots fechados.


## RC 2.6B.2 — visualizador dos portais
- CRLV do motorista, comprovantes de manutenção e repasse do proprietário: diálogo local com Voltar, Fechar e Baixar, mantendo página e filtros. URLs existentes e autorização por tenant/proprietário/motorista preservadas. Repasse aceita visualizar=1 somente após autorização, com MIME permitido; download original permanece.
- Iframe sandbox; PDF nativo no iOS pode mostrar apenas primeira página ou não carregar; download disponível. Não inclui impressão do histórico, contratos ou fotos sem links de visualização nos portais atuais.
- Testes estáticos: compilação Python, parsing Jinja e sintaxe JS. Homologação real pendente: iPhone PWA, Android, desktop, PDF multipágina, imagem, download, retorno com filtros e acesso cruzado negado.
- Usuário homologou previsão assinada/ativa, término e classificação financeira. Desconto de adiantamentos, WhatsApp central, automações, suporte e custos continuam pendentes.

### RC 2.6B.3 — piloto WhatsApp central
Ver docs/RC_2_6B_3_WHATSAPP.md para configuração, limitações e testes. RC 2.6B.2 validada no iPhone nos dois portais.


## RC 2.6B.3.1 — candidata
Ver docs/RC_2_6B_3_1_WHATSAPP.md. Correção de locadora sem integração individual, modos administrativos e consulta Meta. Homologação real pendente.

### RC 2.6B.3.2 — WhatsApp
Consulte docs/RC_2_6B_3_2_WHATSAPP.md e services/whatsapp_catalog.py. Preserve o modo efetivo, o vínculo do destinatário e a auditoria no reenvio. Não reaproveite modelos de agendamento para alertas. Use Meta simulada, banco temporário e FF_TEST_LOCAL_PG=1 com pgserver para concorrência.
