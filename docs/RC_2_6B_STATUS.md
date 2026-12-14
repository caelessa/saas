# RC 2.6B — etapa 1 (parcial)
Base: saas-main (24).zip + HOTFIX_REPASSES_FUTUROS.zip, aplicados nessa ordem.
## Alteração entregue
Previsão de repasses aceita Assinado e Ativo sem distinção de maiúsculas ou espaços externos. Diagnósticos de vigência e periodicidade. A previsão continua somente leitura; fechamento usa recebimentos efetivos e snapshots existentes. Nenhuma migração nesta etapa.
## Regras e pendências
- Manutenção paga diretamente pelo proprietário: custo no ROI, não deduzir do repasse. Adiantamento pela locadora: deduzir somente se reembolso acordado, uma única vez, com trilha auditável. Despesa própria da locadora não deduz repasse. Não presumir pagador de registros antigos. Ainda não implementado.
- WhatsApp central: número do titular do Frota Fácil, templates aprovados com variáveis locadora/veículo/motorista. Credenciais no servidor, nunca em documentação. Incluído na mensalidade. Validar política Meta, consentimento, roteamento e isolamento.
- Automação KM semanal por tenant, push/WhatsApp/ambos/fallback; deduplicação concorrente e cancelamento após atendimento. Manutenção: push imediato, 24h antes, óleo preventivo, ciência sem concluir serviço. Scheduler independente de acesso; ainda a definir.
- Suporte: push superadmin em novo chamado, mensagem e reabertura; cliente em resposta/resolução. Validar autorização do destino.
- Visualizador PWA com voltar/fechar/download e preservação de filtros.
- Painel superadmin: envios, entregas, falhas e custo estimado por tenant/categoria/período, sem cobrança adicional.
## Homologação
Usuário confirmou RC 2.6A, push iPhone e navegação, personalização, repasse futuro ativo R$800 x 82% = R$656. Repetir com Assinado, 14 e 21/12/2026; testar contrato fora de vigência e rascunho. Android, isolamento de dois tenants, regressão financeira e demais etapas pendentes. Não afirmar homologação sem execução.

## RC 2.6B.1 — classificação financeira (etapa incremental)
Previsões com contratos assinados/ativos, semanas subsequentes e término validadas pelo usuário. Nova coluna nullable maintenance.responsabilidade_financeira via mecanismo de migração existente. Valores: proprietario, adiantamento, locadora. Histórico permanece NULL até classificação explícita; custos legados mantêm cálculo anterior. Custo assumido pela locadora excluído dos dois cálculos de resultado do proprietário. Não altera fechamentos, pagamentos ou previsões. Reembolso automático e resultado líquido da locadora ainda pendentes: exigem fonte única de dedução, vínculo histórico com proprietário e tratamento de saldo insuficiente. Não considerar adiantamento como dedução já realizada. Testar classificação de registros antigos, criação e conclusão, isolamento tenant e regressão ROI. Sintaxe validada; deploy e testes de integração pendentes.


## RC 2.6B.2 — visualizador dos portais
- CRLV do motorista, comprovantes de manutenção e repasse do proprietário: diálogo local com Voltar, Fechar e Baixar, mantendo página e filtros. URLs existentes e autorização por tenant/proprietário/motorista preservadas. Repasse aceita visualizar=1 somente após autorização, com MIME permitido; download original permanece.
- Iframe sandbox; PDF nativo no iOS pode mostrar apenas primeira página ou não carregar; download disponível. Não inclui impressão do histórico, contratos ou fotos sem links de visualização nos portais atuais.
- Testes estáticos: compilação Python, parsing Jinja e sintaxe JS. Homologação real pendente: iPhone PWA, Android, desktop, PDF multipágina, imagem, download, retorno com filtros e acesso cruzado negado.
- Usuário homologou previsão assinada/ativa, término e classificação financeira. Desconto de adiantamentos, WhatsApp central, automações, suporte e custos continuam pendentes.

### RC 2.6B.3 — piloto WhatsApp central
Ver docs/RC_2_6B_3_WHATSAPP.md para configuração, limitações e testes. RC 2.6B.2 validada no iPhone nos dois portais.


## RC 2.6B.3.1 — candidata
Ver docs/RC_2_6B_3_1_WHATSAPP.md. Correção de locadora sem integração individual, modos administrativos e consulta Meta. Homologação real pendente.

### RC 2.6B.3.2 — candidata para revisão
Catálogo central, KM, vistoria por fotos, manutenção, óleo, cobrança, fila e reenvio. As prévias confirmam as variáveis de manutenção e óleo. Status e categoria reais permanecem pendentes. Ver [checklist e reversão](RC_2_6B_3_2_WHATSAPP.md).
