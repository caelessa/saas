import unittest,uuid,json
from datetime import datetime,timedelta
from decimal import Decimal
import fines_deposits_fixture as fixtures
from services.rental_occurrences import estimate_from_paid_share

class CalcTests(unittest.TestCase):
    def test_examples(self):
        r=estimate_from_paid_share('900','82','710,89')
        self.assertEqual((r['expected'],r['difference'],r['hours'],r['remaining_minutes']),('738.00','27.11',6,10))
        self.assertEqual(estimate_from_paid_share('900','82','738')['minutes'],0)
        self.assertRaises(ValueError,estimate_from_paid_share,'900','82','800')
        self.assertRaises(ValueError,estimate_from_paid_share,'900','0','10')
        self.assertRaises(ValueError,estimate_from_paid_share,'900','82','0')

class HoursTests(fixtures.FineTests):
    def test_information_only(self):
        ff=fixtures.ff
        week=self.today-timedelta(days=self.today.weekday()+7)
        rule=ff.InvestorVehicleRule.query.filter_by(tenant_id=self.t.id,vehicle_id=self.v.id).one()
        rule.percentual_proprietario=82;rule.percentual_locadora=18
        a=ff.BillingAudit(tenant_id=self.t.id,contract_id=self.c.id,billing_date=week,plate=self.v.placa,vehicle_label=self.v.marca_modelo,
         body='Fixture',base_amount=900,excess_amount=0,total_amount=900,payment_status='PAGO',paid_at=datetime.combine(week+timedelta(days=3),datetime.min.time()))
        ff.db.session.add(a);ff.db.session.commit()
        self.assertEqual(self.post('/repasses',action='close',week=week.isoformat(),investor=self.i.id).status_code,302)
        x=ff.OwnerSettlement.query.filter_by(tenant_id=self.t.id).one()
        path=f'/repasses/conferir-horas/{a.id}'
        self.assertEqual(self.client.get(path).status_code,409)
        correction=f'/cobrancas/auditoria/{a.id}/retificar'
        self.assertNotIn('data-hours-calculator',self.client.get(correction).get_data(as_text=True))
        self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='710.89').status_code,302)
        original=x.snapshot
        page=self.client.get(correction).get_data(as_text=True)
        self.assertIn('data-hours-calculator',page)
        self.assertIn('Repasse líquido de aluguel efetivamente pago',page)
        self.assertIn('Retificar aluguel bruto registrado',page)
        self.assertIn('settlement_hours.js',page)
        self.assertIn('action="'+path+'"',page)
        self.assertEqual(self.tenant[1][-1].get(correction).status_code,404)
        auto=self.post(path,weekly='900',paid='710,89',automatic='1').get_json()
        self.assertIsNone(auto['error'])
        self.assertEqual((auto['result']['hours'],auto['result']['remaining_minutes']), (6,10))
        invalid=self.post(path,weekly='900',paid='800',automatic='1').get_json()
        self.assertIsNone(invalid['result']);self.assertTrue(invalid['error'])
        self.assertEqual(self.tenant[1][-1].post(path,data={'csrf':'csrf','weekly':'900','paid':'710.89','automatic':'1'}).status_code,404)
        self.assertEqual(self.client.post(path,data={'csrf':'wrong','weekly':'900','paid':'710.89','automatic':'1'}).status_code,403)
        self.assertEqual(self.client.get(path).status_code,200)
        self.assertIn(self.v.placa,self.client.get('/repasses/conferir-horas?contract_id='+str(self.c.id)).get_data(as_text=True))
        self.assertEqual(self.tenant[1][-1].get(path).status_code,404)
        self.assertEqual(self.tenant[1][-1].get('/repasses/conferir-horas?contract_id='+str(self.c.id)).status_code,404)
        self.assertEqual(self.client.post(path,data={'csrf':'wrong','weekly':'900','paid':'710.89','confirmed':'1'}).status_code,403)
        html=self.post(path,weekly='900',paid='710,89',confirmed='1').get_data(as_text=True)
        self.assertIn('6h10min',html);self.assertIn('27,11',html);self.assertIn('738,00',html)
        self.assertNotIn('6h10min',self.post(path,weekly='900',paid='710,89').get_data(as_text=True))
        # Save only after explicit confirmation, using a server-signed estimate.
        from io import BytesIO
        save=path+'/salvar'
        token=auto['save_token'];self.assertTrue(token)
        self.assertFalse(self.post(path,weekly='900',paid='738',automatic='1').get_json()['save_token'])
        data=dict(token=token,occurred_on=week.isoformat(),description='Paralisação fictícia em oficina',confirmed='1',inline='1')
        self.assertEqual(self.post(save,**dict(data,confirmed='')).status_code,400)
        self.assertEqual(self.post(save,**dict(data,occurred_on=(week-timedelta(days=1)).isoformat())).status_code,400)
        self.assertEqual(self.post(save,**dict(data,token='fake')).status_code,400)
        self.assertEqual(self.tenant[1][-1].post(save,data=dict(data,csrf='csrf')).status_code,404)
        self.assertEqual(self.post(save,**data,receipt=(BytesIO(b'wrong'),'bad.pdf')).status_code,400)
        response=self.post(save,**data,receipt=self.pdf())
        self.assertEqual(response.status_code,302);self.assertIn(correction,response.location)
        check=ff.SettlementDowntimeCheck.query.filter_by(tenant_id=self.t.id).one()
        self.assertEqual(json.loads(check.calculation)['difference'],'27.11')
        self.assertEqual(check.vehicle_id,self.v.id)
        self.assertIn('Paralisação fictícia',self.client.get(correction).get_data(as_text=True))
        self.assertEqual(self.post(save,**data).status_code,409)
        self.assertFalse(self.post(path,weekly='900',paid='710.89',automatic='1').get_json()['save_token'])
        portal=self.portal('proprietario',self.tenant[0])
        other=self.portal('proprietario',self.tenant[1])
        self.assertIn('6h10min',portal.get('/portal-proprietario/repasses').get_data(as_text=True))
        portal_html=portal.get('/portal-proprietario/repasses').get_data(as_text=True)
        self.assertIn('data-settlement-pdf',portal_html)
        self.assertIn('settlement_pdf_share.js',portal_html)
        self.assertIn('Preparar PDF para salvar ou compartilhar',portal_html)
        self.assertNotIn('Paralisação fictícia',other.get('/portal-proprietario/repasses').get_data(as_text=True))
        proof=f'/portal-proprietario/repasses/ocorrencias-paralisacao/{check.id}/comprovante'
        self.assertEqual(portal.get(proof).status_code,200)
        self.assertEqual(other.get(proof).status_code,404)
        # Same tenant but different historical owner also cannot access the proof.
        unrelated=ff.Investor(tenant_id=self.t.id,nome='Outro proprietário');ff.db.session.add(unrelated);ff.db.session.commit()
        unrelated_portal=self.portal('proprietario',(self.t,self.u,self.d,unrelated,self.v,self.c,self.client))
        self.assertEqual(unrelated_portal.get(proof).status_code,404)
        self.assertNotIn('Paralisação fictícia',unrelated_portal.get('/portal-proprietario/repasses').get_data(as_text=True))
        history=f'/portal-proprietario/veiculos/{self.v.id}/historico'
        self.assertIn('Paralisação fictícia',portal.get(history).get_data(as_text=True))
        self.assertIn('6h10min',self.client.get(f'/veiculos/{self.v.id}/historico').get_data(as_text=True))
        pdf=portal.get(f'/portal-proprietario/repasses/{x.id}/demonstrativo')
        self.assertEqual(pdf.status_code,200)
        from pypdf import PdfReader
        self.assertIn('6h10min',' '.join(p.extract_text() for p in PdfReader(BytesIO(pdf.data)).pages))
        cancel=f'/repasses/conferir-horas/ocorrencias/{check.id}/cancelar'
        self.assertEqual(self.tenant[1][-1].post(cancel,data={'csrf':'csrf','reason':'Teste'}).status_code,404)
        self.assertEqual(self.post(cancel,reason='Conferência substituída').status_code,302)
        self.assertIn('Cancelada',portal.get('/portal-proprietario/repasses').get_data(as_text=True))
        self.assertEqual(self.post(save,**data).status_code,403)
        fresh=self.post(path,weekly='900',paid='710.89',automatic='1').get_json()['save_token']
        self.assertTrue(fresh)
        self.assertEqual(self.post(save,**dict(data,token=fresh)).status_code,302)
        self.assertEqual(ff.SettlementDowntimeCheck.query.filter_by(tenant_id=self.t.id).count(),2)
        self.assertEqual(ff.SettlementDowntimeCheck.query.filter_by(tenant_id=self.t.id,active_audit_id=a.id).count(),1)
        self.assertIn('settlement_downtime_check',ff.tenant_backup_payload(self.t.id)['dados'])
        ff.db.session.refresh(a);ff.db.session.refresh(x)
        self.assertEqual(a.total_amount,Decimal('900'));self.assertEqual(x.snapshot,original)
        self.assertEqual(ff.OwnerSettlementPayment.query.filter_by(tenant_id=self.t.id).count(),1)
        self.assertEqual(ff.OwnerSettlementAdjustment.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff.BillingCorrection.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff.RentalOccurrence.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff.MessageQueue.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff._settlement_balances(x)['balance'],Decimal('27.11'))

    def test_financial_adjustment(self):
        ff=fixtures.ff
        from io import BytesIO
        from pypdf import PdfReader
        week=self.today-timedelta(days=self.today.weekday()+7)
        rule=ff.InvestorVehicleRule.query.filter_by(tenant_id=self.t.id,vehicle_id=self.v.id).one()
        rule.percentual_proprietario=82;rule.percentual_locadora=18
        a=ff.BillingAudit(tenant_id=self.t.id,contract_id=self.c.id,billing_date=week,plate=self.v.placa,vehicle_label=self.v.marca_modelo,
         body='Fixture',base_amount=900,excess_amount=0,total_amount=900,payment_status='PAGO',paid_at=datetime.combine(week+timedelta(days=3),datetime.min.time()))
        ff.db.session.add(a);ff.db.session.commit()
        self.assertEqual(self.post('/repasses',action='close',week=week.isoformat(),investor=self.i.id).status_code,302)
        x=ff.OwnerSettlement.query.filter_by(tenant_id=self.t.id).one()
        self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='721.60',snapshot_row_index='0').status_code,302)
        original=x.snapshot
        payment=ff.OwnerSettlementPayment.query.filter_by(tenant_id=self.t.id,settlement_id=x.id).one()
        payment_id,paid_at=payment.id,payment.paid_at
        path=f'/repasses/conferir-horas/{a.id}'
        token=self.post(path,weekly='900',paid='710.89',automatic='1').get_json()['save_token']
        data=dict(token=token,occurred_on=week.isoformat(),description='Paralisação teste',confirmed='1')
        self.assertEqual(self.post(path+'/salvar',**data).status_code,302)
        check=ff.SettlementDowntimeCheck.query.filter_by(tenant_id=self.t.id).one()
        apply=f'/repasses/conferir-horas/ocorrencias/{check.id}/aplicar'
        cancel=f'/repasses/conferir-horas/ocorrencias/{check.id}/cancelar'
        self.assertIn('Aplicar ajuste financeiro',self.client.get(path).get_data(as_text=True))
        ff.db.session.add(ff.VehicleInvestment(tenant_id=self.t.id,investor_id=self.i.id,vehicle_id=self.v.id,capital_proprio=10000));ff.db.session.commit()
        def summary(start=week,end=week+timedelta(days=6),**kwargs):
            return ff.resumo_portal_proprietario(self.t.id,self.i.id,start,end,**kwargs)
        def assert_result(expected):
            d=summary()
            expected=Decimal(expected)
            self.assertEqual(d['totals']['repasse_pago'],expected)
            self.assertEqual(d['totals']['resultado_real'],expected)
            self.assertEqual(d['totals']['pago'],Decimal('900'))
            self.assertEqual(d['vehicles'][0]['resultado_real'],expected)
            self.assertEqual(d['vehicles'][0]['roi_periodo'],expected/100)
            self.assertEqual(d['totals']['roi_periodo'],expected/100)
            self.assertEqual(sum(Decimal(str(m['pago'])) for m in d['months']),expected)
            self.assertEqual(summary(vehicle_id=self.v.id)['totals']['resultado_real'],expected)
            self.assertEqual(summary(placa=self.v.placa)['totals']['resultado_real'],expected)
            self.assertEqual(summary(start=week+timedelta(days=1))['totals']['resultado_real'],Decimal('0'))
            other_t,_,_,other_i,_,_,_=self.tenant[1]
            self.assertEqual(ff.resumo_portal_proprietario(other_t.id,other_i.id,week,week+timedelta(days=6))['totals']['resultado_real'],Decimal('0'))
        assert_result('738')  # Registro informativo ainda não é desconto.
        self.assertEqual(self.post(apply).status_code,400)
        self.assertEqual(self.tenant[1][-1].post(apply,data={'csrf':'csrf','financial_confirmed':'1'}).status_code,404)
        self.assertEqual(self.post(apply,financial_confirmed='1').status_code,302)
        self.assertEqual(self.post(apply,financial_confirmed='1').status_code,409)
        h=ff._settlement_balances(x)
        self.assertEqual((h['gross'],h['total'],h['paid'],h['balance'],h['overpaid']),tuple(map(Decimal,['738','710.89','721.60','-10.71','10.71'])))
        self.assertEqual(h['rows'][0]['net'],'710.89')
        assert_result('710.89')
        self.assertEqual(h['rows'][0]['overpaid'],'10.71')
        adj=h['adjustments'][0]
        self.assertEqual(adj.origin_key,'DOWN:'+str(check.id))
        self.assertEqual(adj.amount,Decimal('-27.11'))
        self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='1').status_code,400)
        self.assertEqual(self.post(f'/repasses/{x.id}/ajustes',nonce=uuid.uuid4().hex,description='Estorno indevido',reversal=adj.id).status_code,409)
        self.assertEqual(self.post(f'/repasses/{x.id}/ajustes',nonce=uuid.uuid4().hex,description='Duplicidade',snapshot_row_index=0,amount='1',kind='debit',category='manutencao',effective=self.today.isoformat(),responsibility='proprietario',confirmed='1',reference='Nova referência').status_code,409)
        self.assertEqual(self.post(f'/cobrancas/auditoria/{a.id}/retificar',action='preview',new_base='866.94',reference='Retificação duplicada',description='Manutenção').status_code,409)
        portal=self.portal('proprietario',self.tenant[0])
        other=self.portal('proprietario',self.tenant[1])
        page=portal.get('/portal-proprietario/repasses').get_data(as_text=True)
        for v in ('710,89','10,71','Pago a maior','Ajuste financeiro aplicado','6h10min'):
            self.assertIn(v,page)
        self.assertNotIn('Paralisação teste',other.get('/portal-proprietario/repasses').get_data(as_text=True))
        page=self.client.get('/repasses?week='+week.isoformat()+'&status=overpaid').get_data(as_text=True)
        self.assertIn('10,71',page);self.assertIn(self.v.placa,page)
        pdf=portal.get(f'/portal-proprietario/repasses/{x.id}/demonstrativo')
        self.assertEqual(pdf.status_code,200)
        page=' '.join(p.extract_text() for p in PdfReader(BytesIO(pdf.data)).pages)
        self.assertIn('Pago a maior',page); self.assertIn('710,89',page);self.assertIn('6h10min',page)
        self.assertEqual(self.post(cancel,reason='Estorno de teste').status_code,302)
        h=ff._settlement_balances(x)
        self.assertEqual(h['balance'],Decimal('16.40'));self.assertEqual(len(h['adjustments']),2)
        self.assertEqual(h['adjustments'][1].reversal_of,adj.id)
        assert_result('738')
        self.assertEqual(self.post(apply,financial_confirmed='1').status_code,409)
        # New occurrence and adjustment in one transaction; altered base denied atomically.
        token=self.post(path,weekly='950',paid='710.89',automatic='1').get_json()['save_token']
        self.assertEqual(self.post(path+'/salvar',**dict(data,token=token,financial_confirmed='1')).status_code,409)
        self.assertEqual(ff.SettlementDowntimeCheck.query.filter_by(tenant_id=self.t.id).count(),1)
        token=self.post(path,weekly='900',paid='582.93',automatic='1').get_json()['save_token']
        self.assertEqual(self.post(path+'/salvar',**dict(data,token=token,financial_confirmed='1')).status_code,302)
        self.assertEqual(ff._settlement_balances(x)['balance'],Decimal('-138.67'))
        self.assertEqual(ff.OwnerSettlementAdjustment.query.filter_by(tenant_id=self.t.id).count(),3)
        assert_result('582.93')
        dashboard=portal.get('/portal-proprietario?inicio='+week.isoformat()+'&fim='+(week+timedelta(days=6)).isoformat())
        self.assertEqual(dashboard.status_code,200)
        html=dashboard.get_data(as_text=True)
        chart=html.split('id="actualVehicleChart"',1)[1].split('</section>',1)[0]
        self.assertIn('582,93',chart)
        self.assertNotIn('738,00',chart)
        self.assertIn('const resultadoRealTotal=582.93',html)
        self.assertIn('"pago": 582.93',html)
        self.assertIn('5,83%',html)
        ff.db.session.refresh(a);ff.db.session.refresh(x);ff.db.session.refresh(payment)
        self.assertEqual(a.total_amount,Decimal('900'));self.assertEqual(x.snapshot,original)
        self.assertEqual((payment.id,payment.paid_at,payment.amount),(payment_id,paid_at,Decimal('721.60')))
        self.assertEqual(ff.OwnerSettlementPayment.query.filter_by(tenant_id=self.t.id).count(),1)
        self.assertEqual(ff.BillingCorrection.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff.MessageQueue.query.filter_by(tenant_id=self.t.id).count(),0)

if __name__=='__main__':
    suite=unittest.TestSuite([CalcTests('test_examples'),HoursTests('test_information_only'),HoursTests('test_financial_adjustment')])
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
