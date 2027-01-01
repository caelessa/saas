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


## Veículos alugados no Portal do Proprietário
- Compare o cartão com a seção Estado dos veículos. Filtre uma placa alugada e outra disponível para conferir as contagens 1 e 0. O intervalo de datas dos indicadores financeiros não muda o status atual do veículo.

## Aluguel semanal nas premissas do simulador de ROI
- No portal, selecione um veículo alugado com contrato de R$ 1.800,00 e regra vigente de 90% para o proprietário. Confirme sugestão de R$ 1.620,00, edição e restauração do valor. Na visão da frota, confira a soma e a indicação das fontes.

## Investimento nas premissas do simulador de ROI
- O atalho na tela de investimento abre o simulador no veículo da ficha. O patrimônio líquido atual corresponde ao valor de mercado cadastrado menos o saldo devedor e é exibido quando há referência de mercado para os investimentos cadastrados. Os valores editados são temporários.
- Homologação pendente no Render. Salve aquisição de R$ 40.000,00, entrada de R$ 20.000,00, financiamento de R$ 20.000,00, saldo de R$ 17.000,00 e mercado de R$ 35.000,00. Abra a simulação pelo atalho e confira os dados e o patrimônio líquido de R$ 18.000,00. Varie as semanas e confira que os valores cadastrados permanecem fixos na simulação. Repita com um veículo sem investimento e confira a projeção após preencher os valores. Na visão de frota com cadastro parcial, informe apenas os valores ausentes e confira a soma com os valores cadastrados.


## Correção do horário dos alertas operacionais
- O recálculo imediato e o job usam o mesmo controle de janela, com deduplicação diária pelo fuso da locadora. A janela própria herda o horário geral existente e usa 08h–20h na ausência de configuração válida. Sem migração.
- Homologação no Render pendente. Em ambiente de teste com provedor simulado, configure uma janela, processe um alerta de óleo aberto antes do início e confirme ausência de tentativa no histórico. Processe dentro da janela e confirme um envio. Repita o processamento e confirme que a mensagem não é duplicada no mesmo dia. Confira o fuso e a chave geral da locadora.


## Relatório individual do veículo
- Compare a participação sobre cobranças baixadas com o resumo do portal, usando o mesmo período. Em Meus repasses e comprovantes, confira separadamente os pagamentos registrados.

## Histórico de manutenção no Portal do Proprietário
- A data da manutenção coincide com a da plataforma. O cartão de manutenção contém o status e os comprovantes. O evento correspondente continua preservado para auditoria.
- Homologação no Render pendente. Abra o histórico do veículo no iPhone, filtre pela data da manutenção e confira um cartão com os comprovantes. Compare com a tela da locadora e com a impressão.


## Baixa de cobrança após encerramento
- A confirmação de cobrança existente aceita contrato encerrado ou finalizado, com escopo da locadora e preservação do comprovante. A baixa é idempotente para o mesmo registro e cancela lembretes pendentes da competência. Sem migração.
- Em homologação no Render, confirme o pagamento da cobrança de teste de R$ 900 do contrato encerrado. Confira status Pago e comprovante, permanência do contrato encerrado, redução de R$ 900 no saldo em aberto e aumento único de R$ 900 em Recebimentos.

## DATA-02 e KM-02
Em homologação, confira o contrato 54 no histórico e na impressão: vigência em 21/12, reserva e ativação alinhadas com a administração. Confira o filtro por 21/12. Para KM-02, use cenário de teste com base automática 0 e leitura 130.302; confira o aviso e somente o aluguel de R$ 700, inclusive com excedente habilitado no ambiente isolado. Repita com zero medido e leituras válidas.
- A impressão do contrato 54 em produção confirmou as datas dos registros e revelou diferença de três horas no rodapé “Gerado em”. A correção formata o instante de geração no fuso da locadora. Confira o rodapé numa nova impressão após publicar.
- O histórico do proprietário abre a impressão na mesma aba. No iPhone, confira “Baixar PDF”, salve ou abra o arquivo e use “Voltar ao histórico”. Realize também o reteste da impressão no navegador de desktop.
- Para o FJV6H03, a base automática de 136.971 km e o envio de 149.050 km deixaram fora do cálculo a vistoria intermediária de 149.000 km. Confira “Base de KM a conferir” e valor de R$ 800,00 na prévia. Em ambiente isolado com excedente ligado, confirme que uma cobrança nova tem valor de R$ 800,00.

## Perguntas frequentes sobre manutenções na página Conheça
- A seção pública explica registro de serviços, avisos pelo WhatsApp, anexos e consulta pelo Portal do Proprietário.
- Teste local da página sem login confirmou as quatro perguntas e as três anteriores.
- No Render, abra as quatro perguntas de manutenção e confira as respostas.

## WhatsApp oficial na apresentação pública
- A página Conheça apresenta solicitações de KM, vistorias e lembretes de cobrança por WhatsApp, com uma pergunta frequente sobre o uso do número oficial.
- Teste local da página pública confirmou a abertura, o card e as perguntas frequentes. A validação no Render confirma o texto exibido após o deploy.
- Os links “Solicitar demonstração” no topo e no rodapé abrem um e-mail com o assunto preenchido. Em homologação, confira os dois links, o endereço visível no rodapé e a opção de WhatsApp quando configurada.

## Horário das solicitações de quilometragem
- A confirmação do motorista e o histórico da locadora convertem o horário UTC para o fuso configurado na locadora da solicitação.
- Teste local com duas locadoras (São Paulo e Manaus) aprovado nas duas telas, incluindo a mudança de data em solicitação pendente.
- Reteste no Render: confira o horário do envio na confirmação do motorista e em Quilometragens.

## Sessões persistentes dos portais
- Cada portal usa um cookie próprio e uma sessão revogável no banco, com validade de 30 dias renovada a cada uso. O primeiro acesso depois da atualização exige login para criar a sessão nesse formato.
- Sair encerra a sessão deste aparelho. Bloquear ou redefinir o acesso encerra todas as sessões da conta do portal. Os vínculos de contrato e veículo são conferidos pelos fluxos existentes.
- A tabela é criada pelo procedimento de inicialização existente. Antes de publicar, valide a criação da tabela no PostgreSQL de homologação.
- Homologação móvel: entre nos dois portais, feche e reabra cada app, depois repita após reiniciar o celular. Confirme Sair, bloqueio, redefinição de senha e persistência de sessão sem acesso a veículos fora do vínculo atual.

## Controle de troca de óleo na apresentação pública
- A página Conheça destaca o próximo serviço por quilometragem e os avisos automáticos pelo WhatsApp. Duas perguntas explicam o cadastro do plano e o aviso ao motorista vinculado.

## Lista de troca de óleo
- Em Manutenções → Troca de óleo, use os filtros de proprietário e situação separadamente ou em conjunto. Sem configuração inclui veículos com o controle desativado ou o plano incompleto.
- Teste local com duas locadoras cobriu os filtros, a configuração de um veículo e o retorno à lista. Em homologação, confirme que um veículo sai da lista filtrada após salvar os dados do plano.


## CNPJ da locadora
Em homologação, tente salvar texto livre como CNPJ e confirme a mensagem de erro. Preencha um CNPJ de teste válido e confirme o valor formatado. Esvazie o campo e confira que o cadastro aceita a ausência do documento.

## CAD-02 — CPF de motoristas
- Em homologação, tente cadastrar o mesmo CPF com e sem pontuação, pelo formulário e pela confirmação da CNH. Confira o redirecionamento ao cadastro existente e os vínculos com contrato e documentos.
- Na edição, tente trocar o CPF pelo de outro motorista da mesma locadora. Confira que a tentativa é recusada e que alterações nos outros campos de um cadastro antigo continuam possíveis.
- Em uma segunda locadora de teste, confirme que o mesmo CPF pode ser cadastrado. A homologação real e a validação de concorrência no PostgreSQL ficam pendentes.


## Quilometragem inicial no cadastro
Em homologação, confira que o cadastro manual e a confirmação de CRLV-e exigem a quilometragem atual. Em ambiente de teste, valide um veículo com zero explícito e outro com leitura positiva e confira o histórico Cadastro. Cadastros anteriores e a regra de cobrança de excedente permanecem fora desta alteração.

## Identidade dos aplicativos dos portais — 25/12/2026
- Base de código: 062c69a7484bde67a5b66604da2229d731dea0e5. O código atual já continha os quatro PNGs antigos e os manifestos; as imagens dos dois papéis eram idênticas. A tela de login do proprietário não declarava título/capacidade iOS; várias subpáginas não declaravam manifesto/touch icon. Não há confirmação da causa exata do ícone cinza em aparelho instalado.
- Nova identidade global por papel, com logotipo oficial, título curto, ícones versionados e include compartilhado. Preservados ID, start_url, scope, display, service worker, push e todos os fluxos existentes. Sem migração e sem alteração de regras de autorização.
- Testes locais isolados: quatro testes de manifesto, PNGs e templates, incluindo renderização de login dos dois papéis com dois tenants fictícios. Sintaxe JS do service worker existente conferida. Não houve teste com banco, push real ou aparelho físico.
- [ ] Em ambiente de homologação, verificar HTTP 200 dos manifestos e imagens, MIME e ausência de redirecionamentos.
- [ ] Safari/iOS: remover somente o atalho antigo, abrir a página principal de cada portal em HTTPS, adicionar à tela inicial e conferir logotipo, nome, abertura, login/sessão e push já existente. O Safari pode exigir nova instalação e novo consentimento de push.
- [ ] Chrome/Android: instalar os dois portais e conferir ícones distintos, nome, escopo, abertura, sessão e push.
- [ ] Validar acesso cruzado entre duas locadoras em homologação real, sem notificações reais nos testes automatizados.
- Reversão: reverter o commit da identidade, sem restaurar banco nem limpar sessões do servidor.

## Registro direto da troca de óleo — 25/12/2026 (candidata)
- O alerta do plano de óleo é uma entidade Veículo (`oil:<id>`), não um registro Maintenance. O atalho abre `/manutencoes?troca_oleo=<id>#maintenance-form`, valida tenant e plano e grava manutenção realizada no histórico, ou encaminha para a conclusão de uma troca ativa existente. Configurar plano permanece separado.
- Testes estáticos: compilação de app.py. Seis testes isolados da rota extraída, serviço de alertas e renderização Jinja com persistência/HTTP simulados e dois tenants fictícios (`tests/test_oil_shortcut.py`). Incluem isolamento, próxima troca, resolução de alerta, duplicidade, dados inválidos e reaproveitamento de agendamento; não exercitam Flask/SQLAlchemy ou WhatsApp reais.
- [ ] Homologar em banco isolado: alerta próximo/vencido, ação no controle de óleo e Manutenções, execução com KM efetivo, fechamento de agendamento existente, histórico/comprovante, próxima troca e alerta resolvido.
- [ ] Confirmar que não há novo aviso do ciclo encerrado após a próxima execução da automação; conferir separação entre locadoras, custo e responsabilidade financeira. Mensagens já entregues não são removidas.
- [ ] Verificar fluxo de manutenção comum e acesso móvel. Sem migração. Reversão pelo commit; preservar serviços registrados.


## Baixa manual semanal em lote — 25/12/2026
- Nova seleção em lote na tela Cobranças: filtro pelos proprietários da locadora (todos, individual ou sem vínculo), selecionar todos da página, total, confirmação e resultado por contrato. Até 100 itens por página/lote. O filtro não altera a tabela de histórico nem os repasses.
- Cobranças existentes preservam valores e comprovantes; contratos semanais sem cobrança geram a competência como paga pelas regras vigentes. Revalidação por tenant, contrato, motorista, veículo, proprietário, competência, valor e auditoria. Seleções assinadas para usuário/tenant, validade de 30 minutos e CSRF. Bloqueio de contrato e auditoria; uma transação por item; duplicidades, pagamentos já realizados e competências vinculadas a repasse fechado são recusados. Nenhum envio de mensagem; lembretes pendentes da competência são cancelados. Sem alteração de esquema.

### Checklist de homologação (pendente de ambiente com PostgreSQL)
- [ ] Dois tenants com proprietários distintos: checar filtro, vínculos, seleção individual e todos da página; negar token de outro tenant/usuário.
- [ ] Confirmar lote misto, total, baixa existente com comprovante, nova cobrança, histórico, repasse não alterado e lembretes cancelados.
- [ ] Repetir confirmação, alterar valor/vínculo entre seleção e confirmação, concorrer com cron e verificar duplicidades; teste acima de 100 itens.
- [x] Testes de integração HTTP/ORM e assinatura reais com SQLite temporário e dois tenants fictícios, sem rede externa ou produção. Concorrência PostgreSQL pendente: o ambiente não permite abrir o socket Unix do pgserver.
- [ ] Executar `FF_TEST_LOCAL_PG=1 python tests/test_baixa_manual_lote.py` em ambiente com PostgreSQL temporário habilitado para validar o bloqueio concorrente antes da homologação real.


## Cobranças — competência retroativa (29/12/2026)
- Cobranças > Baixa manual: selecione uma data da competência ou Semana anterior; a semana atual é padrão. Seleção, confirmação, paginação e ações individuais mantêm a competência. Período semanal de segunda a domingo, inclusive virada do ano.
- A competência passada usa auditorias existentes sem recalcular valores. Para cobrança inexistente, exige vigência contratual comprovada e, se encerrado, evento de encerramento; usa o aluguel-base cadastrado para conferência, sem reconstruir excesso de KM histórico. Não há snapshot de valor para cobrança nunca gerada; divergências devem ser conferidas, não presumidas. Vínculo histórico de proprietário divergente bloqueia. 
- Data efetiva de recebimento é informada na confirmação (uma por lote); quando anterior à baixa, paid_at guarda data declarada com hora 00:00 e nota de que não há hora informada; closed_at/created_at registram execução real. Repasses continuam por data de recebimento, com regra vigente na competência. Nunca confirmar antes de receber. Nenhum WhatsApp enviado; cancela apenas lembretes da competência escolhida.
- Mantidos bloqueios, CSRF, tokens assinados, isolamento de tenants, prevenção de duplicidades e preservação de repasses fechados; sem migração.
- [x] SQLite temporário com duas locadoras fictícias: 12 testes aprovados, 1 concorrência PostgreSQL ignorado (socket Unix negado). Virada do ano e baixa retroativa cobertas.
- [ ] Homologação real: escolher semana anterior, conferir valores, registrar apenas recebimentos efetivos, verificar histórico, saldo, repasses e retorno ao filtro da semana anterior.

## Candidata — Multas e cauções (30/12/2026)
- [x] Modelos aditivos TrafficFine e DepositEvent, rotas autenticadas e contratos históricos, anexo privado, extrato e estorno não destrutivo.
- [x] Quitação ao órgão, recebimento do motorista, indicação e ressarcimento ao proprietário independentes; financeiro semanal permanece inalterado.
- [x] Testes HTTP/ORM locais (SQLite, duas locadoras, portais, anexos, duplicidade, estorno, saldo e cláusula restritiva); sem mensagens reais.
- [ ] Revisar concorrência no PostgreSQL, OCR de documento real, layout móvel, histórico real e evidência no ambiente de homologação. Não há integração SENATRAN, correção de cadastro/vínculo de multa ou quitação parcial. Não publicar automaticamente.

### Candidata — ajustes em repasses (30/12/2026)
Tabela aditiva owner_settlement_adjustment, criada no startup existente, incluída no backup. Registros imutáveis, vinculados à linha do snapshot; débito negativo, crédito positivo, estorno por registro inverso. Escrita exclusiva admin, CSRF, bloqueio tenant e referência documental única; débito de multa exige quitação comprovada e não pode coexistir com abatimento/cobrança do motorista. Responsabilidade e autorização são declaradas, sem inferência de cláusula. Descontos limitados ao saldo, incluindo pagamentos específicos da linha. O portal e PDF exibem bruto, líquido, movimentações e saldo; comprovantes privados. Não modifica snapshots, aluguéis, caução ou pagamentos existentes. Caução fica no fluxo próprio; vínculo genérico e conciliação bancária automatizada não implementados. Testes SQLite isolados passaram; PostgreSQL local impedido por socket; homologação real e confirmação da produção pendentes.

### Identificação do veículo no Portal do Proprietário — Meus repasses
Placa em destaque e marca/modelo abaixo; a tabela mantém três colunas para leitura móvel e explicita bruto quando há ajuste. Demonstrativo PDF usa a mesma identificação. Modelo salvo nos novos snapshots; nos antigos, consulta exclusivamente as auditorias vinculadas ao fechamento e correspondentes à placa, ou o cadastro atual do mesmo proprietário/tenant e placa, explicitamente sinalizado. Sem alteração financeira, regravação de snapshots ou migração. Teste HTTP/SQLite em dois tenants aprovado; conferir visualmente no iPhone após publicação. Candidata ainda depende de validação PostgreSQL do fluxo de ajustes.


## OCR de notificações de trânsito — 30/12/2026
- `services/fine_ocr.py` extrai campos explicitamente rotulados de notificações, inclusive rótulos concatenados de PDFs digitais SENATRAN. `document_reader.py` usa a camada textual primeiro e OCR genérico da primeira página como fallback, sem recortes de CNH. `fine_new` propõe valores apenas em campos vazios; placa com correspondência única na locadora; não presume data de vencimento, contrato ou quitação. O formulário exige conferência e nova seleção do anexo antes do cadastro. Sem migração, gravação na prévia ou alteração financeira.
- Testes: sete casos do parser e três testes HTTP/ORM (incluindo PDF sintético, duas locadoras, preservação de entradas, cadastro explícito e regressão multas/cauções) aprovados em SQLite e PostgreSQL temporário. Texto fornecido pelo usuário reproduzido localmente, sem persistir dados pessoais em testes ou código.
- [ ] Homologar a notificação original em produção: placa, órgão, AIT, data/hora, valor, descrição e prazo de indicação; vencimento ausente deve ficar vazio; anexar original e confirmar vínculo histórico somente após conferência. PDFs escaneados e outros layouts exigem reteste; campos não reconhecidos são manuais.

## Ocorrências contratuais — aluguel ajustado (31/12/2026, candidata)
- Cobranças > Ocorrências contratuais > Registrar ocorrência; contratos assinados, ativos, encerrados/finalizados conforme vigência. Manutenções concluídas têm atalho por veículo. Prévia assinada por usuário, recálculo no servidor, confirmação, comprovante opcional e histórico. Aluguel original preservado na memória de cálculo. Proporcionalidade por minuto (7 dias de 24h) ou valor fixo/percentual; não presume isenção nem regra contratual. Não altera assinatura, contrato, multas, caução, custos, pagamentos ou repasses fechados. Referência compartilhada com ajustes de repasse. Não usar mesma ocorrência com outra referência.
- [x] Cálculo Voyage 900 / 168h x 35h18 = desconto 189,11, aluguel 710,89; Siena 880 - 80 = 800; locação parcial 700 x 5/7 = 500.
- [x] Teste HTTP/ORM em SQLite temporário, duas locadoras fictícias: prévia, confirmação, cálculo, pagamento simulado, fechamento, PDF, comprovante, isolamento e recusa de sobreposição/duplicidade.
- [ ] CI PostgreSQL: testar concorrência, bloqueio e migração aditiva. Socket Unix indisponível no executor local.
- [ ] Homologar manualmente: processo de manutenção concluída, ocorrência de devolução e início, baixa em lote de competência retroativa, notificação não disparada, retorno do portal e PDF no iPhone. Validar que os percentuais são os da regra histórica e a ocorrência não entra como custo ou desconto direto no repasse.
- Limites: somente cobrança criada pelo novo módulo pode receber ajustes adicionais antes da emissão/baixa; cobrança já emitida, reaberta, paga ou vinculada a fechamento é protegida. Isenção integral, estorno de ocorrência, lançamento informativo sem efeito financeiro e ajustes de aluguéis já pagos ficam fora desta etapa. Não presume reembolso de despesas nem aplica ajustes automaticamente ao concluir manutenção.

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

## Atualização do manual do usuário — 31/12/2026
- Manual pesquisável, Word, PDF e texto alinhados às rotinas recentes; exemplos fictícios, distinção entre recebimento bruto e repasse líquido, registro informativo e ajuste financeiro explícito. Conferência documental e renderização PDF realizadas; homologação da navegação e downloads na interface permanece a cargo do piloto. Sem migração, mudança de regras ou envio automático.

## Indicadores de paralisação no portal — 01/01/2027
- A visão realizada soma à participação calculada sobre a baixa apenas descontos DOWN vinculados à cobrança, tenant, proprietário histórico e fechamento, sem estorno/cancelamento, no intervalo de billing_date. Retificações RECT já alteram a baixa; não somar novamente. O bruto recebido, previsão, snapshots, custos de oficina e transferências não mudam. Outras naturezas continuam em Meus repasses (evita tratar despesas/reembolsos como redução de aluguel).
- Testar valor 900 × 82% = 738; ocorrência informativa não altera; aplicar 710,89, cancelar retorna 738, substituir por 582,93; conferir total, gráfico, ranking, filtros e mês original, duas locadoras. Testar retificação 600 → 700 (574, não 656). Homologação no portal do aparelho pendente.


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


## Homologação em produção — 01/01/2027
- PR #55 publicado em main (d59cc154dac6175979ab0a89652c56e4b18776ae); Render live e login público confirmado. Usuário abriu portal e baixou demonstrativo. Semana retroativa 21–27/12: baixa 700, retificação para 458, participação 82% = 375,56; estorno integral do veículo incorreto anulou exatamente o recebimento e a participação. Bruto 8.338,76 – descontos 623,34 + créditos 109,11 = 7.824,53; transferido registrado 7.963,20, diferença provisória 138,67. Não é conciliação bancária.
- [x] Demonstrativo v1: tabela e cabeçalho reconciliados; data/hora e histórico; reemissão sem alteração baixada novamente, SHA-256 idêntico ao original e ao histórico exibido no portal.
- [x] Contrato novo de teste: início 01/01/2027, término 01/04/2027, PDF original, assinado e cópia com evidências completos; hashes do original e assinado calculados e iguais aos do certificado. Encerramento confirmado pelo operador, veículo disponível, ausente da lista de cobranças ativas; download dos documentos preservado inclusive pela Central de Documentos. Não comprova todos os modelos importados, links antigos ou notificações agendadas.
- [ ] GIW: aguardar confirmação do aluguel bruto contratual, valor realmente recebido, data e placa completa. Registrar pendência/vínculo conforme fluxo, sem inventar recebimento. Homologar inclusão no fechamento correto e nova emissão v2, histórico v1 intacto, saldo recalculado e idempotência.
- [ ] Revisar bloqueadores remanescentes antes de novo piloto: links antigos após encerramento, crédito de contrato encerrado, WhatsApp e cron, KM, isolamento e acesso em múltiplos dispositivos. Não presumir validação pelo teste do PDF.
- Manual e base de conhecimento: incremento documental em revisão, sem alteração de regra de negócio.


## Assistente — homologação do conteúdo pós-repasse (01/01/2027)
- PR #56 publicado (a9154a5c); download do manual PDF em produção conferido pelo usuário: 17 páginas, hash Git igual ao arquivo publicado.
- Teste do assistente reprovado: “como registro uma ocorrência relativa a um repasse já realizado” orientou a criar cobrança pendente. Causa reproduzida: parser descartava parágrafos depois da primeira linha em branco e a busca selecionava ocorrência pré-baixa.
- Correção candidata: recuperação integral de seções, intenções distintas para pré-baixa/pós-repasse, retificação, ajuste, estorno, relançamento, baixa retroativa e versões do PDF; orientação explícita para perguntar o motivo quando ambíguo, sem criar nova cobrança. Tópicos administrativos continuam fora da ajuda pública. Sem alteração de motor financeiro, banco ou transferências.
- Testes locais do roteador e contexto (sem chamar IA ou banco), compilação Python e sincronização das duas bases. CI executa o teste do assistente junto às demais regressões. Reteste real da resposta do modelo após publicação permanece pendente.
- CI inicial identificou colisão de intenções do tópico retroativo com a baixa em lote, na pergunta "Como processo a semana anterior?". Consolidado o conteúdo retroativo em DAR BAIXA EM COBRANÇA e preservados vencimento semanal e lembretes de KM. Regressões locais adicionais aprovadas; nova CI necessária.

## Assistente — respostas completas e fases da cobrança (01/01/2027)
- PR #57 publicado (df46c04e9700de7b47abda88c96ca1c8ef09da04). Reteste real: a orientação pós-repasse recuperou o assunto correto, mas duas respostas terminaram no meio da frase; a pergunta sobre manutenção também confundiu repasse pendente com cobrança pendente.
- Candidata: limite autenticado de 600 para 1.500 tokens de saída; descartar respostas com estado incompleto, repetir uma única vez com instrução mais concisa quando o limite de tokens for atingido. Se não houver texto completo, apresentar erro de geração e opção de suporte. Ajuda pública mantém limite e uma única chamada por reserva, sem exibir fragmentos explicitamente incompletos.
- Base distingue aluguel pendente elegível antes da baixa, cobrança paga sem repasse e repasse realizado; retificar bruto somente por erro do recebido original. Ajuste de paralisação pós-repasse exige registro de repasse, responsabilidade, autorização e ausência de duplicidade.
- [x] Testes locais: 14 testes de roteamento e geração com API simulada, compilação de app.py, bases idênticas. Nenhuma chamada real ao modelo nem alteração de dados, caixa, permissões ou cálculo.
- [ ] CI em PostgreSQL isolado; após publicação, repetir as duas perguntas originais e a pergunta sobre cobrança paga sem repasse, validar conclusão das respostas, rótulos e ausência de orientação de cobrança duplicada. 
