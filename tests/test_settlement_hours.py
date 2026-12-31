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
        ff.db.session.refresh(a);ff.db.session.refresh(x)
        self.assertEqual(a.total_amount,Decimal('900'));self.assertEqual(x.snapshot,original)
        self.assertEqual(ff.OwnerSettlementPayment.query.filter_by(tenant_id=self.t.id).count(),1)
        self.assertEqual(ff.OwnerSettlementAdjustment.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff.BillingCorrection.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff.RentalOccurrence.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff.MessageQueue.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(ff._settlement_balances(x)['balance'],Decimal('27.11'))

if __name__=='__main__':
    suite=unittest.TestSuite([CalcTests('test_examples'),HoursTests('test_information_only')])
    raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
