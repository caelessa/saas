"""HTTP and ledger tests; isolated temporary database, no external communication."""
import os, sys, tempfile, unittest, uuid
from datetime import datetime,timedelta
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

class FineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global ff
        tmp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        uri="sqlite:///"+tmp.name+"/db.sqlite"
        if os.getenv("FF_TEST_LOCAL_PG")=="1":
            import pgserver
            pg=pgserver.get_server(tmp.name,cleanup_mode="stop")
            cls.addClassCleanup(pg.cleanup)
            uri=pg.get_uri()
        cls.enterClassContext(patch.dict(os.environ,{"DATABASE_URL":uri,"SECRET_KEY":"test-only"},clear=True))
        cls.enterClassContext(patch("requests.sessions.Session.request",side_effect=AssertionError("No network")))
        import app as ff
        assert ff.app.config["SQLALCHEMY_DATABASE_URI"]==uri
        ff.app.testing=True
        with ff.app.app_context():
            cls.addClassCleanup(ff.db.engine.dispose)
        from flask.testing import FlaskClient
        class IsolatedClient(FlaskClient):
            def open(self,*args,**kwargs):
                with ff.app.app_context():
                    return super().open(*args,**kwargs)
        ff.app.test_client_class=IsolatedClient
        ff.storage.local_root=Path(tmp.name)/"uploads"
    def setUp(self):
        self.enterContext(ff.app.app_context())
        self.addCleanup(ff.db.session.remove)
        self.today=ff.agora_sao_paulo_naive().date()
        self.when=ff.agora_sao_paulo_naive()-timedelta(days=3)
        self.tenant=[]
        for n in range(2):
            t=ff.Tenant(nome="Fictional "+str(n));ff.db.session.add(t);ff.db.session.flush()
            k=uuid.uuid4().hex[:8]
            u=ff.User(tenant_id=t.id,nome="Admin",email=k+"@test.invalid",senha="fake")
            d=ff.Driver(tenant_id=t.id,nome="Driver "+k)
            i=ff.Investor(tenant_id=t.id,nome="Owner "+k)
            ff.db.session.add_all([u,d,i]);ff.db.session.flush()
            v=ff.Vehicle(tenant_id=t.id,placa=k,marca_modelo="Car",investor_id=i.id)
            c=ff.Contract(tenant_id=t.id,driver=d,vehicle=v,status="Encerrado",numero_contrato=k,
                data_inicio=(self.today-timedelta(days=10)).isoformat(),data_fim=self.today.isoformat(),
                assinado_em=self.when-timedelta(days=5),caucao=Decimal("2000"),texto_final="Abatimento permitido.")
            ff.db.session.add_all([v,c]);ff.db.session.flush()
            ff.db.session.add_all([ff.ContractEvent(tenant_id=t.id,contract_id=c.id,evento="STATUS_ALTERADO",status_novo="Encerrado",criado_em=self.when+timedelta(days=1)),
                ff.InvestorVehicleRule(tenant_id=t.id,investor_id=i.id,vehicle_id=v.id,percentual_proprietario=90,percentual_locadora=10,vigencia_inicio=self.today-timedelta(days=20))])
            ff.db.session.commit()
            client=ff.app.test_client()
            with client.session_transaction() as sess:
                sess["_user_id"]=u.get_id();sess["_fresh"]=True;sess["settlement_csrf"]="csrf"
            self.tenant.append((t,u,d,i,v,c,client))
        self.t,self.u,self.d,self.i,self.v,self.c,self.client=self.tenant[0]
    def post(self,path,**data):
        return self.client.post(path,data={"csrf":"csrf",**data})
    def pdf(self):
        return BytesIO(b"%PDF-1.4\nfixture"),"receipt.pdf"
    def fine(self):
        data=dict(vehicle=self.v.id,happened=self.when.strftime("%Y-%m-%dT%H:%M"),agency="TEST",auto="12345",description="Infração fictícia",amount="195.23",notification=self.pdf())
        self.assertEqual(self.post("/multas/nova",**data).status_code,302)
        f=ff.TrafficFine.query.filter_by(tenant_id=self.t.id).one()
        data["notification"]=self.pdf()
        self.assertEqual(self.post("/multas/nova",**data).status_code,409)
        self.assertIn(self.c.numero_contrato,self.client.get(f"/multas/{f.id}").get_data(as_text=True))
        self.assertEqual(self.post(f"/multas/{f.id}",contract=self.c.id,confirmed="1").status_code,302)
        return f
    def move(self,kind,amount="0",**data):
        return self.post("/multas-caucao/movimento",kind=kind,amount=amount,reason="Teste",effective=self.today.isoformat(),**{"nonce":uuid.uuid4().hex,**data})
    def portal(self,role,fixture):
        t,u,d,i,v,c,_=fixture
        obj=ff.DriverAccess(tenant_id=t.id,driver_id=d.id,email=uuid.uuid4().hex+"@test.invalid",senha="fake") if role=="motorista" else ff.InvestorAccess(tenant_id=t.id,investor_id=i.id,email=uuid.uuid4().hex+"@test.invalid",senha="fake")
        ff.db.session.add(obj);ff.db.session.flush()
        token=uuid.uuid4().hex
        ff.db.session.add(ff.PortalLoginSession(role=role,tenant_id=t.id,access_id=obj.id,token_digest=ff._portal_digest(token),expires_at=datetime.utcnow()+timedelta(days=1)))
        ff.db.session.commit()
        client=ff.app.test_client();client.set_cookie("ff_portal_"+role,token,path="/portal-"+role)
        return client
    def test_full_flow(self):
        f=self.fine()
        self.assertIn("0,00",self.client.get(f"/caucoes/{self.c.id}").get_data(as_text=True))
        self.assertEqual(self.move("abatimento","195.23",fine=f.id,destination="proprietario",clause_confirmed="1",receipt=self.pdf()).status_code,409)
        nonce=uuid.uuid4().hex
        self.assertEqual(self.move("recebimento","2000",contract=self.c.id,nonce=nonce).status_code,302)
        self.assertEqual(self.move("recebimento","2000",contract=self.c.id,nonce=nonce).status_code,302)
        self.assertEqual(ff.DepositEvent.query.filter_by(tenant_id=self.t.id).count(),1)
        self.assertEqual(self.move("abatimento","195.23",fine=f.id,destination="proprietario",clause_confirmed="1",receipt=self.pdf()).status_code,302)
        a=ff.DepositEvent.query.filter_by(tenant_id=self.t.id,kind="abatimento").one()
        self.assertIn("1.804,77",self.client.get(f"/caucoes/{self.c.id}").get_data(as_text=True))
        self.assertEqual(self.move("cobranca_multa","1",fine=f.id).status_code,409)
        self.assertEqual(self.move("quitacao_multa","150",fine=f.id,receipt=self.pdf()).status_code,302)
        self.assertEqual(self.move("identificacao",fine=f.id,receipt=self.pdf()).status_code,302)
        for value in ["100","95.23"]:
            self.assertEqual(self.post(f"/multas-caucao/ressarcimento/{a.id}",amount=value,effective=self.today.isoformat(),reason="Transferência",nonce=uuid.uuid4().hex,receipt=self.pdf()).status_code,302)
        self.assertEqual(self.post(f"/multas-caucao/movimento/{a.id}/estornar",reason="Teste").status_code,409)
        other=self.tenant[1][-1]
        self.assertEqual(other.get(f"/multas/{f.id}").status_code,404)
        self.assertEqual(other.get(f"/caucoes/{self.c.id}").status_code,404)
        self.assertEqual(other.get(f"/multas-caucao/anexo/multa/{f.id}").status_code,404)
        dp=self.portal("motorista",self.tenant[0]);op=self.portal("proprietario",self.tenant[0])
        self.assertIn("1.804,77",dp.get("/portal-motorista/multas-caucao").get_data(as_text=True))
        self.assertIn("195,23",op.get("/portal-proprietario/multas-caucao").get_data(as_text=True))
        other_driver=self.portal("motorista",self.tenant[1])
        self.assertEqual(other_driver.get(f"/portal-motorista/multas-caucao/anexo/multa/{f.id}").status_code,404)
        self.assertEqual(dp.get(f"/portal-motorista/multas-caucao/anexo/multa/{f.id}").status_code,200)
        transfers=ff.DepositEvent.query.filter_by(tenant_id=self.t.id,kind="repasse_caucao").all()
        for e in transfers:
            self.assertEqual(dp.get(f"/portal-motorista/multas-caucao/anexo/movimento/{e.id}").status_code,404)
            self.assertEqual(op.get(f"/portal-proprietario/multas-caucao/comprovante/{e.id}").status_code,200)
            self.assertEqual(self.post(f"/multas-caucao/movimento/{e.id}/estornar",reason="Teste").status_code,302)
        self.assertEqual(self.post(f"/multas-caucao/movimento/{a.id}/estornar",reason="Teste").status_code,302)
        self.assertIn("2.000,00",self.client.get(f"/caucoes/{self.c.id}").get_data(as_text=True))
        self.assertEqual(ff.BillingAudit.query.filter_by(tenant_id=self.t.id).count(),0)
    def test_restrictions(self):
        f=self.fine()
        self.c.texto_final="A caução não cobre multas de trânsito, avarias ou danos ao veículo."
        ff.db.session.commit()
        self.assertEqual(self.move("recebimento","2000",contract=self.c.id).status_code,302)
        self.assertEqual(self.move("abatimento","100",fine=f.id,destination="locadora",clause_confirmed="1",receipt=self.pdf()).status_code,409)
        self.assertEqual(self.move("devolucao","2100",contract=self.c.id).status_code,409)
        self.assertEqual(self.client.post("/multas-caucao/movimento",data={}).status_code,403)
        self.assertEqual(self.move("devolucao","2000",contract=self.c.id).status_code,302)
        self.assertEqual(self.move("quitacao_multa","150",fine=f.id).status_code,400)

if __name__=="__main__": unittest.main()
