# Frota Fácil — Manual técnico e de continuidade

**Edição 1.0 | 08/12/2026 | Uso interno e confidencial**

Base auditada: `saas-main (13).zip`, commit `83dc439a8721e8c6612bf20451023c60c0bf4507`. Complemento: `FROTA_FACIL_RC_PWA.zip`. Este manual descreve o código disponível, não certifica a configuração em produção. Nenhuma alteração foi feita no repositório ou banco.

## 1. Resumo de emergência

1. Anote horário, tela, operação, locadora afetada e último deploy. Não repita pagamentos ou operações destrutivas sem conferir o estado persistido.
2. No Render, consulte Events e Logs. Abra `/health`: HTTP 200 indica que o teste SQL respondeu; 503 indica falha no banco. Isso não testa R2 ou WhatsApp.
3. Confira Neon e R2 nos respectivos painéis. Preserve logs e o commit afetado.
4. Se necessário, ative o modo de manutenção pelo administrador Frota Fácil. Ele preserva acesso administrativo, health, webhook WhatsApp e estáticos; não é garantia de interrupção de todos os processos externos.
5. Faça backup antes de alterações. Reproduza com dados fictícios em ambiente isolado. Corrija a menor unidade possível, valide e só então publique.
6. Se houver vazamento, revogue acessos comprometidos, preserve evidências e avalie obrigações LGPD com apoio especializado.

## 2. Arquitetura e inventário

Aplicação monolítica Flask com templates Jinja, SQLAlchemy e Flask-Login. Navegador ou PWA → HTTPS Render → Gunicorn/Flask → PostgreSQL Neon (dados relacionais) e Cloudflare R2 (documentos e fotos). Integrações externas: Meta WhatsApp, Clicksign e OpenAI em funções específicas. O código permite fallback SQLite e armazenamento local para desenvolvimento; não usar como substituto silencioso da produção.

| Componente | Referência |
|---|---|
| Aplicação principal | `app.py` (modelos, rotas, regras, migração, seed) |
| Interface | `templates/`, `static/` |
| OCR | `services/document_reader.py`, `odometer_ocr_service.py`, `crlv_batch.py` |
| Arquivos | `services/storage_service.py` |
| Contratos | `contract_service.py`, `contract_state_service.py`, `signature_service.py`, `signature_provider_service.py`, `pdf_service.py` |
| Comunicação | `communication_service.py`, `maintenance_notification_service.py` |
| Alertas e estados | `alert_service.py`, `vehicle_state_service.py` |
| Jobs | `process_scheduled_messages.py`, rotas em `app.py` |
| Deploy | `Dockerfile`, `render.yaml`, `requirements.txt`, `runtime.txt` |
| Documentação anterior | `README*`, `CHANGELOG*`, `CHECKLIST*`, `Base_Conhecimento_IA_Frota_Facil.txt` |

Arquivos HTML e variantes de app na raiz podem ser históricos; o entrypoint do Docker é `app:app` e o Flask usa `templates/` por padrão. Não substituir `app.py` por variantes sem comparar.

Docker: Python 3.11 slim, Tesseract com português, Ghostscript, libglib e libgl. Gunicorn 1 worker, 2 threads, timeout 90 s, porta `${PORT:-10000}`. Dependências exatas em `requirements.txt`, incluindo Flask 3.0.3, SQLAlchemy via Flask-SQLAlchemy 3.1.1, pypdf 4.2.0, PyMuPDF, Pillow, boto3 e psycopg. O plano efetivo do Render e limites de Neon/R2 devem ser conferidos nos painéis.

## 3. Configuração e segredos

Registrar em cofre de senhas, fora do GitHub: acessos administrativos, MFA e códigos de recuperação, responsáveis, conta/projeto/bucket, método de recuperação e cobrança dos serviços. Não registrar valores de tokens neste manual.

| Variáveis | Finalidade |
|---|---|
| `DATABASE_URL`, `SECRET_KEY` | Banco e assinatura de sessão/tokens |
| `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_NAME`, `R2_ENDPOINT_URL` (opcional) | Armazenamento S3 compatível |
| `META_APP_ID`, `META_APP_SECRET`, `META_WHATSAPP_CONFIG_ID`, `META_GRAPH_VERSION` | Embedded Signup e Meta |
| `AUTOMATION_JOB_TOKEN` | Autorização do job HTTP |
| `FROTA_FACIL_ADMIN_EMAIL`, `FROTA_FACIL_ADMIN_PASSWORD`, `FROTA_FACIL_ADMIN_NAME` | Criação inicial do administrador global |
| `OPENAI_API_KEY`, `FROTA_FACIL_HELP_MODEL`, `FROTA_FACIL_VISION_MODEL` | Assistente e análise de imagens |
| `FROTA_FACIL_VERSION`, `RENDER_GIT_COMMIT` | Identificação da versão |
| `FROTA_FACIL_CADASTRO_PUBLICO` | Use `1` para permitir novos cadastros públicos. O cadastro fica pausado por padrão. |

A ausência de DATABASE_URL ativa SQLite; a ausência de configuração completa de R2 ativa disco local temporário. SECRET_KEY tem fallback de desenvolvimento inseguro: exigir valor forte em produção. A inicialização de banco vazio cria locadora e usuário de demonstração com credenciais previsíveis: remover ou proteger antes de expor ambiente. Variáveis de administrador não são mecanismo automático de troca de senha de conta existente.

## 4. Banco, autenticação e isolamento

A inicialização `seed()` executa `db.create_all()`, `migrate_schema()` e ajustes de dados/modelos. Importar `app.py` pode modificar o banco configurado. Nunca importar apontando para produção durante teste local. Migrações devem ser avaliadas antes de deploy; rollback do código não desfaz mudanças de esquema/dados.

`tid()` usa `current_user.tenant_id`. Toda consulta de locadora, inclusive documentos, deve validar tenant e entidade. Portais usam sessões e acessos próprios (`InvestorAccess`, `DriverAccess`); proprietário só pode ver veículos autorizados. Administração global (`FrotaAdmin`) é separada. Testar acesso cruzado com duas locadoras e dois proprietários. Verificar CSRF, autorização de POST, expiração/revogação de tokens, limites de upload e proteção de logs; este manual não certifica esses controles.

As sessões das locadoras usam um identificador derivado do hash de senha atual. O primeiro deploy encerra as sessões criadas no formato anterior. Em Configurações, a troca da própria senha mantém a sessão usada para fazê-la e encerra as demais. Para desativar uma conta individual, confirme o ID do usuário e o ID da locadora no banco correto e defina o campo de hash `public."user".senha` como `NULL` apenas nessa linha. Preserve o cadastro e seus vínculos. Confirme o acesso administrativo legítimo antes da alteração.

### Mapa de entidades

| Modelos | Relação funcional |
|---|---|
| Tenant, User | Locadora e usuários administrativos |
| Driver, DriverAccess | Motorista e acesso ao portal |
| Investor, InvestorAccess, InvestorVehicleRule | Proprietário, acesso e percentuais por veículo/vigência |
| Vehicle, VehicleInvestment, VehicleInvestmentHistory | Veículo, capital investido e histórico |
| Odometer, MileageRequest | Leituras e solicitações de KM |
| ContractTemplate, Contract, Signature, ContractEvent, VehicleEvent | Contratos, assinatura e eventos |
| BillingAudit | Cobrança, competência, valor, baixa e comprovante |
| Document, Maintenance | Documentos e manutenção |
| Inspection, InspectionAttempt | Vistorias e tentativas |
| Integration, MessageQueue, MessageEvent | Integrações, fila e eventos |
| Alert, SystemSetting, FrotaAdmin, SupportTicket | Alertas, configuração global, administração e suporte |

O apêndice `Inventario_Codigo_Frota_Facil.md` contém colunas e rotas extraídas estaticamente do snapshot. Não é uma inspeção do esquema efetivo do Neon.

## 5. Regras de negócio e pontos de entrada

- Motoristas `/motoristas`, veículos `/veiculos`, investidores `/investidores`. Importação e edição devem preservar isolamento e validação de identificadores. Portal motorista: `/portal-motorista`; administração de acessos `/motoristas/portal-acessos`.
- O CPF do motorista é opcional. O cadastro manual e a confirmação da CNH usam a mesma validação de formato, dígitos verificadores e duplicidade por locadora. Na edição, um CPF legado pode ser mantido ao alterar outros campos. Alterar o CPF exige validação do novo valor. Os cadastros existentes e seus vínculos são preservados.
- Contratos `/contratos`: modelos, geração de PDF, assinatura, mudanças de estado e eventos. Não alterar estado diretamente por SQL sem compreender efeitos em veículo, cobrança e automações.
- KM: `/veiculos/<id>/km`, `/veiculos/<id>/solicitar-km`, `/km/<token>`. Cobrança semanal usa `calcular_cobranca_semanal` e leituras vinculadas ao veículo/contrato. Testar limite, excedente, ausência de leitura e troca de contrato.
- Cobranças `/cobrancas`: `BillingAudit` guarda `billing_date`, `base_amount`, `excess_amount`, `total_amount`, `payment_status`, `paid_at`, `paid_by_id`, método e comprovante. `marcar_cobranca_paga` confirma cobranças já registradas de contratos assinados, ativos ou encerrados, inclusive registros legados finalizados. Registra a baixa na cobrança existente, preserva o comprovante e cancela lembretes da competência. Criar cobrança manual continua exigindo um contrato vigente. `reabrir_cobranca` exige cuidado com efeitos financeiros. Não confundir status de envio WhatsApp com status de pagamento.
- Vistorias `/vistorias` e `/vistoria/<token>`: upload, tentativas, painel, fotos, aprovação/rejeição. Testar câmera e permissões em aparelhos reais; arquivos ficam no storage configurado.
- Manutenções `/manutencoes`, conclusão, comprovantes e histórico; preservar custo e vínculo documental.
- Proprietário `/portal-proprietario`: `resumo_portal_proprietario` calcula previsão por contrato e participação vigente, realizado com auditorias PAGO e custos de manutenção. Filtra estruturalmente `BillingAudit → Contract → Vehicle`; deduplica por contrato/data priorizando PAGO e registro mais recente. O realizado atual é filtrado por `billing_date`, não `paid_at`. A participação padrão no portal sem regra é 100%; outras funções financeiras usam defaults diferentes: não generalizar. ROI e histórico de investimento devem ser conferidos com exemplos reais. O cartão Veículos alugados conta os veículos exibidos com status atual Alugado e acompanha os filtros de veículo e placa.

### Financeiro da locadora

Finanças (`/financeiro-locadora`) usa `BillingAudit.paid_at` para recebimentos de locação e `OwnerSettlementPayment.paid_at` para transferências aos proprietários, conforme já registrados nesses fluxos. Para cada contrato e data de competência, seleciona a auditoria paga de maior ID antes do filtro de data, evitando duplicar baixas. Pagamentos sem data não entram no caixa. Os custos de manutenção concluída atribuída à locadora usam a data do serviço e aparecem em separado, pois a manutenção não registra data bancária do pagamento. O saldo apresentado é recebimentos de locação menos repasses pagos, antes das demais despesas. A análise por competência permanece disponível pelo link na tela.

O quadro Valores a receber considera cobranças registradas de contratos assinados, ativos ou encerrados. A posição atual cobre todas as datas. Cobranças semanais agrupam por contrato e semana. As demais usam contrato e data da auditoria. Uma baixa paga prevalece sobre comprovantes e pendências da mesma competência. A classificação usa o vencimento semanal do contrato aplicado à semana da auditoria. Cobranças com comprovante seguem em aberto até a baixa. O valor a receber permanece separado do caixa e da previsão contratual.

### Repasses semanais — planejado, não implementado nesta base

Bruno repassa somente valores recebidos. A futura RC deverá selecionar `paid_at` (horário local São Paulo), registrar apuração separada da transferência ao proprietário, detalhar por veículo e congelar valores confirmados. A baixa atual não tem campo de valor parcial recebido; não presumir que total da cobrança equivale a recebimento parcial. Caução não será automatizada até definir regra operacional. Definir tratamento de manutenção, mudança de proprietário, estorno, duplicidade semanal e regra ausente antes de liberar. Pagamento parcial ao proprietário é diferente de recebimento parcial do motorista.

### CRLV em lote

`/veiculos/crlv-lote` e `/veiculos/crlv-lote/confirmar`; `services/crlv_batch.py`. Prévia de até 10 PDFs de 5 MB cada, extração de placa/RENAVAM/exercício, correspondência única no tenant, rejeição de documento igual/anterior ou hash duplicado, confirmação e substituição com histórico. Não ignorar bloqueios de identificação. Testar documento anterior, veículo vendido/inativo, arquivo inválido, duplicidade, confirmação repetida e acesso no portal motorista. Calendário de licenciamento e alertas de 30/7 dias são planejados, não presumir implementados.

## 6. PWA — diagnóstico e instalação

Portais têm links para manifestos, ícones e JS em `static/pwa/`; `templates/pwa_install.html` é incluído diretamente. `pwa_portal_headers` aplica `private, no-store` aos portais e permite escopo raiz para `sw.js`.

**Achado crítico do snapshot:** `static/pwa/` contém somente `.gitkeep`. A RC PWA anterior contém `install.js`, `sw.js`, `motorista.webmanifest`, `proprietario.webmanifest` e quatro PNGs (192/512 para cada portal). Conferir presença no GitHub e resposta HTTP 200 dos oito arquivos antes de instalar. Se faltarem, restaurar os arquivos da RC PWA em `static/pwa/`, não em `templates/pwa/`. O template correto já existe em `templates/pwa_install.html` neste snapshot. Não foi verificado o deploy ao vivo.

No iPhone: Safari → Compartilhar → Adicionar à Tela de Início → abrir pelo ícone. Android: Chrome → Instalar aplicativo, quando disponível. Validar ícone, manifesto, escopo, sessão, logout, navegação e isolamento. Instalação iPhone proprietário foi relatada como funcional; não equivale a validação completa do PWA. Android e motorista pendentes de confirmação. Notificações push e operação offline não foram entregues nesta RC.

## 7. Automações e integrações

`/automacoes/processar-mensagens` é POST autenticado por locadora; `/jobs/processar-mensagens` usa token e processa KM, cobranças, vistorias, alertas e mensagens para todos os tenants. Preferir header `X-Automation-Token` a query string para evitar exposição em URLs/logs. `process_scheduled_messages.py` chama somente processamento de mensagens agendadas; não é equivalente ao job HTTP completo. Cron foi relatado desativado; verificar painel Render antes de reativar. Testar janela, frequência, idempotência, lembretes e interrupção após pagamento. Não disparar mensagens reais em staging.

Alertas operacionais automáticos, incluindo troca de óleo, seguem a janela configurada em Configurações → Automações → Alertas operacionais. Até definir um horário próprio, o sistema usa a janela geral já cadastrada ou 08h–20h se faltar configuração válida. O início é inclusivo e o fim é exclusivo, no fuso da locadora. Um alerta fora da janela fica aberto para o próximo processamento em horário permitido. O botão manual de envio individual continua disponível.

WhatsApp: `/integracoes`, `/webhooks/whatsapp`, `MessageQueue`, `MessageEvent`. Diferenciar modo Web de Business; conferir templates aprovados, credenciais e status de entrega. Clicksign: rotas de envio/status em contratos; verificar ambiente e credenciais antes de testes. OpenAI: assistente e análise de avarias são funções opcionais; revisar privacidade, custos e disponibilidade do modelo configurado.

## 8. Desenvolvimento, deploy e rollback

1. Guardar ZIP/commit estável e criar branch de trabalho. Nunca enviar `.env`, dumps, documentos reais ou tokens ao GitHub.
2. Usar ambiente isolado. Docker: `docker build -t frota-facil-teste .` e `docker run --rm -p 127.0.0.1:10000:10000 -e SECRET_KEY=<segredo-de-teste> frota-facil-teste` (substituir placeholder por valor real de teste). Sem variáveis de produção, usa SQLite e disco local descartáveis. Para testes de migração, usar PostgreSQL de staging com dados anonimizados. Não publicar a porta externamente.
3. Rodar `python -m compileall app.py services` para sintaxe, validar templates e JS, testar fluxos. Compilação não prova funcionamento.
4. Revisar diff, migração, segurança e backups; commit único com todos os arquivos relacionados. Evitar vários deploys parciais. Conferir branch configurada no Render e iniciar deploy.
5. Conferir logs, commit implantado, `/health`, login e fluxo alterado. Se falhar, interromper novas operações e voltar ao commit estável pelo Render/GitHub conforme configuração. Não restaurar banco automaticamente: avaliar compatibilidade e perda de transações posteriores.

## DATA-02 e KM-02
O histórico do proprietário trata a vigência como data civil e eventos STATUS_ALTERADO legados como horário de São Paulo, convertendo-os para o fuso da locadora na apresentação. O cálculo de novas cobranças mantém o valor base se faltarem leituras válidas ou se o zero inicial tiver origem automática. Os lançamentos e mensagens já gerados preservam os seus valores; não há migração.
- A rota de impressão do histórico aceita `formato=pdf` para baixar o relatório gerado no servidor. Ela aplica a mesma autorização por veículo, locadora e proprietário da versão HTML. O arquivo inclui a linha do tempo completa e a hora de geração no fuso da locadora. A tela tem retorno explícito ao histórico.
- A prévia e a nova cobrança também exigem conferência se houver excedente calculado de uma base automática e o último KM via link ainda estiver vinculado à leitura substituída de uma vistoria intermediária. O sistema conserva a vistoria e as leituras e aguarda uma referência válida para o período.

## 9. Backup e recuperação de desastre

Recomendação inicial (não política já configurada): backup diário de banco e objetos, antes de cada RC com migração, retenção diária de 30 dias e mensal de 12 meses conforme LGPD e custo; testar restauração trimestralmente. Meta inicial sugerida RPO 24h e RTO 4h, ainda não medidos.

- Código: GitHub + cópia ZIP independente, identificar SHA e dependências.
- Neon: confirmar retenção e recuperação disponíveis no plano. Exportar dump completo com `pg_dump --format=custom --no-owner --no-acl --file=frota.dump` usando conexão direta e credenciais por mecanismo seguro (`PGHOST`, `PGDATABASE`, `PGUSER`, `PGSSLMODE=require`, cofre/arquivo de senha protegido). Verificar `pg_restore --list frota.dump`. Restaurar primeiro em banco vazio de teste com `pg_restore --no-owner --no-acl --exit-on-error --dbname=<banco_de_teste> frota.dump`; nunca executar contra produção sem plano aprovado.
- R2: copiar todos os objetos e suas chaves para destino independente e protegido, usando cliente S3 autorizado; validar contagem, tamanho e hashes quando disponíveis. Não usar sincronização com exclusão automática. Guardar manifesto de objetos e horário de corte. Coordenar com snapshot do banco para evitar referências órfãs.
- Backup interno: `/administracao/backup/criar` e `/administracao/backup/baixar` geram JSON por tenant (`tenant_backup_payload`). Inclui usuários e integrações; tratar como altamente sensível. Não inclui todos os modelos (por exemplo DriverAccess, Signature, VehicleEvent, InspectionAttempt, configurações globais) nem conteúdo binário dos objetos. Não há restauração integral demonstrada por esse recurso. Não substituir dump completo por JSON.
- Recuperação: isolar ambiente, suspender automações, restaurar banco e objetos compatíveis, configurar segredos, validar integridade e fluxos, comparar contagens e registros financeiros, só então redirecionar tráfego. Documentar perdas e reprocessamentos necessários. Criptografar backups e limitar acessos.

## 10. Incidentes conhecidos

| Sintoma | Diagnóstico / ação |
|---|---|
| `SSL connection has been closed unexpectedly` | Conexão PostgreSQL interrompida. Já existe `pool_pre_ping=True`, `pool_recycle=240`, `pool_timeout=20`. Conferir Neon, logs e health; não duplicar configuração. Retry somente após verificar estado/rollback, especialmente em operações financeiras. |
| CRLV: falha na leitura genérica | Buscar `Falha na prévia CRLV lote` nos logs; pode ser DB/storage, não OCR. |
| CRLV: exercício igual/anterior | Bloqueio esperado se documento vigente igual/mais novo. Não contornar. |
| `TemplateNotFound: pwa_install.html` | Arquivo deve estar diretamente em `templates/`; verificar commit e deploy. |
| PWA sem ícone/instalação | Verificar oito estáticos, manifesto, MIME, escopo, HTTPS e cache; Safari direto não é modo standalone. |
| Arquivo não encontrado | Verificar chave no banco, bucket e credenciais; não apagar registro para esconder erro. |
| Repasse incorreto por placa | Conferir relação estrutural contrato/veículo, duplicidades e competência; não usar placa histórica como chave de vínculo. |

## 11. Checklist de regressão antes de publicar

- [ ] Health, login, logout, recuperação de acesso e modo manutenção.
- [ ] Em Finanças, testar uma cobrança paga em mês diferente do vencimento, duplicidade de auditoria, repasse parcial registrado, manutenção concluída e duas locadoras isoladas.
- [ ] Conferir o Dashboard com frota vazia e preenchida. Verificar os totais por status, os atalhos e o isolamento entre duas locadoras. Conferir a disposição dos cartões no celular.
- [ ] Comparar os recebimentos mensais do Dashboard com Finanças no mesmo intervalo. Cobrir mês sem baixa, virada de ano e valor isolado por locadora. Conferir os seis meses zerados quando não houver baixa em todo o intervalo.
- [ ] Pelo botão Central de Ajuda no cabeçalho, abrir `/ajuda`, expandir um tutorial e conferir os links do manual, assistente e suporte. Testar Como usar em um módulo e fechar com Esc.
- [ ] Com o cadastro público pausado, conferir os links no login e na apresentação. Testar acesso direto e envio a `/criar-conta` e confirmar que nenhuma locadora é criada.
- [ ] Em homologação, trocar a senha de uma locadora e verificar revogação no segundo navegador. Bloquear uma conta de teste e confirmar que outra locadora segue acessível.
- [ ] Dois tenants: tentar acesso cruzado por URL, ID e download; deve ser negado.
- [ ] Motorista, veículo, contrato, assinatura, encerramento/cancelamento.
- [ ] KM e cobrança semanal, excedente, baixa, reabertura, lembretes e duplicidade.
- [ ] CRLV em lote, histórico, acesso autorizado e falha de storage/DB.
- [ ] Vistoria e manutenção com fotos e comprovantes.
- [ ] Portal proprietário: filtros, valores, ROI, histórico e isolamento.
- [ ] PWA iOS/Android, sessão, ícones e navegação; câmera em aparelho real.
- [ ] Automações sem envio indevido; backup e restauração em staging.
- [ ] Conferência de valores financeiros com casos de referência e aprovação humana.

## 12. Handoff para outra IA ou desenvolvedor

Entregar este manual, inventário, ZIP do commit afetado, diff recente e logs anonimizados. Não compartilhar senhas, tokens, CNH, CPF, contratos reais ou dump de produção com IA sem autorização e controles adequados.

Prompt sugerido: “Você está mantendo o Frota Fácil. Use o ZIP e o manual como referência. Identifique a causa do erro com evidência de código e logs. Preserve tenant_id, regras financeiras, histórico e compatibilidade. Não altere produção. Proponha patch mínimo, testes, impacto de migração e rollback. Diferencie fatos, hipóteses e pendências. Não invente resultados de testes.”

Atualizar este manual a cada RC: data, SHA, arquivos alterados, migração, regras, testes realmente executados, limitações, rollback e responsável. Histórico anterior está nos CHANGELOG/README/CHECKLIST do repositório; não assumir que todo item histórico está ativo em produção. Prioridades abertas: conferir estáticos PWA, validar Android/motorista, repasses semanais, licenciamento e ensaio de recuperação.

## Repasses com seleção de veículos

A tela Repasses semanais permite fechar apenas veículos selecionados e elegíveis no período encerrado. Um fechamento posterior do mesmo proprietário/período cria um snapshot complementar, sem regravar o snapshot inicial. `owner_settlement_source` continua reservando cada cobrança para um único fechamento. O histórico exibe a soma dos snapshots. O pagamento pode indicar uma placa do fechamento e fica limitado ao menor entre o valor disponível para essa linha e o saldo total do período. Pagamentos gerais permanecem sem placa.

A inicialização cria `owner_settlement_supplement` e adiciona a coluna opcional `snapshot_row_index` em `owner_settlement_payment`. O índice referencia a linha na ordem fixa dos snapshots. O Financeiro continua somando as transferências efetivamente registradas.

- [ ] Consultar uma data no meio do período. Conferir a data no campo e o intervalo apurado. Alterar o filtro e confirmar que os resultados só voltam após clicar em Consultar.
- [ ] Em homologação, fechar um de dois veículos pagos, confirmar que o outro continua selecionável, fechar o segundo e verificar que os totais históricos e pagamentos anteriores permanecem corretos.
- [ ] Testar uma seleção vazia, um veículo sem baixa, excesso no valor pago, reenvio do mesmo pagamento, comprovante no portal e isolamento entre locadoras.

## RC repasses semanais (experimental)
Ver [RC_REPASSES_SEMANAIS.md](RC_REPASSES_SEMANAIS.md) para arquitetura, limites e homologação.

## RC Repasses Data Viz
Filtros por proprietário, semana e situação, totais filtrados, tabela ordenável, CSV compatível com Excel e snapshot de semana fechada. Ver docs/RC_REPASSES_DATAVIZ.md.


## RC ROI Inteligente — 09/12/2026

ROI Inteligente — Portal do Proprietário
Abra o Simulador de rentabilidade no Portal do Proprietário ou selecione Simular ROI deste veículo na tela de investimento. A aquisição e o valor de mercado cadastrados são fixos na simulação. Complete apenas os valores ausentes. Na visão de frota, informe a soma dos valores que faltam e o simulador acrescenta o que já está cadastrado. O simulador exibe a data de aquisição na visão individual e as referências de entrada, financiamento, saldo devedor e patrimônio líquido. O ROI projetado usa o valor de aquisição e exclui juros e parcelas. A manutenção parte do acumulado no ano. Para veículos alugados com contrato e regra vigentes, a premissa de aluguel semanal usa a parcela do proprietário. Valores diários são multiplicados por 7, quinzenais divididos por 2 e mensais convertidos pela razão de 12 meses para 52 semanas. Nos demais casos, o simulador divide as baixas do ano por 48, quando houver histórico. O aluguel sugerido é editável. Varie as semanas alugadas para projetar 12 meses usando o valor de mercado como referência ao final do período.
O ponto de equilíbrio mostra o menor número inteiro de semanas (0 a 52) em que o resultado econômico supera estritamente o rendimento da aplicação, comparando valores arredondados a centavos. Resultado econômico = repasse semanal após comissão × semanas − despesas anuais fixas − (aquisição − valor final). A aplicação rende aquisição × taxa líquida anual. Ociosidade máxima = 52 − semanas mínimas. Se não houver solução, aparece Inviável em 52 semanas. O cálculo exige aquisição positiva e uma referência de valor de mercado.
A barra de 52 semanas representa a ocupação necessária. O controle deslizante altera as semanas da projeção principal. Os três cenários editáveis começam em 26, 39 e 47 semanas. O comparativo mostra a diferença em reais e pontos percentuais de ROI. Na frota, pressupõe ocupação igual para todos os veículos. Não considera reinvestimento, financiamento ou custos não informados. Não salva dados nem garante rentabilidade.

Repasses semanais — Locadora
Abra Repasses semanais no menu. Selecione a semana (segunda-feira), proprietário e situação e clique Consultar. Os indicadores acompanham os filtros. A tabela mostra placa, recebido, percentual e repasse; expanda Cobranças para conferir competência e baixa. Ordene pelos cabeçalhos disponíveis e use Exportar CSV (Excel) para baixar as linhas filtradas. O cálculo considera cobranças elegíveis recebidas na semana, não cobranças pendentes. Confira antes de Fechar semana; valores fechados são preservados. No Histórico, registre somente transferências efetivamente realizadas, com valor parcial ou integral e comprovante opcional. O registro não executa transferência bancária. O proprietário consulta o histórico no seu portal.

CRLV em lote
Na área de veículos, utilize a função de CRLV em lote quando disponível. Envie os documentos, confira a identificação e confirme somente os registros corretos. Documentos de exercício igual ou anterior ao vigente não devem substituir o atual. Em caso de erro, confira o arquivo e procure suporte.

PWA e acessos
No iPhone, abra o portal no Safari e use Compartilhar > Adicionar à Tela de Início. No Android, abra no Chrome e procure Instalar aplicativo ou Adicionar à tela inicial; a instalação depende do reconhecimento do PWA pelo navegador. A validação Android permanece pendente. Notificações push não fazem parte desta RC. A administração de acessos do motorista possui tela própria; se o menu não oferecer o acesso, consulte o suporte.

Implementação exclusivamente no template do simulador; rota e isolamento existentes preservados. Sem migração SQL. Base consultada pela IA: static/Base_Conhecimento_IA_Frota_Facil.txt e static/Manual_Frota_Facil_Usuario.txt. Homologação no Render pendente.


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

## RC Push 2.0 — 11/12/2026
- Painel push recolhível no topo dos portais; status consultado no servidor por dispositivo e acesso.
- Teste de foto do painel no portal motorista: exige solicitação pendente existente, contrato ativo, sessão válida e mesmo tenant; abre o fluxo /km existente. Não cria solicitações nem envia automaticamente.
- Portal proprietário usa logo Frota Fácil; nome da locadora permanece como identificação. Motorista mantém marca cadastrada com fallback Frota Fácil. Ícones PWA atualizados.
- Manutenções ativas com data aparecem como agendadas, com horário cadastrado e oficina, também em pendências.
- Instalação global da minuta de terceiros desabilitada; contratos e modelos já cadastrados preservados. Novos clientes devem importar minuta própria.
- Sem alterações de regras financeiras, VAPID ou migração de banco.
- Homologar em ambiente de teste: push iOS/Windows/Android, clique com solicitação pendente e sem solicitação, acesso cruzado, status após recarregar, manutenção agendada e concluída, identidade em dois tenants, contratos existentes e financeiro.


RC Push 2.1: Em Veículos, solicite foto do painel por WhatsApp, Push ou Ambos. Push exige contrato ativo e dispositivo inscrito. Ao tocar, abre a solicitação específica após autenticação se necessária. Aguarde a confirmação do envio da foto. Aceitação pelo provedor não garante entrega. Homologação iOS/Android pendente. Consulte README_RC_PUSH_2_1.md.


## RC 2.6B.2 — visualizador dos portais
- CRLV do motorista, comprovantes de manutenção e repasse do proprietário: diálogo local com Voltar, Fechar e Baixar, mantendo página e filtros. URLs existentes e autorização por tenant/proprietário/motorista preservadas. Repasse aceita visualizar=1 somente após autorização, com MIME permitido; download original permanece.
- Iframe sandbox; PDF nativo no iOS pode mostrar apenas primeira página ou não carregar; download disponível. Não inclui impressão do histórico, contratos ou fotos sem links de visualização nos portais atuais.
- Testes estáticos: compilação Python, parsing Jinja e sintaxe JS. Homologação real pendente: iPhone PWA, Android, desktop, PDF multipágina, imagem, download, retorno com filtros e acesso cruzado negado.
- Usuário homologou previsão assinada/ativa, término e classificação financeira. Desconto de adiantamentos, WhatsApp central, automações, suporte e custos continuam pendentes.

### RC 2.6B.3 — piloto WhatsApp central
Ver docs/RC_2_6B_3_WHATSAPP.md para configuração, limitações e testes. RC 2.6B.2 validada no iPhone nos dois portais.


## RC 2.6B.3.1 — candidata
Ver docs/RC_2_6B_3_1_WHATSAPP.md. Correção de locadora sem integração individual, modos administrativos e consulta Meta. Homologação real pendente.

## WhatsApp central na RC 2.6B.3.2
Consulte o [catálogo, configuração e checklist](RC_2_6B_3_2_WHATSAPP.md). Agendamento e lembrete usam motorista, veículo, placa, serviço, data e horário. Óleo usa motorista, veículo, placa, KM atual e previsto sem unidade, seguidos da situação calculada. As prévias em pt_BR não exibiam categoria nem aprovação. Confira ambas na conta Meta. Revise as filas antes de uma reversão.


### Data e conclusão no histórico do proprietário
A data da manutenção é civil. A tela, os filtros e a impressão usam o dia cadastrado. A manutenção concluída exibe seu status e comprovantes no mesmo cartão. A ocorrência de conclusão legada é omitida apenas da linha do tempo do portal quando coincide com uma manutenção concluída da mesma locadora e veículo pelo tipo, data e quilometragem. A auditoria permanece no banco.


## CNPJ da locadora
A rota /configuracoes/locadora valida CNPJ numérico ou alfanumérico com os dígitos verificadores da Receita Federal e grava o formato pontuado. Campo vazio é aceito. Registros legados são preservados até a edição. Ao salvar um cadastro legado com CNPJ inválido, corrija o valor ou deixe o campo vazio.


## Quilometragem inicial no cadastro
O POST de cadastro em /veiculos exige quilometragem atual explícita nos fluxos manual e CRLV-e individual. O valor é inteiro não negativo e zero informado é preservado na leitura Cadastro. Sem migração.

## Identidade PWA dos portais — 25/12/2026
O código atual possui manifestos e PNGs em static/pwa/; a ausência registrada no snapshot de dezembro era histórica. Os dois portais incluem templates/pwa/portal_identity.html indicando o papel. O include centraliza favicon, manifesto versionado, Apple Touch Icon de 180 px e metadados iOS. O manifesto aponta aos PNGs de 192 e 512 px de cada aplicativo. Os ícones antigos continuam disponíveis para o service worker e instalações anteriores. Conferir os dois aplicativos em aparelho físico após o deploy; reinstalar apenas o atalho se o ícone antigo persistir. Os IDs, escopos, configuração de push e lógica de sessão/tenant não foram alterados. Ver checklist em RC_2_6B_STATUS.md.

## Registro direto da troca de óleo — 25/12/2026
Central de Alertas e Manutenções > Troca de óleo oferecem “Registrar troca de óleo” para plano configurado; os alertas de óleo também aparecem em Manutenções. O atalho valida o veículo da locadora, informa execução (data, KM efetivo, custo, responsabilidade e oficina) e usa o fluxo de manutenção realizada para atualizar o histórico e a referência do plano. Não cria uma previsão avulsa de manutenção: a próxima troca é última troca + intervalo. Se houver troca ativa, utilize a conclusão existente. O comprovante de serviço histórico pode ser anexado na linha salva. O alerta deixa de ficar ativo quando o novo vencimento não estiver na faixa de atenção. Ver checklist de homologação em RC_2_6B_STATUS.md.


## Baixa manual semanal em lote — 25/12/2026
- Nova seleção em lote na tela Cobranças: filtro pelos proprietários da locadora (todos, individual ou sem vínculo), selecionar todos da página, total, confirmação e resultado por contrato. Até 100 itens por página/lote. O filtro não altera a tabela de histórico nem os repasses.
- Cobranças existentes preservam valores e comprovantes; contratos semanais sem cobrança geram a competência como paga pelas regras vigentes. Revalidação por tenant, contrato, motorista, veículo, proprietário, competência, valor e auditoria. Seleções assinadas para usuário/tenant, validade de 30 minutos e CSRF. Bloqueio de contrato e auditoria; uma transação por item; duplicidades, pagamentos já realizados e competências vinculadas a repasse fechado são recusados. Nenhum envio de mensagem; lembretes pendentes da competência são cancelados. Sem alteração de esquema.

- Confirmar recebimento não é transferência ao proprietário. Os repasses permanecem em seu módulo próprio. Alterações durante a confirmação invalidam o item, sem impedir os demais. Não processe itens com confirmação incerta antes de conferir o histórico.


## Cobranças — competência retroativa (29/12/2026)
- Cobranças > Baixa manual: selecione uma data da competência ou Semana anterior; a semana atual é padrão. Seleção, confirmação, paginação e ações individuais mantêm a competência. Período semanal de segunda a domingo, inclusive virada do ano.
- A competência passada usa auditorias existentes sem recalcular valores. Para cobrança inexistente, exige vigência contratual comprovada e, se encerrado, evento de encerramento; usa o aluguel-base cadastrado para conferência, sem reconstruir excesso de KM histórico. Não há snapshot de valor para cobrança nunca gerada; divergências devem ser conferidas, não presumidas. Vínculo histórico de proprietário divergente bloqueia. 
- Data efetiva de recebimento é informada na confirmação (uma por lote); quando anterior à baixa, paid_at guarda data declarada com hora 00:00 e nota de que não há hora informada; closed_at/created_at registram execução real. Repasses continuam por data de recebimento, com regra vigente na competência. Nunca confirmar antes de receber. Nenhum WhatsApp enviado; cancela apenas lembretes da competência escolhida.
- Mantidos bloqueios, CSRF, tokens assinados, isolamento de tenants, prevenção de duplicidades e preservação de repasses fechados; sem migração.

## Multas e cauções
Módulo services/fines_deposits.py registrado antes de seed. Cria traffic_fine e deposit_event via db.create_all, sem alteração de dados existentes. Comprovantes sob o prefixo de tenant no storage existente. Backup JSON inclui as tabelas; anexos seguem a política de armazenamento. Rollback do código sem remover tabelas. Rotas /multas-caucao, /multas/nova, /multas/<id>, /caucoes/<id> e portais de leitura. As mutações exigem autenticação, CSRF, lock do tenant no PostgreSQL e nonce para eventos financeiros. Estorno mantém registro original. A associação exige revisão do contrato histórico e não presume motorista atual. Cláusula expressa de exclusão de multas/avarias bloqueia abatimento; demais abatimentos exigem confirmação humana e documento. Recebimento contratado não é saldo. Quitação, identificação e ressarcimento são registros de atos comprovados realizados fora da plataforma. Ressarcimento ao proprietário é independente da cobrança de aluguel e repasse semanal, sem impacto automático nos indicadores. OCR é prévia textual local, sem autopreenchimento; correção de vínculo/cadastro, disputa, alertas automáticos e pagamento parcial ao órgão não contemplados nesta revisão. Teste em SQLite não demonstra concorrência PostgreSQL.

### Candidata — ajustes em repasses (30/12/2026)
Tabela aditiva owner_settlement_adjustment, criada no startup existente, incluída no backup. Registros imutáveis, vinculados à linha do snapshot; débito negativo, crédito positivo, estorno por registro inverso. Escrita exclusiva admin, CSRF, bloqueio tenant e referência documental única; débito de multa exige quitação comprovada e não pode coexistir com abatimento/cobrança do motorista. Responsabilidade e autorização são declaradas, sem inferência de cláusula. Descontos limitados ao saldo, incluindo pagamentos específicos da linha. O portal e PDF exibem bruto, líquido, movimentações e saldo; comprovantes privados. Não modifica snapshots, aluguéis, caução ou pagamentos existentes. Caução fica no fluxo próprio; vínculo genérico e conciliação bancária automatizada não implementados. Testes SQLite isolados passaram; PostgreSQL local impedido por socket; homologação real e confirmação da produção pendentes.

### Identificação do veículo no Portal do Proprietário — Meus repasses
Placa em destaque e marca/modelo abaixo; a tabela mantém três colunas para leitura móvel e explicita bruto quando há ajuste. Demonstrativo PDF usa a mesma identificação. Modelo salvo nos novos snapshots; nos antigos, consulta exclusivamente as auditorias vinculadas ao fechamento e correspondentes à placa, ou o cadastro atual do mesmo proprietário/tenant e placa, explicitamente sinalizado. Sem alteração financeira, regravação de snapshots ou migração. Teste HTTP/SQLite em dois tenants aprovado; conferir visualmente no iPhone após publicação. Candidata ainda depende de validação PostgreSQL do fluxo de ajustes.


## OCR de notificações de trânsito — 30/12/2026
- `services/fine_ocr.py` extrai campos explicitamente rotulados de notificações, inclusive rótulos concatenados de PDFs digitais SENATRAN. `document_reader.py` usa a camada textual primeiro e OCR genérico da primeira página como fallback, sem recortes de CNH. `fine_new` propõe valores apenas em campos vazios; placa com correspondência única na locadora; não presume data de vencimento, contrato ou quitação. O formulário exige conferência e nova seleção do anexo antes do cadastro. Sem migração, gravação na prévia ou alteração financeira.
- Testes: sete casos do parser e três testes HTTP/ORM (incluindo PDF sintético, duas locadoras, preservação de entradas, cadastro explícito e regressão multas/cauções) aprovados em SQLite e PostgreSQL temporário. Texto fornecido pelo usuário reproduzido localmente, sem persistir dados pessoais em testes ou código.
- [ ] Homologar a notificação original em produção: placa, órgão, AIT, data/hora, valor, descrição e prazo de indicação; vencimento ausente deve ficar vazio; anexar original e confirmar vínculo histórico somente após conferência. PDFs escaneados e outros layouts exigem reteste; campos não reconhecidos são manuais.

## Ocorrências contratuais (31/12/2026)
`RentalOccurrence` guarda a referência, o vínculo tenant/contrato/veículo/cobrança/manutenção opcional, intervalo, categoria, cálculo em JSON, ator, data e anexo opcional. `services/rental_occurrences.py` usa Decimal com ROUND_HALF_UP. A prévia é assinada e revalidada sob bloqueios; a cobrança manual pendente usa o aluguel ajustado e mantém KM excedente separado. Snapshot de repasse inclui a memória, sem desconto duplo. O portal autoriza o comprovante pelo vínculo congelado com OwnerSettlementSource. Não é estorno nem confirmação de recebimento. Ver checklist em RC_2_6B_STATUS.md.

- Ocorrências: cálculo por duração informada (horas e minutos) e cálculo reverso pelo aluguel bruto ajustado; o tempo equivalente estimado não comprova paralisação. Base de 168 horas por semana; registros e PDF preservam o critério.

## Retificação de cobrança paga (31/12/2026)
- Cobranças > Histórico e conferência > Retificar valor. Prévia assinada e referência única; previsão persistente, cancelável, sem efeitos financeiros. Repasses exibe simulação administrativa separada. Confirmação exige que o valor correto tenha sido recebido na data original, não pagamento posterior. BillingCorrection preserva valor anterior, valor corrigido, KM, regra histórica, autor, data e estado. Atualiza a baixa existente (sem gerar outra), indicadores e repasse; se fechado, preserva snapshot e transferência, acrescentando diferença calculada ao livro de ajustes e demonstrativo. Bloqueia duplicidade, reabertura, estorno isolado, descontos que excedam saldo já transferido e referência cruzada. Testes de duas locadoras: 600→700, 82%, +82; fechamento antes/depois, replay, cancelamento e portal/PDF. Homologação real pendente.

## Conferência de paralisação pós-repasse
- Repasses semanais > Conferir horas após repasse, Histórico do fechamento e atalhos em Manutenções concluídas, Ocorrências e Retificar valor. Usa percentual congelado da cobrança, aluguel semanal histórico conferido pelo usuário e valor final efetivamente pago apenas de aluguel por cobrança/veículo. Diferença dividida pela taxa horária contratual de 168 horas, com arredondamento de minutos ao final. Não rateia transferências gerais, não presume quitação de veículo, não aceita pagamento parcial ou outros ajustes como base. Resultado informativo, não gravado, sem efeito em cobrança, caixa, saldo, retificação, repasse ou WhatsApp. Rotas administrativas com isolamento por tenant e CSRF. Testes de cálculo e HTTP/ORM em duas locadoras; homologação real pendente.

## Conferência automática de horas na retificação — 31/12/2026
A tela Retificar cobrança paga mostra o bloco independente de conferência do repasse líquido quando há fechamento com pagamento e percentual histórico identificado. O aluguel semanal é uma sugestão editável, e a digitação do valor líquido dispara cálculo informativo no servidor (300 ms, CSRF, autorização e validação existentes); resultados anteriores são escondidos ao editar. O campo bruto continua separado para retificações reais. Sem persistência, ajuste financeiro, ocorrência registrada ou migração. A estimativa pressupõe que a diferença decorre exclusivamente de paralisação; sem JavaScript há o formulário de cálculo manual. Homologação: compare 900 × 82%, líquido 710,89, diferença 27,11 e 6h10min; altere ou limpe o valor, teste ausência de fechamento e confira que os dados financeiros permanecem intactos.

## Correção do disparo automático da estimativa — 31/12/2026
Homologação mostrou campos preenchidos sem resultado. A causa exata não foi comprovada; a interface agora detecta digitação, change, restauração/autofill silencioso e retorno à aba. A verificação local de valores não faz solicitações repetidas; somente mudanças disparam o POST informativo existente. Cache do script versionado, formulário sem autocomplete sugerido e fallback manual preservado. Sem alteração de backend ou saldos. Reteste: digitação, colagem, voltar/avançar, preenchimento sem evento e limpar campo; 900/82%/710,89 deve exibir 6h10min.

## Registro informativo de paralisação pós-repasse — 31/12/2026
Ao calcular pelo repasse líquido, uma diferença positiva habilita Salvar ocorrência de paralisação na mesma tela. A data deve estar na semana da cobrança (segunda a domingo), motivo e confirmação são obrigatórios; anexo PDF/PNG/JPEG até 10 MB opcional e visível ao proprietário. A estimativa agregada por cobrança usa percentual histórico congelado e é declarada pelo administrador, não prova duração real nem transferência. Uma ocorrência ativa por cobrança; cancelamento com motivo mantém trilha e permite substituir. Prévia assinada expira em 30 min, vinculada a tenant/usuário/cobrança/fonte/fechamento/veículo e geração; recálculo e lock do tenant na gravação. Tabela aditiva settlement_downtime_check criada no startup e incluída no backup; comprovante privado. Histórico do veículo (locadora admin e proprietário histórico autorizado), Meus repasses e PDF mostram registros em seção informativa. Não altera valores, snapshots, repasses, saldo, baixa, ROI, despesas, status de veículo ou mensagens. Homologar: 900 × 82%, 710,89, diferença 27,11, 6h10min; informar data e motivo, salvar, conferir portal/PDF, cancelar e lançar de novo. Testes HTTP/ORM isolados de duas locadoras, outro proprietário do mesmo tenant, anexos, ausência de mutação financeira e JS para token atual.

## Ajuste financeiro explícito de paralisação pós-repasse — 31/12/2026
- Em Cobranças > Retificar valor ou Repasses > Conferir horas após repasse, a ocorrência pode ser apenas informativa (padrão) ou acompanhada de desconto financeiro explicitamente autorizado pelo administrador. Uma ocorrência existente pode receber o desconto uma única vez, sem recadastro. Percentual histórico, base da baixa e snapshot são reconferidos no servidor; a estimativa não comprova a duração real ou o pagamento.
- Reutiliza OwnerSettlementAdjustment com origem única DOWN:<id da ocorrência>, categoria manutenção, valor negativo igual à diferença líquida. Sem migração; não altera BillingAudit, snapshot, transferências, ROI, despesas ou notificações. Cancelar ocorrência aplicada gera estorno inverso vinculado; bloqueia estorno manual isolado, replays, retificações pendentes/confirmadas da mesma cobrança, ocorrências já incorporadas e ajustes manuais de aluguel/manutenção/outro ativos no veículo/fechamento, inclusive tentativas posteriores, para evitar duplicidade. Casos ambíguos permanecem informativos. Lock do tenant, CSRF, autorização e vínculo histórico conferidos.
- Exceção restrita permite reduzir o repasse devido abaixo do transferido, nunca abaixo de zero. Meus repasses, administração e PDF identificam pago a maior; não há desconto automático em outra semana, devolução, compensação ou alteração de pagamento. Saldo negativo impede novos pagamentos naquele fechamento. Para linhas com transferência específica, também mostra pagamento a maior por veículo.
- Homologação: reabrir tela do registro existente (sem alterar o bruto), confirmar ajuste de R$ 27,11 para 900 × 82% → 710,89 e 6h10min. Com saldo anterior R$ 16,40, conferir pago a maior R$ 10,71; conferir PDF, cancelamento, reaplicação só via substituição, isolamento e nenhuma transferência adicional. Testes locais de sintaxe/JS; integração HTTP/ORM, dois tenants e regressões no CI PostgreSQL antes da publicação. Homologação real pendente. Não retroaplica ajustes automaticamente.

## Salvamento de demonstrativo PDF no portal móvel — 31/12/2026
- Meus repasses: link direto com atributo download e botão Preparar PDF para salvar ou compartilhar quando Web Share API com arquivos está disponível. Download autenticado no mesmo domínio, sem cache; valida resposta PDF e não compartilha página de login. Após preparação, um segundo toque chama o menu nativo com gesto do usuário preservado. Safari/Arquivos e outros destinos dependem do suporte do aparelho; link direto permanece disponível, com orientação quando compartilhamento não é suportado. Nenhuma alteração financeira, no PDF, em autorização ou armazenamento.
- Testes: simulação JS para dois gestos, arquivo autenticado, resposta HTML inválida, ausência de suporte e cancelamento; CI verifica HTML do portal e regressões financeiras. Homologar no iPhone/PWA: preparar, tocar em Salvar em Arquivos ou compartilhar, gravar o PDF, abrir o arquivo salvo para conferir todas as páginas. Testar Safari, iPhone instalado e Android; não presumir sucesso no aparelho antes da homologação.

## Manual do usuário — distribuição
A página `/manual` usa `templates/manual_usuario.html`; downloads usam `static/Manual_Frota_Facil_Usuario.pdf` e `.docx`. Manter Word, PDF, texto e cópias na raiz sincronizados em cada atualização funcional. Revisão documental de 31/12/2026 inclui as rotinas de repasses e auditoria, multas, caução e ocorrências.

### Resultado real do portal — 01/01/2027
`resumo_portal_proprietario` considera descontos DOWN ativos, vinculados à cobrança e proprietário histórico, na competência original. RECT já refletido no BillingAudit. Ocorrência sem ajuste ou estornada não altera o resultado. Ajustes de outra natureza e transferências permanecem no demonstrativo de repasses.


## Contratos retroativos e vigência no PDF — 01/01/2027 (candidata)
- A baixa manual histórica passa a considerar a vigência civil declarada, não o instante posterior de assinatura/ativação. Contratos ativos/assinados e encerrados com evento continuam sujeitos às verificações existentes de vínculo, proprietário histórico, duplicidade e fechamento. Novo lançamento anterior à assinatura com outro contrato comprovadamente vigente no veículo na data da cobrança é bloqueado. Nenhum pagamento automático, nenhuma alteração de assinatura, snapshot ou migração; data efetiva do recebimento permanece obrigatória e define o período do repasse. Diagnóstico por número de contrato, placa e motivo.
- Novos contratos validam início/término, congelam a vigência no texto oficial antes de gerar o PDF e reconhecem marcadores de data com espaços, aliases e lacunas explícitas de data em minutas. Datas literais e formatos não reconhecidos de cláusulas não são reescritos; conferir a minuta. A data de assinatura deixa de ser presumida pela vigência; o comprovante de assinatura própria registra a data/hora real inclusive quando há assinatura visual no modelo. Evidências de contratos anteriores mostram vigência cadastral, com ressalva explícita; PDFs já armazenados, hashes e assinaturas não são regravados. Se houver lacuna no original assinado, retificação/nova assinatura deve ser tratada separadamente.
- Testes locais: 2 testes de PDF/validade, 5 de evidências e geração HTTP/ORM, 14 testes de baixa manual/repasse em SQLite temporário com dois tenants fictícios; concorrência PostgreSQL local não executada (socket Unix bloqueado). CI PostgreSQL necessário antes da publicação. Sem mensagens reais ou acesso a banco de produção.
- [ ] Homologação: contrato com vigência em 21/12/2026, cadastrado/ativado em 01/01/2027, aluguel 700: semana 14/12 inelegível, 21/12 e 28/12 elegíveis. Conferir valor e data efetiva antes de baixar; somente se pagamento ocorreu em 21–27/12 deve aparecer nesse repasse. Conferir fechamento/reabertura ou complemento segundo fluxo existente, repetição sem duplicidade, isolamento e ausência de envio.
- [ ] Gerar novo contrato de teste e conferir início, término e data real da assinatura no PDF original, assinado e cópia com evidências. Verificar cláusulas do modelo importado, hashes originais dos contratos antigos, incluindo o contrato usado na homologação. Reversão por commit, sem restaurar dados.

## Estorno integral de contrato lançado indevidamente — 01/01/2027 (candidata)
- Cobranças > Histórico > Estornar contrato indevido (admin): prévia assinada, confirmação expressa e justificativa obrigatória. Somente contrato integralmente incorreto com uma baixa; bloqueia outras cobranças, vínculos conflitantes, multas, caução, ocorrências, retificação pendente, ajustes independentes e transferência específica por veículo.
- Registra BillingReversal em tabela aditiva e backup; marca baixa ESTORNADO, cancela contrato, libera veículo e lembretes pendentes, preservando valor/data originais, comprovantes, retificações e eventos. Nenhuma mensagem, devolução ou compensação automática. Se já fechado, lança ajuste VOID vinculado à fonte original, anulando exatamente a participação da linha; snapshot e pagamentos permanecem intactos. Portal/PDF identificam estorno e indicadores realizados excluem a baixa.
- [ ] Homologar em base de teste: 700 → 458, participação 82% (375,56), fechamento complementar, estorno com justificativa; recebido e líquido da linha zerados, contrato cancelado, veículo disponível, histórico preservado; incluir o veículo correto pela baixa retroativa e fechamento complementar, sem pagamento duplicado. Conferir portal, PDF, ROI e saldo, inclusive pago a maior temporário. Não autorizar estorno de contrato legítimo.
- Testes locais de integração HTTP/ORM em SQLite isolado; concorrência do PostgreSQL incluída no CI. Publicação e homologação real pendentes.

## Conferência de integridade dos demonstrativos — 01/01/2027 (candidata)
- Conferência somente leitura (Decimal em centavos): subtotais congelados do fechamento e complementos, valores por cobrança e participação histórica, vínculos e duplicidades da fonte, baixa original, retificações confirmadas, estornos VOID, paralisações DOWN e contrapartidas de estornos, total bruto menos descontos mais créditos, transferências registradas e saldo da apuração. Não rateia transferência geral, não reconcilia extrato bancário, não certifica responsabilidade legal nem impede duplicidade sem referência identificável.
- Portal e administração identificam Integridade financeira verificada, Conferência parcial (histórico sem detalhamento suficiente, mas totais consistentes) ou Revisão necessária. PDF direto revalida sob lock do tenant, retorna HTTP 409 se divergente; os dados existentes não são regravados. O status não muda a rotina de baixa, pagamentos, projeções, repasses, ROI, transferências ou notificações. Sem migração.
- PDF e portal: bruto original, período de apuração, data de registro distinta da competência/ajuste, seção exclusiva de estornos integrais com referência ao ajuste já incluído nos descontos, retificações anteriores ao estorno identificadas como histórico. Valores de exemplo auditados: bruto 8.338,76 – descontos 623,34 + créditos 109,11 = líquido 7.824,53; transferido 7.963,20; pago a maior 138,67. Nenhum ajuste adicional.
- [ ] Homologar na interface e no PDF de fechamento estornado já existente, em fechamento normal e complementar; conferir todos os totais, competência, registro, comprovantes, visualização/compartilhamento móvel. Simular divergências apenas em ambiente isolado; confirmar alerta e bloqueio direto do PDF, sem mutação de dados. Testes de regressão e CI PostgreSQL necessários antes da publicação.
- Saldo a maior válido continua visível, com ressalva de conciliação externa e ausência de compensação automática. Divergência de integridade é revisão, não saldo a maior confirmado. Testes locais das rotinas existentes e novos casos HTTP/ORM com duas locadoras; PostgreSQL via CI e homologação real pendentes.

## Candidata — demonstrativos versionados e relançamento rastreável
- PDF em tabela, totalizadores, fórmula explícita, histórico sem novo efeito financeiro, seções condicionais e rodapé com versão/data/página. Mantém motor e transferências. Ajustes identificam a semana do fechamento, sem confundir essa data com a data efetiva.
- Tabelas aditivas owner_settlement_report_version e owner_settlement_relink, incluídas no backup por tenant. Versão emitida persistida em PDF/base64 e SHA-256, restrição única por fechamento/versão e lock do tenant; conteúdo igual reutiliza a última emissão, alteração gera nova versão somente quando solicitada. Acesso histórico autenticado e arquivado; versão pré-existente à implantação não pode ser reconstruída. A revisão de integridade ainda bloqueia a emissão atual. Não é assinatura digital nem conciliação bancária.
- Admin registra explicitamente placa substituta de mesmo proprietário em estorno já existente, e vincula apenas cobrança paga incluída no mesmo fechamento, mesma competência original e veículo; idempotência, CSRF, isolamento e fonte única. Nenhum lançamento monetário criado pela pendência/vínculo. Saldo marcado provisório enquanto pendente. Vínculo não prova transferência. Não corrige retrospectivamente as versões já distribuídas antes deste recurso.
- Teste de homologação: emitir v1, estornar, emitir v2, registrar pendência, emitir v3, fechar cobrança substituta e vincular, emitir v4; versões antigas devem baixar bytes idênticos, outra locadora/proprietário deve receber 404. Confirmar PDF e compartilhamento no iPhone. Testes PostgreSQL via CI; publicação e homologação real pendentes.
