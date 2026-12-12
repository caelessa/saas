# RC 2.6A — manutenção preventiva (primeira etapa)
Base: saas-main (23).zip. Substituir app.py; sem migração de banco.
- Portal: alerta de óleo próximo/vencido para veículos de contratos ativos da mesma locadora; evita alerta extra quando há troca de óleo agendada.
- Baixa ao concluir ou cadastrar troca realizada, com KM explícita. Não retrocede a última troca ou odômetro. Usa intervalo e antecedência existentes no cadastro do veículo.
- Reconhecimento por nomes explícitos: Óleo, Troca de óleo, Troca de óleo do motor, Troca de óleo e filtro(s), Óleo do motor. Outros nomes não são tratados automaticamente, para evitar confundir óleo de câmbio.
- Cancela mensagens agendadas/pendentes da manutenção concluída.
- Não altera service worker, VAPID ou financeiro. Não inclui automação push, ciência ou lembretes push; etapa posterior.
## Homologação
1. Backup/tag da RC 2.5. Deploy em ambiente de teste.
2. Veículo com controle de óleo ativo, última troca 45000, intervalo 10000, KM 55100. Verificar alerta administrativo e portal.
3. Agendar serviço exatamente 'Troca de óleo'; verificar pendência agendada sem alerta duplicado.
4. Concluir com KM 55100; verificar última troca 55100, próxima 65100 e ausência de alerta. Não preencher nova previsão manual neste teste.
5. Registrar troca histórica com KM inferior: não deve retroceder última troca.
6. Verificar outro motorista/locadora, captura de foto e push.
Validação local: compilação Python; sem execução com banco/Render/iPhone.
