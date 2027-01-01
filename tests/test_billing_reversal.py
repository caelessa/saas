"""Estorno integral de contrato indevido, sem transferências ou rede reais."""
import re,uuid,unittest,json
from decimal import Decimal
from datetime import datetime,timedelta
from io import BytesIO
from pypdf import PdfReader
import fines_deposits_fixture as fixtures

class ReversalTests(fixtures.FineTests):
    def create_contract(self,week,amount,plate):
        ff=fixtures.ff
        v=ff.Vehicle(tenant_id=self.t.id,placa=plate,marca_modelo="Carro teste",investor_id=self.i.id,status="Alugado")
        c=ff.Contract(tenant_id=self.t.id,vehicle=v,driver=self.d,status="Ativo",numero_contrato=uuid.uuid4().hex[:15],
                      data_inicio=week.isoformat(),data_fim=(week+timedelta(days=90)).isoformat(),
                      valor_locacao=700,periodicidade="Semanal",dia_vencimento="segunda-feira",
                      codigo_publico=uuid.uuid4().hex[:24],assinado_em=ff.agora_sao_paulo_naive())
        ff.db.session.add_all([v,c]);ff.db.session.flush()
        v.current_contract_id=c.id;v.current_driver_id=self.d.id
        ff.db.session.add(ff.InvestorVehicleRule(tenant_id=self.t.id,vehicle_id=v.id,investor_id=self.i.id,
            percentual_proprietario=82,percentual_locadora=18,vigencia_inicio=week))
        a=ff.BillingAudit(tenant_id=self.t.id,contract_id=c.id,billing_date=week,plate=plate,vehicle_label=v.marca_modelo,
            body="Teste",base_amount=amount,total_amount=amount,excess_amount=0,payment_status="PAGO",
            paid_at=datetime.combine(week+timedelta(days=3),datetime.min.time()),paid_by_id=self.u.id,
            receipt_token=uuid.uuid4().hex)
        ff.db.session.add(a);ff.db.session.commit()
        return v,c,a

    def setup_case(self,closed=True,other=True):
        ff=fixtures.ff
        week=self.today-timedelta(days=self.today.weekday()+7)
        x=None
        if other:
            v0,c0,a0=self.create_contract(week,1000,"OUTRO")
            self.assertEqual(self.post('/repasses',action='close',week=week.isoformat(),investor=self.i.id).status_code,302)
            x=ff.OwnerSettlement.query.filter_by(tenant_id=self.t.id).one()
            self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='820').status_code,302)
        v,c,a=self.create_contract(week,700,"ERRADO")
        path=f'/cobrancas/auditoria/{a.id}/retificar'
        response=self.post(path,action='preview',new_base='458',reference='RET-ERRADO',description='Ajuste fictício')
        token=re.search(r'name="token" value="([^"]+)"',response.get_data(as_text=True)).group(1)
        self.assertEqual(self.post(path,action='plan',token=token).status_code,302)
        r=ff.BillingCorrection.query.filter_by(tenant_id=self.t.id,audit_id=a.id).one()
        self.assertEqual(self.post(path,action='confirm',correction_id=r.id,confirmed='1').status_code,302)
        if closed:
            self.assertEqual(self.post('/repasses',action='close',week=week.isoformat(),investor=self.i.id,selecao='1',vehicle_ids=[str(v.id)]).status_code,302)
            x=ff.OwnerSettlement.query.filter_by(tenant_id=self.t.id).one()
        return week,v,c,a,x,r

    def token(self,a):
        path=f'/cobrancas/auditoria/{a.id}/estornar-indevido'
        resp=self.client.get(path)
        self.assertEqual(resp.status_code,200,resp.get_data(as_text=True))
        return path,re.search(r'name="token" value="([^"]+)"',resp.get_data(as_text=True)).group(1)

    def test_reversal_complete_and_correct_vehicle(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case()
        before=x.snapshot
        supplements=[(s.id,s.snapshot,s.total) for s in ff.OwnerSettlementSupplement.query.filter_by(settlement_id=x.id).all()]
        before_paid=[(p.id,p.amount,p.paid_at) for p in ff.OwnerSettlementPayment.query.filter_by(settlement_id=x.id).all()]
        before_date=a.paid_at
        self.assertEqual(ff._settlement_balances(x)['total'],Decimal('1195.56'))
        path,token=self.token(a)
        self.assertEqual(self.tenant[1][-1].get(path).status_code,404)
        self.assertEqual(self.client.post(path,data={'token':token}).status_code,403)
        self.assertEqual(self.post(path,token=token,reason='Erro de veículo').status_code,400)
        queued=ff.MessageQueue(tenant_id=self.t.id,recipient='000',body='Teste',related_entity='Cobranca',related_entity_id=a.id,status='AGENDADA')
        ff.db.session.add(queued);ff.db.session.commit()
        self.assertEqual(self.post(path,token=token,confirmed='1',reason='Erro de veículo').status_code,302)
        ff.db.session.expire_all()
        self.assertEqual(a.payment_status,'ESTORNADO'); self.assertEqual(a.total_amount,Decimal('458'));self.assertEqual(a.paid_at,before_date)
        self.assertEqual(c.status,'Cancelado');self.assertEqual(v.status,'Disponível');self.assertIsNone(v.current_contract_id)
        self.assertEqual(r.status,'CONFIRMADA')
        self.assertEqual(queued.status,'CANCELADA')
        h=ff._settlement_balances(x)
        self.assertEqual(h['total'],Decimal('820'));self.assertEqual(h['paid'],Decimal('820'))
        wrong=next(row for row in h['rows'] if row['vehicle_id']==v.id)
        self.assertEqual(Decimal(wrong['received']),0);self.assertEqual(Decimal(wrong['net']),0)
        self.assertEqual(x.snapshot,before)
        self.assertEqual([(s.id,s.snapshot,s.total) for s in ff.OwnerSettlementSupplement.query.filter_by(settlement_id=x.id).all()],supplements)
        self.assertEqual([(p.id,p.amount,p.paid_at) for p in ff.OwnerSettlementPayment.query.filter_by(settlement_id=x.id).all()],before_paid)
        rev=ff.BillingReversal.query.filter_by(audit_id=a.id).one()
        self.assertEqual(rev.share,Decimal('375.56'))
        self.assertEqual(self.post(path,token=token,confirmed='1',reason='Replay').status_code,409)
        self.assertEqual(self.post(f'/cobrancas/auditoria/{a.id}/pago').status_code,409)
        self.assertEqual(self.post(f'/cobrancas/auditoria/{a.id}/reabrir').status_code,409)
        self.assertEqual(self.client.get('/pagamento/'+a.receipt_token).status_code,410)
        self.assertEqual(self.post(f'/repasses/{x.id}/ajustes',nonce=uuid.uuid4().hex,description='Não permitido',reversal=rev.adjustment_id).status_code,409)
        self.assertEqual(ff.resumo_portal_proprietario(self.t.id,self.i.id,week,week+timedelta(days=6),vehicle_id=v.id)['totals']['repasse_pago'],Decimal('0'))
        self.assertIn('Estornado',self.client.get('/cobrancas').get_data(as_text=True))
        portal=self.portal('proprietario',self.tenant[0])
        self.assertIn('Estorno de lançamento indevido',portal.get('/portal-proprietario/repasses').get_data(as_text=True))
        pdf=portal.get(f'/portal-proprietario/repasses/{x.id}/demonstrativo')
        self.assertEqual(pdf.status_code,200)
        self.assertIn('ESTORNADO'," ".join(p.extract_text() for p in PdfReader(BytesIO(pdf.data)).pages))
        self.assertEqual(self.portal('proprietario',self.tenant[1]).get(f'/portal-proprietario/repasses/{x.id}/demonstrativo').status_code,404)
        # A nova cobrança válida entra pelo fluxo normal, sem transferência adicional.
        newv,newc,newa=self.create_contract(week,458,"CORRETO")
        self.assertEqual(self.post('/repasses',action='close',week=week.isoformat(),investor=self.i.id,selecao='1',vehicle_ids=[str(newv.id)]).status_code,302)
        h=ff._settlement_balances(x)
        self.assertEqual(h['total'],Decimal('1195.56'));self.assertEqual(h['paid'],Decimal('820'))
        self.assertEqual(ff.OwnerSettlementPayment.query.filter_by(settlement_id=x.id).count(),1)
        self.assertEqual(ff.resumo_portal_proprietario(self.t.id,self.i.id,week,week+timedelta(days=6),vehicle_id=newv.id)['totals']['repasse_pago'],Decimal('375.56'))

    def test_reversal_open_and_unsafe_cases(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case(closed=False,other=False)
        path,token=self.token(a)
        extra=ff.BillingAudit(tenant_id=self.t.id,contract_id=c.id,billing_date=week+timedelta(days=7),
            body='Outra cobrança',base_amount=700,total_amount=700,payment_status='PENDENTE')
        ff.db.session.add(extra);ff.db.session.commit()
        self.assertEqual(self.post(path,token=token,reason='Erro',confirmed='1').status_code,409)
        ff.db.session.delete(extra);ff.db.session.commit()
        path,token=self.token(a)
        self.assertEqual(self.post(path,token=token,reason='Erro',confirmed='1').status_code,302)
        self.assertEqual(ff.OwnerSettlementAdjustment.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff._settlement_preview(self.t.id,self.i.id,ff.settlement_period(week,ff._settlement_calendars(self.t.id)))[3],Decimal('0'))

    def test_reversal_preserves_general_overpayment(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case(closed=True,other=False)
        self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='375.56').status_code,302)
        path,token=self.token(a)
        self.assertEqual(self.post(path,token=token,reason='Erro',confirmed='1').status_code,302)
        h=ff._settlement_balances(x)
        self.assertEqual(h['total'],Decimal('0'));self.assertEqual(h['paid'],Decimal('375.56'));self.assertEqual(h['overpaid'],Decimal('375.56'))

    def test_reversal_blocks_specific_payment(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case(closed=True,other=False)
        self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='100',snapshot_row_index='0').status_code,302)
        self.assertEqual(self.client.get(f'/cobrancas/auditoria/{a.id}/estornar-indevido').status_code,409)
        self.assertEqual(a.payment_status,'PAGO')

    def test_reversal_concurrent_confirmation(self):
        ff=fixtures.ff
        if ff.db.engine.dialect.name!='postgresql': self.skipTest('PostgreSQL required')
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        week,v,c,a,x,r=self.setup_case()
        path,token=self.token(a)
        uid,aid=self.u.get_id(),a.id
        with self.client.session_transaction() as sess:
            csrf=sess['settlement_csrf']
        barrier=Barrier(2)
        def confirm(_):
            client=ff.app.test_client()
            with client.session_transaction() as sess:
                sess['_user_id']=uid;sess['_fresh']=True;sess['settlement_csrf']=csrf
            barrier.wait(timeout=10)
            return client.post(path,data=dict(csrf=csrf,token=token,reason='Erro',confirmed='1')).status_code
        with ThreadPoolExecutor(max_workers=2) as pool: result=sorted(pool.map(confirm,range(2)))
        self.assertEqual(result,[302,409])
        ff.db.session.expire_all()
        self.assertEqual(ff.BillingReversal.query.filter_by(audit_id=aid).count(),1)
        self.assertEqual(ff._settlement_balances(x)['total'],Decimal('820'))

def load_tests(loader,tests,pattern):
    return unittest.TestSuite(ReversalTests(name) for name in loader.getTestCaseNames(ReversalTests) if name.startswith('test_reversal_'))

if __name__=='__main__': unittest.main()
