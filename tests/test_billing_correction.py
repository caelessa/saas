import json,re,uuid,unittest
from datetime import datetime,timedelta
from decimal import Decimal
import fines_deposits_fixture as fixtures

class CorrectionTests(fixtures.FineTests):
    def setup_audit(self,close):
        ff=fixtures.ff
        week=self.today-timedelta(days=self.today.weekday()+7)
        rule=ff.InvestorVehicleRule.query.filter_by(tenant_id=self.t.id,vehicle_id=self.v.id).one()
        rule.percentual_proprietario=82;rule.percentual_locadora=18
        self.c.valor_locacao=700
        audit=ff.BillingAudit(tenant_id=self.t.id,contract_id=self.c.id,billing_date=week,plate=self.v.placa,vehicle_label=self.v.marca_modelo,
            body='Original',base_amount=600,excess_amount=0,total_amount=600,payment_status='PAGO',paid_at=datetime.combine(week+timedelta(days=3),datetime.min.time()),paid_by_id=self.u.id)
        ff.db.session.add(audit);ff.db.session.commit()
        if close:
            res=self.post('/repasses',action='close',week=week.isoformat(),investor=self.i.id)
            self.assertEqual(res.status_code,302)
            x=ff.OwnerSettlement.query.filter_by(tenant_id=self.t.id).one()
            self.assertEqual(x.total,Decimal('492.00'))
            self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='492').status_code,302)
        return audit,week
    def plan(self,audit,target,ref):
        path=f'/cobrancas/auditoria/{audit.id}/retificar'
        res=self.post(path,action='preview',new_base=target,reference=ref,description='Conferência fictícia')
        self.assertEqual(res.status_code,200,res.get_data(as_text=True))
        token=re.search(r'name="token" value="([^"]+)"',res.get_data(as_text=True)).group(1)
        self.assertEqual(self.post(path,action='plan',token=token).status_code,302)
        row=fixtures.ff.BillingCorrection.query.filter_by(tenant_id=self.t.id,audit_id=audit.id,status='PENDENTE').one()
        return path,row,token
    def test_closed_correction(self):
        ff=fixtures.ff;a,week=self.setup_audit(True)
        x=ff.OwnerSettlement.query.filter_by(tenant_id=self.t.id).one();snapshot=x.snapshot
        path,r,token=self.plan(a,'700','REC-1')
        self.assertEqual(self.tenant[1][-1].get(path).status_code,404)
        self.assertEqual(json.loads(r.calculation)['share_delta'],'82.00')
        self.assertEqual(a.total_amount,Decimal('600'))
        self.assertEqual(ff._settlement_balances(x)['balance'],Decimal('0.00'))
        html=self.client.get('/repasses?week='+week.isoformat()).get_data(as_text=True)
        self.assertIn('Simulação com retificações pendentes: R$ 574,00',html)
        self.assertEqual(self.post(path,action='plan',token=token).status_code,409)
        self.assertEqual(self.post(path,action='confirm',correction_id=r.id).status_code,400)
        old_date=a.paid_at
        self.assertEqual(self.post(path,action='confirm',correction_id=r.id,confirmed='1').status_code,302)
        ff.db.session.refresh(a);ff.db.session.refresh(r);ff.db.session.refresh(x)
        self.assertEqual(a.total_amount,Decimal('700'));self.assertEqual(a.paid_at,old_date);self.assertEqual(x.snapshot,snapshot)
        self.assertEqual(self.c.valor_locacao,Decimal('700'))
        h=ff._settlement_balances(x);self.assertEqual(h['total'],Decimal('574'));self.assertEqual(h['paid'],Decimal('492'));self.assertEqual(h['balance'],Decimal('82'))
        self.assertEqual(h['rows'][0]['received'],'700.00')
        summary=ff.resumo_portal_proprietario(self.t.id,self.i.id,week,week+timedelta(days=6))
        self.assertEqual(summary['totals']['repasse_pago'],Decimal('574'))  # RECT não é somado duas vezes.
        self.assertEqual(summary['totals']['resultado_real'],Decimal('574'))
        self.assertEqual(ff.BillingAudit.query.filter_by(tenant_id=self.t.id).count(),1)
        self.assertEqual(ff.OwnerSettlementAdjustment.query.filter_by(tenant_id=self.t.id).count(),1)
        self.assertEqual(self.post(path,action='confirm',correction_id=r.id,confirmed='1').status_code,409)
        self.assertEqual(self.post(f'/repasses/{x.id}/ajustes',nonce=uuid.uuid4().hex,description='Inadequado',reversal=r.adjustment_id).status_code,409)
        self.assertEqual(ff.MessageQueue.query.filter_by(tenant_id=self.t.id).count(),0)
        portal=self.portal('proprietario',self.tenant[0])
        self.assertIn('REC-1',portal.get('/portal-proprietario/repasses').get_data(as_text=True))
        self.assertEqual(portal.get(f'/portal-proprietario/repasses/{x.id}/demonstrativo').status_code,200)
        self.assertEqual(self.portal('proprietario',self.tenant[1]).get(f'/portal-proprietario/repasses/{x.id}/demonstrativo').status_code,404)
        # A correction below already transferred balance may be planned but cannot be confirmed.
        path,r2,_=self.plan(a,'500','REC-2')
        self.assertEqual(self.post(path,action='confirm',correction_id=r2.id,confirmed='1').status_code,409)
        self.assertEqual(self.post(path,action='cancel',correction_id=r2.id).status_code,302)
        ff.db.session.refresh(a);self.assertEqual(a.total_amount,Decimal('700'))
    def test_concurrent_confirmation(self):
        ff=fixtures.ff
        if ff.db.engine.dialect.name!='postgresql': self.skipTest('PostgreSQL required')
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        a,week=self.setup_audit(True)
        path,r,_=self.plan(a,'700','REC-RACE')
        aid,rid,uid,tid=a.id,r.id,self.u.get_id(),self.t.id
        barrier=Barrier(2)
        def confirm(_):
            client=ff.app.test_client()
            with client.session_transaction() as sess:
                sess['_user_id']=uid;sess['_fresh']=True;sess['settlement_csrf']='csrf'
            barrier.wait(timeout=10)
            return client.post(path,data=dict(csrf='csrf',action='confirm',correction_id=rid,confirmed='1')).status_code
        with ThreadPoolExecutor(max_workers=2) as pool: result=sorted(pool.map(confirm,range(2)))
        self.assertEqual(result,[302,409])
        ff.db.session.expire_all()
        self.assertEqual(ff.BillingAudit.query.filter_by(tenant_id=tid,id=aid).one().total_amount,Decimal('700'))
        self.assertEqual(ff.OwnerSettlementAdjustment.query.filter_by(tenant_id=tid).count(),1)
    def test_before_close(self):
        ff=fixtures.ff;a,week=self.setup_audit(False)
        path,r,_=self.plan(a,'700','REC-A')
        self.assertEqual(self.post(path,action='confirm',correction_id=r.id,confirmed='1').status_code,302)
        ff.db.session.refresh(a)
        period=ff.settlement_period(week,ff._settlement_calendars(self.t.id))
        rows,sources,issues,total=ff._settlement_preview(self.t.id,self.i.id,period)
        self.assertFalse(issues);self.assertEqual(total,Decimal('574'));self.assertEqual(len(sources),1)
        self.assertEqual(rows[0]['items'][0]['corrections'][0]['reference'],'REC-A')
        self.assertEqual(self.post('/repasses',action='close',week=week.isoformat(),investor=self.i.id).status_code,302)
        x=ff.OwnerSettlement.query.filter_by(tenant_id=self.t.id).one()
        h=ff._settlement_balances(x);self.assertEqual(h['rows'][0]['received'],'700.00')
        self.assertEqual(h['total'],Decimal('574'))
        self.assertEqual(ff.OwnerSettlementAdjustment.query.filter_by(tenant_id=self.t.id).count(),0)

if __name__=='__main__':
    suite=unittest.TestSuite([CorrectionTests('test_closed_correction'),CorrectionTests('test_before_close'),CorrectionTests('test_concurrent_confirmation')])
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
