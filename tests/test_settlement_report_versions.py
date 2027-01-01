"""Immutable releases and operational relink, isolated test database."""
import hashlib, unittest
from decimal import Decimal
from test_billing_reversal import ReversalTests
import fines_deposits_fixture as fixtures

class ReportVersionTests(ReversalTests):
    def test_version_and_relink(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case()
        route=f'/repasses/{x.id}/demonstrativo'
        first=self.client.get(route)
        self.assertEqual(first.status_code,200)
        self.assertEqual(first.headers['X-Report-Version'],'1')
        self.assertEqual(self.client.get(route).data,first.data)
        path,token=self.token(a)
        self.assertEqual(self.post(path,token=token,confirmed='1',reason='Erro fictício').status_code,302)
        rev=ff.BillingReversal.query.filter_by(audit_id=a.id).one()
        second=self.client.get(route)
        self.assertEqual(second.status_code,200)
        self.assertEqual(second.headers['X-Report-Version'],'2')
        self.assertEqual(self.client.get(route+'?version=1').data,first.data)
        self.assertEqual(self.tenant[1][-1].get(route+'?version=1').status_code,404)
        v2,c2,a2=self.create_contract(week,458,'CORRETO')
        relpath=f'/repasses/{x.id}/reconciliacao/{rev.id}'
        self.assertEqual(self.client.post(relpath,data={'action':'pending'}).status_code,403)
        self.assertEqual(self.tenant[1][-1].post(relpath,data={'csrf':'csrf','action':'pending','plate':v2.placa,'reason':'Teste'}).status_code,404)
        self.assertEqual(self.post(relpath,action='pending',plate=v.placa,reason='Teste').status_code,400)
        before=ff._settlement_balances(x)
        self.assertEqual(self.post(relpath,action='pending',plate=v2.placa,reason='Teste').status_code,302)
        self.assertEqual(self.post(relpath,action='pending',plate=v2.placa,reason='Teste').status_code,409)
        self.assertEqual(ff._settlement_balances(x)['total'],before['total'])
        self.assertEqual(ff._settlement_balances(x)['paid'],before['paid'])
        self.assertTrue(ff._settlement_relinks(x)[0]['pending'])
        pending=self.client.get(route)
        self.assertEqual(pending.headers['X-Report-Version'],'3')
        self.assertEqual(self.post(relpath,action='link',audit_id=a2.id).status_code,404)
        self.assertEqual(self.post('/repasses',action='close',week=week.isoformat(),investor=self.i.id,selecao='1',vehicle_ids=[str(v2.id)]).status_code,302)
        self.assertEqual(self.post(relpath,action='link',audit_id=a2.id).status_code,302)
        self.assertFalse(ff._settlement_relinks(x)[0]['pending'])
        self.assertEqual(self.post(relpath,action='link',audit_id=a2.id).status_code,409)
        h=ff._settlement_balances(x)
        self.assertEqual(h['total'],Decimal('1195.56'))
        self.assertEqual(h['paid'],before['paid'])
        latest=self.client.get(route)
        self.assertEqual(latest.headers['X-Report-Version'],'4')
        portal=self.portal('proprietario',self.tenant[0])
        portroute=f'/portal-proprietario/repasses/{x.id}/demonstrativo'
        self.assertEqual(portal.get(portroute).data,latest.data)
        self.assertEqual(portal.get(portroute+'?version=1').data,first.data)
        self.assertEqual(self.portal('proprietario',self.tenant[1]).get(portroute+'?version=1').status_code,404)
        v=ff.OwnerSettlementReportVersion.query.filter_by(settlement_id=x.id,version=1).one()
        self.assertEqual(v.sha256,hashlib.sha256(first.data).hexdigest())
        self.assertIn('Relançamento vinculado',portal.get('/portal-proprietario/repasses').get_data(as_text=True))
        self.assertIn('owner_settlement_report_version',ff.tenant_backup_payload(self.t.id)['dados'])

def load_tests(loader,tests,pattern):
    return unittest.TestSuite([ReportVersionTests('test_version_and_relink')])

if __name__=='__main__': unittest.main()
