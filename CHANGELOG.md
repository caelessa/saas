# Changelog

## Solicitações de KM vinculadas ao contrato
- O link público exige o contrato original em estado Assinado ou Ativo, da mesma locadora, veículo e motorista. Links encerrados, cancelados ou sem vínculo respondem 410 sem registrar leitura ou foto. Solicitações avulsas não geram novos links; o KM manual administrativo não foi alterado. Sem migração.
- Checklist: validar abertura com contrato ativo, recusa de GET/POST após encerramento, cancelamento e vínculo de outra locadora. Não envia mensagens reais nos testes automatizados.

## Contratos retroativos e vigência no PDF — 01/01/2027 (candidata)
- A baixa manual histórica passa a considerar a vigência civil declarada, não o instante posterior de assinatura/ativação. Contratos ativos/assinados e encerrados com evento continuam sujeitos às verificações existentes de vínculo, proprietário histórico, duplicidade e fechamento. Novo lançamento anterior à assinatura com outro contrato comprovadamente vigente no veículo na data da cobrança é bloqueado. Nenhum pagamento automático, nenhuma alteração de assinatura, snapshot ou migração; data efetiva do recebimento permanece obrigatória e define o período do repasse. Diagnóstico por número de contrato, placa e motivo.
- Novos contratos validam início/término, congelam a vigência no texto oficial antes de gerar o PDF e reconhecem marcadores de data com espaços, aliases e lacunas explícitas de data em minutas. Datas literais e formatos não reconhecidos de cláusulas não são reescritos; conferir a minuta. A data de assinatura deixa de ser presumida pela vigência; o comprovante de assinatura própria registra a data/hora real inclusive quando há assinatura visual no modelo. Evidências de contratos anteriores mostram vigência cadastral, com ressalva explícita; PDFs já armazenados, hashes e assinaturas não são regravados. Se houver lacuna no original assinado, retificação/nova assinatura deve ser tratada separadamente.
- Testes locais: 2 testes de PDF/validade, 5 de evidências e geração HTTP/ORM, 14 testes de baixa manual/repasse em SQLite temporário com dois tenants fictícios; concorrência PostgreSQL local não executada (socket Unix bloqueado). CI PostgreSQL necessário antes da publicação. Sem mensagens reais ou acesso a banco de produção.
- [ ] Homologação: contrato com vigência em 21/12/2026, cadastrado/ativado em 01/01/2027, aluguel 700: semana 14/12 inelegível, 21/12 e 28/12 elegíveis. Conferir valor e data efetiva antes de baixar; somente se pagamento ocorreu em 21–27/12 deve aparecer nesse repasse. Conferir fechamento/reabertura ou complemento segundo fluxo existente, repetição sem duplicidade, isolamento e ausência de envio.
- [ ] Gerar novo contrato de teste e conferir início, término e data real da assinatura no PDF original, assinado e cópia com evidências. Verificar cláusulas do modelo importado, hashes originais dos contratos antigos, incluindo o contrato usado na homologação. Reversão por commit, sem restaurar dados.


## Portal do proprietário — 01/01/2027
- Indicadores realizados (participação, resultado, evolução mensal, ranking ROI e relatório) passam a considerar ajustes financeiros de paralisação pós-repasse confirmados na competência original. Cancelamentos restauram o valor anterior. Retificações já refletidas na baixa não são somadas duas vezes; previsão contratual, demais ajustes do fechamento e transferências permanecem distintos.

## Manual do usuário — 31/12/2026
- Sincronizadas as versões pesquisável, Word, PDF e texto; acrescentados procedimentos homologados e explicações sobre baixa, multas, caução, ocorrências, repasses, retificações, paralisações, estornos e salvamento móvel. Sem alterações de dados ou lógica.

## Multas e cauções — candidata 30/12/2026
- Cadastro por veículo e auto com revisão do contrato histórico, anexos, prévia OCR, indicação, recebimento e quitação independentes. Extrato de caução por contrato com saldo efetivo, abatimentos, devoluções e estornos; ressarcimento separado ao proprietário. Portais com controle por vínculo. Duas novas tabelas, sem alterar cobranças e repasses anteriores.

## Baixa manual semanal em lote — 25/12/2026
- Nova seleção em lote na tela Cobranças: filtro pelos proprietários da locadora (todos, individual ou sem vínculo), selecionar todos da página, total, confirmação e resultado por contrato. Até 100 itens por página/lote. O filtro não altera a tabela de histórico nem os repasses.
- Cobranças existentes preservam valores e comprovantes; contratos semanais sem cobrança geram a competência como paga pelas regras vigentes. Revalidação por tenant, contrato, motorista, veículo, proprietário, competência, valor e auditoria. Seleções assinadas para usuário/tenant, validade de 30 minutos e CSRF. Bloqueio de contrato e auditoria; uma transação por item; duplicidades, pagamentos já realizados e competências vinculadas a repasse fechado são recusados. Nenhum envio de mensagem; lembretes pendentes da competência são cancelados. Sem alteração de esquema.

## Registro direto da troca de óleo — 25/12/2026
- Alertas de óleo e controle de óleo passam a oferecer “Registrar troca de óleo”. O módulo Manutenções exibe também os alertas do plano de óleo, sem simular um agendamento. O atalho registra a execução com veículo pré-selecionado, KM efetivo e data, reaproveita agendamento ativo quando houver e recalcula a próxima troca pelo intervalo configurado. Sem migração ou alteração das regras de notificações.

## Identidade dos aplicativos dos portais — 25/12/2026
- Ícones próprios do Proprietário e Motorista a partir do logotipo oficial; Apple Touch Icon de 180 px e ícones de manifesto de 192/512 px. Metadados compartilhados nas páginas dos dois portais, nomes curtos distintos e URLs versionadas. IDs e escopos preservados. Nenhuma mudança no banco, sessões ou push.

## Veículos alugados no Portal do Proprietário
- O painel mostra quantos veículos da seleção atual estão com status Alugado.

## Aluguel semanal no simulador de rentabilidade
- Veículos alugados com contrato e regra de participação vigentes sugerem a parcela semanal do proprietário, inclusive antes da primeira baixa. O valor pode ser ajustado na simulação.

## Sessões dos portais do motorista e do proprietário
- O acesso permanece ativo por 30 dias de inatividade. Sair encerra a sessão do aparelho, e bloquear o acesso ou alterar a senha encerra as sessões daquele acesso.

## Download do histórico do veículo no Portal do Proprietário
- O relatório abre na mesma aba, oferece retorno ao histórico e baixa um PDF gerado pelo Frota Fácil. A versão para impressão no navegador continua disponível.

## Horário de geração do histórico impresso
- O rodapé da impressão no Portal do Proprietário mostra o horário de geração no fuso da locadora.

## Conferência de KM após substituição da leitura de vistoria
- Se um envio por link substituiu a leitura de uma vistoria intermediária e o excedente depende de uma base automática, a prévia sinaliza “Base de KM a conferir”. Novas cobranças usam somente o aluguel.

## Contato por e-mail na página Conheça
- O botão “Solicitar demonstração” no topo e o atalho com o mesmo nome no rodapé abrem um e-mail. O endereço fica visível no rodapé e o WhatsApp continua disponível quando configurado.

## Quilometragem obrigatória no cadastro de veículo
- O cadastro manual e a confirmação de CRLV-e exigem a leitura atual do painel. Zero informado explicitamente é aceito. Campo vazio não gera leitura no histórico.

## Validação do CNPJ da locadora
- O cadastro confere formato e dígitos verificadores de CNPJs numéricos e alfanuméricos antes de salvar. O campo é opcional.

## Validação do CPF de motoristas
- Cadastro manual, confirmação da CNH e alteração de CPF validam os dígitos verificadores e impedem duplicidade na mesma locadora, com ou sem pontuação.

## Apresentação da plataforma Frota Fácil
- A página Conheça apresenta o Frota Fácil como plataforma de gestão e destaca o assistente de IA.

## Controle de troca de óleo por proprietário
- Manutenções ganha uma tela própria para conferir e configurar as trocas de óleo, com filtros combináveis por proprietário e veículos sem configuração.

## Controle de troca de óleo na página Conheça
- A apresentação destaca o controle de troca de óleo por veículo. A FAQ explica como definir o intervalo e configurar avisos automáticos pelo WhatsApp.

## Homologação de datas do portal e KM excedente
- O histórico do proprietário usa a data civil de início do contrato e corrige o fuso dos eventos de status do veículo, inclusive na impressão.
- Uma base de KM zerada gerada automaticamente fica pendente de conferência. A geração de novas cobranças usa apenas o aluguel até haver duas leituras válidas. Zero de uma leitura real continua elegível.

## Relatório do veículo no Portal do Proprietário
- A participação sobre cobranças baixadas usa o mesmo rótulo do resumo do portal. O relatório oferece acesso ao extrato de repasses.

## Horário das solicitações de quilometragem
- A confirmação do motorista e o histórico da locadora exibem a data e o horário no fuso da locadora. Os horários continuam armazenados em UTC.

## WhatsApp oficial na página Conheça
- A apresentação destaca o número oficial, as mensagens automáticas e o acompanhamento dos envios pela locadora.

## Perguntas frequentes sobre manutenções
- A página Conheça explica o registro de manutenções, os avisos ao motorista por WhatsApp, os comprovantes de serviços e peças e a consulta pelo Portal do Proprietário.

## Baixa de cobrança após encerramento
- A locadora pode confirmar o pagamento de uma cobrança já registrada após encerrar o contrato. A baixa usa o registro original, preserva o comprovante e mantém o contrato encerrado.

## Histórico de manutenção no Portal do Proprietário
- A manutenção aparece na data cadastrada, sem deslocamento de fuso. A conclusão correspondente é apresentada no mesmo cartão da manutenção, com os comprovantes. Também são reconhecidas ocorrências legadas com vírgula antes do custo.

## Horário dos alertas operacionais
- O disparo automático de alertas, incluindo troca de óleo, respeita a janela no fuso da locadora tanto no processamento periódico quanto no recálculo imediato. O horário pode ser configurado em Automações.

## Investimento nas premissas do simulador de ROI
- A tela de investimento abre a simulação com o veículo selecionado. Aquisição e mercado preenchem a projeção, que também exibe a data de aquisição, entrada, financiamento e saldo devedor cadastrados.
- Aquisição e mercado cadastrados são fixos na simulação. Preencha apenas os valores em falta, inclusive na visão de frota. A projeção fica disponível quando esses valores estão completos.
- A referência de patrimônio líquido atual subtrai o saldo devedor do valor de mercado. Os ajustes feitos na simulação são temporários.

## Data da consulta de repasses
- Repasses mantém a data escolhida no campo de consulta. Ao editar os filtros, a apuração anterior fica oculta até consultar novamente, evitando fechar ou exportar outro período por engano.

## Repasses por veículo
- Após o fim do período, selecione os veículos com cobranças baixadas e feche apenas os marcados. Veículos elegíveis deixados de fora podem entrar em um fechamento complementar do mesmo período.
- O pagamento pode ser associado a uma placa do fechamento ou registrado no saldo geral. Os fechamentos e pagamentos existentes são preservados.

## Valores a receber
- Finanças mostra o saldo atual das cobranças registradas em aberto, com separação entre vencidas, a vencer e sem vencimento definido. Comprovantes em análise permanecem em aberto até a baixa.
- Uma cobrança paga prevalece sobre registros antigos da mesma competência. O filtro de datas continua controlando a visão de caixa.

## Recebimentos no Dashboard Visual
- A tela inicial mostra os últimos seis meses em barras, com as baixas de aluguel pela data de pagamento. O link para Finanças leva ao mesmo intervalo. O gráfico permanece visível sem baixas e tem um atalho em Acompanhamento.
- O cálculo mensal é compartilhado com a visão de caixa e mantém a deduplicação por contrato e competência.

## Financeiro da locadora
- O menu Finanças abre a visão de caixa, com baixas de aluguel por data de pagamento, repasses efetivamente registrados, saldo antes de despesas e evolução mensal.
- Custos de manutenção concluída atribuídos à locadora aparecem em um indicador separado. Cobranças pagas da competência sem data de baixa geram um aviso.
- A análise por competência e por veículo permanece acessível. Pagamentos duplicados por contrato e competência usam a auditoria paga mais recente nas duas visões.

## Painel visual da locadora
- A tela inicial mostra a situação da frota em uma barra segmentada, com contagens por status e atalhos para os módulos da locadora.
- O acompanhamento reúne alertas, contratos em andamento, motoristas e cobranças semanais que vencem hoje, quando presentes.
- Os dados vêm dos indicadores existentes do Dashboard. A lista de veículos recentes e os detalhes dos alertas continuam na tela.

## Central de Ajuda unificada
- O botão no topo abre a página com tutoriais rápidos, manual, assistente de IA e suporte. O atalho duplicado do menu lateral foi retirado.
- O botão Como usar continua trazendo orientação sobre a tela aberta. Os tutoriais de quilometragem e vistoria foram atualizados para os fluxos atuais.

## Pausa no cadastro público de locadoras
- Os links de cadastro ficam ocultos no login e na página de apresentação. O formulário direto informa que o cadastro está pausado e o servidor recusa a criação de conta.
- O login das contas existentes continua disponível. Para retomar o cadastro público, defina `FROTA_FACIL_CADASTRO_PUBLICO=1` no Render.

## Troca de senha e bloqueio de contas de locadoras
- Em Configurações, cada usuário pode trocar a própria senha após confirmar a atual. Os outros dispositivos precisam entrar novamente.
- No primeiro deploy desta versão, as sessões antigas de locadoras expiram. Uma conta desativada pela remoção do hash de senha deixa de autenticar e perde suas sessões. O cadastro da conta e os vínculos com seus registros são preservados.
- Verificação antes de publicar: trocar a senha com dois navegadores conectados e confirmar que o navegador que fez a troca continua na conta, o outro volta ao login e uma segunda locadora segue conectada. Testar o bloqueio com uma conta de teste.
- Validação local com SQLite: troca de senha, rejeição de sessão antiga, bloqueio de conta e continuidade do acesso de outra locadora. A validação no Render e no Neon fica para a implantação.

## Calendário de repasses por locadora
- Configurações permite escolher o dia de início da apuração e o dia previsto para pagar. Mudanças entram no próximo período e preservam o histórico. Repasses e Portal do Proprietário exibem as datas correspondentes.
- O primeiro período pode ser curto ao trocar o dia de início. A apuração, a previsão e o fechamento usam o intervalo efetivo. O dia previsto continua informativo e o registro de pagamentos permanece manual.

## Seleção de assuntos na ajuda por IA
- Os dois assistentes escolhem um tópico pela pergunta antes de enviar o conteúdo à IA. Os procedimentos de outros fluxos não entram na resposta. Perguntas vagas pedem a indicação da tarefa.
- A ajuda pública oferece orientações revisadas também sobre cadastro de motoristas, CRLV em lote, convite do proprietário, repasses, simulador e demonstração. As rotas de suporte e as ações da conta continuam fora do assistente público.
- O manual segue disponível em Ajuda. As respostas usam a base revisada para evitar misturar orientações de capítulos diferentes.

## Ajuda para solicitação de quilometragem
- Perguntas sobre envio de KM consultam primeiro o fluxo de Quilometragens e ficam livres de instruções de cobrança. Perguntas explícitas sobre KM excedente continuam encontrando a seção Cobranças.

## Ajuda pública sobre modelos de contrato
- O assistente público explica como preparar um modelo reutilizável usando um contrato preenchido em DOCX ou PDF e diferencia essa operação da geração de um contrato com modelo existente.

## Revisão da base de conhecimento
- Base e manual em texto revistos contra os fluxos atuais de cadastros, contratos, portais, cobranças, KM, vistorias, manutenção, documentos, repasses, WhatsApp e ajuda.
- Orientações repetidas e notas antigas de implantação retiradas das fontes consultadas pelo assistente. As versões da raiz e de static foram sincronizadas.

## Ajuda para cadastro de veículos
- A base e o manual em texto descrevem os dois caminhos da tela Veículos: leitura por OCR à esquerda e formulário manual à direita no computador. O assistente usa os nomes reais das seções e dos botões.

## Correção da cota do assistente público
- A reserva usa o registro retornado pelo banco para confirmar a chamada. O assistente só informa cota esgotada quando o contador não pode mais avançar no dia.

## Apresentação e assistente público
- A página de apresentação fica em `/conheca`, acessível da tela de login. A navegação da locadora continua em `/entrar`.
- O assistente público usa seções selecionadas da base de conhecimento e a chave `OPENAI_API_KEY`. Por padrão usa `gpt-4.1-mini`. Para escolher outro modelo, configure `FF_PUBLIC_HELP_MODEL`.
- O limite global é de 40 chamadas por dia no horário de São Paulo, ajustável por `FF_PUBLIC_HELP_DAILY_LIMIT`. O valor 0 desativa o assistente público. O contador reutiliza SystemSetting e não guarda perguntas.
- Configure `FF_DEMO_WHATSAPP` com o número comercial para mostrar Solicitar demonstração. A página oferece Criar conta enquanto o contato não estiver configurado.
- Checklist de homologação: acessar sem login, abrir Entrar, perguntar sobre KM, conferir o botão de demonstração e verificar a apresentação no celular.

## Envio de links dos portais pelas listas
- Motoristas e Proprietários permitem enviar ou reenviar o link do portal pela linha do cadastro. A confirmação mostra nome e WhatsApp, e o retorno preserva a busca.
- Checklist de homologação: enviar os dois convites para números de teste, confirmar o recebimento e abrir os links. Conferir o reenvio depois da ativação sem redefinir a senha.

## Solicitação de KM pela tela de Quilometragens
- A tela de Quilometragens permite escolher o veículo e enviar a solicitação de KM por WhatsApp. Usa o motorista do contrato ou permite seleção manual quando não houver vínculo.
- Checklist de homologação: enviar a um motorista de teste, abrir o link e conferir a leitura e a foto no histórico. Conferir também o envio pela tela de Veículos.

## RC 2.6B.3.2 — WhatsApp central
- Revisão do PR 1. Fila de cobrança e KM revalidada, itens históricos ambíguos preservados para revisão e lembretes válidos até o horário da manutenção. Testes de atraso, concorrência e vencimentos.
- Catálogo por finalidade e domínio HTTPS configurável. Diagnósticos em Integrações, Automações e administração.
- KM manual e automático, vistoria por fotos, agendamento e lembrete de manutenção, alertas de óleo e variantes de cobrança.
- Proteções de fila, concorrência, histórico e reenvio. Validação de respostas e estados de entrega com Meta simulada.
- Sem mudança de esquema ou cron. Consultar docs/RC_2_6B_3_2_WHATSAPP.md antes da homologação ou reversão.

## 0.9.2A — Contratos: numeração, status e auditoria
- Número único no padrão `CTR-AAAA-000001`.
- Status: Rascunho, Gerado, Assinado e Cancelado.
- Registro do usuário e data de criação.
- Histórico de eventos por contrato.
- Serviço `services/contract_service.py`.
- Migração automática e numeração de contratos antigos.
- Telas de lista e detalhes atualizadas.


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

## RC 2.6B.1 — parcial
- Normalização do status na previsão de repasses e diagnósticos de elegibilidade. Ver docs/RC_2_6B_STATUS.md.

## RC 2.6B.1 — classificação de manutenção
- Classificação financeira e edição de registros concluídos; exclusão de custos próprios da locadora do ROI do proprietário. Reembolso automático pendente.


## RC 2.6B.2 — visualizador dos portais
- CRLV do motorista, comprovantes de manutenção e repasse do proprietário: diálogo local com Voltar, Fechar e Baixar, mantendo página e filtros. URLs existentes e autorização por tenant/proprietário/motorista preservadas. Repasse aceita visualizar=1 somente após autorização, com MIME permitido; download original permanece.
- Iframe sandbox; PDF nativo no iOS pode mostrar apenas primeira página ou não carregar; download disponível. Não inclui impressão do histórico, contratos ou fotos sem links de visualização nos portais atuais.
- Testes estáticos: compilação Python, parsing Jinja e sintaxe JS. Homologação real pendente: iPhone PWA, Android, desktop, PDF multipágina, imagem, download, retorno com filtros e acesso cruzado negado.
- Usuário homologou previsão assinada/ativa, término e classificação financeira. Desconto de adiantamentos, WhatsApp central, automações, suporte e custos continuam pendentes.

### RC 2.6B.3 — piloto WhatsApp central
Ver docs/RC_2_6B_3_WHATSAPP.md para configuração, limitações e testes. RC 2.6B.2 validada no iPhone nos dois portais.


## RC 2.6B.3.1 — candidata
Ver docs/RC_2_6B_3_1_WHATSAPP.md. Correção de locadora sem integração individual, modos administrativos e consulta Meta. Homologação real pendente.


## Cobranças — competência retroativa (29/12/2026)
- Cobranças > Baixa manual: selecione uma data da competência ou Semana anterior; a semana atual é padrão. Seleção, confirmação, paginação e ações individuais mantêm a competência. Período semanal de segunda a domingo, inclusive virada do ano.
- A competência passada usa auditorias existentes sem recalcular valores. Para cobrança inexistente, exige vigência contratual comprovada e, se encerrado, evento de encerramento; usa o aluguel-base cadastrado para conferência, sem reconstruir excesso de KM histórico. Não há snapshot de valor para cobrança nunca gerada; divergências devem ser conferidas, não presumidas. Vínculo histórico de proprietário divergente bloqueia. 
- Data efetiva de recebimento é informada na confirmação (uma por lote); quando anterior à baixa, paid_at guarda data declarada com hora 00:00 e nota de que não há hora informada; closed_at/created_at registram execução real. Repasses continuam por data de recebimento, com regra vigente na competência. Nunca confirmar antes de receber. Nenhum WhatsApp enviado; cancela apenas lembretes da competência escolhida.
- Mantidos bloqueios, CSRF, tokens assinados, isolamento de tenants, prevenção de duplicidades e preservação de repasses fechados; sem migração.

## Ajustes de repasse — candidata 30/12/2026
- Registro documentado de débito/crédito por linha congelada, responsável, categoria, referência única, contrato opcional e multa vinculada. Estorno por contrapartida; limites líquidos; auditoria e isolamento. Portal, PDF e CSV líquido. Não altera cobranças, snapshots ou PIX. Caução mantém fluxo separado. Não há conciliação bancária automática; a referência e declaração cobrem duplicidade genérica, e a multa tem bloqueio bilateral.
- SQLite: cenários de ajuste, multa/caução e baixa manual passaram; concorrência PostgreSQL local bloqueada pela restrição de sockets. Candidata não publicada até validação.

## Portal do proprietário — identificação dos veículos nos repasses
- Coluna Veículo apresenta placa e marca/modelo em duas linhas; em telas estreitas mantém três colunas, com repasse líquido e bruto quando houver ajuste. PDF também inclui o modelo.
- Novos snapshots registram o modelo; históricos antigos são enriquecidos somente na leitura, por auditoria vinculada ou cadastro atual restrito ao mesmo tenant, proprietário e placa. Exibe a origem quando o cadastro atual é usado. Sem regravar snapshots, alterar valores ou migrar o banco.
- SQLite: teste de histórico, modelo congelado, cadastro atual, isolamento e PDF aprovado; homologação visual no iPhone pendente.


## OCR de notificações de trânsito — 30/12/2026
- `services/fine_ocr.py` extrai campos explicitamente rotulados de notificações, inclusive rótulos concatenados de PDFs digitais SENATRAN. `document_reader.py` usa a camada textual primeiro e OCR genérico da primeira página como fallback, sem recortes de CNH. `fine_new` propõe valores apenas em campos vazios; placa com correspondência única na locadora; não presume data de vencimento, contrato ou quitação. O formulário exige conferência e nova seleção do anexo antes do cadastro. Sem migração, gravação na prévia ou alteração financeira.
- Testes: sete casos do parser e três testes HTTP/ORM (incluindo PDF sintético, duas locadoras, preservação de entradas, cadastro explícito e regressão multas/cauções) aprovados em SQLite e PostgreSQL temporário. Texto fornecido pelo usuário reproduzido localmente, sem persistir dados pessoais em testes ou código.
- [ ] Homologar a notificação original em produção: placa, órgão, AIT, data/hora, valor, descrição e prazo de indicação; vencimento ausente deve ficar vazio; anexar original e confirmar vínculo histórico somente após conferência. PDFs escaneados e outros layouts exigem reteste; campos não reconhecidos são manuais.

## 31/12/2026 — Ocorrências contratuais (candidata)
- Cadastro administrativo de ajustes de aluguel antes da baixa: cálculo proporcional por minuto (semana de 10.080 minutos), valor fixo ou percentual; prévia assinada, referência única e vínculo opcional com manutenção concluída. Mantém contrato e valores de recebimento anteriores intactos. Não envia mensagens nem realiza pagamentos.
- Nova tabela aditiva `rental_occurrence` incluída no backup lógico. A cobrança criada fica pendente; o repasse usa o valor efetivamente recebido e congela a memória do aluguel ajustado, sem segundo desconto. Portal e PDF apresentam os detalhes e liberam comprovantes pelo vínculo congelado. Bloqueia alterações de cobranças emitidas, reabertas, pagas ou já fechadas.
- Base de conhecimento atualizada. Testes SQLite isolados e cálculo com dois tenants; PostgreSQL local bloqueado por socket, CI pendente. Homologação em produção não realizada.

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
- CI inicial identificou colisão de intenções do tópico retroativo com a baixa em lote. Base consolidada e regressões de semana anterior, vencimento semanal e lembretes de KM adicionadas; nova CI necessária.

## Assistente — respostas completas e triagem financeira (candidata, 01/01/2027)
- Evita exibir respostas explicitamente incompletas da IA; limite autenticado 1.500 tokens e uma tentativa adicional concisa se atingido o limite. Ajuda pública mantém orçamento e chamada única.
- Corrige orientação de desconto por horas de manutenção: cobrança pendente elegível, cobrança paga sem repasse e repasse realizado são fases distintas. Base e regressões atualizadas; motor financeiro intacto.
- Testes locais aprovados (14 testes com roteamento e API simulada, compilação e sincronização das bases); CI e homologação real pendentes.
