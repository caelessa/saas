"""HTTP/ORM integration using a private temporary SQLite DB and mocked file storage.

Run directly or through unittest discover; never import the application into
another suite's database context and never contact storage or external network.
"""
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class BillingReceiptViewerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global ff
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        uri = "sqlite:///" + tmp.name + "/receipt.db"
        cls.enterClassContext(patch.dict(os.environ, {"DATABASE_URL": uri, "SECRET_KEY": "receipt-test-secret"}, clear=True))
        cls.enterClassContext(patch("requests.sessions.Session.request", side_effect=AssertionError("External network disabled")))
        import app as ff
        assert ff.app.config["SQLALCHEMY_DATABASE_URI"] == uri
        ff.app.testing = True
        with ff.app.app_context():
            cls.addClassCleanup(ff.db.engine.dispose)

    def setUp(self):
        with ff.app.app_context():
            a, b = ff.Tenant(nome="Tenant A"), ff.Tenant(nome="Tenant B")
            ff.db.session.add_all([a,b])
            ff.db.session.flush()
            u1 = ff.User(nome="A", email=f"a{a.id}@test.invalid", senha="fake", tenant_id=a.id)
            u2 = ff.User(nome="B", email=f"b{b.id}@test.invalid", senha="fake", tenant_id=b.id)
            ff.db.session.add_all([u1,u2])
            ff.db.session.flush()
            self.tenant_a, self.tenant_b = a.id,b.id
            self.a1 = self.audit(a.id, "receipt.pdf", "application/pdf")
            self.a2 = self.audit(a.id, "receipt.png", "image/png")
            self.legacy = self.audit(a.id, "receipt.webp", None)
            self.unsafe = self.audit(a.id, "receipt.html", "text/html")
            self.missing = self.audit(a.id, None, None)
            self.foreign = self.audit(b.id, "foreign.pdf", "application/pdf")
            self.key = f"{a.id}/test/receipt.pdf"
            ff.db.session.commit()
            ids = (u1.get_id(),u2.get_id())
        self.clients = tuple(ff.app.test_client() for _ in ids)
        for client, uid in zip(self.clients,ids):
            with client.session_transaction() as sess:
                sess["_user_id"] = uid
                sess["_fresh"] = True
        self.client=self.clients[0]
        self.storage = self.enterContext(patch.object(ff.storage,"download",return_value=b"test file bytes"))

    def audit(self, tenant, filename, mime):
        a = ff.BillingAudit(tenant_id=tenant,contract_id=999,billing_date=date.today(),base_amount=800,
                            total_amount=800,body="Test receipt",payment_status="COMPROVANTE_RECEBIDO",
                            receipt_name=filename,receipt_mime=mime,
                            receipt_key=f"{tenant}/test/{filename}" if filename else None)
        ff.db.session.add(a); ff.db.session.flush()
        return a.id

    def url(self, audit_id, download=False):
        return f"/cobrancas/auditoria/{audit_id}/comprovante" + ("?baixar=1" if download else "")

    def test_inline_and_download_pdf_and_images(self):
        for audit_id,mime in ((self.a1,"application/pdf"),(self.a2,"image/png"),(self.legacy,"image/webp")):
            with self.subTest(mime=mime):
                view=self.client.get(self.url(audit_id))
                self.assertEqual(view.status_code,200)
                self.assertEqual(view.mimetype,mime)
                self.assertTrue(view.headers["Content-Disposition"].startswith("inline"))
                self.assertEqual(view.headers["Cache-Control"],"private, no-store")
                self.assertEqual(view.headers["X-Content-Type-Options"],"nosniff")
                download=self.client.get(self.url(audit_id,True))
                self.assertEqual(download.status_code,200)
                self.assertTrue(download.headers["Content-Disposition"].startswith("attachment"))
                self.assertEqual(download.data,view.data)
        with ff.app.app_context():
            self.assertEqual(ff.db.session.get(ff.BillingAudit,self.a1).payment_status,"COMPROVANTE_RECEBIDO")

    def test_unsafe_legacy_attachment_only(self):
        r=self.client.get(self.url(self.unsafe))
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.mimetype,"application/octet-stream")
        self.assertTrue(r.headers["Content-Disposition"].startswith("attachment"))

    def test_cross_tenant_and_unauthenticated_denied_without_storage(self):
        for download in (False,True):
            self.assertEqual(self.client.get(self.url(self.foreign,download)).status_code,404)
            self.assertEqual(self.clients[1].get(self.url(self.a1,download)).status_code,404)
            self.assertEqual(ff.app.test_client().get(self.url(self.a1,download)).status_code,302)
            self.assertEqual(self.client.get(self.url(self.missing,download)).status_code,404)
        self.storage.assert_not_called()

    def test_storage_failure(self):
        self.storage.side_effect=ff.StorageNotFoundError("missing")
        self.assertEqual(self.client.get(self.url(self.a1)).status_code,404)
        self.storage.side_effect=RuntimeError("temporary storage failure")
        self.assertEqual(self.client.get(self.url(self.a1,True)).status_code,503)

    def test_billing_page_has_existing_viewer_and_links(self):
        response=self.client.get("/cobrancas")
        self.assertEqual(response.status_code,200)
        html=response.get_data(as_text=True)
        self.assertIn('id="ff-document-viewer"',html)
        self.assertIn('id="ff-doc-back"',html)
        self.assertIn('id="ff-doc-close"',html)
        self.assertIn('id="ff-doc-download"',html)
        self.assertIn('pwa/document-viewer.js',html)
        self.assertIn('data-ff-document data-ff-download="'+self.url(self.a1,True)+'"',html)
        self.assertNotIn(self.url(self.foreign),html)
        self.storage.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
else:
    del BillingReceiptViewerTests
    class BillingReceiptViewerSubprocessTests(unittest.TestCase):
        def test_billing_receipt_viewer(self):
            result=subprocess.run([sys.executable,str(Path(__file__).resolve())],cwd=ROOT,
                                  capture_output=True,text=True,timeout=180)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
