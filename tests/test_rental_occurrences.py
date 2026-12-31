import json, re, unittest
from datetime import datetime, timedelta
from decimal import Decimal
import fines_deposits_fixture as fixtures
from services.rental_occurrences import calculate

class CalculationTests(unittest.TestCase):
    def test_real_examples(self):
        start=datetime(2026,12,28)
        self.assertEqual(calculate(900,900,mode='time',direction='discount',start=start,end=start+timedelta(hours=35,minutes=18))['after'],'710.89')
        self.assertEqual(calculate(880,880,mode='fixed',direction='discount',fixed=80)['after'],'800.00')
        self.assertEqual(calculate(700,700,mode='time',direction='discount',start=start,end=start+timedelta(days=2))['after'],'500.00')
        self.assertRaises(ValueError,calculate,900,900,mode='fixed',direction='discount',fixed=900)
        direct=calculate(900,900,mode='duration',direction='discount',hours='35',duration_minutes='18')
        self.assertEqual(direct['after'],'710.89')
        reverse=calculate(900,900,mode='charged',direction='discount',charged='710,89')
        self.assertEqual(reverse['amount'],'-189.11')
        self.assertEqual(reverse['equivalent_minutes'],2118)
        self.assertEqual(calculate(880,880,mode='charged',direction='discount',charged='800')['equivalent_minutes'],916)
        self.assertRaises(ValueError,calculate,900,900,mode='duration',direction='discount',hours='2',duration_minutes='60')
        self.assertRaises(ValueError,calculate,900,900,mode='charged',direction='discount',charged='901')

class OccurrenceTests(fixtures.FineTests):
    # Inherit the fixture setup, not the existing suite in this file.
    def test_occurrence_flow(self):
        ff=fixtures.ff
        week=self.today-timedelta(days=self.today.weekday()+7)
        self.c.status='Ativo';self.c.data_inicio=(week-timedelta(days=10)).isoformat()
        self.c.assinado_em=datetime.combine(week-timedelta(days=10),datetime.min.time())
        self.c.valor_locacao=Decimal('900');self.c.periodicidade='Semanal'
        self.c.dia_vencimento='Segunda-feira'
        ff.db.session.commit()
        path=f'/cobrancas/{self.c.id}/ocorrencias'
        begin=datetime.combine(week,datetime.min.time())
        data=dict(phase='preview',week=week.isoformat(),category='paralisacao',mode='time',direction='discount',
                  start=begin.isoformat(timespec='minutes'),end=(begin+timedelta(hours=35,minutes=18)).isoformat(timespec='minutes'),
                  description='Oficina fictícia',reference='OS-123')
        self.assertEqual(self.tenant[1][-1].get(path).status_code,404)
        self.assertEqual(self.client.get(path).status_code,200)
        direct=self.post(path,**dict(data,mode='duration',hours='35',duration_minutes='18'))
        self.assertEqual(direct.status_code,200)
        self.assertIn('710,89',direct.get_data(as_text=True))
        reverse=self.post(path,**dict(data,mode='charged',charged='710,89'))
        self.assertEqual(reverse.status_code,200)
        self.assertIn('35h18min',reverse.get_data(as_text=True))
        self.assertIn('189,11',reverse.get_data(as_text=True))
        preview=self.post(path,**data)
        self.assertEqual(preview.status_code,200,preview.get_data(as_text=True))
        self.assertIn('710,89',preview.get_data(as_text=True))
        token=re.search(r'name="token" value="([^"]+)"',preview.get_data(as_text=True)).group(1)
        self.assertEqual(ff.BillingAudit.query.filter_by(tenant_id=self.t.id).count(),0)
        # Confirmation creates a pending bill, leaves the original contract untouched.
        res=self.post(path,phase='confirm',token=token,confirmed='1',receipt=self.pdf())
        self.assertEqual(res.status_code,302,res.get_data(as_text=True))
        audit=ff.BillingAudit.query.filter_by(tenant_id=self.t.id).one()
        occurrence=ff.RentalOccurrence.query.filter_by(tenant_id=self.t.id).one()
        self.assertEqual(audit.total_amount,Decimal('710.89'));self.assertEqual(audit.payment_status,'PENDENTE')
        self.assertEqual(self.c.valor_locacao,Decimal('900'))
        self.assertEqual(ff.MessageQueue.query.filter_by(tenant_id=self.t.id).count(),0)
        self.assertEqual(self.post(path,phase='confirm',token=token,confirmed='1').status_code,409)
        self.assertEqual(self.post(path,**dict(data,reference='OS-124')).status_code,400)
        self.assertEqual(self.tenant[1][-1].get(f'/cobrancas/ocorrencias/{occurrence.id}/comprovante').status_code,404)
        self.assertEqual(self.client.get(f'/cobrancas/ocorrencias/{occurrence.id}/comprovante').status_code,200)
        # Additional fixed adjustment uses the original base and preserves first occurrence.
        preview=self.post(path,**dict(data,category='negociado',mode='fixed',fixed='10',reference='ACORDO-1'))
        self.assertEqual(preview.status_code,200,preview.get_data(as_text=True))
        token=re.search(r'name="token" value="([^"]+)"',preview.get_data(as_text=True)).group(1)
        self.assertEqual(self.post(path,phase='confirm',token=token,confirmed='1').status_code,302)
        ff.db.session.refresh(audit)
        self.assertEqual(audit.total_amount,Decimal('700.89'))
        # Actual receipt -> historical settlement. No extra adjustment applied to the repasse.
        audit.payment_status='PAGO'; audit.paid_at=begin+timedelta(days=3);ff.db.session.commit()
        self.assertEqual(self.post(path,**dict(data,reference='OS-999')).status_code,409)
        period=ff.settlement_period(week,ff._settlement_calendars(self.t.id))
        rows,sources,issues,total=ff._settlement_preview(self.t.id,self.i.id,period)
        self.assertFalse(issues);self.assertEqual(total,Decimal('630.80'))
        self.assertEqual(len(rows[0]['items'][0]['occurrences']),2)
        close=self.post('/repasses',action='close',week=week.isoformat(),investor=self.i.id)
        self.assertEqual(close.status_code,302,close.get_data(as_text=True))
        x=ff.OwnerSettlement.query.filter_by(tenant_id=self.t.id).one()
        portal=self.portal('proprietario',self.tenant[0])
        other=self.portal('proprietario',self.tenant[1])
        self.assertIn('Oficina fictícia',portal.get('/portal-proprietario/repasses').get_data(as_text=True))
        self.assertEqual(portal.get(f'/portal-proprietario/repasses/{x.id}/demonstrativo').status_code,200)
        self.assertEqual(portal.get(f'/portal-proprietario/ocorrencias/{occurrence.id}/comprovante').status_code,200)
        self.assertEqual(other.get(f'/portal-proprietario/ocorrencias/{occurrence.id}/comprovante').status_code,404)
        self.assertEqual(ff.OwnerSettlementAdjustment.query.filter_by(tenant_id=self.t.id).count(),0)

if __name__=='__main__':
    suite=unittest.TestSuite([CalculationTests('test_real_examples'),OccurrenceTests('test_occurrence_flow')])
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())
