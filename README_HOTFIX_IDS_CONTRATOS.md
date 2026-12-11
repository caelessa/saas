# Hotfix IDs — base saas-main (17)
Substituir app.py na raiz e documentação nos caminhos do ZIP. Não substituir templates/app.py. Commit e deploy normais. Sem migração ou alteração VAPID.
Validação: compilação Python e inspeção AST das cinco consultas, preservando tenant_id. Teste de execução indisponível: Werkzeug não instalado no ambiente local. Não testado no Neon ou Render.
Homologação: gerar contrato com veículo disponível, motorista e modelo ativo da mesma locadora; conferir contrato e cobranças antes de repetir. Testar KM manual e vistoria em ambiente controlado (podem enviar WhatsApp); confirmar push. Testar IDs inválidos e de outro tenant em homologação.
A consulta sem conversão já existe nos ZIPs anteriores examinados; início da falha em produção desconhecido.
