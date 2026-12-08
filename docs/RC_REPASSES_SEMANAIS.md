# RC experimental — repasses semanais
Base e603a11b9fb750420c1d69cff89d0a33caf16c81 (ZIP 14).
Semana segunda–domingo; baixa paid_at em horário de São Paulo. Regra histórica na competência; sem regra bloqueia fechamento. Somente cobranças integralmente baixadas. Deduplicação contrato/competência, snapshot e restrições únicas. Pagamentos parciais ao proprietário, sem transferência bancária automática. Comprovantes PDF/JPEG/PNG até 10 MB. Portal separado dos indicadores históricos de participação sobre baixas.
## Instalação
Não publicar diretamente em produção: testar em branch e banco de homologação. seed/db.create_all cria três tabelas owner_settlement, owner_settlement_source, owner_settlement_payment. Backup lógico inclui tabelas; backup de R2 separado. Não executar reset financeiro antigo sem revisar as novas tabelas.
## Limites
Sem ajustes manuais, caução, estorno, reabertura de fechamento ou migração de repasses anteriores. Vínculo atual do veículo determina candidatos; mudança de proprietário exige conferência manual. Cobranças sem paid_at bloqueiam fechamento até saneamento. Não há fechamento de semana sem recebimentos. Pagamentos registrados na data atual. Indicadores ROI históricos não foram recalculados com transferências reais. Sem testes de integração neste ambiente (flask_sqlalchemy ausente).
## Testes de homologação
1. Dois tenants e dois proprietários; conferir isolamento inclusive URLs de comprovante.
2. Cobrança vencida semana anterior, paga nesta; pendente excluída; duplicata mesma competência não duplica; veículo sem recebimento aparece.
3. Regra histórica e arredondamento; ausência de regra bloqueia fechamento.
4. Fechar semana passada, repetir POST e tentar reabrir cobrança vinculada; deve bloquear.
5. Registrar duas parcelas, repetir POST, tentar exceder saldo; conferir portal e comprovante.
6. Testar concorrência, falha de storage, backup, exclusão/reset e regressão de cobranças/portal.
7. Conferir alterações de propriedade e cobranças históricas antes de fechar.
