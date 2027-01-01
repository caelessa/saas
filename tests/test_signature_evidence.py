"""Isolated tests with fictitious tenants, no external network/storage."""
from datetime import datetime
import hashlib
from io import BytesIO
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from pypdf import PdfReader
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def pdf_text(content):
    return "\n".join(p.extract_text() for p in PdfReader(BytesIO(content)).pages)


class SignatureEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global ff
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        uri = "sqlite:///" + tmp.name + "/evidence.db"
        cls.enterClassContext(patch.dict(os.environ, {"DATABASE_URL":uri,"SECRET_KEY":"test-only"}, clear=True))
        cls.enterClassContext(patch("requests.sessions.Session.request", side_effect=AssertionError("External network forbidden")))
        import app as ff
        assert ff.app.config["SQLALCHEMY_DATABASE_URI"] == uri
        ff.app.testing = True
        with ff.app.app_context():
            cls.addClassCleanup(ff.db.engine.dispose)

    def setUp(self):
        buf = BytesIO()
        c = canvas.Canvas(buf)
        c.drawString(60,720,"CANONICAL SIGNED FILE")
        c.save()
        self.signed = buf.getvalue()
        self.digest = hashlib.sha256(self.signed).hexdigest()
        with ff.app.app_context():
            a,b = ff.Tenant(nome="Tenant A"),ff.Tenant(nome="Tenant B")
            ff.db.session.add_all([a,b]); ff.db.session.flush()
            self.a = a.id
            admin=ff.User(tenant_id=a.id,nome="Admin A",email=f"a{a.id}@test.invalid",senha="fake",perfil="admin")
            other=ff.User(tenant_id=b.id,nome="Admin B",email=f"b{b.id}@test.invalid",senha="fake",perfil="admin")
            operator=ff.User(tenant_id=a.id,nome="Operador",email=f"o{a.id}@test.invalid",senha="fake",perfil="operador")
            d=ff.Driver(tenant_id=a.id,nome="Cadastro alterado",cpf="11122233344")
            vehicle=ff.Vehicle(tenant_id=a.id,placa="TST0A00",marca_modelo="Veículo")
            ff.db.session.add_all([admin,other,operator,d,vehicle]); ff.db.session.flush()
            contract=ff.Contract(tenant_id=a.id,driver_id=d.id,vehicle_id=vehicle.id,numero_contrato=f"TEST-{a.id}",
                                status="Ativo",data_inicio="2026-12-21",data_fim="2027-04-01",arquivo_pdf=f"{a.id}/original.pdf",arquivo_pdf_assinado=f"{a.id}/signed.pdf",
                                hash_documento="a"*64,hash_documento_assinado=self.digest,codigo_publico=f"SIGTEST{a.id}")
            unsigned=ff.Contract(tenant_id=a.id,driver_id=d.id,vehicle_id=vehicle.id,numero_contrato=f"UNSIGNED-{a.id}")
            ff.db.session.add_all([contract,unsigned]); ff.db.session.flush()
            self.cid=contract.id; self.unsigned=unsigned.id
            self.key=contract.arquivo_pdf_assinado
            s=ff.Signature(tenant_id=a.id,contract_id=contract.id,driver_id=d.id,signatario_nome="Signatário de Teste",
                cpf_confirmado="00011122233",arquivo_assinatura="test.png",hash_assinatura="b"*64,
                hash_documento="a"*64,ip="203.0.113.25",user_agent="Browser Test & <test>",
                aceite_texto="Declaro que li e concordo.",assinado_em=datetime(2026,12,26,14,30))
            ff.db.session.add(s); ff.db.session.commit()
            uids=[u.get_id() for u in (admin,other,operator)]
        self.clients=[ff.app.test_client() for _ in uids]
        for client,uid in zip(self.clients,uids):
            with client.session_transaction() as sess:
                sess["_user_id"]=uid; sess["_fresh"]=True
        self.download=self.enterContext(patch.object(ff.storage,"download",return_value=self.signed))
        self.upload=self.enterContext(patch.object(ff.storage,"upload",side_effect=AssertionError("No writes")))
        self.delete=self.enterContext(patch.object(ff.storage,"delete",side_effect=AssertionError("No deletes")))
        self.url=f"/contratos/{self.cid}/evidencias"

    def test_certificate_and_bundle(self):
        cert=self.clients[0].get(self.url)
        self.assertEqual(cert.status_code,200)
        self.assertEqual(cert.mimetype,"application/pdf")
        self.assertIn("no-store",cert.headers["Cache-Control"])
        text=pdf_text(cert.data)
        for expected in ("21/12/2026","01/04/2027","26/12/2026 14:30:00","203.0.113.25","Signatário de Teste","00011122233","Browser Test & <test>","a"*64,"b"*64,self.digest,"Declaro que li e concordo."):
            self.assertIn(expected,text)
        self.assertNotIn("Cadastro alterado",text)
        self.download.assert_not_called()
        bundle=self.clients[0].get(self.url+"?com_contrato=1")
        self.assertEqual(bundle.status_code,200)
        self.download.assert_called_once_with(self.key)
        reader=PdfReader(BytesIO(bundle.data))
        self.assertEqual(len(reader.pages),2)
        self.assertIn("CANONICAL SIGNED FILE",reader.pages[0].extract_text())
        self.assertIn("Certificado de evidências",reader.pages[-1].extract_text())
        self.upload.assert_not_called(); self.delete.assert_not_called()
        with ff.app.app_context():
            c=ff.db.session.get(ff.Contract,self.cid)
            self.assertEqual(c.hash_documento_assinado,self.digest)
            self.assertEqual(c.arquivo_pdf_assinado,self.key)

    def test_isolation_and_unsigned(self):
        self.assertEqual(self.clients[1].get(self.url).status_code,404)
        self.assertEqual(self.clients[2].get(self.url).status_code,403)
        self.assertEqual(ff.app.test_client().get(self.url).status_code,302)
        self.assertEqual(self.clients[0].get(f"/contratos/{self.unsigned}/evidencias").status_code,404)
        self.download.assert_not_called()

    def test_mismatched_signed_bytes(self):
        self.download.return_value=b"not the stored file"
        response=self.clients[0].get(self.url+"?com_contrato=1")
        self.assertEqual(response.status_code,302)
        self.assertIn(f"/contratos/{self.cid}",response.location)
        self.upload.assert_not_called()
        self.delete.assert_not_called()

    def test_new_contract_dates_in_stored_pdf(self):
        with ff.app.app_context():
            v=ff.Vehicle(tenant_id=self.a,placa="TST1A00",marca_modelo="Teste",status="Disponível")
            d=ff.Driver(tenant_id=self.a,nome="Motorista fictício")
            model=ff.ContractTemplate(tenant_id=self.a,nome="Modelo",ativo=True,
                conteudo="CONTRATO PARTICULAR\nInício: {{ data_inicio }}. Término: {{data_fim_formatada}}.")
            ff.db.session.add_all([v,d,model]); ff.db.session.commit()
            form=dict(vehicle_id=v.id,driver_id=d.id,template_id=model.id,data_inicio="2026-12-21",
                data_fim="2027-04-01",valor_locacao="700",periodicidade="Semanal",dia_vencimento="segunda-feira")
        with patch.object(ff.storage,"upload") as upload, patch.object(ff,"enviar_contrato_whatsapp_automatico",return_value=(False,"Sem envio no teste")):
            rejected=self.clients[0].post("/contratos",data={**form,"data_fim":"2026-12-20"})
            self.assertEqual(rejected.status_code,302)
            upload.assert_not_called()
            self.assertEqual(self.clients[1].post("/contratos",data=form).status_code,404)
            res=self.clients[0].post("/contratos",data=form)
            self.assertEqual(res.status_code,302)
            upload.assert_called_once()
            pdf=upload.call_args.args[0].getvalue()
        with ff.app.app_context():
            c=ff.Contract.query.filter_by(tenant_id=self.a,vehicle_id=form["vehicle_id"]).one()
            self.assertEqual(c.data_inicio,"2026-12-21")
            self.assertEqual(c.data_fim,"2027-04-01")
            self.assertEqual(c.hash_documento,hashlib.sha256(pdf).hexdigest())
            self.assertIsNone(c.assinado_em)
            self.assertIn("21/12/2026",c.texto_final)
        self.assertIn("21/12/2026",pdf_text(pdf))
        self.assertIn("01/04/2027",pdf_text(pdf))

    def test_legacy_missing_ip(self):
        with ff.app.app_context():
            s=ff.Signature.query.filter_by(contract_id=self.cid).one()
            s.ip=None; s.user_agent=None; s.aceite_texto=None
            ff.db.session.commit()
        cert=self.clients[0].get(self.url)
        self.assertEqual(cert.status_code,200)
        self.assertIn("Não registrado",pdf_text(cert.data))
        self.download.assert_not_called()


if __name__ == "__main__":
    unittest.main()
