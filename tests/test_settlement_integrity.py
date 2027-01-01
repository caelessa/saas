"""Conferência interna de demonstrativos; todos os dados são fictícios."""
import json,unittest,uuid
from decimal import Decimal
from io import BytesIO
from pypdf import PdfReader
from test_billing_reversal import ReversalTests
import fines_deposits_fixture as fixtures

class IntegrityTests(ReversalTests):
    def pdf_response(self,x,portal=None):
        path=f'/portal-proprietario/repasses/{x.id}/demonstrativo' if portal else f'/repasses/{x.id}/demonstrativo'
        return (portal or self.client).get(path)

    def pdf_text(self,response):
        self.assertEqual(response.status_code,200,response.get_data(as_text=True) if response.status_code!=200 else '')
        return ' '.join(' '.join(p.extract_text().split()) for p in PdfReader(BytesIO(response.data)).pages)

    def test_integrity_valid_and_reversed(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case()
        self.assertEqual(ff._settlement_balances(x)['integrity']['status'],'verified',ff._settlement_balances(x)['integrity'])
        path,token=self.token(a)
        self.assertEqual(self.post(path,token=token,confirmed='1',reason='Teste').status_code,302)
        ff.db.session.expire_all()
        h=ff._settlement_balances(x)
        self.assertEqual(h['integrity']['status'],'verified',h['integrity'])
        self.assertEqual(h['total'],Decimal('820'))
        portal=self.portal('proprietario',self.tenant[0])
        pdf=self.pdf_text(self.pdf_response(x,portal))
        for text in ('Integridade financeira verificada','Bruto original','Estornos de lançamentos indevidos','Competência original','Registrado em','Retificação anterior ao estorno integral','já incluído nos descontos'):
            self.assertIn(text,pdf)
        self.assertIn('Integridade financeira verificada',portal.get('/portal-proprietario/repasses').get_data(as_text=True))
        self.assertEqual(self.pdf_response(x,self.portal('proprietario',self.tenant[1])).status_code,404)
        rev=ff.BillingReversal.query.filter_by(audit_id=a.id).one()
        adj=ff.db.session.get(ff.OwnerSettlementAdjustment,rev.adjustment_id)
        adj.amount=Decimal('-375.55');ff.db.session.commit()
        self.assertEqual(ff._settlement_balances(x)['integrity']['status'],'review')
        self.assertEqual(self.pdf_response(x).status_code,409)
        self.assertEqual(self.pdf_response(x,portal).status_code,409)

    def test_integrity_divergent_subtotal_and_history(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case()
        x.total+=Decimal('1'); ff.db.session.commit()
        snapshot=x.snapshot
        h=ff._settlement_balances(x)
        self.assertEqual(h['integrity']['status'],'review')
        self.assertIn('Subtotal',str(h['integrity']['errors']))
        portal=self.portal('proprietario',self.tenant[0])
        for client,url in ((self.client,f'/repasses?week={week}'),(portal,'/portal-proprietario/repasses')):
            response=client.get(url)
            self.assertEqual(response.status_code,200)
            html=response.get_data(as_text=True)
            self.assertIn('Revisão necessária',html)
            self.assertNotIn('Baixar demonstrativo PDF',html)
        self.assertEqual(self.pdf_response(x).status_code,409)
        self.assertEqual(self.pdf_response(x,portal).status_code,409)
        self.assertEqual(x.snapshot,snapshot)
        self.assertEqual(x.total,Decimal('821'))

    def test_integrity_duplicate_source_in_snapshot(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case()
        # Mesmo documento copiado em complemento, ambos subtotais matematicamente corretos.
        s=ff.OwnerSettlementSupplement.query.filter_by(settlement_id=x.id).one()
        ff.db.session.add(ff.OwnerSettlementSupplement(tenant_id=self.t.id,settlement_id=x.id,snapshot=s.snapshot,total=s.total,created_at=self.when,created_by=self.u.id))
        ff.db.session.commit()
        h=ff._settlement_balances(x)
        self.assertEqual(h['integrity']['status'],'review')
        self.assertIn('Cobrança duplicada',str(h['integrity']['errors']))
        self.assertEqual(self.pdf_response(x).status_code,409)

    def test_integrity_overpaid_is_not_a_divergence(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case(closed=True,other=False)
        self.assertEqual(self.post('/repasses',action='pay',week=week.isoformat(),settlement=x.id,nonce=uuid.uuid4().hex,amount='375.56').status_code,302)
        path,token=self.token(a)
        self.assertEqual(self.post(path,token=token,confirmed='1',reason='Teste').status_code,302)
        ff.db.session.expire_all()
        h=ff._settlement_balances(x)
        self.assertEqual(h['integrity']['status'],'verified',h['integrity'])
        self.assertEqual(h['overpaid'],Decimal('375.56'))
        pdf=self.pdf_text(self.pdf_response(x))
        self.assertIn('Pago a maior apurado neste fechamento',pdf)
        self.assertIn('R$ 375,56',pdf)

    def test_integrity_source_mismatch(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case()
        a.total_amount=Decimal('457');ff.db.session.commit()
        self.assertIn('Baixa original divergente',str(ff._settlement_balances(x)['integrity']['errors']))
        self.assertEqual(self.pdf_response(x).status_code,409)

    def test_integrity_legacy_without_items(self):
        ff=fixtures.ff
        week,v,c,a,x,r=self.setup_case(closed=False,other=False)
        x=ff.OwnerSettlement(tenant_id=self.t.id,investor_id=self.i.id,week=week,total=Decimal('200'),
          snapshot=json.dumps([dict(vehicle_id=v.id,plate='LEGADO',received='250',share='200',items=[])]),created_at=self.when,created_by=self.u.id)
        ff.db.session.add(x);ff.db.session.commit()
        self.assertEqual(ff._settlement_balances(x)['integrity']['status'],'partial')
        self.assertIn('Conferência parcial',self.pdf_text(self.pdf_response(x)))

def load_tests(loader,tests,pattern):
    return unittest.TestSuite(IntegrityTests(name) for name in loader.getTestCaseNames(IntegrityTests) if name.startswith('test_integrity_'))

if __name__=='__main__': unittest.main()
