import json,uuid
from datetime import timedelta
from decimal import Decimal
import fines_deposits_fixture as fixtures

class AdjustmentTests(fixtures.FineTests):
    def test_concurrent_adjustments(self):
        ff=fixtures.ff
        if ff.db.engine.dialect.name!="postgresql": self.skipTest("PostgreSQL required")
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        week=self.today-timedelta(days=self.today.weekday()+7)
        x=ff.OwnerSettlement(tenant_id=self.t.id,investor_id=self.i.id,week=week,snapshot=json.dumps([dict(vehicle_id=self.v.id,plate=self.v.placa,received='1000',share='820',items=[])]),total=Decimal('820'),created_at=self.when,created_by=self.u.id)
        ff.db.session.add(x);ff.db.session.commit()
        sid=x.id; uid=self.u.get_id(); today=self.today.isoformat()
        barrier=Barrier(2)
        def attempt(n):
            client=ff.app.test_client()
            with client.session_transaction() as sess:
                sess["_user_id"]=uid;sess["_fresh"]=True;sess["settlement_csrf"]="csrf"
            barrier.wait(timeout=10)
            return client.post(f"/repasses/{sid}/ajustes",data=dict(csrf="csrf",nonce=uuid.uuid4().hex,snapshot_row_index=0,amount="500",kind="debit",category="manutencao",responsibility="proprietario",description="Teste",effective=today,reference=f"NF-{n}",confirmed="1",receipt=self.pdf())).status_code
        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses=list(pool.map(attempt,[1,2]))
        self.assertEqual(sorted(statuses),[302,409])
        ff.db.session.expire_all()
        self.assertEqual(ff._settlement_balances(x)["balance"],Decimal("320"))
 
    def test_vehicle_label_history_and_portal(self):
        ff=fixtures.ff
        week=self.today-timedelta(days=self.today.weekday()+7)
        other_vehicle=self.tenant[1][4]
        other_vehicle.marca_modelo="Do not expose other tenant"
        self.v.marca_modelo="Modelo cadastrado"
        audit=ff.BillingAudit(tenant_id=self.t.id,contract_id=self.c.id,billing_date=week,
              plate=self.v.placa,vehicle_label="Modelo histórico",body="",total_amount=Decimal("1000"))
        ff.db.session.add(audit);ff.db.session.flush()
        rows=[dict(vehicle_id=self.v.id,plate=self.v.placa,received="1000",share="820",items=[{"id":audit.id}]),
              dict(vehicle_id=self.v.id,plate=self.v.placa,received="0",share="0",items=[]),
              dict(vehicle_id=other_vehicle.id,plate=other_vehicle.placa,received="0",share="0",items=[]),
              dict(vehicle_id=self.v.id,plate=self.v.placa,model="Modelo congelado",received="0",share="0",items=[])]
        original=json.dumps(rows)
        x=ff.OwnerSettlement(tenant_id=self.t.id,investor_id=self.i.id,week=week,snapshot=original,total=Decimal("820"),created_at=self.when,created_by=self.u.id)
        ff.db.session.add(x);ff.db.session.flush()
        ff.db.session.add(ff.OwnerSettlementSource(tenant_id=self.t.id,settlement_id=x.id,contract_id=self.c.id,billing_date=week,audit_id=audit.id))
        ff.db.session.commit()
        balances=ff._settlement_balances(x)
        self.assertEqual(balances["rows"][0]["model"],"Modelo histórico")
        self.assertEqual(balances["rows"][1]["model"],"Modelo cadastrado")
        self.assertTrue(balances["rows"][1]["model_current"])
        self.assertNotIn("model",balances["rows"][2])
        self.assertEqual(balances["rows"][3]["model"],"Modelo congelado")
        self.assertEqual(x.snapshot,original)
        self.assertEqual(balances["total"],Decimal("820"))
        portal=self.portal("proprietario",self.tenant[0])
        html=portal.get("/portal-proprietario/repasses").get_data(as_text=True)
        self.assertIn("Modelo histórico",html)
        self.assertIn("Modelo cadastrado (cadastro atual)",html)
        self.assertIn("Modelo congelado",html)
        self.assertNotIn("Do not expose other tenant",html)
        self.assertIn("Modelo não informado",html)
        self.assertEqual(portal.get(f"/portal-proprietario/repasses/{x.id}/demonstrativo").status_code,200)
        ff.db.session.refresh(x)
        self.assertEqual(x.snapshot,original)

    def test_adjustment(self):
        ff=fixtures.ff
        week=self.today-timedelta(days=self.today.weekday()+7)
        original=json.dumps([dict(vehicle_id=self.v.id,plate=self.v.placa,received='1000.00',share='820.00',items=[])])
        x=ff.OwnerSettlement(tenant_id=self.t.id,investor_id=self.i.id,week=week,snapshot=original,total=Decimal('820'),created_at=self.when,created_by=self.u.id)
        ff.db.session.add(x);ff.db.session.commit()
        path=f'/repasses/{x.id}/ajustes'
        nonce=uuid.uuid4().hex
        def adjust(**overrides):
            return self.post(path,**dict(dict(nonce=nonce,snapshot_row_index=0,amount='234.77',kind='debit',category='manutencao',responsibility='proprietario',description='Teste documentado',effective=self.today.isoformat(),reference='NF-123',confirmed='1',receipt=self.pdf()),**overrides))
        self.assertEqual(adjust().status_code,302)
        self.assertEqual(adjust().status_code,302)
        self.assertEqual(adjust(nonce=uuid.uuid4().hex,reference='NF123').status_code,409)
        self.assertEqual(adjust(nonce=uuid.uuid4().hex,reference='NF124',amount='900').status_code,409)
        h=ff._settlement_balances(x)
        self.assertEqual(h['total'],Decimal('585.23'))
        self.assertEqual(x.snapshot,original)
        a=h['adjustments'][0]
        self.assertEqual(self.client.get(f'/repasses/ajustes/{a.id}/comprovante').status_code,200)
        self.assertEqual(self.tenant[1][-1].get(f'/repasses/ajustes/{a.id}/comprovante').status_code,404)
        portal=self.portal('proprietario',self.tenant[0]);other=self.portal('proprietario',self.tenant[1])
        self.assertEqual(portal.get(f'/portal-proprietario/repasses/{x.id}/demonstrativo').status_code,200)
        self.assertEqual(other.get(f'/portal-proprietario/repasses/{x.id}/demonstrativo').status_code,404)
        self.assertEqual(other.get(f'/portal-proprietario/repasses/ajustes/{a.id}/comprovante').status_code,404)
        self.assertIn('585,23',portal.get('/portal-proprietario/repasses').get_data(as_text=True))
        self.assertIn('585,23',self.client.get(f'/repasses?week={week}').get_data(as_text=True))
        self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='585.24').status_code,400)
        self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='585.23').status_code,302)
        self.assertEqual(self.post(path,reversal=a.id,description='Correção',nonce=uuid.uuid4().hex).status_code,302)
        self.assertEqual(self.post(path,reversal=a.id,description='Correção',nonce=uuid.uuid4().hex).status_code,409)
        self.assertEqual(ff._settlement_balances(x)['balance'],Decimal('234.77'))
        f=self.fine()
        self.assertEqual(self.move('quitacao_multa','150',fine=f.id,receipt=self.pdf()).status_code,302)
        self.assertEqual(adjust(nonce=uuid.uuid4().hex,category='multa',fine_id=f.id,reference='AIT1',amount='150').status_code,302)
        self.assertEqual(self.move('cobranca_multa','1',fine=f.id).status_code,409)
        self.assertEqual(x.snapshot,original)

if __name__=='__main__':
    import unittest
    unittest.main()
else:
    del AdjustmentTests
    import subprocess,sys,unittest
    from pathlib import Path
    class AdjustmentSubprocessTests(unittest.TestCase):
        def test_adjustments_integration(self):
            result=subprocess.run([sys.executable,str(Path(__file__).resolve())],capture_output=True,text=True,timeout=180)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
