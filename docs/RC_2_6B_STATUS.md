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
