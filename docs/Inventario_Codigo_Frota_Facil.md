# Frota Fácil — Inventário estático do código
Base: commit 83dc439a8721e8c6612bf20451023c60c0bf4507. Linhas de app.py neste snapshot. Não representa o banco efetivo.

## Modelos e colunas declaradas

### Tenant (linha 151)
- `id`: `db.Integer`
- `nome`: `db.String(120)`
- `cnpj`: `db.String(18)`
- `ativo`: `db.Boolean`
- `conferir_km_motorista`: `db.Boolean`
- `cobrar_km_excedente`: `db.Boolean`
- `razao_social`: `db.String(180)`
- `nome_fantasia`: `db.String(150)`
- `inscricao_estadual`: `db.String(30)`
- `inscricao_municipal`: `db.String(30)`
- `telefone`: `db.String(30)`
- `email`: `db.String(150)`
- `responsavel_legal`: `db.String(150)`
- `logradouro`: `db.String(180)`
- `numero_endereco`: `db.String(30)`
- `complemento`: `db.String(100)`
- `bairro`: `db.String(100)`
- `cidade`: `db.String(100)`
- `uf`: `db.String(2)`
- `cep`: `db.String(10)`
- `logo_key`: `db.String(255)`
- `favicon_key`: `db.String(255)`
- `cor_primaria`: `db.String(7)`
- `cor_secundaria`: `db.String(7)`
- `timezone_name`: `db.String(80)`

### User (linha 154)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`, `db.ForeignKey('tenant.id')`
- `nome`: `db.String(100)`
- `email`: `db.String(120)`
- `senha`: `db.String(255)`
- `perfil`: `db.String(30)`

### Driver (linha 156)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `nome`: `db.String(150)`
- `cpf`: `db.String(14)`
- `rg`: `db.String(30)`
- `numero_cnh`: `db.String(20)`
- `categoria`: `db.String(5)`
- `data_nascimento`: `db.String(10)`
- `validade_cnh`: `db.String(10)`
- `telefone`: `db.String(30)`
- `telefone2`: `db.String(30)`
- `contato2_nome`: `db.String(150)`
- `contato2_parentesco`: `db.String(40)`
- `telefone3`: `db.String(30)`
- `contato3_nome`: `db.String(150)`
- `contato3_parentesco`: `db.String(40)`
- `email`: `db.String(120)`
- `endereco`: `db.String(250)`
- `logradouro`: `db.String(160)`
- `numero_endereco`: `db.String(20)`
- `complemento`: `db.String(100)`
- `bairro`: `db.String(100)`
- `cidade`: `db.String(100)`
- `uf`: `db.String(2)`
- `cep`: `db.String(10)`
- `status`: `db.String(30)`
- `criado_em`: `db.DateTime`

### Investor (linha 158)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `nome`: `db.String(150)`
- `cpf_cnpj`: `db.String(20)`
- `telefone`: `db.String(30)`
- `telefone2`: `db.String(30)`
- `contato2_nome`: `db.String(150)`
- `contato2_parentesco`: `db.String(40)`
- `telefone3`: `db.String(30)`
- `contato3_nome`: `db.String(150)`
- `contato3_parentesco`: `db.String(40)`
- `email`: `db.String(120)`
- `regra_repasse`: `db.String(30)`
- `observacoes`: `db.Text`

### InvestorAccess (linha 160)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `investor_id`: `db.Integer`, `db.ForeignKey('investor.id')`
- `email`: `db.String(150)`
- `senha`: `db.String(255)`
- `ativo`: `db.Boolean`
- `ultimo_acesso_em`: `db.DateTime`
- `criado_em`: `db.DateTime`

### DriverAccess (linha 172)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `driver_id`: `db.Integer`, `db.ForeignKey('driver.id')`
- `email`: `db.String(150)`
- `senha`: `db.String(255)`
- `ativo`: `db.Boolean`
- `ultimo_acesso_em`: `db.DateTime`
- `criado_em`: `db.DateTime`

### InvestorVehicleRule (linha 184)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `investor_id`: `db.Integer`, `db.ForeignKey('investor.id')`
- `vehicle_id`: `db.Integer`, `db.ForeignKey('vehicle.id')`
- `percentual_proprietario`: `db.Numeric(6, 2)`
- `percentual_locadora`: `db.Numeric(6, 2)`
- `vigencia_inicio`: `db.Date`
- `vigencia_fim`: `db.Date`
- `observacoes`: `db.Text`
- `criado_em`: `db.DateTime`

### VehicleInvestment (linha 199)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `investor_id`: `db.Integer`, `db.ForeignKey('investor.id')`
- `vehicle_id`: `db.Integer`, `db.ForeignKey('vehicle.id')`
- `data_aquisicao`: `db.Date`
- `valor_aquisicao`: `db.Numeric(14, 2)`
- `capital_proprio`: `db.Numeric(14, 2)`
- `valor_financiado`: `db.Numeric(14, 2)`
- `saldo_devedor`: `db.Numeric(14, 2)`
- `valor_mercado`: `db.Numeric(14, 2)`
- `criado_em`: `db.DateTime`
- `atualizado_em`: `db.DateTime`

### VehicleInvestmentHistory (linha 216)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `investor_id`: `db.Integer`, `db.ForeignKey('investor.id')`
- `vehicle_id`: `db.Integer`, `db.ForeignKey('vehicle.id')`
- `data_aquisicao`: `db.Date`
- `valor_aquisicao`: `db.Numeric(14, 2)`
- `capital_proprio`: `db.Numeric(14, 2)`
- `valor_financiado`: `db.Numeric(14, 2)`
- `saldo_devedor`: `db.Numeric(14, 2)`
- `valor_mercado`: `db.Numeric(14, 2)`
- `registrado_em`: `db.DateTime`

### Vehicle (linha 232)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `placa`: `db.String(10)`
- `renavam`: `db.String(20)`
- `chassi`: `db.String(30)`
- `marca_modelo`: `db.String(150)`
- `ano_fabricacao`: `db.String(4)`
- `ano_modelo`: `db.String(4)`
- `cor`: `db.String(30)`
- `combustivel`: `db.String(100)`
- `motorizacao`: `db.String(20)`
- `km_atual`: `db.Integer`
- `status`: `db.String(30)`
- `proprietario_legal`: `db.String(150)`
- `cpf_cnpj_proprietario`: `db.String(20)`
- `investor_id`: `db.Integer`, `db.ForeignKey('investor.id')`
- `valor_repasse`: `db.Numeric(12, 2)`
- `limite_km`: `db.Integer`
- `valor_km_excedente`: `db.Numeric(10, 2)`
- `rastreador_id`: `db.String(80)`
- `controlar_oleo`: `db.Boolean`
- `ultima_troca_oleo_km`: `db.Integer`
- `intervalo_oleo_km`: `db.Integer`
- `alerta_oleo_km`: `db.Integer`
- `current_driver_id`: `db.Integer`, `db.ForeignKey('driver.id')`
- `current_contract_id`: `db.Integer`, `db.ForeignKey('contract.id')`
- `status_changed_at`: `db.DateTime`
- `status_reason`: `db.String(255)`

### Odometer (linha 234)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `vehicle_id`: `db.Integer`, `db.ForeignKey('vehicle.id')`
- `contract_id`: `db.Integer`, `db.ForeignKey('contract.id')`
- `inspection_id`: `db.Integer`
- `km`: `db.Integer`
- `origem`: `db.String(40)`
- `data`: `db.DateTime`

### MileageRequest (linha 236)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `vehicle_id`: `db.Integer`, `db.ForeignKey('vehicle.id')`
- `driver_id`: `db.Integer`, `db.ForeignKey('driver.id')`
- `contract_id`: `db.Integer`, `db.ForeignKey('contract.id')`
- `fulfilled_by_inspection_id`: `db.Integer`
- `token`: `db.String(64)`
- `status`: `db.String(30)`
- `expires_at`: `db.DateTime`
- `sent_at`: `db.DateTime`
- `submitted_at`: `db.DateTime`
- `km`: `db.Integer`
- `previous_km`: `db.Integer`
- `photo`: `db.String(255)`
- `notes`: `db.Text`

### ContractTemplate (linha 238)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `nome`: `db.String(120)`
- `descricao`: `db.String(255)`
- `versao`: `db.Integer`
- `padrao`: `db.Boolean`
- `tipo_veiculo`: `db.String(30)`
- `possui_limite_km`: `db.Boolean`
- `conteudo`: `db.Text`
- `nome_original`: `db.String(255)`
- `arquivo_original`: `db.String(255)`
- `hash_original`: `db.String(64)`
- `preparado_em`: `db.DateTime`
- `gestora_nome`: `db.String(180)`
- `gestora_fantasia`: `db.String(120)`
- `gestora_cnpj`: `db.String(30)`
- `gestora_endereco`: `db.String(255)`
- `parceira_nome`: `db.String(180)`
- `parceira_cnpj`: `db.String(30)`
- `parceira_endereco`: `db.String(255)`
- `ativo`: `db.Boolean`

### Contract (linha 240)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `numero_contrato`: `db.String(30)`
- `driver_id`: `db.Integer`, `db.ForeignKey('driver.id')`
- `vehicle_id`: `db.Integer`, `db.ForeignKey('vehicle.id')`
- `template_id`: `db.Integer`, `db.ForeignKey('contract_template.id')`
- `template_nome`: `db.String(120)`
- `template_versao`: `db.Integer`
- `versao`: `db.Integer`
- `data_inicio`: `db.String(10)`
- `hora_inicio`: `db.String(5)`
- `data_fim`: `db.String(10)`
- `periodicidade`: `db.String(30)`
- `dia_vencimento`: `db.String(30)`
- `valor_locacao`: `db.Numeric(12, 2)`
- `caucao`: `db.Numeric(12, 2)`
- `franquia`: `db.Numeric(12, 2)`
- `limite_km`: `db.Integer`
- `valor_km_excedente`: `db.Numeric(10, 2)`
- `km_inicial`: `db.Integer`
- `multa_atraso_percentual`: `db.Numeric(6, 2)`
- `juros_mes_percentual`: `db.Numeric(6, 2)`
- `indice_correcao`: `db.String(30)`
- `prazo_bloqueio_horas`: `db.Integer`
- `multa_diaria`: `db.Numeric(12, 2)`
- `taxa_adm_multas_percentual`: `db.Numeric(6, 2)`
- `nacionalidade`: `db.String(60)`
- `estado_civil`: `db.String(60)`
- `profissao`: `db.String(100)`
- `cidade_assinatura`: `db.String(100)`
- `status`: `db.String(30)`
- `texto_final`: `db.Text`
- `criado_por_id`: `db.Integer`, `db.ForeignKey('user.id')`
- `criado_em`: `db.DateTime`
- `atualizado_em`: `db.DateTime`
- `assinado_em`: `db.DateTime`
- `assinatura_id`: `db.String(120)`
- `documento_id`: `db.Integer`, `db.ForeignKey('document.id')`
- `arquivo_pdf`: `db.String(255)`
- `hash_documento`: `db.String(64)`
- `arquivo_pdf_assinado`: `db.String(255)`
- `hash_documento_assinado`: `db.String(64)`
- `documento_assinado_id`: `db.Integer`
- `codigo_publico`: `db.String(24)`
- `enviado_whatsapp_em`: `db.DateTime`
- `visualizado_em`: `db.DateTime`
- `gerado_em`: `db.DateTime`
- `clicksign_envelope_id`: `db.String(80)`
- `clicksign_document_id`: `db.String(80)`
- `clicksign_signer_id`: `db.String(80)`
- `clicksign_status`: `db.String(30)`
- `clicksign_sent_at`: `db.DateTime`

### Signature (linha 298)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `contract_id`: `db.Integer`, `db.ForeignKey('contract.id')`
- `driver_id`: `db.Integer`, `db.ForeignKey('driver.id')`
- `status`: `db.String(30)`
- `signatario_nome`: `db.String(150)`
- `cpf_confirmado`: `db.String(14)`
- `arquivo_assinatura`: `db.String(255)`
- `hash_assinatura`: `db.String(64)`
- `hash_documento`: `db.String(64)`
- `ip`: `db.String(64)`
- `user_agent`: `db.Text`
- `aceite_texto`: `db.Text`
- `assinado_em`: `db.DateTime`

### ContractEvent (linha 316)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `contract_id`: `db.Integer`, `db.ForeignKey('contract.id')`
- `user_id`: `db.Integer`, `db.ForeignKey('user.id')`
- `evento`: `db.String(60)`
- `descricao`: `db.Text`
- `status_anterior`: `db.String(30)`
- `status_novo`: `db.String(30)`
- `criado_em`: `db.DateTime`

### VehicleEvent (linha 329)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `vehicle_id`: `db.Integer`, `db.ForeignKey('vehicle.id')`
- `contract_id`: `db.Integer`, `db.ForeignKey('contract.id')`
- `driver_id`: `db.Integer`, `db.ForeignKey('driver.id')`
- `user_id`: `db.Integer`, `db.ForeignKey('user.id')`
- `evento`: `db.String(60)`
- `descricao`: `db.Text`
- `status_anterior`: `db.String(30)`
- `status_novo`: `db.String(30)`
- `criado_em`: `db.DateTime`

### Document (linha 346)
- `exercicio_crlv`: `db.Integer`
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `tipo`: `db.String(40)`
- `entidade`: `db.String(30)`
- `entidade_id`: `db.Integer`
- `identificador`: `db.String(180)`
- `numero_documento`: `db.String(60)`
- `nome_original`: `db.String(255)`
- `arquivo`: `db.String(255)`
- `hash_sha256`: `db.String(64)`
- `status`: `db.String(20)`
- `versao`: `db.Integer`
- `criado_em`: `db.DateTime`

### Maintenance (linha 349)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `vehicle_id`: `db.Integer`, `db.ForeignKey('vehicle.id')`
- `tipo`: `db.String(100)`
- `data`: `db.String(10)`
- `km`: `db.Integer`
- `custo`: `db.Numeric(12, 2)`
- `proxima_km`: `db.Integer`
- `proxima_data`: `db.String(10)`
- `proxima_hora`: `db.String(5)`
- `alerta_km_antes`: `db.Integer`
- `alerta_dias_antes`: `db.Integer`
- `observacoes`: `db.Text`
- `status`: `db.String(20)`
- `oficina`: `db.String(160)`
- `notificar_motorista`: `db.Boolean`
- `lembrete_um_dia`: `db.Boolean`
- `notificacao_agendamento_id`: `db.Integer`
- `notificacao_lembrete_id`: `db.Integer`
- `concluida_em`: `db.DateTime`
- `concluida_por_id`: `db.Integer`, `db.ForeignKey('user.id')`

### Inspection (linha 351)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `vehicle_id`: `db.Integer`, `db.ForeignKey('vehicle.id')`
- `driver_id`: `db.Integer`, `db.ForeignKey('driver.id')`
- `contract_id`: `db.Integer`, `db.ForeignKey('contract.id')`
- `token`: `db.String(64)`
- `status`: `db.String(30)`
- `tipo_vistoria`: `db.String(20)`
- `requested_at`: `db.DateTime`
- `expires_at`: `db.DateTime`
- `started_at`: `db.DateTime`
- `submitted_at`: `db.DateTime`
- `video_key`: `db.String(255)`
- `video_mime`: `db.String(80)`
- `duration_seconds`: `db.Integer`
- `painel_photo_key`: `db.String(255)`
- `painel_photo_mime`: `db.String(80)`
- `front_photo_key`: `db.String(255)`
- `front_photo_mime`: `db.String(80)`
- `right_photo_key`: `db.String(255)`
- `right_photo_mime`: `db.String(80)`
- `rear_photo_key`: `db.String(255)`
- `rear_photo_mime`: `db.String(80)`
- `left_photo_key`: `db.String(255)`
- `left_photo_mime`: `db.String(80)`
- `km_informada`: `db.Integer`
- `brightness_avg`: `db.Numeric(8, 2)`
- `brightness_status`: `db.String(30)`
- `damage_analysis_status`: `db.String(30)`
- `damage_analysis_level`: `db.String(30)`
- `damage_analysis_summary`: `db.Text`
- `damage_analysis_at`: `db.DateTime`
- `notes`: `db.Text`

### InspectionAttempt (linha 389)
- `id`: `db.Integer`
- `inspection_id`: `db.Integer`, `db.ForeignKey('inspection.id')`
- `tenant_id`: `db.Integer`
- `video_key`: `db.String(255)`
- `video_mime`: `db.String(80)`
- `duration_seconds`: `db.Integer`
- `painel_photo_key`: `db.String(255)`
- `painel_photo_mime`: `db.String(80)`
- `km_informada`: `db.Integer`
- `brightness_avg`: `db.Numeric(8, 2)`
- `brightness_min`: `db.Numeric(8, 2)`
- `dark_ratio`: `db.Numeric(8, 4)`
- `submitted_at`: `db.DateTime`
- `decision`: `db.String(30)`
- `decision_notes`: `db.Text`
- `decided_at`: `db.DateTime`

### Alert (linha 440)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `titulo`: `db.String(150)`
- `mensagem`: `db.Text`
- `nivel`: `db.String(20)`
- `lido`: `db.Boolean`
- `criado_em`: `db.DateTime`
- `source_key`: `db.String(120)`
- `entidade`: `db.String(40)`
- `entidade_id`: `db.Integer`
- `action_url`: `db.String(255)`
- `atualizado_em`: `db.DateTime`
- `resolvido_em`: `db.DateTime`

### Integration (linha 442)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `tipo`: `db.String(40)`
- `ativo`: `db.Boolean`
- `configuracao`: `db.Text`

### MessageQueue (linha 445)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `channel`: `db.String(30)`
- `provider`: `db.String(40)`
- `recipient`: `db.String(40)`
- `recipient_name`: `db.String(150)`
- `message_type`: `db.String(50)`
- `body`: `db.Text`
- `template_name`: `db.String(120)`
- `template_parameters`: `db.Text`
- `related_entity`: `db.String(40)`
- `related_entity_id`: `db.Integer`
- `status`: `db.String(30)`
- `external_id`: `db.String(180)`
- `attempts`: `db.Integer`
- `error_message`: `db.Text`
- `scheduled_at`: `db.DateTime`
- `sent_at`: `db.DateTime`
- `created_at`: `db.DateTime`
- `updated_at`: `db.DateTime`

### MessageEvent (linha 467)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `message_id`: `db.Integer`, `db.ForeignKey('message_queue.id')`
- `event`: `db.String(40)`
- `description`: `db.Text`
- `created_at`: `db.DateTime`

### BillingAudit (linha 476)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `contract_id`: `db.Integer`
- `message_id`: `db.Integer`, `db.ForeignKey('message_queue.id')`
- `driver_name`: `db.String(150)`
- `vehicle_label`: `db.String(180)`
- `plate`: `db.String(20)`
- `billing_date`: `db.Date`
- `base_amount`: `db.Numeric(12, 2)`
- `km_period`: `db.Integer`
- `km_limit`: `db.Integer`
- `km_excess`: `db.Integer`
- `excess_rate`: `db.Numeric(12, 2)`
- `excess_amount`: `db.Numeric(12, 2)`
- `total_amount`: `db.Numeric(12, 2)`
- `body`: `db.Text`
- `template_name`: `db.String(120)`
- `provider`: `db.String(40)`
- `status`: `db.String(30)`
- `external_id`: `db.String(180)`
- `error_message`: `db.Text`
- `payment_status`: `db.String(20)`
- `paid_at`: `db.DateTime`
- `paid_by_id`: `db.Integer`, `db.ForeignKey('user.id')`
- `payment_method`: `db.String(50)`
- `payment_notes`: `db.Text`
- `reminder_count`: `db.Integer`
- `last_reminder_at`: `db.DateTime`
- `closed_at`: `db.DateTime`
- `receipt_token`: `db.String(64)`
- `receipt_key`: `db.String(255)`
- `receipt_name`: `db.String(255)`
- `receipt_mime`: `db.String(100)`
- `receipt_uploaded_at`: `db.DateTime`
- `created_at`: `db.DateTime`

### FrotaAdmin (linha 515)
- `id`: `db.Integer`
- `nome`: `db.String(120)`
- `email`: `db.String(150)`
- `senha`: `db.String(255)`
- `ativo`: `db.Boolean`
- `perfil`: `db.String(30)`
- `ultimo_acesso_em`: `db.DateTime`
- `criado_em`: `db.DateTime`

### SystemSetting (linha 526)
- `key`: `db.String(80)`
- `value`: `db.Text`
- `updated_at`: `db.DateTime`

### SupportTicket (linha 532)
- `id`: `db.Integer`
- `tenant_id`: `db.Integer`
- `user_id`: `db.Integer`, `db.ForeignKey('user.id')`
- `titulo`: `db.String(180)`
- `categoria`: `db.String(50)`
- `prioridade`: `db.String(20)`
- `descricao`: `db.Text`
- `pagina_origem`: `db.String(255)`
- `status`: `db.String(30)`
- `resposta`: `db.Text`
- `respondido_por_id`: `db.Integer`, `db.ForeignKey('user.id')`
- `respondido_por_admin_id`: `db.Integer`, `db.ForeignKey('frota_admin.id')`
- `respondido_por_nome`: `db.String(120)`
- `criado_em`: `db.DateTime`
- `atualizado_em`: `db.DateTime`
- `resolvido_em`: `db.DateTime`

## Rotas HTTP
| Linha | Rota | Função | Métodos declarados |
|---:|---|---|---|
| 1226 | `/sobre-a-empresa` | `sobre_a_empresa` | GET (padrão) |
| 1239 | `/criar-conta` | `criar_conta` | ['GET', 'POST'] |
| 1257 | `/entrar` | `entrar` | ['GET', 'POST'] |
| 1265 | `/sair` | `sair` | GET (padrão) |
| 1268 | `/` | `dashboard` | GET (padrão) |
| 1287 | `/motoristas` | `motoristas` | ['GET', 'POST'] |
| 1334 | `/motoristas/<int:id>/editar` | `editar_motorista` | ['GET', 'POST'] |
| 1355 | `/motoristas/importar` | `importar_motorista` | ['POST'] |
| 1383 | `/motoristas/excluir/<int:id>` | `excluir_motorista` | ['POST'] |
| 1793 | `/financeiro-locadora` | `financeiro_locadora` | GET (padrão) |
| 1806 | `/investidores` | `investidores` | ['GET', 'POST'] |
| 1836 | `/investidores/<int:id>/editar` | `editar_investidor` | ['GET', 'POST'] |
| 1869 | `/investidores/<int:id>/financeiro` | `proprietario_financeiro` | ['GET', 'POST'] |
| 2004 | `/motoristas/portal-acessos` | `acessos_portal_motorista` | GET (padrão) |
| 2011 | `/motoristas/<int:id>/portal/whatsapp` | `enviar_acesso_motorista_whatsapp` | ['POST'] |
| 2018 | `/motoristas/<int:id>/portal/redefinir` | `redefinir_acesso_motorista` | ['POST'] |
| 2029 | `/motoristas/<int:id>/portal/bloquear` | `bloquear_acesso_motorista` | ['POST'] |
| 2035 | `/portal-motorista/ativar/<token>` | `portal_motorista_ativar` | ['GET', 'POST'] |
| 2066 | `/portal-motorista/entrar` | `portal_motorista_entrar` | ['GET', 'POST'] |
| 2079 | `/portal-motorista/sair` | `portal_motorista_sair` | GET (padrão) |
| 2085 | `/portal-motorista` | `portal_motorista` | GET (padrão) |
| 2208 | `/portal-motorista/documentos/<int:document_id>/crlv` | `portal_motorista_visualizar_crlv` | GET (padrão) |
| 2222 | `/portal-motorista/documentos/<int:document_id>/crlv/baixar` | `portal_motorista_baixar_crlv` | GET (padrão) |
| 2344 | `/investidores/<int:id>/acesso/whatsapp` | `enviar_acesso_proprietario_whatsapp` | ['POST'] |
| 2353 | `/investidores/<int:id>/acesso/redefinir` | `redefinir_acesso_proprietario` | ['POST'] |
| 2376 | `/investidores/<int:id>/acesso` | `acesso_proprietario` | ['GET', 'POST'] |
| 2425 | `/portal-proprietario/ativar/<token>` | `portal_proprietario_ativar` | ['GET', 'POST'] |
| 2484 | `/portal-proprietario/entrar` | `portal_proprietario_entrar` | ['GET', 'POST'] |
| 2504 | `/portal-proprietario/sair` | `portal_proprietario_sair` | GET (padrão) |
| 2511 | `/portal-proprietario` | `portal_proprietario` | GET (padrão) |
| 2573 | `/portal-proprietario/simulador-roi` | `portal_proprietario_simulador_roi` | GET (padrão) |
| 2596 | `/portal-proprietario/veiculos/<int:vehicle_id>/investimento` | `portal_proprietario_investimento` | ['GET', 'POST'] |
| 2636 | `/portal-proprietario/veiculos/<int:vehicle_id>/relatorio` | `portal_proprietario_relatorio_veiculo` | GET (padrão) |
| 2778 | `/portal-proprietario/veiculos/<int:vehicle_id>/historico` | `portal_proprietario_historico_veiculo` | GET (padrão) |
| 2792 | `/portal-proprietario/manutencoes/<int:maintenance_id>/documentos/<int:document_id>` | `portal_proprietario_documento_manutencao` | GET (padrão) |
| 2806 | `/portal-proprietario/veiculos/<int:vehicle_id>/historico/imprimir` | `portal_proprietario_imprimir_historico_veiculo` | GET (padrão) |
| 2821 | `/health` | `health` | GET (padrão) |
| 2867 | `/veiculos` | `veiculos` | ['GET', 'POST'] |
| 2930 | `/veiculos/importar` | `importar_veiculo` | ['POST'] |
| 3001 | `/veiculos/crlv-lote` | `crlv_lote` | ['GET', 'POST'] |
| 3031 | `/veiculos/crlv-lote/confirmar` | `crlv_lote_confirmar` | ['POST'] |
| 3069 | `/veiculos/<int:id>/editar` | `editar_veiculo` | ['GET', 'POST'] |
| 3102 | `/veiculos/<int:id>/excluir` | `excluir_veiculo` | ['POST'] |
| 3159 | `/veiculos/<int:id>/km` | `atualizar_km` | ['POST'] |
| 3164 | `/veiculos/<int:id>/oleo` | `configurar_oleo` | ['POST'] |
| 3174 | `/veiculos/<int:id>/solicitar-km` | `solicitar_km` | ['POST'] |
| 3221 | `/km/<token>` | `registrar_quilometragem_publica` | ['GET', 'POST'] |
| 3303 | `/admin-frota/entrar` | `frota_admin_entrar` | ['GET', 'POST'] |
| 3318 | `/admin-frota/sair` | `frota_admin_sair` | GET (padrão) |
| 3325 | `/ajuda` | `ajuda` | GET (padrão) |
| 3385 | `/ajuda/assistente` | `ajuda_assistente` | ['GET', 'POST'] |
| 3416 | `/ajuda/manual` | `manual_usuario` | GET (padrão) |
| 3421 | `/ajuda/manual/download/pdf` | `manual_usuario_download_pdf` | GET (padrão) |
| 3426 | `/ajuda/manual/download/docx` | `manual_usuario_download_docx` | GET (padrão) |
| 3431 | `/ajuda/suporte` | `suporte` | ['GET', 'POST'] |
| 3454 | `/ajuda/suporte/<int:ticket_id>` | `suporte_ticket` | GET (padrão) |
| 3460 | `/ajuda/suporte/<int:ticket_id>/encerrar` | `suporte_ticket_encerrar` | ['POST'] |
| 3470 | `/ajuda/suporte-central` | `suporte_central_legado` | GET (padrão) |
| 3574 | `/admin-frota/suporte` | `frota_admin_suporte` | GET (padrão) |
| 3604 | `/admin-frota/manutencao` | `frota_admin_manutencao` | ['POST'] |
| 3632 | `/admin-frota/suporte/<int:ticket_id>` | `frota_admin_ticket` | GET (padrão) |
| 3640 | `/admin-frota/suporte/<int:ticket_id>/responder` | `frota_admin_responder` | ['POST'] |
| 3663 | `/configuracoes` | `configuracoes` | GET (padrão) |
| 3668 | `/configuracoes/locadora` | `configuracoes_locadora` | ['GET', 'POST'] |
| 3721 | `/configuracoes/locadora/arquivo/<tipo>` | `arquivo_identidade_locadora` | GET (padrão) |
| 3729 | `/identidade/<int:tenant_id>/<tipo>` | `identidade_publica_tenant` | GET (padrão) |
| 3760 | `/configuracoes/automacoes` | `configuracoes_automacoes` | ['GET', 'POST'] |
| 3872 | `/configuracoes/quilometragem` | `configuracoes_quilometragem` | ['GET', 'POST'] |
| 3883 | `/quilometragens/conferencia` | `conferencia_quilometragens` | GET (padrão) |
| 3889 | `/quilometragens/<int:id>/conferir` | `conferir_quilometragem` | ['POST'] |
| 3928 | `/ferramentas/ocr-painel` | `ocr_painel_teste` | ['GET', 'POST'] |
| 3956 | `/quilometragens` | `quilometragens` | GET (padrão) |
| 3962 | `/quilometragens/<int:id>/foto` | `foto_quilometragem` | GET (padrão) |
| 4027 | `/veiculos/<int:id>/historico` | `historico_veiculo` | GET (padrão) |
| 4034 | `/veiculos/<int:id>/historico/imprimir` | `imprimir_historico_veiculo` | GET (padrão) |
| 4051 | `/pagamento/<token>` | `enviar_comprovante_pagamento` | ['GET', 'POST'] |
| 4086 | `/cobrancas/auditoria/<int:id>/comprovante` | `visualizar_comprovante_pagamento` | GET (padrão) |
| 4096 | `/cobrancas` | `cobrancas` | ['GET', 'POST'] |
| 4276 | `/cobrancas/<int:id>/whatsapp` | `cobranca_whatsapp` | ['POST'] |
| 4396 | `/contratos` | `contratos` | ['GET', 'POST'] |
| 4500 | `/contratos/<int:id>` | `contrato_detalhe` | GET (padrão) |
| 4534 | `/integracoes/clicksign/testar` | `testar_clicksign` | ['POST'] |
| 4546 | `/contratos/<int:id>/clicksign/enviar` | `contrato_clicksign_enviar` | ['POST'] |
| 4585 | `/contratos/<int:id>/clicksign/status` | `contrato_clicksign_status` | ['POST'] |
| 4611 | `/contratos/<int:id>/status` | `contrato_status` | ['POST'] |
| 4632 | `/contratos/<int:id>/gerar-pdf` | `gerar_pdf_contrato_existente` | ['POST'] |
| 4659 | `/contratos/<int:id>/pdf` | `contrato_pdf` | GET (padrão) |
| 4671 | `/contratos/<int:id>/texto` | `contrato_texto` | GET (padrão) |
| 4677 | `/contratos/<int:id>/whatsapp` | `contrato_whatsapp` | GET (padrão) |
| 4742 | `/contrato-publico/<codigo>` | `contrato_publico` | GET (padrão) |
| 4811 | `/contrato-publico/<codigo>/assinar` | `assinar_contrato_publico` | ['POST'] |
| 4902 | `/contrato-publico/<codigo>/pdf` | `contrato_publico_pdf` | GET (padrão) |
| 4921 | `/validar/contrato/<codigo>` | `validar_contrato_publico` | GET (padrão) |
| 4933 | `/contrato/<codigo>` | `contrato_publico_alias` | GET (padrão) |
| 5135 | `/modelos-contrato` | `modelos_contrato` | GET (padrão) |
| 5140 | `/modelos-contrato/locadrivers` | `instalar_locadrivers` | ['POST'] |
| 5148 | `/modelos-contrato/novo` | `novo_modelo_contrato` | ['GET', 'POST'] |
| 5155 | `/modelos-contrato/<int:id>/editar` | `editar_modelo_contrato` | ['GET', 'POST'] |
| 5195 | `/modelos-contrato/<int:id>/alternar` | `alternar_modelo_contrato` | ['POST'] |
| 5202 | `/modelos-contrato/<int:id>/padrao` | `definir_modelo_padrao` | ['POST'] |
| 5209 | `/documentos` | `documentos` | ['GET', 'POST'] |
| 5249 | `/documentos/<int:id>/baixar` | `baixar_documento` | GET (padrão) |
| 5262 | `/documentos/<int:id>/excluir` | `excluir_documento` | ['POST'] |
| 5286 | `/manutencoes/comprovantes` | `comprovantes_manutencao` | ['GET', 'POST'] |
| 5338 | `/manutencoes/<int:maintenance_id>/documentos/<int:document_id>` | `visualizar_documento_manutencao` | GET (padrão) |
| 5349 | `/manutencoes/<int:maintenance_id>/documentos/<int:document_id>/excluir` | `excluir_documento_manutencao` | ['POST'] |
| 5360 | `/manutencoes` | `manutencoes` | ['GET', 'POST'] |
| 5436 | `/manutencoes/<int:id>/concluir` | `concluir_manutencao` | ['POST'] |
| 5548 | `/manutencoes/gerenciar` | `gerenciar_manutencoes` | GET (padrão) |
| 5558 | `/manutencoes/<int:id>/cancelar` | `cancelar_manutencao` | ['POST'] |
| 5588 | `/manutencoes/<int:id>/excluir` | `excluir_manutencao` | ['POST'] |
| 5808 | `/vistorias` | `vistorias` | ['GET', 'POST'] |
| 5848 | `/vistorias/<int:id>/aprovar` | `aprovar_vistoria` | ['POST'] |
| 5891 | `/vistorias/<int:id>/rejeitar` | `rejeitar_vistoria` | ['POST'] |
| 5913 | `/vistorias/<int:id>/video` | `vistoria_video` | GET (padrão) |
| 5922 | `/vistorias/<int:id>/painel` | `vistoria_painel` | GET (padrão) |
| 5931 | `/vistorias/<int:id>/foto/<posicao>` | `vistoria_foto` | GET (padrão) |
| 5948 | `/vistorias/<int:id>/tentativas/<int:attempt_id>/video` | `vistoria_tentativa_video` | GET (padrão) |
| 5956 | `/vistoria/<token>` | `vistoria_publica` | GET (padrão) |
| 5969 | `/vistoria/<token>/upload` | `vistoria_upload` | ['POST'] |
| 6114 | `/alertas` | `alertas` | GET (padrão) |
| 6125 | `/alertas/<int:id>/abrir` | `alerta_abrir` | GET (padrão) |
| 6151 | `/alertas/<int:id>/whatsapp-motorista` | `alerta_whatsapp_motorista` | ['POST'] |
| 6183 | `/alertas/<int:id>/lido` | `alerta_lido` | ['POST'] |
| 6190 | `/alertas/atualizar` | `atualizar_alertas` | ['POST'] |
| 6197 | `/administracao/armazenamento` | `administracao_armazenamento` | GET (padrão) |
| 6770 | `/cobrancas/auditoria/<int:id>/pago` | `marcar_cobranca_paga` | ['POST'] |
| 6801 | `/cobrancas/<int:id>/baixa-manual-criar` | `criar_baixa_manual_cobranca` | ['POST'] |
| 6880 | `/cobrancas/auditoria/<int:id>/reabrir` | `reabrir_cobranca` | ['POST'] |
| 6890 | `/administracao/backup/criar` | `criar_backup_tenant` | ['POST'] |
| 6904 | `/administracao/backup/baixar` | `baixar_backup_tenant` | GET (padrão) |
| 6964 | `/webhooks/whatsapp` | `whatsapp_webhook` | ['GET', 'POST'] |
| 7034 | `/integracoes` | `integracoes` | ['GET', 'POST'] |
| 7107 | `/integracoes/whatsapp/embedded-signup/concluir` | `concluir_whatsapp_embedded_signup` | ['POST'] |
| 7181 | `/integracoes/whatsapp/embedded-signup/desconectar` | `desconectar_whatsapp_embedded_signup` | ['POST'] |
| 7193 | `/integracoes/whatsapp/templates-meta` | `templates_meta_whatsapp` | ['GET'] |
| 7228 | `/automacoes/processar-mensagens` | `processar_mensagens_manual` | ['POST'] |
| 7234 | `/jobs/processar-mensagens` | `processar_mensagens_job` | ['GET', 'POST'] |
| 7248 | `/integracoes/whatsapp/testar` | `testar_whatsapp_business` | ['POST'] |


## Atualização ROI Inteligente
`templates/portal_proprietario_simulador_roi.html`: funções JS `weekCount`, `roiModel`, `intelligent`; rota `/portal-proprietario/simulador-roi` inalterada. `templates/manual_usuario.html` e bases TXT atualizadas. Sem novas rotas ou modelos.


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


## RC 2.6B.3.1 — candidata
Ver docs/RC_2_6B_3_1_WHATSAPP.md. Correção de locadora sem integração individual, modos administrativos e consulta Meta. Homologação real pendente.

## Identidade PWA — 25/12/2026
Metadados centralizados em templates/pwa/portal_identity.html (pwa_role explícito por página); static/pwa/{motorista,proprietario}.webmanifest com short_name por papel e ícones {papel}-app-v2-{180,192,512}.png. Sem rotas, consultas, alterações de modelo ou alterações no service worker.

## Atalho de troca de óleo — 25/12/2026
`alerta_abrir` reconhece `oil:<veiculo_id>`; `manutencoes` aceita GET `troca_oleo` com escopo por tenant e POST `origem=troca_oleo` com CSRF, validação da execução e bloqueio do veículo durante a gravação. Reutiliza `_record_oil_service` e `recalcular_alertas`, sem modelo novo. Templates: `alertas.html`, `troca_oleo.html`, `manutencoes.html`. Testes isolados em `tests/test_oil_shortcut.py`.


## Baixa manual semanal em lote — 25/12/2026
- Nova seleção em lote na tela Cobranças: filtro pelos proprietários da locadora (todos, individual ou sem vínculo), selecionar todos da página, total, confirmação e resultado por contrato. Até 100 itens por página/lote. O filtro não altera a tabela de histórico nem os repasses.
- Cobranças existentes preservam valores e comprovantes; contratos semanais sem cobrança geram a competência como paga pelas regras vigentes. Revalidação por tenant, contrato, motorista, veículo, proprietário, competência, valor e auditoria. Seleções assinadas para usuário/tenant, validade de 30 minutos e CSRF. Bloqueio de contrato e auditoria; uma transação por item; duplicidades, pagamentos já realizados e competências vinculadas a repasse fechado são recusados. Nenhum envio de mensagem; lembretes pendentes da competência são cancelados. Sem alteração de esquema.

- Rotas: GET `/cobrancas`, POST `/cobrancas/baixa-manual-lote`, POST `/cobrancas/<id>/baixa-manual-criar` (compatibilidade). Templates: `cobrancas.html`, `_baixa_manual_lote.html`, `cobrancas_lote.html`. Teste isolado: `tests/test_baixa_manual_lote.py`.


## Cobranças — competência retroativa (29/12/2026)
- Cobranças > Baixa manual: selecione uma data da competência ou Semana anterior; a semana atual é padrão. Seleção, confirmação, paginação e ações individuais mantêm a competência. Período semanal de segunda a domingo, inclusive virada do ano.
- A competência passada usa auditorias existentes sem recalcular valores. Para cobrança inexistente, exige vigência contratual comprovada e, se encerrado, evento de encerramento; usa o aluguel-base cadastrado para conferência, sem reconstruir excesso de KM histórico. Não há snapshot de valor para cobrança nunca gerada; divergências devem ser conferidas, não presumidas. Vínculo histórico de proprietário divergente bloqueia. 
- Data efetiva de recebimento é informada na confirmação (uma por lote); quando anterior à baixa, paid_at guarda data declarada com hora 00:00 e nota de que não há hora informada; closed_at/created_at registram execução real. Repasses continuam por data de recebimento, com regra vigente na competência. Nunca confirmar antes de receber. Nenhum WhatsApp enviado; cancela apenas lembretes da competência escolhida.
- Mantidos bloqueios, CSRF, tokens assinados, isolamento de tenants, prevenção de duplicidades e preservação de repasses fechados; sem migração.

## Incremento 30/12/2026 (candidata)
services/fines_deposits.py: TrafficFine (tenant, veículo, placa, proprietário histórico, contrato/motorista confirmado, órgão, auto, data/hora, descrição, valor, prazos, notificação e auditoria); DepositEvent (tenant, contrato/multa, categoria/destino, proprietário, referência ao abatimento, valor, data efetiva, motivo, comprovante, autor, momento, reversão e nonce). Rotas e telas de multas/cauções, extrato, transferências, anexos e portais, sem alteração de BillingAudit ou OwnerSettlement.

### Candidata — ajustes em repasses (30/12/2026)
Tabela aditiva owner_settlement_adjustment, criada no startup existente, incluída no backup. Registros imutáveis, vinculados à linha do snapshot; débito negativo, crédito positivo, estorno por registro inverso. Escrita exclusiva admin, CSRF, bloqueio tenant e referência documental única; débito de multa exige quitação comprovada e não pode coexistir com abatimento/cobrança do motorista. Responsabilidade e autorização são declaradas, sem inferência de cláusula. Descontos limitados ao saldo, incluindo pagamentos específicos da linha. O portal e PDF exibem bruto, líquido, movimentações e saldo; comprovantes privados. Não modifica snapshots, aluguéis, caução ou pagamentos existentes. Caução fica no fluxo próprio; vínculo genérico e conciliação bancária automatizada não implementados. Testes SQLite isolados passaram; PostgreSQL local impedido por socket; homologação real e confirmação da produção pendentes.

### Identificação do veículo no Portal do Proprietário — Meus repasses
Placa em destaque e marca/modelo abaixo; a tabela mantém três colunas para leitura móvel e explicita bruto quando há ajuste. Demonstrativo PDF usa a mesma identificação. Modelo salvo nos novos snapshots; nos antigos, consulta exclusivamente as auditorias vinculadas ao fechamento e correspondentes à placa, ou o cadastro atual do mesmo proprietário/tenant e placa, explicitamente sinalizado. Sem alteração financeira, regravação de snapshots ou migração. Teste HTTP/SQLite em dois tenants aprovado; conferir visualmente no iPhone após publicação. Candidata ainda depende de validação PostgreSQL do fluxo de ajustes.


## OCR de notificações de trânsito — 30/12/2026
- `services/fine_ocr.py` extrai campos explicitamente rotulados de notificações, inclusive rótulos concatenados de PDFs digitais SENATRAN. `document_reader.py` usa a camada textual primeiro e OCR genérico da primeira página como fallback, sem recortes de CNH. `fine_new` propõe valores apenas em campos vazios; placa com correspondência única na locadora; não presume data de vencimento, contrato ou quitação. O formulário exige conferência e nova seleção do anexo antes do cadastro. Sem migração, gravação na prévia ou alteração financeira.
- Testes: sete casos do parser e três testes HTTP/ORM (incluindo PDF sintético, duas locadoras, preservação de entradas, cadastro explícito e regressão multas/cauções) aprovados em SQLite e PostgreSQL temporário. Texto fornecido pelo usuário reproduzido localmente, sem persistir dados pessoais em testes ou código.
- [ ] Homologar a notificação original em produção: placa, órgão, AIT, data/hora, valor, descrição e prazo de indicação; vencimento ausente deve ficar vazio; anexar original e confirmar vínculo histórico somente após conferência. PDFs escaneados e outros layouts exigem reteste; campos não reconhecidos são manuais.

## Ocorrências contratuais
- `RentalOccurrence`, `rental_occurrences`, `rental_occurrence_index`, `_occurrence_candidate`, `_occurrence_details` e rotas de comprovantes em `app.py`. Cálculo puro em `services/rental_occurrences.py`; templates `rental_occurrence_index.html`, `rental_occurrences.html` e `_rental_occurrence_detail.html`. Integração com `BillingAudit`, `OwnerSettlementSource` e `_settlement_preview`. Testes `tests/test_rental_occurrences.py`.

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

## Manual do usuário — 31/12/2026
`templates/manual_usuario.html` (consulta pesquisável), `static/Manual_Frota_Facil_Usuario.{pdf,docx,txt}` e cópias homônimas na raiz: documentação de uso, sem alteração de código de negócio.

### Gráficos do proprietário — 01/01/2027
`resumo_portal_proprietario`: DOWN aplicado sem estorno integra participação ajustada, mês e ROI; `templates/portal_proprietario.html` e `templates/portal_proprietario_relatorio.html` distinguem esse valor da transferência. Regressões em test_settlement_hours.py e test_billing_correction.py.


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
