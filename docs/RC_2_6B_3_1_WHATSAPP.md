# RC 2.6B.3.1 — candidata para homologação
Base: saas-main (27).zip, commit 5a583b398e5c599f13c426277d70501a237228db.

## Alterações
- Adaptador de integração somente leitura para tenant autorizado sem registro WhatsApp. Não cria registro individual nem copia credenciais.
- Central Administrativa > Gerenciar WhatsApp central: modo central, próprio ou desativado. Registro separado Integration tipo whatsapp_platform_mode; precedência sobre FF_WA_TENANTS. Sem mudança de esquema. Próprio preserva configuração anterior; desativado bloqueia envio pelo serviço. Automações não são ativadas pela autorização.
- Consulta Meta somente no admin, sob demanda, com categorias/status/idioma. Não altera templates. Mapeamento central por variáveis FF_WA_<CHAVE_EM_MAIÚSCULAS>, por exemplo FF_WA_CONTRACT_TEMPLATE_NAME. Sem variável, preserva configuração anterior; defaults para contrato envio_contrato, motorista acesso_portal_motorista, proprietário portal_proprietario, idioma pt_BR. Conferir nomes e parâmetros reais antes de usar. Demais rotinas dependem de configuração existente ou variável central. Não assumir que todos os templates estão aprovados ou compatíveis. A tela mostra defaults/variáveis, não a configuração efetiva de cada tenant.
- Contrato: falha Meta não deve avançar status manual; ACEITA_META não significa entrega. WhatsApp Web continua marcando preparação conforme fluxo anterior.
- Ajuda textual atualizada; PDF/DOCX históricos não regenerados.

## Homologação em ambiente separado
1. Backup e conferir versão base. Aplicar somente arquivos do ZIP, sem remover outros. Manter credenciais e allowlist atuais.
2. Entrar na Central Administrativa, localizar última locadora teste, selecionar Central, salvar. Em Integrações e Automações verificar autorização. Sem habilitar automações, enviar convite de motorista de teste com consentimento. Conferir recebimento e histórico. Repetir proprietário e contrato (5 parâmetros para envio_contrato).
3. Consultar templates no admin, conferir nomes, categorias e parâmetros na Meta. Configurar variáveis centrais faltantes antes de testar KM, vistoria, cobranças e manutenção. Não executar cron em massa.
4. Testar modo desativado mesmo com ID na allowlist, modo próprio e tenant não autorizado. Conferir acesso cruzado e regressão dos portais e financeiro. Verificar contrato após erro Meta e após aceitação.
5. Testar links HTTPS e webhook real. Domínio público configurável, mapeamento editável no admin, auditoria histórica de modos, custos e homologação completa continuam pendentes.

## Validação e rollback
Compilação Python, parsing Jinja e três testes unitários com Meta simulada passaram. Sem teste Flask/DB integrado, sem envio real, sem deploy. Não homologado para produção. Rollback: restaurar arquivos do commit base. Modos salvos ficam em registros separados e são ignorados pela versão anterior; restaurar allowlist conforme autorização desejada antes de rollback. Não apagar dados financeiros nem documentos.
