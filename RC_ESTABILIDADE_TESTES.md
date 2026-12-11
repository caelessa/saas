# RC Estabilidade
Base: saas-main (18).zip. Substituir arquivos nos caminhos indicados. Sem migração ou alteração de dependências.

## Homologação
- Registrar manutenção realizada e agendada, verificar histórico e ausência de duplicatas.
- Testar cadastro/edição de veículo com proprietário válido, sem proprietário e ID inválido (em homologação).
- Gerar contrato, cobrança, baixa, repasse, vistoria, solicitação KM e push.
- Conferir regras de repasse e investimentos: o script de reset validado exclui esses registros do tenant 2.

## Limites
Sintaxe Python e auditoria estática de filter_by com IDs diretamente oriundos de request verificadas. Sem teste integrado Neon/Render. Dependências mantidas: psycopg e SQLAlchemy transitivo podem variar entre deploys; comparar logs de build antes de fixar versões. Manual PDF/DOCX não atualizado neste hotfix.
