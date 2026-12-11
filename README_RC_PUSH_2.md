
## RC Push 2.0 — 11/12/2026
- Painel push recolhível no topo dos portais; status consultado no servidor por dispositivo e acesso.
- Teste de foto do painel no portal motorista: exige solicitação pendente existente, contrato ativo, sessão válida e mesmo tenant; abre o fluxo /km existente. Não cria solicitações nem envia automaticamente.
- Portal proprietário usa logo Frota Fácil; nome da locadora permanece como identificação. Motorista mantém marca cadastrada com fallback Frota Fácil. Ícones PWA atualizados.
- Manutenções ativas com data aparecem como agendadas, com horário cadastrado e oficina, também em pendências.
- Instalação global da minuta de terceiros desabilitada; contratos e modelos já cadastrados preservados. Novos clientes devem importar minuta própria.
- Sem alterações de regras financeiras, VAPID ou migração de banco.
- Homologar em ambiente de teste: push iOS/Windows/Android, clique com solicitação pendente e sem solicitação, acesso cruzado, status após recarregar, manutenção agendada e concluída, identidade em dois tenants, contratos existentes e financeiro.

Pacote incremental: extrair sobre a raiz do repositório atual, revisar diff e publicar. Não substituir o repositório inteiro. PDFs/DOCX antigos não foram regenerados.
