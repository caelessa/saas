# RC 2.6B.3.2 — WhatsApp central

Base conferida em `caelessa/saas`, commit `a55205fdadf151e1036ed1d7ea4554faebc94a8c` da main. Ela já contém a RC 3.1. O incremental considera essa base, sem sobrepor os ZIPs históricos. Candidata para revisão e homologação controlada. Sem migração, alteração no cron, deploy ou alteração de templates na Meta.

## Configuração e diagnóstico

O registro administrativo `whatsapp_platform_mode` prevalece sobre `FF_WA_TENANTS`. O modo central aceita locadora sem registro individual, usa o catálogo da plataforma e conserva as preferências locais de automação. Autorizar uma locadora não liga as rotinas. O modo próprio conserva os dados da locadora. O modo desativado impede o envio mesmo com o ID na lista. O WhatsApp Web prepara o link manual. No teste de integração própria, texto livre depende da janela de atendimento Meta.

A plataforma lê `FF_WA_ACCESS_TOKEN`, `FF_WA_PHONE_NUMBER_ID`, `FF_WA_WABA_ID`, `FF_WA_VERIFY_TOKEN`, `META_APP_SECRET` e `FF_WA_GRAPH_VERSION` no ambiente. Mantenha também `SECRET_KEY` estável e privada para preservar os links assinados. Use `FF_WA_PUBLIC_URL` com origem HTTPS sem caminho. O padrão é `https://app.frotafaciltech.com.br`. O host recebido na requisição não define a origem dos links centrais. As rotas públicas, códigos e tokens anteriores continuam válidos segundo as regras existentes.

Integrações, Automações e Central Administrativa mostram o mapeamento e alertas de configuração. Somente o administrador consulta a lista central. Antes do envio de uma nova rotina ou de um nome substituído, o serviço faz uma consulta de leitura ao catálogo WABA. É necessário acesso a `graph.facebook.com` com permissão de leitura dos modelos e envio. Falha na consulta bloqueia aquela tentativa. Não há edição remota. Os nomes originais de contrato e portais mantêm o fluxo da RC 3.1 com validação local, sem depender dessa nova consulta.

## Catálogo posicional

O idioma central é `pt_BR`. Substituições explícitas usam `FF_WA_<CHAVE>_TEMPLATE_NAME` e `FF_WA_TEMPLATE_LANGUAGE`. Por exemplo, `FF_WA_MILEAGE_TEMPLATE_NAME`. Um nome alternativo deve respeitar a mesma finalidade e ordem semântica. Conferir o texto antes de configurá-lo. A validação automática verifica nome, idioma, status APPROVED, categoria UTILITY ou MARKETING, variáveis numéricas sequenciais do corpo e ausência de componentes dinâmicos adicionais. A numeração sozinha não comprova o significado das variáveis.

| Chave | Modelo | Variáveis na ordem |
|---|---|---|
| CONTRACT | envio_contrato | motorista, número do contrato, veículo, placa, link público |
| DRIVER_PORTAL | acesso_portal_motorista | motorista, locadora, link de ativação ou acesso |
| OWNER_PORTAL | portal_proprietario | proprietário, locadora, link de ativação ou acesso |
| MILEAGE | solicitacao_km | motorista, veículo, placa, link da solicitação |
| INSPECTION | solicitacao_vistoria_fotos | motorista, locadora, veículo, placa, link, intervalo configurado em horas |
| MAINTENANCE | manutencao_agendada | motorista, veículo, placa, serviço, data DD/MM/AAAA, horário HH:MM |
| MAINTENANCE_REMINDER | lembrete_manutencao | motorista, veículo, placa, serviço, data DD/MM/AAAA, horário HH:MM |
| OIL_CHANGE | troca_oleo | motorista, veículo, placa, KM atual, KM previsto, situação |
| PAYMENT | cobranca_semanal_com_comprovante | motorista, veículo, placa, base, vencimento, link |
| PAYMENT_EXCESS | cobranca_semanal_excesso_com_comprovante | motorista, veículo, placa, base, KM do período, limite, excesso, valor excedente, total, vencimento, link |
| PAYMENT_NO_LINK | lembrete_pagamento_semanal | motorista, veículo, placa, base, vencimento |
| PAYMENT_EXCESS_NO_LINK | cobranca_semanal_com_excesso | motorista, veículo, base, KM do período, limite, excesso, valor excedente, total |

O responsável confirmou pelas prévias da Meta os textos reconstruídos, o idioma e as seis posições de cada modelo de manutenção e óleo. Nenhum dos três recebe locadora. Agendamento e lembrete têm data e hora separadas. Em óleo, os campos 4 e 5 levam apenas dígitos porque a unidade já está no texto. A situação descreve quanto falta, se o limite foi atingido ou em quanto foi excedido. Usa a próxima KM da manutenção específica quando disponível, senão a previsão de troca do veículo. Dados insuficientes impedem o envio pela API. **Categoria e status não apareciam nas capturas** e dependem da conferência real. Os demais modelos seguem a especificação e o fluxo anterior dos portais.

## Comportamento e limites

- KM manual e automático reutilizam a solicitação pendente e o link. A vistoria central usa fotos guiadas e o intervalo real. A captura atual não suporta a variante genérica como modalidade distinta. Nenhum vídeo foi reintroduzido.
- A fila revalida cobranças, pedidos de KM e lembretes de manutenção. Alertas operacionais genéricos não usam o modelo de agendamento e ficam bloqueados no central.
- Cobranças usam o dia contratual na semana de segunda a domingo de `billing_date`, inclusive nos reenvios. Um reenvio reutiliza a auditoria, os valores e o token, sem recalcular os valores financeiros pendentes. Não há novo campo de vencimento histórico. Se o dia contratual for editado, o cálculo usa o dia disponível no contrato. O corpo aprovado orienta o prefixo monetário. A opção de excesso sem link só vale para segunda-feira.
- O PostgreSQL serializa a decisão por veículo ou contrato e reserva os itens de fila. A proteção contra cliques repetidos usa 30 segundos em KM e cobrança. Os intervalos das automações continuam valendo. Uma falha entre aceitação externa e confirmação da transação pode exigir conciliação manual. Confira o histórico antes de reenviar após timeout.
- A resposta precisa incluir identificador. ACEITA_META indica aceitação. ENVIADA, ENTREGUE e LIDA dependem do retorno da Meta. Eventos de uma tentativa antiga não sobrescrevem o estado da cobrança reenviada.

## Correções da revisão do PR 1

O agendamento guarda modo, provedor, idioma, motorista e parâmetros. O processamento verifica locadora, telefone atual, vínculo, modelo e conteúdo. Uma finalidade sem validador, uma lista histórica sem contexto ou uma divergência que exige análise fica em AGUARDANDO_MANUAL. A mensagem original e o motivo ficam no histórico. Revise esses itens antes de um novo envio. Modo desativado ou alterado, destinatário alterado e obrigações comprovadamente encerradas cancelam a tentativa com evento.

- **Cobrança** — exige processamento, automação geral e específica ativos, contrato vigente e auditoria pendente da mesma locadora. Pagamento da competência impede disparo. Comprovante em análise exige revisão. Se a auditoria estiver bloqueada durante uma baixa, a fila permanece agendada até a próxima execução. O envio usa a própria mensagem agendada e registra a tentativa na auditoria original.
- **KM** — exige automação ativa, solicitação pendente válida, link atual e vínculo com o veículo. O job automático respeita a fila antes de criar outra notificação para a mesma solicitação ou cobrança.
- **Manutenção** — o lembrete agendado para 24 horas antes tolera atraso até imediatamente antes do horário da manutenção, no horário local de São Paulo. Um lembrete de segunda às 09h para terça às 09h ainda pode sair terça à 01h. Às 09h de terça expira. Uma mudança de dia, por si só, não cancela o lembrete.
- **Catálogo Meta** — cada tentativa das novas rotinas e dos nomes substituídos exige GET de message_templates. Uma indisponibilidade ou limite de chamadas (HTTP 429) bloqueia a tentativa antes do POST. A consulta acrescenta latência durante o processamento da fila. Mantivemos leitura por tentativa, sem cache ou repetição imediata, para evitar reutilização de aprovação revogada e ampliação do tráfego. Antes de ampliar o volume, medir latência, limites da WABA e taxa de 429. Um futuro cache exigiria isolamento por WABA, versão, idioma e modelo, validade curta e invalidação confiável. Nunca reutilizar resposta expirada após erro.

## Checklist de validação

- [x] Regressões da revisão em bancos temporários. PostgreSQL com 38 aprovações, SQLite com 34 aprovações e quatro testes de concorrência exclusivos de PostgreSQL. Cobertura dos sete vencimentos na virada do ano e reenvio posterior mantendo a competência. Verificados atraso, expiração, dados históricos, pagamentos, automações, acesso cruzado, dois processadores e bloqueio durante baixa.

- [x] Usar Python 3.11.9 e dependências do projeto. Executar `python -m unittest discover -s tests -v` com SQLite temporário.
- [x] Repetir com PostgreSQL temporário. Instalar `pgserver==0.1.4` apenas no ambiente de testes e executar `FF_TEST_LOCAL_PG=1 python -m unittest discover -s tests -v`. Se necessário apontar XDG_RUNTIME_DIR para uma pasta privada do usuário. A suíte cria uma instância local e substitui DATABASE_URL antes de importar a aplicação.
- [x] Conferir payloads, alertas, isolamento, concorrência, reenvio, erros e callbacks simulados. Verificar compilação Python, parsing Jinja e sintaxe JavaScript da PWA.
- [ ] Validar DNS, HTTPS e links a partir de dispositivo externo. O proxy do ambiente negou a consulta ao domínio com 403. Isso não estabelece o estado do site.
- [ ] Com backup e ambiente de homologação, conferir nomes, corpo, posições, idioma, categorias, custos e aprovação no catálogo real. Usar duas locadoras de teste e um destinatário consentido por vez, com uma rotina de cada vez. Conferir recebimento, conteúdo e webhook assinado. Não ativar cron em massa.
- [ ] Homologar assinatura completa, upload de comprovante, dispositivos iOS e Android, captura PWA, push real, identidade visual e reconciliação financeira. A revisão independente e a autorização de produção continuam separadas.

## Reversão para a RC 3.1

Antes da reversão, suspender envios e revisar as filas. As entradas agendadas pela 3.2 usam um objeto JSON que a 3.1 não interpreta como lista. Não entregar esses registros ao processador antigo. Conciliar ou cancelar pendências preservando o histórico. Reverter o commit da RC em uma branch de revisão, restaurar o mapeamento anterior e revisar os modos administrativos e a allowlist. Não apagar cobranças, documentos, contratos ou eventos. Repetir os testes de saúde, login e comunicação simulada antes de retomar qualquer rotina.
