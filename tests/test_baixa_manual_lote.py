"""Integração HTTP/ORM com banco temporário e dois tenants fictícios.

Execução isolada para não compartilhar o módulo app nem a DATABASE_URL com outros testes.
FF_TEST_LOCAL_PG=1 usa PostgreSQL temporário e habilita o caso de concorrência.
Nenhuma chamada de rede externa é permitida.
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class BatchTests(unittest.TestCase):
    fixture_id = 10000
    @classmethod
    def setUpClass(cls):
        global ff
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.pg = os.getenv("FF_TEST_LOCAL_PG") == "1"
        uri = "sqlite:///" + tmp.name + "/batch.db"
        if cls.pg:
            import pgserver
            pg = pgserver.get_server(tmp.name, cleanup_mode="stop")
            cls.addClassCleanup(pg.cleanup)
            uri = pg.get_uri()
        cls.enterClassContext(patch.dict(os.environ, {"DATABASE_URL": uri, "SECRET_KEY": "isolated-test-secret"}, clear=True))
        cls.enterClassContext(patch("requests.sessions.Session.request", side_effect=AssertionError("Rede externa proibida")))
        import app as ff
        assert ff.app.config["SQLALCHEMY_DATABASE_URI"] == uri
        ff.app.testing = True
        with ff.app.app_context():
            cls.addClassCleanup(ff.db.engine.dispose)

    def setUp(self):
        self.enterContext(ff.app.app_context())
        self.db = ff.db.session
        self.addCleanup(self.db.remove)
        self.week, _ = ff._periodo_semana_tenant(0)
        type(self).fixture_id += 2
        a, b = ff.Tenant(id=type(self).fixture_id,nome="Locadora A"), ff.Tenant(id=type(self).fixture_id+1,nome="Locadora B")
        self.db.add_all([a, b]); self.db.flush()
        self.t, self.other = a.id, b.id
        self.ua = ff.User(tenant_id=self.t, nome="Admin A", email=f"a{self.t}@test.invalid", senha="fake")
        self.ub = ff.User(tenant_id=self.other, nome="Admin B", email=f"b{self.other}@test.invalid", senha="fake")
        self.ua2 = ff.User(tenant_id=self.t, nome="Admin A2", email=f"a2{self.t}@test.invalid", senha="fake")
        self.p1 = ff.Investor(tenant_id=self.t, nome="Proprietário A1")
        self.p2 = ff.Investor(tenant_id=self.t, nome="Proprietário A2")
        self.pb = ff.Investor(tenant_id=self.other, nome="Proprietário B")
        self.db.add_all([self.ua,self.ub,self.ua2,self.p1,self.p2,self.pb]); self.db.flush()
        self.c1 = self.contract(self.t, self.p1.id, "800.00", "A1")
        self.c2 = self.contract(self.t, self.p1.id, "900.10", "A2")
        self.c3 = self.contract(self.t, self.p2.id, "700.00", "A3")
        self.c4 = self.contract(self.t, None, "600.00", "A4")
        self.cb = self.contract(self.other, self.pb.id, "990.00", "B0")
        self.audit = self.make_audit(self.c1, "820.25", receipt="receipt-test")
        self.other_audit = self.make_audit(self.cb, "990.00")
        self.q1 = self.queue(self.t, self.audit.id, "AGENDADA")
        self.q2 = self.queue(self.t, self.audit.id, "ENTREGUE")
        self.qb = self.queue(self.other, self.other_audit.id, "PENDENTE")
        self.db.commit()
        self.client = self.login(self.ua)

    def contract(self, tenant, owner, amount, suffix, status="Ativo"):
        d = ff.Driver(tenant_id=tenant, nome=f"Motorista {suffix}")
        v = ff.Vehicle(tenant_id=tenant, placa=suffix, marca_modelo=f"Veículo {suffix}", investor_id=owner)
        c = ff.Contract(tenant_id=tenant, driver=d, vehicle=v, status=status, periodicidade="Semanal",
                        valor_locacao=Decimal(amount), numero_contrato=f"TEST-{tenant}-{suffix}")
        self.db.add_all([d,v,c]); self.db.flush()
        return c

    def make_audit(self, c, amount, status="PENDENTE", receipt=None, when=None):
        a = ff.BillingAudit(tenant_id=c.tenant_id, contract_id=c.id, billing_date=when or self.week,
                           base_amount=Decimal(amount), total_amount=Decimal(amount), body="Teste",
                           driver_name=c.driver.nome, vehicle_label=c.vehicle.marca_modelo, plate=c.vehicle.placa,
                           payment_status=status, receipt_key=receipt)
        self.db.add(a); self.db.flush()
        return a

    def queue(self, tenant, aid, status):
        item = ff.MessageQueue(tenant_id=tenant, recipient="000", body="Teste", status=status,
                               related_entity="Cobranca", related_entity_id=aid)
        self.db.add(item); self.db.flush()
        return item

    def login(self, user):
        client = ff.app.test_client()
        with client.session_transaction() as sess:
            sess["_user_id"] = user.get_id()
            sess["_fresh"] = True
        return client

    def selection(self, owner="", client=None, page=1, week=None):
        client = client or self.client
        with ff.app.app_context():
            res = client.get("/cobrancas", query_string={"manual_proprietario": owner, "manual_pagina": page, **({"manual_semana":week.isoformat()} if week else {})})
        self.assertEqual(res.status_code, 200)
        html = res.get_data(as_text=True)
        tokens = re.findall(r'name="selecionadas" value="([^"]+)"', html)
        with client.session_transaction() as sess:
            csrf = sess["settlement_csrf"]
        with ff.app.app_context():
            rows = {ff._baixa_manual_serializer().loads(t)["contract"]:t for t in tokens}
        return rows, csrf, html

    def send(self, tokens, csrf, owner="", stage="conferir", client=None, **extra):
        with ff.app.app_context():
            return (client or self.client).post("/cobrancas/baixa-manual-lote", data={
                "csrf":csrf, "selecionadas":tokens, "manual_proprietario":owner,
                "etapa":stage, "confirmado":"1" if stage=="confirmar" else "", **extra})

    def audits(self, c):
        return ff.BillingAudit.query.filter_by(tenant_id=c.tenant_id,contract_id=c.id).all()

    def test_filters_and_isolation(self):
        rows, _, _ = self.selection()
        self.assertEqual(set(rows), {self.c1.id,self.c2.id,self.c3.id,self.c4.id})
        self.assertEqual(set(self.selection(str(self.p1.id))[0]), {self.c1.id,self.c2.id})
        self.assertEqual(set(self.selection(str(self.p2.id))[0]), {self.c3.id})
        self.assertEqual(set(self.selection("sem")[0]), {self.c4.id})
        self.assertEqual(self.client.get(f"/cobrancas?manual_proprietario={self.pb.id}").status_code,400)
        rows2, _, _ = self.selection(client=self.login(self.ub))
        self.assertEqual(set(rows2),{self.cb.id})

    def test_mixed_preview_confirmation_and_repeat(self):
        owner=str(self.p1.id)
        rows,csrf,_=self.selection(owner)
        tokens=list(rows.values())
        response=self.send(tokens,csrf,owner)
        self.assertIn("1.720,35",response.get_data(as_text=True))
        self.assertEqual(self.audit.payment_status,"PENDENTE")
        self.assertFalse(self.audits(self.c2))
        self.assertEqual(self.send(tokens,csrf,owner,"confirmar",confirmado="").status_code,400)
        result=self.send(tokens,csrf,owner,"confirmar").get_data(as_text=True)
        self.assertIn("2 registrada(s)",result)
        self.assertIn("1.720,35",result)
        self.db.expire_all()
        self.assertEqual(self.audit.payment_status,"PAGO")
        self.assertEqual(self.audit.receipt_key,"receipt-test")
        self.assertEqual(self.audit.total_amount,Decimal("820.25"))
        self.assertEqual(self.audit.paid_by_id,self.ua.id)
        self.assertEqual(self.audit.payment_method,"Baixa manual")
        self.assertEqual(len(self.audits(self.c2)),1)
        new=self.audits(self.c2)[0]
        self.assertEqual((new.payment_status,new.total_amount,new.provider),("PAGO",Decimal("900.10"),"manual"))
        self.assertEqual(self.q1.status,"CANCELADA")
        self.assertEqual(self.q2.status,"ENTREGUE")
        self.assertEqual(self.qb.status,"PENDENTE")
        self.assertEqual(self.other_audit.payment_status,"PENDENTE")
        self.assertEqual(ff.MessageQueue.query.filter_by(tenant_id=self.t).count(),2)
        self.assertEqual(ff.MessageEvent.query.filter_by(tenant_id=self.t,event="CANCELADA").count(),1)
        retry=self.send(tokens,csrf,owner,"confirmar").get_data(as_text=True)
        self.assertIn("0 registrada(s)",retry)
        self.assertEqual(len(self.audits(self.c2)),1)
        self.assertEqual(self.selection(owner)[0],{})

    def test_stale_and_partial_results(self):
        rows,csrf,_=self.selection()
        self.c2.valor_locacao=Decimal("999.00")
        self.c3.vehicle.investor_id=self.p1.id
        self.make_audit(self.c4,"600.00")
        self.db.commit()
        result=self.send(list(rows.values()),csrf,stage="confirmar").get_data(as_text=True)
        self.assertIn("1 registrada(s)",result)
        self.assertIn("Valor alterado",result)
        self.assertIn("Proprietário alterado",result)
        self.assertIn("Cobrança mudou",result)
        self.assertFalse(self.audits(self.c2))
        self.assertFalse(self.audits(self.c3))
        self.assertEqual(self.audits(self.c4)[0].payment_status,"PENDENTE")

    def test_invalid_tokens_and_csrf(self):
        rows,csrf,_=self.selection()
        token=rows[self.c2.id]
        self.assertEqual(self.send([token],"bad",stage="confirmar").status_code,403)
        self.assertEqual(self.send([token,token],csrf,stage="confirmar").status_code,400)
        self.assertEqual(self.send([token+"x"],csrf,stage="confirmar").status_code,302)
        self.assertEqual(self.send([token],csrf,str(self.p2.id),"confirmar").status_code,302)
        for u in (self.ua2,self.ub):
            client=self.login(u)
            _,csrf2,_=self.selection(client=client)
            self.assertEqual(self.send([token],csrf2,stage="confirmar",client=client).status_code,403)
        self.assertFalse(self.audits(self.c2))

    def test_block_paid_duplicates_closed_and_old_week(self):
        self.make_audit(self.c1,"820.25")
        self.make_audit(self.c2,"900.10","PAGO")
        settled=self.make_audit(self.c3,"700.00")
        settlement=ff.OwnerSettlement(tenant_id=self.t,investor_id=self.p2.id,week=self.week,snapshot="[]",
                                      total=Decimal("700"),created_at=datetime.utcnow(),created_by=self.ua.id)
        self.db.add(settlement); self.db.flush()
        self.db.add(ff.OwnerSettlementSource(tenant_id=self.t,settlement_id=settlement.id,contract_id=self.c3.id,
                                             billing_date=self.week,audit_id=settled.id))
        self.make_audit(self.c4,"600.00","PAGO",when=self.week-timedelta(days=7))
        self.db.commit()
        rows,csrf,_=self.selection()
        self.assertEqual(set(rows),{self.c4.id})
        self.assertIn("1 registrada(s)",self.send(list(rows.values()),csrf,stage="confirmar").get_data(as_text=True))
        self.assertEqual(len(self.audits(self.c4)),2)
        self.assertEqual(settlement.snapshot,"[]")

    def test_individual_action_and_disabled_flag(self):
        rows,csrf,_=self.selection()
        preview=self.send(list(rows.values()),csrf,individual=rows[self.c2.id]).get_data(as_text=True)
        self.assertIn("1 cobrança(s)",preview)
        self.assertIn("900,10",preview)
        with patch.object(ff,"_billing_processing_enabled",return_value=False):
            self.assertEqual(self.send([rows[self.c2.id]],csrf,stage="confirmar").status_code,302)
        self.assertFalse(self.audits(self.c2))

    def test_transaction_rollback_does_not_interrupt_valid_items(self):
        rows,csrf,_=self.selection(str(self.p1.id))
        failed_id=self.c1.id
        original=ff._baixa_manual_gravar
        def fail_after_flush(row, hoje, user_id):
            audit=original(row,hoje,user_id)
            if row["contract"].id==failed_id:
                raise RuntimeError("Falha simulada depois do flush")
            return audit
        with patch.object(ff,"_baixa_manual_gravar",side_effect=fail_after_flush):
            result=self.send(list(rows.values()),csrf,str(self.p1.id),"confirmar").get_data(as_text=True)
        self.db.expire_all()
        self.assertIn("1 registrada(s)",result)
        self.assertEqual(self.audit.payment_status,"PENDENTE")
        self.assertEqual(self.q1.status,"AGENDADA")
        self.assertEqual(self.audits(self.c2)[0].payment_status,"PAGO")
        self.assertEqual(ff.MessageEvent.query.filter_by(tenant_id=self.t,event="CANCELADA").count(),0)

    def test_changed_driver_and_invalid_amount(self):
        rows,csrf,_=self.selection()
        self.c2.driver_id=self.c3.driver_id
        self.c4.valor_locacao=Decimal("0")
        self.db.commit()
        result=self.send([rows[self.c2.id],rows[self.c4.id]],csrf,stage="confirmar").get_data(as_text=True)
        self.assertIn("0 registrada(s)",result)
        self.assertIn("Veículo ou motorista alterado",result)
        self.assertIn("Valor inválido",result)
        self.assertFalse(self.audits(self.c2))
        self.assertFalse(self.audits(self.c4))

    def test_pagination(self):
        for i in range(99):
            self.contract(self.t,self.p1.id,"10.00",f"X{i}")
        self.db.commit()
        rows,csrf,_=self.selection()
        self.assertEqual(len(rows),100)
        page2,_,_=self.selection(page=2)
        self.assertEqual(len(page2),3)
        self.assertFalse(set(rows)&set(page2))
        self.assertEqual(self.send(list(rows.values())+list(page2.values()),csrf).status_code,302)

    def test_retroactive_previous_week_receipt_and_duplicate_protection(self):
        previous=self.week-timedelta(days=7)
        for c in (self.c1,self.c2,self.c3,self.c4,self.cb):
            c.data_inicio=(previous-timedelta(days=7)).isoformat()
            c.dia_vencimento="Sexta-feira"
        self.c3.status="Encerrado"
        self.db.add(ff.ContractEvent(tenant_id=self.t,contract_id=self.c3.id,
            evento="STATUS_ALTERADO",status_anterior="Ativo",status_novo="Encerrado",
            criado_em=datetime.combine(previous+timedelta(days=5),datetime.min.time())))
        self.c4.data_inicio=self.week.isoformat()
        old=self.make_audit(self.c1,"801.23",when=previous)
        old_queue=self.queue(self.t,old.id,"AGENDADA")
        self.c2.limite_km=100
        self.c2.valor_km_excedente=Decimal("5")
        self.db.add(ff.InvestorVehicleRule(tenant_id=self.t,vehicle_id=self.c2.vehicle_id,investor_id=self.p1.id,percentual_proprietario=90,percentual_locadora=10,vigencia_inicio=previous))
        self.db.commit()
        rows,csrf,html=self.selection(week=previous)
        self.assertEqual(set(rows),{self.c1.id,self.c2.id,self.c3.id})
        self.assertIn("Competência anterior",html)
        self.assertIn("Semana anterior",html)
        tokens=list(rows.values())
        form=dict(manual_semana=previous.isoformat(),recebido_em=(previous+timedelta(days=6)).isoformat())
        preview=self.send(tokens,csrf,**form).get_data(as_text=True)
        self.assertIn("2.401,33",preview)
        self.assertIn("Data efetiva do recebimento",preview)
        self.assertFalse(self.audits(self.c2))
        self.assertEqual(self.send(tokens,csrf,stage="confirmar",**{**form,"recebido_em":(previous-timedelta(days=1)).isoformat()}).status_code,400)
        self.assertEqual(self.send(tokens,csrf,stage="confirmar").status_code,302)
        result=self.send(tokens,csrf,stage="confirmar",**form).get_data(as_text=True)
        self.assertIn("3 registrada(s)",result)
        self.db.expire_all()
        new=self.audits(self.c2)[0]
        self.assertTrue(previous<=new.billing_date<=previous+timedelta(days=6))
        self.assertEqual(new.paid_at.date(),previous+timedelta(days=6))
        self.assertGreaterEqual(new.closed_at.date(),self.week)
        self.assertEqual(new.total_amount,Decimal("900.10"))
        old_period=SimpleNamespace(start=previous,end=self.week)
        current_period=SimpleNamespace(start=self.week,end=self.week+timedelta(days=7))
        self.assertEqual(ff._settlement_preview(self.t,self.p1.id,old_period,[self.c2.vehicle_id])[3],Decimal("810.09"))
        self.assertEqual(ff._settlement_preview(self.t,self.p1.id,current_period,[self.c2.vehicle_id])[3],Decimal("0"))
        self.assertIsNone(new.km_period)
        self.assertEqual(old.total_amount,Decimal("801.23"))
        self.assertEqual(old.payment_status,"PAGO")
        self.assertEqual(old_queue.status,"CANCELADA")
        self.assertEqual(self.audit.payment_status,"PENDENTE")
        self.assertEqual(self.q1.status,"AGENDADA")
        self.assertEqual(self.other_audit.payment_status,"PENDENTE")
        self.assertEqual(self.selection(week=previous)[0],{})
        self.assertIn("0 registrada(s)",self.send(tokens,csrf,stage="confirmar",**form).get_data(as_text=True))
        self.assertEqual(len(self.audits(self.c2)),1)
        # O mesmo contrato permanece elegível para a semana corrente.
        self.assertIn(self.c2.id,self.selection()[0])

    def test_retroactive_rejects_unknown_closed_history_and_other_owner(self):
        previous=self.week-timedelta(days=7)
        for c in (self.c1,self.c2,self.c3,self.c4):
            c.data_inicio=previous.isoformat()
        self.c1.status="Encerrado" # sem evento de encerramento
        self.c2.data_fim=(previous-timedelta(days=1)).isoformat()
        self.db.add(ff.InvestorVehicleRule(tenant_id=self.t,vehicle_id=self.c3.vehicle_id,
            investor_id=self.p1.id,percentual_proprietario=90,percentual_locadora=10,
            vigencia_inicio=previous))
        self.db.commit()
        rows,_,_=self.selection(week=previous)
        self.assertEqual(set(rows),{self.c4.id})
        self.assertEqual(self.client.get("/cobrancas?manual_semana=invalid").status_code,400)
        self.assertEqual(self.client.get("/cobrancas?manual_semana=2099-01-01").status_code,400)

    def test_contract_signed_after_retroactive_start(self):
        previous=self.week-timedelta(days=7)
        c=self.c3
        c.data_inicio=previous.isoformat()
        c.data_fim=(self.week+timedelta(days=90)).isoformat()
        c.criado_em=c.assinado_em=datetime.combine(self.week,datetime.min.time())
        c.dia_vencimento="segunda-feira"
        self.db.add(ff.InvestorVehicleRule(tenant_id=self.t,vehicle_id=c.vehicle_id,
            investor_id=self.p2.id,percentual_proprietario=90,percentual_locadora=10,vigencia_inicio=previous))
        self.db.commit()
        rows,_,html=self.selection(week=previous-timedelta(days=7))
        self.assertNotIn(c.id,rows)
        self.assertIn(c.numero_contrato,html)
        self.assertIn("Vigência histórica não comprovada nesta semana.",html)
        rows,csrf,_=self.selection(week=previous)
        self.assertIn(c.id,rows)
        self.assertIn(c.id,self.selection()[0])
        self.assertNotIn(self.cb.id,rows)
        form=dict(manual_semana=previous.isoformat(),recebido_em=(previous+timedelta(days=5)).isoformat())
        self.assertIn("1 registrada(s)",self.send([rows[c.id]],csrf,stage="confirmar",**form).get_data(as_text=True))
        audit=self.audits(c)[0]
        self.assertEqual(audit.billing_date,previous)
        self.assertEqual(audit.total_amount,Decimal("700.00"))
        self.assertIn("Vigência anterior à assinatura",audit.payment_notes)
        self.assertEqual(c.assinado_em.date(),self.week)
        self.assertEqual(ff._settlement_preview(self.t,self.p2.id,SimpleNamespace(start=previous,end=self.week),[c.vehicle_id])[3],Decimal("630.00"))
        self.assertIn("0 registrada(s)",self.send([rows[c.id]],csrf,stage="confirmar",**form).get_data(as_text=True))
        self.assertEqual(len(self.audits(c)),1)

    def test_retroactive_registration_does_not_duplicate_overlapping_vehicle(self):
        previous=self.week-timedelta(days=7)
        c=self.c3
        c.data_inicio=previous.isoformat()
        c.data_fim=(self.week+timedelta(days=90)).isoformat()
        c.assinado_em=datetime.combine(self.week,datetime.min.time())
        c.dia_vencimento="segunda-feira"
        old=ff.Contract(tenant_id=self.t,vehicle_id=c.vehicle_id,driver_id=c.driver_id,
                        status="Encerrado",data_inicio=previous.isoformat(),data_fim=previous.isoformat(),
                        numero_contrato=f"OLD-{self.t}",periodicidade="Semanal",valor_locacao=Decimal("700"))
        self.db.add(old); self.db.flush()
        self.db.add(ff.ContractEvent(tenant_id=self.t,contract_id=old.id,evento="STATUS_ALTERADO",
            status_novo="Encerrado",criado_em=datetime.combine(previous,datetime.min.time())))
        self.db.commit()
        rows,_,html=self.selection(week=previous)
        self.assertNotIn(c.id,rows)
        self.assertIn("Outro contrato do veículo estava vigente",html)
        self.assertFalse(self.audits(c))

    def test_week_crosses_year(self):
        self.assertIn("Competência semanal",ff._help_context("Como processo a semana anterior?"))
        start,end=ff._periodo_semana_tenant(self.t,date(2026,12,30))
        self.assertEqual((start,end),(date(2026,12,28),date(2027,1,3)))
        start,end=ff._periodo_semana_tenant(self.t,date(2026,12,24))
        self.assertEqual((start,end),(date(2026,12,21),date(2026,12,27)))

    def test_concurrent_double_confirmation(self):
        if not self.pg:
            self.skipTest("Exige PostgreSQL temporário para FOR UPDATE")
        c_id=self.c2.id
        clients=[self.login(self.ua),self.login(self.ua)]
        forms=[]
        for client in clients:
            rows,csrf,_=self.selection(client=client)
            forms.append((rows[c_id],csrf))
        barrier=Barrier(2)
        def worker(i):
            token,csrf=forms[i]
            barrier.wait()
            return self.send([token],csrf,stage="confirmar",client=clients[i]).get_data(as_text=True)
        self.db.commit()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results=list(pool.map(worker,range(2)))
        self.db.expire_all()
        self.assertEqual(len(self.audits(self.c2)),1)
        self.assertEqual(sum("1 registrada(s)" in r for r in results),1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
else:
    # A suíte do repositório também inicializa app.py; mantenha o banco deste teste isolado.
    del BatchTests
    class BatchSubprocessTests(unittest.TestCase):
        def test_batch_integration(self):
            result = subprocess.run([sys.executable, str(Path(__file__).resolve())], cwd=ROOT,
                                    capture_output=True, text=True, timeout=180)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
